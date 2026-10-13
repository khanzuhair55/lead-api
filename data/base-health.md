# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-13 15:39 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17789 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 1841 → 5265 (+186%) |
| WARN | row counts | Events: 328 → 481 (+47%) |
| WARN | row counts | Opportunities: 369 → 446 (+21%) |
| WARN | row counts | Orgs: 1271 → 2618 (+106%) |
| WARN | null rates | Awards.activityType: 11.62% → 32.92% empty (+21.3pp) — 1733 of 5265 rows |
| OK | stale drift | Awards: 2895 of 5265 rows (54.99%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 764 of 2618 rows (29.18%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 5265 |
| Events | 481 |
| Facilities | 9804 |
| Opportunities | 446 |
| Orgs | 2618 |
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
| Awards | 5265 | 2370 | 2895 | 54.99% |
| Orgs | 2618 | 1854 | 764 | 29.18% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1733 | 5265 | 32.92% |
| `Awards.federalAmount` | 0 | 5265 | 0.0% |
| `Awards.fiscalYear` | 0 | 5265 | 0.0% |
| `Awards.programDescription` | 312 | 5265 | 5.93% |
| `Awards.state` | 0 | 5265 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
