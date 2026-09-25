# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-25 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15519 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3506 (+90%) |
| WARN | row counts | Events: 328 → 421 (+28%) |
| WARN | row counts | Opportunities: 369 → 412 (+12%) |
| WARN | row counts | Orgs: 1271 → 2107 (+66%) |
| WARN | null rates | Awards.activityType: 11.62% → 20.62% empty (+9.0pp) — 723 of 3506 rows |
| OK | stale drift | Awards: 980 of 3506 rows (27.95%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 168 of 2107 rows (7.97%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3506 |
| Events | 421 |
| Facilities | 9804 |
| Opportunities | 412 |
| Orgs | 2107 |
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
| Awards | 3506 | 2526 | 980 | 27.95% |
| Orgs | 2107 | 1939 | 168 | 7.97% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 723 | 3506 | 20.62% |
| `Awards.federalAmount` | 0 | 3506 | 0.0% |
| `Awards.fiscalYear` | 0 | 3506 | 0.0% |
| `Awards.programDescription` | 179 | 3506 | 5.11% |
| `Awards.state` | 0 | 3506 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
