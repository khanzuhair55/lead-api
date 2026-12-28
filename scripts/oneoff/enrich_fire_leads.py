"""One-off: build the marketing CSV for the fire leads pushed to Salesforce (2026-11-23).

Covers the 100 Leads from three batches: the FFCA booth scans and website sign-ups
(`sf_push_event_leads.py`) and the Florida BFST academies (`sf_push_fl_academies.py`).
The leads are rebuilt from the same seed files with the same payload builders, so every
row carries the Salesforce upsert key (`sf_key`) and can be matched back later.

Three layers, none of which writes to Salesforce or Airtable:

1. **USFA registry (free).** Each lead's department is matched against FEMA's National Fire
   Department Registry (`data/seeds/usfa-registry-national-2026-11-19.csv`) on normalised
   name + state. A tie or a miss is never guessed; known misses are pinned in `MANUAL`.
   Registry numbers are self-reported and can lag a few years.
2. **Federal grants (free).** AFG, FP&S and SAFER awards since FY2022 from USAspending
   (`fetch_fire_grants.py`), matched to the city, county or district on the same normalised
   name + state. Only a single recipient counts; a tie stays blank.
3. **Research (Firecrawl credits).** Buyer details come from two files keyed by `sf_key`:
   `RESEARCH`, checked by hand, which always wins, and `AUTO`, written by
   `extract_fire_research.py` from `research_fire_leads.py`'s candidates. Each row's buyer
   comes whole from one of them (`research_source`), never a mix. Email verdicts come from
   `CHECKS` (`verify_fire_emails.py`). Website sign-ups get free sources only and no checks
   (owner's decision, 2026-11-23). `run_fire_enrichment.py` runs the whole chain.

    python scripts/oneoff/enrich_fire_leads.py            # full CSV + marketing CSV
    python scripts/oneoff/enrich_fire_leads.py --trial    # only rows that have research
"""

import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))   # scripts/
sys.path.insert(0, HERE)                    # scripts/oneoff/

from paths import EXPORTS, SEEDS  # noqa: E402

import sf_push_event_leads as ev  # noqa: E402
import sf_push_fl_academies as ac  # noqa: E402

REGISTRY = os.path.join(SEEDS, "usfa-registry-national-2026-11-19.csv")
RESEARCH = os.path.join(EXPORTS, "fire-leads-research-2026-11-23.json")      # hand-reviewed
AUTO = os.path.join(EXPORTS, "fire-leads-research-auto-2026-12-01.json")     # extractor
CHECKS = os.path.join(EXPORTS, "fire-leads-email-checks-2026-12-01.json")    # verifier
GRANTS = os.path.join(SEEDS, "usfa-afg-safer-awards-2026-12-01.csv")  # fetch_fire_grants.py
OUT_FULL = os.path.join(EXPORTS, "fire-leads-enriched-2026-11-23.csv")
OUT_TRIAL = os.path.join(EXPORTS, "fire-leads-trial-2026-11-23.csv")
OUT_MARKETING = os.path.join(EXPORTS, "fire-leads-marketing-2026-12-02.csv")  # renamed by hand

STATE_CODE = {v: k for k, v in ev.STATES.items()}

# Words that say what kind of body it is rather than which one. Stripped before matching.
GENERIC = re.compile(
    r"\b(the|city|town|village|county|of|fire|fd|dept|department|rescue|ems|and|district|"
    r"control|protection|service|services|public|safety|training|center|facility|academy|"
    r"volunteer|vol|vfd|company|co|inc|emergency|medical|fl|florida|special|independent|"
    r"authority)\b")

