"""Push the fire-lead enrichment onto the Leads of one Salesforce campaign.

Default campaign: "all florida (academies + signups) - marketing". Rows come from
fire-leads-enriched-2026-11-23.csv, matched on Airtable_Record_Id__c = sf_key.

Rules (agreed 2026-12-28):
- Standard fields (Website, Phone, Title, Industry, LeadSource, NumberOfEmployees) are
  only filled when EMPTY in Salesforce. Nothing already there is overwritten.
- Email_Check__c is written only when the Lead's Email is the address that was checked.
- Dept_Inbox__c is filled only when empty, and never with an address that will bounce.
- Enrichment_Notes__c is code-owned: replaced whole on every run.
- Never writes Description, Status, Email, HasOptedOutOfEmail, DoNotCall. Never pushes a
  guessed email.

Dry run by default: prints every change and writes a plan to data/audit/. --apply writes,
after saving the before values to a backup in data/audit/. A re-run with no new data
shows 0 changes.

    python scripts/oneoff/push_fire_enrichment_sf.py            # dry run
    python scripts/oneoff/push_fire_enrichment_sf.py --apply
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from paths import AUDIT, EXPORTS  # noqa: E402
from sf_auth_test import sf_authenticate  # noqa: E402

API = "v60.0"
CAMPAIGN = "701Vq00001RUZjVIAX"
SOURCE_CSV = os.path.join(EXPORTS, "fire-leads-enriched-2026-11-23.csv")
TODAY = dt.date.today().isoformat()

READ = ["Id", "Name", "Company", "Email", "Phone", "Website", "Title", "Industry",
        "LeadSource", "NumberOfEmployees", "Email_Check__c", "Dept_Inbox__c",
        "Enrichment_Notes__c", "Airtable_Record_Id__c", "Airtable_Source_Table__c"]
WRITABLE = {"Website", "Phone", "Title", "Industry", "LeadSource", "NumberOfEmployees",
            "Email_Check__c", "Dept_Inbox__c", "Enrichment_Notes__c"}
FILL_EMPTY = ["Website", "Phone", "Title", "Industry", "LeadSource", "NumberOfEmployees",
              "Dept_Inbox__c"]

CHECK = {"safe": "Deliverable", "risky": "Risky", "invalid": "Will bounce",
         "unknown": "Unverified"}
LEAD_SOURCE = {"FFCA booth": "Trade Show", "Website sign-up": "Website",
               "FL academy": "Other"}
NOT_FIRE = "not a fire department or academy"
TITLE_MAX = 128


def status_word(text):
    return (text or "").split(" ")[0].strip().lower()


def label(text):
    """'risky (catch_all)' -> 'Risky (domain accepts all mail)'."""
    if not text:
        return ""
    base = CHECK.get(status_word(text), text)
    low = text.lower()
    if "catch" in low or "accepts all" in low:
        return f"{base} (domain accepts all mail)"
    if "gmail" in low or "personal" in low:
        return f"{base} (personal address)"
    return base


def short_title(t):
    t = (t or "").strip()
    if len(t) <= 80:
        return t
    t = re.split(r"[(.;]", t)[0].strip()
    return t[:TITLE_MAX]


def same_person(a, b):
    norm = lambda s: re.sub(r"[^a-z ]", "", (s or "").lower()).split()
    a, b = norm(a), norm(b)
    return bool(a and b and a[-1] == b[-1] and a[0][0] == b[0][0])


def clean_note(note):
    parts = [p.strip() for p in re.split(r";\s*", note or "")]
    return "; ".join(p for p in parts if p and "guess" not in p.lower()
                     and not p.lower().startswith("department phone"))


def money(v):
    try:
        return f"${int(float(v)):,}"
    except (TypeError, ValueError):
        return ""


def notes_for(r, lead):
    """The Enrichment Notes block. Lines with no data are left out."""
    lines = [f"=== Enrichment ({TODAY}) ==="]
    if r["fdid"]:
        bits = [r["registry_name"] or r["company"]]
        if r["dept_type"]:
            bits.append(r["dept_type"])
        if r["career_ff"] not in ("", "0"):
            bits.append(f"{r['career_ff']} career FF")
        if r["volunteer_ff"] not in ("", "0"):
            bits.append(f"{r['volunteer_ff']} volunteer FF")
        if r["stations"]:
            bits.append(f"{r['stations']} stations")
        if r["county"]:
            bits.append(f"{r['county']} County")
        bits.append(f"USFA FDID {r['fdid']}")
        lines.append("Department: " + " · ".join(bits))
    hq = r["hq_phone"]
    if hq:
        digits = lambda x: re.sub(r"\D", "", x or "")[-10:]
        # Same line whether Phone is still empty or this script already filled it,
        # so a re-run does not rewrite the notes.
        if not lead.get("Phone") or digits(lead["Phone"]) == digits(hq):
            lines.append(f"Phone is the department main line ({hq}), not a direct number.")
        else:
            lines.append(f"Dept main line: {hq}")
    if r["research_confidence"] == "the lead is the decision-maker":
        lines.append("Decision-maker: this lead.")
    elif r["buyer_name"] and not same_person(r["buyer_name"], lead.get("Name")):
        dm = [r["buyer_name"]]
        if r["buyer_title"]:
            dm.append(r["buyer_title"])
        if r["buyer_phone"]:
            dm.append(r["buyer_phone"])
        guess = "guess" in f"{r['buyer_email_basis']} {r['research_confidence']}".lower()
        if (r["buyer_email"] and not guess
                and status_word(r["buyer_email_status"]) != "invalid"):
            st = label(r["buyer_email_status"])
            dm.append(r["buyer_email"] + (f" · {st}" if st else ""))
        line = "Decision-maker: " + ", ".join(dm)
        if "third-party" in r["research_confidence"]:
            line += " (name from a third-party page; check it is current)"
        lines.append(line)
    if r["fed_grants"]:
        g = f"Federal grants since 2022: {r['fed_grants']}"
        if r["fed_grant_total"]:
            g += f" (total {money(r['fed_grant_total'])})"
        lines.append(g)
    if r["email_status"] and (lead.get("Email") or "").lower() == r["email"].lower():
        lines.append(f"Email check: {label((r['email_status'] + ' ' + r['email_substatus']).strip())}"
                     f", checked 2026-12-01")
    if r["dept_email"] and status_word(r["dept_email_status"]) != "invalid":
        st = label(r["dept_email_status"])
        lines.append(f"Dept inbox: {r['dept_email']}" + (f" · {st}" if st else ""))
    note = clean_note(r["research_note"])
    if note:
        lines.append(f"Research note: {note}")
    src = []
    if r["research_source_url"]:
        src.append(r["research_source_url"])
    if r["fdid"]:
        src.append("USFA National Fire Department Registry")
    if r["fed_grants"]:
        src.append("USAspending.gov (FEMA AFG / SAFER awards)")
    if src:
        lines.append("Sources:")
        lines += [f"- {s}" for s in src]
    return "\n".join(lines) if len(lines) > 1 else ""


DEPT_WORDS = re.compile(r"fire|rescue|ems|academy|training|firefight|public-?safety", re.I)


def fix_url(u):
    """The registry cuts URLs at ~100 characters; a cut one falls back to the site root."""
    u = (u or "").strip()
    if not u:
        return ""
    if not re.match(r"https?://", u):
        u = "https://" + u
    if len(u) >= 100 or re.search(r"%[0-9A-Fa-f]?$", u):
        u = re.match(r"https?://[^/]+", u).group(0)
    return u


def website(r):
    """The research URL, unless it is a staff or person page (e.g. 'Fire-Chief-Whalen',
    '/glen-vanbrunt'); then the registry's department URL."""
    cur, reg = (r["current_website"] or "").strip(), (r["registry_website"] or "").strip()
    if cur and reg:
        path = [p for p in re.sub(r"^(https?://)?[^/]+", "", cur).split("/") if p]
        person = path and (len(path) > 1 or not DEPT_WORDS.search(path[-1])
                           or re.search(r"chief|staff|director|contact", path[-1], re.I))
        return fix_url(reg if person else cur)
    return fix_url(cur or reg)


