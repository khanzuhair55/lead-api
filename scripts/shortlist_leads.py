"""
Airotone — BD lead shortlisting

Scores Orgs / SORHS / SRHAS against shortlist_criteria.py, ticks `BD Shortlisted`
on everything scoring at or above that table's MIN_SCORE, and writes
data/leads-shortlist.md.

Field ownership — the rule everything else follows:
    code owns `BD Shortlisted` and `BD Shortlist Notes`
    the human owns `Target Status`
Code never writes `Target Status`. On a record that has one set, `BD Shortlisted`
and `BD Shortlist Notes` are frozen: no toggle, no note rewrite.

Orgs are scored in two independent lanes: RPM (the original criteria) and Fire/EMS
(added 2026-11-17). An undecided Org is shortlisted if either lane clears its gate.
`Orgs.BD Lanes` records which lane(s) an Org qualifies for. It is a classification, not
a decision, so it is kept current on every non-excluded Org, decided ones included.

Undecided records are recomputed every run, so `BD Shortlisted` can go on *or off*
as criteria change. That's what makes this rerunnable rather than a one-time tag:
the review queue always reflects the criteria currently in shortlist_criteria.py.

Usage:  python scripts/shortlist_leads.py
        python scripts/shortlist_leads.py --dry-run     # report only, no Airtable writes
"""

import math
import os
import re
import sys
from collections import defaultdict

import requests
from dotenv import load_dotenv
from airtable_client import make_api
from run_guard import guard_run

from paths import ROOT, DATA
from shortlist_criteria import (
    COUNTS,
    DESCRIPTION_KEYWORDS,
    EXCLUDE_NAME_PATTERNS,
    EXCLUDE_NAME_REGEXES,
    FIRE_DESCRIPTION_KEYWORDS,
    FIRE_NAME_PATTERNS,
    FIRE_NOISE_CONTEXT,
    FIRE_RELEVANT_ACTIVITY,
    FIRE_WEIGHTS,
    FIRE_WORKFORCE_KEYWORDS,
    MAX_PER_STATE,
    MIN_AWARD_AMOUNT,
    MIN_SCORE,
    RELEVANT_ACTIVITY,
    SORHS_RULES,
    SRHAS_RULES,
    WEIGHTS,
)

load_dotenv()

TOKEN     = os.environ["AIRTABLE_TOKEN"]
BASE_ID   = os.environ["AIRTABLE_BASE_ID"]
META_BASE = f"https://api.airtable.com/v0/meta/bases/{BASE_ID}/tables"
HEADERS   = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

SHORTLIST_TABLES = ["Orgs", "SORHS", "SRHAS"]

FLAG_FIELD  = "BD Shortlisted"      # code-owned, user-created
NOTES_FIELD = "BD Shortlist Notes"  # code-owned, code-created
LANES_FIELD = "BD Lanes"            # code-owned, code-created, Orgs only (2026-11-17)
OWNER_FIELD = "Target Status"       # human-owned, never written here

REPORT_PATH = os.path.join(DATA, "leads-shortlist.md")


# ── schema guard ──────────────────────────────────────────────────────────────

def get_schemas() -> dict[str, dict]:
    r = requests.get(META_BASE, headers=HEADERS, timeout=30)
    r.raise_for_status()
    return {t["name"]: t for t in r.json()["tables"]}


def ensure_schema(schemas: dict[str, dict], dry_run: bool = False) -> None:
    """Verify the user-created fields exist; create only the code-owned notes field.

    `BD Shortlisted` and `Target Status` are made by hand in the UI (Target Status'
    select options are the user's to define), so a name mismatch is a real error
    worth stopping on rather than silently creating a near-duplicate field.
    """
    problems = []
    for name in SHORTLIST_TABLES:
        if name not in schemas:
            problems.append(f"table '{name}' not found in base")
            continue
        have = {f["name"] for f in schemas[name]["fields"]}
        for required in (FLAG_FIELD, OWNER_FIELD):
            if required not in have:
                problems.append(f"'{name}' is missing field '{required}'")

    if problems:
        print("Schema check failed — create these in the Airtable UI first:")
        for p in problems:
            print(f"  ✗ {p}")
        print(f"\n  '{FLAG_FIELD}' must be a checkbox.")
        print(f"  '{OWNER_FIELD}' must be a single select (e.g. Candidate/Target/Passed).")
        print("  Names are case- and space-sensitive.")
        sys.exit(1)

    wanted = [(name, NOTES_FIELD) for name in SHORTLIST_TABLES] + [("Orgs", LANES_FIELD)]
    for name, field in wanted:
        have = {f["name"] for f in schemas[name]["fields"]}
        if field in have:
            continue
        if dry_run:
            print(f"  … would create '{name}.{field}' (dry run)")
            continue
        r = requests.post(
            f"{META_BASE}/{schemas[name]['id']}/fields",
            headers=HEADERS,
            json={"name": field, "type": "singleLineText"},
            timeout=30,
        )
        if r.status_code == 200:
            print(f"  ✓ created '{name}.{field}'")
            schemas[name]["fields"].append({"name": field})
        else:
            print(f"  ✗ failed creating '{name}.{field}': {r.status_code} {r.text[:120]}")
            sys.exit(1)


