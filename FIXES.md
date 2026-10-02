# Fixes log

Silent-failure bugs found and fixed. Logged here because none of these threw an error
where it mattered — they just quietly did the wrong thing, which is the dangerous kind
in a sync pipeline. Newest first.

---

## 2026-10-01 — a row repeated by RCJ's paging aborted the nightly sync at Awards

**Commit:** this one.

**Symptom.** Loud, not silent. The 07:00 UTC run upserted States and then died at
Awards with Airtable `422 INVALID_RECORDS`: "You cannot update the same record
multiple times in a single request". Orgs, Opportunities, Events and the base health
check never ran, which is why there is no 2026-10-01 `Base health` commit.
`sync_state.json` was not written, so it kept the 2026-09-30 counts. Awards batches
before the failing one had already been written, which is harmless because the sync
only upserts. The 2026-10-02 run completed normally and caught everything up.

**Cause.** RCJ's `/awards` payload contained one award `id` twice, and Airtable
rejects a whole upsert batch that names a key more than once. `rcj_paginate()` pages
by offset, and the dataset was changing during the pull (2726 → 2561 → 2614 awards
across three pulls). A row that moves across a page boundary between two requests
comes back on both pages. The 2026-10-01 payload was not kept, so this cause is
inferred. Two facts support it: a re-pull on 2026-10-02 had zero repeated ids, and
`pull_opportunities()` already dedupes its own merge by id.

**The silent half.** The same shift can go the other way: a row that moves backward
across a boundary between requests is on *neither* page and is quietly left out of
that night's pull. This has probably happened before without anyone noticing. Because
the sync only upserts, a left-out row is not deleted. It just isn't refreshed that
night, and the next pull picks it up. It does, however, slightly inflate that night's
`[stale drift]` figure in `data/base-health.md`.

**Fix.** `upsert_table()` now dedupes by `key_field` before writing. It keeps the
last copy of each key, since that one was fetched later and is no staler, and prints
`! N duplicate <key> value(s) in payload for <table>` to `sync.log`. The resolution
is logged rather than silent, so a recurring warning would show that RCJ's paging is
getting worse. That would be the cue to switch to a stable sort or cursor paging if
RCJ offers one. It applies to every table, not only Awards.

**Verified.** Against a stub table, not the live base: three records with one
repeated id produced two upserts, the later copy won, and the warning printed. A
read-only re-pull of `/awards` returned 2614 rows with no repeated ids.

---

## 2026-09-09 — every Salesforce Lead was named after its own organization

**Commit:** `67c81c9`.

**Symptom.** None visible in Salesforce, which is the whole problem. All 51 SORH
Leads had a populated `Name`, a populated `Company`, and a populated `State`. Every
row looked complete. `Name` was identical to `Company` on all 51 — "Colorado Rural
Health Center" as a person's surname — and `State` was `CO` rather than "Colorado".
The failure only becomes visible at the point where it costs something: a rendered
`{{Lead.LastName}}` in an outreach email, or a Contact created by Lead conversion
carrying the organization's name as a human name.

Corroborating evidence that nobody had looked closely: `SALESFORCE.md` and the
handoff both stated "53 SORH Leads" for months. The real figure is 51. The org holds
54 Leads, three of which have a null `Airtable_Record_Id__c` and belong to no
segment — two 2025 leads and a test row. Anyone counting the raw Lead total got 53 or
54 and never reconciled it against the 51 Airtable Target rows.

**Cause.** `Lead.LastName` is non-nillable — Salesforce rejects the insert without
it. At build time the only value available per row was the org name, so
`_CORE_LEAD_FIELDS` mapped `orgName` into both `Company` and `LastName`. That was a
deliberate, documented decision, not an accident; what made it a silent failure is
that satisfying a required field and satisfying it *correctly* are indistinguishable
from anywhere in the pipeline. Nothing downstream can tell a surname from a company
name, so nothing could ever complain.

The same shape applied to `State`: the mapping read the `state` column, which holds
a 2-letter code, and Salesforce accepted it happily because State/Country picklists
are off on this org and `Lead.State` is a plain `string(80)`.

**Fix.** `LastName` now resolves `lastName` → the literal `"Unknown"`, with **no
fallback to `orgName`** — chaining it back is the bug, not a safety net. `State`
resolves `fullState` → `state`. Both go through `FIELD_FALLBACKS` in
`sf_lead_mappings.py`, applied by `resolve_field()` in `sf_lead_sync.py`.

The greppable `"Unknown"` is what converts this from an invisible failure into a
queryable one: `LastName = "Unknown"` is a Lead list view listing exactly the rows
where no person has been identified. That report could not be built before, because
every row looked identically "done". For the same reason `"Unknown"` is **never**
written back into Airtable — a blank `lastName` there is the queue, and filling it
with a placeholder would restore the original condition of everything looking alike.

