# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-09 07:02 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13392 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2145 (+17%) |
| WARN | row counts | Events: 328 → 361 (+10%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.33% empty (+8.7pp) — 436 of 2145 rows |
| OK | stale drift | Awards: 614 of 2145 rows (28.62%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 138 of 1341 rows (10.29%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2145 |
| Events | 361 |
| Facilities | 9804 |
| Opportunities | 378 |
| Orgs | 1341 |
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
| Awards | 2145 | 1531 | 614 | 28.62% |
| Orgs | 1341 | 1203 | 138 | 10.29% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 436 | 2145 | 20.33% |
| `Awards.federalAmount` | 0 | 2145 | 0.0% |
| `Awards.fiscalYear` | 0 | 2145 | 0.0% |
| `Awards.programDescription` | 149 | 2145 | 6.95% |
| `Awards.state` | 0 | 2145 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
