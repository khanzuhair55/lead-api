# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-15 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17918 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 5336 (+190%) |
| WARN | row counts | Events: 328 → 493 (+50%) |
| WARN | row counts | Opportunities: 369 → 449 (+22%) |
| WARN | row counts | Orgs: 1271 → 2676 (+111%) |
| WARN | null rates | Awards.activityType: 11.62% → 32.48% empty (+20.9pp) — 1733 of 5336 rows |
| OK | stale drift | Awards: 2971 of 5336 rows (55.68%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 825 of 2676 rows (30.83%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 5336 |
| Events | 493 |
| Facilities | 9804 |
| Opportunities | 449 |
| Orgs | 2676 |
| SORH Contacts | 416 |
| SORHS | 51 |
| SRHAS | 39 |
| States | 51 |
| rhtp spotlight 50 | 50 |

## Stale records

Rows in the base that the last sync did not write to. `sync.py` only
upserts, so anything RCJ stops returning stays. Not an error — see
`prune_awards.py`, and prune only on positive supersession.

| table | in base | touched by sync | stale | rate |
| --- | --- | --- | --- | --- |
| Awards | 5336 | 2365 | 2971 | 55.68% |
| Orgs | 2676 | 1851 | 825 | 30.83% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1733 | 5336 | 32.48% |
| `Awards.federalAmount` | 0 | 5336 | 0.0% |
| `Awards.fiscalYear` | 0 | 5336 | 0.0% |
| `Awards.programDescription` | 312 | 5336 | 5.85% |
| `Awards.state` | 0 | 5336 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
