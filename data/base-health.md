# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-03 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 16487 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 4171 (+127%) |
| WARN | row counts | Events: 328 → 446 (+36%) |
| WARN | row counts | Opportunities: 369 → 424 (+15%) |
| WARN | row counts | Orgs: 1271 → 2410 (+90%) |
| WARN | null rates | Awards.activityType: 11.62% → 27.84% empty (+16.2pp) — 1161 of 4171 rows |
| OK | stale drift | Awards: 1565 of 4171 rows (37.52%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 353 of 2410 rows (14.65%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4171 |
| Events | 446 |
| Facilities | 9804 |
| Opportunities | 424 |
| Orgs | 2410 |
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
| Awards | 4171 | 2606 | 1565 | 37.52% |
| Orgs | 2410 | 2057 | 353 | 14.65% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1161 | 4171 | 27.84% |
| `Awards.federalAmount` | 0 | 4171 | 0.0% |
| `Awards.fiscalYear` | 0 | 4171 | 0.0% |
| `Awards.programDescription` | 312 | 4171 | 7.48% |
| `Awards.state` | 0 | 4171 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
