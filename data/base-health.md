# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-10 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16956 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4578 (+149%) |
| WARN | row counts | Events: 328 → 476 (+45%) |
| WARN | row counts | Opportunities: 369 → 438 (+19%) |
| WARN | row counts | Orgs: 1271 → 2472 (+94%) |
| WARN | null rates | Awards.activityType: 11.62% → 31.15% empty (+19.5pp) — 1426 of 4578 rows |
| OK | stale drift | Awards: 2017 of 4578 rows (44.06%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 470 of 2472 rows (19.01%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4578 |
| Events | 476 |
| Facilities | 9804 |
| Opportunities | 438 |
| Orgs | 2472 |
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
| Awards | 4578 | 2561 | 2017 | 44.06% |
| Orgs | 2472 | 2002 | 470 | 19.01% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1426 | 4578 | 31.15% |
| `Awards.federalAmount` | 0 | 4578 | 0.0% |
| `Awards.fiscalYear` | 0 | 4578 | 0.0% |
| `Awards.programDescription` | 312 | 4578 | 6.82% |
| `Awards.state` | 0 | 4578 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
