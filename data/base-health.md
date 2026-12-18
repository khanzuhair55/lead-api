# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-18 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23207 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8365 (+88%) |
| WARN | row counts | Events: 508 → 719 (+42%) |
| WARN | row counts | Opportunities: 459 → 538 (+17%) |
| WARN | row counts | Orgs: 2771 → 4936 (+78%) |
| WARN | null rates | Awards.activityType: 16.01% → 35.22% empty (+19.2pp) — 2946 of 8365 rows |
| WARN | stale drift | Awards: 3741 of 8365 rows (44.72%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1317 of 4936 rows (26.68%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 6 stale awards are exact copies of a live one (RCJ reissued their ids): AK 6 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 90 · 7–29 days 419 · 30+ days 1418 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8365 |
| Events | 719 |
| Facilities | 9804 |
| Opportunities | 538 |
| Orgs | 4936 |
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
| Awards | 8365 | 4624 | 3741 | 44.72% |
| Orgs | 4936 | 3619 | 1317 | 26.68% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 90 |
| 7–29 days | 419 |
| 30+ days | 1418 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2946 | 8365 | 35.22% |
| `Awards.federalAmount` | 0 | 8365 | 0.0% |
| `Awards.fiscalYear` | 1 | 8365 | 0.01% |
| `Awards.programDescription` | 335 | 8365 | 4.0% |
| `Awards.state` | 0 | 8365 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
