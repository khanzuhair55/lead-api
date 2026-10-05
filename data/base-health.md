# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-05 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16812 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4468 (+143%) |
| WARN | row counts | Events: 328 → 446 (+36%) |
| WARN | row counts | Opportunities: 369 → 428 (+16%) |
| WARN | row counts | Orgs: 1271 → 2438 (+92%) |
| WARN | null rates | Awards.activityType: 11.62% → 31.87% empty (+20.2pp) — 1424 of 4468 rows |
| OK | stale drift | Awards: 1718 of 4468 rows (38.45%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 320 of 2438 rows (13.13%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4468 |
| Events | 446 |
| Facilities | 9804 |
| Opportunities | 428 |
| Orgs | 2438 |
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
| Awards | 4468 | 2750 | 1718 | 38.45% |
| Orgs | 2438 | 2118 | 320 | 13.13% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1424 | 4468 | 31.87% |
| `Awards.federalAmount` | 0 | 4468 | 0.0% |
| `Awards.fiscalYear` | 0 | 4468 | 0.0% |
| `Awards.programDescription` | 312 | 4468 | 6.98% |
| `Awards.state` | 0 | 4468 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
