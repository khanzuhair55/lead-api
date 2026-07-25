# BD lead shortlisting

How leads get surfaced from the base for review, how to tune what comes back, and the
one rule that keeps re-running it safe.

## The pipeline

```
BD Shortlisted        Shortlist Review          Target Status         Target view
  (code writes)   →   view, per table      →    (you set by hand)  →  (feeds downstream)
```

`shortlist_leads.py` scores every candidate and ticks `BD Shortlisted` on the top N per
table. You work the `Shortlist Review` view and set `Target Status`. That's it.

## The one rule

**Code owns `BD Shortlisted` and `BD Shortlist Notes`. You own `Target Status`.**

The script never writes `Target Status`, and never touches a record that has one set — any
value, including `Candidate`. A decided record is frozen: not re-scored, not re-flagged,
notes not rewritten.

This is what makes re-running safe. Without it, a rerun could silently un-target something
you'd committed to, or resurface something you'd already passed on.

Records still undecided *are* recomputed every run, so `BD Shortlisted` can go **on or off**
as criteria change. The flag means "matches the criteria we currently have, and you haven't
decided on it yet" — not "was surfaced once."

## Running it

```bash
python shortlist_leads.py              # score, tick, write the report
python shortlist_leads.py --dry-run    # report only, no Airtable writes
```

The recurring loop — sync first so new awardees are in the base:

```bash
python sync.py && python shortlist_leads.py
```

Every run prints a per-table delta, so a no-op run is visibly a no-op rather than a silent
write:

```
Orgs  :  75 shortlisted  (+4 new, -2 removed, 11 skipped — already decided)  [6 writes]
SORHS :  20 shortlisted  (+0 new, -0 removed,  0 skipped — already decided)  [0 writes]
SRHAS :  12 shortlisted  (+0 new, -0 removed,  0 skipped — already decided)  [0 writes]
```

It also regenerates `data/leads-shortlist.md` in full — committed, so `git diff` on it shows
exactly what a criteria change did.

## Tuning

Everything tunable lives in **`shortlist_criteria.py`**. `shortlist_leads.py` is the
mechanics and shouldn't need editing. Edit criteria, re-run, read the delta.

| Knob | What it does |
|---|---|
| `TARGET_STATES` | Rural COPD/asthma burden states. Scores high, doesn't filter. |
| `DESCRIPTION_KEYWORDS` | Regex → points against `Awards.programDescription`. The sharpest signal. |
| `RELEVANT_ACTIVITY` | `Awards.activityType` buckets that plausibly fund an RTM purchase. |
| `WEIGHTS` | Points for burden state, fit tier, respiratory/RM state tags, award size. |
| `COUNTS` | How many per table. Sized for sifting — better to reject than never see. |
| `MIN_AWARD_AMOUNT` | Floor below which an award is a placeholder, not funding. |
| `EXCLUDE_NAME_PATTERNS` | Substring matches that drop non-organizations. Expect to grow. |
| `MAX_PER_STATE` | Cap per state. Currently `None` — the list is meant to be inclusive. |

### Scoring is deliberate, not a filter

A hard filter on `TARGET_STATES` plus a relevant award type yields **9 orgs**, because six of
the eleven burden states have no awardees in the base at all — their RHT abstracts said
*"Subrecipients: To be determined."* That's an upstream data gap, not a criteria problem.

Scoring keeps burden states at the top without letting that gap produce an empty queue. A
West Virginia org scores 40 (burden) + 20 (High tier) + 25 (respiratory) + 15 (remote
monitoring) = 100 before any award signal, so WV and OH lead the list on their own, while a
strong non-burden org can still earn a slot.

### Two levels of signal

- **State level** — the Phase A abstract tags (`abstractFitTier`, `mentionsRespiratory`,
  `mentionsRemoteMonitoring`). What a state *wrote in its plan*.
- **Award level** — `DESCRIPTION_KEYWORDS` against `programDescription`. What this awardee
  was *actually funded for*. Sharper, and weighted accordingly.

Award-level matching is a union across each org's awards, so a pattern counts once however
many awards it appears in — an org with 30 awards isn't inflated. Short tokens (`rtm`, `rpm`,
`copd`) are word-bounded; bare `rtm` as a substring matched 19 awards, nearly all noise.

Award text is what surfaced the four Nevada pulmonary and critical-care programs. No state
tag or activityType bucket would ever have found those, and they're about as close to a
direct respiratory fit as this data gets.

## Data quirks worth knowing

- **Orgs has no contact details.** It's derived from `Awards.awardeeName`. Finding a named
  human is a manual follow-up. `SORHS` is the opposite — all 50 rows have `Primary Email` and
  `Phone`, so connectors are immediately actionable.
- **Orgs contains non-organizations.** Program line-items, evaluation contracts, TBD vendors,
  even a *presentation*, all become "orgs" because they appear as awardee names. Add to
  `EXCLUDE_NAME_PATTERNS` as you spot them; new ones surface whenever criteria loosen.
- **State formats differ.** Orgs stores 2-letter codes (`OR`); SORHS `State` and SRHAS
  `States Covered` store full names (`New Mexico`). The States table is the only place both
  live, so it's the join key for everything. Any new script touching these tables needs the
  same mapping.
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

Last verified across all 909 records: all three checks pass.

One gotcha when doing this: a UI edit made between snapshot and run looks identical to a
script write. If a check fails, diff the actual fields before concluding the code did it —
the first run of this test "failed" on a record that had been unticked by hand in the UI,
which was the freeze guarantee working, not breaking.
