# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-16 07:02 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 14080 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2556 (+39%) |
| WARN | row counts | Events: 328 → 388 (+18%) |
| WARN | row counts | Opportunities: 369 → 406 (+10%) |
| WARN | row counts | Orgs: 1271 → 1618 (+27%) |
| WARN | null rates | Awards.activityType: 11.62% → 18.66% empty (+7.0pp) — 477 of 2556 rows |
| OK | stale drift | Awards: 698 of 2556 rows (27.31%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 155 of 1618 rows (9.58%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2556 |
| Events | 388 |
| Facilities | 9804 |
| Opportunities | 406 |
| Orgs | 1618 |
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
| Awards | 2556 | 1858 | 698 | 27.31% |
| Orgs | 1618 | 1463 | 155 | 9.58% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 477 | 2556 | 18.66% |
| `Awards.federalAmount` | 0 | 2556 | 0.0% |
| `Awards.fiscalYear` | 0 | 2556 | 0.0% |
| `Awards.programDescription` | 179 | 2556 | 7.0% |
| `Awards.state` | 0 | 2556 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
