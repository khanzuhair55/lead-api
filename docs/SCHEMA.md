# Airtable Schema Snapshot

This is a point-in-time snapshot of the **live** Airtable base structure, pulled
directly from the Airtable Metadata API on 2026-08-06. It is not generated
automatically and will drift out of date as the base changes — re-run the query
below if you need current state:

```
GET https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables
Authorization: Bearer {AIRTABLE_TOKEN}
```

It exists because the live base has meaningfully more structure than the scripts
in this repo create — see the notes under each table below.

**2026-08-04 UI rename.** `Orgs`, `SORHS` and `SRHAS` were normalized by hand onto a
common shape (`state` / `orgName` / `orgType` / `Email` / `Phone` / `Website`). That
broke `sync.py` and `shortlist_leads.py`, which still used the old names — see the
per-table notes. `sync.py` now runs `preflight_schema_check()` before its first write,
so the next rename fails fast and names the field instead of half-syncing the base.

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
| lastSeenInRCJ | date (ISO) | added 2026-10-19 via the meta API; written by `sync.py`'s `build_award_record()` on every award in RCJ's payload, so it is the last night RCJ returned the award. Blank = already stale when tracking began. `check_base_health.py` buckets stale awards by it. Never edit by hand |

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

`upsert_orgs()` matches on **`orgKeys`**, not on `orgName`. `orgKeys` is a
code-owned list of the upstream `Awards.awardeeName` values that map to the record,
one per line. `orgName` was the match key until 2026-08-24, which made every UI
rename spawn a duplicate on the next sync and, when two records were renamed to the
same string, killed the sync outright with a 422 (`FIXES.md`). Because identity now
lives in `orgKeys`, `orgName` is free for the human to rename — the sync writes it
only when it creates the record, never on update.

Merging two Orgs by hand means moving the loser's `orgKeys` lines onto the keeper and
deleting the loser; the sync then honours that merge permanently. A record with an
empty `orgKeys` is invisible to the sync — it is never updated and never deleted.

`upsert_orgs()` updates with `batch_update`, matching every other table's
`upsert_table()` path: a sync only writes the fields it manages (`orgName`,
`state`, `orgType`, `awardCount`, `linkedAwards`, `layer`) and leaves
everything else on the record untouched. It used `replace=True` until
2026-07-24, which silently cleared every other field on each run — that is why
`fitScore`/`connectorValue`/`rhtpLane` could never hold a value, and it would
equally have wiped any manually-maintained field. Fields added to Orgs by hand
or by another script are now safe across syncs.

| Field | Type | Notes |
|---|---|---|
| orgName | singleLineText | primary field. Written by `sync.py` **on create only** — rename it freely in the UI |
| orgKeys | multilineText | **code-owned identity.** Upstream `awardeeName` values mapping here, one per line. The sync's match key — never edit by hand. Added 2026-08-24 |
| state | singleLineText | written by `sync.py` |
| orgType | singleLineText | written by `sync.py` (always "Subrecipient"). Named `entityType` until the 2026-08-04 rename |
| awardCount | number | written by `sync.py` |
| linkedAwards | multipleRecordLinks → Awards | written by `sync.py` |
| layer | singleLineText | written by `sync.py` (always "1") |
| Email | multilineText | added by hand 2026-08-04, empty on every row. No script writes it |
| Phone | multilineText | added by hand 2026-08-04, empty on every row. No script writes it |
| Website | multilineText | added by hand 2026-08-04, empty on every row. No script writes it |
| fullState | multilineText | **code-owned, derived.** Spelled-out state name, written by `fill_full_state.py` from `States.name` keyed on `state`. Added by hand 2026-09-09 so Salesforce merge fields read "Alaska", not "AK". A wrong value is corrected in place on the next run |
| firstName | multilineText | **human-owned.** empty on every row — Orgs has no contact data to derive from. Added by hand 2026-09-09 |
| lastName | multilineText | **human-owned.** empty on every row. A blank cell is the research queue — it pushes to Salesforce as the literal `Unknown`, and no script ever writes that placeholder back here |
| Email 2 / Phone2 | multilineText | added by hand ~2026-09. Second contact's details, filled during enrichment. Not read by any script yet |
| firstName2 / lastName2 | multilineText | added by hand ~2026-09. **Human-owned** second contact name. Not read by any script yet |
| sfready | checkbox | added by hand ~2026-09. **Human-owned** — the final tick for the Salesforce push. `sf_lead_sync.py orgs` pushes only `Target Status = Target` AND `sfready`. No script writes it. See `SALESFORCE.md` |
| fitScore | number | **TODO**: not yet computed by any script — logic not yet defined |
| connectorValue | singleLineText | **TODO**: not yet computed by any script — logic not yet defined |
| rhtpLane | singleLineText | **TODO**: not yet computed by any script — logic not yet defined |
| BD Shortlisted | checkbox | created by hand in the UI; written by `shortlist_leads.py` |
| BD Shortlist Notes | singleLineText | created and written by `shortlist_leads.py` — why the record surfaced |
| BD Lanes | singleLineText | **code-owned.** Created and written by `shortlist_leads.py` (2026-11-17): which shortlist lane(s) the Org clears, `RPM`, `Fire/EMS` or `RPM, Fire/EMS`; blank if neither or excluded. Kept current on **every** non-excluded Org, decided ones included. Read by the Salesforce push for the `Lane:` line in `Description` |
| Target Status | singleSelect (Candidate/Target/Passed) | created and written **by hand only**. No script writes this; `shortlist_leads.py` reads it solely to skip decided records |
| dateAdded | formula `CREATED_TIME()` | added by `setup_airtable.py`'s `ensure_field()`; shows when the sync first inserted the record (back-filled) |

