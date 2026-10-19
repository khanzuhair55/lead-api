# Airotone

Syncs data from the RCJ API (rhtp.amemobile.net) into an Airtable base, and enriches
the base with supplementary state-level data.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in the values:
   ```
   cp .env.example .env
   ```
   - `AIRTABLE_TOKEN` / `AIRTABLE_BASE_ID` — from your Airtable account
   - `AIRTABLE_TARGETS_BASE_ID` — the separate "targets" base
     (`Rural Market Segs` + `Rural Facility Targets`) that Airtable's own
     cross-base sync populates from the big base's target-filtered views;
     this is what feeds the Salesforce lead sync, not `AIRTABLE_BASE_ID`
   - `RCJ_API_KEY` — from rhtp.amemobile.net
   - `SF_CLIENT_ID` / `SF_CLIENT_SECRET` / `SF_LOGIN_URL` — from the Salesforce
     External Client App (Client Credentials Flow); `SF_LOGIN_URL` must be the
     org's My Domain URL, e.g. `https://airotoneinc.my.salesforce.com`

## Usage

Run to create the Airtable base structure (safe to re-run — existing tables are
skipped, and missing fields like `dateAdded` are added to them):
```
python scripts/oneoff/setup_airtable.py
```
Creates the 5 Airtable tables (States, Awards, Opportunities, Events, Orgs) in the
base specified by `AIRTABLE_BASE_ID`.

Run once, to enrich the States table with supplementary data from `data/seeds/rhtp_50state_airotone_bd.csv`:
```
python scripts/oneoff/enrich_states_rhtp.py
```

Run once, to layer on second-source enrichment from the RHT Program state abstracts
(`data/seeds/rht_abstracts_50state.csv`) — adds respiratory / remote-monitoring /
value-based-payment signals, the funded `rhtpLane`, a corroborating `abstractFitTier`,
and per-state outreach hooks to the States table (safe to re-run — existing fields are skipped):
```
python scripts/oneoff/enrich_states_abstracts.py
```

Run to sync data from RCJ into Airtable (safe to re-run — tracks deltas in `sync_state.json`):
```
python sync.py >> sync.log 2>&1
```
Append to `sync.log` rather than running bare — that's what the nightly cron does, and
it's the only thing that puts a run in the log. A bare `python sync.py` prints to the
terminal and leaves the log showing whatever failed last, which reads as "still broken"
long after the sync is fine. If the log and the base ever disagree, check
`sync_state.json`: it's written only after the summary block, so its mtime and counts can
only have come from a run that finished.

The summary's `rows synced` figures are **payload counts — rows in this run's RCJ pull —
not rows in the table.** They are normally smaller, and it is not a fault: the sync only
upserts and never deletes, so anything RCJ has stopped returning stays in the base; and
Opportunities and Events are pulled filtered (OPEN/CLOSING_SOON, UPCOMING), so every
closed opportunity and past event is legitimately left untouched. Table counts and the
stale gap are in [`data/base-health.md`](data/base-health.md).

Run to check the *contents* of the base, not just that its fields exist (read-only, no
writes to Airtable):
```
python scripts/check_base_health.py
```
`sync.py` runs this itself at the end of each nightly sync. It has two tiers: **ERROR** for
structural damage — a state code that is neither a `States.code` nor a known territory,
a state code that disagrees with the row's own name, an unexpected blank match key, a
table that has collapsed, `States` not at 51 rows — which exits 1; and **WARN** for
drift, such as a null rate climbing more than 5 points above baseline, which reports and
exits 0. The split is deliberate: 12% of awards arriving with an empty `activityType` is
upstream reality that cannot be fixed from here, and halting the pipeline nightly over a
condition with no local remedy is worse than the condition.

When it is run by `sync.py`, the sync hands it the set of Airtable record ids the run
wrote to, and it reports **stale drift**: rows in the base that were not in the payload.
Row counts alone cannot see this — Awards going 1841 → 1841 looks stable whether or not
a third of those rows are stale. Run standalone, the checker has no such set and reports
the drift as not measured. Stale drift never errors and only warns when it grows more
than 10% above baseline: the level itself is a standing condition, and pruning is a
deliberate, ask-first operation (`prune_awards.py`, and only on positive supersession).

