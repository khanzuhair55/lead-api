# Working conventions for this project

## Git workflow
Follow this order at the end of a session, or after a meaningful chunk of work:
1. Check `git status` at the start of a session to see if anything's uncommitted from before.
2. Make the code/config changes.
3. Update `README.md` and/or `SCHEMA.md` if this session's changes made either stale (see "Docs to keep in sync" below) — do this *before* committing, not as a follow-up commit.
4. Commit — code changes and any doc updates together, in the same commit, with a message describing what changed and why (not just "update").
5. Ask before pushing ("push too?") rather than assuming — pushing is a separate, explicit step from committing.

### Two branches: `main` for changes, `reports` for automation output (since 2026-10-19)
- **`main`** holds code, docs and deliberate data changes only.
- **`reports`** holds the generated reports: `data/base-health.md` (nightly),
  `data/leads-shortlist.md` and `data/digest.md` (Mondays). Cron commits them there
  through `report_commit.py`, which uses git plumbing so it never switches branches or
  touches the checkout, index or working tree. **Never merge `reports` into `main`**
  and never check it out to work on; it is an append-only log.
- On `main` those three files are git-ignored. The scripts still write them into
  `data/` locally, so the latest copy is always on disk; their history is
  `git log reports -- data/base-health.md` or `git show reports:data/base-health.md`.
- A **manual** re-run commits the same way, e.g.
  `python scripts/report_commit.py -m "Shortlist re-run - … (Orgs:+N/-M …)" data/leads-shortlist.md`.
  Keep the `Orgs:+N/-M` form in shortlist subjects; `digest.py` parses it.
- `data/base-health-baseline.json` stays on `main`: it changes only on a deliberate
  `--update-baseline`, which is a real decision, not automation output.
- **Push both:** `git push origin main reports` (still only when asked).
- **Both branches were rewritten on 2026-10-19.** `main` dropped the 61 old automated
  commits (127 → 66; the 7 commits that mixed a report with real changes kept their real
  changes). `reports` holds **only** the three report files and only commits that
  changed them: 69, of which 6 are early snapshots labelled "Report snapshot from: …"
  (the report half of a code commit). The untouched original history is kept on the tag
  `pre-reports-split`, so commit IDs quoted before that date (e.g. `954df9f`,
  `f351219`) still resolve with `git show`; they are on neither branch. (The tag
  `reports-before-cleanup` is the intermediate state and can be ignored.)

## Remote
Private GitHub repo: `github.com/khanzuhair55/lead-api` (renamed from `airotone-api`
on 2026-11-23; `origin` is `github-khanzuhair55:khanzuhair55/lead-api.git`). Push/pull via the
`github-khanzuhair55` SSH host alias (see `~/.ssh/config`) — not plain `github.com`,
which resolves to a different account's key on this machine.

## Repo layout (since 2026-10-19)
- `scripts/` — everything that runs regularly plus shared helpers; `scripts/oneoff/` —
  scripts that built the base once. Run them as `python scripts/<name>.py` from anywhere.
- Every path goes through `scripts/paths.py` (`ROOT`, `DATA`, `SEEDS`, `AUDIT`,
  `REVIEWS`, `EXPORTS`). **Never build a path from a script's own `__file__`**: that
  points inside `scripts/`, and a script would quietly look for `scripts/data/`.
