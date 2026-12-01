"""One-off test: which Firecrawl approach finds a fire chief more cheaply? (2026-12-01)

Compares, on two departments whose free fetch failed and whose chief we already know:
  A. map + scrape: `POST /v2/map` ranked by "fire chief staff command leadership", then
     scrape the top 2 URLs as plain markdown. At most 3 credits per department.
  B. capped crawl: `POST /v2/crawl` from the department's registry URL, limited to 5 pages
     whose path mentions fire, chief, staff, command, leadership or director. At most 5.

Both start from the registry website, which is all the real pipeline would have. Ocoee's
registry URL is a 404 and Punta Gorda blocks plain requests, so these are the hard cases
the paid fallback exists for.

Credits are measured twice: what each response reports, and the change in
`GET /v2/team/credit-usage` remainingCredits around each method (that endpoint is free).
Honest feedback is sent on map and scrape jobs when a job id comes back (1-credit refund).
Nothing is written to Salesforce, Airtable or the lead files.

    python scripts/oneoff/compare_map_vs_crawl.py
"""

import json
import os
import re
import sys
import time
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import EXPORTS, ROOT  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

FC = "https://api.firecrawl.dev/v2"
OUT = os.path.join(EXPORTS, "map-vs-crawl-2026-12-01.json")
TOTAL_CAP = 16
GAP = 6.5            # seconds between paid calls: Free plan allows 10/min
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)

DEPTS = [
    {"name": "Ocoee Fire Department", "chief": "Smothers",
     "start": "https://www.ocoee.org/Departments/Fire/"},
    {"name": "City of Punta Gorda Fire Department", "chief": "Gibbs",
     "start": "https://www.ci.punta-gorda.fl.us/government/fire"},
]
MAP_SEARCH = "fire chief staff command leadership"
CRAWL_PATHS = [".*[Ff]ire.*", ".*[Cc]hief.*", ".*[Ss]taff.*", ".*[Cc]ommand.*",
               ".*[Ll]eadership.*", ".*[Dd]irector.*"]


def headers():
    return {"Authorization": f"Bearer {os.environ['FIRECRAWL_API_KEY']}"}


def call(method, path, body=None, timeout=90):
    """Return (status, json-or-text). Never raises on HTTP errors; never retries."""
    try:
        r = requests.request(method, f"{FC}/{path}", json=body, headers=headers(),
                             timeout=(10, timeout))
    except requests.RequestException as e:
        return None, f"{e.__class__.__name__}"
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, r.text[:300]


def remaining():
    st, d = call("GET", "team/credit-usage")
    if st == 200 and isinstance(d, dict):
        return (d.get("data") or {}).get("remainingCredits")
    print(f"  credit-usage unavailable ({st}): {str(d)[:200]}")
    return None


def job_id(d):
    if not isinstance(d, dict):
        return None
    for v in (d.get("id"), (d.get("data") or {}).get("metadata", {}).get("scrapeId")
              if isinstance(d.get("data"), dict) else None):
        if isinstance(v, str) and UUID.match(v):
            return v
    return None


def feedback(endpoint, jid, url, found, dept):
    if not jid:
        return "no job id"
    body = {"endpoint": endpoint, "jobId": jid, "url": url,
            "rating": "good" if found else "bad",
            "note": f"Looking for the fire chief of {dept['name']}."}
    if found:
        body["valuableSources"] = [{"url": url, "reason": "names the fire chief"}]
    else:
        body["missingContent"] = [{"topic": f"fire chief name for {dept['name']}"}]
    st, d = call("POST", "feedback", body, timeout=30)
    if st == 200 and isinstance(d, dict):
        return f"refunded {d.get('creditsRefunded')}" + (
            " (daily cap reached)" if d.get("dailyCapReached") else "")
    return f"feedback rejected ({st}): {str(d)[:150]}"


def has(text, dept):
    return bool(re.search(dept["chief"], text or "", re.I))