**The new design has its own quiet surface, deliberately traded for.**
`build_lead_payload()` omits any field that resolves to nothing rather than sending
an empty value, so an unfilled `fullState` does not blank the Lead's State — it
leaves whatever is already there. Combined with the fallback, a broken
`fill_full_state.py` degrades to the *old* behaviour (2-letter codes) rather than to
a visible error, and `run_full_state_fill()` is wrapped so it can never fail the
nightly sync. That is the right trade — a display field must not turn a good sync
into a failed one — but it means **State silently going back to codes is a possible
outcome that no exit status will report**. The check is
`python fill_full_state.py --dry-run`: on a healthy base it writes 0 and reports
every row already correct. Note too that a *missing* field and an *empty* field are
identical to `fields.get()`, so pointing the sync at a base without these columns
(the `Rural Pipeline` staging base, for instance) would lose all enrichment silently
— see `RURAL_PIPELINE.md`.

---

## 2026-09-01 — a stalled Airtable write would have hung the nightly run forever

**Commit:** this one.

**Symptom.** None yet, and that is the point — this one was found while diagnosing a
*loud* failure rather than by being bitten. The 07:00 UTC run that day died with a
visible `ReadTimeout` traceback: Airtable's meta API accepted the connection and then
never answered `preflight_schema_check()` within 30s. That part was fine. The sync
stopped before its first write, exactly as the preflight is designed to, and nothing
was left half-synced.

**Cause.** Two gaps, only one of them silent.

The loud one: `preflight_schema_check()` and `rcj_get()` were the only two bare
`requests.get` calls left in the file, and neither had any retry. Every Airtable
*write* goes through pyairtable, whose default `retry_strategy` already retries five
times with backoff — so a one-second upstream hiccup was survivable everywhere except
these two calls, and a hiccup on either took down the whole run.

The silent one: `AirtableApi(AIRTABLE_TOKEN)` was constructed with no `timeout`, and
pyairtable's default is `None`, meaning *no timeout at all*. The 30s that made the
preflight fail loudly did not exist on the write path. Had the same stall landed
during the Awards or Orgs upsert instead of the preflight, the process would have
blocked on a socket indefinitely — cron would never return, `sync.log` would show a
half-finished run with no error, and the next night's cron would start a second copy
on top of the first. `sync_state.json` would still hold the previous night's counts,
so the usual "did a run finish?" tiebreaker would say no, with nothing to explain why.

**Fix.** A shared `http_get_with_retry()` now backs both bare GETs: three attempts,
2s then 4s backoff, retrying transport errors and 5xx only. 4xx is returned
untouched — RCJ's edge 403s a default User-Agent, and retrying that three times in
silence would bury the one clue that explains it. Each retry prints a line to stdout,
so a stall that recovered still shows up in `sync.log`; an invisible auto-recovery
would just be a new silent failure wearing a fix's clothes.

`AirtableApi` now gets an explicit `timeout=(10, 30)`. `retry_strategy` is left alone
— it was already correct, and layering our own on top would double-retry.

**Verified.** The helper was exercised against unroutable and deliberately-failing
endpoints, not the live base: read timeout exhausts all three attempts and re-raises;
403 returns in 0.2s with no retries; 503 retries twice; 200 is unchanged. The re-run
then completed (1509 awards, 1189 orgs) and a second run reported `(no change)` on
every table, confirming idempotency held.

---

## 2026-08-24 — every UI rename of an Org silently created a duplicate

**Commit:** this one. Field `Orgs.orgKeys` added the same day.

**Symptom.** Two things that looked unrelated. The nightly sync died three runs running
(2026-08-23 → 08-24) on `422 INVALID_VALUE_FOR_COLUMN: Cannot update more than one record
for fields to merge on`. Separately, and much quieter, the same organisation kept turning
up twice in `data/leads-shortlist.md` — once under the readable name a human had given it,
once under the raw upstream name.

**Cause.** `upsert_orgs()` merged on `orgName` — the one field on the table a human is
*expected* to edit. The loop:

1. The sync creates an Org named exactly `Awards.awardeeName`, e.g.
   `Fairfield Hospital District dba Freestone Medical Center`.
2. Someone renames it in the UI to `Freestone Medical Center`. Entirely reasonable.
3. Next run, the payload key is still the long upstream name. It now matches nothing,
   so Airtable **creates a second record**.
4. The new record has no `Target Status`, so `shortlist_leads.py` scores it and ticks
   `BD Shortlisted` — the same org shortlisted twice, with no error anywhere.
5. Rename two such records to the same string and the merge key matches two records at
   once. That is the 422, and it is the *only* loud part of the whole bug.

By the time it was found, 48 award records were linked from more than one Org, and in
nearly every pair both copies carried `BD Shortlisted = True`. The 422 had been latent
since 2026-06-30 and only fired when RCJ resumed returning an award for
`Superior Health Plan`.

