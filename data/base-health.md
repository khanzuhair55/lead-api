# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-26 08:06 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 24775 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 9328 (+109%) |
| WARN | row counts | Events: 508 → 734 (+44%) |
| WARN | row counts | Opportunities: 459 → 559 (+22%) |
| WARN | row counts | Orgs: 2771 → 5541 (+100%) |
| WARN | null rates | Awards.activityType: 16.01% → 36.9% empty (+20.9pp) — 3442 of 9328 rows |
| WARN | stale drift | Awards: 3958 of 9328 rows (42.43%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1429 of 5541 rows (25.79%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 16 stale awards are exact copies of a live one (RCJ reissued their ids): DE 10, AK 6 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 116 · 7–29 days 301 · 30+ days 1727 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 9328 |
| Events | 734 |
| Facilities | 9804 |
| Opportunities | 559 |
| Orgs | 5541 |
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
| Awards | 9328 | 5370 | 3958 | 42.43% |
| Orgs | 5541 | 4112 | 1429 | 25.79% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 116 |
| 7–29 days | 301 |
| 30+ days | 1727 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 3442 | 9328 | 36.9% |
| `Awards.federalAmount` | 0 | 9328 | 0.0% |
| `Awards.fiscalYear` | 1 | 9328 | 0.01% |
| `Awards.programDescription` | 335 | 9328 | 3.59% |
| `Awards.state` | 0 | 9328 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