# Leads the name rule can't match, pinned by key to a registry FDID + state, or to None
# when the registry has no such department. Checked by hand 2026-11-23.
MANUAL = {
    "ffca2026:19136473": ("07202", "FL", "registry lists it as 'Ocoee Fire Department Station 25'"),
    "ffca2026:19136688": ("13042", "FL", "Division of State Fire Marshal"),
    "ffca2026:19139111": ("20151", "FL", "Saint Johns County Fire Rescue"),
    "ffca2026:19136734": (None, None, "not in the registry; Washington County FL has only small "
                                      "volunteer departments"),
    "websignup:20261017T162851Z": ("31000", "NY", "FDNY"),
    "websignup:20261018T120458Z": ("18027", "OH", "Cleveland Division of Fire (assumed: the "
                                                  "city department, not Cleveland Heights)"),
    "websignup:20261010T003604Z": ("07090", "CA", "Pleasant Hill is served by Contra Costa "
                                                  "County FPD, which has no separate city FD"),
    "flacademy:englewood-fire-department": ("16012", "FL", "Englewood Area Fire Control District"),
    "flacademy:hollywood-fire-rescue": ("10052", "FL", "Hollywood Fire Rescue & Beach Safety"),
    "flacademy:coral-springs-fire-academy": ("10151", "FL", "Coral Springs-Parkland FD"),
    "flacademy:palm-beach-county-fire-rescue": ("06301", "FL", "county, not the Town of Palm Beach"),
    "flacademy:volusia-county-fire-training-center-with-daytona-state-college":
        ("08182", "FL", "Volusia County Fire Services"),
}

COLUMNS = [
    "source", "company", "first_name", "last_name", "title", "email", "email_status",
    "email_substatus", "phone", "street", "city", "state", "zip",
    "dept_type", "org_type", "career_ff", "volunteer_ff", "paid_per_call_ff", "civilian_staff",
    "stations", "size_tier", "county", "hq_phone", "registry_website", "registry_name",
    "fed_grants", "fed_grant_total", "fed_grant_latest_fy", "fed_grant_recipient",
    "buyer_name", "buyer_title", "buyer_email", "buyer_email_status", "buyer_email_basis",
    "buyer_phone", "dept_email", "dept_email_status", "current_website",
    "research_source", "research_source_url", "research_confidence", "research_note",
    "sf_key", "fdid", "registry_match",
]


def core(name):
    s = name.lower().replace("&", " and ")
    s = re.sub(r"\bst\.?\s", "saint ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(GENERIC.sub(" ", s).split())


def load_registry():
    with open(REGISTRY, encoding="utf-8-sig", newline="") as fh:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(fh)]
    by_core, by_fdid = {}, {}
    for r in rows:
        by_core.setdefault((r["HQ state"], core(r["Fire dept name"])), []).append(r)
        by_fdid[(r["HQ state"], r["FDID"])] = r
    return by_core, by_fdid


def load_grants():
    """Federal fire grants (AFG, FP&S, SAFER; FY2022+) keyed by (state, core recipient name)."""
    by_core = {}
    with open(GRANTS, encoding="utf-8", newline="") as fh:
        for g in csv.DictReader(fh):
            by_core.setdefault((g["state"], core(g["recipient"])), []).append(g)
    return by_core


def grant_match(company, reg, state, grants):
    """Grants go to the city or county, so try the lead's name, then the registry's.
    Only a single recipient (one UEI) counts; two recipients with the same core name (e.g.
    the Town of Palm Beach and Palm Beach County) is a tie and stays blank."""
    names = [company.split("/")[-1], reg["Fire dept name"] if reg else ""]
    for name in filter(None, names):
        hits = grants.get((state, core(name)), [])
        if hits and len({g["uei"] or g["recipient"] for g in hits}) == 1:
            return hits
    return []


def grant_cols(hits):
    if not hits:
        return {"fed_grants": "", "fed_grant_total": "", "fed_grant_latest_fy": "",
                "fed_grant_recipient": ""}
    hits = sorted(hits, key=lambda g: g["program_fy"], reverse=True)
    return {
        "fed_grants": "; ".join(f"{g['program']} FY{g['program_fy']} ${float(g['amount']):,.0f}"
                                for g in hits),
        "fed_grant_total": f"{sum(float(g['amount']) for g in hits):.0f}",
        "fed_grant_latest_fy": hits[0]["program_fy"],
        "fed_grant_recipient": hits[0]["recipient"],
    }


