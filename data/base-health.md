# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-09 22:36 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13566 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2249 (+22%) |
| WARN | row counts | Events: 328 → 361 (+10%) |
| WARN | row counts | Orgs: 1271 → 1411 (+11%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.63% empty (+9.0pp) — 464 of 2249 rows |
| OK | stale drift | Awards: 616 of 2249 rows (27.39%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 135 of 1411 rows (9.57%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2249 |
| Events | 361 |
| Facilities | 9804 |
| Opportunities | 383 |
| Orgs | 1411 |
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
| Awards | 2249 | 1633 | 616 | 27.39% |
| Orgs | 1411 | 1276 | 135 | 9.57% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 464 | 2249 | 20.63% |
| `Awards.federalAmount` | 0 | 2249 | 0.0% |
| `Awards.fiscalYear` | 0 | 2249 | 0.0% |
| `Awards.programDescription` | 177 | 2249 | 7.87% |
| `Awards.state` | 0 | 2249 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
