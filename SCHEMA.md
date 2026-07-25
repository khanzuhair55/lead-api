# Airtable Schema Snapshot

This is a point-in-time snapshot of the **live** Airtable base structure, pulled
directly from the Airtable Metadata API on 2026-07-18. It is not generated
automatically and will drift out of date as the base changes — re-run the query
below if you need current state:

```
GET https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables
Authorization: Bearer {AIRTABLE_TOKEN}
```

It exists because the live base has meaningfully more structure than the scripts
in this repo create — see the notes under each table below.

## Tables managed by this repo's scripts

### States
Created by `setup_airtable.py`, enriched by `enrich_states_rhtp.py` and
`enrich_states_abstracts.py`, synced by `sync.py`.

| Field | Type | Notes |
|---|---|---|
| code | singleLineText | primary field |
| name | singleLineText | |
| region | singleLineText | |
| cahCount | number | |
| awardeeCount | number | |
| awardedTotal26 | rollup | **not created by any script** — rolls up via the Awards link field |
| fundingFY26_M | currency | from `enrich_states_rhtp.py` |
| fundingLeft | formula | **not created by any script** |
| airotoneFitScore | number | from `enrich_states_rhtp.py` |
| airotoneFitTier | singleSelect (High/Med/Low) | from `enrich_states_rhtp.py` |
| rpmPolicyCommitment | singleSelect (Y/N) | from `enrich_states_rhtp.py` |
| techStartupFund | singleSelect (Y/N) | from `enrich_states_rhtp.py` |
| mentionsTelehealth | singleSelect (Y/N) | from `enrich_states_rhtp.py` |
| mentionsRPM | singleSelect (Y/N) | from `enrich_states_rhtp.py` |
| mentionsChronicDisease | singleSelect (Y/N) | from `enrich_states_rhtp.py` |
| airotoneFitNotes | multilineText | from `enrich_states_rhtp.py` |
| mentionsRespiratory | singleSelect (Y/N) | from `enrich_states_abstracts.py` — Y only when COPD/asthma/pulmonary is explicitly named in the RHT abstract (only OH, WV) |
| mentionsRemoteMonitoring | singleSelect (Y/N) | from `enrich_states_abstracts.py` — abstract-sourced remote-monitoring mention (distinct from CSV-sourced `mentionsRPM`) |
| mentionsValueBasedPayment | singleSelect (Y/N) | from `enrich_states_abstracts.py` — RTM/MTM-relevant value-based / alternative-payment signal |
| rhtpLane | singleLineText | from `enrich_states_abstracts.py` — the named funded RHT initiative Airotone rides in that state |
| abstractFitTier | singleSelect (High/Med/Low) | from `enrich_states_abstracts.py` — second-source fit tier corroborating/correcting `airotoneFitTier` |
| abstractOutreachHook | multilineText | from `enrich_states_abstracts.py` — one quotable sentence per state for BD outreach |
| subrecipientTypes | multilineText | from `enrich_states_abstracts.py` — buyer archetypes the abstract names |
| lastActivity | date | |
| Awards | multipleRecordLinks → Awards | **not created by any script** |
| awardedTotal_static_legacy | currency | **not created by any script** — legacy field |
| fundingLeft_static_legacy | currency | **not created by any script** — legacy field |
| dateAdded | formula `CREATED_TIME()` | added by `setup_airtable.py`'s `ensure_field()`; shows when the record entered the base (back-filled for pre-existing records from Airtable's record metadata) |

### Awards
Created by `setup_airtable.py`, synced by `sync.py`.

| Field | Type | Notes |
|---|---|---|
| id | singleLineText | primary field |
| state | singleLineText | |
| fiscalYear | singleLineText | |
| awardeeName | singleLineText | |
| federalAmount | currency | |
| currentPeriodAmount | formula | **not created by any script** |
| activityType | singleSelect | live choices list is longer than `setup_airtable.py`'s — includes extra values like `HEALTH_INFORMATION_TECHNOLOGY`, `WORKFORCE`, `EMS_DEVELOPMENT`, `POPULATION_HEALTH`, `NETWORK_DEVELOPMENT`, `QUALITY_IMPROVEMENT`, `FINANCE`, `REGIONAL_PARTNERSHIP`, `CAPITAL_INVESTMENT`, `TRANSPORTATION_EXPANSION`, `RECOVERY`, `TREATMENT`, and a couple of freeform-looking values |
| programDescription | multilineText | |
| Orgs | multipleRecordLinks → Orgs | **not created by any script** |
| stateLink | multipleRecordLinks → States | written by `sync.py`'s `build_award_record()` |
| dateAdded | formula `CREATED_TIME()` | added by `setup_airtable.py`'s `ensure_field()`; shows when the sync first inserted the record (back-filled) |