def proposed(r, lead):
    """Field -> new value, before the fill-only-when-empty filter."""
    out = {}
    individual = r["company"].lower().startswith("individual")
    if not individual:
        out["Website"] = website(r)
    out["Phone"] = r["hq_phone"]
    if not individual:
        out["Title"] = short_title(r["title"])
    if r["research_confidence"] != NOT_FIRE and not individual:
        out["Industry"] = "Fire Department"
    out["LeadSource"] = LEAD_SOURCE.get(r["source"], "")
    if r["career_ff"] not in ("", "0"):
        out["NumberOfEmployees"] = int(r["career_ff"])
    if r["dept_email"] and status_word(r["dept_email_status"]) != "invalid":
        out["Dept_Inbox__c"] = r["dept_email"]
    word = status_word(r["email_status"])
    if word in CHECK and (lead.get("Email") or "").lower() == r["email"].lower():
        out["Email_Check__c"] = CHECK[word]
    out["Enrichment_Notes__c"] = notes_for(r, lead)
    return {k: v for k, v in out.items() if v not in ("", None)}


def changes(r, lead):
    ch = {}
    for f, v in proposed(r, lead).items():
        cur = lead.get(f)
        if f in FILL_EMPTY:
            if cur in (None, ""):
                ch[f] = v
        elif cur != v:
            ch[f] = v
    assert set(ch) <= WRITABLE, set(ch) - WRITABLE
    return ch


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write to Salesforce")
    ap.add_argument("--campaign", default=CAMPAIGN)
    ap.add_argument("--show", type=int, default=3, help="full notes printed for N leads")
    a = ap.parse_args()

    tok, inst = sf_authenticate()
    H = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}
    V = f"{inst}/services/data/{API}"

    def query(soql):
        out, url, params = [], f"{V}/query", {"q": soql}
        while url:
            j = requests.get(url, params=params, headers=H, timeout=60)
            j.raise_for_status()
            j = j.json()
            out += j["records"]
            url, params = (inst + j["nextRecordsUrl"], None) if j.get("nextRecordsUrl") else (None, None)
        return out

    ids = [m["LeadId"] for m in query(
        f"SELECT LeadId FROM CampaignMember WHERE CampaignId='{a.campaign}' AND LeadId != null")]
    leads = []
    for i in range(0, len(ids), 100):
        chunk = ",".join(f"'{x}'" for x in ids[i:i + 100])
        leads += query(f"SELECT {', '.join(READ)} FROM Lead WHERE Id IN ({chunk})")
    rows = {r["sf_key"]: r for r in csv.DictReader(open(SOURCE_CSV, encoding="utf-8"))}

    plan, unmatched, counts = [], [], {}
    for lead in sorted(leads, key=lambda x: x["Company"] or ""):
        r = rows.get(lead.get("Airtable_Record_Id__c") or "")
        if not r:
            unmatched.append(lead["Id"])
            continue
        ch = changes(r, lead)
        for f in ch:
            counts[f] = counts.get(f, 0) + 1
        if ch:
            plan.append({"Id": lead["Id"], "key": r["sf_key"], "name": lead["Name"],
                         "company": lead["Company"], "source": r["source"],
                         "before": {f: lead.get(f) for f in ch}, "after": ch})

    print(f"Campaign {a.campaign}: {len(leads)} Leads, {len(unmatched)} not in the CSV, "
          f"{len(plan)} with changes.\n")
    print("Fields to write:")
    for f in READ:
        if f in counts:
            print(f"  {f:22} {counts[f]}")
    print()
    for p in plan:
        short = {k: v for k, v in p["after"].items() if k != "Enrichment_Notes__c"}
        print(f"- {p['company']} / {p['name']} [{p['source']}]: "
              + (", ".join(f"{k}={v}" for k, v in short.items()) or "(notes only)"))
    print()
    for p in plan[:a.show]:
        if "Enrichment_Notes__c" in p["after"]:
            print(f"--- Enrichment Notes: {p['company']} / {p['name']}")
            print(p["after"]["Enrichment_Notes__c"], "\n")

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    os.makedirs(AUDIT, exist_ok=True)
    plan_path = os.path.join(AUDIT, f"sf-fire-enrichment-plan-{stamp}.json")
    json.dump({"campaign": a.campaign, "unmatched": unmatched, "plan": plan},
              open(plan_path, "w"), indent=1)
    print(f"Plan written to {plan_path}")
    if not a.apply:
        print("Dry run: nothing written to Salesforce.")
        return

    backup = os.path.join(AUDIT, f"sf-fire-enrichment-backup-{stamp}.json")
    json.dump([{"Id": p["Id"], "before": p["before"]} for p in plan], open(backup, "w"), indent=1)
    print(f"Backup of before values: {backup}")
    ok, fail = 0, []
    for p in plan:
        resp = requests.patch(f"{V}/sobjects/Lead/{p['Id']}", headers=H,
                              data=json.dumps(p["after"]), timeout=60)
        if resp.status_code == 204:
            ok += 1
        else:
            fail.append((p["company"], resp.status_code, resp.text[:300]))
    print(f"Updated {ok}/{len(plan)} Leads.")
    for f in fail:
        print("  FAILED", *f)


if __name__ == "__main__":
    main()
