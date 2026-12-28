# Airtable → Salesforce lead sync

Pushes vetted BD leads from the main Airtable base into Salesforce as `Lead`
records. Separate from `sync.py` (RCJ → Airtable), which it never touches.

## Salesforce side

Set up by hand in the Salesforce UI; none of it is provisioned by code.

- **Org**: `airotoneinc.my.salesforce.com` (Enterprise Edition)
- **Auth**: OAuth 2.0 Client Credentials Flow via an **External Client App**
  named `Airtable Sync`. Salesforce is phasing Connected Apps out in favour of
  External Client Apps — same OAuth mechanics, relabelled UI. Notable
  differences when setting one up:
  - "Enable Client Credentials Flow" lives under a **Flow Enablement** section.
  - The **Run As** user and **IP Relaxation** are on a separate **Policies**
    tab that only appears after the first save.
  - Setting Run As is *not* sufficient on its own. If Permitted Users is
    "Admin approved users are pre-authorized" (the default), the integration
    user's **profile must also be added to the app's authorized profiles**, or
    tokens are rejected despite a valid Run As.
  - A Callback URL is required to save even though this flow never redirects.
  - Retrieving the Consumer Secret usually triggers an email identity check the
    first time.
- **Runs as** a dedicated API-only integration user. Leads it creates are
  **owned by that user**, so they do *not* appear under "My Leads" in the UI —
  use the **All Leads** list view. This is deliberate: it keeps machine-created
  records visibly machine-created.
- **Field-level security**: the integration user's profile starts with almost
  nothing. A Permission Set granting FLS on `Email`, `Phone`, `Website`,
  `Street`, `City`, `State`, `PostalCode` was required — without it the sync
  can create a Lead but silently cannot write any contact detail. Verify with
  a `describe` call, not by reading the profile UI.
  **Widened 2026-12-28** for the fire-lead enrichment: Read + Edit on `Title`,
  `LeadSource`, `Industry`, `NumberOfEmployees` (before this they were hidden, which is
  why titles sat in `Description`). `HasOptedOutOfEmail` and `DoNotCall` are visible
  and currently editable; no script writes them, and read-only would be safer.
  `MobilePhone` and `Rating` are visible too. Still no access to Account, Contact,
  Opportunity, Task or the Setup objects (`PermissionSetAssignment`, `DuplicateRule`).
  Campaign is read-only; CampaignMember is read/create/edit/delete.
- **Custom fields on `Lead`** (created by hand):
  - `Airtable_Record_Id__c` — Text(255), External ID, Unique. The upsert key.
  - `Airtable_Source_Table__c` — Text(50). Which Airtable table the row came from.
  - Added 2026-12-28 for enrichment (deliberately three, not one per fact: only what
    marketing filters or sends on gets its own field):
    - `Email_Check__c` — Picklist: Deliverable / Risky / Will bounce / Unverified. The
      Orbisearch result for the Lead's **own** `Email`; blank when not checked.
    - `Dept_Inbox__c` — Email. The department's general inbox; never one that bounces.
    - `Enrichment_Notes__c` — Long Text(32,768). **Code-owned**, replaced whole on each
      push: department size, main line, decision-maker, federal grants, email check
      and sources. Kept apart from `Description` so booth notes are never touched.
  - When a custom field is created, its FLS step lists profiles only: the permission
    set needs Read + Edit ticked separately, or writes are silently dropped.

Upserts use Salesforce's native external-ID upsert
(`PATCH /sobjects/Lead/Airtable_Record_Id__c/{value}`), so re-running updates
in place rather than duplicating.

## Airtable side

Source is the **main** base (`AIRTABLE_BASE_ID`), filtered to
`Target Status = "Target"` — *not* the `Rural Pipeline` staging base, even
though that base mirrors the same vetted records. Two reasons: its synced
fields are read-only so enrichment has nowhere to write, and it drifts (see
`RURAL_PIPELINE.md`). `Rural Pipeline` remains a human review surface with no
code reading it.

**The `orgs` segment has a second gate: `sfready`.** It pushes only rows that are
`Target` *and* have the hand-owned `sfready` checkbox ticked (`require_checkbox` in
`sf_lead_mappings.py`). `Target` means "worth pursuing"; `sfready` means "contact
enrichment is done, send it" — the final tick before a row becomes a Lead. Added
2026-10-01 because Orgs has 420 Target rows and enrichment lands a few at a time;
without it, enabling the segment would push every unenriched row as `Unknown`.
No script writes `sfready`. Other segments are not gated (SORHS/SRHAS were fully
enriched before going live and have no such column).

