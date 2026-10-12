# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-12 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17733 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 5227 (+184%) |
| WARN | row counts | Events: 328 → 480 (+46%) |
| WARN | row counts | Opportunities: 369 → 443 (+20%) |
| WARN | row counts | Orgs: 1271 → 2600 (+105%) |
| WARN | null rates | Awards.activityType: 11.62% → 33.15% empty (+21.5pp) — 1733 of 5227 rows |
| OK | stale drift | Awards: 2875 of 5227 rows (55.0%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 764 of 2600 rows (29.38%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 5227 |
| Events | 480 |
| Facilities | 9804 |
| Opportunities | 443 |
| Orgs | 2600 |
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
| Awards | 5227 | 2352 | 2875 | 55.0% |
| Orgs | 2600 | 1836 | 764 | 29.38% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1733 | 5227 | 33.15% |
| `Awards.federalAmount` | 0 | 5227 | 0.0% |
| `Awards.fiscalYear` | 0 | 5227 | 0.0% |
| `Awards.programDescription` | 312 | 5227 | 5.97% |
| `Awards.state` | 0 | 5227 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
