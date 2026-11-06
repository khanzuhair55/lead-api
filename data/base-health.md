# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-11-06 08:04 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 19509 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 6035 (+35%) |
| WARN | row counts | Events: 508 → 560 (+10%) |
| WARN | row counts | Orgs: 2771 → 3568 (+29%) |
| WARN | null rates | Awards.activityType: 16.01% → 23.56% empty (+7.5pp) — 1422 of 6035 rows |
| WARN | stale drift | Awards: 2883 of 6035 rows (47.77%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1061 of 3568 rows (29.74%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| WARN | duplicate awards | 3 stale awards are exact copies of a live one (RCJ reissued their ids): DE 2, KS 1 — review `prune_awards.py --generate`, then --apply |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 786 · 7–29 days 283 · 30+ days 0 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 6035 |
| Events | 560 |
| Facilities | 9804 |
| Opportunities | 482 |
| Orgs | 3568 |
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
| Awards | 6035 | 3152 | 2883 | 47.77% |
| Orgs | 3568 | 2507 | 1061 | 29.74% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 786 |
| 7–29 days | 283 |
| 30+ days | 0 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 1422 | 6035 | 23.56% |
| `Awards.federalAmount` | 0 | 6035 | 0.0% |
| `Awards.fiscalYear` | 0 | 6035 | 0.0% |
| `Awards.programDescription` | 314 | 6035 | 5.2% |
| `Awards.state` | 0 | 6035 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