**Record IDs do not carry across bases.** The same logical row has entirely
different record IDs in the two bases. Since `Airtable_Record_Id__c` is the
upsert key, changing source base silently duplicates every Lead unless the
existing ones are re-keyed first. This already happened once: the first 51
SORHS Leads were pushed keyed on staging IDs, then re-keyed in place to
main-base IDs (matched on `orgName`, 51/51 exact) before the source switch.

## The scripts

- [`sf_auth_test.py`](../scripts/sf_auth_test.py) — handshake test, and the de-facto auth
  module the sync imports (`sf_authenticate`, `SF_API_VERSION`).
- [`sf_auth_dryrun.py`](../scripts/oneoff/sf_auth_dryrun.py) — read-only handshake that resolves
  *which user* the token runs as (`preferred_username` from `/services/oauth2/userinfo`),
  asserted against `EXPECTED_USERNAME`. Written when the integration user was renamed
  `zuhair@` → `airtable@airotone.com` on 2026-09-02; Client Credentials never sends a
  username, so the rename was a no-op, and this is how that was confirmed rather than
  assumed. Prints the raw Salesforce body on any failure and exits 1. Writes nothing.
- [`sf_lead_sync.py`](../scripts/sf_lead_sync.py) — mechanics: fetch, map, upsert.
- [`sf_lead_mappings.py`](../scripts/sf_lead_mappings.py) — the tuning surface: per-segment
  table, field mapping, `Description` composition, enabled/blocked state. Same
  split as `shortlist_leads.py` / `shortlist_criteria.py`.

```bash
python scripts/sf_auth_test.py                   # PASS/FAIL for both connections
python scripts/oneoff/sf_auth_dryrun.py                 # read-only: prove token + resolve Run As user
python scripts/sf_lead_sync.py sorhs --dry-run   # print payloads, no writes
python scripts/sf_lead_sync.py sorhs             # create/update Leads
python scripts/sf_lead_sync.py srhas             # same, for the SRHAS segment
```

A failed upsert (an Email Salesforce rejects, say) is printed as `FAILED` and the
run continues with the next record; the summary line counts failures and the
exit status is 1 if there were any. Before 2026-09-19 one bad row aborted the
run for every record after it.

Values are edge-stripped before they are sent (`_clean()` in `sf_lead_sync.py`)
because hand-entered cells carry stray spaces and Salesforce rejects an Email
containing any. Only the edges: an *internal* space is a data error to fix in
Airtable — the SRHAS push found one (`info@ tnruralhealth.org`) and it was
corrected in the UI, not papered over.

### Field mapping

| Lead field | Airtable field | Fallback |
|---|---|---|
| `Company` | `orgName` | — |
| `FirstName` | `firstName` | — (optional on Lead) |
| `LastName` | `lastName` | literal `"Unknown"` |
| `Email` | `Email` | — |
| `Phone` | `Phone` | — |
| `Website` | `Website` | — |
| `State` | `fullState` | `state` (the 2-letter code) |

Fallbacks live in `FIELD_FALLBACKS` in `sf_lead_mappings.py` and are applied by
`resolve_field()` in `sf_lead_sync.py`: preferred field, then fallback field,
then literal. An unresolved field is omitted from the payload rather than sent
empty, so a blank Airtable cell leaves the existing Salesforce value alone.

**`State` is the spelled-out name** (`fullState`, written by
`fill_full_state.py` from `States.name`), so email-template merge fields render
"Alaska" rather than "AK". Verified 2026-09-09 that State/Country picklists are
**not** enabled on this org — `Lead.State` describes as a plain string(80) with
zero picklist values and there is no `StateCode` field — so full names are free
text and need no picklist label matching. **Re-check this with a describe if
picklists are ever turned on**; with them on, an unaccepted value is rejected or
silently dropped, the same failure mode as missing FLS.

**`LastName` falls back to the literal `"Unknown"`, never to `orgName`.** Until
2026-09-09 the org name went into *both* `Company` and `LastName`, because
Salesforce requires `LastName` and no person name existed. That rendered the
organization in `{{Lead.FirstName}}`/`{{Lead.LastName}}` salutations, produced a
Contact named after the org on Lead conversion, and made "researched, nobody
found" indistinguishable from "not yet researched".