- `sync.py` and `run_shortlist_weekly.sh` at the root are **forwarders the crontab calls**
  (the crontab can't be edited from the automation environment). They `exec` the real
  scripts in `scripts/`. Don't put logic in them, and don't delete them unless the
  crontab is changed by hand to call `scripts/` directly.
- `docs/` — the detailed write-ups below; `docs/reference/` — original overview .docx/.pdf.
- `data/` — the three generated reports (git-ignored on `main`, history on `reports`)
  and `base-health-baseline.json`; `data/seeds/` input CSVs; `data/audit/` prune and
  merge plans and backups; `data/reviews/` written analyses; `data/exports/` one-off CSVs.
  New plans and backups go to `data/audit/`, new write-ups to `data/reviews/`.
- `sf_auth_test.py` lives in `scripts/`, not `oneoff/`: `sf_lead_sync.py` imports its
  login function.

## Docs to keep in sync
When a change affects any of these, update it as part of the same commit:
- `README.md` — setup and usage instructions
- `docs/SCHEMA.md` — live Airtable schema snapshot. This is a point-in-time reference,
  not auto-generated — re-query the Airtable meta API
  (`GET /v0/meta/bases/{AIRTABLE_BASE_ID}/tables`) if it might be stale before
  trusting it.
- `docs/SHORTLISTING.md` — the BD lead shortlisting workflow: field ownership, tuning
  knobs, data quirks, and how to verify a change.
- `docs/SALESFORCE.md` — the Airtable → Salesforce lead sync: Salesforce-side setup
  (External Client App, FLS, custom fields), the per-segment rollout and what
  each blocked segment is waiting on, and the open decisions (enrichment
  precedence, duplicate records, cadence).
- `docs/FIRECRAWL.md` — Firecrawl use for lead enrichment (the fire-lead scripts in
  `scripts/oneoff/`): what each call costs, the spend guards, which leads get paid
  research, the spend log and open items. Update the spend log after any paid run.
- `docs/RURAL_PIPELINE.md` — the `Rural Pipeline` Airtable base (separate from the
  main base `AIRTABLE_BASE_ID` points to): how its two tables are synced from
  the main base's four target views, the Salesforce-staging role it plays, and
  the read-only-synced-field constraint on contact enrichment.
- `docs/OPERATIONS.md` — the human-facing runbook: schedule, running by hand, every
  base-health check and what to do about it, the prune and merge workflow,
  troubleshooting, branches. Update it with any change to those; the README only
  summarises and links here.
- `docs/FIXES.md` — log of silent-failure bugs. Add an entry when fixing a bug that
  failed quietly rather than erroring.

## Field ownership (hard rule)
On `Orgs`, `SORHS`, `SRHAS` and `Facilities`: **code owns `BD Shortlisted` and `BD
Shortlist Notes`; the human owns `Target Status`.** No script may ever write
`Target Status`.

On `Orgs`, `SORHS` and `SRHAS`: **code owns `fullState`; the human owns
`firstName` and `lastName`.** `fullState` is derived — `fill_full_state.py` joins
`state` against `States.code` and writes `States.name`, correcting a wrong value in
place, so never hand-edit it. `firstName`/`lastName` are yours: `derive_sorhs_names.py`
only ever fills a *blank* cell and never overwrites a name you typed. It also never
writes the literal `Unknown` — an empty `lastName` is the research queue, and the
`Unknown` placeholder is substituted at Salesforce payload time only
(`FIELD_FALLBACKS` in `sf_lead_mappings.py`). Writing it back into Airtable would
erase the only thing separating "researched, nobody found" from "not yet researched".

On `Orgs`, **the human owns `sfready`** — the final tick before a row is pushed to
Salesforce. `sf_lead_sync.py orgs` requires both `Target Status = Target` and
`sfready`; no script ever writes it.

On `Orgs` specifically: **code owns `orgKeys`; the human owns `orgName`.** `orgKeys`
holds the upstream `Awards.awardeeName` values that identify the record and is what
`sync.py` matches on — never edit it in the UI. `orgName` is a display label the sync
writes only on create, so renaming it is safe and permanent. Merging two orgs by hand
means moving the loser's `orgKeys` lines onto the keeper *before* deleting it,
otherwise the next sync recreates the loser. A record with empty `orgKeys` is inert:
the sync will never update it again. (Before 2026-08-24 the sync merged on `orgName`,
which turned every UI rename into a duplicate — see `FIXES.md`.)

On `Orgs`, **code owns `BD Lanes`** (added 2026-11-17): which shortlist lane(s) the
record clears (`RPM`, `Fire/EMS`). `shortlist_leads.py` keeps it current on *every*
non-excluded Org, decided ones included. It is a classification, not a decision, so
the freeze below does not cover it.

**The freeze on decided records is scoped to the shortlisting fields.** No script
may change `BD Shortlisted` or `BD Shortlist Notes` on a record that has a
`Target Status` set — any value, including `Candidate`. Breaking that can
silently un-target a committed lead or resurface a rejected one; it's what makes
re-running `shortlist_leads.py` safe. See `SHORTLISTING.md`.

Other fields on a decided record are **not** frozen. Contact enrichment is
expected to write `Email`/`Phone`/etc. onto `Target` records — that's the point
of it, and it can neither un-target nor resurface anything. (Amended 2026-08-24:
this rule previously read "no script may modify a record that has one set",
which would have blocked enrichment outright. The intent was always to protect
the human's decision from being overwritten by a re-run, not to make the whole
record read-only.)

(`Facilities` has these fields as of 2026-08-13 but no scoring logic yet — the
rule applies the moment the field exists, not just once a script writes to it.)

## Testing against the live base
Never write sentinel or test values into live records to manufacture a
verification signal. Use a dedicated throwaway record and delete it afterwards, or
ask first. When verifying idempotency, remember a UI edit between snapshot and run
is indistinguishable from a script write — diff the actual fields before concluding
the code did it.

## Running the sync manually
`sync.py` prints to stdout; only cron's redirect puts anything in `sync.log`. A bare
`python sync.py` leaves no trace, so the log's last entry stays whatever failed last —
which reads as "still broken" even when the sync is fine. Always append:
```
python sync.py >> sync.log 2>&1
```
`sync.log` and `sync_state.json` are both git-ignored. When the log and the base seem to
disagree, `sync_state.json` is the tiebreaker for "did a run actually finish?" — it's
written only after the summary block, so its mtime and counts can only come from a run
that got all the way through.

## Known open items
- **Duplicate guard in `shortlist_leads.py` is BUILT (2026-10-19).** `mark_duplicates()`
  groups Orgs by name with case, punctuation and spacing ignored, *plus state*, and
  shortlists one record per group. If any record in a group has a `Target Status`,
  every undecided twin is suppressed, because otherwise the twin resurfaces a `Passed`
  org or lists a `Target` org a second time. Suppressed records are listed at the end of
  `data/leads-shortlist.md`. **The sync still creates these duplicates.** The 2026-08-24
  fix stopped *renames* from creating them, but RCJ spells one awardee several ways
  across awards ("Inc." / "Inc", "–" / "-", curly / straight apostrophe, ALL CAPS) and
  the sync keys one Org per exact spelling: 27 groups on 2026-10-19, including Nemours
  and UETN, which are `Target` on one record and `Passed` on the other. The guard stops
  the shortlist double-counting; merging them (`merge_orgs.py`) or normalising keys in
  the sync is the real fix and is not done. `South Dakota (Rural Strong grants)` has
  state `MI`; it's now excluded as a non-buyer, but the coding is wrong upstream.
- **Value-level base health checks are BUILT (2026-09-01).** `check_base_health.py`
  runs after each nightly sync, called from the end of `sync.py` itself. **There is no
  cron wrapper and the crontab is unchanged** — `/var/at/tabs` is root-only, so the
  crontab cannot be edited from the automation environment; hanging the checks off the
  end of the sync is what actually schedules them. `--no-health-check` skips them.
  They never change the sync's exit status: the sync has already written
  `sync_state.json` by then, and a checker problem must not retroactively turn a good
  sync into a failed one. Read-only; report in `data/base-health.md`
  (committed on change, to the `reports` branch), comparison point in `data/base-health-baseline.json`
  (refresh only via `--update-baseline`, never automatically — a self-updating
  baseline absorbs the drift it exists to detect).
  **Two tiers, and the split is load-bearing.** ERROR (exit 1) is structural: a state
  code that is neither a `States.code` nor a known territory, a code disagreeing with
  its own row's name, an unexpected blank match key, a table collapsed >25%, `States`
  not at 51. WARN (exit 0) is drift: null rates more than 5pp above baseline,
  counts moving >10%. `activityType` at 12% empty is upstream reality with no local
  remedy — halting the pipeline nightly over it would be worse than the condition.
  **Stale drift is measured here too, and only here (added 2026-09-02).** `sync.py`
  passes `run()` the set of Airtable record ids it wrote; the checker subtracts that
  from the base and reports the remainder per table. Row counts cannot see this —
  Awards 1841 → 1841 reads as stable whether or not a third of it is stale. Awards and
  Orgs only: untouched Opportunities/Events are the deliberate OPEN/CLOSING_SOON and
  UPCOMING filters, and States' one untouched row is the `US` pseudo-row, so counting
  those would bury the signal. Never ERROR, and WARN only on >10% growth over
  baseline — the level is a standing condition, the movement is the news. Run
  standalone the checker has no touched set and says "not measured"; do not "fix" that
  by treating a missing set as everything-stale.
  **The state check has three layers because one is not enough.** Shape (2 uppercase
  letters) alone would have missed the real 2026-08-04 bug: `AL` and `VI` are both
  shape-valid. Membership against `States.code` catches Virginia→`VI`; only
  **name/code agreement** catches Alaska→`AL`, since `AL` is a valid member. That
  layer derives the expected code *from the row's name*, not by looking the stored
  code up — a lookup finds nothing for a code missing from `States` and lets the
  miscoding through. Longest-name-first matching, or every West Virginia row
  mis-derives as Virginia.
  **Two allowlists that will look like bugs later.** The three keyless `Orgs` are
  pinned by record id (two have whitespace in `orgName`); a *fourth* blank is an
  ERROR. And `Facilities` legitimately carries 41 territory/DC codes — PR, DC, FM,
  VI, MP, MH, GU, AS, PW — because it was seeded by hand from a wider source than the
  RCJ feed, so territory codes there are silent and elsewhere are a WARN. Note `VI`
  is both a legitimate Facilities value and the historical Virginia bug value; the
  name layer is what tells them apart.
  **Two more checks added 2026-10-19, both Awards-only and both needing the touched set
  (so "not measured" when run standalone).** *Duplicate awards*: a stale award that is an
  exact copy of one the sync wrote tonight, by the same rule as `prune_awards.py --rule
  exact`. WARN on any, since it means RCJ reissued ids and the base double-counts those
  awards; the fix is a reviewed prune, never automatic. *Awards gone*: stale awards
  bucketed by days since `Awards.lastSeenInRCJ` (1–6, 7–29, 30+, or blank = stale before
  tracking began). Measurement only, never a WARN. It exists because absence from one
  pull proves nothing (RCJ withdraws and republishes whole states), so any future
  "exclude awards gone 30+ days" rule should be built on this history, not a snapshot.
  Not wired into `run_shortlist_weekly.sh`. Running post-sync makes an ERROR a signal,
  not prevention — the data is already written. Gating the shortlist run on it is the
  obvious next step and is where blocking would actually prevent something.
- **RCJ published Oregon and Alaska rosters on 2026-08-24/25**: 143 OR and 142 AK
  awards, all FY2026, $252M combined. Verified genuinely new — zero of them match an
  existing (awardeeName, federalAmount) pair, so this is not the regenerated-id
  duplication seen with Utah. Two consequences: the next shortlist run will show a
  large `+N new`, and the "Oregon fell from 235 orgs to 2" item below predates this
  data and should be re-checked against it rather than trusted as written.
- **Duplicate Orgs cleanup is done (2026-08-31).** The legacy duplicates left by the
  orgName-keyed upsert (`FIXES.md`) were triaged and merged in two passes via
  `merge_orgs.py`: Orgs 1295 → 1237, 58 records removed, shared-award groups 49 → 2.
  Plans and per-run backups are in `data/audit/org-merge-plan-2026-08-31*.json` and
  `data/audit/org-merge-backup-*.json`; the reasoning is in `data/reviews/org-triage-2026-08-31.md`.
  Three records remain with empty `orgKeys` **and this is correct**: `ORCHWA`,
  `Oregon Wellness Network (OWN)` and `Kent Health Department` are real orgs that share
  a joint award with a keyed partner. They are inert — the sync will never update them —
  because one award naming several organisations cannot be expressed by a model that
  derives one Org per `awardeeName`. Update them by hand if their awards ever change.
  The `Molina Healthcare of Texas` pair staged in `data/audit/org-merge-plan-2026-08-31c.json`
  **is already merged** (checked 2026-10-19): the keeper holds both aliases in `orgKeys`
  and the absorbed record no longer exists. This item had simply not been updated.
- **Verification found what the triage missed.** The triage inspected only stranded
  records, so the Molina pair — fully keyed on both sides — never appeared in it. When
  hunting duplicate Orgs, check *both* empty `orgKeys` and repeated `orgName`; neither
  alone is sufficient.
- **Always build Airtable clients with `airtable_client.make_api()`, never
  `pyairtable.Api(...)` directly (2026-10-13).** pyairtable 3.4.0 accepts `timeout=`
  and silently never sends it, so a plain `Api(token, timeout=(10, 30))` has *no*
  timeout. That is how the 2026-10-13 nightly sync hung for 8.5 hours in an Awards
  upsert (`FIXES.md`). `make_api` injects the timeout into every request and keeps
  pyairtable's retries. Bare `requests` calls need an explicit `timeout=` too.
  As a second line of defence, `sync.py` and `shortlist_leads.py` call
  `run_guard.guard_run()` first: a 30-minute wall-clock cap (normal sync about 4
  minutes) that ends a hang as a traceback and exit 1, and line-buffered output so
  `sync.log` always shows the last step reached. **An empty day in `sync.log` used to
  mean a hung run, not a missed cron.** Check `ps` for a live `sync.py` before
  suspecting cron or sleep.
- **Weekly digest (2026-10-19).** `digest.py` builds `data/digest.md` (1 / 2 / 4-week
  windows) from the `reports` branch's history of `data/base-health.md` and `data/leads-shortlist.md`,
  with no API calls. `run_shortlist_weekly.sh` runs it after the shortlist and commits it
  locally. A night with no health commit is reported as missed, which is how a hung or
  crashed sync shows up. The same history also feeds a published dashboard
  (`python scripts/digest.py --dashboard DIR` writes its row tables). That page is
  https://claude.ai/artifact/7EiSA4JEenoj2r4cHcudap, pinned in the claude.ai sidebar, and
  is refreshed by the Claude desktop scheduled task `weekly-digest-page-refresh`
  (Mondays ~09:07, after the 03:00 cron), not by cron: cron cannot upload to claude.ai.
  It only runs while the Claude app is open, otherwise at next launch. The task reads
  the repo and swaps the page's data; it never commits, pushes or touches Airtable.
- **UI field renames break the scripts.** Fields are renamed by hand in Airtable and
  nothing tells the code. On 2026-08-04 `Orgs.entityType` → `orgType` killed the nightly
  sync for three days, and the same pass renamed SORHS/SRHAS out from under
  `shortlist_leads.py`. `sync.py` now runs `preflight_schema_check()` against
  `WRITTEN_FIELDS` before its first write — **keep that map in step with the record
  builders**. `shortlist_leads.py` has no such guard; it 422s on load instead, which is
  loud enough. After any UI rename, run both. Renaming `Orgs.orgName` is the one
  exception — that is now explicitly safe (see "Field ownership").
  **A rename can also change a column's contents, not just its name** — the same pass
  turned `SORHS.State` from full state names into 2-letter codes, which a name-only fix
  would have joined against nothing, silently zeroing every SORHS state signal. It also
  mis-coded two rows (Alaska→`AL`, Virginia→`VI`; both fixed 2026-08-06). So after a
  rename, check the *values*, not only that the field names resolve.
- **Stale-record drift now also affects States.** `WY` is in Airtable but no longer
  returned by RCJ. The row counts mislead: RCJ's 50 includes a `US` national pseudo-row,
  so it supplies only 49 real states, and Airtable's 51 is 50 real states plus `US`. That
  `US` row is a non-state sitting in `States` — harmless today (no SORHS row joins it) but
  something the drift cleanup will trip over. Same never-deletes cause as below.
- **Stale-record drift (Awards) — measured 2026-08-31, and now actively harmful.**
  `sync.py` only upserts, never deletes, so records RCJ stops returning stay forever.
  Current: Airtable 1780 awards. **479 are stale** and **208 that RCJ returns are not
  in the base yet**.
  **RCJ's own count is volatile — do not treat any single pull as truth.** On
  2026-08-31 the 07:00 UTC sync saw 1308 awards; a pull the same afternoon returned
  1517 (+209, 185 of them Alaska). An earlier run logged `Δ (-124)`: the dataset
  shrinks as well as grows. RCJ's pagination is sound (`total` agrees, no overlapping
  pages), so this is real upstream churn, not a paging artefact.
  The important part is *why*: **RCJ regenerated Alaska's award ids.** 148
  (awardeeName, federalAmount) pairs appear on both sides under different ids — 152
  records — which is the same regenerated-id churn logged for Utah in
  `KNOWN_DUPLICATE_AWARD_IDS`. Stale by state: AK 167, DE 120, UT 65, MI 45, OK 18,
  KS 18. Missing-but-returned by state: AK 185, SD 13, NJ 10.
  Consequence, and this is new: every night the sync adds the new ids and keeps the
  old, so Alaska accumulates **two records for one award**. (Corrected 2026-10-12: this
  used to say `score_orgs()` sums award amounts and so duplicates inflate the ranking.
  It doesn't — it takes the *max* `federalAmount` (`shortlist_leads.py:216`), and
  `relevant_activity` and keywords are a boolean and a union. Duplicates bloat the table
  and skew the `activityType` null rate; they do not move the shortlist.)
  The skiplist cannot fix this: it filters the RCJ *payload*, and the superseded ids
  are no longer in it. The fix is pruning the 152 superseded records from Airtable.
  **Prune only on positive supersession**, never on absence: "an Airtable award whose
  id RCJ no longer returns, whose (awardeeName, federalAmount) matches an id RCJ now
  *does* return". Given the volatility above, absence from one pull means nothing — an
  award missing at 07:00 can be back by 18:00, and pruning on a single snapshot would
  delete live records that the next sync then recreates. Deletion is irreversible, so
  **ask before pruning anything**. `prune_awards.py` implements this, and **the Alaska
  prune was applied on 2026-08-31 19:00 — 152 records deleted, not staged.** Plan in
  `data/audit/award-prune-plan-2026-08-31.json`, recovery backup in
  `data/audit/award-prune-backup-20260831-190058.json` (the only way back: RCJ no longer
  returns those ids, so the sync cannot recreate them).
  **Now measured nightly** — see the `## Stale records` section of
  `data/base-health.md` and its git history for the trend (334 Awards / 84 Orgs on
  2026-09-02). The numbers no longer require an ad-hoc script.
  **By 2026-10-12 this is the dominant WARN source** — 55% of Awards stale, AK reissued
  repeatedly, and `prune_awards.py` cannot handle "N dead vs 1 live" groups. Per-state
  breakdown and the proposed fix are in `data/reviews/rcj-drift-review-2026-10-12.md`.
  **`--rule exact` added 2026-10-19 and is now the default.** By October RCJ reissued
  ids without touching the text, so an orphan qualifies only when RCJ returns exactly
  one award with its (awardeeName, federalAmount) *and* the same state, fiscalYear and
  full programDescription. That rule excludes Girdwood, Arctic Slope, the OHCA pair and
  Southern Inyo by construction, so it runs on ALL states. The old count-balancing rule
  is `--rule balanced` and keeps its `--states AK` default. Plans are now dated per day
  (`data/audit/award-prune-plan-YYYY-MM-DD.json`) so `--generate` cannot overwrite an old one.
  **Applied 2026-10-19: 1195 records deleted** (AK 979, MS 160, SD 40, KS 15, OK 1),
  folding onto 438 live awards; Awards 5654 → 4459. Plan in
  `data/audit/award-prune-plan-2026-10-19.json`, recovery backup in
  `data/audit/award-prune-backup-20261019-101401.json` (the only way back). Verified after:
  zero deleted ids present, all 438 live counterparts present, shortlist scores
  unchanged. **The base-health baseline was re-recorded right after**, from a full sync
  so stale counts are included. Expect RCJ to keep reissuing ids: re-run
  `--generate` and review when the stale numbers in `data/base-health.md` climb again.
  **Applied 2026-11-17: 60 records deleted** (WV 57, DE 2, KS 1; all one-for-one onto
  60 distinct live awards, 60/60 titles matching), clearing the nightly "duplicate
  awards" WARN; Awards 7180 → 7120. Plan `data/audit/award-prune-plan-2026-11-17.json`,
  backup `data/audit/award-prune-backup-20261117-091256.json`. Verified after: zero
  deleted ids present, all 60 live counterparts present. Baseline not re-recorded.
  **Verified holding after the 2026-09-01 sync**: zero pruned ids present again, zero
  duplicate upstream ids in the base. Three Alaska `(awardeeName, federalAmount)` pairs
  do appear more than once — Girdwood Health Clinic 3×$100k, Arctic Slope Native
  Association 2×$500k and 2×$2M — and they are **not** duplicates: each row is a
  distinct project with its own `programDescription`, and RCJ reissued them under new
  ids exactly as it did the rest. Do not "clean" them. This is the same trap as the
  OHCA pair below — the pair key is not unique, so always read the descriptions before
  concluding anything is a duplicate.
  **Its `--states` default of `AK` is load-bearing, not a convenience.** Matching on
  balanced counts alone also flags 17 records in MI/CA/PA/KS/MO/OK — and one of them is
  the OHCA $800,000 pair that `sync.py` documents as deliberately *not* a duplicate
  (a community care referral platform and a maternal remote-monitoring award that merely
  share an amount). Pruning those would delete a live record. Read
  `data/reviews/award-prune-review-2026-08-31.md` before widening `--states`.