Findings go to `data/base-health.md`, which is committed to the `reports` branch
when it changes (`git log reports -- data/base-health.md`), so drift is legible in git
rather than buried in `sync.log`, without filling `main`'s history.

Null rates and row counts are compared against `data/base-health-baseline.json`. Refresh
it *deliberately*, after confirming a change is expected and not a regression:
```
python scripts/check_base_health.py --update-baseline
```
Never automate that flag — a baseline that updates itself absorbs the very drift it
exists to detect.

#### If the sync stops at `[0/5] Checking schema`

Before writing anything, `sync.py` validates every field name it writes against the
live base (`preflight_schema_check()`, driven by the `WRITTEN_FIELDS` map). If a field
was renamed in the Airtable UI, the run refuses up front rather than dying partway:

```
Schema check failed — the base no longer matches what sync.py writes.
Nothing has been written. Update WRITTEN_FIELDS and the record builders together.

  ✗ Orgs: unknown field 'entityType' — renamed in the UI?
      live fields on Orgs: orgName, state, orgType, awardCount, …
```

The live field list is printed so the new name is right there. Fix both the record
builder and `WRITTEN_FIELDS` — they must stay in step — then re-run.

#### If the sync stops at `Match-key check failed`

The second preflight, `preflight_key_uniqueness()`, checks that every table's match key
points at exactly one record before anything is written:

```
Match-key check failed — a merge key points at more than one record.
Nothing has been written. Merge or remove the duplicates, then re-run.

  ✗ Orgs.orgKeys: 'Superior Health Plan' claimed by 2 records (recGEc…, recUdz…)
```

Airtable refuses a merge whose key matches two records, and without this check it does
so as an opaque 422 partway through the run. Fix the data, not the code: decide which
record survives, move the other's `orgKeys` lines onto it, and delete the loser. Which
record wins is a BD decision — the losing copy may carry a human's `Target Status` — so
nothing here merges automatically.

#### Renaming an org in the Airtable UI

Safe, and it stays. `sync.py` identifies Orgs by `orgKeys` (the upstream
`Awards.awardeeName` values), not by `orgName`, and writes `orgName` only when it first
creates the record. Rename freely.

This was not always true: until 2026-08-24 the sync merged on `orgName`, so every rename
orphaned the record and the next run recreated it under the upstream name — giving two
records for one org, both of which `shortlist_leads.py` would then shortlist. See
`FIXES.md`.

To **merge** two orgs by hand, move the loser's `orgKeys` lines onto the keeper before
deleting it. Skip that and the sync recreates the loser on the next run.

This exists because a UI rename on 2026-08-04 (`Orgs.entityType` → `orgType`) killed
the nightly sync at step 3 of 5 *after* States and Awards had been written, leaving
Opportunities and Events silently stale for three days. The traceback was in
`sync.log`, but the partial success looked like a normal run from Airtable's side.
A rename also breaks `shortlist_leads.py`, which 422s on load — check both.

#### If RCJ returns 403 Forbidden

Check the response body before assuming the API key is bad. The RCJ edge (nginx)
blocks requests sending the default `python-requests/x.y.z` User-Agent, and returns
an nginx HTML error page:
```
<html><head><title>403 Forbidden</title></head>  ← edge block, key is fine
```
The API's own auth rejection is JSON instead, and only that one means a key problem:
```
{"error":"Invalid or revoked API key."}          ← actually a key problem
```
`sync.py` sets an explicit `User-Agent` in `RCJ_HEADERS` to stay past the edge rule.
Any new script calling RCJ must do the same. A quick check that bypasses the rule
entirely (curl sends its own UA):
```
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $RCJ_API_KEY" \
  https://rhtp.amemobile.net/api/v1/states
```

### Salesforce lead sync

Phase 1 — handshake test (still separate from `sync.py`, which neither script
touches): authenticates to Salesforce (OAuth2 Client Credentials Flow) and to
Airtable, makes one trivial authenticated call to each, and prints PASS/FAIL.
```
python scripts/sf_auth_test.py
```