def desc_line(desc, label):
    m = re.search(rf"^{label}: (.+)$", desc or "", re.M)
    return m.group(1) if m else ""


def leads():
    out = []
    for key, p in [ev.booth_payload(*r) for r in ev.booth_rows()]:
        out.append((key, "FFCA booth", p, desc_line(p.get("Description"), "Title")))
    for key, p in [ev.social_payload(r) for r in ev.social_rows()]:
        out.append((key, "Website sign-up", p, desc_line(p.get("Description"), "Position")))
    for key, p in [ac.payload(v) for v in ac.rows()]:
        out.append((key, "FL academy", p, desc_line(p.get("Description"), "Title")))
    return out


def match(key, company, state, by_core, by_fdid):
    if key in MANUAL:
        fdid, st, _ = MANUAL[key]
        return (by_fdid[(st, fdid)], "manual") if fdid else (None, "none (checked)")
    # Academies named "College / Fire District": the department is the part after the slash.
    name = company.split("/")[-1] if key.startswith("flacademy:") and "/" in company else company
    hits = by_core.get((STATE_CODE.get(state, ""), core(name)), [])
    if len(hits) == 1:
        return hits[0], "name+state"
    return None, "tie, check by hand" if hits else "none"


def num(v, zero_is_blank=False):
    if v in ("", None):
        return ""
    return "" if zero_is_blank and v == "0" else v


def size_tier(reg):
    if not reg:
        return ""
    career = int(reg["Active Firefighters - Career"] or 0)
    if career == 0:
        return "volunteer (no career staff)"
    return "large (100+)" if career >= 100 else "mid (25-99)" if career >= 25 else "small (<25)"


# ── marketing CSV ──────────────────────────────────────────────────────────────
# A short file for marketing, built from the same rows as the full CSV so the two can't
# drift. Each column records where it would go on a Salesforce Lead, for the day these are
# pushed. Pushes so far write Company, FirstName, LastName, Email, Phone, Website, Street,
# City, State, PostalCode, Status, Description and the two custom fields; Title is a
# standard field the pushes don't write yet (it goes in Description), and there is no Lead
# field for a second person, size or grants, so those go in Description until custom
# fields exist. See docs/FIRECRAWL.md, "Marketing CSV".
STATUS_LABEL = {"safe": "Deliverable", "risky": "Risky", "invalid": "Will bounce",
                "unknown": "Unverified"}


def email_check(status_text):
    """'safe (deliverable, domain accepts all mail)' -> 'Deliverable (accepts all mail)'."""
    if not status_text:
        return ""
    word = status_text.split(" ")[0]
    label = STATUS_LABEL.get(word, word)
    low = status_text.lower()
    if "catch" in low or "accepts all" in low:
        return f"{label} (accepts all mail, so not proof)"
    if "gmail" in low or "yahoo" in low:
        return f"{label} (personal address)"
    return label


def notes(r):
    bits = []
    conf = r["research_confidence"]
    if conf and conf not in ("not found",):
        bits.append(f"Buyer: {conf}")
    if r["buyer_email"] and "guess" in r["buyer_email_basis"] and "guess" not in conf:
        bits.append("buyer email is a pattern guess")
    if r["research_note"] and not r["research_note"].startswith("other names seen"):
        bits.append(r["research_note"])
    return "; ".join(bits)


