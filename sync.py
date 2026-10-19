"""Forwarder kept at the repo root because cron calls this path. The real script is
scripts/sync.py; run that directly when working by hand.

The crontab line is `cd "<repo>" && /opt/anaconda3/bin/python3 sync.py >> sync.log`.
This replaces itself with scripts/sync.py (same interpreter, same arguments, same
stdout), so cron's log redirect, exit status and run_guard's time limit all behave
exactly as if cron had called the real script.

Only when run as a program: importing a module called `sync` from the root must not
start a sync.
"""

import os
import sys

if __name__ == "__main__":
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts", "sync.py")
    os.execv(sys.executable, [sys.executable, script, *sys.argv[1:]])