# ── scoring helpers ───────────────────────────────────────────────────────────

def label_for(pattern: str) -> str:
    """Readable tag from a keyword regex, so notes stay legible when criteria change.

    Derived rather than mapped, so editing DESCRIPTION_KEYWORDS can't leave a stale
    label behind. r"respiratory|pulmonar" -> "respiratory"; r"\\bcopd\\b" -> "copd".
    """
    first = pattern.split("|")[0]
    cleaned = re.sub(r"\\b|\\s\+|[()?:]", " ", first)   # ":" for "(?:" groups
    # Optional-hyphen groups like `self-?manage` leave a dangling "-" once "?" is
    # stripped; drop it so notes read "self manage", not "self- manage".
    cleaned = re.sub(r"-(?=\s|$)", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip() or pattern


def amount_bonus(amount: float | None) -> float:
    """Log-scaled award-size bonus, capped. $100k ≈ 6.3, $1M ≈ 7.5, $10M ≈ 8.8."""
    if not amount or amount <= 0:
        return 0.0
    cap = WEIGHTS["award_amount_max"]
    return round(min(cap, cap * math.log10(1 + amount) / 8.0), 1)


def state_score(sf: dict | None) -> tuple[float, list[str]]:
    """Score components common to every table: the Phase A state abstract signals.

    Geography itself carries no weight — see the top of shortlist_criteria.py. What a
    state wrote in its RHT plan still counts; where it is on the map doesn't.
    """
    if not sf:
        return 0.0, []
    score, why = 0.0, []

    tier = (sf.get("abstractFitTier") or "").strip()
    if tier == "High":
        score += WEIGHTS["tier_high"]
        why.append("High")
    elif tier == "Med":
        score += WEIGHTS["tier_med"]
        why.append("Med")

    if sf.get("mentionsRespiratory") == "Y":
        score += WEIGHTS["respiratory"]
        why.append("resp")
    if sf.get("mentionsRemoteMonitoring") == "Y":
        score += WEIGHTS["remote_monitoring"]
        why.append("RM")

    return score, why


def money(amount: float | None) -> str:
    if not amount:
        return "—"
    if amount >= 1_000_000:
        return f"${amount / 1_000_000:.1f}M"
    if amount >= 1_000:
        return f"${amount / 1_000:.0f}k"
    return f"${amount:.0f}"


# ── candidate building ────────────────────────────────────────────────────────

def is_excluded(name: str) -> bool:
    """Project line-items and placeholder vendors aren't sellable organizations."""
    low = name.lower()
    return (any(p in low for p in EXCLUDE_NAME_PATTERNS)
            or any(re.search(rx, low) for rx in EXCLUDE_NAME_REGEXES))


def dedupe_key(c: dict) -> tuple[str, str]:
    """Same org under a different spelling: case, punctuation and spacing ignored.

    RCJ spells one awardee several ways across awards ("Inc." / "Inc", "–" / "-",
    curly / straight apostrophe, ALL CAPS), and the sync keeps one Org per exact
    spelling. State is part of the key so that two genuinely different orgs with a
    generic name in different states are never folded together.
    """
    return re.sub(r"[^a-z0-9]", "", c["name"].lower()), c["state"]


def mark_duplicates(cands: list[dict]) -> list[dict]:
    """Suppress all but one record of each same-org group. Returns the suppressed.

    If any record in a group carries a `Target Status`, the human has already decided
    on this org, so *every* undecided twin is suppressed. Otherwise its twin would
    resurface a Passed org, or put a Target org on the list a second time, which is
    exactly what the decided-record freeze exists to prevent. With no decision, the
    highest-scoring record stays (ties by record id, so reruns are stable).

    Suppressed records are kept in the candidate list so `apply_table()` can clear a
    flag set before this guard existed; they are just never selected.
    """
    groups = defaultdict(list)
    for c in cands:
        if not c.get("excluded"):
            groups[dedupe_key(c)].append(c)

    suppressed = []
    for members in groups.values():
        if len(members) < 2:
            continue
        decided = [c for c in members if (c["fields"].get(OWNER_FIELD) or "").strip()]
        undecided = [c for c in members if c not in decided]
        if decided:
            keeper = decided[0]
            losers = undecided
        else:
            keeper = sorted(members, key=lambda c: (-best_score(c), c["id"]))[0]
            losers = [c for c in members if c is not keeper]
        for c in losers:
            c["suppressed_by"] = keeper
            suppressed.append(c)
    return suppressed


def fire_score(name: str, awards: list[dict]) -> tuple[float, list[str]]:
    """The Fire/EMS lane score for one Org. Independent of the RPM score.

    Returns (0, []) unless the org has a fire/EMS signal of its own: a name match, a
    FIRE_DESCRIPTION_KEYWORDS hit, or an EMS_DEVELOPMENT award. Workforce keywords, the
    workforce activity bonus and the award-size bonus only count on top of that signal,
    so a generic workforce or hospital award never puts an org in this lane by itself.
    """
    score, why = 0.0, []

    low = name.lower()
    name_hits = [(label, pts) for label, (rx, pts) in FIRE_NAME_PATTERNS.items()
                 if re.search(rx, low)]
    if name_hits:
        label, pts = max(name_hits, key=lambda h: h[1])
        score += pts
        why.append(label)

    blob = " ".join((a.get("programDescription") or "") for a in awards).lower()
    blob = re.sub(FIRE_NOISE_CONTEXT, " ", blob)
    for pattern, points in FIRE_DESCRIPTION_KEYWORDS.items():
        if re.search(pattern, blob):
            score += points
            why.append(label_for(pattern))

    funded = [a for a in awards if (a.get("federalAmount") or 0) >= MIN_AWARD_AMOUNT]
    ems_awards = [a for a in funded if a.get("activityType") in FIRE_RELEVANT_ACTIVITY]
    if ems_awards:
        score += FIRE_WEIGHTS["relevant_activity"]
        why.append("EMS_DEVELOPMENT")

    if not score:
        return 0.0, []

    for pattern, points in FIRE_WORKFORCE_KEYWORDS.items():
        if re.search(pattern, blob):
            score += points
            why.append(label_for(pattern))
    if any("WORKFORCE" in (a.get("activityType") or "").upper() for a in funded):
        score += FIRE_WEIGHTS["workforce_activity"]
        why.append("WORKFORCE award")

    best = max(ems_awards or awards, key=lambda a: a.get("federalAmount") or 0, default=None)
    amt = (best or {}).get("federalAmount") or 0
    cap = FIRE_WEIGHTS["award_amount_max"]
    if amt > 0:
        score += round(min(cap, cap * math.log10(1 + amt) / 8.0), 1)
        why.append(f"award {money(amt)}")

    return round(score, 1), why


def score_orgs(records, states_by_code, awards_by_org) -> list[dict]:
    out = []
    for rec in records:
        f = rec["fields"]
        name = (f.get("orgName") or "").strip()
        if is_excluded(name):
            # Kept as a never-selected candidate rather than dropped, so apply_table()
            # clears a flag set before the pattern existed. Dropping it here left such
            # records ticked in Airtable forever while vanishing from the report
            # (FIXES.md, 2026-10-19).
            out.append({"id": rec["id"], "name": name or "(unnamed)",
                        "state": (f.get("state") or "").strip(), "score": 0.0,
                        "why": [], "fields": f, "state_fields": {}, "excluded": True})
            continue

        code = (f.get("state") or "").strip()
        sf = states_by_code.get(code)
        score, why = state_score(sf)

        awards = awards_by_org.get(name, [])
        # Sub-threshold awards are placeholders (several sit at exactly $1), so they
        # don't earn the relevance bonus even when the activityType matches.
        relevant = [
            a for a in awards
            if a.get("activityType") in RELEVANT_ACTIVITY
            and (a.get("federalAmount") or 0) >= MIN_AWARD_AMOUNT
        ]
        if relevant:
            score += WEIGHTS["relevant_activity"]

        # What the awards actually fund, read from programDescription. Union across
        # the org's awards so each pattern counts once regardless of award count.
        blob = " ".join((a.get("programDescription") or "") for a in awards).lower()
        for pattern, points in DESCRIPTION_KEYWORDS.items():
            if re.search(pattern, blob):
                score += points
                why.append(label_for(pattern))

        pool = relevant or awards
        best = max(pool, key=lambda a: a.get("federalAmount") or 0, default=None)
        amt = (best or {}).get("federalAmount") or 0
        score += amount_bonus(amt)

        if relevant:
            act = best.get("activityType", "")
            why.append(f"{act.replace('HEALTH_INFORMATION_TECHNOLOGY', 'HIT')} {money(amt)}")
        elif amt:
            why.append(f"award {money(amt)}")

        out.append({
            "id": rec["id"],
            "name": name or "(unnamed)",
            "state": code,
            "score": round(score, 1),
            "why": why,
            "fields": f,
            "state_fields": sf or {},
            "amount": amt,
            "activity": (best or {}).get("activityType", ""),
        })
        out[-1]["fire_score"], out[-1]["fire_why"] = fire_score(name, awards)
    return out


def lanes_for(c: dict) -> str:
    """Which shortlist lane(s) an Org clears, as stored in `BD Lanes`."""
    lanes = []
    if c["score"] >= MIN_SCORE["Orgs"]:
        lanes.append("RPM")
    if c.get("fire_score", 0) >= MIN_SCORE["Orgs_fire"]:
        lanes.append("Fire/EMS")
    return ", ".join(lanes)


def best_score(c: dict) -> float:
    """The score an Org ranks by: the higher of its two lanes."""
    return max(c["score"], c.get("fire_score", 0.0))


def score_sorhs(records, states_by_code) -> list[dict]:
    out = []
    for rec in records:
        f = rec["fields"]
        code = (f.get("state") or "").strip()
        sf = states_by_code.get(code)
        score, why = state_score(sf)

        if SORHS_RULES["require_email"] and not (f.get("Email") or "").strip():
            continue

        contacts = f.get("Contact Count") or 0
        if contacts:
            score += SORHS_RULES["contact_count_bonus"]
            why.append(f"{int(contacts)} contacts")

        out.append({
            "id": rec["id"],
            "name": f.get("orgName") or "(unnamed)",
            "state": code,
            "score": round(score, 1),
            "why": why,
            "fields": f,
            "state_fields": sf or {},
        })
    return out


def score_srhas(records, states_by_name) -> list[dict]:
    out = []
    for rec in records:
        f = rec["fields"]
        covered = f.get("States Covered") or []
        sfs = [states_by_name[n] for n in covered if n in states_by_name]

        # Breadth: an association covering more states reaches further.
        codes = [s["code"] for s in sfs]
        score = min(SRHAS_RULES["cap"], len(codes) * SRHAS_RULES["per_state_covered"])
        why = [f"covers {len(codes)} ({','.join(sorted(codes))})"] if codes else []

        # Best state signal across everything it covers.
        best = max(sfs, key=lambda s: state_score(s)[0], default=None)
        if best:
            bscore, bwhy = state_score(best)
            score += bscore
            why += bwhy

        out.append({
            "id": rec["id"],
            "name": f.get("orgName") or "(unnamed)",
            "state": ",".join(sorted(s["code"] for s in sfs))[:40],
            "score": round(score, 1),
            "why": why,
            "fields": f,
            "state_fields": best or {},
        })
    return out


# ── selection + write ─────────────────────────────────────────────────────────

def build_notes(cand: dict) -> str:
    """Why a record surfaced. RPM-only rows read exactly as before the Fire/EMS lane."""
    bits = [cand["state"]] if cand["state"] else []
    lanes = cand.get("lanes")
    if lanes is None or "RPM" in lanes:
        bits += cand["why"]
        bits.append(f"score {cand['score']:g}")
    if lanes and "Fire/EMS" in lanes:
        bits.append("Fire/EMS")
        bits += cand["fire_why"]
        bits.append(f"fire score {cand['fire_score']:g}")
    return " · ".join(b for b in bits if b)[:255]


def apply_table(table, cands: list[dict], want: int | None, min_score: float,
                dry_run: bool, fire_min: float | None = None,
                write_lanes: bool = False) -> dict:
    """Select the undecided candidates clearing a gate and sync the flag.

    A candidate clears the gate when `score >= min_score`, or, for Orgs, when its
    Fire/EMS `fire_score >= fire_min`. `want` is an optional rank cap on top of that
    gate; None means no cap, which is the default — MIN_SCORE is what decides who
    gets ticked.

    Records with a `Target Status` keep `BD Shortlisted` and `BD Shortlist Notes`
    frozen: excluded from selection and never toggled. Undecided records are
    recomputed, so the flag may go on or off. With `write_lanes` (Orgs), `BD Lanes`
    is kept current on every non-excluded record, decided or not: it says which
    lane a record fits and cannot un-target or resurface anything.
    """
    def clears(c):
        return (c["score"] >= min_score
                or (fire_min is not None and c.get("fire_score", 0) >= fire_min))

    decided, undecided = [], []
    for c in cands:
        if (c["fields"].get(OWNER_FIELD) or "").strip():
            decided.append(c)
        else:
            undecided.append(c)

    # Deterministic: score desc, then name — so reruns on unchanged data are stable.
    ranked = sorted(
        [c for c in undecided if clears(c)
         and not c.get("suppressed_by") and not c.get("excluded")],
        key=lambda c: (-best_score(c), c["name"]),
    )

    # Take in rank order, but stop any one state from crowding out the list.
    selected, per_state = [], defaultdict(int)
    for c in ranked:
        if want is not None and len(selected) >= want:
            break
        if MAX_PER_STATE and c["state"] and per_state[c["state"]] >= MAX_PER_STATE:
            continue
        selected.append(c)
        per_state[c["state"]] += 1
    selected_ids = {c["id"] for c in selected}

    if write_lanes:
        for c in cands:
            c["lanes"] = "" if c.get("excluded") else lanes_for(c)

    updates, added, removed = [], 0, 0
    for c in undecided:
        currently = bool(c["fields"].get(FLAG_FIELD))
        should = c["id"] in selected_ids
        notes = build_notes(c) if should else ""

        payload = {}
        if should and not currently:
            added += 1
        elif currently and not should:
            removed += 1
        if should != currently or (should and (c["fields"].get(NOTES_FIELD) or "") != notes):
            payload = {FLAG_FIELD: should, NOTES_FIELD: notes}
        if write_lanes and (c["fields"].get(LANES_FIELD) or "") != c["lanes"]:
            payload[LANES_FIELD] = c["lanes"]
        if payload:
            updates.append({"id": c["id"], "fields": payload})

    # Decided records: only the lane classification, never the flag or the notes.
    if write_lanes:
        for c in decided:
            if (c["fields"].get(LANES_FIELD) or "") != c["lanes"]:
                updates.append({"id": c["id"], "fields": {LANES_FIELD: c["lanes"]}})

    if updates and not dry_run:
        table.batch_update(updates)

    return {
        "selected": selected,
        "total": len(selected),
        "added": added,
        "removed": removed,
        "skipped": len(decided),
        "writes": len(updates),
    }


# ── report ────────────────────────────────────────────────────────────────────

def fire_section(selected: list[dict]) -> list[str]:
    """Report section for the Fire/EMS lane: the Orgs above that qualify through it.

    Kept as its own `##` section *after* the buyer table, because `digest.py` parses
    only "## Buyer candidates (Orgs)" up to the next `##`. Fire-lane rows are in that
    table too, so the digest's new/dropped counts include them.
    """
    fire = sorted([c for c in selected if "Fire/EMS" in (c.get("lanes") or "")],
                  key=lambda c: (-c["fire_score"], c["name"]))
    lines = [
        "## Fire / EMS lane (Orgs)",
        "",
        "Fire departments, EMS agencies, paramedic and first-responder programs, scored by",
        "the `FIRE_*` criteria in `shortlist_criteria.py`. Independent of the RPM score;",
        "these rows are also in the buyer table above.",
        "",
        f"{len(fire)} in the lane · {sum(1 for c in fire if 'RPM' not in c['lanes'])} "
        "shortlisted only because of it",
        "",
        "| # | Name | State | Fire score | Also RPM | Why |",
        "|---|---|---|---|---|---|",
    ]
    for i, c in enumerate(fire, 1):
        why = ", ".join(c["fire_why"]).replace("|", "/")
        rpm = f"yes ({c['score']:g})" if "RPM" in c["lanes"] else "—"
        lines.append(f"| {i} | {c['name'].replace('|', '/')} | {c['state']} | "
                     f"{c['fire_score']:g} | {rpm} | {why} |")
    lines.append("")
    return lines


def write_report(results: dict[str, dict], duplicates: list[dict]) -> None:
    lines = [
        "# BD lead shortlist",
        "",
        "Generated by `shortlist_leads.py` from the criteria in `shortlist_criteria.py`.",
        "Regenerated in full on every run. History is on the `reports` branch:",
        "`git log -p reports -- data/leads-shortlist.md` shows what each run changed.",
        "",
        "Records already carrying a `Target Status` are excluded: they're decided, and the",
        "script leaves them alone. Tune the weights in `shortlist_criteria.py` and re-run to",
        "reshape these lists.",
        "",
    ]

    titles = {
        "Orgs":  "Buyer candidates (Orgs)",
        "SORHS": "Connectors — State Offices of Rural Health",
        "SRHAS": "Connectors — State Rural Health Associations",
    }
    notes = {
        "Orgs":  "Derived from RHTP awardees. **No contact details exist on this table** — "
                 "finding a named human is a manual follow-up step.",
        "SORHS": "All rows carry `Email` and `Phone`, so these are directly actionable.",
        "SRHAS": "Scored on breadth of coverage plus the best state signal they reach.",
    }

    for tname in SHORTLIST_TABLES:
        res = results[tname]
        lines += [f"## {titles[tname]}", "", notes[tname], ""]
        lines.append(f"{res['total']} shortlisted · {res['skipped']} skipped (already decided)")
        lines.append("")
        lines.append("| # | Name | State | Score | Why | Lane / hook |")
        lines.append("|---|---|---|---|---|---|")
        for i, c in enumerate(res["selected"], 1):
            sf = c["state_fields"]
            hook = (sf.get("abstractOutreachHook") or sf.get("rhtpLane") or "").replace("|", "/")
            if len(hook) > 110:
                hook = hook[:107] + "…"
            why_bits = c["why"]
            if "lanes" in c and "RPM" not in c["lanes"]:
                why_bits = ["Fire/EMS"] + c["fire_why"]   # fire-lane only: its own reasons
            elif c.get("lanes") and "Fire/EMS" in c["lanes"]:
                why_bits = why_bits + ["Fire/EMS"]
            why = ", ".join(why_bits).replace("|", "/")
            name = c["name"].replace("|", "/")
            lines.append(f"| {i} | {name} | {c['state']} | {best_score(c):g} | {why} | {hook} |")
        lines.append("")
        if tname == "Orgs":
            lines += fire_section(res["selected"])

    lines += [
        "## Duplicate Orgs suppressed",
        "",
        "Same org, different spelling upstream (case, punctuation, spacing). Only one",
        "record per org is shortlisted; when one is already decided, none of its twins are.",
        "Merging them with `merge_orgs.py` would remove these rows for good.",
        "",
        f"{len(duplicates)} suppressed",
        "",
        "| Suppressed record | State | Score | Kept instead | Kept record's Target Status |",
        "|---|---|---|---|---|",
    ]
    for c in sorted(duplicates, key=lambda c: (c["state"], c["name"])):
        k = c["suppressed_by"]
        lines.append(f"| {c['name'].replace('|', '/')} | {c['state']} | {c['score']:g} | "
                     f"{k['name'].replace('|', '/')} | {k['fields'].get(OWNER_FIELD) or '—'} |")
    lines.append("")

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ── main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    dry_run = "--dry-run" in sys.argv

    at = make_api(TOKEN)
    base = at.base(BASE_ID)

    print("=" * 64)
    print("Airotone — BD lead shortlist" + ("  [DRY RUN]" if dry_run else ""))
    print("=" * 64)

    print("\n[1/4] Checking schema …")
    schemas = get_schemas()
    ensure_schema(schemas, dry_run)
    print("  ✓ required fields present")

    # In a dry run on a base that doesn't have it yet, the field isn't created, and
    # asking for a missing field 422s. Treat it as blank instead.
    has_lanes = any(f["name"] == LANES_FIELD for f in schemas["Orgs"]["fields"])

    print("\n[2/4] Loading data …")
    states = base.table("States").all(fields=[
        "code", "name", "abstractFitTier", "mentionsRespiratory",
        "mentionsRemoteMonitoring", "abstractOutreachHook", "rhtpLane",
    ])
    # Orgs and SORHS store 2-letter codes; SRHAS identifies states by full name in
    # `States Covered`. The States table is the only place both live, so it's the join
    # key for everything. (SORHS.State held full names until the 2026-08-04 rename to
    # SORHS.state, which switched it to codes.)
    states_by_code = {f["code"]: f for f in (r["fields"] for r in states) if f.get("code")}
    states_by_name = {f["name"]: f for f in (r["fields"] for r in states) if f.get("name")}

    awards_by_org = defaultdict(list)
    for r in base.table("Awards").all(
            fields=["awardeeName", "activityType", "federalAmount", "programDescription"]):
        f = r["fields"]
        awards_by_org[(f.get("awardeeName") or "").strip()].append(f)

    tables = {n: base.table(n) for n in SHORTLIST_TABLES}
    raw = {
        "Orgs":  tables["Orgs"].all(fields=["orgName", "state", FLAG_FIELD, NOTES_FIELD, OWNER_FIELD]
                                    + ([LANES_FIELD] if has_lanes else [])),
        "SORHS": tables["SORHS"].all(fields=["orgName", "state", "Email",
                                             "Contact Count", FLAG_FIELD, NOTES_FIELD, OWNER_FIELD]),
        "SRHAS": tables["SRHAS"].all(fields=["orgName", "States Covered",
                                             FLAG_FIELD, NOTES_FIELD, OWNER_FIELD]),
    }
    print(f"  states {len(states)} · orgs {len(raw['Orgs'])} · "
          f"sorhs {len(raw['SORHS'])} · srhas {len(raw['SRHAS'])}")

    print("\n[3/4] Scoring and applying …")
    cands = {
        "Orgs":  score_orgs(raw["Orgs"], states_by_code, awards_by_org),
        "SORHS": score_sorhs(raw["SORHS"], states_by_code),
        "SRHAS": score_srhas(raw["SRHAS"], states_by_name),
    }
    # Orgs only: SORHS and SRHAS were seeded by hand, one row per org.
    duplicates = mark_duplicates(cands["Orgs"])
    print(f"  duplicate guard: {len(duplicates)} Orgs suppressed as spellings of another record")
    results = {
        n: apply_table(tables[n], cands[n], COUNTS[n], MIN_SCORE[n], dry_run,
                       **({"fire_min": MIN_SCORE["Orgs_fire"], "write_lanes": True}
                          if n == "Orgs" else {}))
        for n in SHORTLIST_TABLES
    }

    print("\n[4/4] Writing report …")
    write_report(results, duplicates)
    print(f"  ✓ {os.path.relpath(REPORT_PATH, ROOT)}")

    print("\n" + "=" * 64)
    print("SUMMARY" + ("  (dry run — no writes made)" if dry_run else ""))
    print("=" * 64)
    for n in SHORTLIST_TABLES:
        r = results[n]
        print(f"  {n:<6}: {r['total']:>3} shortlisted  "
              f"(+{r['added']} new, -{r['removed']} removed, "
              f"{r['skipped']} skipped — already decided)  [{r['writes']} writes]")
    print("=" * 64)
    print(f"\nNext: work the 'Shortlist Review' view in each table and set '{OWNER_FIELD}'.")

    # Stable, machine-parseable line for automation (e.g. run_shortlist_weekly.sh
    # folding added/removed counts into its git commit message). Kept separate
    # from the human-readable summary above so a formatting change up there
    # can't silently break anything parsing this.
    print("MACHINE_SUMMARY " + " ".join(
        f"{n}:+{results[n]['added']}/-{results[n]['removed']}" for n in SHORTLIST_TABLES
    ))


# A normal run takes well under a minute; see run_guard.py and FIXES.md (2026-10-13).
MAX_RUNTIME_S = 30 * 60


if __name__ == "__main__":
    guard_run(MAX_RUNTIME_S, "shortlist_leads.py")
    main()
