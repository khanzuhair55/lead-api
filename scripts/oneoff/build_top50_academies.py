"""One-off: the Top 50 Firefighter I & II academies nationwide, as a prospect list (2026-12-09).

Source: `data/seeds/top50-ff12-academies-2026-11-09.xlsx` ("Top50_FF1-2_Academies_RPM_Prospects",
compiled 2026-11-09 from public web sources; its Methodology sheet explains the ranking:
reach, graduate volume, accreditation; tiers A/B/C). This script does not re-rank or research
anything. It normalises the sheet into a CSV and adds:

- `already_in_salesforce` / `existing_lead`: academies that already have a Lead. Pinned by
  rank in `IN_SALESFORCE` (checked by hand 2026-12-09) and asserted against the 2026-11-23
  fire-leads export, so a stale key fails loudly. Owner's decision: keep them, flag them,
  leave them out of any push.
- Registry size for department-run academies (career firefighters, stations), joined on
  department name + state; a tie or a miss stays blank.
- `proposed_sf_key` = `top50:<slug>` for a later upsert.

No Firecrawl, no Salesforce, no Airtable.

    python scripts/oneoff/build_top50_academies.py
"""

import csv
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS, SEEDS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402

SEED = os.path.join(SEEDS, "top50-ff12-academies-2026-11-09.xlsx")
OUT = os.path.join(EXPORTS, "top50-ff-academies-2026-12-09.csv")

# rank -> existing Salesforce Lead key (sf_key in fire-leads-enriched-2026-11-23.csv)
IN_SALESFORCE = {
    3: "websignup:20261017T162851Z",                                       # FDNY (sign-up)
    10: "flacademy:florida-state-fire-college-bureau-of-fire-standards-training",
    41: "flacademy:valencia-college-fire-rescue-institute",
    43: "flacademy:miami-dade-college-fire-academy",
    44: "flacademy:palm-beach-state-college-fire-academy",
}
# Department-run academies the name rule can't place: rank -> (FDID, state). By hand.
DEPT_FDID = {
    3: ("31000", "NY"),        # FDNY
    18: ("19110", "CA"),       # Los Angeles County Fire Department ("LA County")
    19: ("19105", "CA"),       # Los Angeles Fire Department ("LA" doesn't match the name)
    27: ("05900", "VA"),       # Fairfax County Fire and Rescue Department
    30: ("DH807", "TX"),       # Dallas Fire Department (ties with DFW Airport on "dallas")
}

SHEET_COLS = {  # sheet header -> CSV column
    "Rank": "rank", "Tier": "tier", "Academy / Program": "academy", "Type": "type",
    "City": "city", "State": "state", "Program Lead": "program_lead", "Title / Role": "title",
    "Email": "email", "Phone": "phone", "Address": "address", "Website": "website",
    "Size / Volume Indicators": "size_volume", "Accreditation": "accreditation",
    "Contact Confidence": "contact_confidence", "Outreach Notes": "outreach_notes",
    "Source": "source",
}
COLUMNS = list(SHEET_COLS.values()) + [
    "lead_name_published", "dept_career_ff", "dept_stations", "dept_registry_name",
    "already_in_salesforce", "existing_lead", "proposed_sf_key",
]


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def sheet_rows():
    wb = openpyxl.load_workbook(SEED, read_only=True, data_only=True)
    ws = wb["Top 50 Academies"]
    it = ws.iter_rows(values_only=True)
    hdr = [str(h).strip() if h else "" for h in next(it)]
    links = {}
    # The "Source" cell is a hyperlink labelled "Source"; keep the URL, not the label.
    wb_full = openpyxl.load_workbook(SEED, data_only=True)
    ws_full = wb_full["Top 50 Academies"]
    src_col = hdr.index("Source") + 1
    for row in ws_full.iter_rows(min_row=2):
        cell = row[src_col - 1]
        if cell.hyperlink and row[0].value is not None:
            links[int(row[0].value)] = cell.hyperlink.target
    out = []
    for r in it:
        if r[0] is None:
            continue
        d = {SHEET_COLS[h]: ("" if v is None else str(v).strip()) for h, v in zip(hdr, r)
             if h in SHEET_COLS}
        d["rank"] = str(int(float(d["rank"])))
        d["source"] = links.get(int(d["rank"]), d["source"] if d["source"] != "Source" else "")
        out.append(d)
    return out


def dept_registry(row, by_core, by_fdid):
    """Registry row for a department-run academy: the part of the name before " - " or "(",
    matched on core name + state; unique hits only."""
    rank = int(row["rank"])
    if rank in DEPT_FDID:
        fdid, st = DEPT_FDID[rank]
        return by_fdid.get((st, fdid))
    if row["type"] != "Department academy":
        return None
    name = re.split(r"\s+-\s+|\(", row["academy"])[0]
    hits = by_core.get((row["state"], ef.core(name)), [])
    return hits[0] if len(hits) == 1 else None


def main():
    rows = sheet_rows()
    by_core, by_fdid = ef.load_registry()
    with open(ef.OUT_FULL, encoding="utf-8") as fh:
        existing = {r["sf_key"]: r for r in csv.DictReader(fh)}
    missing = [k for k in IN_SALESFORCE.values() if k not in existing]
    assert not missing, f"IN_SALESFORCE keys not in the fire-leads export: {missing}"

    for r in rows:
        rank = int(r["rank"])
        reg = dept_registry(r, by_core, by_fdid)
        key = IN_SALESFORCE.get(rank)
        published = bool(r["program_lead"]) and "not published" not in r["program_lead"].lower()
        r.update({
            "lead_name_published": "yes" if published else "no",
            "dept_career_ff": reg["Active Firefighters - Career"] if reg else "",
            "dept_stations": reg["Number Of Stations"] if reg else "",
            "dept_registry_name": reg["Fire dept name"] if reg else "",
            "already_in_salesforce": "yes" if key else "no",
            "existing_lead": (f"{existing[key]['source']}: {existing[key]['company']} ({key})"
                              if key else ""),
            "proposed_sf_key": f"top50:{slug(r['academy'])}",
        })

    ranks = sorted(int(r["rank"]) for r in rows)
    assert ranks == list(range(1, 51)), f"ranks are not 1-50: {ranks}"
    keys = [r["proposed_sf_key"] for r in rows]
    assert len(keys) == len(set(keys)), "duplicate proposed_sf_key"

    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: int(r["rank"])))

    dept = [r for r in rows if r["type"] == "Department academy"]
    print(f"{len(rows)} academies -> {os.path.relpath(OUT)}")
    print("  tiers A/B/C: " + "/".join(str(sum(r["tier"] == t for r in rows)) for t in "ABC"))
    print(f"  already in Salesforce {sum(r['already_in_salesforce'] == 'yes' for r in rows)}; "
          f"new {sum(r['already_in_salesforce'] == 'no' for r in rows)}")
    print(f"  lead named {sum(r['lead_name_published'] == 'yes' for r in rows)}; "
          f"email {sum(bool(r['email']) for r in rows)}; phone {sum(bool(r['phone']) for r in rows)}")
    print("  confidence: " + "; ".join(
        f"{c} {sum(r['contact_confidence'] == c for r in rows)}"
        for c in sorted({r['contact_confidence'] for r in rows})))
    print(f"  department academies with registry size: "
          f"{sum(bool(r['dept_career_ff']) for r in dept)}/{len(dept)}")


if __name__ == "__main__":
    main()
