# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-22 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15468 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3473 (+89%) |
| WARN | row counts | Events: 328 → 413 (+26%) |
| WARN | row counts | Opportunities: 369 → 408 (+11%) |
| WARN | row counts | Orgs: 1271 → 2089 (+64%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.79% empty (+9.2pp) — 722 of 3473 rows |
| OK | stale drift | Awards: 956 of 3473 rows (27.53%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 159 of 2089 rows (7.61%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3473 |
| Events | 413 |
| Facilities | 9804 |
| Opportunities | 408 |
| Orgs | 2089 |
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
| Awards | 3473 | 2517 | 956 | 27.53% |
| Orgs | 2089 | 1930 | 159 | 7.61% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 722 | 3473 | 20.79% |
| `Awards.federalAmount` | 0 | 3473 | 0.0% |
| `Awards.fiscalYear` | 0 | 3473 | 0.0% |
| `Awards.programDescription` | 179 | 3473 | 5.15% |
| `Awards.state` | 0 | 3473 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
