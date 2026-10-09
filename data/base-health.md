# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-09 07:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16929 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4562 (+148%) |
| WARN | row counts | Events: 328 → 472 (+44%) |
| WARN | row counts | Opportunities: 369 → 437 (+18%) |
| WARN | row counts | Orgs: 1271 → 2461 (+94%) |
| WARN | null rates | Awards.activityType: 11.62% → 31.26% empty (+19.6pp) — 1426 of 4562 rows |
| OK | stale drift | Awards: 1752 of 4562 rows (38.4%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 309 of 2461 rows (12.56%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4562 |
| Events | 472 |
| Facilities | 9804 |
| Opportunities | 437 |
| Orgs | 2461 |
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
| Awards | 4562 | 2810 | 1752 | 38.4% |
| Orgs | 2461 | 2152 | 309 | 12.56% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1426 | 4562 | 31.26% |
| `Awards.federalAmount` | 0 | 4562 | 0.0% |
| `Awards.fiscalYear` | 0 | 4562 | 0.0% |
| `Awards.programDescription` | 312 | 4562 | 6.84% |
| `Awards.state` | 0 | 4562 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