`"Unknown"` is a deliberate, greppable placeholder — do not rename it to
something cleverer, and **do not write it back into Airtable**. A blank
`lastName` in Airtable is the research queue; a placeholder there destroys the
only signal. In Salesforce, a Lead list view filtered on `LastName = "Unknown"`
*is* that queue. Currently 4 SORHS rows: Colorado Rural Health Center, Well
Ahead Louisiana, Northern Michigan University Center for Rural Health, and
Pennsylvania Office of Rural Health — all role or opaque email addresses
(`mm@`, `wellahead@`, `ruralhealth@`, `lad3@`) with no derivable person — plus
2 SRHAS rows since 2026-09-19: Texas Rural Health Association
(`texasruralhealth@`) and West Virginia Rural Health Association (`info@`).

Fields with no natural Lead equivalent — `orgType`, NOSORH profile URL,
`BD Shortlist Notes`, and per-segment extras like NPI/CCN — are folded into
`Description`.

`Facilities` inherits this mapping but has no `fullState`/`firstName`/`lastName`
columns, so it degrades cleanly to the old behaviour: the 2-letter code via the
`State` fallback, and `Unknown`. That segment is disabled, so it is theoretical
until it ships.

The sync reads `Target Status` and never writes it, per the field-ownership
rule in `CLAUDE.md`.

## Segment status

Segments roll out **one at a time**, as each one's contact data lands. This is
deliberate pacing, not a limitation to fix by enabling everything.

| Segment | Enabled | Target rows | Email | Phone | Notes |
|---------|---------|-------------|-------|-------|-------|
| `sorhs` | **yes** | 51 | 51 | 51 | live in Salesforce — 51 Leads, 47 with a real person name |
| `srhas` | **yes** | 39 | 39 | 27 | live since 2026-09-19 — **34 Leads, not 39**: 5 rows skipped as SORHS duplicates (below); 32 with a real person name |
| `orgs` | no | 420 | 13 rows with Email or Phone | | gated on `sfready` — 9 ticked as of 2026-10-01; enrichment in progress. **25 FL Leads and 23 fire Leads already pushed outside the gate** (below) |
| `facilities` | no | 105 | 0 | 75 | deferred by choice despite phone coverage |

SORHS counts as of 2026-08-24, SRHAS as of 2026-09-19. Enable a segment by
flipping `enabled` in `sf_lead_mappings.py`.

**Florida Orgs were pushed once, by hand, bypassing `sfready` (2026-10-13).** At the
user's request, 25 of the 28 `state = FL`, `Target` Orgs went in as Leads even though
only 3 were ticked `sfready`. A throwaway script reused `build_lead_payload` and
`upsert_lead`, so the payloads match exactly what the `orgs` segment sends. It was not
committed, and neither `sf_lead_sync.py` nor `enabled` changed. The rows that had no
named person went in as `LastName = "Unknown"`. Three rows were skipped because each
is the empty twin of another FL record: `Calhoun Liberty Hospital Association`,
`North Walton Doctors` and `North Florida Pediatrics Associates`. Their
contact-bearing twins were the ones pushed. What this means later on:
- Salesforce now holds 22 Orgs Leads whose Airtable rows are not `sfready`.
- When the segment is enabled, it will not touch those 22 until someone ticks them.
  Ticking them later updates the Leads in place, since the upsert key is the record
  id. It does not create duplicates.
- If you tick `sfready` on any of the three skipped twins, that pushes a second Lead
  for the same org.
