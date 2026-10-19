"""Guards for the cron-run scripts (`sync.py`, `shortlist_leads.py`).

Two things a per-request timeout cannot give you, added after the 2026-10-13 hang
(FIXES.md):

- **A wall-clock cap.** The Airtable timeout is the first line of defence, but it
  already failed silently once. If anything else ever blocks (a different library, a
  lock, a call nobody thought to time out), the run still ends within `seconds`, as a
  traceback in the log and a non-zero exit, instead of sitting there until the next
  night's cron starts a second copy on top of it.
- **Line-buffered output.** Cron redirects stdout to a file, which makes Python
  block-buffer it. A hung run then leaves *nothing* in the log, not even its header,
  which is indistinguishable from "cron never ran". Line buffering means the log
  always shows the last step reached.
"""

from __future__ import annotations

import signal
import sys


class RunTimeLimitExceeded(BaseException):
    """BaseException, like KeyboardInterrupt, on purpose: `sync.py` wraps its post-sync
    steps in `except Exception` so they can't fail the run, and a limit that one of
    those handlers could swallow would not be a limit."""


def guard_run(seconds: int, label: str) -> None:
    """Line-buffer stdout/stderr and abort the process after `seconds` of wall clock."""
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)

    def _abort(signum, frame):
        raise RunTimeLimitExceeded(
            f"{label} exceeded its {seconds}s run limit and was aborted. A normal run "
            f"takes a few minutes, so something is hung; the traceback above shows where."
        )

    signal.signal(signal.SIGALRM, _abort)
    signal.alarm(seconds)