- **RCJ is publishing awards with an empty `activityType` (noticed 2026-09-01).** The
  2026-09-01 sync created 213 records and **198 of them have no `activityType`**;
  base-wide it is now 214 of 1841 (12%), concentrated in AK (185) and SD (13). Every
  other field — `federalAmount`, `programDescription`, `fiscalYear`, `state` — is
  populated, so this is upstream data quality, not a sync bug, and `sync.py` already
  coerces the missing value to `""` rather than failing.
  It is not cosmetic: `relevant_activity` is worth 20 of ~102 points in
  `shortlist_criteria.py`, and `shortlist_leads.py` can only award it when
  `activityType` is in `RELEVANT_ACTIVITY`. So the newly-published Alaska orgs are
  scored 20 points light against orgs whose awards predate the change, and the
  weekly Monday shortlist run will rank them low for a reason that has nothing to do
  with fit. Keyword scoring on `programDescription` still works, which softens it.
  Decide whether to re-check RCJ for backfill before trusting the next Alaska ranking.
  This is exactly the class of failure the value-level base health checks above were
  meant to catch — a field that resolves fine by name and is empty in substance.
- `fitScore`, `connectorValue`, `rhtpLane` on the Orgs table are TODO and now
  arguably dead: the BD scoring logic they were meant to hold ended up in
  `shortlist_criteria.py` / `shortlist_leads.py` instead. Decide whether to
  back-fill them from the shortlist score or drop the fields. Note `sync.py` no
  longer wipes them (see `FIXES.md`), so they can hold a value now.