**Fire orgs were pushed once, bypassing `sfready` and `Target` (2026-11-17).** At the
owner's request, every fire department and fire-related Org in Airtable went in as a Lead,
whatever its `Target Status`. The script is committed:
[`scripts/oneoff/sf_push_fire_orgs.py`](../scripts/oneoff/sf_push_fire_orgs.py). It
picks orgs with the Fire/EMS shortlist lane's own rule (`fire_score()` labels `fire
dept` or `fire`), so standalone EMS agencies were **not** pushed. It reuses
`build_lead_payload` with the `orgs` segment and `upsert_lead`, so the payloads match
what the segment sends.
- **23 Leads were created.** Six were already `Target` + `sfready` with contacts. Nenana
  was `Target` without a contact. Sixteen were undecided, Yakutat among them, which
  qualifies through "EMS and Fire Response" in its award text.
- **Rows with no named person** went in as `LastName = "Unknown"`, 18 of the 23.
- **Description:** every Lead carries `Lane: Fire/EMS`. Rows pushed outside the gate
  also say `Pushed outside Target/sfready gate (fire batch 2026-11-17)`.
- **Skipped**, pinned by record id in the script's `SKIP`:
  - Pulsara, a vendor that serves Fire/EMS rather than a fire org.
  - The empty Ponca City twin (`reciInrv1QCHqxDHm`). Its twin was pushed.
  - Red White & Blue Fire Protection District. A Lead already existed for it, created
    by hand on 2026-11-04: `Red White & Blue Fire`, `00QVq00000wfQa2MAE`, with no
    `Airtable_Record_Id__c`. Pushing would have duplicated it.
- **Re-running** the script is safe: it was verified to give 0 created, 23 updated.
- **Carlin's email** had a trailing `/` in Airtable. It was corrected there before the
  push, since Salesforce rejects it.
- **What this means later, as with Florida:**
  - 17 of these Leads come from Airtable rows that are not `sfready`. When the `orgs`
    segment is enabled, it won't touch them until they're ticked. Ticking them updates
    the Leads in place.
  - Ticking `sfready` on the Ponca City twin or on Red White & Blue would create a
    second Lead for that org.

**FFCA booth scans and website sign-ups were pushed from CSVs, not Airtable (2026-11-19).**
These came from two CSVs the owner exported by hand. They are kept in `data/seeds/ffca-2026/`
and are the only source of these Leads, so keep them. Pushed by
[`scripts/oneoff/sf_push_event_leads.py`](../scripts/oneoff/sf_push_event_leads.py) at the
owner's request. Every row went in, non-buyers included.
- **47 Leads were created.** None of the 46 distinct emails was already a Lead.
  - **25 booth scans** from the FFCA Safety & Health Conference, 2026-10-19/20.
    `Airtable_Record_Id__c = ffca2026:<badge LeadID>`,
    `Airtable_Source_Table__c = FFCA Safety & Health 2026 (booth)`.
  - **22 website / social sign-ups**, 2026-09-25 to 2026-10-21.
    `Airtable_Record_Id__c = websignup:<sign-up timestamp>`,
    `Airtable_Source_Table__c = Website sign-up (social)`.
- **Re-running** is safe: it was verified to give 0 created, 47 updated.
- **`Description` carries what has no writable field.** That means job title, source and
  date, and the booth's tags (HOT LEAD!, INTERESTED BUYER, SCHEDULE DEMONSTRATION, ...)
  plus the star rating as the top line. `Title`, `LeadSource` and `Rating` have no FLS
  for the integration user.
- **Booth Leads have no phone.** Every phone cell in the badge export was `#ERROR!`.
- **Non-buyers say what they are** in a `Description` line starting `Is:`. They are a
  vendor (Cross Plains Solutions), an architect, a producer, two peer-support groups, the
  State Fire Marshal, and two individuals with no department, who have
  `Company = Individual (no department)`.
- **Fixes to the source data** are listed in each Lead's `Description` under "Data fixes":
  - `.con` → `.com` (Landon Garner)
  - TN → Utah (Draper City)
  - Corey Hojek pushed without an email, because his row repeated Connor Armatrout's
  - "Curtis Taylor"/"Taylor" → Curtis
  - lowercase names capitalised
  - blank state → Florida where the badge had an FFCA region
  - "Station 60" (Phoenix) → `LastName = Unknown`

**Florida Firefighter I & II academies were pushed from a workbook (2026-11-23).**
The source is the "Florida Academies" tab of `Top50_FF1-2_Academies_RPM_Prospects.xlsx`,
kept in `data/seeds/fl-academies/`. It lists all 53 training centers the Florida Bureau of
Fire Standards & Training approves to run the recruit course. Pushed by
[`scripts/oneoff/sf_push_fl_academies.py`](../scripts/oneoff/sf_push_fl_academies.py).
- **53 Leads were created.**
  - `Airtable_Record_Id__c = flacademy:<slug of the academy name>`, so a reordered sheet
    can't shift keys.
  - `Airtable_Source_Table__c = FL BFST Firefighter I/II academies`.
- **Re-running** is safe: it was verified to give 0 created, 53 updated.
- **`Description`** holds the contact's title, academy type and region. It also holds
  the workbook's notes and any second contact named there (Frank Ennist at the State Fire
  College, Teresa Campbell at Daytona State). Rows also on the workbook's national Top 50
  tab say so.
