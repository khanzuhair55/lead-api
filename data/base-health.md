# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-02 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 22182 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7692 (+73%) |
| WARN | row counts | Events: 508 → 613 (+21%) |
| WARN | row counts | Opportunities: 459 → 518 (+13%) |
| WARN | row counts | Orgs: 2771 → 4584 (+65%) |
| WARN | null rates | Awards.activityType: 16.01% → 33.84% empty (+17.8pp) — 2603 of 7692 rows |
| WARN | stale drift | Awards: 3604 of 7692 rows (46.85%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1319 of 4584 rows (28.77%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| OK | duplicate awards | no stale award is an exact copy of a live one |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 59 · 7–29 days 734 · 30+ days 997 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7692 |
| Events | 613 |
| Facilities | 9804 |
| Opportunities | 518 |
| Orgs | 4584 |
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
| Awards | 7692 | 4088 | 3604 | 46.85% |
| Orgs | 4584 | 3265 | 1319 | 28.77% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 59 |
| 7–29 days | 734 |
| 30+ days | 997 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2603 | 7692 | 33.84% |
| `Awards.federalAmount` | 0 | 7692 | 0.0% |
| `Awards.fiscalYear` | 0 | 7692 | 0.0% |
| `Awards.programDescription` | 314 | 7692 | 4.08% |
| `Awards.state` | 0 | 7692 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
