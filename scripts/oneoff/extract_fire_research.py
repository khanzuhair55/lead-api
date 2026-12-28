"""One-off: turn research candidates into buyer fields for the fire leads (2026-12-01).

Reads `fire-leads-research-candidates-2026-12-01.json` (from `research_fire_leads.py`) and
writes `fire-leads-research-auto-2026-12-01.json`, keyed by sf_key. No network, no credits.
`enrich_fire_leads.py` merges it under the hand-reviewed research file, which always wins.

Per lead:
- buyer: the lead itself when their title already makes them the decision-maker; else the
  fire chief (departments) or the academy/program director (colleges), taken from text
  around the title on the department's own site, or from the FFCA contact PDF only where the
  department's name follows the person's name directly (the list is dense; a looser rule
  pins one department's chief on its neighbour).
- buyer_phone: a phone number near the name.
- buyer_email: published (an address containing the surname), else a guess from the address
  pattern of the lead's own work email (first.last, flast, ...), always labelled a guess.
- dept_email: a generic inbox (fire@, info@, ...) on the department's or the lead's domain.

    python scripts/oneoff/extract_fire_research.py
"""

import csv
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402

GUESS_EMAILS = False      # owner's decision 2026-12-10: only published or given emails
CANDIDATES = os.path.join(EXPORTS, "fire-leads-research-candidates-2026-12-01.json")
OUT = os.path.join(EXPORTS, "fire-leads-research-auto-2026-12-01.json")

WEBMAIL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "mac.com", "icloud.com",
           "aol.com", "comcast.net", "msn.com", "live.com", "att.net", "bellsouth.net"}
DECIDER = re.compile(r"\b(fire chief|director|program manager|coordinator|department chair|"
                     r"superintendent|^chief$)\b", re.I)
UNDER = re.compile(r"\b(assistant|deputy|division|battalion|district)\s+(fire\s+)?chief", re.I)


def is_decider(title):
    """Director, coordinator, fire chief... but an Assistant or Deputy Fire Chief is not."""
    return bool(DECIDER.search(title or "")) and not UNDER.search(title or "")
