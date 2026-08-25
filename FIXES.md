# Fixes log

Silent-failure bugs found and fixed. Logged here because none of these threw an error
where it mattered — they just quietly did the wrong thing, which is the dangerous kind
in a sync pipeline. Newest first.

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
