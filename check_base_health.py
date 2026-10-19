"""
Airotone — value-level base health checks
Usage:  python check_base_health.py [--update-baseline] [--quiet]

sync.py's preflights check that fields *exist*; nothing checked what was *in* them.
That gap cost twice:

  2026-08-04  A UI rename turned SORHS.State from full state names into 2-letter codes
              and mis-coded two rows (Alaska→AL, Virginia→VI). The field resolved fine
              by name and the join silently matched nothing.
  2026-09-01  RCJ began publishing awards with a null activityType — 198 of the 213
              records that night's sync created. Every other field was populated, so
              nothing errored. Found by accident, chasing an unrelated timeout.

Both are the same shape: a field that passes a name check and is wrong in substance.

Read-only. This script never writes to Airtable.
"""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timezone

from dotenv import load_dotenv
from airtable_client import make_api

load_dotenv()

AIRTABLE_TOKEN = os.environ["AIRTABLE_TOKEN"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE_PATH = os.path.join(HERE, "data", "base-health-baseline.json")
REPORT_PATH = os.path.join(HERE, "data", "base-health.md")
SYNC_STATE_PATH = os.path.join(HERE, "sync_state.json")

ERROR, WARN, OK = "ERROR", "WARN", "OK"

# ── what we check ─────────────────────────────────────────────────────────────

# Columns holding a 2-letter state code, as (table, field).
STATE_CODE_COLUMNS = [
    ("States", "code"),
    ("Awards", "state"),
    ("Orgs", "state"),
    ("SORHS", "state"),
    ("Facilities", "state"),
]

# Tables carrying BOTH a state code and a human-readable name, so the name can be
# checked against the code. This is the only layer that catches the 2026-08-04
# Alaska→AL miscoding: AL is shape-valid AND a real member of States.code, so only
# "does the row's name say Alaska?" distinguishes it. Verified passing 51/51.
NAME_CODE_COLUMNS = [("SORHS", "orgName", "state")]

# Match keys that must never be blank. Deliberately overlaps preflight_key_uniqueness()
# in sync.py: that one runs pre-write inside the sync, this confirms the post-write
# state. Awards.awardeeName is NOT here — it legitimately repeats (one org, many
# awards), 569 times as of 2026-09-01.
KEY_COLUMNS = [
    ("Orgs", "orgKeys"),
    ("Awards", "id"),
    ("States", "code"),
    ("Opportunities", "id"),
    ("Events", "id"),
]

# Orgs that are *correctly* keyless and must not be flagged. Each is a real
# organisation named on a joint award alongside a keyed partner — one award naming
# several orgs cannot be expressed by a model deriving one Org per awardeeName. They
# are inert: the sync will never update them. Pinned by record id, not name: two of
# the three carry leading/trailing whitespace in orgName.
KEYLESS_ORG_ALLOWLIST = {
    "recAV9zt5xyFg3xIl",  # " Oregon Community Health Workers' Association (ORCHWA)"
    "recFVtZCMqeONjWjX",  # "Kent Health Department"
    "recSUDJ7ujxhBHKEU",  # " Oregon Wellness Network (OWN) "
}

# States is 50 states + a "US"/Federal pseudo-row. It does not churn, so any other
# count is structural. (No DC. WY is present but no longer returned by RCJ.)
STATES_EXPECTED_ROWS = 51

# The US row is a non-state sitting in States. It carries empty abstract fields by
# design, so it is excluded from the null-rate denominators below.
NON_STATE_CODES = {"US"}

# Valid USPS codes for DC, the territories and the freely-associated states. These are
# real places but are NOT rows in States, which holds the 50 states RCJ reports on plus
# the US pseudo-row. A code from this set is therefore "outside scope", not corrupt.
#
# Facilities legitimately carries 41 of them (PR 22, DC 8, FM 4, VI 2, MP/MH/GU/AS/PW 1
# each, measured 2026-09-01) because it was seeded by hand from a wider source than the
# RCJ award feed. Anywhere else a territory code is a surprise worth a warning.
#
# Note VI is in here as a legitimate Virgin Islands code in Facilities — and was also
# the *bug* value when Virginia was miscoded in SORHS on 2026-08-04. That case is still
# caught, by the name/code agreement layer, which is the point of having three layers.
TERRITORY_CODES = {"DC", "PR", "VI", "GU", "AS", "MP", "FM", "MH", "PW"}

# Tables expected to cover more than the 50 states.
TERRITORY_OK_TABLES = {"Facilities"}

# Fields that feed scoring, checked for emptiness against the committed baseline.
# SORHS.Email earns its place: SORHS_RULES["require_email"] drops rows without one,
# so a regression there silently shrinks the connector list.
NULL_RATE_FIELDS = [
    ("Awards", "activityType"),
    ("Awards", "programDescription"),
    ("Awards", "federalAmount"),
    ("Awards", "fiscalYear"),
    ("Awards", "state"),
    ("States", "abstractFitTier"),
    ("States", "mentionsRespiratory"),
    ("States", "mentionsRemoteMonitoring"),
    ("SORHS", "Email"),
    ("SORHS", "Contact Count"),
    ("SRHAS", "States Covered"),
]

# How far a null rate may drift above its baseline before it is reported, in
# percentage points. The 2026-09-01 activityType regression was ~1% → 11.6%, so this
# catches that shape of change with room for ordinary churn.
NULL_RATE_TOLERANCE_PP = 5.0

# Row-count movement, measured against the previous run. Relative rather than absolute
# because RCJ's payload genuinely swings — +209 in one afternoon, and a logged -124.
# Fixed bands would cry wolf weekly.
COUNT_DROP_ERROR_PCT = 25.0
COUNT_CHANGE_WARN_PCT = 10.0

# Stale drift: base rows that this run's sync did not touch. sync.py only upserts and
# never deletes, so anything RCJ stops returning stays forever — 479 awards measured
# on 2026-08-31, of which prune_awards.py removed 152 superseded Alaska records.
# Row counts alone cannot see this (1841 → 1841 looks stable), so the count only
# exists if the sync hands over the record ids it wrote.
#
# Only Awards and Orgs. Opportunities and Events are excluded because untouched rows
# there are *by design* — the sync pulls only OPEN/CLOSING_SOON and UPCOMING, so every
# closed opportunity and past event is legitimately untouched and would bury the
# signal. States is excluded because its one untouched row is the US pseudo-row.
STALE_TRACKED_TABLES = ["Awards", "Orgs"]

# Stale drift is never an ERROR and rarely a WARN. The current level is known and
# expected, and pruning is a deliberate, ask-first operation (prune_awards.py) gated on
# positive supersession — never on absence, because RCJ's payload genuinely swings by
# hundreds within a day. Firing nightly on a condition with no automatic remedy is the
# activityType mistake again. So: report the number every run, warn only on growth.
STALE_GROWTH_WARN_PCT = 10.0

# Stamped by sync.py on every award RCJ returns (added 2026-10-19). A stale award's
# stamp says how long it has been missing, which one night's absence never can: RCJ
# withdraws and republishes whole states (MI went 158 → 18 → 73 in two weeks), so only
# a long absence is evidence an award is really gone. Blank means it was already stale
# when tracking began.
LAST_SEEN_FIELD = "lastSeenInRCJ"
TRACKING_SINCE = "2026-10-19"
GONE_BUCKETS = ((1, 6, "1–6 days"), (7, 29, "7–29 days"), (30, None, "30+ days"))

TABLES = ["States", "Awards", "Orgs", "SORHS", "SORH Contacts", "SRHAS",
          "Facilities", "rhtp spotlight 50", "Opportunities", "Events"]

STATE_CODE_RE = re.compile(r"^[A-Z]{2}$")


# ── finding plumbing ──────────────────────────────────────────────────────────

class Finding:
    def __init__(self, severity, group, message):
        self.severity = severity
        self.group = group
        self.message = message

    def __repr__(self):
        return f"<{self.severity} {self.group}: {self.message}>"


def is_empty(value) -> bool:
    """Airtable omits empty fields entirely; 0 and False are real values, not blanks."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return not value
    return False


# ── checks ────────────────────────────────────────────────────────────────────
# Every check takes plain loaded data so it can be exercised with in-memory fixtures
# instead of by writing sentinel values into the live base.

def check_state_codes(data) -> list[Finding]:
    out = []
    known = {(r["fields"].get("code") or "").strip()
             for r in data.get("States", []) if r["fields"].get("code")}

    for table, field in STATE_CODE_COLUMNS:
        rows = data.get(table)
        if rows is None:
            continue
        bad_shape, unknown, territory, blank = [], [], [], 0
        for r in rows:
            raw = r["fields"].get(field)
            if is_empty(raw):
                blank += 1
                continue
            value = str(raw).strip()
            if not STATE_CODE_RE.match(value):
                bad_shape.append(value)
            elif table != "States" and value not in known:
                # A real place outside RCJ's 50-state scope is not corruption; an
                # unrecognised 2-letter code is.
                (territory if value in TERRITORY_CODES else unknown).append(value)

        if blank:
            out.append(Finding(ERROR, "state codes",
                               f"{table}.{field}: {blank} blank value(s)"))
        if bad_shape:
            sample = ", ".join(sorted(set(bad_shape))[:5])
            out.append(Finding(ERROR, "state codes",
                               f"{table}.{field}: {len(bad_shape)} value(s) not 2 "
                               f"uppercase letters — {sample}"))
        if unknown:
            sample = ", ".join(sorted(set(unknown))[:5])
            out.append(Finding(ERROR, "state codes",
                               f"{table}.{field}: {len(unknown)} value(s) that are "
                               f"neither a States.code nor a known territory — {sample}"))
        if territory and table not in TERRITORY_OK_TABLES:
            sample = ", ".join(sorted(set(territory))[:5])
            out.append(Finding(WARN, "state codes",
                               f"{table}.{field}: {len(territory)} territory/DC code(s) "
                               f"outside the 50 states — {sample}"))

    # Name/code agreement. The code is derived FROM the row's name and compared to the
    # stored code — not the other way round. Looking up the stored code would skip any
    # code missing from States, which is exactly the Virginia→VI case: VI is not a
    # States row, so a lookup finds nothing and the miscoding slips through as a mere
    # "unknown code". Deriving from the name catches both historical bugs — Alaska→AL
    # (code is a valid member, wrong state) and Virginia→VI (code is not a member).
    #
    # Longest name first: "Virginia" is a substring of "West Virginia", and matching the
    # short one first would mis-derive every West Virginia row.
    by_name = sorted(
        ((str(r["fields"].get("name") or ""), str(r["fields"].get("code") or "").strip())
         for r in data.get("States", []) if r["fields"].get("name")),
        key=lambda p: -len(p[0]))

    for table, name_field, code_field in NAME_CODE_COLUMNS:
        rows = data.get(table)
        if rows is None:
            continue
        for r in rows:
            code = str(r["fields"].get(code_field) or "").strip()
            name = str(r["fields"].get(name_field) or "")
            if code in NON_STATE_CODES:
                continue
            lowered = name.lower()
            expected = next((c for n, c in by_name if n and n.lower() in lowered), None)
            if expected and expected != code:
                out.append(Finding(
                    ERROR, "state codes",
                    f"{table}.{code_field}={code} but {name_field} is {name!r} — "
                    f"miscoded state? expected {expected}"))

    if not out:
        total = sum(len(data.get(t, [])) for t, _ in STATE_CODE_COLUMNS)
        out.append(Finding(OK, "state codes",
                           f"{total} values across {len(STATE_CODE_COLUMNS)} columns: "
                           f"shape, membership and name agreement all clean"))
    return out


def check_match_keys(data) -> list[Finding]:
    out = []
    for table, field in KEY_COLUMNS:
        rows = data.get(table)
        if rows is None:
            continue
        blank = [r for r in rows if is_empty(r["fields"].get(field))]
        if table == "Orgs" and field == "orgKeys":
            unexpected = [r for r in blank if r["id"] not in KEYLESS_ORG_ALLOWLIST]
            allowed = len(blank) - len(unexpected)
            if unexpected:
                names = ", ".join(
                    f"{r['id']} ({(r['fields'].get('orgName') or '').strip()!r})"
                    for r in unexpected[:5])
                out.append(Finding(
                    ERROR, "match keys",
                    f"Orgs.orgKeys: {len(unexpected)} unexpected blank key(s) — the "
                    f"sync can no longer update these: {names}"))
            if allowed != len(KEYLESS_ORG_ALLOWLIST):
                out.append(Finding(
                    WARN, "match keys",
                    f"Orgs.orgKeys: {allowed} of the {len(KEYLESS_ORG_ALLOWLIST)} "
                    f"allowlisted keyless records are present — allowlist may be stale"))
            continue
        if blank:
            out.append(Finding(ERROR, "match keys",
                               f"{table}.{field}: {len(blank)} blank key(s)"))

    # Uniqueness on the id-style keys. Orgs.orgKeys is multi-line and handled by
    # sync.py's preflight_key_uniqueness(), so it is not re-parsed here.
    for table, field in KEY_COLUMNS:
        if field != "id":
            continue
        rows = data.get(table)
        if rows is None:
            continue
        counts = Counter(str(r["fields"].get(field) or "").strip() for r in rows)
        dupes = {v: n for v, n in counts.items() if v and n > 1}
        if dupes:
            sample = ", ".join(f"{v} ×{n}" for v, n in list(dupes.items())[:5])
            out.append(Finding(ERROR, "match keys",
                               f"{table}.{field}: {len(dupes)} duplicated key(s) — {sample}"))

    if not any(f.severity in (ERROR, WARN) for f in out):
        out.append(Finding(OK, "match keys",
                           f"all keys present and unique across {len(KEY_COLUMNS)} "
                           f"columns ({len(KEYLESS_ORG_ALLOWLIST)} allowlisted keyless Orgs)"))
    return out


def check_row_counts(data, previous: dict) -> list[Finding]:
    out = []
    counts = {t: len(rows) for t, rows in data.items()}

    n_states = counts.get("States")
    if n_states is not None and n_states != STATES_EXPECTED_ROWS:
        out.append(Finding(ERROR, "row counts",
                           f"States has {n_states} rows, expected "
                           f"{STATES_EXPECTED_ROWS} (50 states + the US pseudo-row)"))

    for table, now in sorted(counts.items()):
        before = previous.get(table)
        if not before:
            continue
        delta_pct = 100.0 * (now - before) / before
        if delta_pct <= -COUNT_DROP_ERROR_PCT:
            out.append(Finding(ERROR, "row counts",
                               f"{table}: {before} → {now} ({delta_pct:+.0f}%) — collapse"))
        elif abs(delta_pct) >= COUNT_CHANGE_WARN_PCT:
            out.append(Finding(WARN, "row counts",
                               f"{table}: {before} → {now} ({delta_pct:+.0f}%)"))

    if not previous:
        out.append(Finding(WARN, "row counts",
                           "no previous counts recorded — nothing to compare against "
                           "(this run establishes the reference)"))
    elif not any(f.severity in (ERROR, WARN) for f in out):
        out.append(Finding(OK, "row counts",
                           f"all {len(counts)} tables within band vs previous run"))
    return out


def measure_null_rates(data) -> dict:
    """Empty-value rate per scoring-relevant field, as a percentage."""
    rates = {}
    for table, field in NULL_RATE_FIELDS:
        rows = data.get(table)
        if rows is None:
            continue
        if table == "States":
            rows = [r for r in rows
                    if str(r["fields"].get("code") or "").strip() not in NON_STATE_CODES]
        if not rows:
            continue
        empty = sum(1 for r in rows if is_empty(r["fields"].get(field)))
        rates[f"{table}.{field}"] = {
            "empty": empty, "total": len(rows),
            "pct": round(100.0 * empty / len(rows), 2),
        }
    return rates


def check_null_rates(rates: dict, baseline: dict) -> list[Finding]:
    out = []
    base_rates = baseline.get("null_rates", {})
    for key, now in sorted(rates.items()):
        before = base_rates.get(key)
        if before is None:
            out.append(Finding(WARN, "null rates",
                               f"{key}: {now['pct']}% empty — no baseline recorded"))
            continue
        drift = now["pct"] - before["pct"]
        if drift > NULL_RATE_TOLERANCE_PP:
            out.append(Finding(
                WARN, "null rates",
                f"{key}: {before['pct']}% → {now['pct']}% empty ({drift:+.1f}pp) — "
                f"{now['empty']} of {now['total']} rows"))

    if not any(f.severity in (ERROR, WARN) for f in out):
        out.append(Finding(OK, "null rates",
                           f"{len(rates)} scoring fields within {NULL_RATE_TOLERANCE_PP}pp "
                           f"of baseline"))
    return out


def measure_stale(data, touched: dict) -> dict:
    """Rows present in the base that this run's sync did not write to.

    `touched` maps table name → set of Airtable record ids, handed over by sync.py.
    Record ids, not match keys: Orgs identity lives in multi-line `orgKeys` aliases and
    several aliases can resolve to one record after a manual merge, so re-deriving it
    here would double-count exactly the records the merge was meant to unify.
    """
    out = {}
    for table in STALE_TRACKED_TABLES:
        rows = data.get(table)
        ids = touched.get(table)
        if rows is None or ids is None:
            continue
        stale = sum(1 for r in rows if r["id"] not in ids)
        out[table] = {
            "base": len(rows), "touched": len(rows) - stale, "stale": stale,
            "pct": round(100.0 * stale / len(rows), 2) if rows else 0.0,
        }
    return out


def check_stale(stale: dict, baseline: dict) -> list[Finding]:
    out = []
    if not stale:
        out.append(Finding(OK, "stale drift",
                           "not measured — run via sync.py, which supplies the set of "
                           "records the run touched"))
        return out

    base_stale = baseline.get("stale_counts", {})
    for table, now in sorted(stale.items()):
        before = base_stale.get(table)
        if before is None:
            out.append(Finding(OK, "stale drift",
                               f"{table}: {now['stale']} of {now['base']} rows "
                               f"({now['pct']}%) not in this run's payload — no "
                               f"baseline recorded"))
            continue
        was = before.get("stale", 0)
        # Growth relative to baseline, not an absolute ceiling: the level itself is a
        # standing condition, the movement is the news.
        grew = was and (100.0 * (now["stale"] - was) / was) > STALE_GROWTH_WARN_PCT
        out.append(Finding(
            WARN if grew else OK, "stale drift",
            f"{table}: {now['stale']} of {now['base']} rows ({now['pct']}%) not in "
            f"this run's payload (baseline {was})"
            + (" — growing; consider prune_awards.py" if grew else "")))
    return out


def measure_awards_gone(data, touched: dict) -> dict | None:
    """Stale Awards bucketed by days since the sync last saw them in RCJ's payload."""
    ids = touched.get("Awards")
    if ids is None or "Awards" not in data:
        return None
    today = datetime.now(timezone.utc).date()
    buckets = Counter()
    for r in data["Awards"]:
        if r["id"] in ids:
            continue
        seen = r["fields"].get(LAST_SEEN_FIELD)
        if not seen:
            buckets[f"before {TRACKING_SINCE}"] += 1
            continue
        days = max(1, (today - date.fromisoformat(seen[:10])).days)
        buckets[next(label for lo, hi, label in GONE_BUCKETS
                     if days >= lo and (hi is None or days <= hi))] += 1
    order = [b[2] for b in GONE_BUCKETS] + [f"before {TRACKING_SINCE}"]
    return {k: buckets.get(k, 0) for k in order}


def check_awards_gone(gone: dict | None) -> list[Finding]:
    """Measurement only. Deleting on absence is exactly what prune_awards.py refuses to
    do; this is the evidence a future "gone for N days" rule would need."""
    if gone is None:
        return [Finding(OK, "awards gone", "not measured — run via sync.py")]
    return [Finding(OK, "awards gone", "stale Awards by time missing from RCJ: "
                    + " · ".join(f"{k} {v}" for k, v in gone.items()))]


def measure_award_copies(data, touched: dict) -> dict | None:
    """Stale awards that are exact copies of one the sync wrote tonight.

    Same rule as `prune_awards.py --rule exact`, applied to the base itself: the
    records this run touched stand in for RCJ's payload. A non-zero count means RCJ has
    reissued award ids again and the base now holds two rows for one award.
    """
    ids = touched.get("Awards")
    if ids is None or "Awards" not in data:
        return None
    from prune_awards import superseded_exact   # lazy: only meaningful from sync.py
    live = {r["fields"]["id"]: r["fields"] for r in data["Awards"]
            if r["id"] in ids and r["fields"].get("id")}
    entries, _ = superseded_exact(live, {r["id"]: r for r in data["Awards"]})
    return {"copies": len(entries), "by_state": dict(Counter(e["state"] for e in entries))}


def check_award_copies(copies: dict | None) -> list[Finding]:
    if copies is None:
        return [Finding(OK, "duplicate awards", "not measured — run via sync.py")]
    if not copies["copies"]:
        return [Finding(OK, "duplicate awards",
                        "no stale award is an exact copy of a live one")]
    states = ", ".join(f"{s} {n}" for s, n in
                       sorted(copies["by_state"].items(), key=lambda kv: -kv[1]))
    # WARN, not ERROR: nothing is mis-joined, but the base now double-counts these
    # awards, and the fix (a reviewed prune) is a human step.
    return [Finding(WARN, "duplicate awards",
                    f"{copies['copies']} stale awards are exact copies of a live one "
                    f"(RCJ reissued their ids): {states} — review "
                    f"`prune_awards.py --generate`, then --apply")]


# ── io ────────────────────────────────────────────────────────────────────────

def load_json(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def load_base() -> dict:
    at = make_api(AIRTABLE_TOKEN)
    base = at.base(AIRTABLE_BASE_ID)
    data = {}
    for name in TABLES:
        data[name] = base.table(name).all()
    return data


def write_report(findings: list[Finding], rates: dict, counts: dict, stale: dict,
                 status: str, gone: dict | None = None) -> None:
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Base health",
        "",
        "Written by `check_base_health.py`, which runs after the nightly sync. Checks",
        "field *contents*, not just that fields exist — see the module docstring for the",
        "two incidents that motivated it.",
        "",
        f"**Last run:** {when}  ",
        f"**Status:** {status}",
        "",
        "## Checks",
        "",
        "| severity | group | detail |",
        "| --- | --- | --- |",
    ]
    for f in findings:
        lines.append(f"| {f.severity} | {f.group} | {f.message.replace('|', '\\|')} |")

    lines += ["", "## Row counts", "", "| table | rows |", "| --- | --- |"]
    for t, n in sorted(counts.items()):
        lines.append(f"| {t} | {n} |")

    if stale:
        lines += ["", "## Stale records", "",
                  "Rows in the base that the last sync did not write to. `sync.py` only",
                  "upserts, so anything RCJ stops returning stays. Not an error — see",
                  "`prune_awards.py`, and prune only on positive supersession.",
                  "",
                  "| table | in base | touched by sync | stale | rate |",
                  "| --- | --- | --- | --- | --- |"]
        for t, v in sorted(stale.items()):
            lines.append(f"| {t} | {v['base']} | {v['touched']} | {v['stale']} | {v['pct']}% |")

    if gone:
        lines += ["", "## How long stale awards have been missing", "",
                  f"Days since the sync last saw each stale award in RCJ's payload "
                  f"(`Awards.{LAST_SEEN_FIELD}`). RCJ withdraws and republishes whole",
                  "states, so a short absence means little; a long one is evidence the",
                  f"award is really gone. Tracking began {TRACKING_SINCE}.", "",
                  "| missing for | awards |", "| --- | --- |"]
        lines += [f"| {k} | {v} |" for k, v in gone.items()]

    lines += ["", "## Null rates on scoring fields", "",
              "| field | empty | total | rate |", "| --- | --- | --- | --- |"]
    for k, v in sorted(rates.items()):
        lines.append(f"| `{k}` | {v['empty']} | {v['total']} | {v['pct']}% |")
    lines.append("")

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w") as f:
        f.write("\n".join(lines))


# ── main ──────────────────────────────────────────────────────────────────────

def run(update_baseline: bool = False, quiet: bool = False,
        touched: dict | None = None) -> tuple[str, list]:
    """Load, check, write the report. Returns (status, findings) — never exits.

    Split out of main() so sync.py can call it at the end of the nightly run. That is
    how the checks are actually scheduled: cron runs sync.py, sync.py runs this. The
    caller decides what a failure means, because the sync's own exit status has to
    stay meaningful on its own terms.
    """
    print("=" * 60)
    print("Airotone — base health")
    print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)

    print("\n[1/3] Loading base …")
    data = load_base()
    counts = {t: len(rows) for t, rows in data.items()}
    print("  " + " · ".join(f"{t} {n}" for t, n in sorted(counts.items())))

    print("\n[2/3] Checking …")
    baseline = load_json(BASELINE_PATH)
    rates = measure_null_rates(data)
    # Empty when the checker is run standalone: only sync.py knows what it touched.
    stale = measure_stale(data, touched or {})
    gone = measure_awards_gone(data, touched or {})
    copies = measure_award_copies(data, touched or {})

    # Written before the comparison, so a --update-baseline run reports against what it
    # just recorded rather than against the state it is replacing. Never automatic: an
    # auto-updating baseline would absorb the very drift it exists to detect.
    if update_baseline:
        baseline = {
            "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "row_counts": counts,
            "null_rates": rates,
            # Carried forward when this run could not measure it, so a standalone
            # --update-baseline does not silently wipe the reference point.
            "stale_counts": stale or baseline.get("stale_counts", {}),
        }
        os.makedirs(os.path.dirname(BASELINE_PATH), exist_ok=True)
        with open(BASELINE_PATH, "w") as f:
            json.dump(baseline, f, indent=2, sort_keys=True)
        print(f"  ✓ baseline written to {os.path.relpath(BASELINE_PATH, HERE)}")

    # sync_state.json holds the RCJ *payload* counts, not table counts — different
    # numbers. Table counts are carried in the baseline file instead, so the
    # comparison is table-to-table across runs.
    previous_counts = baseline.get("row_counts", {})

    findings = (check_state_codes(data)
                + check_match_keys(data)
                + check_row_counts(data, previous_counts)
                + check_null_rates(rates, baseline)
                + check_stale(stale, baseline)
                + check_award_copies(copies)
                + check_awards_gone(gone))

    errors = [f for f in findings if f.severity == ERROR]
    warns = [f for f in findings if f.severity == WARN]
    status = "ERROR" if errors else ("WARN" if warns else "OK")

    if not quiet:
        for f in findings:
            mark = {OK: "✓", WARN: "!", ERROR: "✗"}[f.severity]
            print(f"  {mark} [{f.group}] {f.message}")

    print("\n[3/3] Writing report …")
    write_report(findings, rates, counts, stale, status, gone)
    print(f"  ✓ {os.path.relpath(REPORT_PATH, HERE)}")

    print("\n" + "=" * 60)
    print(f"BASE HEALTH: {status}  ({len(errors)} error, {len(warns)} warning)")
    print("=" * 60)

    if errors:
        print("\nStructural problems — the base can no longer be joined or updated")
        print("correctly. Fix these by hand before the next shortlist run.")

    return status, findings


