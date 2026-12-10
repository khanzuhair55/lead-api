"""One-off: gather research candidates for the fire leads, free sources first (2026-12-01).

For each lead it looks for the decision-maker (the fire chief for a department; the academy or
program director for a college) and the department's general inbox, and saves what it found,
with the URL of every snippet, to a staging file. `extract_fire_research.py` turns that into
fields; nothing here decides who the buyer is.

Who gets what:
- FFCA booth departments, and FL academies whose contact isn't already the director or chief:
  free sources, then Firecrawl when those find nobody.
- FL academies whose contact already runs the program, and the website sign-ups: free sources
  only (no Firecrawl for sign-ups, owner's decision 2026-11-23).
- The five booth visitors that aren't departments: nothing.

Sources, cheapest first:
  1. The FFCA SERP ERC contact-list PDF. Free, fetched once.
  2. The department's own site (registry website, else the lead's email domain): the page
     plus up to 4 linked pages whose link mentions chief / staff / command / leadership /
     administration / directory / contact. Free, plain `requests`.
  3. Firecrawl, only when 1 and 2 found nobody. Chosen by the 2026-12-01 test
     (`compare_map_vs_crawl.py`): map the site root ranked by "fire chief staff command
     leadership director" (1 credit), then read the top 2 URLs, free fetch first and a full-page
     Firecrawl scrape only if that fails (1 credit each). With no website at all, one search
     (2 credits). Every paid job gets honest feedback for Firecrawl's 1-credit refund.

A saved lead is kept unless it was gathered by the old method (before map + scrape) and
nobody was found, in which case it is redone once.

    python scripts/oneoff/research_fire_leads.py --limit 3   # try a few
    python scripts/oneoff/research_fire_leads.py             # every lead, cap 250 credits
"""

import argparse
import html
import io
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)


import enrich_fire_leads as ef  # noqa: E402
import extract_fire_research as ex  # noqa: E402
import fire_batches  # noqa: E402
from firecrawl_api import Firecrawl, OutOfCredits, merge_save, single_run_lock  # noqa: E402

LOCK = os.path.join(os.path.dirname(ex.CANDIDATES), ".fire-enrichment.lock")
FFCA_PDF = "https://www.ffca.org/assets/docs/SERP/serp%20erc%20contact%20list.pdf"
VERSION = 2
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}

# Booth visitors that are not fire departments or academies: no buyer to find.
NOT_A_DEPARTMENT = {
    "ffca2026:19136738",  # Responder Resilience (media producer)
    "ffca2026:19136742",  # Orlando Firefighters Peer Support Team
    "ffca2026:19136744",  # Healing Hometown Heroes (nonprofit)
    "ffca2026:19138729",  # Cross Plains Solutions (vendor)
    "ffca2026:19139108",  # WJArchitects (architect)
}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
CHIEF = re.compile(r"fire\s+chief|chief\s+of\s+(the\s+)?(department|fire)|"
                   r"(academy|program|training)\s+(director|coordinator|manager)|"
                   r"director\s+of\s+(the\s+)?(fire|public safety)", re.I)
LINK = re.compile(r"chief|staff|command|leadership|administration|directory|contact|about|"
                  r"meet|personnel|org", re.I)
SOCIAL = re.compile(r"(^|[/.])(facebook|instagram|twitter|x|linkedin|youtube|tiktok)\.com", re.I)
FREE_WORKERS = 4          # free page fetches in flight at once, per lead
MAP_SEARCH = "fire chief staff command leadership director"
MAP_SEARCH_ACADEMY = "fire academy director training staff contact"


def fetch_free(url):
    """GET a page; return (text, links) or None. Never raises."""
    if "://" not in url:      # the registry stores some sites as bare "www.example.org"
        url = "https://" + url
    # A hard deadline: requests' read timeout is per chunk, so a server that trickles a page
    # out could hold one fetch for minutes (seen 2026-12-01). 25 s and 3 MB per page, total.
    deadline = time.time() + 25
    try:
        r = requests.get(url, headers=UA, timeout=(8, 15), allow_redirects=True, stream=True)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            r.close()
            return None
        body = b""
        for chunk in r.iter_content(65536):
            body += chunk
            if time.time() > deadline or len(body) > 3_000_000:
                break
        r.close()
    except requests.RequestException:
        return None
    raw = body.decode(r.encoding or "utf-8", errors="replace")
    links = [(urljoin(r.url, h), re.sub(r"<[^>]+>", " ", t))
             for h, t in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', raw, re.S | re.I)]
    mailtos = re.findall(r'mailto:([^"?\s>]+)', raw, re.I)
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text)
    return text + " " + " ".join(html.unescape(m) for m in mailtos), links