- `SORH Contacts` is deliberately not wired into shortlisting. SORHS carries the
  org-level `Primary Email`/`Phone`; SORH Contacts carries names and titles with no
  contact details. Decision: use it directly in the Airtable UI when a named human
  is needed — no linking or scripted join required. Don't "fix" this.
- `KNOWN_DUPLICATE_AWARD_IDS` in `sync.py` is a manually-audited skiplist of
  duplicate award records — check there before assuming an award is "missing."
- `SORHS`, `SORH Contacts`, `SRHAS`, `rhtp spotlight 50` tables were manually
  seeded from CSVs in `data/` — no script automates re-importing them. (`SORHS`
  and `SRHAS` are now read by `shortlist_leads.py`, which also writes their
  `BD Shortlisted`/`BD Shortlist Notes` fields — but the seeding is still manual.)
- Orgs contains non-organizations — program line-items, evaluation contracts, TBD
  vendors — because it's derived from `Awards.awardeeName`. `EXCLUDE_NAME_PATTERNS`
  in `shortlist_criteria.py` filters the known ones; expect to add more. **This is
  load-bearing since the 2026-08-03 criteria change:** `COUNTS` is now `None` on every
  table, so junk names are no longer quietly out-ranked off the bottom of the list —
  they get ticked. Check `data/leads-shortlist.md` after each run and add patterns.
