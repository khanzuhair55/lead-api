# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-29 07:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15912 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3841 (+109%) |
| WARN | row counts | Events: 328 → 432 (+32%) |
| WARN | row counts | Opportunities: 369 → 414 (+12%) |
| WARN | row counts | Orgs: 1271 → 2165 (+70%) |
| WARN | null rates | Awards.activityType: 11.62% → 25.31% empty (+13.7pp) — 972 of 3841 rows |
| OK | stale drift | Awards: 1263 of 3841 rows (32.88%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 195 of 2165 rows (9.01%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3841 |
| Events | 432 |
| Facilities | 9804 |
| Opportunities | 414 |
| Orgs | 2165 |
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
| Awards | 3841 | 2578 | 1263 | 32.88% |
| Orgs | 2165 | 1970 | 195 | 9.01% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 972 | 3841 | 25.31% |
| `Awards.federalAmount` | 0 | 3841 | 0.0% |
| `Awards.fiscalYear` | 0 | 3841 | 0.0% |
| `Awards.programDescription` | 179 | 3841 | 4.66% |
| `Awards.state` | 0 | 3841 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
