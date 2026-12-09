# Fixes log

Silent-failure bugs found and fixed. Logged here because none of these threw an error
where it mattered — they just quietly did the wrong thing, which is the dangerous kind
in a sync pipeline. Newest first.

---

## 2026-12-09 — refunds lost once Firecrawl's daily refund limit was hit

**Commit:** this one.

**Symptom.** On 2026-12-01, after about 120 refunds, every later rating returned
`creditsRefunded: 0`: research refunded 0 of 35 calls, and email checks 15 of 51. Nothing
failed or warned.

**Cause.** Once `dailyCapReached` came back, `firecrawl_api.py` stopped rating, which was
correct, since a rating sent during the limit earns nothing. But it kept no record of the
jobs it hadn't rated, so they could never be rated later.

**Fix.** After the limit, ratings go into `data/exports/firecrawl-feedback-queue.json`
(git-ignored, as it holds feedback tokens). `firecrawl_feedback_flush.py` sends them the
next day, stops at the limit again, and drops what Firecrawl rejects as too old.
`run_fire_enrichment.py` flushes before every paid run. `test_firecrawl_guards.py`
simulates a capped day and the flush. The 2026-12-01 jobs can't be recovered: their IDs
were never kept.

---

## 2026-12-01 — fire-lead research spent ~1,200 Firecrawl credits on PDFs while counting 57

**Commit:** this one.

**Symptom.** `research_fire_leads.py` finished with "57 credits by our count ... cap 250".
The free credit-usage check printed by the same run read `Balance 5999 -> 4732: 1267
credits net of refunds`. The cap never triggered because the counter never saw the spend.

**Cause.** When the free fetch failed, the fallback mapped a department's site and scraped
the top results. Some of those, and some search hits, were long PDFs:
- Brevard County's fire assessment report, scraped twice
- Bonita Springs' 2021–22 budget and its budget-hearing minutes
- probably Cape Coral and Hialeah documents too

Firecrawl bills **1 credit per PDF page**. The client added a fixed 1 credit per scrape,
whatever the response said it cost. The v2 docs state per-page PDF billing and the
`parsers: [{"type": "pdf", "maxPages": N}]` cap. The plan named that cap, but the code
never set it. Feedback refunds don't cover PDF pages.

**Fix** (`scripts/oneoff/firecrawl_api.py`). Four independent guards:
1. `scrape()` refuses document URLs before any call. That covers `.pdf` and Office files,
   `/DocumentCenter/`, `/docs/default-source/` and `/files/<hash>/`. `pick_pages()` in the
   research script also drops them from map's list.
2. Every scrape sends `parsers: [{"type": "pdf", "maxPages": 2}]`, in case a PDF arrives
   without a telltale URL.
3. `_bill()` counts the response's own `creditsUsed`. Any single call over `MAX_PER_CALL`
   (5) raises `OutOfCredits` and stops the run, with progress saved.
4. `guard()` reads the real balance after every lead (that endpoint is free) and stops when
   the balance has fallen by more than the cap since the run started.

**Also fixed in the same pass:**
- Two runs started 5 minutes apart and overlapped. Both researched the same 13 leads, and
  each overwrote the other's JSON. There is now an OS file lock,
  `data/exports/.fire-enrichment.lock`, held by `run_fire_enrichment.py` for the whole
  chain. Saves now merge into the file on disk rather than replacing it.
- `requests`' read timeout applies per chunk, so a slow server held one free fetch for
  minutes. Free fetches now have a hard 25-second, 3 MB limit per page.

**Lesson.** Measure spend from the provider's own numbers, not a price table. The free
balance check was printed at the end of the run; it should have been the thing enforcing
the cap.

---

## 2026-10-19 — excluded names stayed ticked in Airtable; decided orgs came back as their twins

**Commit:** this one.

**Symptom.** Two ways the shortlist said one thing while Airtable said another.

1. A name matched by `EXCLUDE_NAME_PATTERNS` vanished from `data/leads-shortlist.md`
   but kept `BD Shortlisted` ticked in Airtable, if it had been ticked before its
   pattern was added. Found because the first dry run with new patterns shrank the
   report by 40 rows but planned only 11 writes. With the fix it plans 42: the 40, plus
   2 records earlier patterns had already hidden from the report and left ticked.
2. Falls Community Hospital and Mid Coast Medical Center are `Target`, yet each sat on
   the shortlist as a new lead under a second spelling ("And" vs "and", "-" vs "–").
   Nemours and UETN are `Target` on one record and `Passed` on the other.

**Cause.** 1: `score_orgs()` dropped excluded names with `continue`, before
`apply_table()`, which is the only place a flag gets cleared, ever saw them. Removing a
record from the candidate list is not the same as un-shortlisting it. 2: RCJ spells one
awardee several ways and the sync makes one Org per exact spelling. The decided-record
freeze protects a *record*, and the twin is a different record with no `Target Status`,
so it was scored and ticked as fresh.

**Fix.** Excluded names now stay in the candidate list as never-selected entries, so
the flag sync clears them. New `mark_duplicates()` groups Orgs by name (case,
punctuation and spacing ignored) and state; one record per group can be shortlisted,
and none at all if any record in the group is decided. Suppressed twins are listed at
the end of the report.

**Not fixed.** The sync still creates the duplicates (27 groups on 2026-10-19). Merging
them, or normalising the key the sync matches on, is the real fix.

