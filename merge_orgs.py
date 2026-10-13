"""
Apply a reviewed Orgs merge plan: fold duplicate records into a keeper, then delete them.

    python merge_orgs.py                      # dry run — prints the plan, writes nothing
    python merge_orgs.py --apply              # execute
    python merge_orgs.py --plan other.json    # use a different plan file

Default plan: data/org-merge-plan-2026-08-31.json, generated from the triage in
data/org-triage-2026-08-31.md. Read the plan before applying it — deletion is permanent.

For each group the script moves the absorbed records' `orgKeys` and `linkedAwards` onto
the keeper, recomputes `awardCount`, optionally renames the keeper, and only then deletes
the absorbed records. Order matters: `orgKeys` is what identifies a record to sync.py, so
deleting a record before its keys are on the keeper means the next sync recreates it —
the exact loop this whole exercise exists to close (see FIXES.md, 2026-08-24).

What it will not do:
  * write `Target Status` — human-owned, never touched by any script
  * write `BD Shortlisted` / `BD Shortlist Notes` — code-owned but frozen on decided
    records; shortlist_leads.py regenerates them on its own terms
  * delete a keeper, or delete anything not named in the plan
  * proceed at all if the plan is internally inconsistent (see validate())

Every deleted record is written to a timestamped backup JSON first.
"""

import argparse
import datetime
import json
import os
import sys

from dotenv import load_dotenv
from airtable_client import make_api

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sync import ORG_KEYS_FIELD, parse_org_keys  # noqa: E402

load_dotenv()

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLAN = os.path.join(HERE, "data", "org-merge-plan-2026-08-31.json")


def validate(groups: list[dict]) -> list[str]:
    """Structural checks. A plan that fails any of these is not applied at all."""
    problems = []
    seen: dict[str, str] = {}
    keepers = {g["keep"] for g in groups}
    for g in groups:
        if not g.get("absorb"):
            problems.append(f"{g['keep']}: group has nothing to absorb")
        for rid in [g["keep"], *g["absorb"]]:
            if rid in seen and seen[rid] != g["keep"]:
                problems.append(f"{rid} appears in two groups ({seen[rid]} and {g['keep']})")
            seen[rid] = g["keep"]
        for rid in g["absorb"]:
            if rid in keepers:
                problems.append(f"{rid} is absorbed by {g['keep']} but is a keeper elsewhere")
            if rid == g["keep"]:
                problems.append(f"{g['keep']} absorbs itself")
    return problems


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=DEFAULT_PLAN)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    with open(args.plan) as fh:
        plan = json.load(fh)
    groups = plan["groups"]

    problems = validate(groups)
    if problems:
        print("Plan is inconsistent — nothing applied.\n")
        for p in problems:
            print(f"  ✗ {p}")
        sys.exit(1)

    api = make_api(os.environ["AIRTABLE_TOKEN"])
    tbl = api.table(os.environ["AIRTABLE_BASE_ID"], "Orgs")
    live = {r["id"]: r for r in tbl.all(
        fields=["orgName", ORG_KEYS_FIELD, "linkedAwards", "awardCount", "Target Status"])}

    updates, doomed, notes = [], [], []
    for g in groups:
        keep_id = g["keep"]
        if keep_id not in live:
            notes.append(f"SKIP {keep_id} — keeper no longer exists")
            continue
        present = [r for r in g["absorb"] if r in live]
        if not present:
            notes.append(f"skip {keep_id} — already merged, nothing left to absorb")
            continue

        kf = live[keep_id]["fields"]
        keys = list(parse_org_keys(kf.get(ORG_KEYS_FIELD)))
        awards = list(kf.get("linkedAwards", []))
        for rid in present:
            af = live[rid]["fields"]
            for k in parse_org_keys(af.get(ORG_KEYS_FIELD)):
                if k not in keys:
                    keys.append(k)
            for a in af.get("linkedAwards", []):
                if a not in awards:
                    awards.append(a)
            ts = (af.get("Target Status") or "").strip()
            if ts and ts != (kf.get("Target Status") or "").strip():
                notes.append(f"NOTE {rid} carries Target Status {ts!r}, keeper "
                             f"{keep_id} has {(kf.get('Target Status') or '')!r} — "
                             f"keeper's decision stands")

        fields = {ORG_KEYS_FIELD: "\n".join(keys),
                  "linkedAwards": sorted(awards),
                  "awardCount": len(awards)}
        if g.get("rename"):
            fields["orgName"] = g["rename"]
        updates.append({"id": keep_id, "fields": fields})
        doomed.extend(present)

        label = (kf.get("orgName") or "")[:52]
        arrow = f" → rename {g['rename']!r}" if g.get("rename") else ""
        print(f"{keep_id}  {label!r}{arrow}")
        print(f"    keys {len(parse_org_keys(kf.get(ORG_KEYS_FIELD)))} → {len(keys)}   "
              f"awards {len(kf.get('linkedAwards', []))} → {len(awards)}   "
              f"absorbing {len(present)}")
        if g.get("note"):
            print(f"    note: {g['note']}")

    # Records with nothing worth folding anywhere: stranded aggregates and pools. They
    # are only safe to delete because their orgKeys is empty — RCJ no longer sends the
    # name, so the sync cannot recreate them. A keyed aggregate must NOT go here: delete
    # one and the next sync just makes it again. Exclude those in shortlist_criteria.py
    # instead, which is the real fix.
    for rid in plan.get("delete_only", []):
        if rid not in live:
            notes.append(f"skip {rid} — already gone")
            continue
        f = live[rid]["fields"]
        if parse_org_keys(f.get(ORG_KEYS_FIELD)):
            notes.append(f"REFUSED {rid} — has orgKeys, the sync would recreate it")
            continue
        if (f.get("Target Status") or "").strip():
            notes.append(f"REFUSED {rid} — carries a Target Status")
            continue
        doomed.append(rid)
        print(f"{rid}  delete-only  {(f.get('orgName') or '')[:60]!r}")

    for n in notes:
        print(f"  {n}")
    print(f"\ngroups to apply: {len(updates)}   records to delete: {len(doomed)}")

    if not args.apply:
        print("\nDry run. Re-run with --apply to write.")
        return

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = os.path.join(HERE, "data", f"org-merge-backup-{stamp}.json")
    with open(backup_path, "w") as fh:
        json.dump({"created": datetime.datetime.now().isoformat(),
                   "plan": os.path.basename(args.plan),
                   "deleted": [live[r] for r in doomed]}, fh, indent=2)
    print(f"\nbackup: {backup_path}")

    # Keys first, deletion second — never the other way round.
    tbl.batch_update(updates)
    print(f"✓ merged {len(updates)} keeper(s)")
    for i in range(0, len(doomed), 10):
        tbl.batch_delete(doomed[i:i + 10])
    print(f"✓ deleted {len(doomed)} record(s)")


if __name__ == "__main__":
    main()
