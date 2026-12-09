"""Offline checks for the Firecrawl spend guards and the refund queue (2026-12-09).

Simulates Firecrawl's replies, so it makes no network call and spends nothing. Run it after
any change to `firecrawl_api.py`, and before a paid run:

    python scripts/oneoff/test_firecrawl_guards.py

Covers the 2026-12-01 PDF overspend (FIXES.md) and the refunds lost to the daily limit.
"""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
os.environ.setdefault("FIRECRAWL_API_KEY", "test-not-a-real-key")

import firecrawl_api as F  # noqa: E402

F.GAP = 0                                    # no rate-limit pauses in a simulation
F.QUEUE = os.path.join(tempfile.mkdtemp(), "queue.json")   # never touch the real queue
JOB = "11111111-1111-4111-8111-111111111111"


class Fake(F.Firecrawl):
    """Firecrawl client whose HTTP layer replays canned replies and records requests."""

    def __init__(self, cap, replies=(), balances=()):
        super().__init__(cap, log=lambda *a: None)
        self.replies, self.balances, self.sent = list(replies), list(balances), []

    def _req(self, method, path, body=None, headers=None, timeout=90, paid=True):
        self.sent.append((path, body))
        if path == "team/credit-usage":
            return 200, {"data": {"remainingCredits": self.balances.pop(0)}}
        return self.replies.pop(0)


def page(cost, job=JOB):
    return 200, {"data": {"markdown": "Fire Chief Jane Doe",
                          "metadata": {"statusCode": 200, "creditsUsed": cost, "scrapeId": job}}}


def fb(refunded, cap=False, already=False):
    return 200, {"success": True, "creditsRefunded": refunded, "dailyCapReached": cap,
                 "alreadySubmitted": already}


RESULTS = []


def check(name, cond):
    RESULTS.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


def main():
    # 1. Documents are never sent: the 2026-12-01 overspend was a few long PDFs.
    fc = Fake(250)
    for u in ("https://x.gov/files/a05c817a8/2021-2022Finalbudget.pdf",
              "http://www.brevardfl.gov/docs/default-source/a/report.pdf",
              "https://www.hialeahfl.gov/DocumentCenter/View/19974/Resolution",
              "https://x.gov/minutes.docx?dl=1"):
        fc.scrape(u)
    check("document URLs are never sent to Firecrawl", not fc.sent and fc.spent == 0)

    # 2. A PDF without a telltale URL is capped at 2 pages.
    fc = Fake(250, [page(1)])
    fc.scrape("https://x.gov/fire-chief")
    check("every scrape caps PDF parsing at 2 pages",
          fc.sent[0][1].get("parsers") == [{"type": "pdf", "maxPages": 2}])

    # 3. One surprisingly expensive call stops the run.
    fc = Fake(250, [page(300)])
    try:
        fc.scrape("https://x.gov/odd")
        stopped = False
    except F.OutOfCredits:
        stopped = True
    check("a single call over MAX_PER_CALL stops the run", stopped)

    # 4. Spend is counted from Firecrawl's creditsUsed, not a price table.
    fc = Fake(250, [page(4), page(1)])
    fc.scrape("https://a.gov/x")
    fc.scrape("https://a.gov/y")
    check("spend uses Firecrawl's reported cost", fc.spent == 5)

    # 5. The real balance enforces the cap.
    fc = Fake(250, balances=[4400])
    try:
        fc.guard(4700)
        stopped = False
    except F.OutOfCredits:
        stopped = True
    check("a real balance drop over the cap stops the run", stopped)
    fc = Fake(250, balances=[4600])
    fc.guard(4700)
    check("a drop under the cap does not stop the run", True)

    # 6. The cap blocks the next paid call before it is made.
    fc = Fake(2, [page(1), page(1)])
    fc.scrape("https://a.gov/1")
    fc.scrape("https://a.gov/2")
    third = fc.scrape("https://a.gov/3")
    check("the cap blocks the next paid call", third[0] is None and len(fc.sent) == 2)

    # 7. Refund queue: once the daily limit shows up, ratings are queued, not lost.
    fc = Fake(250, [fb(1), fb(1, cap=True)])
    fc.feedback("scrape", "11111111-1111-4111-8111-000000000001", True, url="https://a.gov/1")
    fc.feedback("scrape", "11111111-1111-4111-8111-000000000002", True, url="https://a.gov/2")
    fc.feedback("map", "11111111-1111-4111-8111-000000000003", False, url="https://a.gov")
    fc.search_feedback("11111111-1111-4111-8111-000000000004", [], "fire chief name")
    fc.alexandria_feedback("good", "safe/deliverable", "v1.token-abc", "a.gov")
    q = F.queue_load()
    check("ratings after the daily limit are queued, not sent",
          len(fc.sent) == 2 and len(q) == 3 and fc.refunded == 2 and fc.queued == 3)

    # 8. Next day: the flush sends them, stops at the limit, keeps the rest.
    fc = Fake(0, [fb(1), fb(0, cap=True)])
    sent, refunded, dropped, left = fc.flush_queue()
    check("flush sends queued ratings and stops at the limit",
          sent == 1 and refunded == 1 and left == 2)
    fc = Fake(0, [fb(1), (410, {"error": "feedback window closed"})])
    sent, refunded, dropped, left = fc.flush_queue()
    check("flush drops ratings Firecrawl no longer accepts",
          sent == 1 and dropped == 1 and left == 0)

    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
