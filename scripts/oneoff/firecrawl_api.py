"""Small Firecrawl v2 REST client for the fire-lead scripts (2026-12-01).

Why a client of our own instead of the SDK: every call here has to be counted, capped, throttled
and never retried after a billable error. Rules, all from the v2 docs and the 2026-12-01
map-vs-crawl test (`compare_map_vs_crawl.py`):

- map 1 credit; scrape 1 per page (markdown only, no JSON/query formats, which are +4);
  BUT a PDF is billed per PDF page. On 2026-12-01 a few budget and audit PDFs cost ~1,200
  credits while this client counted 1 each, so: document URLs are refused before any call,
  every scrape caps PDF parsing at 2 pages, each call's real `creditsUsed` is what's counted,
  any single call over MAX_PER_CALL stops the run, and `guard()` compares the real account
  balance against the cap after every lead; search 2 per
  10 results; Orbisearch email-verify 1 at this team's price. Balance checks are free.
- An error page (403/404/5xx) is still billed, so a failed URL is never retried.
- 429 -> wait and retry (not billed); 402 -> OutOfCredits, which callers treat as "stop cleanly".
- At most one paid call every GAP seconds (Free plan: 10/min for scrape, map and search).
- Honest feedback after each job claims the 1-credit refund Firecrawl offers. A rating is
  "good" only when that job produced what we needed.

The API key comes from FIRECRAWL_API_KEY in .env and is never printed.
"""

import hashlib
import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from paths import ROOT  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

BASE = "https://api.firecrawl.dev/v2"
GAP = 6.5
COST = {"map": 1, "scrape": 1, "search": 2, "verify": 1}
MAX_PER_CALL = 5          # anything dearer than this is a surprise: stop and look
DOCUMENT = re.compile(r"\.(pdf|docx?|xlsx?|pptx?)(\?|$)|/DocumentCenter/|/docs/default-source/|"
                      r"/files/[0-9a-f]{6,}/|/ArchiveCenter/|/AgendaCenter/ViewFile", re.I)
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


class OutOfCredits(Exception):
    """Out of credits, over the cap by the real balance, or one call cost far more than
    expected. Callers stop cleanly with progress saved."""


LOCK_ENV = "FIRE_ENRICH_LOCK_HELD"
_lock_fh = None


