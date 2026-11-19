"""One-off: push the FFCA booth scans and website/social sign-ups to Salesforce (2026-11-19).

Two CSVs the owner exported by hand, kept in `data/seeds/ffca-2026/` because they are
the only source of these Leads (nothing in Airtable holds them):

- `booth-safety-health-2026.csv`: badge scans from the FFCA Safety & Health Conference
  booth, 2026-10-19/20. Keyed `ffca2026:<LeadID>`.
- `website-social-signups.csv`: sign-ups from the website / social campaign,
  2026-09-25 to 2026-10-21. Keyed `websignup:<sign-up timestamp>`.

Every row is pushed, non-buyers included (owner's decision); what each one is goes in
`Description`. The integration user has no FLS on `Lead.Title`, `LeadSource` or
`Rating`, so job title, source, hot-lead tags and star rating go in `Description` too,
the same as the Michigan RHC batch (SALESFORCE.md).

Fixes applied to the source data are listed in each Lead's `Description` under
"Data fixes", so nothing is changed silently.

Upserts on `Airtable_Record_Id__c`, so re-running updates in place.

    python scripts/oneoff/sf_push_event_leads.py            # dry run: print payloads
    python scripts/oneoff/sf_push_event_leads.py --apply    # create/update the Leads
"""

import csv
import os
import re
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from dotenv import load_dotenv  # noqa: E402

from paths import ROOT, SEEDS  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

from sf_auth_test import sf_authenticate  # noqa: E402
from sf_lead_sync import _clean, upsert_lead  # noqa: E402

SRC_DIR = os.path.join(SEEDS, "ffca-2026")
BOOTH_CSV = os.path.join(SRC_DIR, "booth-safety-health-2026.csv")
SOCIAL_CSV = os.path.join(SRC_DIR, "website-social-signups.csv")

BOOTH_SOURCE = "FFCA Safety & Health 2026 (booth)"
SOCIAL_SOURCE = "Website sign-up (social)"

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois",
    "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana",
    "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
    "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota",
    "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee",
    "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}

# What a non-fire-department attendee is. Keyed on Company, as written in the CSV.
BOOTH_AFFILIATION = {
    "Cross Plains Solutions": "Vendor (VP Sales), not a fire department",
    "WJArchitects": "Architecture firm (public-safety facilities). Email on file is "
                    "taryn.nel@wjarc.com, not Jeff McDowell's own",
    "Responder Resilience": "Media / producer focused on first-responder resilience, "
                            "not a fire department",
    "Orlando Firefighters Peer Support Team": "Firefighter peer-support team (Orlando "
                                              "Fire Fighters Benevolent Association)",
    "Healing Hometown Heroes / FL Firefighters Safety & Health Collaborative":
        "Firefighter peer-support / health nonprofit, not a fire department",
    "Florida Division of State Fire Marshal": "State agency (State Fire Marshal), "
                                              "not a fire department",
}

# Website sign-up fixes the owner approved (2026-11-19), keyed on the sign-up timestamp.
SOCIAL_FIXES = {
    "2026-10-14T02:42:50Z": {"Email": ("landongrner4@gmail.con", "landongrner4@gmail.com")},
    "2026-10-21T02:12:49Z": {"State": ("TN", "UT")},       # Draper City is in Utah
    "2026-10-16T01:37:41Z": {"Email": ("armatroutc@gmail.com", None)},  # Hojek: Connor's email
}
SOCIAL_FIX_NOTES = {
    "2026-10-14T02:42:50Z": "email ended in .con, corrected to .com",
    "2026-10-21T02:12:49Z": "state was TN, corrected to UT (Draper City is in Utah)",
    "2026-10-16T01:37:41Z": "email removed: armatroutc@gmail.com is Connor Armatrout's "
                            "(Hillsborough County Fire Rescue). Find Chief Hojek's real email",
}

NO_COMPANY = {"", "n/a", "na", "none"}


def tidy_name(s):
    """Capitalise words typed in lower case ("stephen smith", "Max klainberg").

    Words with any capital already ("McDowell", "DiStefano") are left alone.
    """
    s = re.sub(r"\s+", " ", (s or "").strip())
    return " ".join(w[:1].upper() + w[1:] if w.islower() else w for w in s.split(" "))


def phone(s):
    digits = re.sub(r"\D", "", s or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return None
    return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"


def finish(payload):
    """Edge-strip strings and drop empty values, as sf_lead_sync does."""
    return {k: _clean(v) for k, v in payload.items() if _clean(v)}


# ── booth scans ──────────────────────────────────────────────────────────────

def booth_rows():
    with open(BOOTH_CSV, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh))
    hdr = rows[0]
    # "Notes" appears twice (first column and after StarRating), so index by position.
    idx = {h: i for i, h in reversed(list(enumerate(hdr)))}       # first occurrence
    notes_cols = [i for i, h in enumerate(hdr) if h == "Notes"]
    q_cols = [i for i, h in enumerate(hdr) if re.fullmatch(r"Q\d\d", h)]
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        g = lambda h: (r[idx[h]] if idx[h] < len(r) else "").strip()  # noqa: E731
        yield g, [r[i].strip() for i in notes_cols if i < len(r) and r[i].strip()], \
            [r[i].strip() for i in q_cols if i < len(r) and r[i].strip()]


