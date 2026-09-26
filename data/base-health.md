# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-26 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15617 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3566 (+94%) |
| WARN | row counts | Events: 328 → 430 (+31%) |
| WARN | row counts | Opportunities: 369 → 413 (+12%) |
| WARN | row counts | Orgs: 1271 → 2145 (+69%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.27% empty (+8.7pp) — 723 of 3566 rows |
| OK | stale drift | Awards: 1233 of 3566 rows (34.58%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 318 of 2145 rows (14.83%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3566 |
| Events | 430 |
| Facilities | 9804 |
| Opportunities | 413 |
| Orgs | 2145 |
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
| Awards | 3566 | 2333 | 1233 | 34.58% |
| Orgs | 2145 | 1827 | 318 | 14.83% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 723 | 3566 | 20.27% |
| `Awards.federalAmount` | 0 | 3566 | 0.0% |
| `Awards.fiscalYear` | 0 | 3566 | 0.0% |
| `Awards.programDescription` | 179 | 3566 | 5.02% |
| `Awards.state` | 0 | 3566 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
