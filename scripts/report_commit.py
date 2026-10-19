"""
Commit generated reports to the `reports` branch, without touching the checkout.

    python scripts/report_commit.py -m "Base health 2026-10-20: OK" data/base-health.md

The nightly health report, the weekly shortlist and the weekly digest are automation
output, and since 2026-10-19 they live on `reports`, not `main`, so `main`'s history is
only real changes. The branch holds nothing but the report files, and every commit on
it changes one. (The older report commits were moved there too, both branches being
rewritten; the untouched original history is kept on the `pre-reports-split` tag.)

Cron runs these scripts inside the normal checkout, which sits on `main`. Switching
branches at 2am would collide with whatever is open in it, and a failed checkout would
leave the repo on the wrong branch. So this commits with git plumbing instead, and HEAD,
the index and the working tree are never touched:

    temp index ← reports' tree      (GIT_INDEX_FILE, so the real index is untouched)
    hash each file, put it in the temp index at the same path
    write-tree → if equal to reports' tree, nothing changed: no commit
    commit-tree with reports as parent
    update-ref reports, compare-and-swap against the tip we read

Commits locally only. Pushing stays a manual step: `git push origin main reports`.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from paths import ROOT

HERE = ROOT  # paths passed in are relative to the repo root
REPORTS_BRANCH = "reports"
REF = f"refs/heads/{REPORTS_BRANCH}"


def _git(*args: str, env: dict | None = None) -> str:
    return subprocess.run(["git", *args], cwd=HERE, check=True, capture_output=True,
                          text=True, timeout=60, env=env).stdout.strip()


def commit_files(paths: list[str], message: str) -> bool:
    """Commit `paths` (relative to the repo root) to `reports`. True if a commit was made.

    Never raises: a git problem must not turn a good sync or shortlist run into a
    failed one. It prints instead, which lands in the cron log.
    """
    try:
        try:
            parent = _git("rev-parse", "--verify", "-q", REF)
        except subprocess.CalledProcessError:
            # Fresh clone without the branch: start a new history holding only these
            # files, never one from HEAD, which would drag main's code in with it.
            # (After a fresh clone, `git branch reports origin/reports` is better.)
            parent = None
            print(f"  ! branch {REPORTS_BRANCH} not found locally; starting a new one")

        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
            if parent:
                _git("read-tree", REF, env=env)
            for rel in paths:
                blob = _git("hash-object", "-w", "--", os.path.join(HERE, rel))
                _git("update-index", "--add", "--cacheinfo", f"100644,{blob},{rel}", env=env)
            tree = _git("write-tree", env=env)

        if parent and tree == _git("rev-parse", f"{REF}^{{tree}}"):
            return False
        commit = _git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", message)
        # The old value makes this a compare-and-swap: if something else moved the
        # branch meanwhile, this fails loudly instead of silently dropping that commit.
        # "" as the old value means "must not exist yet".
        _git("update-ref", "-m", f"report_commit: {message[:60]}", REF, commit, parent or "")
        return True
    except (subprocess.SubprocessError, OSError) as exc:
        detail = getattr(exc, "stderr", "") or exc
        print(f"  ! could not commit {', '.join(paths)} to {REPORTS_BRANCH}: {detail}")
        return False


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("-m", "--message", required=True)
    ap.add_argument("paths", nargs="+")
    args = ap.parse_args()
    made = commit_files(args.paths, args.message)
    print(f"  ✓ committed to {REPORTS_BRANCH}: {args.message}" if made
          else f"  · no change in {', '.join(args.paths)}; nothing committed")


if __name__ == "__main__":
    sys.exit(main())