def windows(text, pattern, width=250, limit=8):
    out = []
    for m in pattern.finditer(text):
        s = text[max(0, m.start() - width): m.end() + width].strip()
        if not any(s[:80] in o for o in out):
            out.append(s)
    return out[:limit]


def ffca_pdf_text():
    try:
        import pypdf
        r = requests.get(FFCA_PDF, headers=UA, timeout=(10, 60))
        r.raise_for_status()
        pdf = pypdf.PdfReader(io.BytesIO(r.content))
        return ex.norm(re.sub(r"\s+", " ", " ".join(p.extract_text() or "" for p in pdf.pages)))
    except Exception as e:  # noqa: BLE001 - a missing directory must not stop the run
        print(f"FFCA PDF unavailable: {e}")
        return ""


class Lead:
    """Collects page texts for one lead and judges whether a buyer has been found."""

    def __init__(self, row):
        self.row, self.key, self.company = row, row["sf_key"], row["company"]
        self.college = ex.looks_college(self.key, self.company, row)
        self.title_re = (ex.ACADEMY_T if row.get("academy_mode") == "yes" else
                         ex.DIRECTOR_T if self.college else ex.CHIEF_T)
        self.banned = set(ef.core(self.company).split())
        self.texts = []          # (url, text)

    def add(self, url, text):
        self.texts.append((url, ex.norm(text)))

    def found_in(self, url_text_pairs):
        # A Top 50 row with a name from the sheet is done once that name shows up on a page
        # along with an email for it (or the sheet already gave one).
        last = (self.row.get("last_name") or "").lower() if self.row.get("sheet_lead") else ""
        if last:
            blob = " ".join(t for _, t in url_text_pairs).lower()
            if last in blob and (self.row.get("email") or re.search(
                    rf"[a-z0-9._%+-]*{re.escape(re.sub(r'[^a-z]', '', last))}[a-z0-9._%+-]*@", blob)):
                return True
        hits, _ = ex.find_people(url_text_pairs, self.title_re, self.banned)
        return bool(hits)

    def found(self):
        return self.found_in(self.texts)


def research(row, ffca, fc, paid_ok):
    key, company = row["sf_key"], row["company"]
    lead_domain = row["email"].split("@")[-1].lower() if "@" in row["email"] else ""
    work_domain = lead_domain if lead_domain and lead_domain not in ex.WEBMAIL else ""
    home = row["registry_website"] or (f"https://{work_domain}" if work_domain else "")
    c = {"v": VERSION, "company": company, "lead_title": row["title"],
         "lead_email": row["email"], "home": home, "pages": [], "chief_snippets": [],
         "emails": [], "inboxes": [], "ffca_pdf": [], "firecrawl": []}
    if key in NOT_A_DEPARTMENT:
        c["skip"] = "not a fire department or academy; only the lead's email gets checked"
        return c
    # force_research: look the decision-maker up even when the row's title looks like one
    # (Top 50 academies whose contact is unconfirmed or has no email; fire_batches.py).
    # force_research False: the row already has a confirmed person and email (Top 50
    # "verified" rows), so it needs no lookup whatever its title says.
    decider = (ex.is_decider(row["title"]) and not row.get("force_research")) or \
        row.get("force_research") is False
    c["lead_is_decider"] = decider
    if not paid_ok:
        c["free_only"] = True
    lead = Lead(row)

    words = [w for w in ef.core(company.split("/")[-1]).split() if len(w) > 3]
    if ffca and words:
        pat = re.compile(r"\b" + r"\s+".join(map(re.escape, words)) + r"\b", re.I)
        c["ffca_pdf"] = windows(ffca, pat, 300, 12)

    # Free: the department's own site and up to 4 relevant linked pages.
    domain = ex.site_domain(home) if home else ""
    if home:
        got = fetch_free(home)
        if not got and work_domain and ex.site_domain(home) != work_domain:
            home = f"https://{work_domain}"       # registry link dead: try the lead's domain
            domain = work_domain
            got = fetch_free(home)
        if got:
            text, links = got
            c["pages"].append(home)
            lead.add(home, text)
            # Up to 4 linked staff/contact pages, fetched 4 at a time (free, so no rate limit
            # applies; 2026-12-10: one after another, slow sites took minutes per lead).
            # Candidates keep their page order, so the same pages are chosen as before.
            seen, cands = {home}, []
            for url, label in links:
                if url in seen or ex.site_domain(url) != domain:
                    continue
                if LINK.search(label) or LINK.search(urlparse(url).path):
                    seen.add(url)
                    cands.append(url)
            with ThreadPoolExecutor(max_workers=FREE_WORKERS) as pool:
                for i in range(0, len(cands), FREE_WORKERS):
                    if len(c["pages"]) >= 5:
                        break
                    batch = cands[i:i + FREE_WORKERS]
                    for url, sub in zip(batch, pool.map(fetch_free, batch)):
                        if sub and len(c["pages"]) < 5:
                            c["pages"].append(url)
                            lead.add(url, sub[0])
        else:
            c["pages_failed"] = home

    pdf_hit = bool(not lead.college and ex.pdf_person(c["ffca_pdf"], company))
    if paid_ok and not decider and not lead.found() and not pdf_hit:
        paid_lookup(c, lead, row, home, work_domain, fc)

    for url, text in lead.texts:
        for w in windows(text, CHIEF):
            c["chief_snippets"].append({"url": url, "text": w})
    # Top 50: where the sheet's name appears, keep that text too (for its email and phone).
    last = row.get("last_name") if row.get("sheet_lead") else ""
    if last:
        rx = re.compile(rf"\b{re.escape(last)}\b", re.I)
        for url, text in lead.texts:
            if rx.search(text):
                c.setdefault("sheet_name_seen", url)
                for w in windows(text, rx, 250, 3):
                    c["chief_snippets"].append({"url": url, "text": w})
    all_text = " ".join(t for _, t in lead.texts)
    found = sorted({e.rstrip(".").lower() for e in EMAIL.findall(all_text)})
    doms = {ex.base_domain(d) for d in (domain, work_domain) if d}
    same = [e for e in found if ex.base_domain(e.split("@")[1]) in doms]
    c["emails"] = same or found[:10]
    c["inboxes"] = [e for e in c["emails"] if ex.INBOX.match(e)]
    return c


