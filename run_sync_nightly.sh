#!/bin/bash
# Nightly RCJ → Airtable sync, followed by the value-level base health checks.
# Run by cron (see README.md). Modelled on run_shortlist_weekly.sh.
#
# Deliberately NOT using `set -e`: the health check has to run and report even when
# the sync fails, and a sync failure must still be the exit status of this script.
set -uo pipefail
cd "/Users/zuhairkhan/Documents/airo api"

/opt/anaconda3/bin/python3 sync.py
sync_status=$?

if [ $sync_status -ne 0 ]; then
  echo "sync.py exited $sync_status — running health checks anyway to capture the state"
fi

/opt/anaconda3/bin/python3 check_base_health.py
health_status=$?

# Commit the report when it changed, so drift is visible in git history rather than
# buried in sync.log. Commit only — pushing stays a manual, asked step.
# `git status --porcelain`, not `git diff --quiet`: diff reports no change for a file
# git is not yet tracking, which would silently skip the very first report.
if [ -n "$(git status --porcelain -- data/base-health.md)" ]; then
  status=$(grep -m1 '^\*\*Status:\*\*' data/base-health.md | sed 's/^\*\*Status:\*\* //')
  git add data/base-health.md
  git commit -m "Base health $(date +%F): ${status:-no status captured}"
fi

# A sync failure outranks a health-check failure: it is the earlier and more serious
# signal, and the health result is only descriptive of a base the sync did not update.
if [ $sync_status -ne 0 ]; then
  exit $sync_status
fi
exit $health_status
