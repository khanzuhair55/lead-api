#!/bin/bash
# Weekly BD shortlist refresh. Run by cron (see README.md) after the nightly
# sync.py has had a chance to bring in fresh Awards/Orgs data.
set -euo pipefail
cd "/Users/zuhairkhan/Documents/airo api"

output=$(/opt/anaconda3/bin/python3 scripts/shortlist_leads.py)
echo "$output"

# Generated reports are committed to the `reports` branch, not main, by
# report_commit.py, which never touches the checkout (see CLAUDE.md, Git workflow).
# It makes no commit when the file is unchanged.
summary=$(echo "$output" | grep '^MACHINE_SUMMARY ' | sed 's/^MACHINE_SUMMARY //')
/opt/anaconda3/bin/python3 scripts/report_commit.py \
  -m "Weekly BD shortlist refresh - $(date +%F) (${summary:-no summary captured})" \
  data/leads-shortlist.md

# 1/2/4-week digest, built from the git history the commits above just extended, so
# it includes this morning's shortlist. Isolated from `set -e`: the shortlist is
# already committed, and a digest problem must not make the weekly run look failed.
if /opt/anaconda3/bin/python3 scripts/digest.py; then
  /opt/anaconda3/bin/python3 scripts/report_commit.py -m "Weekly digest - $(date +%F)" data/digest.md
else
  echo "! digest.py failed; shortlist is unaffected"
fi
