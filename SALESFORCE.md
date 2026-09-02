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
- **Custom fields on `Lead`** (created by hand):
  - `Airtable_Record_Id__c` — Text(255), External ID, Unique. The upsert key.
  - `Airtable_Source_Table__c` — Text(50). Which Airtable table the row came from.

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

**Record IDs do not carry across bases.** The same logical row has entirely
different record IDs in the two bases. Since `Airtable_Record_Id__c` is the
upsert key, changing source base silently duplicates every Lead unless the
existing ones are re-keyed first. This already happened once: the first 51
SORHS Leads were pushed keyed on staging IDs, then re-keyed in place to
main-base IDs (matched on `orgName`, 51/51 exact) before the source switch.

## The scripts

- [`sf_auth_test.py`](sf_auth_test.py) — handshake test, and the de-facto auth
  module the sync imports (`sf_authenticate`, `SF_API_VERSION`).
- [`sf_auth_dryrun.py`](sf_auth_dryrun.py) — read-only handshake that resolves
  *which user* the token runs as (`preferred_username` from `/services/oauth2/userinfo`),
  asserted against `EXPECTED_USERNAME`. Written when the integration user was renamed
  `zuhair@` → `airtable@airotone.com` on 2026-09-02; Client Credentials never sends a
  username, so the rename was a no-op, and this is how that was confirmed rather than
  assumed. Prints the raw Salesforce body on any failure and exits 1. Writes nothing.
- [`sf_lead_sync.py`](sf_lead_sync.py) — mechanics: fetch, map, upsert.
- [`sf_lead_mappings.py`](sf_lead_mappings.py) — the tuning surface: per-segment
  table, field mapping, `Description` composition, enabled/blocked state. Same
  split as `shortlist_leads.py` / `shortlist_criteria.py`.

```bash
python sf_auth_test.py                   # PASS/FAIL for both connections
python sf_auth_dryrun.py                 # read-only: prove token + resolve Run As user
python sf_lead_sync.py sorhs --dry-run   # print payloads, no writes
python sf_lead_sync.py sorhs             # create/update Leads
```

Mapping notes: these are org-level leads with no named contact, so the org name
goes into **both** `Company` and `LastName` (Salesforce requires `LastName`).
Fields with no natural Lead equivalent — `orgType`, NOSORH profile URL,
`BD Shortlist Notes`, and per-segment extras like NPI/CCN — are folded into
`Description`.

The sync reads `Target Status` and never writes it, per the field-ownership
rule in `CLAUDE.md`.

## Segment status

Segments roll out **one at a time**, as each one's contact data lands. This is
deliberate pacing, not a limitation to fix by enabling everything.

| Segment | Enabled | Target rows | Email | Phone | Notes |
|---------|---------|-------------|-------|-------|-------|
| `sorhs` | **yes** | 51 | 51 | 51 | live in Salesforce |
| `orgs` | no | 370 | 0 | 0 | needs enrichment |
| `srhas` | no | 39 | 0 | 0 | needs enrichment |
| `facilities` | no | 105 | 0 | 75 | deferred by choice despite phone coverage |

Counts as of 2026-08-24. Enable a segment by flipping `enabled` in
`sf_lead_mappings.py`.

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

- **Same org in two tables** — becomes 2 Leads the moment `srhas` is enabled:
  - Colorado Rural Health Center (SORHS + SRHAS)
  - Michigan Center for Rural Health (SORHS + SRHAS)
  - South Carolina Office of Rural Health (SORHS + SRHAS)
- **Duplicated within `Orgs`** — likely genuine dupes from the `awardeeName`
  derivation: Freestone Medical Center, Molina Healthcare of Texas, Superior
  Health Plan (2 each).
- **Duplicated within `Facilities`** — 15 names covering multiple sites with
  distinct NPI/CCN (e.g. Cobre Valley Regional Medical Center ×4, Benson
  Hospital ×3). These are plausibly *legitimate* separate leads, but that is a
  decision, not an obvious answer.

Only SORHS is live and it is clean, so nothing is broken today. This bites when
the second segment is enabled.

## 4. Salesforce duplicate rules — unknown

Nobody has checked whether the org has active duplicate rules on `Lead`
(Setup → Duplicate Management). If it does, they may block or flag inserts once
volume rises. Worth confirming before the next segment.

## 5. Cadence — manual by choice

No cron. Every run is by hand. Revisit once more than one segment is live; if
it is ever automated, follow the repo convention that unattended jobs commit
but never push.
