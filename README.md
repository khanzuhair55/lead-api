# Airotone

Airotone's lead pipeline for the federal Rural Health Transformation Program (RHTP).
It pulls every RHTP award, state plan, funding opportunity and event from the RCJ API
into Airtable each night, scores the organisations those awards fund as BD leads, and
pushes the leads a human has approved into Salesforce for outreach. Along the way it
checks the base for silent data problems and keeps a weekly record of what changed.

```mermaid
flowchart LR
    RCJ["RCJ API<br/>rhtp.amemobile.net"] -->|"nightly 02:00<br/>sync.py"| AT
    subgraph AT["Airtable (main base)"]
        direction TB
        SYNCED["States · Awards · Orgs<br/>Opportunities · Events"]
        SEEDED["SORHS · SRHAS · SORH Contacts<br/>Facilities (hand-seeded)"]
    end
    AT -->|"after each sync<br/>check_base_health.py"| HEALTH["Base health report"]
    AT -->|"Mondays 03:00<br/>shortlist_leads.py"| SL["BD Shortlisted<br/>review queue"]
    SL -->|"human sets Target Status,<br/>enriches contacts"| TGT["Target records"]
    TGT -->|"by hand, per segment<br/>sf_lead_sync.py"| SF["Salesforce Leads"] --> OUT["Outreach"]
    HEALTH --> REP["reports branch<br/>+ weekly digest"]
    SL --> REP
```

1. **Pull.** `sync.py` upserts RCJ's states, awards, open opportunities and upcoming
   events into Airtable every night, and derives one **Org** per awardee. Records are
   added and updated, never deleted.
2. **Check.** The same run then checks the base's *contents*: wrong state codes,
   duplicate keys, stale or duplicated awards, fields going empty. It commits a report.
3. **Score.** Every Monday `shortlist_leads.py` scores Orgs, state offices of rural
   health (SORHS) and state rural health associations (SRHAS) on what their awards fund
   and their state's RHTP plan. It ticks `BD Shortlisted` on the ones worth a look.
4. **Decide and enrich (human).** You review the queue in Airtable and set
   `Target Status`. Targets get contact details: emails and phones from the seeded
   tables, plus person names, full state names and, for Orgs, manual research and an
   `sfready` tick.
5. **Push.** `sf_lead_sync.py` upserts one segment's `Target` rows into Salesforce as
   Leads, keyed on the Airtable record id, so re-running updates rather than duplicates.
   It is run by hand.
6. **Record.** Health reports, shortlists and a 1 / 2 / 4-week digest are committed to
   a separate `reports` branch. The digest is also a page on claude.ai, refreshed weekly.

**Where outreach stands** (detail in [SALESFORCE.md](docs/SALESFORCE.md)):

| Segment | Source table | In Salesforce |
|---|---|---|
| `sorhs` | SORHS | live: 51 Leads |
| `srhas` | SRHAS | live: 34 Leads (5 rows skipped as duplicates of SORHS Leads) |
| `orgs` | Orgs | gated on the hand-ticked `sfready` box while contacts are researched; 25 Florida Leads pushed once by hand |
| `facilities` | Facilities | deferred (phones but no emails); 65 Michigan RHC Leads pushed once from a CSV |

## Setup

1. `pip install -r requirements.txt`
2. `cp .env.example .env` and fill in:
   - `AIRTABLE_TOKEN`, `AIRTABLE_BASE_ID`: the main Airtable base. Everything,
     including the Salesforce sync, reads and writes this base.
   - `RCJ_API_KEY`: from rhtp.amemobile.net.
   - `SF_CLIENT_ID`, `SF_CLIENT_SECRET`, `SF_LOGIN_URL`: the Salesforce External Client
     App (Client Credentials Flow). `SF_LOGIN_URL` must be the org's My Domain URL, e.g.
     `https://airotoneinc.my.salesforce.com`.
   - `AIRTABLE_TARGETS_BASE_ID` is optional and **no code uses it**: it records the id of
     the separate `Rural Pipeline` base; see [RURAL_PIPELINE.md](docs/RURAL_PIPELINE.md).
