# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-09-01 22:42 UTC  
**Status:** OK

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 13018 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| OK | row counts | all 10 tables within band vs previous run |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |

## Row counts

| table | rows |
| --- | --- |
| Awards | 1841 |
| Events | 328 |
| Facilities | 9804 |
| Opportunities | 369 |
| Orgs | 1271 |
| SORH Contacts | 416 |
| SORHS | 51 |
| SRHAS | 39 |
| States | 51 |
| rhtp spotlight 50 | 50 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 214 | 1841 | 11.62% |
| `Awards.federalAmount` | 0 | 1841 | 0.0% |
| `Awards.fiscalYear` | 0 | 1841 | 0.0% |
| `Awards.programDescription` | 145 | 1841 | 7.88% |
| `Awards.state` | 0 | 1841 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
