# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-19 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15173 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3205 (+74%) |
| WARN | row counts | Events: 328 → 409 (+25%) |
| WARN | row counts | Opportunities: 369 → 407 (+10%) |
| WARN | row counts | Orgs: 1271 → 2062 (+62%) |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| OK | stale drift | Awards: 947 of 3205 rows (29.55%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 295 of 2062 rows (14.31%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3205 |
| Events | 409 |
| Facilities | 9804 |
| Opportunities | 407 |
| Orgs | 2062 |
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
| Awards | 3205 | 2258 | 947 | 29.55% |
| Orgs | 2062 | 1767 | 295 | 14.31% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 477 | 3205 | 14.88% |
| `Awards.federalAmount` | 0 | 3205 | 0.0% |
| `Awards.fiscalYear` | 0 | 3205 | 0.0% |
| `Awards.programDescription` | 179 | 3205 | 5.59% |
| `Awards.state` | 0 | 3205 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