- **Every Lead says "confirm contact before outreach",** because the state list is undated.
- **Gaps, all from the source list:**
  - First Responder Training Group has no email: it was misprinted on the state list, and
    the printed text is quoted in its Description.
  - Marion Technical College has no contact name, so it is `LastName = Unknown`. The email
    suggests Raquel Freytes.
  - Barry University has no address, and the Hialeah training facility has no ZIP.
- **Brevard County Fire Academy** (Chad Cawby) shares the `brevardfl.gov` domain with the
  FFCA booth Lead Wayne Strawser. They are different people at the same county.
- **The workbook's national "Top 50 Academies" tab has not been pushed.**

**`Lane` line in `Description` (since 2026-11-17).** The `orgs` segment's
`description_parts` include `("Lane", "BD Lanes")`. `BD Lanes` is the code-owned
shortlist lane (`RPM`, `Fire/EMS`), kept current on decided rows too, so a Target fire
department reads `Lane: Fire/EMS` in Salesforce.

**Michigan RHC outreach targets were pushed from a CSV, not from Airtable (2026-10-13).**
`data/exports/mi-rhc-outreach-targets-2026-10-13.csv` groups 210 MI `Facilities` RHC rows into
65 outreach targets (a system, hospital or practice). It also carries contact research
— name, title, confidence — which exists nowhere in Airtable, because `Facilities` has
no person fields. Each target became one Lead (65 in all, waves 1–3), so the CSV is
the only source for these Leads; keep it.
- **Key:** `Airtable_Record_Id__c = mirhc:<lowest Facilities record id in the
  group>`. It survives re-ranking, and the prefix keeps it clear of any future
  per-site Facilities key. Re-running was verified: 0 created, 65 updated.
- **Source:** `Airtable_Source_Table__c = Facilities (MI RHC rollup)`.
- **Names:**
  - `FirstName`/`LastName` come from the first named person, with credentials
    dropped. Every other person goes in `Description`.
  - With no name, `LastName` is `Unknown`, as everywhere else. That applies to 52
    of the 65.
- **Description** holds:
  - the contact title(s), because the integration user has no FLS on `Lead.Title`
  - confidence, wave, segment, parent system and next step
  - the sites, counties, legal entities, CCNs and source URL
- **Email:** none is sent; the CSV has none.

The `facilities` segment stays disabled. **If it is ever enabled, it will create
per-site Leads that duplicate these system-level ones.** That includes the 65 MI CAH
`Target` Facilities the CSV leaves out, which are the hospitals behind the same
systems. Exclude MI, or skip by record id, before enabling it.

`Madison County Hospital Health System` was pushed carrying an Iowa email and phone
(`madisonhealth.com`, 515 area code). That is the wrong hospital and needs fixing in
Airtable and then re-pushing.

**Five SRHAS rows are deliberately not pushed.** They are the same org and/or
the same person as a SORHS Lead already in Salesforce, so pushing them would
put one human in the pipeline twice. Matched 2026-09-18 on `orgName` *or*
`Email` against the live SORHS Leads — the earlier prediction of three
(Colorado, Michigan, South Carolina) was name-only and missed the two where a
single person runs both the state office and the association:

| SRHAS row | Duplicates SORHS Lead | Why |
|---|---|---|
| South Carolina Office of Rural Health | same | same org, same email |
| Montana Rural Health Association | Montana Office of Rural Health | same person (`natalie.claiborne@`) |
| Oregon Rural Health Association | Oregon Office of Rural Health | same person (`duehmigr@ohsu.edu`) |
| Michigan Center for Rural Health | same | same org, different contact |
| Colorado Rural Health Center | same | same org, different contact |

They are pinned by record id in `skip_record_ids` on the `srhas` segment. They
stay `Target` in Airtable — `Target Status` is the human's field and the skip
must not leak into it — and every run prints them as `skipping`, so the list
is never invisible. A skip id that matches no Target row is printed as a
WARNING: that means the row was deleted or the id is wrong, and the list should
be looked at rather than trusted. When hunting cross-table duplicates, match on
email as well as name; the name-only pass is what undercounted.

**The Lead count reconciled at 88 = 51 + 34 + 3 on 2026-09-19.** Later batches added
their own `Airtable_Source_Table__c` values (`Orgs`, `Facilities (MI RHC rollup)`,
`FFCA Safety & Health 2026 (booth)`, `Website sign-up (social)`). 51 carry
`Airtable_Source_Table__c = "SORHS"` and 34 carry `"SRHAS"`, each matching its
pushed Airtable rows one-for-one. The other three have a null
`Airtable_Record_Id__c` and predate or sit outside this sync — two 2025 leads
(Oscar Health, ChenMed) and one 2026-09-04 test row. Query on
`Airtable_Source_Table__c` rather than the raw Lead total.

