# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-14 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 21068 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7048 (+58%) |
| WARN | row counts | Events: 508 → 573 (+13%) |
| WARN | row counts | Orgs: 2771 → 4114 (+48%) |
| WARN | null rates | Awards.activityType: 16.01% → 31.84% empty (+15.8pp) — 2244 of 7048 rows |
| WARN | stale drift | Awards: 3159 of 7048 rows (44.82%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1073 of 4114 rows (26.08%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 61 stale awards are exact copies of a live one (RCJ reissued their ids): WV 57, DE 3, KS 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 270 · 7–29 days 1075 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7048 |
| Events | 573 |
| Facilities | 9804 |
| Opportunities | 496 |
| Orgs | 4114 |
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
| Awards | 7048 | 3889 | 3159 | 44.82% |
| Orgs | 4114 | 3041 | 1073 | 26.08% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 270 |
| 7–29 days | 1075 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2244 | 7048 | 31.84% |
| `Awards.federalAmount` | 0 | 7048 | 0.0% |
| `Awards.fiscalYear` | 0 | 7048 | 0.0% |
| `Awards.programDescription` | 314 | 7048 | 4.46% |
| `Awards.state` | 0 | 7048 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
