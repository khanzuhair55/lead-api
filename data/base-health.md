# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-07 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16825 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4477 (+143%) |
| WARN | row counts | Events: 328 → 455 (+39%) |
| WARN | row counts | Opportunities: 369 → 429 (+16%) |
| WARN | row counts | Orgs: 1271 → 2442 (+92%) |
| WARN | null rates | Awards.activityType: 11.62% → 31.85% empty (+20.2pp) — 1426 of 4477 rows |
| OK | stale drift | Awards: 1723 of 4477 rows (38.49%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 320 of 2442 rows (13.1%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4477 |
| Events | 455 |
| Facilities | 9804 |
| Opportunities | 429 |
| Orgs | 2442 |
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
| Awards | 4477 | 2754 | 1723 | 38.49% |
| Orgs | 2442 | 2122 | 320 | 13.1% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1426 | 4477 | 31.85% |
| `Awards.federalAmount` | 0 | 4477 | 0.0% |
| `Awards.fiscalYear` | 0 | 4477 | 0.0% |
| `Awards.programDescription` | 312 | 4477 | 6.97% |
| `Awards.state` | 0 | 4477 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
