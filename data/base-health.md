# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-15 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 21106 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7072 (+59%) |
| WARN | row counts | Events: 508 → 574 (+13%) |
| WARN | row counts | Orgs: 2771 → 4128 (+49%) |
| WARN | null rates | Awards.activityType: 16.01% → 31.73% empty (+15.7pp) — 2244 of 7072 rows |
| WARN | stale drift | Awards: 3231 of 7072 rows (45.69%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1104 of 4128 rows (26.74%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 60 stale awards are exact copies of a live one (RCJ reissued their ids): WV 57, DE 2, KS 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 342 · 7–29 days 1075 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7072 |
| Events | 574 |
| Facilities | 9804 |
| Opportunities | 496 |
| Orgs | 4128 |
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
| Awards | 7072 | 3841 | 3231 | 45.69% |
| Orgs | 4128 | 3024 | 1104 | 26.74% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 342 |
| 7–29 days | 1075 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2244 | 7072 | 31.73% |
| `Awards.federalAmount` | 0 | 7072 | 0.0% |
| `Awards.fiscalYear` | 0 | 7072 | 0.0% |
| `Awards.programDescription` | 314 | 7072 | 4.44% |
| `Awards.state` | 0 | 7072 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