**Views** (created manually in the UI on 2026-07-18 — the Airtable API cannot
create views, so these aren't reproducible from any script):
- `added in last 7 days` — `dateAdded` within the past 7 days
- `added in past 14 days` — `dateAdded` from 14 to 7 days ago, deliberately
  non-overlapping with the 7-day view

Both arranged by state, as a recent-additions digest.

### Facilities
Created and one-time seeded by `seed_facilities.py` from `data/seeds/facilities_merged.csv`
(9,804 rows: RHC/CAH/FQHC facility roster). Unlike every other table in this section,
it is not touched by `sync.py` — there's no upstream API for this data, so nothing
re-syncs it after the initial load. See [`FACILITIES.md`](FACILITIES.md) for the
column-merge rationale against `Orgs`, the zip zero-padding transformation applied
before import, and data-quality quirks (NPI/CCN are not reliable unique keys).

| Field | Type | Notes |
|---|---|---|
| orgName | singleLineText | primary field, merged with `Orgs.orgName` |
| Legal Name | singleLineText | parent legal entity; differs from `orgName` on 6,249/9,804 rows |
| orgType | singleSelect (RHC/CAH/FQHC) | seeded as `Facility Type`; renamed in the UI (noticed 2026-10-13) |
| NPI | singleLineText | kept as text; 298 values shared by >1 row |
| CCN | singleLineText | free text, not just numeric — see `FACILITIES.md` for placeholder values |
| Address | singleLineText | |
| City | singleLineText | |
| state | singleLineText | merged with `Orgs.state` |
| Zip | singleLineText | zero-padded to standard USPS width before import |
| Phone | singleLineText | merged with `Orgs.Phone`'s casing; format inconsistent |
| Website | multilineText | merged with `Orgs.Website`'s casing and type; 90% blank |
| Email | multilineText | added 2026-08-13, empty on every row (source CSV has no email column). No script writes it — matches the `Orgs`/`SORHS` convention |
| BD Shortlisted | checkbox | added 2026-08-13, empty on every row. No scoring logic exists for Facilities yet — field added ahead of that work, same as it started on Orgs before `shortlist_leads.py` existed |
| BD Shortlist Notes | singleLineText | added 2026-08-13, empty on every row. Reserved for `shortlist_leads.py` once Facilities scoring is built |
| Target Status | singleSelect (Candidate/Target/Passed) | added 2026-08-13. As of 2026-10-13 all 210 Michigan RHCs are `Target` (171 of them bulk-set by a one-off at the owner's explicit request; backup in `data/audit/facilities-mi-rhc-target-backup-2026-10-13.json`). **Hand-owned per the field-ownership hard rule in `CLAUDE.md` — no script may ever write this field**, same as on Orgs/SORHS/SRHAS |

## BD shortlisting fields (Orgs, SORHS, SRHAS)

`shortlist_leads.py` adds the same three fields to **Orgs**, **SORHS** and **SRHAS**
(listed per-table below). The ownership split is the whole design:

| Field | Type | Created by | Written by |
|---|---|---|---|
| `BD Shortlisted` | checkbox | hand (UI) | `shortlist_leads.py` |
| `BD Shortlist Notes` | singleLineText | `shortlist_leads.py` | `shortlist_leads.py` |
| `Target Status` | singleSelect (Candidate/Target/Passed) | hand (UI) | **hand only — never by script** |

Orgs also carries `BD Lanes` (code-owned, see the Orgs table above), the one shortlist
field written on decided records too.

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
else touches them.) Import into Airtable was a manual one-off for the 4 CSV-seeded
tables below — no script in this repo automates it, and the 2026-08-04 field renames
were likewise done by hand in the UI, so the CSVs no longer match the live column
names. As of 2026-07-08, the underlying source CSVs for 3
of them (SORHS, SORH Contacts, SRHAS) have been added to `data/` so at least the
source data itself is version-controlled, even though the import step isn't:
- `data/seeds/sorh_organizations.csv` — source for SORHS
- `data/seeds/sorh_contacts.csv` — source for SORH Contacts
- `data/seeds/state_rural_health_associations.csv` — source for SRHAS

`rhtp spotlight 50`'s source (`data/seeds/rhtp_50state_airotone_bd.csv`) is also the
same CSV that `enrich_states_rhtp.py` uses to enrich the States table directly —
the two are duplicative outputs of the same source data, one merged into States,
one kept as its own standalone table.

Separately, `data/seeds/rht_abstracts_50state.csv` is a second-source enrichment input
(used by `enrich_states_abstracts.py`, not by any standalone table) — hand-tagged
from the official RHT Program State Project Abstracts (Dec 2025 PDF). It drives the
`mentionsRespiratory` / `mentionsRemoteMonitoring` / `mentionsValueBasedPayment`,
`rhtpLane`, `abstractFitTier`, `abstractOutreachHook`, and `subrecipientTypes`
fields on States.

### SORHS
51 rows (Michigan has two offices; every other state has one).

⚠️ **The 2026-08-04 rename changed `State`'s *contents*, not just its name.** It held
full state names ("Alaska"); `state` now holds 2-letter codes ("AK"). `score_sorhs()`
joins on `states_by_code` because of this — a name-only fix would have joined nothing
and silently zeroed every SORHS state signal. Two rows were mis-coded in that
conversion; see the note below the table.

| Field | Type | Notes |
|---|---|---|
| state | multilineText | was `State`; **now 2-letter codes, was full state names** |
| orgName | multilineText | was `Organization Name` |
| FORHP Region | singleSelect (Region A–E) | |
| orgType | singleSelect (State Government SORH / University Based SORH / Non-Profit SORH / Non Profit SORH) | was `Org Type` |
| Email | multilineText | was `Primary Email`. All 51 rows populated — `SORHS_RULES["require_email"]` gates on it |
| Phone | multilineText | |
| Address | multilineText | |
| Website | multilineText | |
| Year Founded | number | |
| Affiliation | multilineText | |
| Department | multilineText | |
| NOSORH Profile URL | multilineText | |
| fullState | multilineText | **code-owned, derived.** Spelled-out state name, written by `fill_full_state.py` from `States.name` keyed on `state`. Added by hand 2026-09-09 so Salesforce merge fields read "Alaska", not "AK". A wrong value is corrected in place on the next run |
| firstName | multilineText | **human-owned.** Added by hand 2026-09-09; 47 of 51 filled by `derive_sorhs_names.py`, which only ever fills a blank |
| lastName | multilineText | **human-owned.** Person surname. A blank cell is the research queue — it pushes to Salesforce as the literal `Unknown`, and no script ever writes that placeholder back here |
| Contact Count | number | |

**Two bad state codes from that conversion — found and fixed 2026-08-06.** Worth keeping
as the evidence for why the ⚠️ above matters: *Alaska State Office of Rural Health* came
out as `AL` (Alabama), so it joined Alabama's abstract signal and scored 30 instead of 40
against Alabama's outreach hook; *Virginia State Office of Rural Health* came out as `VI`
(US Virgin Islands), which isn't in `States` at all, so it resolved to nothing and lost
its state signal entirely. Both corrected in the UI. Neither ever flipped
`BD Shortlisted` — SORHS `MIN_SCORE` is 0, so every row with an `Email` is ticked
regardless — and the shortlist was never run against the bad codes, so nothing wrong was
written to the base.

Audited 2026-08-06 after the fix: all 51 rows carry a valid USPS code that matches their
org name and resolves against `States`. `MI` is the only duplicated code, which is
correct — Michigan has two offices. Re-run that audit after any future bulk edit here.

### SORH Contacts
| Field | Type |
|---|---|
| State | multilineText |
| Organization Name | singleSelect (all 50 state SORH org names) |
| Contact Name | multilineText |
| Title | multilineText |
| Is Company Administrator | singleSelect (blank/Yes) |

### SRHAS
39 rows.

| Field | Type | Notes |
|---|---|---|
| orgName | multilineText | was `Organization Name` |
| Abbreviation | multilineText | |
| States Covered | multipleSelects (state names) | **still full state names** — this is why `score_srhas()` keeps using `states_by_name` while `score_sorhs()` switched to codes |
| Website | multilineText | |
| Description | multilineText | |
| RHIhub Detail URL | multilineText | |
| state | multilineText | added 2026-08-04, 2-letter code of the association's home state. Not read by any script — `States Covered` is what scoring uses |
| orgType | multilineText | added 2026-08-04 (e.g. "RHA") |
| Email | multilineText | added 2026-08-04, **empty on all 39 rows** — no email gate is applied to SRHAS |
| Phone | singleLineText | added 2026-08-04 |
| fullState | multilineText | **code-owned, derived.** Spelled-out state name, written by `fill_full_state.py` from `States.name` keyed on `state`. Added by hand 2026-09-09 so Salesforce merge fields read "Alaska", not "AK". A wrong value is corrected in place on the next run |
| firstName | multilineText | **human-owned.** added 2026-09-09, empty on all 39 rows — SRHAS has no email to derive a name from |
| lastName | multilineText | **human-owned.** added 2026-09-09, empty on all 39 rows. A blank cell is the research queue — it pushes to Salesforce as the literal `Unknown`, and no script ever writes that placeholder back here |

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

### regional orgz
Created by hand, empty as of 2026-08-06 — a single `Name` (singleLineText) field and
no rows. Nothing in this repo reads or writes it.