Phase 2 — the actual sync. Reads one segment's table from the **main** base
(`AIRTABLE_BASE_ID`) filtered to `Target Status = "Target"`, and upserts each
row into Salesforce as a `Lead` keyed on the Airtable record ID
(`Airtable_Record_Id__c`), so re-running updates existing Leads rather than
duplicating them:
```
python scripts/sf_lead_sync.py sorhs --dry-run   # print what would be sent, no writes
python scripts/sf_lead_sync.py sorhs             # actually create/update Leads
```

**Segments roll out one at a time**, as each one's contact data lands. `sorhs`
(51 Leads) and `srhas` (34 Leads — 5 of its 39 rows are skipped as SORHS
duplicates, see `SALESFORCE.md`) are enabled today; `orgs` and `facilities`
are defined but refuse to run, printing what they're blocked on. Enable a segment in [`sf_lead_mappings.py`](scripts/sf_lead_mappings.py) once its
contact data is sorted — that file is the tuning surface (which table, which
fields map to which Lead fields, what goes in `Description`), and
`sf_lead_sync.py` holds the mechanics, the same split as
`shortlist_criteria.py` / `shortlist_leads.py`.

Three things worth knowing about the mapping. `Lead.State` gets the spelled-out
state name from `fullState` (see "Full state names" below), falling back to the
2-letter code, so email-template merge fields read "Alaska" not "AK".
`Lead.LastName` — required by Salesforce — gets `lastName`, falling back to the
literal `"Unknown"`; it is deliberately *not* the org name any more, since that
put the organization in the salutation and named the Contact after the org on
Lead conversion. A Lead view filtered on `LastName = "Unknown"` is the research
queue. And fields with no natural Lead equivalent (`orgType`, NOSORH profile
URL, `BD Shortlist Notes`, and per-segment extras) are folded into the Lead's
`Description`.

#### Full state names

`Orgs`, `SORHS` and `SRHAS` store the state as a 2-letter code. `fullState` on
each holds the spelled-out name, joined from `States.name` — the base's own
source of truth for the pair, so nothing hardcodes a state list:
```
python scripts/fill_full_state.py --dry-run   # report only
python scripts/fill_full_state.py             # write
```
`sync.py` runs this itself after the Orgs upsert, so orgs created overnight get
a `fullState` the same night; `--no-full-state` skips it. Like the health
checks it never changes the sync's exit status. Rows already holding the right
value are skipped, so a re-run writes nothing. A code `States` has no row for
is reported as unresolved rather than guessed at — only `Facilities` carries
those (territory codes), and it has no `fullState` column.

#### Person names on SORHS

`SORHS` carries the email but no name; `SORH Contacts` carries names but no
email. Crossing them recovers the person:
```
python scripts/derive_sorhs_names.py            # report only (default)
python scripts/derive_sorhs_names.py --apply    # write the blanks
```
Two tiers, written to `data/reviews/sorhs-name-derivation.md` for review before you
apply. **Tier 1** (40 rows): the email local part matches exactly one person in
`SORH Contacts` for that org — `dderksen@arizona.edu` → Daniel Derksen. An
ambiguous match is rejected rather than broken by a tiebreak, and the name
written is the string a human typed, so no capitalisation is guessed.
**Tier 2** (7 rows): no contacts match but the local part parses cleanly as
`first.last` / `first.m.last`. The remaining 4 are role or opaque addresses and
stay blank.

It only ever fills a blank cell — a name you typed is never overwritten — and
it never writes `Unknown` into Airtable. That placeholder belongs in Salesforce
only; a blank `lastName` here is what makes the research queue meaningful.

The source is the main base, *not* the `Rural Pipeline` staging base, even
though that base holds the same vetted records: its synced fields are
read-only, so contact enrichment has nowhere to write. See
[`RURAL_PIPELINE.md`](docs/RURAL_PIPELINE.md). Created Leads are owned by the
`Airtable Sync` integration user, so they won't appear under "My Leads" in
the Salesforce UI — use the **All Leads** list view.

This reads `Target Status` but never writes it, per the field-ownership rule
in `CLAUDE.md`.

Full detail — Salesforce-side setup, per-segment status, and the open
decisions (contact enrichment, duplicate records, cadence) — is in
[`SALESFORCE.md`](docs/SALESFORCE.md).

