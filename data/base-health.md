# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-23 08:06 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 24716 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 9287 (+108%) |
| WARN | row counts | Events: 508 → 723 (+42%) |
| WARN | row counts | Opportunities: 459 → 555 (+21%) |
| WARN | row counts | Orgs: 2771 → 5523 (+99%) |
| WARN | null rates | Awards.activityType: 16.01% → 36.85% empty (+20.8pp) — 3422 of 9287 rows |
| WARN | stale drift | Awards: 3907 of 9287 rows (42.07%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1393 of 5523 rows (25.22%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 11 stale awards are exact copies of a live one (RCJ reissued their ids): AK 6, DE 5 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 169 · 7–29 days 237 · 30+ days 1687 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 9287 |
| Events | 723 |
| Facilities | 9804 |
| Opportunities | 555 |
| Orgs | 5523 |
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
| Awards | 9287 | 5380 | 3907 | 42.07% |
| Orgs | 5523 | 4130 | 1393 | 25.22% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 169 |
| 7–29 days | 237 |
| 30+ days | 1687 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 3422 | 9287 | 36.85% |
| `Awards.federalAmount` | 0 | 9287 | 0.0% |
| `Awards.fiscalYear` | 1 | 9287 | 0.01% |
| `Awards.programDescription` | 335 | 9287 | 3.61% |
| `Awards.state` | 0 | 9287 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
