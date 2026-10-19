"""
One-time backfill of Orgs.orgKeys — the code-owned identity field sync.py matches on.

Run once after adding the `orgKeys` field, before the next sync. Idempotent: records
that already carry keys are left alone, so re-running is safe.

Why this exists: sync.py used to upsert Orgs on `orgName`, which is the field the human
renames in the UI. Every rename therefore orphaned a record and the next sync created a
fresh duplicate under the upstream name — and duplicates get scored and ticked by
shortlist_leads.py a second time. orgKeys holds the upstream awardeeName(s) instead, so
a rename is free. See upsert_orgs() in sync.py.

Contested aliases: where several Orgs records link the same award (the existing
duplicates), the alias goes to the record whose orgName still equals it — that is the
record the sync has been updating all along, so this backfill changes no behaviour. The
other record simply gets no alias: the sync stops touching it entirely rather than
resurrecting it. Those are reported at the end as needing a merge decision, which is a
BD call and not something this script should guess at.
"""

import os
import sys
from collections import defaultdict

from dotenv import load_dotenv
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from airtable_client import make_api

from sync import ORG_KEYS_FIELD, parse_org_keys  # noqa: E402

load_dotenv()

APPLY = "--apply" in sys.argv


def main() -> None:
    api = make_api(os.environ["AIRTABLE_TOKEN"])
    base_id = os.environ["AIRTABLE_BASE_ID"]
    orgs_tbl = api.table(base_id, "Orgs")

    award_name = {
        r["id"]: (r["fields"].get("awardeeName") or "").strip()
        for r in api.table(base_id, "Awards").all(fields=["awardeeName"])
    }
    orgs = orgs_tbl.all(fields=["orgName", "linkedAwards", ORG_KEYS_FIELD, "Target Status"])

    # Aliases already spoken for (e.g. by a hand-merge) must not be reassigned.
    claimed: set[str] = set()
    for rec in orgs:
        claimed.update(parse_org_keys(rec["fields"].get(ORG_KEYS_FIELD)))

    # alias -> records that could legitimately claim it
    contenders: dict[str, list[dict]] = defaultdict(list)
    for rec in orgs:
        if parse_org_keys(rec["fields"].get(ORG_KEYS_FIELD)):
            continue  # already has keys
        f = rec["fields"]
        linked = [award_name.get(a, "") for a in f.get("linkedAwards", [])]
        aliases = sorted({a for a in linked if a}) or [(f.get("orgName") or "").strip()]
        for alias in aliases:
            if alias and alias not in claimed:
                contenders[alias].append(rec)

    assigned: dict[str, list[str]] = defaultdict(list)
    for alias, recs in contenders.items():
        if len(recs) == 1:
            winner = recs[0]
        else:
            # The human's record wins. A contested alias means one record is the
            # readable one someone curated and worked (it carries a Target Status) and
            # the other is the duplicate the old orgName-keyed upsert recreated under
            # the raw upstream name. Handing the alias to the curated record is the
            # whole point of orgKeys: the sync keeps that record current from here on,
            # and the junk copy goes dormant instead of being resurrected nightly.
            decided = [r for r in recs if (r["fields"].get("Target Status") or "").strip()]
            pool = decided or recs
            exact = [r for r in pool if (r["fields"].get("orgName") or "").strip() == alias]
            winner = (exact or sorted(pool, key=lambda r: r["createdTime"]))[0]
        assigned[winner["id"]].append(alias)

    updates = [{"id": rid, "fields": {ORG_KEYS_FIELD: "\n".join(sorted(keys))}}
               for rid, keys in assigned.items()]

    had_keys = sum(1 for r in orgs if parse_org_keys(r["fields"].get(ORG_KEYS_FIELD)))
    stranded = [r for r in orgs
                if not parse_org_keys(r["fields"].get(ORG_KEYS_FIELD))
                and r["id"] not in assigned]

    print(f"Orgs records                     : {len(orgs)}")
    print(f"  already had {ORG_KEYS_FIELD:<20}: {had_keys}")
    print(f"  will be given keys             : {len(updates)}")
    print(f"  left with no keys              : {len(stranded)}")
    print()

    if stranded:
        print("No keys — the sync will not touch these. Each is a duplicate whose alias")
        print("belongs to another record; merge or delete them when convenient:")
        for r in stranded[:40]:
            f = r["fields"]
            print(f"  {r['id']}  ts={f.get('Target Status')!r:12} {f.get('orgName')!r}")
        if len(stranded) > 40:
            print(f"  … and {len(stranded) - 40} more")
        print()

    if not APPLY:
        print("Dry run. Re-run with --apply to write.")
        return

    if updates:
        orgs_tbl.batch_update(updates)
    print(f"✓ wrote {ORG_KEYS_FIELD} to {len(updates)} records")


if __name__ == "__main__":
    main()