Note: `sync.py` maintains a manually-audited list of duplicate award IDs
(`KNOWN_DUPLICATE_AWARD_IDS`) that are permanently excluded from sync — see
inline comments in `sync.py` for the per-ID rationale and audit history.

**Views** (created manually in the UI on 2026-07-18 — the Airtable API cannot
create views, so these aren't reproducible from any script):
- `added last 7 days` — `dateAdded` within the past 7 days
- `added in last 14 days` — `dateAdded` from 14 to 7 days ago (`is on or after`
  14 days ago AND `is before` 7 days ago), deliberately non-overlapping with
  the 7-day view

Both arranged by state, as a recent-additions digest.

### Opportunities
Created by `setup_airtable.py`, synced by `sync.py`. Matches code as-is — no drift found.

| Field | Type |
|---|---|
| id | singleLineText (primary) |
| state | singleLineText |
| title | singleLineText |
| type | singleSelect (RFP/RFA/NOFO/GRANT/AWARD/IFB) |
| status | singleSelect (OPEN/CLOSING_SOON/UPCOMING/AMENDED/CLOSED) |
| summary | multilineText |
| budgetMax | currency |
| dueDate | date |
| sourceUrl | url |
| dateAdded | formula `CREATED_TIME()` — added by `setup_airtable.py`'s `ensure_field()` |

### Events
Created by `setup_airtable.py`, synced by `sync.py`.

| Field | Type | Notes |
|---|---|---|
| id | singleLineText | primary field |
| state | singleLineText | |
| title | singleLineText | |
| eventType | singleSelect | live choices include extras not in `setup_airtable.py`: `ANNOUNCEMENT`, `QA_SESSION`, `TOWN_HALL`, `OFFICE_HOURS` |
| status | singleSelect (UPCOMING/LIVE/COMPLETED/CANCELLED) | |
| startAt | date | |
| hostAgency | singleLineText | |
| registrationUrl | url | |
| topics | multipleSelects | matches code |
| dateAdded | formula `CREATED_TIME()` | added by `setup_airtable.py`'s `ensure_field()` |

### Orgs
Created by `setup_airtable.py` (added after this schema was originally
documented — previously this table existed live but wasn't reproducible from
any script). Data is populated by `sync.py`'s `build_orgs()`/`upsert_orgs()`,
which re-derives Orgs from the full Awards table on every sync run, so new
unique awardees are picked up automatically.

`upsert_orgs()` upserts with `replace=False`, matching every other table's
`upsert_table()` path: a sync only writes the fields it manages (`orgName`,
`state`, `entityType`, `awardCount`, `linkedAwards`, `layer`) and leaves
everything else on the record untouched. It used `replace=True` until
2026-07-24, which silently cleared every other field on each run — that is why
`fitScore`/`connectorValue`/`rhtpLane` could never hold a value, and it would
equally have wiped any manually-maintained field. Fields added to Orgs by hand
or by another script are now safe across syncs.

| Field | Type | Notes |
|---|---|---|
| orgName | singleLineText | primary field, written by `sync.py` |
| state | singleLineText | written by `sync.py` |
| entityType | singleLineText | written by `sync.py` (always "Subrecipient") |
| awardCount | number | written by `sync.py` |
| linkedAwards | multipleRecordLinks → Awards | written by `sync.py` |
| layer | singleLineText | written by `sync.py` (always "1") |
| fitScore | number | **TODO**: not yet computed by any script — logic not yet defined |
| connectorValue | singleLineText | **TODO**: not yet computed by any script — logic not yet defined |
| rhtpLane | singleLineText | **TODO**: not yet computed by any script — logic not yet defined |
| BD Shortlisted | checkbox | created by hand in the UI; written by `shortlist_leads.py` |
| BD Shortlist Notes | singleLineText | created and written by `shortlist_leads.py` — why the record surfaced |
| Target Status | singleSelect (Candidate/Target/Passed) | created and written **by hand only**. No script writes this; `shortlist_leads.py` reads it solely to skip decided records |
| dateAdded | formula `CREATED_TIME()` | added by `setup_airtable.py`'s `ensure_field()`; shows when the sync first inserted the record (back-filled) |

**Views** (created manually in the UI on 2026-07-18 — the Airtable API cannot
create views, so these aren't reproducible from any script):
- `added in last 7 days` — `dateAdded` within the past 7 days
- `added in past 14 days` — `dateAdded` from 14 to 7 days ago, deliberately
  non-overlapping with the 7-day view

Both arranged by state, as a recent-additions digest.

## BD shortlisting fields (Orgs, SORHS, SRHAS)

`shortlist_leads.py` adds the same three fields to **Orgs**, **SORHS** and **SRHAS**
(listed per-table below). The ownership split is the whole design:

| Field | Type | Created by | Written by |
|---|---|---|---|
| `BD Shortlisted` | checkbox | hand (UI) | `shortlist_leads.py` |
| `BD Shortlist Notes` | singleLineText | `shortlist_leads.py` | `shortlist_leads.py` |
| `Target Status` | singleSelect (Candidate/Target/Passed) | hand (UI) | **hand only — never by script** |

`shortlist_leads.py` recomputes `BD Shortlisted` on every run for records whose
`Target Status` is empty, so the flag can go on *or* off as criteria change. A record
with any `Target Status` value is frozen: skipped entirely, never re-flagged, notes
never rewritten. The script refuses to run if `BD Shortlisted` or `Target Status` is
missing rather than creating them, since their names and select options are the
user's to define.

**Views** (created by hand — the API cannot create views), per table:
- `Shortlist Review` — `BD Shortlisted` is checked AND `Target Status` is empty.
  The second clause makes the queue self-emptying as decisions get made.
- `Target` — `Target Status = Target`.

## Tables with no corresponding code

These tables exist live in the base but nothing in this repo creates, reads,
or writes them. (Since 2026-07-24 `SORHS` and `SRHAS` are read, and have their
BD shortlisting fields written, by `shortlist_leads.py` — see above. Nothing
else touches them.) Import into Airtable was a manual one-off for all 4 — no script
in this repo automates it. As of 2026-07-08, the underlying source CSVs for 3
of them (SORHS, SORH Contacts, SRHAS) have been added to `data/` so at least the
source data itself is version-controlled, even though the import step isn't:
- `data/sorh_organizations copy.csv` — source for SORHS
- `data/sorh_contacts copy.csv` — source for SORH Contacts
- `data/state_rural_health_associations copy.csv` — source for SRHAS

`rhtp spotlight 50`'s source (`data/rhtp_50state_airotone_bd.csv`) is also the
same CSV that `enrich_states_rhtp.py` uses to enrich the States table directly —
the two are duplicative outputs of the same source data, one merged into States,
one kept as its own standalone table.

Separately, `data/rht_abstracts_50state.csv` is a second-source enrichment input
(used by `enrich_states_abstracts.py`, not by any standalone table) — hand-tagged
from the official RHT Program State Project Abstracts (Dec 2025 PDF). It drives the
`mentionsRespiratory` / `mentionsRemoteMonitoring` / `mentionsValueBasedPayment`,
`rhtpLane`, `abstractFitTier`, `abstractOutreachHook`, and `subrecipientTypes`
fields on States.

### SORHS
| Field | Type |
|---|---|
| State | multilineText |
| Organization Name | multilineText |
| FORHP Region | singleSelect (Region A–E) |
| Org Type | singleSelect (State Government SORH / University Based SORH / Non-Profit SORH / Non Profit SORH) |
| Primary Email | multilineText |
| Phone | multilineText |
| Address | multilineText |
| Website | multilineText |
| Year Founded | number |
| Affiliation | multilineText |
| Department | multilineText |
| NOSORH Profile URL | multilineText |
| Contact Count | number |

### SORH Contacts
| Field | Type |
|---|---|
| State | multilineText |
| Organization Name | singleSelect (all 50 state SORH org names) |
| Contact Name | multilineText |
| Title | multilineText |
| Is Company Administrator | singleSelect (blank/Yes) |

### SRHAS
| Field | Type |
|---|---|
| Organization Name | multilineText |
| Abbreviation | multilineText |
| States Covered | multipleSelects (state names) |
| Website | multilineText |
| Description | multilineText |
| RHIhub Detail URL | multilineText |

### rhtp spotlight 50
| Field | Type |
|---|---|
| stateCode | multilineText |
| stateName | multilineText |
| fundingFY26_M | number |
| execSummary | multilineText |
| keyThemes | multilineText |
| spotlightInitiatives | multilineText |
| proposedOutcomes | multilineText |
| statePolicyActions | multilineText |
| mentionsTelehealth | checkbox |
| mentionsRPM | checkbox |
| mentionsChronicDisease | checkbox |
| mentionsWorkforce | checkbox |
| mentionsMaternalHealth | checkbox |
| mentionsAI | checkbox |
| mentionsBehavioralHealth | checkbox |
| rpmPolicyCommitment | checkbox |
| techStartupFund | checkbox |
| airotoneFitScore | number |
| airotoneFitTier | singleSelect (Low/High/Med) |
| airotoneFitNotes | multilineText |