def paid_lookup(c, lead, row, home, work_domain, fc):
    """Firecrawl fallback: map + scrape on a known site, else one search."""
    company = row["company"]
    want = (f"{'academy or program director' if lead.college else 'fire chief'} name "
            f"for {company}")
    root = ""
    for cand in (home, f"https://{work_domain}" if work_domain else ""):
        if cand:
            root = "https://" + urlparse(cand if "://" in cand else "https://" + cand).netloc
            break

    if root:
        terms = MAP_SEARCH_ACADEMY if row.get("academy_mode") == "yes" else MAP_SEARCH
        links, map_id = fc.map(root, terms)
        c["firecrawl"].append({"map": root, "links": links or []})
        if links is None:
            return
        picks = pick_pages(links, lead.college)
        for url in picks:
            got = fetch_free(url)
            if got:
                c["pages"].append(url)
                lead.add(url, got[0])
                continue
            md, code, job = fc.scrape(url)
            if md is None:
                break                                   # credit cap reached
            c["pages"].append(f"{url} (firecrawl {code})")
            if md:
                lead.add(url, md)
            fc.feedback("scrape", job, lead.found_in([(url, ex.norm(md))]) if md else False,
                        url=url, missing=want)
        fc.feedback("map", map_id, lead.found(), url=root, missing=want,
                    note=f"map search '{terms}' to find the {want}")
        return

    # No website at all: one search, then read the top 2 non-social results.
    q = (f'"{company.split("/")[-1].split("(")[0].strip()}" '
         f'{"fire academy director" if lead.college else "fire chief"}'
         + (" Florida" if row["state"] in ("Florida", "") else ""))
    res, sid = fc.search(q)
    c["firecrawl"].append({"search": q, "results": res or []})
    if not res:
        return
    useful = []
    for pos, hit in enumerate(res, 1):
        if hit.get("url") and hit.get("description"):
            lead.add(hit["url"], hit["description"])
            if lead.found_in([(hit["url"], ex.norm(hit["description"]))]):
                useful.append(pos)
    for pos, hit in [(p, h) for p, h in enumerate(res, 1)
                     if h.get("url") and not SOCIAL.search(h["url"])][:2]:
        got = fetch_free(hit["url"])
        text = got[0] if got else None
        if text is None:
            md, code, job = fc.scrape(hit["url"])
            if md is None:
                break
            text = md
            c["pages"].append(f"{hit['url']} (firecrawl {code})")
            fc.feedback("scrape", job, lead.found_in([(hit["url"], ex.norm(md))]) if md else False,
                        url=hit["url"], missing=want)
        else:
            c["pages"].append(hit["url"])
        if text:
            lead.add(hit["url"], text)
            if lead.found_in([(hit["url"], ex.norm(text))]) and pos not in useful:
                useful.append(pos)
    fc.search_feedback(sid, sorted(useful), want)


GOOD_URL = re.compile(r"fire-?chief|chief-?of|command|leadership|administration|about-(us|the)|"
                      r"our-department|executive|staff|directory|fire-?rescue|fire-?department",
                      re.I)