def single_run_lock(path):
    """Refuse to start while another fire-enrichment run is going. Two overlapping runs
    (2026-12-01) researched the same leads twice and raced on the email cache. The lock is an
    OS file lock, so it is released automatically when the process ends, even on Ctrl+C or a
    crash. run_fire_enrichment.py holds it for the whole chain and tells its steps so."""
    global _lock_fh
    if os.environ.get(LOCK_ENV) == "1":
        return
    import fcntl
    _lock_fh = open(path, "w")
    try:
        fcntl.flock(_lock_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Another fire-enrichment run is already going (lock: "
                 f"{os.path.relpath(path)}). Let it finish, or stop it, then re-run.")
    _lock_fh.write(str(os.getpid()))
    _lock_fh.flush()


def merge_save(path, updates, indent=1, sort_keys=False):
    """Write `updates` into the JSON object at `path`, keeping any keys another writer added
    since we read it, rather than overwriting the file with our older copy."""
    import json
    current = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            current = json.load(fh)
    current.update(updates)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(current, fh, indent=indent, sort_keys=sort_keys)
    os.replace(tmp, path)


class Firecrawl:
    def __init__(self, cap, log=print):
        key = os.environ.get("FIRECRAWL_API_KEY")
        if not key:
            sys.exit("FIRECRAWL_API_KEY is not set in .env")
        self.s = requests.Session()
        self.s.headers["Authorization"] = f"Bearer {key}"
        self.cap, self.log = cap, log
        self.spent, self.refunded = 0, 0
        self.calls = {k: 0 for k in COST}
        self.feedback_off = set()          # endpoints whose feedback was rejected
        self.daily_cap = False
        self._last = 0.0

    # -- plumbing ---------------------------------------------------------------
    def can(self, kind):
        return self.spent + COST[kind] <= self.cap

    def _wait(self):
        gap = GAP - (time.time() - self._last)
        if gap > 0:
            time.sleep(gap)
        self._last = time.time()

    def _req(self, method, path, body=None, headers=None, timeout=90, paid=True):
        for attempt in range(3):
            if paid:
                self._wait()
            try:
                r = self.s.request(method, f"{BASE}/{path}", json=body, headers=headers,
                                   timeout=(10, timeout))
            except requests.RequestException as e:
                return None, e.__class__.__name__
            if r.status_code == 429 and attempt < 2:       # not billed: wait and retry
                time.sleep(20 * (attempt + 1))
                continue
            if r.status_code == 402:
                raise OutOfCredits(r.text[:200])
            try:
                return r.status_code, r.json()
            except ValueError:
                return r.status_code, r.text[:300]
        return 429, "rate limited"

    def _bill(self, kind, d=None, url=""):
        """Count what Firecrawl says the call cost (creditsUsed), not what we expected."""
        used = None
        if isinstance(d, dict):
            data = d.get("data") if isinstance(d.get("data"), dict) else {}
            used = (data.get("metadata") or {}).get("creditsUsed", d.get("creditsUsed"))
        cost = used if isinstance(used, (int, float)) and used >= 0 else COST[kind]
        self.spent += cost
        self.calls[kind] += 1
        if cost > MAX_PER_CALL:
            raise OutOfCredits(f"one {kind} call cost {cost} credits ({url[:80]}); stopped so "
                               "nothing like it repeats")

    def guard(self, start_balance):
        """Stop when the real balance has fallen by more than the cap since the run began.
        The balance endpoint is free, so this is checked after every lead."""
        if start_balance is None:
            return
        now = self.balance()
        if now is not None and start_balance - now > self.cap:
            raise OutOfCredits(f"balance fell {start_balance - now} credits this run, over the "
                               f"cap of {self.cap}")

    @staticmethod
    def _job_id(d):
        if not isinstance(d, dict):
            return None
        data = d.get("data") if isinstance(d.get("data"), dict) else {}
        for v in (d.get("id"), (data.get("metadata") or {}).get("scrapeId"), data.get("id")):
            if isinstance(v, str) and UUID.match(v):
                return v
        return None

    # -- endpoints --------------------------------------------------------------
    def balance(self):
        st, d = self._req("GET", "team/credit-usage", paid=False, timeout=30)
        if st == 200 and isinstance(d, dict):
            return (d.get("data") or {}).get("remainingCredits")
        return None

    def map(self, url, search, limit=20):
        """-> (list of urls, job id) or (None, None) when over the cap or failed."""
        if not self.can("map"):
            return None, None
        st, d = self._req("POST", "map", {"url": url, "search": search, "limit": limit})
        self._bill("map", d, url)
        if st != 200 or not isinstance(d, dict):
            self.log(f"    map failed ({st}): {str(d)[:150]}")
            return None, None
        links = [lk.get("url") if isinstance(lk, dict) else lk for lk in d.get("links", [])]
        return [u for u in links if u], self._job_id(d)

    def scrape(self, url):
        """Full page as markdown (onlyMainContent off: city sites put the chief in a side
        panel). -> (markdown, status code, job id); markdown is "" on failure."""
        if not self.can("scrape"):
            return None, None, None
        if DOCUMENT.search(url):
            return "", "skipped: document", None          # never pay per page for a PDF
        st, d = self._req("POST", "scrape", {"url": url, "formats": ["markdown"],
                                             "onlyMainContent": False, "proxy": "auto",
                                             "parsers": [{"type": "pdf", "maxPages": 2}]})
        self._bill("scrape", d, url)
        data = d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) else {}
        code = (data.get("metadata") or {}).get("statusCode", st)
        md = data.get("markdown", "") if code == 200 else ""
        return re.sub(r"\s+", " ", md), code, self._job_id(d)

    def search(self, query, limit=5):
        """-> (results [{url, title, description}], search id) or (None, None)."""
        if not self.can("search"):
            return None, None
        st, d = self._req("POST", "search", {"query": query, "limit": limit})
        self._bill("search", d, query)
        if st != 200 or not isinstance(d, dict):
            self.log(f"    search failed ({st}): {str(d)[:150]}")
            return None, None
        data = d.get("data", {})
        web = data.get("web", []) if isinstance(data, dict) else data
        return ([{"url": w.get("url"), "title": w.get("title"),
                  "description": w.get("description")} for w in web], d.get("id"))

    def verify(self, email):
        """Orbisearch people/email-verify through the REST scrape endpoint. The request id
        is derived from the address, so a retried call is not charged twice.
        -> (record dict or None, raw response)."""
        if not self.can("verify"):
            return None, None
        rid = "verify-" + hashlib.sha1(email.lower().encode()).hexdigest()[:24]
        st, d = self._req("POST", "scrape", {"alexandria": {
            "provider": "orbisearch", "capability": "people/email-verify",
            "options": {"email": email}}}, headers={"x-request-id": rid}, timeout=120)
        self._bill("verify", d, email)
        rec = _find_status(d)
        token = _find_key(d, "feedbackToken")
        if rec is not None and token:
            rec = {**rec, "_feedback_token": token}
        return rec, d

    # -- feedback (refunds) -----------------------------------------------------
    def _feedback_result(self, endpoint, st, d):
        if st == 200 and isinstance(d, dict):
            got = d.get("creditsRefunded") or 0
            self.refunded += got
            if d.get("dailyCapReached"):
                self.daily_cap = True
            return got
        self.feedback_off.add(endpoint)
        self.log(f"    feedback for {endpoint} rejected ({st}); turned off for this run")
        return 0

    def feedback(self, endpoint, job_id, good, url=None, missing=None, note=None):
        """map / scrape feedback. Skipped without a job id."""
        if not job_id or self.daily_cap or endpoint in self.feedback_off:
            return 0
        body = {"endpoint": endpoint, "jobId": job_id, "rating": "good" if good else "bad"}
        if url:
            body["url"] = url
        if note:
            body["note"] = note
        if good and url:
            body["valuableSources"] = [{"url": url}]
        if not good:
            body["missingContent"] = [{"topic": missing or "the information requested"}]
        st, d = self._req("POST", "feedback", body, paid=False, timeout=30)
        return self._feedback_result(endpoint, st, d)

    def search_feedback(self, search_id, useful_positions, missing):
        if not search_id or self.daily_cap or "search" in self.feedback_off:
            return 0
        if useful_positions:
            body = {"rating": "good", "valuableResults": [
                {"source": "web", "position": p} for p in useful_positions]}
        else:
            body = {"rating": "bad", "missingContent": [{"topic": missing}]}
        st, d = self._req("POST", f"search/{search_id}/feedback", body, paid=False, timeout=30)
        return self._feedback_result("search", st, d)

    def alexandria_feedback(self, rating, rationale, token, email_domain):
        """Rate one verification, as the reply's own nextStep asks (endpoint "alexandria",
        the result's feedbackToken): 1 credit back per rated call, up to a daily limit."""
        if not token or self.daily_cap or "alexandria" in self.feedback_off:
            return 0
        body = {"endpoint": "alexandria", "rating": rating, "tokens": [token],
                "requestedWebsite": {"url": f"https://{email_domain}",
                                     "requestedFunctionality": "is this email address "
                                                               "deliverable"},
                "objective": "check that fire-department lead emails are deliverable before "
                             "a marketing send",
                "rationale": rationale}
        st, d = self._req("POST", "feedback", body, paid=False, timeout=30)
        return self._feedback_result("alexandria", st, d)

    def summary(self):
        parts = ", ".join(f"{k} {v}" for k, v in self.calls.items() if v)
        return (f"Firecrawl: {self.spent} credits by our count ({parts or 'no calls'}), "
                f"{self.refunded} refunded, cap {self.cap}")


def _find_key(obj, key):
    if isinstance(obj, dict):
        if isinstance(obj.get(key), str):
            return obj[key]
        vals = obj.values()
    elif isinstance(obj, list):
        vals = obj
    else:
        return None
    for v in vals:
        hit = _find_key(v, key)
        if hit:
            return hit
    return None


def _find_status(obj):
    """The verification record sits somewhere under data.alexandria; find the dict that
    carries a verdict rather than hard-coding a path the docs don't pin down."""
    if isinstance(obj, dict):
        if "status" in obj and ("substatus" in obj or "email" in obj) and \
                isinstance(obj.get("status"), str):
            return obj
        for v in obj.values():
            hit = _find_status(v)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = _find_status(v)
            if hit:
                return hit
    return None
