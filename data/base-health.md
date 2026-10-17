# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-17 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 18316 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 5639 (+206%) |
| WARN | row counts | Events: 328 → 506 (+54%) |
| WARN | row counts | Opportunities: 369 → 458 (+24%) |
| WARN | row counts | Orgs: 1271 → 2771 (+118%) |
| WARN | null rates | Awards.activityType: 11.62% → 30.73% empty (+19.1pp) — 1733 of 5639 rows |
| OK | stale drift | Awards: 3002 of 5639 rows (53.24%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 726 of 2771 rows (26.2%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 5639 |
| Events | 506 |
| Facilities | 9804 |
| Opportunities | 458 |
| Orgs | 2771 |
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
| Awards | 5639 | 2637 | 3002 | 53.24% |
| Orgs | 2771 | 2045 | 726 | 26.2% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1733 | 5639 | 30.73% |
| `Awards.federalAmount` | 0 | 5639 | 0.0% |
| `Awards.fiscalYear` | 0 | 5639 | 0.0% |
| `Awards.programDescription` | 312 | 5639 | 5.53% |
| `Awards.state` | 0 | 5639 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