- `DESCRIPTION_KEYWORDS` weights should be tuned against measured hit counts, not
  intuition — each pattern carries its org-hit count as a comment. `\bcopd\b` and
  `\basthma\b` were the two highest-weighted patterns and match **zero** awards; they
  stay as future-proofing. Conversely `workforce`/`value-based`/`transformation`/
  `infrastructure` hit 75–92 orgs each and are deliberately *not* keywords (RHTP
  boilerplate, would flatten the ranking). See the "not keywords" block in the file.
- **Oregon fell from 235 orgs to 2** under the 2026-08-03 criteria (`MIN_SCORE["Orgs"]
  = 30`). Mostly correct — the OR rows clustering at 28–29 are aggregates ("35 Rural
  Hospitals in Oregon", "100 Rural Health Clinics in Oregon"), not buyers, and those
  patterns are now excluded. Not yet confirmed that no *real* Oregon org is sitting
  just under the gate. Worth one pass through the 28–30 band before trusting it.
- **Keyword scoring ignores `MIN_AWARD_AMOUNT`.** `score_orgs()` builds the
  `DESCRIPTION_KEYWORDS` blob from *all* of an org's awards, while the relevance and
  amount bonuses respect the $25k floor — so a $1 placeholder award whose description
  says "telehealth" still scores full keyword points. Arguably intended (text signal is
  independent of funding size) but never decided. The 8→33 keyword expansion makes it
  bite harder than it used to.
