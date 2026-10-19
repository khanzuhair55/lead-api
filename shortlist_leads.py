"""
Airotone — BD lead shortlisting

Scores Orgs / SORHS / SRHAS against shortlist_criteria.py, ticks `BD Shortlisted`
on everything scoring at or above that table's MIN_SCORE, and writes
data/leads-shortlist.md.

Field ownership — the rule everything else follows:
    code owns `BD Shortlisted` and `BD Shortlist Notes`
    the human owns `Target Status`
Code never writes `Target Status`, and never touches a record that has one set.
A decided record is frozen: no toggle, no note rewrite, nothing.

Undecided records are recomputed every run, so `BD Shortlisted` can go on *or off*
as criteria change. That's what makes this rerunnable rather than a one-time tag:
the review queue always reflects the criteria currently in shortlist_criteria.py.

Usage:  python shortlist_leads.py
        python shortlist_leads.py --dry-run     # report only, no Airtable writes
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

from shortlist_criteria import (
    COUNTS,
    DESCRIPTION_KEYWORDS,
    EXCLUDE_NAME_PATTERNS,
    EXCLUDE_NAME_REGEXES,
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
OWNER_FIELD = "Target Status"       # human-owned, never written here

REPORT_PATH = os.path.join(os.path.dirname(__file__), "data", "leads-shortlist.md")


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

    for name in SHORTLIST_TABLES:
        have = {f["name"] for f in schemas[name]["fields"]}
        if NOTES_FIELD in have:
            continue
        if dry_run:
            print(f"  … would create '{name}.{NOTES_FIELD}' (dry run)")
            continue
        r = requests.post(
            f"{META_BASE}/{schemas[name]['id']}/fields",
            headers=HEADERS,
            json={"name": NOTES_FIELD, "type": "singleLineText"},
            timeout=30,
        )
        if r.status_code == 200:
            print(f"  ✓ created '{name}.{NOTES_FIELD}'")
        else:
            print(f"  ✗ failed creating '{name}.{NOTES_FIELD}': {r.status_code} {r.text[:120]}")
            sys.exit(1)


# ── scoring helpers ───────────────────────────────────────────────────────────

def label_for(pattern: str) -> str:
    """Readable tag from a keyword regex, so notes stay legible when criteria change.

    Derived rather than mapped, so editing DESCRIPTION_KEYWORDS can't leave a stale
    label behind. r"respiratory|pulmonar" -> "respiratory"; r"\\bcopd\\b" -> "copd".
    """
    first = pattern.split("|")[0]
    cleaned = re.sub(r"\\b|\\s\+|[()?]", " ", first)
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
            keeper = sorted(members, key=lambda c: (-c["score"], c["id"]))[0]
            losers = [c for c in members if c is not keeper]
        for c in losers:
            c["suppressed_by"] = keeper
            suppressed.append(c)
    return suppressed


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
    return out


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
    bits = [cand["state"]] if cand["state"] else []
    bits += cand["why"]
    bits.append(f"score {cand['score']:g}")
    return " · ".join(b for b in bits if b)[:255]


def apply_table(table, cands: list[dict], want: int | None, min_score: float,
                dry_run: bool) -> dict:
    """Select the undecided candidates scoring >= `min_score` and sync the flag.

    `want` is an optional rank cap on top of that gate; None means no cap, which is
    the default — MIN_SCORE is what decides who gets ticked.

    Records with a `Target Status` are frozen: excluded from selection and never
    written to. Undecided records are recomputed, so the flag may go on or off.
    """
    decided, undecided = [], []
    for c in cands:
        if (c["fields"].get(OWNER_FIELD) or "").strip():
            decided.append(c)
        else:
            undecided.append(c)

    # Deterministic: score desc, then name — so reruns on unchanged data are stable.
    ranked = sorted(
        [c for c in undecided if c["score"] >= min_score
         and not c.get("suppressed_by") and not c.get("excluded")],
        key=lambda c: (-c["score"], c["name"]),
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

    updates, added, removed = [], 0, 0
    for c in undecided:
        currently = bool(c["fields"].get(FLAG_FIELD))
        should = c["id"] in selected_ids
        notes = build_notes(c) if should else ""

        if should and not currently:
            added += 1
        elif currently and not should:
            removed += 1
        elif should and currently and (c["fields"].get(NOTES_FIELD) or "") == notes:
            continue          # already correct — no write
        elif not should and not currently:
            continue          # nothing to do

        payload = {FLAG_FIELD: should, NOTES_FIELD: notes}
        updates.append({"id": c["id"], "fields": payload})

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
            why = ", ".join(c["why"]).replace("|", "/")
            name = c["name"].replace("|", "/")
            lines.append(f"| {i} | {name} | {c['state']} | {c['score']:g} | {why} | {hook} |")
        lines.append("")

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
        "Orgs":  tables["Orgs"].all(fields=["orgName", "state", FLAG_FIELD, NOTES_FIELD, OWNER_FIELD]),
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
        n: apply_table(tables[n], cands[n], COUNTS[n], MIN_SCORE[n], dry_run)
        for n in SHORTLIST_TABLES
    }

    print("\n[4/4] Writing report …")
    write_report(results, duplicates)
    print(f"  ✓ {os.path.relpath(REPORT_PATH, os.path.dirname(__file__))}")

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