def commit_report() -> bool:
    """Commit data/base-health.md if it changed. Commit only — never push.

    `git status --porcelain`, not `git diff`: diff reports no change for a file git is
    not yet tracking, which would silently skip the very first report.
    """
    rel = os.path.relpath(REPORT_PATH, HERE)
    try:
        changed = subprocess.run(["git", "status", "--porcelain", "--", rel],
                                 cwd=HERE, capture_output=True, text=True, timeout=30)
        if not changed.stdout.strip():
            return False
        status_line = ""
        with open(REPORT_PATH) as f:
            for line in f:
                if line.startswith("**Status:**"):
                    status_line = line.replace("**Status:**", "").strip()
                    break
        subprocess.run(["git", "add", rel], cwd=HERE, check=True, timeout=30)
        subprocess.run(
            ["git", "commit", "-m",
             f"Base health {datetime.now().strftime('%Y-%m-%d')}: {status_line or 'updated'}"],
            cwd=HERE, check=True, capture_output=True, timeout=30)
        return True
    except (subprocess.SubprocessError, OSError) as exc:
        # Never let a git problem take down a sync that otherwise succeeded.
        print(f"  ! could not commit {rel}: {exc}")
        return False


def main() -> None:
    status, _ = run(update_baseline="--update-baseline" in sys.argv,
                    quiet="--quiet" in sys.argv)
    if commit_report():
        print(f"  ✓ committed {os.path.relpath(REPORT_PATH, HERE)}")
    if status == ERROR:
        sys.exit(1)


if __name__ == "__main__":
    main()
