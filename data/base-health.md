# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-17 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23162 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8341 (+87%) |
| WARN | row counts | Events: 508 → 716 (+41%) |
| WARN | row counts | Opportunities: 459 → 537 (+17%) |
| WARN | row counts | Orgs: 2771 → 4915 (+77%) |
| WARN | null rates | Awards.activityType: 16.01% → 35.32% empty (+19.3pp) — 2946 of 8341 rows |
| WARN | stale drift | Awards: 3745 of 8341 rows (44.9%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1320 of 4915 rows (26.86%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 6 stale awards are exact copies of a live one (RCJ reissued their ids): AK 6 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 92 · 7–29 days 443 · 30+ days 1396 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8341 |
| Events | 716 |
| Facilities | 9804 |
| Opportunities | 537 |
| Orgs | 4915 |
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
| Awards | 8341 | 4596 | 3745 | 44.9% |
| Orgs | 4915 | 3595 | 1320 | 26.86% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 92 |
| 7–29 days | 443 |
| 30+ days | 1396 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2946 | 8341 | 35.32% |
| `Awards.federalAmount` | 0 | 8341 | 0.0% |
| `Awards.fiscalYear` | 1 | 8341 | 0.01% |
| `Awards.programDescription` | 335 | 8341 | 4.02% |
| `Awards.state` | 0 | 8341 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
