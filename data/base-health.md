# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-20 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15428 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3448 (+87%) |
| WARN | row counts | Events: 328 → 411 (+25%) |
| WARN | row counts | Opportunities: 369 → 407 (+10%) |
| WARN | row counts | Orgs: 1271 → 2074 (+63%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.88% empty (+9.3pp) — 720 of 3448 rows |
| OK | stale drift | Awards: 948 of 3448 rows (27.49%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 159 of 2074 rows (7.67%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3448 |
| Events | 411 |
| Facilities | 9804 |
| Opportunities | 407 |
| Orgs | 2074 |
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
| Awards | 3448 | 2500 | 948 | 27.49% |
| Orgs | 2074 | 1915 | 159 | 7.67% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 720 | 3448 | 20.88% |
| `Awards.federalAmount` | 0 | 3448 | 0.0% |
| `Awards.fiscalYear` | 0 | 3448 | 0.0% |
| `Awards.programDescription` | 179 | 3448 | 5.19% |
| `Awards.state` | 0 | 3448 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
