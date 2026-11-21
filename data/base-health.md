# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-21 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 21392 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7207 (+62%) |
| WARN | row counts | Events: 508 → 588 (+16%) |
| WARN | row counts | Orgs: 2771 → 4279 (+54%) |
| WARN | null rates | Awards.activityType: 16.01% → 31.68% empty (+15.7pp) — 2283 of 7207 rows |
| WARN | stale drift | Awards: 3367 of 7207 rows (46.72%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1248 of 4279 rows (29.17%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 2 stale awards are exact copies of a live one (RCJ reissued their ids): DE 2 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 196 · 7–29 days 1251 · 30+ days 106 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7207 |
| Events | 588 |
| Facilities | 9804 |
| Opportunities | 503 |
| Orgs | 4279 |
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
| Awards | 7207 | 3840 | 3367 | 46.72% |
| Orgs | 4279 | 3031 | 1248 | 29.17% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 196 |
| 7–29 days | 1251 |
| 30+ days | 106 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2283 | 7207 | 31.68% |
| `Awards.federalAmount` | 0 | 7207 | 0.0% |
| `Awards.fiscalYear` | 0 | 7207 | 0.0% |
| `Awards.programDescription` | 314 | 7207 | 4.36% |
| `Awards.state` | 0 | 7207 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