**Fire-lead enrichment pushed 2026-12-28** to the 100 Leads of the campaign
"all florida (academies + signups) - marketing" (`701Vq00001RUZjVIAX`) by
`scripts/oneoff/push_fire_enrichment_sf.py`, from `fire-leads-enriched-2026-11-23.csv`
matched on `Airtable_Record_Id__c`. Standard fields are filled **only when empty**
(written: LeadSource 100, Industry 93, Website 88, Title 87, NumberOfEmployees 57,
Phone 20 = department main line, flagged in the notes); Email Check 77 (2 Will bounce:
Cawby, Jimenez), Dept Inbox 16, Enrichment Notes 95. Never writes `Description`,
`Status`, `Email` or the opt-out fields, and never a guessed email. LeadSource mapping:
booth → Trade Show, sign-ups → Website, academies → Other (no academy value in the
picklist yet; Industry is Fire Department for academies for the same reason). Plans
and before-value backups: `data/audit/sf-fire-enrichment-{plan,backup}-20261228-*.json`.
A re-run with no new data shows 0 changes.

---

# Open items

## 1. Contact enrichment — method undecided

Three of the four segments have no contact data at all. The plan is free
sources plus Claude-assisted research; nothing is designed yet.

The field-ownership rule was amended on 2026-08-24 specifically to unblock this:
enrichment **may** write to records that have a `Target Status` set. What it
still may not do is write `Target Status` itself, or change
`BD Shortlisted` / `BD Shortlist Notes` on a decided record. See `CLAUDE.md`.

## 2. Enrichment precedence — undecided

Where enriched values live, and which one the push sends when a record has
both an original and an enriched value.

Recommended, not yet agreed: add `Enriched Email` / `Enriched Phone` as new
columns on the big base alongside `Enrichment Source` and `Enrichment Date`,
and have `build_lead_payload()` prefer the original field, falling back to the
enriched one. That never overwrites authoritative data, keeps enrichment
auditable, and lets the enriched columns be wiped and regenerated without
touching source data.

## 3. Duplicate records — the real exposure

**Being worked separately as of 2026-08-24.** Findings so far, measured across
all 565 Target rows in the main base:

Contact-value collisions are a non-issue: **0 duplicate emails**, 2 duplicate
phone numbers. Even after enrichment this is harmless — the upsert keys on
Airtable record ID, so two orgs sharing a switchboard number still produce two
distinct Leads.

The actual problem is **one real-world org existing as several Airtable
records**, which the upsert key cannot detect:

- **Same org in two tables** — **resolved 2026-09-19** for SORHS/SRHAS by the
  `skip_record_ids` mechanism (see "Segment status"): the five overlapping
  SRHAS rows are not pushed. The same check will be needed against Orgs and
  Facilities before those segments are enabled.
- **Duplicated within `Orgs`** — likely genuine dupes from the `awardeeName`
  derivation: Freestone Medical Center, Molina Healthcare of Texas, Superior
  Health Plan (2 each).
- **Duplicated within `Facilities`** — 15 names covering multiple sites with
  distinct NPI/CCN (e.g. Cobre Valley Regional Medical Center ×4, Benson
  Hospital ×3). These are plausibly *legitimate* separate leads, but that is a
  decision, not an obvious answer.

SORHS and SRHAS are live and clean between them. The within-`Orgs` and
within-`Facilities` questions are still open and bite when those segments are
enabled.

## 4. Salesforce duplicate rules — unknown

Nobody has checked whether the org has active duplicate rules on `Lead`
(Setup → Duplicate Management). If it does, they may block or flag inserts once
volume rises. Worth confirming before the next segment. Tried 2026-09-18: the
integration user cannot query `DuplicateRule` via the REST or Tooling API
(`INVALID_TYPE`), so this has to be read in the Setup UI by a human. The 34
SRHAS inserts went through without any duplicate-rule error, which suggests no
blocking rule on Email/Company at least.

## 5. Cadence — manual by choice

No cron. Every run is by hand. Two segments are live now, so this is due a
revisit; if it is ever automated, follow the repo convention that unattended jobs commit
but never push.
