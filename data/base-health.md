# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-20 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23437 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8512 (+91%) |
| WARN | row counts | Events: 508 → 723 (+42%) |
| WARN | row counts | Opportunities: 459 → 548 (+19%) |
| WARN | row counts | Orgs: 2771 → 5019 (+81%) |
| WARN | null rates | Awards.activityType: 16.01% → 35.69% empty (+19.7pp) — 3038 of 8512 rows |
| WARN | stale drift | Awards: 3845 of 8512 rows (45.17%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1357 of 5019 rows (27.04%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 13 stale awards are exact copies of a live one (RCJ reissued their ids): DE 7, AK 6 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 181 · 7–29 days 429 · 30+ days 1421 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8512 |
| Events | 723 |
| Facilities | 9804 |
| Opportunities | 548 |
| Orgs | 5019 |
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
| Awards | 8512 | 4667 | 3845 | 45.17% |
| Orgs | 5019 | 3662 | 1357 | 27.04% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 181 |
| 7–29 days | 429 |
| 30+ days | 1421 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 3038 | 8512 | 35.69% |
| `Awards.federalAmount` | 0 | 8512 | 0.0% |
| `Awards.fiscalYear` | 1 | 8512 | 0.01% |
| `Awards.programDescription` | 335 | 8512 | 3.94% |
| `Awards.state` | 0 | 8512 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