def method_map_scrape(dept):
    root = "https://" + urlparse(dept["start"]).netloc
    res = {"method": "map + scrape", "reported": 0, "pages": [], "found_on": None, "notes": []}
    st, d = call("POST", "map", {"url": root, "search": MAP_SEARCH, "limit": 20})
    res["reported"] += 1
    if st != 200 or not isinstance(d, dict):
        res["notes"].append(f"map failed ({st}): {str(d)[:200]}")
        return res
    links = [(lk.get("url") if isinstance(lk, dict) else lk) for lk in d.get("links", [])]
    res["map_top"] = links[:5]
    map_jid = job_id(d)
    for url in links[:2]:
        time.sleep(GAP)
        st, s = call("POST", "scrape", {"url": url, "formats": ["markdown"],
                                        "onlyMainContent": True, "proxy": "auto"})
        res["reported"] += (s.get("data") or {}).get("metadata", {}).get("creditsUsed", 1) \
            if isinstance(s, dict) and isinstance(s.get("data"), dict) else 1
        md = (s.get("data") or {}).get("markdown", "") if isinstance(s, dict) and \
            isinstance(s.get("data"), dict) else ""
        code = (s.get("data") or {}).get("metadata", {}).get("statusCode") \
            if isinstance(s, dict) and isinstance(s.get("data"), dict) else st
        found = has(md, dept)
        res["pages"].append(f"{url} [{code}]{' <- chief' if found else ''}")
        if found and not res["found_on"]:
            res["found_on"] = url
        res["notes"].append(f"scrape feedback: {feedback('scrape', job_id(s), url, found, dept)}")
    res["notes"].append("map feedback: " + feedback("map", map_jid, root,
                                                     bool(res["found_on"]), dept))
    return res


def method_crawl(dept):
    res = {"method": "capped crawl", "reported": None, "pages": [], "found_on": None,
           "notes": []}
    st, d = call("POST", "crawl", {
        "url": dept["start"], "limit": 5, "includePaths": CRAWL_PATHS,
        "scrapeOptions": {"formats": ["markdown"], "onlyMainContent": True}})
    if st != 200 or not isinstance(d, dict) or not d.get("id"):
        res["notes"].append(f"crawl rejected ({st}): {str(d)[:300]}")
        return res
    cid, deadline, s = d["id"], time.time() + 180, {}
    while time.time() < deadline:
        time.sleep(5)
        st, s = call("GET", f"crawl/{cid}", timeout=60)
        if isinstance(s, dict) and s.get("status") in ("completed", "failed", "cancelled"):
            break
    if not isinstance(s, dict):
        res["notes"].append(f"crawl status unreadable ({st}): {str(s)[:200]}")
        return res
    res["notes"].append(f"status {s.get('status')}, {s.get('completed')}/{s.get('total')} pages")
    res["reported"] = s.get("creditsUsed")
    for page in s.get("data", []) or []:
        meta = page.get("metadata", {}) or {}
        url = meta.get("sourceURL") or meta.get("url") or "?"
        found = has(page.get("markdown", ""), dept)
        res["pages"].append(f"{url} [{meta.get('statusCode')}]{' <- chief' if found else ''}")
        if found and not res["found_on"]:
            res["found_on"] = url
    if s.get("status") != "completed":
        res["notes"].append("crawl did not finish within 3 minutes; credits may still accrue")
    return res


def main():
    if not os.environ.get("FIRECRAWL_API_KEY"):
        sys.exit("FIRECRAWL_API_KEY is not set in .env")
    start = remaining()
    print(f"remainingCredits at start: {start}")
    if start is not None and start < TOTAL_CAP + 5:
        sys.exit(f"Only {start} credits left; the test needs up to {TOTAL_CAP}. Stopping.")

    results = []
    for dept in DEPTS:
        for fn in (method_map_scrape, method_crawl):
            before = remaining()
            t0 = time.time()
            r = fn(dept)
            r["seconds"] = round(time.time() - t0, 1)
            time.sleep(3)                       # let the balance catch up
            after = remaining()
            r["balance_delta"] = (before - after) if None not in (before, after) else None
            r["dept"] = dept["name"]
            results.append(r)
            print(f"\n== {dept['name']} | {r['method']}")
            print(f"   found chief ({dept['chief']}): {'YES on ' + r['found_on'] if r['found_on'] else 'no'}")
            print(f"   credits: reported {r['reported']}, balance change {r['balance_delta']}"
                  f" | {r['seconds']}s")
            if r.get("map_top"):
                print("   map top 5: " + " | ".join(r["map_top"]))
            for p in r["pages"]:
                print(f"   read: {p}")
            for n in r["notes"]:
                print(f"   note: {n}")
            time.sleep(GAP)

    end = remaining()
    print(f"\nremainingCredits at end: {end}"
          + (f" (spent {start - end} net of refunds)" if None not in (start, end) else ""))
    print("\nSummary")
    for r in results:
        print(f"  {r['dept'][:36]:<36} {r['method']:<13} chief {'yes' if r['found_on'] else 'NO ':<3}"
              f"  credits {r['balance_delta']}  {r['seconds']}s")
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"start": start, "end": end, "results": results}, fh, indent=1)
    print(f"-> {os.path.relpath(OUT)}")


if __name__ == "__main__":
    main()