### BD lead shortlisting

Scores Orgs / SORHS / SRHAS and ticks `BD Shortlisted` on everything scoring at or
above that table's `MIN_SCORE`, so there's a reviewable queue instead of a whole base
to sort through:
```
python scripts/shortlist_leads.py
python scripts/shortlist_leads.py --dry-run    # report only, no Airtable writes
```

**Field ownership is the rule everything else follows:** code owns `BD Shortlisted`
and `BD Shortlist Notes`; you own `Target Status`. The script never writes
`Target Status`, and never touches a record that has one set — a decided record is
frozen. Records still undecided are recomputed each run, so the flag goes on *or off*
as criteria change, and the queue always reflects the current criteria.

Tune the criteria in [`shortlist_criteria.py`](scripts/shortlist_criteria.py) — score gate,
scoring weights, award-text keywords, noise filters — then re-run. Scoring is national:
there is no geographic weighting, so an org is judged on what its awards fund and on its
state's RHT abstract signals. It reads both `Awards.activityType` (a coarse bucket) and
`Awards.programDescription` via `DESCRIPTION_KEYWORDS`, which is where the real detail
is: respiratory, remote monitoring, telehealth, chronic care management, digital health,
technology and innovation language. That award-level signal beats the state-level
abstract tags — it's what this awardee was funded for, not what their state wrote in its
plan. `shortlist_leads.py` holds the mechanics and shouldn't need editing. Every run
prints a per-table delta
(new / removed / skipped-already-decided) and regenerates
`data/leads-shortlist.md`, which is committed to the `reports` branch so
`git log -p reports -- data/leads-shortlist.md` shows what a criteria change did.

The recurring loop — `sync.py` runs nightly via cron, and `shortlist_leads.py` runs
weekly via cron using [`run_shortlist_weekly.sh`](scripts/run_shortlist_weekly.sh):
```
0 2 * * *  cd "…/airo api" && python sync.py >> sync.log 2>&1
0 3 * * 1  cd "…/airo api" && ./run_shortlist_weekly.sh >> shortlist.log 2>&1
```
`sync.py` runs `check_base_health.py` itself once the sync finishes, then commits
`data/base-health.md` to the `reports` branch if it changed — so the checks are scheduled by the existing
nightly entry, with no wrapper and no crontab change. `--no-health-check` skips them
when debugging the sync in isolation.

The checks never change the sync's exit status. By the time they run the sync has
already finished and written `sync_state.json`, so a checker problem must not
retroactively turn a good sync into a failed one; a structural ERROR is surfaced
loudly in the log and in the committed report instead.

Both cron scripts are capped at 30 minutes of wall clock (`run_guard.py`; a normal sync
takes about 4). A hung run ends with a `RunTimeLimitExceeded` traceback in its log and
exit 1, rather than running until the next night's cron starts on top of it. Output
is line-buffered, so the log shows the last step reached even for a run that stalls.
Every Airtable client is built with `airtable_client.make_api()`, because pyairtable
silently ignores its own `timeout` argument (`FIXES.md`, 2026-10-13).
Monday 3am, an hour after that night's sync, so shortlisting always scores the
week's freshest data. The wrapper runs `shortlist_leads.py`, and if
`data/leads-shortlist.md` changed, commits it to the `reports` branch (never pushes) with the per-table
added/removed counts in the message — e.g.
`Weekly BD shortlist refresh - 2026-08-24 (Orgs:+6/-2 SORHS:+1/-0 SRHAS:+0/-0)` —
so `git log --oneline reports -- data/leads-shortlist.md` is a legible record of both
growth and shrinkage, not just growth. Removed counts matter here: an undecided
record's `BD Shortlisted` flag can go on *or off* as criteria/data change (see
above), and on an unattended cron a removal would otherwise be invisible outside
`shortlist.log`.

After either run, work the `Shortlist Review` view in each table and set
`Target Status`. To run shortlisting by hand instead of waiting for Monday:
```
./run_shortlist_weekly.sh          # scores + writes + commits, same as the cron
python scripts/shortlist_leads.py --dry-run  # report only, no writes, no commit
```

Full workflow — tuning knobs, scoring, data quirks, how to verify a change — is in
[`SHORTLISTING.md`](docs/SHORTLISTING.md).