3. The base already exists. To rebuild one from scratch, run these once, in order
   (each is safe to re-run; the enrichment scripts update State rows the first sync creates):
   ```
   python scripts/oneoff/setup_airtable.py            # create States, Awards, Orgs, Opportunities, Events
   python sync.py >> sync.log 2>&1                     # first pull from RCJ
   python scripts/oneoff/enrich_states_rhtp.py         # Airotone fit tier + BD fields per state (needs the sync's States)
   python scripts/oneoff/enrich_states_abstracts.py    # State plan signals (respiratory, remote monitoring, …)
   python scripts/oneoff/seed_facilities.py            # Facilities table, 9,804 RHC/CAH/FQHC rows
   ```
   SORHS, SRHAS, SORH Contacts and `rhtp spotlight 50` were imported by hand from the
   CSVs in `data/seeds/`; no script re-imports them.

## What runs automatically

| When | What | Output |
|---|---|---|
| Nightly 02:00 (cron) | `sync.py`, then `fill_full_state.py`, then `check_base_health.py` | `sync.log`; `data/base-health.md` committed to `reports` |
| Mondays 03:00 (cron) | `run_shortlist_weekly.sh`: `shortlist_leads.py`, then `digest.py` | `shortlist.log`; `data/leads-shortlist.md` and `data/digest.md` committed to `reports` |
| Mondays ~09:07 | Claude desktop scheduled task `weekly-digest-page-refresh` | the [digest page](https://claude.ai/artifact/7EiSA4JEenoj2r4cHcudap) on claude.ai. Runs only while the Claude app is open, otherwise at its next launch |

```
0 2 * * *  cd "…/airo api" && python sync.py >> sync.log 2>&1
0 3 * * 1  cd "…/airo api" && ./run_shortlist_weekly.sh >> shortlist.log 2>&1
```

- Cron calls `sync.py` and `run_shortlist_weekly.sh` at the repo root. Those two files
  only forward to the real scripts in `scripts/`; they exist so the crontab never has
  to change.
- **Guardrails.** Every run is capped at 30 minutes, and every Airtable call has a
  real timeout. A stalled run ends with a traceback in its log instead of hanging until
  the next night (a normal sync takes about 4 minutes). Output is written line by
  line, so the log always shows the last step reached.
- **Running the sync by hand:** always `python sync.py >> sync.log 2>&1`. A bare run
  leaves the log showing whatever failed last. If the log and the base disagree,
  `sync_state.json` is the tiebreaker: it is written only when a run finishes.
- Nothing automated ever pushes to GitHub. Push both branches yourself:
  `git push origin main reports`.

## The pipeline, stage by stage

### RCJ → Airtable sync — `sync.py`
Upserts only: anything RCJ stops returning stays in the base, which is why the
summary's "rows synced" (this run's RCJ payload) is smaller than the table counts.
Opportunities and Events are pulled filtered (OPEN/CLOSING_SOON, UPCOMING). Orgs are
matched on `orgKeys`, the awardee names behind them, not on `orgName`, so **renaming an
org in Airtable is safe**. To merge two orgs by hand, move the loser's `orgKeys` lines
onto the keeper before deleting it, or the next sync recreates the loser. Known
duplicate award ids are skipped via `KNOWN_DUPLICATE_AWARD_IDS` in `sync.py`; check
there before assuming an award is missing. Each award gets `lastSeenInRCJ`, the last
night RCJ returned it. `--no-health-check` and `--no-full-state` skip the post-sync
steps.

### Base health — `check_base_health.py`
Runs after every sync and writes `data/base-health.md`. Two tiers:
- **ERROR** (exit 1): structural damage. A state code that isn't real or doesn't match
  its row's name, an unexpected blank or shared match key, a table that collapsed,
  `States` not at 51 rows.
