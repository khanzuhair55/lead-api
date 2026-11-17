# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-17 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 21289 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7180 (+61%) |
| WARN | row counts | Events: 508 → 576 (+13%) |
| WARN | row counts | Orgs: 2771 → 4203 (+52%) |
| WARN | null rates | Awards.activityType: 16.01% → 32.59% empty (+16.6pp) — 2340 of 7180 rows |
| WARN | stale drift | Awards: 3267 of 7180 rows (45.5%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1132 of 4203 rows (26.93%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 60 stale awards are exact copies of a live one (RCJ reissued their ids): WV 57, DE 2, KS 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 283 · 7–29 days 1170 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7180 |
| Events | 576 |
| Facilities | 9804 |
| Opportunities | 497 |
| Orgs | 4203 |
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
| Awards | 7180 | 3913 | 3267 | 45.5% |
| Orgs | 4203 | 3071 | 1132 | 26.93% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 283 |
| 7–29 days | 1170 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2340 | 7180 | 32.59% |
| `Awards.federalAmount` | 0 | 7180 | 0.0% |
| `Awards.fiscalYear` | 0 | 7180 | 0.0% |
| `Awards.programDescription` | 314 | 7180 | 4.37% |
| `Awards.state` | 0 | 7180 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
