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

`python scripts/prune_awards.py --generate --states ALL` (plan written outside the repo):

- 70 records cleanly superseded (balanced counts): AK 27, KS 15, MI 9, PA 5, WV 4,
  SC 4, MO 2, OK 2, NH 1, HI 1. 47 of 70 titles match.
- **217 groups skipped as unbalanced, 573 dead vs 225 live.** 186 are "2 dead vs 1
  live", 14 are "3 dead vs 1 live": RCJ reissued the same award twice or more.
  A few (e.g. `TidalHealth – Selbyville Middle School`, $1, 27 dead) are the known $1
  placeholder awards, not supersession.
- Orgs: of the stale Orgs, only ~16 were name variants of a live org (curly vs straight
  apostrophe, `Mach Investments LLC` vs `… , Smyrna`, a `(USNH)` suffix). The rest
  have no live match.

## What was done (2026-10-19)

The recommendation above was carried out, in a stricter form than proposed:

1. **Prune rule.** Instead of matching on description *titles*, `prune_awards.py` got a
   new default `--rule exact`. By October RCJ was reissuing ids with the text unchanged,
   so it could require the **full** description, state and fiscal year to match the one
   live award with the same name and amount. The OHCA, Girdwood, Arctic Slope and
   Southern Inyo cases are excluded by construction, so no `--states` restriction is
   needed.
2. **Applied.** 1195 records deleted (AK 979, MS 160, SD 40, KS 15, OK 1), folding onto
   438 live awards; Awards 5654 → 4459. Plan: `data/audit/award-prune-plan-2026-10-19.json`.
   Backup, the only way back: `data/audit/award-prune-backup-20261019-101401.json`.
3. **Baseline re-recorded** from a full sync straight after, with stale counts for the
   first time (Awards 1814 / 40.7%, Orgs 725). Base health went from WARN to OK.
4. **Kept from recurring.** The nightly health check now flags any stale award that is an
   exact copy of a live one (a WARN means RCJ reissued ids again). The sync stamps
   `Awards.lastSeenInRCJ`, so the remaining stale awards can be told apart by how long
   they've been gone. That is the evidence a future "gone 30+ days" rule would need.
5. **Not done.** The Org name variants turned out to be 27 groups, not ~16. The
   shortlist's duplicate guard keeps them from being double-listed, but they are not
   merged.
