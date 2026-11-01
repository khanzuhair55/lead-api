# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-01 08:03 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 17695 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| OK | row counts | all 10 tables within band vs previous run |
| OK | null rates | 11 scoring fields within 5.0pp of baseline |
| WARN | stale drift | Awards: 2098 of 4823 rows (43.5%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 837 of 2966 rows (28.22%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 6 stale awards are exact copies of a live one (RCJ reissued their ids): KS 4, DE 2 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 153 · 7–29 days 131 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 4823 |
| Events | 533 |
| Facilities | 9804 |
| Opportunities | 479 |
| Orgs | 2966 |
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
| Awards | 4823 | 2725 | 2098 | 43.5% |
| Orgs | 2966 | 2129 | 837 | 28.22% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 153 |
| 7–29 days | 131 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 714 | 4823 | 14.8% |
| `Awards.federalAmount` | 0 | 4823 | 0.0% |
| `Awards.fiscalYear` | 0 | 4823 | 0.0% |
| `Awards.programDescription` | 312 | 4823 | 6.47% |
| `Awards.state` | 0 | 4823 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
