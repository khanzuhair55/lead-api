#!/bin/bash
# Weekly BD shortlist refresh. Run by cron (see README.md) after the nightly
# sync.py has had a chance to bring in fresh Awards/Orgs data.
set -euo pipefail
cd "/Users/zuhairkhan/Documents/airo api"

output=$(/opt/anaconda3/bin/python3 shortlist_leads.py)
echo "$output"

if ! git diff --quiet -- data/leads-shortlist.md; then
  summary=$(echo "$output" | grep '^MACHINE_SUMMARY ' | sed 's/^MACHINE_SUMMARY //')
  git add data/leads-shortlist.md
  git commit -m "Weekly BD shortlist refresh - $(date +%F) (${summary:-no summary captured})"
fi

# 1/2/4-week digest, built from the git history the commits above just extended, so
# it includes this morning's shortlist. Isolated from `set -e`: the shortlist is
# already committed, and a digest problem must not make the weekly run look failed.
if /opt/anaconda3/bin/python3 digest.py; then
  if ! git diff --quiet -- data/digest.md; then
    git add data/digest.md
    git commit -m "Weekly digest - $(date +%F)"
  fi
else
  echo "! digest.py failed; shortlist is unaffected"
fi
