# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-02 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16405 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4116 (+124%) |
| WARN | row counts | Events: 328 → 435 (+33%) |
| WARN | row counts | Opportunities: 369 → 424 (+15%) |
| WARN | row counts | Orgs: 1271 → 2383 (+87%) |
| WARN | null rates | Awards.activityType: 11.62% → 26.87% empty (+15.3pp) — 1106 of 4116 rows |
| OK | stale drift | Awards: 1555 of 4116 rows (37.78%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 343 of 2383 rows (14.39%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4116 |
| Events | 435 |
| Facilities | 9804 |
| Opportunities | 424 |
| Orgs | 2383 |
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
| Awards | 4116 | 2561 | 1555 | 37.78% |
| Orgs | 2383 | 2040 | 343 | 14.39% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1106 | 4116 | 26.87% |
| `Awards.federalAmount` | 0 | 4116 | 0.0% |
| `Awards.fiscalYear` | 0 | 4116 | 0.0% |
| `Awards.programDescription` | 312 | 4116 | 7.58% |
| `Awards.state` | 0 | 4116 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
