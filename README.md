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

Run once, to create the Airtable base structure:
```
python setup_airtable.py
```
Creates the 4 Airtable tables (States, Awards, Opportunities, Events) in the base
specified by `AIRTABLE_BASE_ID`.

Run once, to enrich the States table with supplementary data from `data/rhtp_50state_airotone_bd.csv`:
```
python enrich_states_rhtp.py
```

Run to sync data from RCJ into Airtable (safe to re-run — tracks deltas in `sync_state.json`):
```
python sync.py
```

## Files

- `sync.py` — main RCJ → Airtable sync pipeline
- `setup_airtable.py` — one-time Airtable table setup
- `enrich_states_rhtp.py` — one-time States table enrichment from CSV
- `data/rhtp_50state_airotone_bd.csv` — static input data used by the enrichment script
- `sync_state.json` — delta-tracking state written by `sync.py` (git-ignored, regenerated on each run)
- `sync.log` — log output from `sync.py` (git-ignored)
