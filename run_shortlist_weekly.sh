#!/bin/bash
# Forwarder kept at the repo root because cron calls this path (Mondays 03:00).
# The real wrapper is scripts/run_shortlist_weekly.sh; exec keeps cron's log
# redirect and exit status exactly as before.
exec "$(dirname "$0")/scripts/run_shortlist_weekly.sh" "$@"
