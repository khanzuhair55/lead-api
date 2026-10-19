# Facilities table

Where the `Facilities` table came from, how its columns map onto the rest of the
base, and the data-quality quirks worth knowing before trusting NPI/CCN as keys.

## Source

`data/seeds/facilities_merged.csv` — a roster of 9,804 RHC/CAH/FQHC facilities (Rural
Health Clinics, Critical Access Hospitals, Federally Qualified Health Centers),
pre-merged from multiple source rosters before it reached this repo. Seeded into
Airtable once by `seed_facilities.py`; unlike States/Awards/Opportunities/Events,
nothing re-syncs it — there's no upstream API for this data, so it's a one-time
load, not a recurring pipeline.

## Column merge

Every other manually-seeded table in this base (SORHS, SRHAS — see `SCHEMA.md`)
follows the same naming split: fields that also exist on `Orgs` stay in Orgs'
casing so they read consistently across tables; fields unique to the table are
Title Case. `Facilities` follows the same rule, matched against the live `Orgs`
schema (`SCHEMA.md`):

| CSV column | Airtable field | Type | Why |
|---|---|---|---|
| `orgName` | `orgName` | singleLineText (primary) | identical to `Orgs.orgName` already — no rename needed |
| `state` | `state` | singleLineText | identical to `Orgs.state` already |
| `phone` | `Phone` | singleLineText | merged onto `Orgs.Phone`'s casing (Orgs' hand-added contact fields are Title Case, not camelCase, unlike its core `orgName`/`state`/`orgType`) |
| `website` | `Website` | multilineText | merged onto `Orgs.Website`'s casing and type |
| `legalName` | `Legal Name` | singleLineText | no Orgs equivalent — Title Case, matching SORHS's own unique fields (`Address`, `Year Founded`, etc.) |
| `facilityType` | `Facility Type` | singleSelect (RHC/CAH/FQHC) | no Orgs equivalent. Since renamed in the UI to `orgType` (noticed 2026-10-13) |
| `npi` | `NPI` | singleLineText | no Orgs equivalent |
| `ccn` | `CCN` | singleLineText | no Orgs equivalent |
| `address` | `Address` | singleLineText | no Orgs equivalent |
| `city` | `City` | singleLineText | no Orgs equivalent |
| `zip` | `Zip` | singleLineText | no Orgs equivalent |

`Orgs` has no NPI/CCN/address/city/zip/facility-type/legal-name field at all, so
those seven stay facility-only.

## Transformation applied before import

**Zip zero-padding.** The source CSV had lost leading zeros on ~510 rows — e.g.
Athol Memorial Hospital (Athol, MA) was stored as zip `1331` instead of `01331`,
almost certainly from a prior spreadsheet round-trip that treated the column as a
number. US ZIP codes are a fixed 5 or 9 digits, so this is unambiguous to restore
(`zfill`), not a guess. All zips were normalized to `NNNNN` or `NNNNN-NNNN` before
import. `Zip` (like `NPI` and `CCN`) is created as `singleLineText`, not `Number`,
specifically so this can't happen again on the Airtable side — Airtable's own CSV
importer tends to guess `Number` for all-digit columns, which would silently
re-strip the padding.

Nothing else was changed. Phone formatting, CCN placeholder values, and duplicate
NPI/CCN values (below) are preserved exactly as they came in.

## Governance fields (added 2026-08-13, not yet populated)

`Email`, `BD Shortlisted` (checkbox), `BD Shortlist Notes`, and `Target Status`
(singleSelect: Candidate/Target/Passed) were added to the table on 2026-08-13,
matching the shape `Orgs`/`SORHS`/`SRHAS` already have — empty on every row. No
scoring logic exists for Facilities yet (`shortlist_criteria.py`/
`shortlist_leads.py` don't touch this table), so `BD Shortlisted`/`BD Shortlist
Notes` are unwritten placeholders for when that's built. `Target Status` is
hand-owned per `CLAUDE.md`'s field-ownership hard rule the moment it exists — no
script may write it, even though none currently reads or writes it either.

## Data quality quirks

- **NPI is not a reliable unique key.** 999 rows (10%) are blank, and 298 values
  are shared by more than one row — multi-service sites (e.g. a hospital and its
  attached clinic) can share an NPI.
- **CCN is messy free text, not a numeric identifier.** Alongside standard 6-digit
  CCNs (984 of which start with `0` — a real, significant leading zero from the
  2-digit state prefix, e.g. Alabama's `01`), the column also contains: `n/a` /
  `N/A`, `00000` placeholders (mostly FQHCs, which — unlike CAHs and RHCs — aren't
  CMS-certified via a CCN), letter-suffixed values (`303814A`), state-license-style
  codes (`CA374673`), and one row reading `"Application has not been submitted"`.
  Never join or dedupe on CCN without normalizing/filtering these first.
- **`legalName` differs from `orgName` on 6,249 of 9,804 rows** — this is expected,
  not a data error: many facilities (individual clinics) roll up to one parent
  legal entity (a hospital system), so `Legal Name` is many-to-one against
  `orgName`.
- **`Phone` format is inconsistent** — raw 10-digit strings, dashed
  (`805-346-8185`), and some with extensions (`541-484-4800 x54134`) all coexist,
  unreformatted.
- **`Website` is blank on 90% of rows.**

## Re-running

`seed_facilities.py` refuses to run if the `Facilities` table already exists, to
avoid inserting 9,804 duplicate records. To reload from a corrected CSV, delete
the table in the Airtable UI first (the API can't do this), then rerun.
