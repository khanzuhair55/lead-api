"""
Delete Airtable Award records that RCJ has replaced under a new id.

    python prune_awards.py --generate    # derive the plan from RCJ + Airtable
    python prune_awards.py               # dry run against the plan, writes nothing
    python prune_awards.py --apply       # execute

`sync.py` only upserts; it has no delete path. So when RCJ reissues an award under a
new id — as it did for Utah, and on 2026-08-31 for Alaska — the sync adds the new
record and keeps the old one, leaving two rows for one real award. `score_orgs()` sums
award amounts per org, so the duplicate inflates the amount signal and the shortlist
ranking.

`KNOWN_DUPLICATE_AWARD_IDS` cannot fix this. That skiplist filters the RCJ *payload*,
and a superseded id is by definition no longer in the payload.

Selection is on **positive supersession, never absence**. RCJ's award count swings by
hundreds within a single day (1308 at 07:00 UTC on 2026-08-31, 1517 that afternoon,
and one earlier run logged a delta of -124), so a record missing from one pull is not
evidence it is dead — it may well be back by the next run. Deleting on absence would
churn the base and delete live records the next sync recreates.

The rule instead:

    group Airtable orphans (ids RCJ no longer returns) by (awardeeName, federalAmount)
    group everything RCJ *does* return by the same signature
    a group is superseded only when both sides are non-empty AND the counts balance

Counts balancing is what makes this safe without pairing individual records. Several
Alaska awardees hold multiple awards at identical amounts, so any old->new pairing is
arbitrary; balance sidesteps it — N dead out, N live in. An unbalanced group means we
do not understand what happened, so it is left alone.

Matching against everything RCJ returns, rather than only the ids not yet imported,
means this works whether it runs before or after the sync ingests the replacements.

programDescription is deliberately NOT a gate: RCJ rewrote the descriptions along with
the ids, so 0 of 152 match exactly. The description *title* is carried into the plan
as review evidence only. activityType is no use either — it matches on 0 of 152.
"""

import argparse
import collections
import datetime
import json
import os
import sys

from dotenv import load_dotenv
from airtable_client import make_api

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sync  # noqa: E402

load_dotenv()

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLAN = os.path.join(HERE, "data", "award-prune-plan-2026-08-31.json")

FIELDS = ["id", "state", "awardeeName", "federalAmount", "programDescription",
          "activityType", "fiscalYear"]


def signature(f: dict) -> tuple:
    return ((f.get("awardeeName") or "").strip(), f.get("federalAmount"))


def title_of(description: str | None) -> str:
    """The leading title of a programDescription, before RCJ's trailing detail.

    RCJ formats these as "Title — place — entity type" or "Title: detail". When it
    reissues an award it keeps the title and rewrites the tail, so the title is the
    part worth showing a human for review.
    """
    d = (description or "").strip()
    for sep in ("—", " - ", ":"):
        if sep in d:
            return d.split(sep)[0].strip()
    return d[:80].strip()


def load_state():
    """Return (airtable_table, {rcj_id: award}, {airtable_rec_id: record})."""
    api = make_api(os.environ["AIRTABLE_TOKEN"])
    table = api.table(os.environ["AIRTABLE_BASE_ID"], "Awards")
    raw = sync.pull_awards()
    rcj = {a.get("id"): a for a in raw if a.get("id") not in sync.KNOWN_DUPLICATE_AWARD_IDS}
    at = {r["id"]: r for r in table.all(fields=FIELDS)}
    return table, rcj, at


