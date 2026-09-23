# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-23 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15491 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3487 (+89%) |
| WARN | row counts | Events: 328 → 418 (+27%) |
| WARN | row counts | Opportunities: 369 → 409 (+11%) |
| WARN | row counts | Orgs: 1271 → 2098 (+65%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.71% empty (+9.1pp) — 722 of 3487 rows |
| OK | stale drift | Awards: 963 of 3487 rows (27.62%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 162 of 2098 rows (7.72%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3487 |
| Events | 418 |
| Facilities | 9804 |
| Opportunities | 409 |
| Orgs | 2098 |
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
| Awards | 3487 | 2524 | 963 | 27.62% |
| Orgs | 2098 | 1936 | 162 | 7.72% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 722 | 3487 | 20.71% |
| `Awards.federalAmount` | 0 | 3487 | 0.0% |
| `Awards.fiscalYear` | 0 | 3487 | 0.0% |
| `Awards.programDescription` | 179 | 3487 | 5.13% |
| `Awards.state` | 0 | 3487 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
