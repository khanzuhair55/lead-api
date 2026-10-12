# RCJ drift review — base health WARNs, 2026-09-19 → 2026-10-12

Why `data/base-health.md` has been WARN every night since 2026-09-06, and what is
underneath it. Read-only investigation: no code changed, no Airtable records written,
baseline not refreshed.

**Caveat on every number below:** each comes from a single RCJ pull at the time.
RCJ's dataset swings by hundreds of awards from day to day (and within a day), so
treat per-state RCJ counts as a snapshot, not truth. See the stale-drift item in
`CLAUDE.md`.

## Summary

- The WARNs are the checker working as designed. The baseline is from 2026-09-01 and
  the base has grown a lot since then. No ERRORs at any point.
- Part of the growth is real new intake (SC, FL and MS rosters in late September).
- Most of it is **superseded duplicates**: `sync.py` only upserts, so when RCJ issues
  new ids for existing awards, the base keeps both copies. Alaska is the worst case.
- `prune_awards.py` cannot clean most of it, because RCJ has reissued many awards
  more than once ("N dead vs 1 live"), and the tool requires balanced counts.
- **Duplicate awards do not change the shortlist ranking.** `score_orgs()` takes the
  max `federalAmount` (`shortlist_leads.py:216`); `relevant_activity` is a boolean and
  keywords are a union. Duplicates bloat the table and push up the `activityType`
  null rate. That is the extent of it.

## Trend

| date | Awards in base | stale awards | empty `activityType` | Orgs |
|---|---|---|---|---|
| 2026-09-01 (baseline) | 1841 | — | 214 | 1271 |
| 2026-09-19 | 3205 | 947 (30%) | 477 | 2062 |
| 2026-09-23 | 3487 | 963 (28%) | 722 | 2098 |
| 2026-10-06 | 4468 | 1718 (38%) | 1424 | 2438 |
| 2026-10-12 | 5227 | 2875 (55%) | 1733 | 2600 |

## 2026-10-12 — "Awards and Orgs decreased"

The base did **not** shrink. Live counts (Awards 5227, Orgs 2600) matched the morning
report, and both went up every day that week.

What dropped is RCJ's payload, the "rows synced" line in `sync.log`:

| sync | Awards | Orgs |
|---|---|---|
| 10-10 | −249 | −150 |
| 10-11 | +374 | +256 |
| 10-12 | −583 (2935 → 2352) | −422 |

A re-pull at midday returned 2360, so the drop held for the day.

RCJ per state, 10-06 → 10-12: AL 186 → 19, MS 173 → 10, GA 120 → 38, OR 397 → 263.
Rising: OK 86 → 144, MI 18 → 73 (MI was the one that collapsed the week before).

Effect: the dropped awards stay in the base and become stale (2017 → 2875). The
weekly shortlist ran at 03:00, after the sync, and reads the base, so those orgs were
not dropped from it (Orgs +84 / −0).

This is the case for pruning only on positive supersession: deleting on absence that
day would have removed ~400 AL/MS/GA/OR awards that RCJ may return the next day.

## 2026-10-06

- Base vs RCJ per state: **AK 1182 vs 257 (926 orphans)**, DE 254 vs 14, MI 240 vs 18,
  IN 239 vs 218, CO 114 vs 96, KS 112 vs 95, OK 103 vs 86.
- RCJ reissues AK ids repeatedly; each event (e.g. 09-28, 10-05) adds ~250 new rows
  and the old ones stay.
- 1143 of the 1424 empty-`activityType` rows are AK, mostly superseded copies.
  The upstream rate is 515 of 2763 (18.6%), so the null-rate WARN would still fire
  on RCJ data alone (+7pp over baseline), but most of the base's 31.9% is our
  duplicates.
- Of 1723 orphaned awards: 1101 have a live RCJ award with the same
  (awardeeName, federalAmount), 871 of them with a matching description title.
  622 have no live counterpart.
- The 10-01 nightly sync aborted on an id RCJ sent twice in one payload; fixed in
  `954df9f` (see `FIXES.md`).

## 2026-09-23

- A fifth WARN appeared: `Awards.activityType` null rate. Nearly all AK (646 of 673 AK
  awards empty); confirmed upstream (244 of 250 live AK rows empty in RCJ itself).
- DE was ~95% stale (205 in base, 11 in RCJ), not just AK.
- Weekly shortlist 09-21: 577 → 845, +270 new / −2 dropped. New by state: SC 130,
  FL 53, MS 31, AK 16, TX 14, KS 14. New rosters, 0–1% empty `activityType`, so the
  20-point `relevant_activity` gap only affects the AK entries.

## 2026-09-19 — why the prune tool can't keep up

`python prune_awards.py --generate --states ALL` (plan written outside the repo):

- 70 records cleanly superseded (balanced counts): AK 27, KS 15, MI 9, PA 5, WV 4,
  SC 4, MO 2, OK 2, NH 1, HI 1. 47 of 70 titles match.
- **217 groups skipped as unbalanced, 573 dead vs 225 live.** 186 are "2 dead vs 1
  live", 14 are "3 dead vs 1 live": RCJ reissued the same award twice or more.
  A few (e.g. `TidalHealth – Selbyville Middle School`, $1, 27 dead) are the known $1
  placeholder awards, not supersession.
- Orgs: of the stale Orgs, only ~16 were name variants of a live org (curly vs straight
  apostrophe, `Mach Investments LLC` vs `… , Smyrna`, a `(USNH)` suffix). The rest
  have no live match.

## Recommended next step (not done)

1. Extend `prune_awards.py::superseded()` to accept "N dead vs 1 live" when every dead
   row's `title_of(programDescription)` matches the live one. Title agreement replaces
   count balance as the guard; unequal titles still skip, which keeps the OHCA-style
   same-amount pairs and the Girdwood / Arctic Slope multi-project pairs safe.
2. `--generate`, review the plan by hand, `--apply` only on explicit approval.
   Deletion is irreversible; the backup file is the only way back.
3. `python check_base_health.py --update-baseline` once the base is clean, and commit.
4. Optionally merge the ~16 Org name-variant pairs with `merge_orgs.py`.