# (CSV header, value from a full row, Salesforce Lead field)
MARKETING = [
    ("Source", lambda r: r["source"], "Airtable_Source_Table__c"),
    ("Company", lambda r: r["company"], "Company"),
    ("First Name", lambda r: r["first_name"], "FirstName"),
    ("Last Name", lambda r: "" if r["last_name"] == "Unknown" else r["last_name"], "LastName"),
    ("Title", lambda r: r["title"], "Title (standard; pushes put it in Description today)"),
    ("Email", lambda r: r["email"], "Email"),
    ("Email Check", lambda r: email_check(f"{r['email_status']} {r['email_substatus']}".strip()),
     "Description"),
    ("Phone", lambda r: r["phone"], "Phone"),
    ("City", lambda r: r["city"], "City"),
    ("State", lambda r: r["state"], "State"),
    ("Department Type", lambda r: r["dept_type"], "Description"),
    ("Career Firefighters", lambda r: r["career_ff"], "Description"),
    ("Stations", lambda r: r["stations"], "Description"),
    ("Size", lambda r: r["size_tier"], "Description"),
    ("Federal Grants (FY22+)", lambda r: r["fed_grants"], "Description"),
    ("Grant Total ($)", lambda r: r["fed_grant_total"], "Description"),
    ("Buyer Name", lambda r: r["buyer_name"], "Description (no second-person field)"),
    ("Buyer Title", lambda r: r["buyer_title"], "Description"),
    ("Buyer Email", lambda r: r["buyer_email"], "Description"),
    ("Buyer Email Check", lambda r: email_check(r["buyer_email_status"]), "Description"),
    ("Buyer Phone", lambda r: r["buyer_phone"], "Description"),
    ("Department Inbox", lambda r: r["dept_email"] + (
        f" ({email_check(r['dept_email_status'])})" if r["dept_email_status"] else ""),
     "Description"),
    ("Website", lambda r: r["current_website"] or r["registry_website"], "Website"),
    ("Notes", notes, "Description"),
    ("Salesforce Key", lambda r: r["sf_key"], "Airtable_Record_Id__c (match key)"),
]


