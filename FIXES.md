# Fixes log

Silent-failure bugs found and fixed. Logged here because neither of these threw an
error — they just quietly did the wrong thing, which is the dangerous kind in a sync
pipeline. Newest first.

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