### Seeing recent additions

Every script-managed table has a `dateAdded` field (a `CREATED_TIME()` formula):
it shows when the record first entered the base, i.e. when the sync inserted it,
and is back-filled for records that predate the field.

Awards and Orgs each have two digest views built on it, arranged by state
(created by hand — the Airtable API can't create views, so any view changes are
UI-only and just documented here and in `SCHEMA.md`):
- **added (in) last 7 days** — `dateAdded` within the past 7 days
- **added in last/past 14 days** — the 14-to-7-days-ago band (non-overlapping
  with the 7-day view): `dateAdded` is on or after 14 days ago AND before 7
  days ago

Caveat: history only goes back to the initial 2026-06-30 seed, and a record
whose upsert key changed upstream (an org rename, a new award `id`) appears as
"new" on that date even though it's a rename rather than new source data.

## Files

```
README.md  CLAUDE.md  requirements.txt  .env.example
sync.py  run_shortlist_weekly.sh     ← forwarders: cron calls these paths; the real scripts are in scripts/
scripts/          everything that runs regularly, plus shared helpers
scripts/oneoff/   scripts that built the base once; kept for the record and for re-seeding
docs/             the detailed write-ups (FIXES, SCHEMA, SHORTLISTING, SALESFORCE, …)
docs/reference/   original technical overview documents (.docx / .pdf)
data/             generated reports + the health baseline
data/seeds/       input CSVs the base was seeded from
data/audit/       prune and merge plans with their backups (the only way back after a delete)
data/reviews/     written analyses: triage, drift review, SORHS name derivation
data/exports/     one-off CSV exports
```

Run scripts from the repo root as `python scripts/<name>.py` (one-offs:
`python scripts/oneoff/<name>.py`). Every script finds `data/`, `.env` and
`sync_state.json` through `scripts/paths.py`, so the working directory doesn't matter.
`python sync.py` at the root still works too; it hands over to `scripts/sync.py`.

### `scripts/`
- `sync.py` — main RCJ → Airtable sync pipeline
- `fill_full_state.py` — fills `fullState` on Orgs/SORHS/SRHAS from `States.name`; run by `sync.py` after each sync
- `check_base_health.py` — value-level base health checks: state-code shape/membership/
  name-agreement, blank or duplicated match keys, row-count movement, null rates on
  scoring fields, stale drift (base rows the sync did not touch), duplicate awards
  (stale exact copies of a live one), and how long stale awards have been missing
  (from `Awards.lastSeenInRCJ`). Read-only; `--update-baseline` to re-record the
  comparison point. Run by `sync.py` after each sync
- `shortlist_leads.py` — BD lead shortlisting: scores Orgs/SORHS/SRHAS, writes `BD Shortlisted`
- `shortlist_criteria.py` — the tuning surface for the above (states, weights, counts, filters)
- `run_shortlist_weekly.sh` — cron wrapper: runs `shortlist_leads.py`, then commits
  `data/leads-shortlist.md` to `reports` if it changed (see "BD lead shortlisting"
  above), then runs `digest.py` and commits `data/digest.md` the same way
- `digest.py` — 1 / 2 / 4-week digest built from the `reports` branch history of the health and
  shortlist reports (no API calls); `--dashboard DIR` writes the row tables behind the
  published digest page
- `sf_lead_sync.py` — Airtable → Salesforce lead sync mechanics, one segment per run (see "Salesforce lead sync" above)
- `sf_lead_mappings.py` — the tuning surface for the above: per-segment table, field mapping, and enabled/blocked state
- `sf_auth_test.py` — Salesforce + Airtable auth handshake; also provides the login `sf_lead_sync.py` uses
- `prune_awards.py` — deletes Award records RCJ has reissued under a new id
  (`--generate` to derive a dated plan, dry run by default, `--apply` to delete, backing
  up every record first). Selects on *positive supersession*, never absence: RCJ's award
  count swings by hundreds within a day, so a record missing from one pull is not
  evidence it is dead. `--rule exact` (default) needs a single live award with the same
  name, amount, state, fiscal year and description; `--rule balanced` is the older
  count-matching rule for reviewed states only, and its `--states` defaults to `AK` —
  see `data/reviews/award-prune-review-2026-08-31.md` before widening it
