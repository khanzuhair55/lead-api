# BD lead shortlisting

How leads get surfaced from the base for review, how to tune what comes back, and the
one rule that keeps re-running it safe.

## The pipeline

```
BD Shortlisted        Shortlist Review          Target Status         Target view
  (code writes)   →   view, per table      →    (you set by hand)  →  (feeds downstream)
```

`shortlist_leads.py` scores every candidate and ticks `BD Shortlisted` on everything at or
above that table's `MIN_SCORE`. You work the `Shortlist Review` view and set
`Target Status`. That's it.

## The one rule

**Code owns `BD Shortlisted` and `BD Shortlist Notes`. You own `Target Status`.**

The script never writes `Target Status`, and never touches a record that has one set — any
value, including `Candidate`. A decided record is frozen: not re-scored, not re-flagged,
notes not rewritten.

This is what makes re-running safe. Without it, a rerun could silently un-target something
you'd committed to, or resurface something you'd already passed on.

**The freeze is about the shortlisting fields, not the whole record.** Other scripts may
write other fields on a decided record — contact enrichment fills `Email`/`Phone` on
`Target` records precisely because they're decided. What must never happen is a script
changing `Target Status`, or changing `BD Shortlisted`/`BD Shortlist Notes` on a record
you've ruled on. See the field-ownership rule in `CLAUDE.md`.

**`BD Lanes` (Orgs only) is the one shortlist field written on decided records too.** It
says which lane(s) an Org qualifies for (`RPM`, `Fire/EMS`, or both). It's a
classification, not a decision: it can't un-target or resurface anything, so it's kept
current everywhere. That is what lets the Salesforce push and an Airtable view filter fire
orgs that are already `Target`.

Records still undecided *are* recomputed every run, so `BD Shortlisted` can go **on or off**
as criteria change. The flag means "matches the criteria we currently have, and you haven't
decided on it yet" — not "was surfaced once."

## Running it

```bash
python scripts/shortlist_leads.py              # score, tick, write the report
python scripts/shortlist_leads.py --dry-run    # report only, no Airtable writes
```

