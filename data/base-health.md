# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-27 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 21816 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 7493 (+68%) |
| WARN | row counts | Events: 508 → 603 (+19%) |
| WARN | row counts | Opportunities: 459 → 511 (+11%) |
| WARN | row counts | Orgs: 2771 → 4417 (+59%) |
| WARN | null rates | Awards.activityType: 16.01% → 32.67% empty (+16.7pp) — 2448 of 7493 rows |
| WARN | stale drift | Awards: 3675 of 7493 rows (49.05%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1371 of 4417 rows (31.04%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| OK | duplicate awards | no stale award is an exact copy of a live one |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 308 · 7–29 days 1295 · 30+ days 258 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 7493 |
| Events | 603 |
| Facilities | 9804 |
| Opportunities | 511 |
| Orgs | 4417 |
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
| Awards | 7493 | 3818 | 3675 | 49.05% |
| Orgs | 4417 | 3046 | 1371 | 31.04% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 308 |
| 7–29 days | 1295 |
| 30+ days | 258 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2448 | 7493 | 32.67% |
| `Awards.federalAmount` | 0 | 7493 | 0.0% |
| `Awards.fiscalYear` | 0 | 7493 | 0.0% |
| `Awards.programDescription` | 314 | 7493 | 4.19% |
| `Awards.state` | 0 | 7493 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
