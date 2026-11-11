# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-11 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 19968 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 6299 (+41%) |
| WARN | row counts | Events: 508 → 570 (+12%) |
| WARN | row counts | Orgs: 2771 → 3763 (+36%) |
| WARN | null rates | Awards.activityType: 16.01% → 25.12% empty (+9.1pp) — 1582 of 6299 rows |
| WARN | stale drift | Awards: 2984 of 6299 rows (47.37%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1099 of 3763 rows (29.21%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 3 stale awards are exact copies of a live one (RCJ reissued their ids): DE 2, KS 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 105 · 7–29 days 1065 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 6299 |
| Events | 570 |
| Facilities | 9804 |
| Opportunities | 486 |
| Orgs | 3763 |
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
| Awards | 6299 | 3315 | 2984 | 47.37% |
| Orgs | 3763 | 2664 | 1099 | 29.21% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 105 |
| 7–29 days | 1065 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1582 | 6299 | 25.12% |
| `Awards.federalAmount` | 0 | 6299 | 0.0% |
| `Awards.fiscalYear` | 0 | 6299 | 0.0% |
| `Awards.programDescription` | 314 | 6299 | 4.98% |
| `Awards.state` | 0 | 6299 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