The recurring loop — sync first so new awardees are in the base — now runs on its own:
`sync.py` nightly at 2am, `shortlist_leads.py` weekly at 3am Monday (an hour after that
night's sync), via `run_shortlist_weekly.sh` and its own crontab line. See the "BD lead
shortlisting" section of `README.md` for the exact cron entries.

The wrapper commits `data/leads-shortlist.md` to the `reports` branch when it changes
(never pushes; see `report_commit.py`), with the
per-table added/removed counts folded into the commit message — because "removed" is the
half of the previous paragraph's on-or-off behavior a human doesn't see happen when nobody's
watching a terminal. So `git log --oneline reports -- data/leads-shortlist.md` doubles as a weekly
audit trail: expect a new commit most Mondays even though nobody ran anything by hand, and
read the commit message before assuming a change to the file was a manual edit.

To run it by hand instead of waiting for the cron:

```bash
./run_shortlist_weekly.sh              # same as the cron: score, tick, commit if changed
python scripts/shortlist_leads.py              # score + tick, no commit
python scripts/shortlist_leads.py --dry-run    # report only, no Airtable writes, no commit
```

Every run prints a per-table delta, so a no-op run is visibly a no-op rather than a silent
write:

```
Orgs  : 464 shortlisted  (+0 new, -0 removed,  1 skipped — already decided)  [0 writes]
SORHS :  33 shortlisted  (+0 new, -0 removed, 18 skipped — already decided)  [0 writes]
SRHAS :  22 shortlisted  (+0 new, -0 removed, 17 skipped — already decided)  [0 writes]
```

The connector tables look short only because so much of them is already decided —
33 + 18 is all 51 state offices, 22 + 17 is all 39 associations.

It also regenerates `data/leads-shortlist.md` in full — committed to the `reports` branch, so `git log -p reports --` on it shows
exactly what a criteria change did.

## Tuning

Everything tunable lives in **`shortlist_criteria.py`**. `shortlist_leads.py` is the
mechanics and shouldn't need editing. Edit criteria, re-run, read the delta.

| Knob | What it does |
|---|---|
| `MIN_SCORE` | **The gate.** Score at or above which a candidate is ticked. Per table, plus `Orgs_fire` for the Fire/EMS lane. |
| `DESCRIPTION_KEYWORDS` | Regex → points against `Awards.programDescription`. The sharpest signal. |
| `RELEVANT_ACTIVITY` | `Awards.activityType` buckets that plausibly fund an RTM purchase. |
| `WEIGHTS` | Points for fit tier, respiratory/RM state tags, activity, award size. |
| `COUNTS` | Optional rank cap per table, on top of `MIN_SCORE`. All `None` — no cap. |
| `MIN_AWARD_AMOUNT` | Floor below which an award is a placeholder, not funding. |
| `EXCLUDE_NAME_PATTERNS` | Substring matches that drop non-organizations. Expect to grow. |
| `EXCLUDE_NAME_REGEXES` | Regexes for what a substring can't say. Today one: a name that *starts* with a number is a count of recipients ("87 rural Georgia hospitals"). |
| `MAX_PER_STATE` | Cap per state. Currently `None` — the list is meant to be inclusive. |

### Two lanes on Orgs: RPM and Fire/EMS (since 2026-11-17)

Orgs are scored twice, independently:

- **RPM**: everything else in this document. Respiratory, remote monitoring, chronic care,
  telehealth, plus the state abstract tags.
- **Fire/EMS**: fire departments, EMS agencies, paramedic and first-responder programs, and
  the workforce that trains them. Its own knobs, all prefixed `FIRE_` in
  `shortlist_criteria.py`, and its own gate, `MIN_SCORE["Orgs_fire"]` (30).

An undecided Org is shortlisted if **either** score clears its gate. Adding the lane changed
no RPM score and dropped nothing. On 2026-11-17 it put 206 Orgs in the lane, 113 of them
shortlisted only because of it. The report lists them in a "Fire / EMS lane" section, and
they're also in the buyer table so `digest.py` counts them.

| Knob | What it does |
|---|---|
| `FIRE_NAME_PATTERNS` | Org name → points; the highest match wins. **Any name containing "fire"** scores 40, so a fire department with a blank award description still clears the gate on its own. A named EMS agency (EMS, ambulance, paramedic, rescue squad, emergency services district, RETAC, MIH) scores 30. |
| `FIRE_NOISE_CONTEXT` | Phrases stripped from award text first: fire sprinkler/door/suppression/alarm, firewall, firearm, and Pennsylvania's "Initiative: EMS & Transportation" label on bus grants. |
| `FIRE_DESCRIPTION_KEYWORDS` | Award text → points, unioned per org: fire, EMS, paramedic, ambulance, community paramedicine/MIH, EMT, first responder, prehospital, treat-in-place, air medical, 911, trauma, stroke. |
| `FIRE_WORKFORCE_KEYWORDS` | workforce, training, certification, recruitment, simulation, EMS education, fire academy. **Counts only for an org that already has a fire/EMS signal.** On its own `workforce` hits ~500 nursing schools, AHECs and hospitals. |
| `FIRE_RELEVANT_ACTIVITY` / `FIRE_WEIGHTS` | +20 for an `EMS_DEVELOPMENT` award; +10 for a `WORKFORCE` award (signal required); award-size bonus (signal required). Both respect `MIN_AWARD_AMOUNT`. |

The state abstract tags are deliberately **not** part of the Fire/EMS lane: they measure RPM
fit. Matching is deliberately loose. If a real fire or EMS org is missing, widen
`FIRE_NAME_PATTERNS`. If a building project or a non-EMS program shows up, add to
`FIRE_NOISE_CONTEXT` or `EXCLUDE_NAME_PATTERNS`.

Quirks found while building it (2026-11-17):
- **North Carolina's county EMS roster appears twice.** Each county shows up as "X County
  EMS" and as "County of X, X County EMS". The names differ, so the duplicate guard doesn't
  fold them.
- **Some of those NC records are coded state `ND` upstream.** Fix the state in Airtable
  before pushing them anywhere.
- **Wyoming EMS awardee names are truncated sentences**, e.g. "Shoshoni Ambulance License
  #236 leads. FCAG, a Wyom". They're real EMS entities and are left in for review.
- **Pulsara** scores in the lane, but it's a vendor serving fire/EMS, not a fire org.

### Geography carries no weight

There is no state bonus. An org is judged on what its awards fund plus its state's RHT
abstract signals; where it is on the map doesn't score.

This replaced an 11-state rural COPD/asthma burden list worth +40 — the largest single
weight in the model. It was distorting the list: only 69 of 880 orgs were in those states,
six of the eleven had no awardees upstream at all (their abstracts said *"Subrecipients: To
be determined"*), and the states carrying most of the base (OR 235 orgs, GA 102, TX 71,
PA 66) were pushed down regardless of fit. Dropping it surfaced orgs geography had been
burying — Utah Education and Telehealth Network, Michigan Health Information Network,
Oklahoma State Department of Health.

The list is preserved as a commented `LEGACY_BURDEN_STATES` block at the top of
`shortlist_criteria.py` if it ever needs restoring.

### The gate, not a rank cap

Nothing is truncated by rank — `COUNTS` is `None` on all three tables, so nothing good gets
dropped for placing 76th. `MIN_SCORE` is what decides who gets ticked.

**The three tables score on different scales and are not comparable.** Orgs reaches 102
because it stacks award text, activity and amount signal; SORHS tops out at 65 and SRHAS at
75, since neither has any award to score. A gate of 30 on the connector tables would drop 29
of 51 SORHS and 21 of 39 SRHAS, which is why they sit at `0` — every connector is reachable
and worth surfacing.

Orgs distribution as of 2026-08-03 (median 35.4, p90 57.5, max 102.5):

| `MIN_SCORE["Orgs"]` | orgs ticked |
|---|---|
| `0` | 874 |
| `10` | 675 |
| `25` | 548 |
| **`30` (current)** | **467**, across 30 of the 36 states present |
| `40` | 295 |
| `50` | 105 |

### Two levels of signal

- **State level** — the Phase A abstract tags (`abstractFitTier`, `mentionsRespiratory`,
  `mentionsRemoteMonitoring`). What a state *wrote in its plan*.
- **Award level** — `DESCRIPTION_KEYWORDS` against `programDescription`. What this awardee
  was *actually funded for*. Sharper, and weighted accordingly.

Award-level matching is a union across each org's awards, so a pattern counts once however
many awards it appears in — an org with 30 awards isn't inflated. Patterns *do* stack with
each other, though: an award saying both "telehealth" and "telemedicine" scores both, which
is why values within a family are kept deliberately low. Short tokens (`rtm`, `rpm`, `copd`)
are word-bounded; bare `rtm` as a substring matched 19 awards, nearly all noise.

Award text is what surfaced the four Nevada pulmonary and critical-care programs. No state
tag or activityType bucket would ever have found those, and they're about as close to a
direct respiratory fit as this data gets.

**Tune against the measured hit counts, not intuition.** Every pattern in
`DESCRIPTION_KEYWORDS` carries the number of orgs it currently hits, and the numbers are
surprising in both directions:

- `\bcopd\b` and `\basthma\b` match **zero** awards. They were the two highest-weighted
  patterns for months and never once fired. They're kept as future-proofing — a pattern
  hitting 0 costs nothing, and each sync can bring new awards in — but don't mistake a big
  weight for a working one.
- Descriptions are short free prose (median 122 chars), so long clinical phrases mostly
  miss and single words carry the load. `telehealth` (25 orgs) and `chronic` (46) are the
  strongest live signals.
- The reverse trap is boilerplate. `workforce` hits 92 orgs, `value-based` 87,
  `transformation` 80, `infrastructure` 76, `behavioral health` 75. These read like signal
  but describe the *funding program*, not the buyer — adding them hands nearly everyone the
  same points and flattens the ranking. `shortlist_criteria.py` lists them under a "not
  keywords" block so nobody re-adds them. Same test before adding anything: if a pattern
  hits a large fraction of the 874 orgs, leave it out.

## Data quirks worth knowing

- **Orgs has no contact details.** It's derived from `Awards.awardeeName`. Finding a named
  human is a manual follow-up. `SORHS` is the opposite — all 51 rows have `Email` and
  `Phone`, so connectors are immediately actionable. (Orgs gained empty `Email`/`Phone`/
  `Website` columns in the 2026-08-04 rename, but nothing populates them.)
- **Orgs contains non-organizations.** Program line-items, evaluation contracts, TBD vendors,
  even a *presentation*, all become "orgs" because they appear as awardee names. Add to
  `EXCLUDE_NAME_PATTERNS` as you spot them; new ones surface whenever criteria loosen.
  **This list is load-bearing now.** With no rank cap, junk names are no longer quietly
  out-ranked off the bottom — they get ticked. Widening the criteria immediately surfaced
  "IT Technician At Your Service" at rank 2 and several Oregon aggregates ("35 Rural
  Hospitals in Oregon"); those patterns are in the list, and more will turn up.
  Test a new pattern against **every** org name, not just the shortlist: a substring
  like "program" would also catch real buyers. Each pattern's hit count is noted beside it.
  An excluded name is still passed to the flag sync as a never-selected candidate, so a
  record ticked before its pattern existed gets un-ticked. Until 2026-10-19 excluded names
  were dropped before the flag sync, so they vanished from the report but stayed ticked in
  Airtable (`FIXES.md`).
- **The same org appears under several spellings.** RCJ writes one awardee as "Inc." and
  "Inc", "–" and "-", curly and straight apostrophes, or in capitals, and the sync makes an
  Org per exact spelling. `mark_duplicates()` shortlists one record per name-and-state
  group (case and punctuation ignored); if any record in the group already has a
  `Target Status`, none of its twins are shortlisted. The suppressed records are listed
  at the end of `data/leads-shortlist.md`. Merging them is still the real fix.
- **State formats differ.** Orgs and SORHS store 2-letter codes (`OR`); SRHAS
  `States Covered` stores full names (`New Mexico`). The States table is the only place both
  live, so it's the join key for everything. Any new script touching these tables needs the
  same mapping. SORHS held full names until the 2026-08-04 rename of `State` → `state`
  switched it to codes — which is why `score_sorhs()` joins on `states_by_code` and
  `score_srhas()` still joins on `states_by_name`.
- **That conversion mis-coded two SORHS rows** — Alaska came out as `AL` and Virginia as
  `VI`. Found and fixed in the UI on 2026-08-06, before any run wrote the bad scores. The
  lesson generalises: after a bulk edit here, audit that every `state` is a valid USPS code
  that resolves against `States` *and* matches its org name. A code can be perfectly valid
  and still be the wrong state — `AL` looked fine and joined Alabama's abstract signal.
- **Placeholder awards.** Several sit at exactly $1. `MIN_AWARD_AMOUNT` stops them earning
  the relevance bonus.
- **Stale records inflate the pool.** `sync.py` never deletes, so awards and orgs RCJ has
  stopped returning stay in the base. As of 2026-07-24 that's 114 extra Awards and 41 extra
  Orgs, and it grows each sync. Some shortlisted orgs may therefore be scored on awards that
  no longer exist upstream. Unresolved — see "Known open items" in `CLAUDE.md`.
- **`SORH Contacts` is intentionally not used here.** SORHS has the org email and phone;
  SORH Contacts has the named person and title but no contact details. When you need a
  human's name, look it up directly in the UI — it isn't worth a scripted join.

## The manual bits

The Airtable API cannot create views, so these are made by hand, per table on **Orgs**,
**SORHS**, **SRHAS**:

- **`Shortlist Review`** — `BD Shortlisted` is checked **AND** `Target Status` is empty. The
  second clause makes the queue self-emptying: decided records drop out on their own.
- **`Target`** — `Target Status = Target`.

`BD Shortlisted` (checkbox) and `Target Status` (single select: `Candidate` / `Target` /
`Passed`) are also created by hand. The script refuses to run if either is missing rather
than creating them, since their names and options are yours to define. `BD Shortlist Notes`
is code-owned and created automatically.

**When you pass on something, untick `BD Shortlisted` too.** Not required — `Shortlist
Review` hides it either way — but it keeps the raw ticked count honest. Because the record is
frozen the moment `Target Status` is set, whatever state you leave the tick in is where it
stays; the script won't put it back.

Clearing a `Target Status` back to empty makes a record fair game again — the next run will
re-score it and re-tick it if it places. That's usually what you want: clearing the status
means you haven't decided after all.

## Verifying a change

Same standard as the `sync.py` upsert fix — run it twice back to back and confirm nothing
moved that shouldn't have:

1. Snapshot `Target Status`, `BD Shortlisted` and `BD Shortlist Notes` across all records.
2. Run `shortlist_leads.py` twice.
3. Assert: **no `Target Status` value changed anywhere**; no record with a `Target Status`
   was touched at all; the second run reports 0 new, 0 removed, 0 writes.

Last verified 2026-08-03 across all 970 records, after the geography/keyword criteria
change: all three checks pass. That run changed 491 records — exactly the 442 + 27 + 22
writes it reported, and none of the 37 records carrying a `Target Status`.

One gotcha when doing this: a UI edit made between snapshot and run looks identical to a
script write. If a check fails, diff the actual fields before concluding the code did it —
the first run of this test "failed" on a record that had been unticked by hand in the UI,
which was the freeze guarantee working, not breaking.
