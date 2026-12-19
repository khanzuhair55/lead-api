# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-19 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23241 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8386 (+88%) |
| WARN | row counts | Events: 508 → 720 (+42%) |
| WARN | row counts | Opportunities: 459 → 546 (+19%) |
| WARN | row counts | Orgs: 2771 → 4949 (+79%) |
| WARN | null rates | Awards.activityType: 16.01% → 35.13% empty (+19.1pp) — 2946 of 8386 rows |
| WARN | stale drift | Awards: 3750 of 8386 rows (44.72%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1318 of 4949 rows (26.63%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 6 stale awards are exact copies of a live one (RCJ reissued their ids): AK 6 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 86 · 7–29 days 429 · 30+ days 1421 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8386 |
| Events | 720 |
| Facilities | 9804 |
| Opportunities | 546 |
| Orgs | 4949 |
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
| Awards | 8386 | 4636 | 3750 | 44.72% |
| Orgs | 4949 | 3631 | 1318 | 26.63% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 86 |
| 7–29 days | 429 |
| 30+ days | 1421 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2946 | 8386 | 35.13% |
| `Awards.federalAmount` | 0 | 8386 | 0.0% |
| `Awards.fiscalYear` | 1 | 8386 | 0.01% |
| `Awards.programDescription` | 335 | 8386 | 3.99% |
| `Awards.state` | 0 | 8386 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
