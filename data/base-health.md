# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-14 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13900 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 2444 (+33%) |
| WARN | row counts | Events: 328 → 387 (+18%) |
| WARN | row counts | Orgs: 1271 → 1550 (+22%) |
| WARN | null rates | Awards.activityType: 11.62% → 19.52% empty (+7.9pp) — 477 of 2444 rows |
| OK | stale drift | Awards: 681 of 2444 rows (27.86%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 156 of 1550 rows (10.06%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 2444 |
| Events | 387 |
| Facilities | 9804 |
| Opportunities | 401 |
| Orgs | 1550 |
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
| Awards | 2444 | 1763 | 681 | 27.86% |
| Orgs | 1550 | 1394 | 156 | 10.06% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 477 | 2444 | 19.52% |
| `Awards.federalAmount` | 0 | 2444 | 0.0% |
| `Awards.fiscalYear` | 0 | 2444 | 0.0% |
| `Awards.programDescription` | 179 | 2444 | 7.32% |
| `Awards.state` | 0 | 2444 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
