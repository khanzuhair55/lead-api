# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-14 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17891 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 5319 (+189%) |
| WARN | row counts | Events: 328 → 489 (+49%) |
| WARN | row counts | Opportunities: 369 → 447 (+21%) |
| WARN | row counts | Orgs: 1271 → 2666 (+110%) |
| WARN | null rates | Awards.activityType: 11.62% → 32.58% empty (+21.0pp) — 1733 of 5319 rows |
| OK | stale drift | Awards: 2905 of 5319 rows (54.62%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 771 of 2666 rows (28.92%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 5319 |
| Events | 489 |
| Facilities | 9804 |
| Opportunities | 447 |
| Orgs | 2666 |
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
| Awards | 5319 | 2414 | 2905 | 54.62% |
| Orgs | 2666 | 1895 | 771 | 28.92% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1733 | 5319 | 32.58% |
| `Awards.federalAmount` | 0 | 5319 | 0.0% |
| `Awards.fiscalYear` | 0 | 5319 | 0.0% |
| `Awards.programDescription` | 312 | 5319 | 5.87% |
| `Awards.state` | 0 | 5319 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