def superseded(rcj: dict, at: dict) -> tuple[list[dict], list[str]]:
    """Airtable records RCJ has replaced. Returns (entries, skipped_notes)."""
    rcj_ids = set(rcj)
    orphans = [r for r in at.values() if (r["fields"].get("id") or "") not in rcj_ids]

    orphan_by_sig = collections.defaultdict(list)
    for r in orphans:
        orphan_by_sig[signature(r["fields"])].append(r)
    rcj_by_sig = collections.defaultdict(list)
    for a in rcj.values():
        rcj_by_sig[signature(a)].append(a)

    entries, skipped = [], []
    for sig, dead in sorted(orphan_by_sig.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        live = rcj_by_sig.get(sig, [])
        if not live:
            continue  # no replacement — absence alone is never enough
        if len(live) != len(dead):
            skipped.append(f"{sig[0]!r} ${sig[1]}: {len(dead)} dead vs {len(live)} live "
                           f"— counts do not balance, left alone")
            continue
        for old, new in zip(dead, live):
            f = old["fields"]
            told, tnew = title_of(f.get("programDescription")), title_of(new.get("programDescription"))
            entries.append({
                "record_id":     old["id"],
                "old_award_id":  f.get("id"),
                "new_award_id":  new.get("id"),
                "awardeeName":   f.get("awardeeName"),
                "federalAmount": f.get("federalAmount"),
                "state":         f.get("state"),
                "old_title":     told,
                "new_title":     tnew,
                "title_match":   told.lower() == tnew.lower() and bool(told),
            })
    return entries, skipped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=DEFAULT_PLAN)
    ap.add_argument("--generate", action="store_true")
    ap.add_argument("--apply", action="store_true")
    # Balanced counts are necessary but not sufficient. Two genuinely different awards
    # to one awardee can share an amount: OHCA has an $800,000 community care referral
    # platform AND an $800,000 maternal remote-monitoring award, and this rule pairs
    # them. Restricting to states whose supersession has actually been reviewed is what
    # keeps that from deleting a live record. Widen only after reviewing the candidates.
    ap.add_argument("--states", default="AK",
                    help="comma-separated states to include, or ALL (default: AK)")
    args = ap.parse_args()

    table, rcj, at = load_state()
    print(f"Airtable Awards {len(at)}   RCJ returns {len(rcj)} (after skiplist)")

    entries, skipped = superseded(rcj, at)
    for note in skipped:
        print(f"  skipped: {note}")

    if args.states.strip().upper() != "ALL":
        allowed = {s.strip().upper() for s in args.states.split(",") if s.strip()}
        held = [e for e in entries if (e["state"] or "").upper() not in allowed]
        entries = [e for e in entries if (e["state"] or "").upper() in allowed]
        if held:
            by_state = collections.Counter(e["state"] for e in held)
            print(f"  held back by --states {args.states}: {len(held)} "
                  f"({dict(by_state)}) — unreviewed, see data/award-prune-review-*.md")

    if args.generate:
        plan = {
            "created": datetime.datetime.now().isoformat(),
            "criterion": "Airtable award whose id RCJ no longer returns, whose "
                         "(awardeeName, federalAmount) matches RCJ-returned awards with "
                         "balanced counts. Never absence alone — RCJ's count moves by "
                         "hundreds within a day.",
            "airtable_awards_at_generation": len(at),
            "rcj_awards_at_generation": len(rcj),
            "entries": entries,
        }
        with open(args.plan, "w") as fh:
            json.dump(plan, fh, indent=2, ensure_ascii=False)
        by_state = collections.Counter(e["state"] for e in entries)
        print(f"\n✓ wrote {args.plan}")
        print(f"  {len(entries)} records, by state: {dict(by_state)}")
        print(f"  description title matches: {sum(1 for e in entries if e['title_match'])}"
              f" of {len(entries)}")
        return

    with open(args.plan) as fh:
        plan = json.load(fh)
    planned = {e["record_id"] for e in plan["entries"]}

    # Re-derive rather than trusting the stored plan: RCJ moves through the day, so a
    # record that looked superseded when the plan was written may not be any more.
    live_ids = {e["record_id"] for e in entries}
    stale_plan = planned - live_ids
    newly_eligible = live_ids - planned
    doomed = [e for e in entries if e["record_id"] in planned]

    print(f"\nplan lists {len(planned)}   still superseded now {len(doomed)}")
    if stale_plan:
        print(f"  ⚠ {len(stale_plan)} in the plan no longer qualify — skipping them:")
        for rid in list(stale_plan)[:10]:
            print(f"      {rid}")
    if newly_eligible:
        print(f"  note: {len(newly_eligible)} newly superseded since the plan was "
              f"written; re-run --generate to include them")

    by_state = collections.Counter(e["state"] for e in doomed)
    print(f"  by state: {dict(by_state)}")
    print(f"  title matches: {sum(1 for e in doomed if e['title_match'])} of {len(doomed)}")
    for e in doomed[:5]:
        print(f"    {e['awardeeName']!r} ${e['federalAmount']:,}")
        print(f"        {e['old_award_id']} -> {e['new_award_id']}   title_match={e['title_match']}")

    if not args.apply:
        print("\nDry run. Re-run with --apply to delete.")
        return

    if not doomed:
        print("\nNothing to do.")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(HERE, "data", f"award-prune-backup-{stamp}.json")
    with open(backup, "w") as fh:
        json.dump({"created": datetime.datetime.now().isoformat(),
                   "plan": os.path.basename(args.plan),
                   "deleted": [at[e["record_id"]] for e in doomed]}, fh, indent=2,
                  ensure_ascii=False)
    print(f"\nbackup: {backup}")

    ids = [e["record_id"] for e in doomed]
    for i in range(0, len(ids), 10):
        table.batch_delete(ids[i:i + 10])
    print(f"✓ deleted {len(ids)} superseded award record(s)")
    print("Orgs.linkedAwards drops the links automatically; the next sync recomputes "
          "awardCount from the payload.")


if __name__ == "__main__":
    main()
