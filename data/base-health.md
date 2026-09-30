# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-30 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16211 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3997 (+117%) |
| WARN | row counts | Events: 328 → 433 (+32%) |
| WARN | row counts | Opportunities: 369 → 415 (+12%) |
| WARN | row counts | Orgs: 1271 → 2308 (+82%) |
| WARN | null rates | Awards.activityType: 11.62% → 27.67% empty (+16.1pp) — 1106 of 3997 rows |
| OK | stale drift | Awards: 1272 of 3997 rows (31.82%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 196 of 2308 rows (8.49%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3997 |
| Events | 433 |
| Facilities | 9804 |
| Opportunities | 415 |
| Orgs | 2308 |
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
| Awards | 3997 | 2725 | 1272 | 31.82% |
| Orgs | 2308 | 2112 | 196 | 8.49% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1106 | 3997 | 27.67% |
| `Awards.federalAmount` | 0 | 3997 | 0.0% |
| `Awards.fiscalYear` | 0 | 3997 | 0.0% |
| `Awards.programDescription` | 312 | 3997 | 7.81% |
| `Awards.state` | 0 | 3997 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