**Verified.** Dry run against the live base: 19 twins suppressed, Falls and Mid Coast
among them; 1350 → 1310 on the report with 42 planned writes, which reconciles; the 40
removed names were read one by one and none is a real buyer.

---

## 2026-10-13 — pyairtable silently ignored our timeout; the nightly sync hung for 8.5h

**Commit:** this one.

**Symptom.** No sync on 2026-10-13, and nothing in `sync.log` for the day, not even
the run's header. It looked like cron never fired. `sync_state.json` was still from
10-12, and no base-health report was committed. In fact cron had started `sync.py` at
02:00 and it was still running at 10:20: 0% CPU, one open socket to `api.airtable.com`,
blocked in an SSL read. Interrupting it with SIGINT made Python flush its buffered
output, which showed where it froze: `[2/5] Pulling Awards`, inside
`upsert_table()` → `batch_upsert`, waiting for the status line of an HTTP response
that never came. States had already been upserted, and a few Awards batches had landed
(Awards 5227 → 5234) before the stall.

**Cause.** Three things, and the first is the bug.

1. **The timeout was a no-op.** The 2026-09-01 fix below passed `timeout=(10, 30)` to
   `pyairtable.Api`. pyairtable 3.4.0 accepts that argument, stores it on
   `self.timeout`, and never uses it: `Api.request()` calls `self.session.request()`
   without passing a timeout. So every Airtable call in every script has had no
   timeout at all, and a connection Airtable accepted but never answered blocked the
   process forever. This is exactly the hang the 09-01 entry predicted. Its fix was
   verified on the `requests` helper, never on the pyairtable path, so nothing caught
   that the second half did nothing.
2. **Nothing bounded the run.** A per-request timeout was the only defence. When it
   failed, nothing else would have stopped the run before the next night's cron
   started a second copy on top of it.
3. **The log hid it.** Cron redirects stdout to a file, so Python block-buffers it.
   A hung run therefore leaves nothing in `sync.log`, which reads exactly like "cron
   never ran" and sends you looking in the wrong place (sleep, crontab, cron daemon).

**Fix.** One per cause.

1. New `airtable_client.make_api()`: builds the `Api`, then wraps `api.session.request`
   so every call gets the timeout (`setdefault`, so a caller can still override). It
   wraps rather than mounting a new adapter because pyairtable's session already mounts
   a retrying adapter (total=5, retries read errors), and replacing it would silently
   drop the retries. Every script that builds an Airtable client now uses it: `sync.py`,
   `fill_full_state.py`, `check_base_health.py`, `derive_sorhs_names.py`,
   `shortlist_leads.py`, `sf_lead_sync.py`, `prune_awards.py`, `merge_orgs.py`,
   `backfill_org_keys.py`. `shortlist_leads.py` also had two bare `requests` calls to
   the meta API with no timeout, on the weekly cron path; both now pass `timeout=30`.
2. New `run_guard.guard_run()`, called first thing in `sync.py` and
   `shortlist_leads.py`: a 30-minute SIGALRM cap (a normal sync plus health check
   takes about 4 minutes). It raises `RunTimeLimitExceeded`, a `BaseException`, so the
   `except Exception` handlers around the post-sync steps cannot swallow it. A hang now
   ends as a traceback in the log and exit 1.
3. The same call switches stdout/stderr to line buffering, so the log always shows the
   last step reached, even if the process is killed.

Not changed: the one-off setup, seed and enrich scripts (`setup_airtable.py`,
`seed_facilities.py`, `enrich_states_*.py`, `sf_auth_test.py`) still build clients the
old way and have bare `requests` calls without timeouts. They're run by hand, so a hang
there is visible. Switch them to `make_api` if they're ever automated.

**Verified.** Against a local server that accepts connections and never responds,
not the live base:
- bare `pyairtable.Api(timeout=(1, 1))` hangs until killed, which reproduces the bug;
- `make_api(timeout=(1, 1))` raises `ReadTimeout` in 1.0s;
- `make_api` with default retries retries and then raises after about 9s, so retries
  survive the wrapper;
- `guard_run(3)` around a bare, truly blocking `Api` call, with output redirected to a
  file as cron does, wrapped in `except Exception`: exit 1 after 3s, the line printed
  before the hang is in the file, the abort is not swallowed, and the traceback ends at
  the same `_read_status` frame as the real hang.

All touched modules import cleanly, and `prune_awards.py` (dry run, read-only) works
against the live base through `make_api`. The sync was then re-run by hand with the
fix: exit 0, fresh `sync_state.json` (2370 awards, 1854 orgs), and the base-health
report committed by the sync itself. That run took 10.4 minutes, against about 4
normally, with no timeouts or retries logged. Airtable was slow that day, not stalled,
which fits the morning's hang. 10.4 minutes is still well inside the 30-minute cap, but
if slow days become normal, raise `MAX_RUNTIME_S` rather than let it trip on healthy
runs.

**Watch for.** If you upgrade pyairtable, check whether it now honours `timeout`
itself; the wrapper's `setdefault` is harmless either way. And verify a fix on the code
path that actually failed, not on a neighbouring one.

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
`python scripts/fill_full_state.py --dry-run`: on a healthy base it writes 0 and reports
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

> **This half of the fix never worked — see 2026-10-13.** pyairtable 3.4.0 stores the
> `timeout` and never sends it. The hang predicted below happened on 2026-10-13, word
> for word. The verification below exercised the `requests` helper only, never the
> pyairtable write path.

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
