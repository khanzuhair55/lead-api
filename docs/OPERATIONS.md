# Operations

How to run, watch and repair the pipeline day to day. The README has the overview; this
is the detail. History behind most of these rules is in [FIXES.md](FIXES.md).

## What runs, and when

| When | What | Writes |
|---|---|---|
| Nightly 02:00 (cron) | `sync.py` → `fill_full_state.py` → `check_base_health.py` | Airtable; `sync.log`; `sync_state.json`; `data/base-health.md` committed to `reports` |
| Mondays 03:00 (cron) | `run_shortlist_weekly.sh`: `shortlist_leads.py` → `digest.py` | `BD Shortlisted` in Airtable; `shortlist.log`; `data/leads-shortlist.md` and `data/digest.md` committed to `reports` |
| Mondays ~09:07 | Claude desktop scheduled task `weekly-digest-page-refresh` | the [digest page](https://claude.ai/artifact/7EiSA4JEenoj2r4cHcudap); sends a short summary |

- The crontab calls `sync.py` and `run_shortlist_weekly.sh` **at the repo root**. Those
  two files only hand over to the real scripts in `scripts/`. Don't put logic in them,
  and don't delete them unless you change the crontab (`crontab -e`) to call `scripts/`
  directly.
- The page refresh runs only while the Claude app is open; if the app is closed it runs
  at the next launch. It reads the repo and updates the page; it never commits, pushes
  or touches Airtable. Find it in the app's **Scheduled** section. Clicking **Run now**
  once approves the tools it uses, so an unattended run doesn't stop on a permission
  prompt.
- Nothing automated pushes to GitHub. Push both branches when you choose:
  `git push origin main reports`.

### Guardrails
- **30-minute cap.** `sync.py` and `shortlist_leads.py` stop themselves after 30 minutes
  (`scripts/run_guard.py`) with a `RunTimeLimitExceeded` traceback and exit 1. A normal
  sync takes about 4 minutes; a slow-but-working Airtable day has taken 10.
- **Real timeouts.** Every Airtable client is built with `airtable_client.make_api()`.
  The pyairtable library silently ignores its own `timeout` argument, which once let a
  sync hang for 8.5 hours. Any new script must use `make_api()` too.
- **Logs update line by line,** so a run that stalls still shows the last step it
  reached.

## Running things by hand

```
python sync.py >> sync.log 2>&1                      # the nightly sync, exactly as cron runs it
python scripts/check_base_health.py                  # health checks only (some can't measure standalone; see below)
python scripts/shortlist_leads.py --dry-run          # preview the shortlist, no Airtable writes
./run_shortlist_weekly.sh                            # the full Monday run: shortlist + digest + commits
python scripts/digest.py                             # rebuild data/digest.md from history
```

- **Always append the sync to `sync.log`.** A bare `python sync.py` prints to the
  terminal and leaves the log showing whatever failed last, which reads as "still
  broken" when the sync is fine.
- **Did a run finish?** `sync_state.json` is written only after the summary block, so
  its time and counts can only come from a finished run. If the log and the base seem
  to disagree, trust it.
- **A shortlist run by hand** (`python scripts/shortlist_leads.py`, not the wrapper)
  doesn't commit its report. Record it on `reports` yourself, keeping the
  `Orgs:+N/-M` form the digest reads:
  `python scripts/report_commit.py -m "Shortlist re-run - 2026-10-19 (Orgs:+0/-42 SORHS:+0/-0 SRHAS:+0/-0)" data/leads-shortlist.md`
- **"Rows synced" in the sync summary** is the size of this run's RCJ pull, not the
  table. It's normally smaller: the sync never deletes, and Opportunities and Events are
  pulled filtered (OPEN/CLOSING_SOON, UPCOMING).

## Base health

`check_base_health.py` runs after every sync and writes `data/base-health.md`. It
checks what the base *contains*, not just that its fields exist.

### Errors (exit 1): something is structurally wrong; fix it by hand
| Check | Means | Do |
|---|---|---|
| State code not real | a `state` that is neither a `States.code` nor a US territory | correct the row in Airtable |
| State code disagrees with name | e.g. Alaska stored as `AL` (a real code, the wrong state) | correct the row |
| Unexpected blank match key | an Org with empty `orgKeys` beyond the 3 known joint-award orgs; the sync can no longer update it | restore its keys, or merge it |
| Duplicate match key | two records claim the same key; the next sync will fail | see "Match-key check failed" below |
| Table collapsed | a table lost more than 25% of its rows since the last run | find out what deleted them before anything else runs |
| `States` not at 51 | 50 states plus the `US` row | check for a deleted or duplicated State |

### Warnings (exit 0): drift worth knowing about
| Check | Threshold | Usually means | Do |
|---|---|---|---|
| Row counts | a table moved more than 10% | RCJ published or withdrew a batch | look at the digest; nothing if expected |
| Null rates | a scoring field more than 5 points emptier than baseline | upstream data got worse (e.g. RCJ sending awards with no `activityType`) | nothing to fix locally; note it if it affects scoring |
| Stale drift | stale records grew more than 10% over baseline | RCJ stopped returning records | check the duplicate-awards line; prune only if they're copies |
| **Duplicate awards** | any | RCJ reissued award ids, so the base holds two rows for one award | run the award prune (below) |
| Territory codes | a territory code outside `Facilities` | possibly a mis-coded state | check the row (`Facilities` legitimately has PR, DC, GU…) |

### Measured, never a warning
- **Stale records**: rows the last sync didn't write, per table. Absence from one pull
  proves nothing. RCJ withdraws and republishes whole states (Michigan went 158 → 18 →
  73 awards in two weeks).
- **How long stale awards have been missing**: 1–6, 7–29, 30+ days, from
  `Awards.lastSeenInRCJ` (tracked since 2026-10-19; older ones show as "before
  tracking"). This history is what a future "ignore awards gone 30+ days" rule would
  rest on.

Stale, duplicate-award and time-missing figures need to know what the sync just wrote,
so they only appear when the checks run from `sync.py`. Standalone they say "not
measured", which is expected.

### Resetting the baseline
The warnings compare against `data/base-health-baseline.json`. Reset it only after
deciding the current state is the new normal (e.g. after a prune, or a large RCJ intake
you've checked):
```
python scripts/check_base_health.py --update-baseline
```
Run standalone, this keeps the previous stale counts, because it can't measure them.
To record stale counts too, reset straight after a full sync, as was done on
2026-10-19. **Never automate this**: a baseline that updates itself absorbs the drift it
exists to catch. The baseline lives on `main`; commit it with a message saying why.

## Cleanup: pruning awards and merging Orgs

Both delete Airtable records, which can't be undone except from the backup file they
write. Always review the plan, and get a yes before `--apply`.

### Award prune — `scripts/prune_awards.py`
For awards RCJ reissued under a new id. The base keeps the old row and adds the new
one.
1. `python scripts/prune_awards.py --generate` writes
   `data/audit/award-prune-plan-<today>.json` and prints counts by state and what it
   left alone.
2. Review the plan. Each entry names the old and new award id, awardee, amount and
   state.
3. `python scripts/prune_awards.py --plan data/audit/award-prune-plan-<date>.json`
   (dry run) re-checks every entry against RCJ right now and drops any that no longer
   qualify.
4. `… --apply` writes `data/audit/award-prune-backup-<timestamp>.json` with every record
   in full, then deletes. That backup is the only way back.
5. Re-run the health checks via a sync; consider resetting the baseline.

**The rule (`--rule exact`, the default):** an old row is pruned only if RCJ returns
exactly one award with the same awardee and amount, **and** the same state, fiscal year
and full description. Never on absence alone. Known look-alikes that must never be
pruned are excluded by that rule: Girdwood Health Clinic and Arctic Slope Native
Association (several distinct projects at one amount), OHCA's two $800,000 awards, and
Southern Inyo (different descriptions). The older `--rule balanced` (count matching,
`--states AK` by default) exists for reissues that rewrote the text; read
`data/reviews/award-prune-review-2026-08-31.md` before widening its states.

### Orgs merge — `scripts/merge_orgs.py`
For two Org records that are the same organisation. Write a plan in `data/audit/`:
```json
{"groups": [{"keep": "recKEEP…", "keep_name": "…", "absorb": ["recLOSE…"],
             "absorb_names": ["…"], "note": "why"}],
 "delete_only": []}
```
`python scripts/merge_orgs.py --plan <file>` is a dry run; `--apply` moves the absorbed
records' `orgKeys` and award links onto the keeper, then deletes them, backing each up
to `data/audit/org-merge-backup-<timestamp>.json`. It never writes `Target Status`:
if an absorbed record's decision differs from the keeper's it prints a NOTE, so you can
carry the decision over by hand, because which record wins is a BD decision. Records
under `delete_only` are refused if they still have `orgKeys` (the sync would recreate
them) or a `Target Status`. When hunting duplicates, check **both** empty `orgKeys` and repeated
names; neither alone finds them all. Today's open case is the 27 spelling-variant
groups (e.g. "Inc." vs "Inc"); the shortlist hides the twins, but they aren't merged.

## Troubleshooting

### Sync stops at `[0/5] Checking schema`
```
Schema check failed — the base no longer matches what sync.py writes.
  ✗ Orgs: unknown field 'entityType' — renamed in the UI?
      live fields on Orgs: orgName, state, orgType, awardCount, …
```
A field was renamed in Airtable. Nothing has been written. Update the record builder
and `WRITTEN_FIELDS` in `scripts/sync.py` together, using the new name from the list.
A rename also breaks the shortlist, so run `python scripts/shortlist_leads.py --dry-run`
afterwards. Check the field's **values** too, not just its name: a 2026-08-04 rename
also switched a column from state names to codes.

### Sync stops at `Match-key check failed`
```
  ✗ Orgs.orgKeys: 'Superior Health Plan' claimed by 2 records (recGEc…, recUdz…)
```
Two records claim one key, so Airtable would refuse the update partway through. Decide
which survives, move the other's `orgKeys` lines onto it and delete it, or use a merge
plan. The loser may carry a human's `Target Status`, so this is never automatic.

### RCJ returns 403
Look at the response body:
- an **HTML** nginx page means RCJ's edge blocked the request's User-Agent. The key is
  fine. `sync.py` sends its own User-Agent (`RCJ_HEADERS`); any new RCJ client must too.
- **JSON** `{"error":"Invalid or revoked API key."}` is a real key problem.

Quick check that bypasses the edge rule:
```
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $RCJ_API_KEY" \
  https://rhtp.amemobile.net/api/v1/states
```

### A day is missing from `sync.log` (or from the digest's nightly runs)
Before suspecting cron or a sleeping Mac, check whether the sync is still running:
`ps -axo pid,etime,command | grep sync.py`. A hung run used to leave the log empty for
the day. Since 2026-10-13 it ends itself after 30 minutes with a traceback. To stop one
by hand and still see where it froze, use `kill -INT <pid>`, not a plain kill.

### Sync crashed on a repeated award id
RCJ's paging occasionally returns one award twice in a single pull. The sync now keeps
the last copy and prints a warning instead of failing. If it recurs, nothing needs
doing.

## Branches and pushing
- **`main`**: code, docs and deliberate data changes (including the health baseline).
- **`reports`**: only `data/base-health.md`, `data/leads-shortlist.md` and
  `data/digest.md`, one commit per change, written by `scripts/report_commit.py`
  without switching your checkout. Never merge it into `main` or check it out to work on.
  Read it with `git log reports -- data/base-health.md` or
  `git show reports:data/digest.md`.
- Push both: `git push origin main reports`.
- `main` and `reports` were rewritten on 2026-10-19 to separate the two. The untouched
  original history is the tag `pre-reports-split`, so older commit ids quoted in docs
  still open with `git show`.
- After a fresh clone, create the local branch with
  `git branch reports origin/reports` before the automation first runs.
