# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-17 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 14701 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2951 (+60%) |
| WARN | row counts | Events: 328 → 397 (+21%) |
| WARN | row counts | Opportunities: 369 → 407 (+10%) |
| WARN | row counts | Orgs: 1271 → 1844 (+45%) |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| OK | stale drift | Awards: 704 of 2951 rows (23.86%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 156 of 1844 rows (8.46%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2951 |
| Events | 397 |
| Facilities | 9804 |
| Opportunities | 407 |
| Orgs | 1844 |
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
| Awards | 2951 | 2247 | 704 | 23.86% |
| Orgs | 1844 | 1688 | 156 | 8.46% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 477 | 2951 | 16.16% |
| `Awards.federalAmount` | 0 | 2951 | 0.0% |
| `Awards.fiscalYear` | 0 | 2951 | 0.0% |
| `Awards.programDescription` | 179 | 2951 | 6.07% |
| `Awards.state` | 0 | 2951 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
