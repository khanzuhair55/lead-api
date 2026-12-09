"""Send queued Firecrawl ratings to claim the refunds a capped day left behind (2026-12-09).

Firecrawl refunds 1 credit for the first honest rating of a job, up to a daily limit. Once
the limit is reached the research and verify scripts queue their remaining ratings in
`data/exports/firecrawl-feedback-queue.json` (git-ignored: it holds feedback tokens) instead
of sending them, because a rating sent during the limit earns nothing. This sends them.

Free: it makes no paid calls. It stops when Firecrawl reports the daily limit again and
leaves the rest queued. A rating Firecrawl rejects (too old, unknown job) is dropped, since
resending it won't help; Firecrawl doesn't publish how long a job stays rateable, so the
summary says what was actually accepted. `run_fire_enrichment.py` runs this first.

    python scripts/oneoff/firecrawl_feedback_flush.py
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

from firecrawl_api import Firecrawl, queue_load, single_run_lock  # noqa: E402


def main():
    if not queue_load():
        print("Feedback queue is empty; nothing to send.")
        return
    single_run_lock(os.path.join(EXPORTS, ".fire-enrichment.lock"))
    fc = Firecrawl(cap=0)                       # cap 0: no paid call can be made
    before = len(queue_load())
    sent, refunded, dropped, left = fc.flush_queue()
    print(f"Feedback queue: {before} waiting -> {sent} sent ({refunded} credits refunded), "
          f"{dropped} dropped as no longer accepted, {left} still queued"
          + (" (daily limit reached again; run this tomorrow)" if left else ""))


if __name__ == "__main__":
    main()