- `merge_orgs.py` — applies a reviewed Orgs merge plan, then deletes the absorbed
  records (dry run by default; `--apply` to write, backing up every deletion first)
- `derive_sorhs_names.py` — derives SORHS `firstName`/`lastName` by crossing the email
  local part with `SORH Contacts`; review surface in `data/reviews/sorhs-name-derivation.md`
- `airtable_client.py` — `make_api()`, the only way scripts here build an Airtable client (a timeout pyairtable actually applies)
- `run_guard.py` — `guard_run()`: 30-minute run cap and line-buffered output for the cron scripts
- `report_commit.py` — commits generated reports to the `reports` branch without
  touching the checkout (git plumbing); used by the health check and the weekly
  wrapper, and by hand after a manual re-run
- `paths.py` — where the repo root, `data/` and its subfolders are; every script builds paths from it

### `scripts/oneoff/`
- `setup_airtable.py` — Airtable table/field setup (idempotent)
- `seed_facilities.py` — one-time Facilities table creation + load from `data/seeds/facilities_merged.csv`
  (RHC/CAH/FQHC, 9,804 rows)
- `enrich_states_rhtp.py` — one-time States enrichment from `data/seeds/rhtp_50state_airotone_bd.csv`
- `enrich_states_abstracts.py` — one-time second-source States enrichment from
  `data/seeds/rht_abstracts_50state.csv` (hand-tagged signals from the RHT Program
  State Project Abstracts, Dec 2025)
- `backfill_org_keys.py` — one-time `Orgs.orgKeys` seeding (idempotent; `--apply` to write)
- `sf_auth_dryrun.py` — read-only Salesforce auth check: confirms the token still works and which user it runs as

### Generated and local files
- `data/base-health.md`, `data/leads-shortlist.md`, `data/digest.md` — generated reports,
  rewritten on every run. Git-ignored on `main`; their history is on the `reports` branch
- `data/base-health-baseline.json` — recorded null rates, row counts and stale counts
  the health checks compare against; updated only via `--update-baseline`
- `sync_state.json`, `sync.log`, `shortlist.log` — sync delta state and cron logs at the
  repo root (git-ignored)

### `docs/`
- [`FIXES.md`](docs/FIXES.md) — log of silent-failure bugs found and fixed, and what to watch for
- [`SCHEMA.md`](docs/SCHEMA.md) — live Airtable schema snapshot
- [`SHORTLISTING.md`](docs/SHORTLISTING.md) — the BD lead shortlisting workflow in full
- [`FACILITIES.md`](docs/FACILITIES.md) — the Facilities table: column merge, transformations, data quirks
- [`SALESFORCE.md`](docs/SALESFORCE.md) — the Airtable → Salesforce lead sync in full, plus its open decisions
- [`RURAL_PIPELINE.md`](docs/RURAL_PIPELINE.md) — the `Rural Pipeline` staging base and why no code reads it

## Known gaps

- **Schema drift**: the live Airtable base has fields well beyond what the scripts
  in this repo create (several rollup/formula fields on States and Awards), plus
  4 entirely separate tables — `SORHS`, `SORH Contacts`, `SRHAS`, `rhtp spotlight 50`
  — that were manually seeded and have no code managing them at all. See
  [`SCHEMA.md`](docs/SCHEMA.md) for the full live schema snapshot and a field-by-field
  breakdown of what's script-managed vs. not.
- **Orgs table TODO fields**: `fitScore`, `connectorValue`, and `rhtpLane` on the
  Orgs table are not computed by any script yet — the logic for these hasn't been
  defined. See `SCHEMA.md`'s Orgs section. Note that until 2026-07-24 these could
  not have held a value even if written: `sync.py` cleared them on every run. See
  [`FIXES.md`](docs/FIXES.md).
- **Duplicate award skiplist**: `sync.py` maintains a manually-audited list of known
  duplicate award records (`KNOWN_DUPLICATE_AWARD_IDS`) that are permanently excluded
  from every sync. Each entry has an inline comment explaining why it was flagged —
  see that constant near the top of `sync.py` before assuming an award is "missing."