- **WARN**: drift. Null rates more than 5 points above baseline, row counts moving
  more than 10%, stale records growing more than 10%, and any **duplicate award** (a
  stale award that's an exact copy of a live one, meaning RCJ reissued its id).

It also reports how long stale awards have been missing from RCJ (1–6, 7–29, 30+
days). Absence from one pull proves nothing, because RCJ withdraws and republishes whole
states. Checks never change the sync's exit status. The comparison point,
`data/base-health-baseline.json`, changes only when you decide it should:
`python scripts/check_base_health.py --update-baseline`. Never automate that, or the
baseline absorbs the drift it exists to catch.

### Cleanup tools (run by hand, review before applying)
- `scripts/prune_awards.py` deletes awards RCJ has reissued under a new id: only an
  exact copy (same name, amount, state, fiscal year and description) of the single live
  award it duplicates, never on absence. `--generate` writes a dated plan to
  `data/audit/`, a plain run is a dry run, and `--apply` deletes after writing a backup.
  Ask before applying.
- `scripts/merge_orgs.py` applies a reviewed Orgs merge plan, moving `orgKeys` first.
  It is a dry run by default; `--apply` writes, with a backup.

### BD shortlisting — `shortlist_leads.py`
Scores on what each org's awards fund (`activityType` and keywords in the award
descriptions) plus its state's RHTP plan signals. There's no geographic weighting.
Ticks `BD Shortlisted` at or above each table's score gate, filters non-organisations
(program line items, "85 primary care practices"…), and shortlists one record per
duplicate-spelling group. **Code owns `BD Shortlisted` / `BD Shortlist Notes`; you own
`Target Status`**, and a record with a `Target Status` is never touched again. Tune in
`scripts/shortlist_criteria.py`; `--dry-run` previews. Work the `Shortlist Review` view
in each table. More: [SHORTLISTING.md](docs/SHORTLISTING.md).

### Contact enrichment
- `scripts/fill_full_state.py` writes `fullState` (e.g. "Alaska") on Orgs, SORHS and
  SRHAS from the `States` table, so Salesforce emails don't say "AK". Runs after every
  sync; `--dry-run` previews.
- `scripts/derive_sorhs_names.py` recovers person names for SORHS by matching each
  email against `SORH Contacts` (exact matches, then clean `first.last` addresses). It
  only fills blank cells and never writes `Unknown`. Review
  `data/reviews/sorhs-name-derivation.md`, then `--apply`.
- Facilities (9,804 rural health clinics, critical access hospitals and FQHCs) were
  seeded from a merged CSV: [FACILITIES.md](docs/FACILITIES.md).

### Salesforce lead sync — `sf_lead_sync.py`
```
python scripts/sf_auth_test.py                    # check both logins work
python scripts/sf_lead_sync.py sorhs --dry-run    # print payloads, no writes
python scripts/sf_lead_sync.py sorhs              # create/update Leads
```
Reads one segment's `Target` rows from the main base and upserts them as Leads keyed on
`Airtable_Record_Id__c`. Segments are switched on one at a time in
`scripts/sf_lead_mappings.py` once their contact data is ready; a blocked segment
refuses to run and says why. A missing last name goes to Salesforce as `Unknown` (a
Lead view on that is the research queue). Fields with no Lead equivalent go in the
Description. Leads are owned by the integration user, so look under **All Leads**, not
My Leads. More: [SALESFORCE.md](docs/SALESFORCE.md).

