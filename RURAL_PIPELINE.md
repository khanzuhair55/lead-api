# Rural Pipeline — Salesforce staging base

## What this is

A second Airtable base, **`Rural Pipeline`** (`appsAhYhUPKJeBZx7`), separate from
the main **`airotone rural health`** base (`apptgcc3LnrGW4BMk`, the one
`AIRTABLE_BASE_ID` in `.env` points to). It exists purely as a staging layer
between the main base's vetted target lists and Salesforce. Nothing in this repo's
code touches it — it was built and is maintained entirely in the Airtable UI, which
is why it wasn't documented until now.

## How it's populated

Via Airtable's native **synced tables** feature — each `Rural Pipeline` table is a
read-only, auto-updating mirror of a specific view on a table in the main base.
Four source views feed two destination tables:

| Main base table | Source view    | → Rural Pipeline table   | Rows (2026-08-20) |
|------------------|----------------|--------------------------|--------------------|
| Orgs             | Orgz Targets   | Rural Market Segs        | 213                |
| SORHS            | SORH Targets   | Rural Market Segs        | 51                 |
| SRHAS            | SRHA Targets   | Rural Market Segs        | 39                 |
| Facilities       | Facility Targets | Rural Facility Targets | 105                |

`Rural Market Segs` merges three source views into one table, distinguished by a
`Sync Source` field holding the source view's name. `Rural Facility Targets` is a
1:1 mirror of Facilities' `Facility Targets` view.

## Why it exists

A staging copy so contact enrichment (Apollo, manual research, Claude-assisted
lookup) happens here — separate from the operational base that the nightly
`sync.py`/`shortlist_leads.py` scripts manage — before anything gets pushed to
Salesforce. Keeps the main base's `Target Status`/`BD Shortlisted` field-ownership
rule (see `CLAUDE.md`) entirely out of scope for whatever touches Salesforce: by
the time a record is here, it's already vetted.

## Known constraint — synced fields are read-only

Airtable's native table-sync mirrors specified fields (`orgName`, `state`,
`Email`, `Phone`, `Website`, etc.) as **read-only** in the destination table — the
API rejects writes to a synced-through cell. This means contact enrichment
**cannot write into the existing `Email`/`Phone` fields** on either Rural
Pipeline table. It needs new fields added directly on `Rural Market Segs` /
`Rural Facility Targets` — fields added locally to a synced table are fully
editable, unlike the mirrored ones.

Not yet confirmed against a live write — worth testing on a single record before
building the enrichment script (per the "no test writes without permission" rule
in `CLAUDE.md`).

## Current contact-data state

As of 2026-08-20, measured on this base:

- `Rural Market Segs`: 51/303 rows have Email/Phone — all from the SORHS-sourced
  rows; Orgz- and SRHA-sourced rows are empty (matches the main base's known
  contact-data gap).
- `Rural Facility Targets`: 0/105 have Email, 75/105 have Phone.

Re-measured against the **main** base on 2026-08-24, which is what the sync now
reads (rows at `Target Status = "Target"`):

| Table      | Target rows | have Email | have Phone |
|------------|-------------|------------|------------|
| SORHS      | 51          | 51         | 51         |
| Orgs       | 370         | 0          | 0          |
| SRHAS      | 39          | 0          | 0          |
| Facilities | 105         | 0          | 75         |

Only SORHS is pushed to Salesforce so far. Facilities is deliberately deferred
despite having partial phone coverage — segments roll out one at a time.

## Feeds into

**Superseded (2026-08-24).** The original plan was a single `sync_salesforce.py`
reading every row from both Rural Pipeline tables and pushing all of it to
Salesforce at once. Two things changed that:

1. **Contact data is uneven**, so an all-at-once push isn't possible — only
   SORHS has complete Email/Phone. Segments now go out one at a time as their
   contact data lands.
2. **The read-only-synced-field constraint above makes this base a bad code
   source.** Enrichment can't write into the mirrored `Email`/`Phone` cells
   here, so the sync reads the **main** base directly instead, filtered on
   `Target Status = "Target"` — which is writable, has no sync lag, and is
   the same base the other scripts already use.

So `Rural Pipeline` stays what its name says: a human review/staging surface.
No code reads it. The actual sync is [`sf_lead_sync.py`](sf_lead_sync.py) +
[`sf_lead_mappings.py`](sf_lead_mappings.py), reading the main base — see
"Salesforce lead sync" in `README.md`.

### Row-count discrepancy — unresolved

The staging base and a plain `Target Status = "Target"` filter on the main base
do **not** agree for Orgs (2026-08-24): `Orgz Targets` mirrors **375** rows,
but the main base has **370** Orgs at `Target Status = "Target"`. So that view
filters on something beyond Target Status. SORHS (51), SRHAS (39) and
Facilities (105) match exactly. Worth pinning down before the `orgs` segment is
enabled, since the two sources would push different record sets. (The 213 in
the table above was this doc's 2026-08-20 snapshot — the view has grown since.)