LOW_URL = re.compile(r"battalion|division|deputy|assistant|captain|lieutenant|prevention|"
                     r"inspection|permit|hiring|job|career|news|agenda|minutes|calendar|arcgis|"
                     r"rest/services|budget|bid|rfp", re.I)


def pick_pages(links, college):
    """Choose the 2 most likely pages from map's list ourselves: map's own ranking put
    Battalion/Division chief pages above the Fire Chief's (Coral Springs, 2026-12-01)."""
    def score(i, u):
        path = urlparse(u).path.lower()
        s = 0
        if re.search(r"fire-?chief(?!s-)|/chief(?![a-z])", path) and not LOW_URL.search(path):
            s += 6
        if college and re.search(r"fire|director|program|academy", path):
            s += 4
        s += 3 * bool(GOOD_URL.search(path)) - 4 * bool(LOW_URL.search(path))
        return (-s, i)                       # ties keep map's order
    ok = [u for u in links if not u.lower().endswith((".xml", ".jpg", ".png", ".pdf"))
          and not SOCIAL.search(u)]
    return [u for _, u in sorted((score(i, u), u) for i, u in enumerate(ok))][:2]


def needs_redo(key, c, row):
    """Old-method entries (no "v") that found nobody get one more go with map + scrape."""
    if c.get("v") == VERSION or c.get("skip") or ex.is_decider(row["title"]):
        return False
    return ex.extract(row, c)["research_confidence"] == "not found"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="only the first N leads still to do")
    ap.add_argument("--cap", type=int, default=250, help="Firecrawl credit cap for this run")
    ap.add_argument("--dry-run", action="store_true", help="show what would be researched; free")
    fire_batches.add_arg(ap)
    ap.add_argument("--redo-not-found", action="store_true",
                    help="one more try (better page picking) for booth/academy leads where "
                         "nobody was found; each lead is retried at most once")
    args = ap.parse_args()
    batch = fire_batches.get(args.batch)
    OUT = batch["candidates"]
    if not args.dry_run:
        single_run_lock(LOCK)

    out = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            out = json.load(fh)
    # Rows already in Salesforce are never researched (owner's decision, 2026-12-09).
    all_rows = [r for r in batch["rows"]() if not r.get("skip_research")]
    todo = [r for r in all_rows if r["sf_key"] not in out or needs_redo(r["sf_key"],
                                                                          out[r["sf_key"]], r)]
    if args.redo_not_found:
        todo += [r for r in all_rows if r["sf_key"] in out and r not in todo
                 and not r["sf_key"].startswith("websignup:") and not out[r["sf_key"]].get("retried")
                 and not out[r["sf_key"]].get("skip") and not ex.is_decider(r["title"])
                 and ex.extract(r, out[r["sf_key"]])["research_confidence"] == "not found"]
    if args.limit:
        todo = todo[: args.limit]
    print(f"[{args.batch}] {len(out)} leads saved; {len(todo)} to do "
          f"({sum(r['sf_key'] in out for r in todo)} redone with map + scrape)")
    if args.dry_run:
        paid = [r for r in todo if not r["sf_key"].startswith("websignup:")
                and not (ex.is_decider(r["title"]) and not r.get("force_research"))
                and r.get("force_research") is not False]
        print(f"  free sources for all {len(todo)}; Firecrawl allowed, if free finds nobody, "
              f"for {len(paid)} (cap {args.cap})")
        for src in sorted({r["source"] for r in todo}):
            print(f"  {src}: {sum(r['source'] == src for r in todo)}")
        return

    fc = Firecrawl(args.cap)
    start = fc.balance()
    ffca = ffca_pdf_text()
    try:
        for i, row in enumerate(todo, 1):
            paid_ok = not row["sf_key"].startswith("websignup:")
            c = research(row, ffca, fc, paid_ok)
            if row["sf_key"] in out and out[row["sf_key"]].get("v") == VERSION:
                c["retried"] = True
            out[row["sf_key"]] = c
            got = ex.extract(row, c)
            print(f"{i:>3}/{len(todo)} {row['company'][:42]:<42} "
                  f"{(got['buyer_name'] or '-')[:22]:<22} {got['research_confidence'][:30]:<30} "
                  f"credits {fc.spent}")
            merge_save(OUT, {row["sf_key"]: c})          # save as we go
            fc.guard(start)                               # real balance vs the cap
    except OutOfCredits as e:
        print(f"\nStopped: Firecrawl says the account is out of credits ({e}). Progress saved.")

    end = fc.balance()
    print("\n" + fc.summary())
    if None not in (start, end):
        print(f"Balance {start} -> {end}: {start - end} credits net of refunds")
    print(f"-> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