### Reports and digest
The three generated reports (`data/base-health.md`, `data/leads-shortlist.md`,
`data/digest.md`) are written locally and committed to the **`reports` branch**, never
to `main`, by `scripts/report_commit.py`. It does this without switching your checkout.
Browse them with `git log reports -- data/base-health.md`.
`scripts/digest.py` builds the 1 / 2 / 4-week digest from that history: nightly runs
reported or missed, base growth, stale rates, shortlist additions. `--dashboard DIR`
exports the tables behind the [digest page](https://claude.ai/artifact/7EiSA4JEenoj2r4cHcudap).

## Troubleshooting

- **Sync stops at `[0/5] Checking schema`.** A field was renamed in the Airtable UI.
  Nothing has been written. The message names the field and lists the table's live
  fields; update the record builder and `WRITTEN_FIELDS` in `scripts/sync.py` together.
  Run `python scripts/shortlist_leads.py --dry-run` too, since a rename breaks it as well.
- **Sync stops at `Match-key check failed`.** Two records claim the same key (usually
  two Orgs with the same `orgKeys` line). Decide which survives, move the other's keys
  onto it and delete it. It's a BD decision, so nothing merges automatically.
- **RCJ returns 403.** Look at the body. An HTML nginx page means the edge blocked the
  request's User-Agent; `sync.py` sends its own, and any new RCJ client must too. JSON
  `{"error":"Invalid or revoked API key."}` is a real key problem.
- **A day is missing from `sync.log`** (or from the digest's nightly runs). The sync
  probably hung or crashed. Check `ps -axo pid,etime,command | grep sync.py`.
  Since 2026-10-13 a hang ends itself after 30 minutes with a traceback.
- **Seeing what's new in Airtable:** Awards and Orgs have `added last 7 days` /
  `added in last 14 days` views on `dateAdded` (see [SCHEMA.md](docs/SCHEMA.md)).

The stories behind these, and every other silent failure fixed so far, are in
[FIXES.md](docs/FIXES.md).

## Repo layout

```
README.md  CLAUDE.md  requirements.txt  .env.example
sync.py  run_shortlist_weekly.sh   forwarders that cron calls; the real scripts are in scripts/
scripts/          everything that runs regularly, plus shared helpers
scripts/oneoff/   scripts that built the base once
docs/             detailed write-ups (below); docs/reference/ has the original overview .docx/.pdf
data/             the generated reports (git-ignored on main) and the health baseline
data/seeds/       input CSVs the base was seeded from
data/audit/       prune and merge plans and their backups: the only way back after a delete
data/reviews/     written analyses (triage, drift review, SORHS name derivation)
data/exports/     one-off CSV exports
```

Run scripts from the repo root as `python scripts/<name>.py`. Paths are resolved
through `scripts/paths.py`, so the working directory doesn't matter.

**`scripts/`:** `sync.py` (RCJ → Airtable) · `fill_full_state.py` (state names) ·
`check_base_health.py` (content checks) · `shortlist_leads.py` +
`shortlist_criteria.py` (scoring, and its tuning knobs) · `run_shortlist_weekly.sh`
(Monday wrapper) · `digest.py` (weekly digest) · `sf_lead_sync.py` +
`sf_lead_mappings.py` (Salesforce push, and its mapping and segment switches) ·
`sf_auth_test.py` (Salesforce login, also used by the sync) · `prune_awards.py`,
`merge_orgs.py` (reviewed cleanups) · `derive_sorhs_names.py` (SORHS person names) ·
`report_commit.py` (commits to `reports`) · `airtable_client.py` (Airtable client with
working timeouts, the only way to build one) · `run_guard.py` (30-minute cap) ·
`paths.py` (where everything lives).

**`scripts/oneoff/`:** `setup_airtable.py`, `seed_facilities.py`,
`enrich_states_rhtp.py`, `enrich_states_abstracts.py`, `backfill_org_keys.py`,
`sf_auth_dryrun.py` (read-only check of which Salesforce user the token runs as).

**Local only (git-ignored):** `.env`, `sync_state.json`, `sync.log`, `shortlist.log`.

## Branches
- **`main`**: code, docs and deliberate data changes.
- **`reports`**: only the three generated reports, one commit per change, written by
  the automation. Never merge it into `main`.
- `main`'s history up to 2026-10-19 was rewritten to move old report commits onto
  `reports`. The untouched original is the tag `pre-reports-split`.

## Known gaps
- **Duplicate Orgs from spelling variants.** RCJ spells some awardees several ways
  ("Inc." / "Inc"), and the sync makes an Org per spelling: 27 groups. The shortlist
  shows only one of each, but they aren't merged.
- **Stale awards** (about 40%) are kept because absence proves nothing yet.
  `lastSeenInRCJ` (tracked since 2026-10-19) will show which are really gone.
- **Manually seeded tables** (SORHS, SRHAS, SORH Contacts, `rhtp spotlight 50`) have
  no script that refreshes them, and the live base has fields no script manages. See
  [SCHEMA.md](docs/SCHEMA.md).
- **Orgs `fitScore`, `connectorValue`, `rhtpLane`** are not computed by anything; the
  scoring lives in the shortlist instead.

## Docs
- [FIXES.md](docs/FIXES.md): silent-failure bugs, what broke and how it was fixed
- [SCHEMA.md](docs/SCHEMA.md): the live Airtable schema, field by field
- [SHORTLISTING.md](docs/SHORTLISTING.md): BD scoring, tuning knobs, data quirks
- [SALESFORCE.md](docs/SALESFORCE.md): Salesforce setup, segments, open decisions
- [FACILITIES.md](docs/FACILITIES.md): the Facilities table and how it was built
- [RURAL_PIPELINE.md](docs/RURAL_PIPELINE.md): the separate `Rural Pipeline` base, and why no code uses it
- `CLAUDE.md`: working conventions and the full open-items log, written for Claude Code
