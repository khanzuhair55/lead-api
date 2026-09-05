# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-05 07:02 UTC  
**Status:** OK

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13132 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| OK | row counts | all 10 tables within band vs previous run |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| OK | stale drift | Awards: 551 of 1909 rows (28.86%) not in this run's payload — no baseline recorded |
| OK | stale drift | Orgs: 210 of 1317 rows (15.95%) not in this run's payload — no baseline recorded |

## Row counts

| table | rows |
| --- | --- |
| Awards | 1909 |
| Events | 356 |
| Facilities | 9804 |
| Opportunities | 373 |
| Orgs | 1317 |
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
| Awards | 1909 | 1358 | 551 | 28.86% |
| Orgs | 1317 | 1107 | 210 | 15.95% |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 218 | 1909 | 11.42% |
| `Awards.federalAmount` | 0 | 1909 | 0.0% |
| `Awards.fiscalYear` | 0 | 1909 | 0.0% |
| `Awards.programDescription` | 149 | 1909 | 7.81% |
| `Awards.state` | 0 | 1909 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
