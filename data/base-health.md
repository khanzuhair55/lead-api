# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-12 07:02 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13882 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2433 (+32%) |
| WARN | row counts | Events: 328 → 385 (+17%) |
| WARN | row counts | Orgs: 1271 → 1543 (+21%) |
| WARN | null rates | Awards.activityType: 11.62% → 19.15% empty (+7.5pp) — 466 of 2433 rows |
| OK | stale drift | Awards: 680 of 2433 rows (27.95%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 155 of 1543 rows (10.05%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2433 |
| Events | 385 |
| Facilities | 9804 |
| Opportunities | 401 |
| Orgs | 1543 |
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
| Awards | 2433 | 1753 | 680 | 27.95% |
| Orgs | 1543 | 1388 | 155 | 10.05% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 466 | 2433 | 19.15% |
| `Awards.federalAmount` | 0 | 2433 | 0.0% |
| `Awards.fiscalYear` | 0 | 2433 | 0.0% |
| `Awards.programDescription` | 179 | 2433 | 7.36% |
| `Awards.state` | 0 | 2433 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
