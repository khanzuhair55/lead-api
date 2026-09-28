# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-28 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 15871 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 3815 (+107%) |
| WARN | row counts | Events: 328 → 431 (+31%) |
| WARN | row counts | Opportunities: 369 → 414 (+12%) |
| WARN | row counts | Orgs: 1271 → 2150 (+69%) |
| WARN | null rates | Awards.activityType: 11.62% → 25.48% empty (+13.9pp) — 972 of 3815 rows |
| OK | stale drift | Awards: 1259 of 3815 rows (33.0%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 195 of 2150 rows (9.07%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 3815 |
| Events | 431 |
| Facilities | 9804 |
| Opportunities | 414 |
| Orgs | 2150 |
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
| Awards | 3815 | 2556 | 1259 | 33.0% |
| Orgs | 2150 | 1955 | 195 | 9.07% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 972 | 3815 | 25.48% |
| `Awards.federalAmount` | 0 | 3815 | 0.0% |
| `Awards.fiscalYear` | 0 | 3815 | 0.0% |
| `Awards.programDescription` | 179 | 3815 | 4.69% |
| `Awards.state` | 0 | 3815 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