COLLEGE = re.compile(r"college|university|technical|school|institute|tsc|state", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Digit boundaries, not \b: the PDF runs text together ("689-5400Sumter").
PHONE = re.compile(r"(?<!\d)\(?\d{3}\)?[\s.\-]?\d{3}[\s.\-]\d{4}(?!\d)")
INBOX = re.compile(r"^(fire|info|admin|contact|rescue|frd|ems|training|academy|firerescue|"
                   r"fireadmin|firechief|fireinfo)", re.I)

# A person's name: first, optional middle initial, last, optional suffix.
NAME = (r"(?P<first>[A-Z][a-z][A-Za-z'\-]*)\s+(?:(?P<mid>[A-Z])\.?\s+)?"
        r"(?P<last>[A-Z][a-z][A-Za-z'\-]*)(?:,?\s+(?P<sfx>Jr|Sr|II|III|IV)\b\.?)?")
CHIEF_T = r"Fire\s+Chief"
DIRECTOR_T = (r"(?:Fire\s+)?(?:Academy|Program|Training)\s+(?:Director|Coordinator|Manager)|"
              r"Director\s+of\s+(?:the\s+)?(?:Fire|Public\s+Safety)[A-Za-z ]{0,30}")
# Top 50 academies (prospects batch only, so the 2026-11-23 output is unchanged): state and
# department academies are run by executive directors, superintendents, training chiefs.
ACADEMY_T = (DIRECTOR_T + r"|Executive\s+Director|Superintendent|Chief\s+of\s+Training|"
             r"Training\s+Chief|(?:State\s+)?Fire\s+Marshal|Bureau\s+Chief|"
             r"(?:Institute|Division|Academy|Agency)\s+Director")
# Words that end up capitalised next to a title but are never part of a name.
NOT_NAME = set("""fire chief deputy assistant division battalion district department city county
town village rescue emergency services service office read more about your our the meet
contact email phone message from welcome former new interim acting retired honorary state
florida public safety training academy program director coordinator manager college
university station operations administration admin home news board staff command
leadership team page click here learn view directory search menu skip main content facebook
instagram twitter youtube linkedin mission vision values history annual report bio
biography professional development career fellow chiefs association president vice
position title name address year award south north east west central long time first
second third executive senior agency management institute leadership university
national law enforcement criminal justice emergency medical on in at by for to of
january february march april may june july august september october november december
monday tuesday wednesday thursday friday saturday sunday
youth firesetter prevention education certification testing curriculum instructor student
students course courses class classes registration
image photo gallery disaster recovery resources toggle related pages links quick navigation
custodian attn records search login portal""".split())
# What may follow the name in a "<title> <Name>" match without the name belonging to the
# next entry ("Fire Chief Damon Allen - Deputy Fire Chief" is Allen's own title).
NEXT_TITLE = re.compile(r"^\s*[,\-–|:]?\s*(Deputy|Assistant|Division|Battalion|District|Captain|"
                        r"Lieutenant|Chief|Director|Coordinator|Manager|Position|Title|"
                        r"Operations|Support|Technician|Specialist|Assistant|Administrative|"
                        r"Office|Instructor|Program|Educational|Senior|Associate)\b")
PREFIX_BAD = re.compile(r"(deputy|assistant|division|battalion|district|retired|former|"
                        r"honorary|past)\s*$", re.I)


def base_domain(host):
    """Registrable part, near enough: the last two labels (three for *.fl.us-style hosts)."""
    parts = site_domain(host).split(".")
    n = 3 if len(parts) > 2 and parts[-1] == "us" and len(parts[-2]) == 2 else 2
    return ".".join(parts[-n:])


def site_domain(url):
    host = urlparse(url if "://" in url else "https://" + url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def norm(text):
    # The FFCA PDF uses ligatures: "sjcﬂ.us" is sjcfl.us.
    return (text or "").replace("ﬂ", "fl").replace("ﬁ", "fi")


# A capital inside a word means joined-up menu text ("FirefighterVolunteer"), unless it is a
# surname prefix: DeWitt, McElroy, DiLallo, VanBrunt, O'Neil.
CAMEL_OK = re.compile(r"^(Mc|Mac|De|Di|Da|La|Le|Van|Von|O')[A-Z][a-z]+$")


def _ok(m, banned):
    words = [m.group("first"), m.group("last")]
    if any(re.search(r"[a-z][A-Z]", w) and not CAMEL_OK.match(w) for w in words):
        return False
    return all(w.lower() not in NOT_NAME and w.lower() not in banned for w in words)


def _fmt(m):
    parts = [m.group("first")] + ([m.group("mid") + "."] if m.group("mid") else []) + \
        [m.group("last")] + ([m.group("sfx")] if m.group("sfx") else [])
    return " ".join(parts)


def find_people(texts, title_re, banned):
    """texts: [(url, text)]. -> Counter of name -> hits, and {name: (url, text, pos)}."""
    before = re.compile(rf"({title_re})[\s,:\-–|]+(?:is\s+)?{NAME}")
    after = re.compile(rf"{NAME}\s*(?:(?:Position|Title)\s*)?[,.\-–|:]?\s*({title_re})\b")
    hits, where = Counter(), {}
    for url, text in texts:
        for rx, is_before in ((before, True), (after, False)):
            for m in rx.finditer(text):
                if is_before and (PREFIX_BAD.search(text[max(0, m.start() - 15):m.start()])
                                  or NEXT_TITLE.match(text[m.end():m.end() + 25])):
                    continue        # "Deputy Fire Chief X", or X's own title follows
                if re.match(r"\s*[/,(\-–]?\s*\(?(retired|former|ret\.)", text[m.end():m.end() + 20],
                            re.I):
                    continue        # "Foster Gover. Fire Chief / Retired" (2026-12-01)
                if not _ok(m, banned):
                    continue
                name = _fmt(m)
                hits[name] += 1 if is_before else 2     # "Name, Fire Chief" is the surer form
                where.setdefault(name, (url, text, m.start()))
    return hits, where


def pdf_person(pdf_windows, company):
    """FFCA PDF rows read 'Fire Chief <Name> <Department> <email> <phone>'. Only accept a
    chief whose own row names this department."""
    words = [w for w in ef.core(company.split("/")[-1]).split() if len(w) > 3]
    if not words:
        return None
    rx = re.compile(rf"(?<!Deputy )(?<!Assistant )(?<!Battalion )(?<!Division )"
                    rf"{CHIEF_T}\s+{NAME}\s+(?P<rest>.{{0,160}})", re.S)
    for w in pdf_windows:
        w = norm(w)
        for m in rx.finditer(w):
            rest = m.group("rest")
            # The row's department must start right after the name ("Lake-Sumter EMS" is
            # not "Sumter County"), and the email/phone must sit on the same row.
            if not re.match(rf"\s*(?:the\s+|city\s+of\s+|town\s+of\s+)?{re.escape(words[0])}"
                            rf"\b(?!-)", rest, re.I):          # "Lake-Sumter EMS" is not Lake
                continue
            row_text = re.split(r"Region-\d|Coord|Liaison", rest)[0][:110]
            em = EMAIL.search(row_text)
            ph = PHONE.search(row_text)
            return {"name": _fmt(m), "email": em.group(0).lower() if em else "",
                    "phone": ph.group(0) if ph else ""}
    return None


def snippets(c):
    """Old candidates stored bare strings; new ones store {url, text}."""
    out = []
    for s in c.get("chief_snippets", []):
        out.append((s.get("url", ""), s.get("text", "")) if isinstance(s, dict) else ("", s))
    for f in c.get("firecrawl", []):
        for r in f.get("results", []) if isinstance(f, dict) else []:
            if r.get("url") and r.get("description"):
                out.append((r["url"], r["description"]))
    return out


def looks_college(key, company, row=None):
    """A college-run academy (look for its director), as opposed to a fire department or a
    "College / Fire District" pair, where the fire district's chief is the one to find.
    Rows from fire_batches.py may say so outright with `academy_mode`."""
    if row and row.get("academy_mode") in ("yes", "no"):
        return row["academy_mode"] == "yes"
    if "/" in company and re.search(r"fire|rescue", company.split("/")[-1], re.I):
        return False
    tail = company.split("/")[0]
    return key.startswith("flacademy:") and bool(COLLEGE.search(tail)) and \
        not re.search(r"fire (department|rescue)|fire-rescue", tail, re.I)


def email_pattern(local, first, last):
    """Which pattern turns (first, last) into this local part? None when unknown."""
    local = re.sub(r"\d+$", "", local.lower())
    f = re.sub(r"[^a-z]", "", first.lower())
    l = re.sub(r"[^a-z]", "", last.lower())
    if not f or not l:
        return None
    pats = {"first.last": f"{f}.{l}", "flast": f"{f[0]}{l}", "firstl": f"{f}{l[0]}",
            "first_last": f"{f}_{l}", "lastf": f"{l}{f[0]}", "firstlast": f"{f}{l}",
            "last.first": f"{l}.{f}", "f.last": f"{f[0]}.{l}", "first-last": f"{f}-{l}",
            "last": l}
    for name, val in pats.items():
        if local == val:
            return name
    return None


def apply_pattern(pat, first, last, domain):
    f = re.sub(r"[^a-z]", "", first.lower())
    l = re.sub(r"[^a-z]", "", last.lower())
    local = {"first.last": f"{f}.{l}", "flast": f"{f[0]}{l}", "firstl": f"{f}{l[0]}",
             "first_last": f"{f}_{l}", "lastf": f"{l}{f[0]}", "firstlast": f"{f}{l}",
             "last.first": f"{l}.{f}", "f.last": f"{f[0]}.{l}", "first-last": f"{f}-{l}",
             "last": l}[pat]
    return f"{local}@{domain}"


def extract(row, c):
    key, company = row["sf_key"], row["company"]
    lead_domain = row["email"].split("@")[-1].lower() if "@" in row["email"] else ""
    work_domain = lead_domain if lead_domain and lead_domain not in WEBMAIL else ""
    site = site_domain(c.get("home") or "") if c.get("home") else ""
    pages = [p.split(" ")[0] for p in c.get("pages", [])]
    out = {"current_website": pages[0] if pages else (c.get("home") or ""),
           "buyer_name": "", "buyer_title": "", "buyer_email": "", "buyer_phone": "",
           "dept_email": "", "research_source_url": "", "research_confidence": "not found",
           "research_note": "", "buyer_email_basis": ""}

    # Department inbox: generic address on the site's or the lead's domain, "fire" first.
    doms = {d for d in (site, work_domain) if d}
    inboxes = [e for e in c.get("inboxes", []) if INBOX.match(e) and
               any(e.endswith(d) for d in doms)] or \
        [e for e in c.get("emails", []) if INBOX.match(e) and any(e.endswith(d) for d in doms)]
    inboxes.sort(key=lambda e: (0 if e.startswith("fire") else 1, len(e)))
    if not inboxes and "skip_research" in row:
        # Prospects batch: city sites often mail from another domain (jacksonville.gov pages,
        # @coj.net addresses). The research script keeps only addresses from the department's
        # own pages, so trust those, minus personal webmail.
        inboxes = sorted((e for e in c.get("inboxes", [])
                          if e.split("@")[-1] not in WEBMAIL),
                         key=lambda e: (0 if e.startswith("fire") else 1, len(e)))
    # Prospect rows may carry a main inbox from their source sheet (fire_batches.py).
    out["dept_email"] = (inboxes[0] if inboxes else
                         row.get("dept_email", "") if "skip_research" in row else "")

    if c.get("skip"):
        out["research_confidence"] = "not a fire department or academy"
        return out
    if is_decider(row.get("title")) and not row.get("force_research"):
        # "Unknown" is the Salesforce placeholder for a missing name, never a person.
        name = " ".join(n for n in (row["first_name"], row["last_name"]) if n and n != "Unknown")
        out.update(buyer_name=name,
                   buyer_title=row.get("title", ""), buyer_email=row["email"].lower(),
                   buyer_phone=row.get("phone", ""),
                   research_confidence="the lead is the decision-maker",
                   buyer_email_basis="the lead's own email")
        return out

    college = looks_college(key, company, row)
    title_re = (ACADEMY_T if row.get("academy_mode") == "yes" else
                DIRECTOR_T if college else CHIEF_T)
    banned = set(ef.core(company).split()) | set(re.sub(r"[^a-z ]", " ",
                                                         row.get("city", "").lower()).split())
    # Only text from the department's own site counts (or a search hit on that site).
    mine = {base_domain(d) for d in (site, work_domain) if d}
    texts = [(u, norm(t)) for u, t in snippets(c)]
    own = [(u, t) for u, t in texts if not u or base_domain(u) in mine]
    hits, where = find_people(own, title_re, banned)
    third_party = False
    if not hits:
        # Fall back to other sites (news, social), only where the text names this department.
        words = [w for w in ef.core(company.split("/")[-1]).split() if len(w) > 3]
        other = [(u, t) for u, t in texts if u and base_domain(u) not in mine and words and
                 all(re.search(rf"\b{re.escape(w)}", t, re.I) for w in words)]
        hits, where = find_people(other, title_re, banned)
        third_party = bool(hits)
    pdf = None if college else pdf_person(c.get("ffca_pdf", []), company)

    # Top 50 academies come with a name from the 2026-11-09 sheet: prefer it when the academy's
    # own site still shows it, and say so when the site shows someone else.
    sheet = row.get("sheet_lead") if row.get("last_name") else ""
    if sheet:
        seen = c.get("sheet_name_seen", "")
        found = hits.most_common(1)[0][0] if hits else ""
        same = found and found.split()[-1].lower() == row["last_name"].lower()
        if seen or same or not found:
            out.update(buyer_name=f"{row['first_name']} {row['last_name']}",
                       buyer_title=row["title"], buyer_phone=row.get("phone", ""),
                       research_source_url=seen or "")
            out["research_note"] = (
                "name confirmed on the academy's site" if seen or same else
                f"name from the Top 50 sheet ({row.get('contact_confidence', '')}); "
                "not re-confirmed online")
            hits, third_party, pdf = None, False, None
        else:
            out["research_note"] = f"the sheet named {sheet}; the site now shows {found}; check"

    if out["buyer_name"]:
        pass
    elif hits:
        name = hits.most_common(1)[0][0]
        url, text, pos = where[name]
        ph = PHONE.search(text[max(0, pos - 150): pos + 250])
        out.update(buyer_name=name, buyer_title="Fire Chief" if not college else
                   "Fire Academy / Program Director", buyer_phone=ph.group(0) if ph else "",
                   research_source_url=url)
        notes = []
        if third_party:
            notes.append("name only found on a third-party page; check it is current")
        yr = re.search(r"(?<!\d)(20[01]\d|202[0-4])(?!\d)", url or "")
        if yr:
            notes.append(f"source is a dated document ({yr.group(1)}); check this is still "
                         "the chief")
        if len(hits) > 1:
            notes.append("other names seen: " + ", ".join(n for n, _ in hits.most_common(4)[1:]))
        out["research_note"] = "; ".join([out["research_note"]] + notes if out["research_note"]
                                         else notes)
    elif pdf:
        out.update(buyer_name=pdf["name"], buyer_title="Fire Chief", buyer_phone=pdf["phone"],
                   buyer_email=pdf["email"], research_source_url=ef_pdf_url(),
                   buyer_email_basis="published (FFCA contact list)" if pdf["email"] else "")
    else:
        return out

    # The FFCA PDF publishes emails: use it when it names the same person.
    if not out["buyer_email"] and pdf and pdf["email"] and \
            pdf["name"].split()[-1].lower() == out["buyer_name"].split()[-1].lower():
        out.update(buyer_email=pdf["email"], buyer_email_basis="published (FFCA contact list)")
        out["buyer_phone"] = out["buyer_phone"] or pdf["phone"]
    # Email: published with the surname, else the lead's own pattern on the lead's domain.
    if not out["buyer_email"]:
        last = re.sub(r"[^a-z]", "", out["buyer_name"].split()[-1].lower()
                      if not re.match(r"^(Jr|Sr|II|III|IV)$", out["buyer_name"].split()[-1])
                      else out["buyer_name"].split()[-2].lower())
        # The surname alone isn't enough: kelly.reed@ is not Caroline Reed (2026-12-10).
        # The first name or its initial has to be there too.
        first = re.sub(r"[^a-z]", "", out["buyer_name"].split()[0].lower())
        pub = [e for e in c.get("emails", []) if last and last in e.split("@")[0]
               and first and (first in e.split("@")[0] or e.split("@")[0].startswith(first[0])
                              or e.split("@")[0].endswith(first[0]))]
        if pub:
            out.update(buyer_email=pub[0], buyer_email_basis="published on the department site")
        else:
            pat, domain, basis = pattern_for(row, work_domain, company)
            if not pat and "skip_research" in row:      # prospects batch only
                pat, domain, basis = page_pattern(c, mine)
            if row.get("email") and "skip_research" in row and \
                    row["last_name"] and out["buyer_name"].endswith(row["last_name"]):
                pat = None                               # the sheet's own email is below
                out.update(buyer_email=row["email"], buyer_email_basis="from the Top 50 sheet")
            # No guessed emails (owner's decision, 2026-12-10): a pattern-built address is
            # never used, even when a verifier says the mailbox exists. pattern_for and
            # page_pattern stay for reference; GUESS_EMAILS turns them back on.
            if pat and "/" not in company and GUESS_EMAILS:
                parts = out["buyer_name"].replace(".", "").split()
                first, lastn = parts[0], [p for p in parts[1:]
                                          if p not in ("Jr", "Sr", "II", "III", "IV")
                                          and len(p) > 1][-1]
                out.update(buyer_email=apply_pattern(pat, first, lastn, domain),
                           buyer_email_basis=f"guessed from the {pat} pattern of {basis}")
    out["research_confidence"] = (
        "name from a third-party page; check" if third_party else
        "from the Top 50 sheet" if sheet and "not re-confirmed" in out["research_note"] else
        "published" if out["buyer_email_basis"].startswith("published") else
        "name published; email guessed" if out["buyer_email"] else
        "name published; no email")
    return out


SIBLINGS = {}      # (state, core company) -> [rows], filled in main()


def pattern_for(row, work_domain, company):
    """Address pattern from the lead's own work email, else from another lead at the same
    department (e.g. two Greater Naples leads, one on Yahoo). -> (pattern, domain, basis)."""
    cands = [row] + [r for r in SIBLINGS.get((row["state"], ef.core(company)), [])
                     if r["sf_key"] != row["sf_key"]]
    for r in cands:
        dom = r["email"].split("@")[-1].lower() if "@" in r["email"] else ""
        if not dom or dom in WEBMAIL:
            continue
        pat = email_pattern(r["email"].split("@")[0], r["first_name"], r["last_name"])
        if pat:
            return pat, dom, r["email"].lower()
    return None, None, None


def page_pattern(c, mine):
    """An address pattern learned from the page itself: a staff email on the department's
    domain whose owner is named in the same text ("John Smith ... jsmith@city.gov").
    -> (pattern, domain, basis) or Nones. For rows with no lead email to learn from."""
    # Only text from the department's own pages: an address on a news page must not teach us
    # the department's pattern. The address's own domain may differ (jacksonville.gov / coj.net).
    texts = [norm(t) for u, t in snippets(c) if u and base_domain(u) in mine]
    names = set()
    for t in texts:
        for m in re.finditer(NAME, t):
            if m.group("first").lower() not in NOT_NAME and m.group("last").lower() not in NOT_NAME:
                names.add((m.group("first"), m.group("last")))
    for e in c.get("emails", []):
        local, dom = e.split("@", 1)
        if dom in WEBMAIL or INBOX.match(e) or not any(e in t.lower() for t in texts):
            continue
        for first, last in names:
            pat = email_pattern(local, first, last)
            if pat and pat != "last":                    # a bare surname is too weak a match
                return pat, dom, f"{e} ({first} {last}, named on the page)"
    return None, None, None


def ef_pdf_url():
    return "https://www.ffca.org/assets/docs/SERP/serp%20erc%20contact%20list.pdf"


def rows():
    with open(ef.OUT_FULL, encoding="utf-8") as fh:
        return {r["sf_key"]: r for r in csv.DictReader(fh)}


def main():
    import argparse
    import fire_batches
    ap = argparse.ArgumentParser()
    fire_batches.add_arg(ap)
    args = ap.parse_args()
    batch = fire_batches.get(args.batch)
    if not os.path.exists(batch["candidates"]):
        print(f"[{args.batch}] no research yet ({os.path.relpath(batch['candidates'])}); "
              "nothing to extract")
        return
    with open(batch["candidates"], encoding="utf-8") as fh:
        cands = json.load(fh)
    OUT = batch["auto"]
    by_key = {r["sf_key"]: r for r in batch["rows"]()}
    for r in by_key.values():
        SIBLINGS.setdefault((r["state"], ef.core(r["company"])), []).append(r)
    out = {k: extract(by_key[k], c) for k, c in cands.items() if k in by_key}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    conf = Counter(v["research_confidence"] for v in out.values())
    print(f"{len(out)} leads -> {os.path.relpath(OUT)}")
    for k, n in conf.most_common():
        print(f"  {n:>3}  {k}")
    print(f"  with dept inbox: {sum(bool(v['dept_email']) for v in out.values())}")


if __name__ == "__main__":
    main()
