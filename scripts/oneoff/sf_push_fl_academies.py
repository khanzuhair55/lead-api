"""One-off: push Florida's Firefighter I & II recruit academies to Salesforce (2026-11-23).

Source: the "Florida Academies" tab of `Top50_FF1-2_Academies_RPM_Prospects.xlsx`, kept
in `data/seeds/fl-academies/`. It lists all 53 training centers the Florida Bureau of Fire
Standards & Training (BFST) approves to run the Firefighter I & II minimum-standards
course. The BFST document is undated, and the workbook restored missing dots in some
emails, so every Lead says "confirm contact" in its Description.

Keyed `flacademy:<slug of the academy name>`, so re-running updates in place and a
reordered sheet can't shift keys. Title, academy type, region, second contacts and the
workbook's notes go in `Description`: the integration user has no FLS on `Lead.Title`.

    python scripts/oneoff/sf_push_fl_academies.py            # dry run: print payloads
    python scripts/oneoff/sf_push_fl_academies.py --apply    # create/update the Leads
"""

import os
import re
import sys

import openpyxl
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from dotenv import load_dotenv  # noqa: E402

from paths import ROOT, SEEDS  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

from sf_auth_test import SF_API_VERSION, sf_authenticate  # noqa: E402
from sf_lead_sync import _clean, upsert_lead  # noqa: E402

WORKBOOK = os.path.join(SEEDS, "fl-academies", "Top50_FF1-2_Academies_RPM_Prospects.xlsx")
TAB = "Florida Academies"
SOURCE = "FL BFST Firefighter I/II academies"
GREEN = "00E2EFDA"   # the workbook's fill for rows also on its national Top 50 tab

EMAIL_RX = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")
ADDRESS_RX = re.compile(r"^(?P<street>.+),\s*(?P<city>[^,]+),\s*FL\s*(?P<zip>\d{5})?\s*$")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:120]


def rows():
    wb = openpyxl.load_workbook(WORKBOOK)          # not read-only: the fill colour is needed
    ws = wb[TAB]
    hdr_row = next(r for r in ws.iter_rows() if r[0].value == "#")
    cols = {c.value: i for i, c in enumerate(hdr_row)}
    for r in ws.iter_rows(min_row=hdr_row[0].row + 1):
        if not isinstance(r[0].value, (int, float)):
            continue
        val = {k: (str(r[i].value).strip() if r[i].value is not None else "")
               for k, i in cols.items()}
        val["_green"] = r[cols["Academy / Training Center"]].fill.fgColor.rgb == GREEN
        yield val


def payload(v):
    notes = []
    name = re.sub(r"\s+", " ", v["Contact"])
    if name and " " in name:
        first, last = name.split(" ", 1)
    else:
        first, last = "", name or "Unknown"
    if not name:
        guess = v["Email"].split("@")[0].replace(".", " ").title() if "@" in v["Email"] else ""
        notes.append("No contact name on the BFST list"
                     + (f"; the email suggests {guess} (unconfirmed)" if guess else ""))

    email = v["Email"] if EMAIL_RX.match(v["Email"]) else ""
    if v["Email"] and not email:
        notes.append(f"Email not usable as printed: {v['Email']}")

    street = city = postal = ""
    m = ADDRESS_RX.match(v["Address"])
    if m:
        street, city, postal = m["street"], m["city"], m["zip"] or ""
    elif v["Address"]:
        street = v["Address"]
    city = city or v["City"]

    desc = [
        f"Title: {v['Title']}" if v["Title"] else "",
        f"Academy type: {v['Type']} · Region: {v['Region']}",
        "Also on the national Top 50 academies list" if v["_green"] else "",
        f"Note: {v['Notes']}" if v["Notes"] else "",
        *notes,
        "Source: FL Bureau of Fire Standards & Training, approved Firefighter I & II recruit "
        "training providers (list undated; confirm contact before outreach)",
    ]
    return f"flacademy:{slug(v['Academy / Training Center'])}", {
        k: _clean(x) for k, x in {
            "Company": v["Academy / Training Center"],
            "FirstName": first,
            "LastName": last,
            "Email": email.lower(),
            "Phone": v["Phone"],
            "Street": street,
            "City": city,
            "State": "Florida",
            "PostalCode": postal,
            "Status": "New",
            "Description": "\n".join(d for d in desc if d),
            "Airtable_Source_Table__c": SOURCE,
        }.items() if _clean(x)
    }


def existing_domains(token, instance, domains):
    """Leads already in Salesforce sharing an email domain: same org, maybe another person."""
    if not domains:
        return {}
    found = {}
    for d in sorted(domains):
        r = requests.get(f"{instance}/services/data/{SF_API_VERSION}/query",
                         params={"q": f"SELECT Company, Email FROM Lead WHERE Email LIKE '%@{d}'"},
                         headers={"Authorization": f"Bearer {token}"}, timeout=30)
        r.raise_for_status()
        if r.json()["records"]:
            found[d] = [(x["Company"], x["Email"]) for x in r.json()["records"]]
    return found


def main():
    apply = "--apply" in sys.argv
    batch = [payload(v) for v in rows()]
    keys = [k for k, _ in batch]
    assert len(keys) == len(set(keys)), "duplicate keys"

    token, instance = sf_authenticate()
    domains = {p["Email"].split("@")[1] for _, p in batch if p.get("Email")}
    overlap = existing_domains(token, instance, domains)

    for key, p in batch:
        print(f"\n{key}\n  {p.get('FirstName', '')} {p['LastName']}  |  {p['Company']}")
        for k in ("Email", "Phone", "Street", "City", "PostalCode"):
            if k in p:
                print(f"    {k}: {p[k]}")
        print("    Description: " + p["Description"].replace("\n", " | "))
        dom = p.get("Email", "@").split("@")[1]
        if dom in overlap:
            print(f"    >> same email domain already in Salesforce: {overlap[dom]}")

    print(f"\n{len(batch)} Leads. {sum('Email' in p for _, p in batch)} with email. "
          f"{len(overlap)} email domains already have a Lead.")
    if not apply:
        print("[dry run] nothing sent. Re-run with --apply.")
        return

    created = updated = 0
    failed = []
    for key, p in batch:
        try:
            status = upsert_lead(token, instance, key, p)
        except requests.HTTPError as e:
            failed.append(key)
            print(f"FAILED {key} ({p['Company']}): {e.response.text}")
            continue
        created += status == 201
        updated += status != 201
    print(f"\n{created} created, {updated} updated, {len(failed)} failed ({len(batch)} total)")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
