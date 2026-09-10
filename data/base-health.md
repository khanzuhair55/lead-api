# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-10 07:02 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13580 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2258 (+23%) |
| WARN | row counts | Events: 328 → 369 (+12%) |
| WARN | row counts | Orgs: 1271 → 1416 (+11%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.55% empty (+8.9pp) — 464 of 2258 rows |
| OK | stale drift | Awards: 619 of 2258 rows (27.41%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 135 of 1416 rows (9.53%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2258 |
| Events | 369 |
| Facilities | 9804 |
| Opportunities | 383 |
| Orgs | 1416 |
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
| Awards | 2258 | 1639 | 619 | 27.41% |
| Orgs | 1416 | 1281 | 135 | 9.53% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 464 | 2258 | 20.55% |
| `Awards.federalAmount` | 0 | 2258 | 0.0% |
| `Awards.fiscalYear` | 0 | 2258 | 0.0% |
| `Awards.programDescription` | 177 | 2258 | 7.84% |
| `Awards.state` | 0 | 2258 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
