# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-18 07:02 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 14750 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2982 (+62%) |
| WARN | row counts | Events: 328 → 403 (+23%) |
| WARN | row counts | Opportunities: 369 → 407 (+10%) |
| WARN | row counts | Orgs: 1271 → 1862 (+46%) |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| OK | stale drift | Awards: 715 of 2982 rows (23.98%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 160 of 1862 rows (8.59%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2982 |
| Events | 403 |
| Facilities | 9804 |
| Opportunities | 407 |
| Orgs | 1862 |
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
| Awards | 2982 | 2267 | 715 | 23.98% |
| Orgs | 1862 | 1702 | 160 | 8.59% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 477 | 2982 | 16.0% |
| `Awards.federalAmount` | 0 | 2982 | 0.0% |
| `Awards.fiscalYear` | 0 | 2982 | 0.0% |
| `Awards.programDescription` | 179 | 2982 | 6.0% |
| `Awards.state` | 0 | 2982 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
