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
   - `RCJ_API_KEY` — from rhtp.amemobile.net

## Usage

Run to create the Airtable base structure (safe to re-run — existing tables are
skipped, and missing fields like `dateAdded` are added to them):
```
python setup_airtable.py
```
Creates the 5 Airtable tables (States, Awards, Opportunities, Events, Orgs) in the
base specified by `AIRTABLE_BASE_ID`.

Run once, to enrich the States table with supplementary data from `data/rhtp_50state_airotone_bd.csv`:
```
python enrich_states_rhtp.py
```

Run once, to layer on second-source enrichment from the RHT Program state abstracts
(`data/rht_abstracts_50state.csv`) — adds respiratory / remote-monitoring /
value-based-payment signals, the funded `rhtpLane`, a corroborating `abstractFitTier`,
and per-state outreach hooks to the States table (safe to re-run — existing fields are skipped):
```
python enrich_states_abstracts.py
```

Run to sync data from RCJ into Airtable (safe to re-run — tracks deltas in `sync_state.json`):
```
python sync.py
```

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

- `sync.py` — main RCJ → Airtable sync pipeline
- `setup_airtable.py` — Airtable table/field setup (idempotent)
- `enrich_states_rhtp.py` — one-time States table enrichment from CSV
- `data/rhtp_50state_airotone_bd.csv` — static input data used by the enrichment script
- `enrich_states_abstracts.py` — one-time second-source States enrichment from the RHT abstracts
- `data/rht_abstracts_50state.csv` — hand-tagged signals from the RHT Program State Project Abstracts (Dec 2025)
- `sync_state.json` — delta-tracking state written by `sync.py` (git-ignored, regenerated on each run)
- `sync.log` — log output from `sync.py` (git-ignored)
- [`FIXES.md`](FIXES.md) — log of silent-failure bugs found and fixed, and what to watch for

## Known gaps

- **Schema drift**: the live Airtable base has fields well beyond what the scripts
  in this repo create (several rollup/formula fields on States and Awards), plus
  4 entirely separate tables — `SORHS`, `SORH Contacts`, `SRHAS`, `rhtp spotlight 50`
  — that were manually seeded and have no code managing them at all. See
  [`SCHEMA.md`](SCHEMA.md) for the full live schema snapshot and a field-by-field
  breakdown of what's script-managed vs. not.
- **Orgs table TODO fields**: `fitScore`, `connectorValue`, and `rhtpLane` on the
  Orgs table are not computed by any script yet — the logic for these hasn't been
  defined. See `SCHEMA.md`'s Orgs section. Note that until 2026-07-24 these could
  not have held a value even if written: `sync.py` cleared them on every run. See
  [`FIXES.md`](FIXES.md).
- **Duplicate award skiplist**: `sync.py` maintains a manually-audited list of known
  duplicate award records (`KNOWN_DUPLICATE_AWARD_IDS`) that are permanently excluded
  from every sync. Each entry has an inline comment explaining why it was flagged —
  see that constant near the top of `sync.py` before assuming an award is "missing."