def write_marketing(rows):
    with open(OUT_MARKETING, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([h for h, _, _ in MARKETING])
        for r in rows:
            w.writerow([fn(r) for _, fn, _ in MARKETING])


BUYER = ("buyer_name", "buyer_title", "buyer_email", "buyer_email_status", "buyer_email_basis",
         "buyer_phone", "research_source_url", "research_confidence", "research_note")


def load_json(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def verdict(checks, addr, full=True):
    c = checks.get((addr or "").strip().lower())
    if not c:
        return ""
    sub = c.get("substatus") or ""
    if c.get("catch_all") and "catch" not in sub:
        sub = (sub + ", domain accepts all mail").strip(", ")
    return f"{c['status']} ({sub})" if full and sub and sub != "deliverable" else c["status"]


def is_guess(r):
    """True when a buyer email was built from an address pattern rather than published."""
    text = f"{r.get('buyer_email_basis', '')} {r.get('research_confidence', '')}".lower()
    return bool(r.get("buyer_email")) and "guess" in text


def research_for(key, reviewed, auto, checks):
    """Buyer fields whole from the reviewed file when it has a buyer, else from the auto file;
    the other fields from reviewed when set, else auto. Statuses fall back to the checks."""
    rv, au = reviewed.get(key, {}), auto.get(key, {})
    use_rv = key in reviewed and (rv.get("buyer_name") or not au.get("buyer_name"))
    src = rv if use_rv else au
    r = {c: src.get(c, "") for c in BUYER}
    for c in ("dept_email", "current_website", "email_status", "email_substatus"):
        r[c] = rv.get(c) or au.get(c, "")
    if use_rv and rv.get("buyer_email") and not r["buyer_email_basis"]:
        r["buyer_email_basis"] = "reviewed by hand, 2026-11-23"
    if is_guess(r):
        # No guessed emails (owner's decision, 2026-12-10), including the three hand-reviewed
        # trial rows whose address was built from the town's pattern.
        r["research_note"] = "; ".join(x for x in (r["research_note"],
                                                    f"guessed email {r['buyer_email']} removed") if x)
        r.update(buyer_email="", buyer_email_status="", buyer_email_basis="",
                 research_confidence="name published; no email")
    if r["buyer_email"] and not r["buyer_email_status"]:
        r["buyer_email_status"] = verdict(checks, r["buyer_email"])
    r["dept_email_status"] = verdict(checks, r["dept_email"])
    r["research_source"] = "reviewed" if use_rv else "auto" if au else ""
    return r


def main():
    trial = "--trial" in sys.argv
    by_core, by_fdid = load_registry()
    grants = load_grants()
    research = load_json(RESEARCH)
    auto = load_json(AUTO)
    checks = load_json(CHECKS)

    rows = []
    for key, source, p, title in leads():
        reg, how = match(key, p["Company"], p.get("State", ""), by_core, by_fdid)
        g = (lambda k: reg[k]) if reg else (lambda k: "")
        r = research_for(key, research, auto, checks)
        lead_check = checks.get((p.get("Email") or "").strip().lower(), {})
        rows.append({
            "source": source, "company": p["Company"],
            "first_name": p.get("FirstName", ""), "last_name": p.get("LastName", ""),
            "title": title, "email": p.get("Email", ""),
            "email_status": r["email_status"] or lead_check.get("status", ""),
            "email_substatus": r["email_substatus"] or lead_check.get("substatus", ""),
            "phone": p.get("Phone", ""), "street": p.get("Street", ""),
            "city": p.get("City", ""), "state": p.get("State", ""), "zip": p.get("PostalCode", ""),
            "dept_type": g("Dept Type"), "org_type": g("Organization Type"),
            "career_ff": num(g("Active Firefighters - Career")),
            "volunteer_ff": num(g("Active Firefighters - Volunteer")),
            "paid_per_call_ff": num(g("Active Firefighters - Paid per Call")),
            "civilian_staff": num(g("Non-Firefighting - Civilian"), zero_is_blank=True),
            "stations": num(g("Number Of Stations")), "size_tier": size_tier(reg),
            "county": g("County"), "hq_phone": g("HQ phone"),
            "registry_website": g("Website"), "registry_name": g("Fire dept name"),
            **grant_cols(grant_match(p["Company"], reg, STATE_CODE.get(p.get("State", ""), ""),
                                     grants)),
            **{c: r[c] for c in BUYER + ("dept_email", "dept_email_status", "current_website",
                                         "research_source")},
            "sf_key": key, "fdid": g("FDID"),
            "registry_match": how + (f" ({MANUAL[key][2]})" if key in MANUAL else ""),
        })

    keys = [r["sf_key"] for r in rows]
    stale = set(MANUAL) - set(keys)
    assert not stale, f"MANUAL keys that match no lead: {sorted(stale)}"
    assert len(keys) == len(set(keys)), "duplicate sf_key"
    missing = (set(research) | set(auto)) - set(keys)
    assert not missing, f"research for unknown keys: {sorted(missing)}"
    if trial:
        rows = [r for r in rows if r["sf_key"] in research]

    if not trial:
        write_marketing(rows)
    out = OUT_TRIAL if trial else OUT_FULL
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    matched = sum(bool(r["fdid"]) for r in rows)
    print(f"{len(rows)} rows -> {os.path.relpath(out)}")
    if not trial:
        print(f"{len(rows)} rows, {len(MARKETING)} columns -> {os.path.relpath(OUT_MARKETING)}")
    print(f"registry matched {matched}; "
          f"ties {sum(r['registry_match'].startswith('tie') for r in rows)}; "
          f"buyer found {sum(bool(r['buyer_name']) for r in rows)} "
          f"(reviewed {sum(r['research_source'] == 'reviewed' for r in rows)}, "
          f"auto {sum(r['research_source'] == 'auto' for r in rows)}); "
          f"emails checked {sum(bool(r['email_status']) for r in rows)}; "
          f"with federal grants {sum(bool(r['fed_grants']) for r in rows)}")


if __name__ == "__main__":
    main()
