# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-16 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23040 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8260 (+85%) |
| WARN | row counts | Events: 508 → 709 (+40%) |
| WARN | row counts | Opportunities: 459 → 536 (+17%) |
| WARN | row counts | Orgs: 2771 → 4874 (+76%) |
| WARN | null rates | Awards.activityType: 16.01% → 34.85% empty (+18.8pp) — 2879 of 8260 rows |
| WARN | stale drift | Awards: 3722 of 8260 rows (45.06%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1327 of 4874 rows (27.23%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| OK | duplicate awards | no stale award is an exact copy of a live one |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 89 · 7–29 days 429 · 30+ days 1390 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8260 |
| Events | 709 |
| Facilities | 9804 |
| Opportunities | 536 |
| Orgs | 4874 |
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
| Awards | 8260 | 4538 | 3722 | 45.06% |
| Orgs | 4874 | 3547 | 1327 | 27.23% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 89 |
| 7–29 days | 429 |
| 30+ days | 1390 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2879 | 8260 | 34.85% |
| `Awards.federalAmount` | 0 | 8260 | 0.0% |
| `Awards.fiscalYear` | 1 | 8260 | 0.01% |
| `Awards.programDescription` | 335 | 8260 | 4.06% |
| `Awards.state` | 0 | 8260 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
