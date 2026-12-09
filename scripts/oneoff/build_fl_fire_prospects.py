"""One-off: Florida fire departments with 50+ career firefighters, as a prospect list (2026-12-09).

From FEMA's National Fire Department Registry (`data/seeds/usfa-registry-national-2026-11-19.csv`;
the "USFA National Directory List - Sorted.xlsx" handed over on 2026-12-09 holds the same 389
Florida rows). Joined to federal fire grants since FY2022 and flagged where a person from the
department is already a Lead in Salesforce. No people yet: finding chiefs and emails is a
later, paid step. Nothing is written to Salesforce or Airtable.

Decisions (owner, 2026-12-09):
- "Over 50" means 50 or more (one row, Homestead AFB, sits at exactly 50; the career count
  is a column, so it can be filtered out).
- Departments already holding a Lead stay in the list, flagged, and are left out of any push.
- Non-local departments (military, NASA, airport, tribal, state/contract districts) stay in,
  with `local_dept = no`.

Registry counts are self-reported and can lag a few years; a 0 can mean "not reported".

    python scripts/oneoff/build_fl_fire_prospects.py
"""

import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402

OUT = os.path.join(EXPORTS, "fl-fire-depts-50plus-2026-12-09.csv")
MIN_CAREER = 50

COLUMNS = [
    "rank", "dept_name", "career_ff", "volunteer_ff", "civilian_staff", "stations",
    "size_tier", "dept_type", "org_type", "local_dept",
    "hq_street", "hq_city", "hq_zip", "county", "hq_phone", "website",
    "fed_grants", "fed_grant_total", "fed_grant_latest_fy", "fed_grant_recipient",
    "already_in_salesforce", "existing_leads", "proposed_sf_key", "fdid",
]


def existing_leads_by_fdid():
    """FDID -> ["FFCA booth: Ocoee Fire Department (ffca2026:...)", ...] from the 2026-11-23
    batch, the only fire leads pushed so far."""
    out = defaultdict(list)
    with open(ef.OUT_FULL, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["fdid"] and r["state"] == "Florida":
                out[r["fdid"]].append(f"{r['source']}: {r['company']} ({r['sf_key']})")
    return out


def main():
    by_core, by_fdid = ef.load_registry()
    grants = ef.load_grants()
    have = existing_leads_by_fdid()

    fl = [r for (st, _), r in by_fdid.items()
          if st == "FL" and int(r["Active Firefighters - Career"] or 0) >= MIN_CAREER]
    fl.sort(key=lambda r: (-int(r["Active Firefighters - Career"] or 0), r["Fire dept name"]))

    rows = []
    for i, r in enumerate(fl, 1):
        g = ef.grant_cols(ef.grant_match(r["Fire dept name"], r, "FL", grants))
        street = ", ".join(x for x in (r["HQ addr1"], r["HQ addr2"]) if x)
        leads = have.get(r["FDID"], [])
        rows.append({
            "rank": i, "dept_name": r["Fire dept name"],
            "career_ff": r["Active Firefighters - Career"],
            "volunteer_ff": ef.num(r["Active Firefighters - Volunteer"]),
            "civilian_staff": ef.num(r["Non-Firefighting - Civilian"], zero_is_blank=True),
            "stations": r["Number Of Stations"], "size_tier": ef.size_tier(r),
            "dept_type": r["Dept Type"], "org_type": r["Organization Type"],
            "local_dept": "yes" if r["Organization Type"].startswith("Local") else "no",
            "hq_street": street, "hq_city": r["HQ city"], "hq_zip": r["HQ zip"],
            "county": r["County"], "hq_phone": r["HQ phone"], "website": r["Website"],
            **g,
            "already_in_salesforce": "yes" if leads else "no",
            "existing_leads": " | ".join(leads),
            "proposed_sf_key": f"usfa:FL:{r['FDID']}", "fdid": r["FDID"],
        })

    keys = [r["fdid"] for r in rows]
    assert len(keys) == len(set(keys)), "duplicate FDID"
    stale = set(have) - set(keys)
    # A lead's department may have <50 career firefighters; that's fine, just report it.
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    n = len(rows)
    print(f"{n} Florida departments with {MIN_CAREER}+ career firefighters -> {os.path.relpath(OUT)}")
    print(f"  already in Salesforce {sum(r['already_in_salesforce'] == 'yes' for r in rows)}; "
          f"new {sum(r['already_in_salesforce'] == 'no' for r in rows)}")
    print(f"  local {sum(r['local_dept'] == 'yes' for r in rows)}; "
          f"other {sum(r['local_dept'] == 'no' for r in rows)}")
    print(f"  with website {sum(bool(r['website']) for r in rows)}; "
          f"with HQ phone {sum(bool(r['hq_phone']) for r in rows)}; "
          f"with federal grants {sum(bool(r['fed_grants']) for r in rows)}")
    print(f"  existing FL leads whose department is under {MIN_CAREER} career: {len(stale)}")


if __name__ == "__main__":
    main()