**Fix.** A code-owned `orgKeys` field holds the upstream `awardeeName`(s) that map to a
record, and the sync matches on that. `orgName` is written on create and never on update,
so renaming is free and permanent. `preflight_key_uniqueness()` now checks every table's
match key before the first write, so an ambiguous merge is one readable line instead of a
422 partway through. `backfill_org_keys.py` seeded the field.

**Why it surfaced now.** It didn't, really — only the crash did. The duplicate-generation
half had been running since June and was invisible because nothing compared Orgs records
by their award links rather than by name.

**How it was verified.** Ran `sync.py` twice back to back: first run
`931 matched on orgKeys, 87 new`, second `1018 matched, 0 new`. The three merged clusters
stayed merged (2 awards each) instead of collapsing back to one — the payload emits one
entry per `awardeeName`, so `upsert_orgs()` has to union entries that resolve to the same
record, and this is what proves it does. All remaining duplicate groups involve a record
with empty `orgKeys`, which the sync no longer touches.

**Watch for.** `orgKeys` is invisible identity — a record whose `orgKeys` is emptied goes
silently inert: no error, it just stops receiving updates forever. And when merging orgs by
hand, move the `orgKeys` lines onto the keeper before deleting the loser, or the sync will
recreate the loser on the next run.

---

## 2026-07-24 — `sync.py` silently wiped unmanaged fields on Orgs

**Commit:** `d090c32` (comment corrected in `d2831f1`)

**Symptom.** `fitScore`, `connectorValue` and `rhtpLane` on the Orgs table were always
empty, no matter what was written into them. It read like "nobody ever filled these in,"
and `SCHEMA.md` / `CLAUDE.md` both described them as undefined TODOs.

**Cause.** `upsert_orgs()` called `batch_upsert(..., replace=True)`. With `replace=True`,
Airtable replaces a matched record's **entire** field set with whatever is in the payload.
`sync.py`'s Orgs payload is only `orgName`, `state`, `entityType`, `awardCount`,
`linkedAwards`, `layer` — so **every other field on every Org was cleared on every sync
run**. Every other table already upserted with `replace=False` via `upsert_table()`, which
carries a comment explaining exactly this. Orgs was the lone inconsistency.

**Fix.** `replace=True` → `replace=False`. `sync.py`'s own fields are in the payload every
run regardless, so its behaviour is unchanged — it just stops clearing fields it doesn't own.

**Why it surfaced now.** The BD shortlisting workflow puts a human-owned `Target Status`
field on Orgs. Without this fix, the first sync after marking targets would have erased
them, silently, with no error and no obvious cause.

**How it was verified.** A plain `sync.py` run *cannot* prove this either way: all three
unmanaged fields are empty across all 820 Orgs records, so there is nothing to lose and
both settings produce an identical result. It was proven instead on a **throwaway record** —
write a value, run the same upsert path both ways: `replace=True` cleared it, `replace=False`
preserved it. The throwaway was deleted afterwards.

**Watch for.** Any field added to Orgs by hand or by another script is only safe because of
this one keyword. If it ever gets reverted, the data loss is silent and looks like "the
field was never populated."

---

## 2026-07-24 — RCJ 403 was an edge block, not a bad API key

**Commit:** `056987a`

**Symptom.** `sync.py` died with `403 Forbidden` on `/states`. This looks exactly like an
expired or revoked `RCJ_API_KEY`, and was initially misdiagnosed as one.

**Cause.** RCJ's edge (nginx) rejects the default `python-requests/x.y.z` User-Agent before
the request ever reaches the API. The key was valid the whole time.

**Tell the two apart by the response body:**

| Body | Meaning |
|---|---|
| `<html>…403 Forbidden…nginx…` | edge UA block — key is fine |
| `{"error":"Invalid or revoked API key."}` | actually a key problem |

Confirmed by holding the key constant and varying only the UA against `/states`:
`python-requests/2.32.3` → 403; `curl/8.7.1` → 200; `Mozilla/5.0` → 200;
`airotone-sync/1.0` → 200.

**Fix.** `RCJ_HEADERS` now sends an explicit `User-Agent: airotone-sync/1.0`.

**Watch for.** Any new script that calls RCJ must send a User-Agent too, or it will hit the
same wall. A check that bypasses the rule entirely (curl sends its own UA):

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $RCJ_API_KEY" \
  https://rhtp.amemobile.net/api/v1/states
```

---

## Process note

Do **not** write sentinel/test values into live records to manufacture a verification
signal. Use a dedicated throwaway record and delete it, or ask first. During the work above
a marker was briefly written to one live Org record (`Tillamook County Health Department`,
`connectorValue`) and then cleared; the base was afterwards confirmed clean — 820 Orgs, zero
records with any unmanaged field populated, no leftover test rows.
