# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-10-23 07:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17359 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| OK | row counts | all 10 tables within band vs previous run |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| OK | stale drift | Awards: 1922 of 4611 rows (41.68%) not in this run's payload (baseline 1814) |
| OK | stale drift | Orgs: 745 of 2842 rows (26.21%) not in this run's payload (baseline 725) |
| WARN | duplicate awards | 4 stale awards are exact copies of a live one (RCJ reissued their ids): KS 3, DE 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 108 · 7–29 days 0 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4611 |
| Events | 515 |
| Facilities | 9804 |
| Opportunities | 465 |
| Orgs | 2842 |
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
| Awards | 4611 | 2689 | 1922 | 41.68% |
| Orgs | 2842 | 2097 | 745 | 26.21% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 108 |
| 7–29 days | 0 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 714 | 4611 | 15.48% |
| `Awards.federalAmount` | 0 | 4611 | 0.0% |
| `Awards.fiscalYear` | 0 | 4611 | 0.0% |
| `Awards.programDescription` | 312 | 4611 | 6.77% |
| `Awards.state` | 0 | 4611 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
