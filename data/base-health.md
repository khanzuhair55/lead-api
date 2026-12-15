# Base health

Written by `check_base_health.py`, which runs after the nightly sync. Checks
field *contents*, not just that fields exist — see the module docstring for the
two incidents that motivated it.

**Last run:** 2026-12-15 08:05 UTC  
**Status:** WARN

## Checks

| severity | group | detail |
| --- | --- | --- |
| OK | state codes | 23008 values across 5 columns: shape, membership and name agreement all clean |
| OK | match keys | all keys present and unique across 5 columns (3 allowlisted keyless Orgs) |
| WARN | row counts | Awards: 4459 → 8240 (+85%) |
| WARN | row counts | Events: 508 → 704 (+39%) |
| WARN | row counts | Opportunities: 459 → 533 (+16%) |
| WARN | row counts | Orgs: 2771 → 4862 (+75%) |
| WARN | null rates | Awards.activityType: 16.01% → 34.7% empty (+18.7pp) — 2859 of 8240 rows |
| WARN | stale drift | Awards: 3682 of 8240 rows (44.68%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py |
| WARN | stale drift | Orgs: 1305 of 4862 rows (26.84%) not in this run's payload (baseline 725) — growing; consider prune_awards.py |
| OK | duplicate awards | no stale award is an exact copy of a live one |
| OK | awards gone | stale Awards by time missing from RCJ: 1–6 days 51 · 7–29 days 433 · 30+ days 1384 · before 2026-10-19 1814 |

## Row counts

| table | rows |
| --- | --- |
| Awards | 8240 |
| Events | 704 |
| Facilities | 9804 |
| Opportunities | 533 |
| Orgs | 4862 |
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
| Awards | 8240 | 4558 | 3682 | 44.68% |
| Orgs | 4862 | 3557 | 1305 | 26.84% |

## How long stale awards have been missing

Days since the sync last saw each stale award in RCJ's payload (`Awards.lastSeenInRCJ`). RCJ withdraws and republishes whole
states, so a short absence means little; a long one is evidence the
award is really gone. Tracking began 2026-10-19.

| missing for | awards |
| --- | --- |
| 1–6 days | 51 |
| 7–29 days | 433 |
| 30+ days | 1384 |
| before 2026-10-19 | 1814 |

## Null rates on scoring fields

| field | empty | total | rate |
| --- | --- | --- | --- |
| `Awards.activityType` | 2859 | 8240 | 34.7% |
| `Awards.federalAmount` | 0 | 8240 | 0.0% |
| `Awards.fiscalYear` | 1 | 8240 | 0.01% |
| `Awards.programDescription` | 315 | 8240 | 3.82% |
| `Awards.state` | 0 | 8240 | 0.0% |
| `SORHS.Contact Count` | 1 | 51 | 1.96% |
| `SORHS.Email` | 0 | 51 | 0.0% |
| `SRHAS.States Covered` | 0 | 39 | 0.0% |
| `States.abstractFitTier` | 0 | 50 | 0.0% |
| `States.mentionsRemoteMonitoring` | 0 | 50 | 0.0% |
| `States.mentionsRespiratory` | 0 | 50 | 0.0% |
