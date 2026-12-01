"""One-off: download federal fire grant awards from USAspending (free, no key).

Covers FEMA's Assistance to Firefighters Grants (CFDA 97.044, which also carries Fire
Prevention & Safety awards) and SAFER staffing grants (97.083). The output is joined to the
fire leads by `enrich_fire_leads.py` as a buying signal: a department that recently won
equipment money has budget and has already been through procurement.

Awards are recorded under the *recipient*, which is usually the city or county
("CITY OF MIAMI", "ORANGE COUNTY, FLORIDA"), not the fire department, and sometimes a fire
district in its own right.

The program year comes from the award ID (EMW-2023-FG-04803 -> FY2023, FG = AFG). That is
used rather than the action date, because a grant's dates can run years past its round.

    python scripts/oneoff/fetch_fire_grants.py                 # states in the fire leads
    python scripts/oneoff/fetch_fire_grants.py --states FL GA  # just these
"""

import argparse
import csv
import os
import re
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import SEEDS  # noqa: E402

URL = "https://api.usaspending.gov/api/v2/search/spending_by_award/"
OUT = os.path.join(SEEDS, "usfa-afg-safer-awards-2026-12-01.csv")
PROGRAMS = ["97.044", "97.083"]
FIRST_FY = 2022


def program(cfda, code):
    """The CFDA number decides the program. The award-ID code is not reliable: SAFER awards
    use FF, and 47 IDs coded FG or FP sit under 97.083."""
    if cfda == "97.083":
        return "SAFER"
    return "FP&S" if code == "FP" else "AFG"

FIELDS = ["Award ID", "Recipient Name", "Recipient UEI", "Award Amount", "Start Date",
          "CFDA Number", "Description", "recipient_location_state_code"]
# The states of the 100 fire leads (2026-11-23 batches).
LEAD_STATES = ["FL", "NY", "CA", "TN", "TX", "KY", "NJ", "AZ", "AL", "WI", "GA", "MA", "IL",
               "OH", "UT"]
ID_RE = re.compile(r"^EMW-(\d{4})-([A-Z]{2})-")


def fetch_state(session, state):
    rows, page = [], 1
    while True:
        body = {
            "filters": {
                "award_type_codes": ["02", "03", "04", "05"],
                "program_numbers": PROGRAMS,
                # Start a year early: a round's awards can be made in the next fiscal year.
                "time_period": [{"start_date": f"{FIRST_FY - 1}-10-01",
                                 "end_date": time.strftime("%Y-%m-%d")}],
                "recipient_locations": [{"country": "USA", "state": state}],
            },
            "fields": FIELDS, "page": page, "limit": 100,
            "sort": "Award Amount", "order": "desc",
        }
        r = session.post(URL, json=body, timeout=(10, 60))
        r.raise_for_status()
        d = r.json()
        rows.extend(d["results"])
        if not d["page_metadata"]["hasNext"]:
            return rows
        page += 1
        time.sleep(0.3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--states", nargs="+", default=LEAD_STATES)
    args = ap.parse_args()

    out, skipped = [], 0
    with requests.Session() as s:
        for st in args.states:
            got = fetch_state(s, st)
            kept = 0
            for a in got:
                m = ID_RE.match(a["Award ID"] or "")
                if not m or int(m.group(1)) < FIRST_FY:
                    skipped += 1
                    continue
                out.append({
                    "state": a["recipient_location_state_code"] or st,
                    "recipient": a["Recipient Name"], "uei": a["Recipient UEI"] or "",
                    "award_id": a["Award ID"], "program_fy": m.group(1),
                    "program": program(a["CFDA Number"], m.group(2)),
                    "amount": f"{a['Award Amount']:.2f}", "start_date": a["Start Date"],
                    "cfda": a["CFDA Number"],
                })
                kept += 1
            print(f"{st}: {len(got)} awards returned, {kept} kept (FY{FIRST_FY}+)")

    ids = [r["award_id"] for r in out]
    assert len(ids) == len(set(ids)), "duplicate award id across states"
    out.sort(key=lambda r: (r["state"], r["recipient"], r["program_fy"]))
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} awards -> {os.path.relpath(OUT)} ({skipped} older rounds skipped)")


if __name__ == "__main__":
    main()