def booth_payload(g, notes, tags):
    fixes = []
    first, last = tidy_name(g("FirstName")), tidy_name(g("LastName"))
    if last and first.endswith(" " + last):          # "Curtis Taylor" / "Taylor"
        fixes.append(f'first name was "{first}", trimmed to "{first[:-len(last) - 1]}"')
        first = first[: -len(last) - 1]

    code = g("State")
    if not code and g("FFCARegion"):
        code = "FL"
        fixes.append("state blank; set to Florida from the FFCA region")

    tag_line = " · ".join(tags)
    if g("StarRating"):
        tag_line = (tag_line + " · " if tag_line else "") + f"★{g('StarRating')}"

    company = g("Company")
    desc = [
        tag_line,
        f"Title: {g('Title')}" if g("Title") else "",
        f"Is: {BOOTH_AFFILIATION[company]}" if company in BOOTH_AFFILIATION else "",
        *(f"Booth note: {n}" for n in notes),
        f"Goes by: {g('BadgeName')}" if g("BadgeName") and g("BadgeName") != first else "",
        f"Source: {g('ShowName')} booth, scanned {g('ScanDate')}"
        + (f", {g('FFCARegion')}" if g("FFCARegion") else ""),
        "No phone: the badge export had #ERROR! in every phone cell",
        ("Data fixes: " + "; ".join(fixes)) if fixes else "",
    ]
    street = ", ".join(x for x in (g("Address1"), g("Address2")) if x)
    return f"ffca2026:{g('LeadID')}", finish({
        "Company": company,
        "FirstName": first,
        "LastName": last or "Unknown",
        "Email": g("Email").lower() if g("Email") else "",
        "Street": street,
        "City": g("City"),
        "State": STATES.get(code, code),
        "PostalCode": g("Zip"),
        "Status": "New",
        "Description": "\n".join(d for d in desc if d),
        "Airtable_Source_Table__c": BOOTH_SOURCE,
    })


# ── website / social sign-ups ───────────────────────────────────────────────

def social_rows():
    with open(SOCIAL_CSV, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
            if r.get("Date"):
                yield r


def social_payload(r):
    ts = r["Date"]
    fixes = []
    email, state = r.get("Email", ""), r.get("State", "")
    for field, (old, new) in SOCIAL_FIXES.get(ts, {}).items():
        if field == "Email" and email.lower() == old:
            email = new or ""
        if field == "State" and state == old:
            state = new
    if ts in SOCIAL_FIX_NOTES:
        fixes.append(SOCIAL_FIX_NOTES[ts])

    name = tidy_name(r.get("Name"))
    if re.search(r"\d", name):                        # "Station 60": a station, not a person
        first, last = "", "Unknown"
        fixes.append(f'name was "{name}", a station rather than a person')
    elif " " in name:
        first, last = name.rsplit(" ", 1)
    else:
        first, last = "", name or "Unknown"
    if name != (r.get("Name") or "").strip() and not re.search(r"\d", name):
        fixes.append(f'name capitalised from "{r.get("Name", "").strip()}"')

    company = re.sub(r"\s+", " ", r.get("Fire Department", ""))
    unaffiliated = company.lower() in NO_COMPANY
    if unaffiliated:
        company = "Individual (no department)"

    stamp = re.sub(r"[-:]", "", ts)                   # 2026-09-25T16:31:33Z -> 20260925T163133Z
    desc = [
        f"Position: {r.get('Position')}" if r.get("Position") else "",
        f"Is: individual, no fire department given (wrote \"{r.get('Fire Department')}\")"
        if unaffiliated else "",
        f"Primary objective: {r.get('Primary Objective')}" if r.get("Primary Objective") else "",
        f"Follow-up so far: {r.get('Follow Up Notes')}"
        + (" (LM = left message)" if re.search(r"\bLM\b", r.get("Follow Up Notes", ""), re.I) else "")
        if r.get("Follow Up Notes") else "",
        f"Source: website / social sign-up, {ts[:10]}",
        ("Data fixes: " + "; ".join(fixes)) if fixes else "",
    ]
    return f"websignup:{stamp}", finish({
        "Company": company,
        "FirstName": first,
        "LastName": last,
        "Email": email.lower(),
        "Phone": phone(r.get("Phone")),
        "State": STATES.get(state, state),
        "Status": "New",
        "Description": "\n".join(d for d in desc if d),
        "Airtable_Source_Table__c": SOCIAL_SOURCE,
    })


def main():
    apply = "--apply" in sys.argv
    batch = [booth_payload(*row) for row in booth_rows()]
    batch += [social_payload(r) for r in social_rows()]

    keys = [k for k, _ in batch]
    assert len(keys) == len(set(keys)), "duplicate upsert keys"
    emails = [p["Email"] for _, p in batch if p.get("Email")]
    dupes = {e for e in emails if emails.count(e) > 1}
    if dupes:
        print(f"WARNING: email on more than one row: {sorted(dupes)}")

    for key, p in batch:
        print(f"\n{key}  {p.get('FirstName', '')} {p['LastName']}  |  {p['Company']}")
        for k in ("Email", "Phone", "Street", "City", "State", "PostalCode"):
            if k in p:
                print(f"    {k}: {p[k]}")
        print("    Description: " + p.get("Description", "").replace("\n", " | "))

    n_booth = sum(k.startswith("ffca2026:") for k in keys)
    print(f"\n{len(batch)} Leads: {n_booth} booth, {len(batch) - n_booth} website sign-ups")
    if not apply:
        print("[dry run] nothing sent. Re-run with --apply.")
        return

    token, instance = sf_authenticate()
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
        print(f"{'created' if status == 201 else 'updated'} {key} ({p['Company']})")
    print(f"\n{created} created, {updated} updated, {len(failed)} failed ({len(batch)} total)")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
