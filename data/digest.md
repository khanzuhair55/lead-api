# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-11-09 (latest nightly health report)

## Last week (2026-11-02 → 2026-11-09)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-11-02):

| table | rows |
|---|---|
| Awards | 4840 → 6106 (+1266, +26%) |
| Orgs | 2974 → 3626 (+652, +22%) |
| Opportunities | 479 → 483 (+4, +1%) |
| Events | 533 → 565 (+32, +6%) |

Stale awards 43.7% → 47.3% (+3.7pp); stale orgs 28.4% → 29.3% (+1.0pp); empty `activityType` 15.0% → 23.3% (+8.4pp).

**Shortlist:** 1459 → 1988 Orgs. Runs: 2026-11-09 +530/-1.

530 new; by state: TX 219, NV 88, MI 67, MD 37, MO 36, WV 24, WA 15, OK 11.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Charleston Area Medical Center (under Vandalia Health) | WV | 99.2 |
| Broaddus Hospital (under Vandalia Health) | WV | 99.1 |
| Spotted Owl | WV | 95.6 |
| West Virginia United Health System | WV | 92 |
| IBM | WV | 88.5 |

1 dropped: Seminole Hospital District of Gaines County, Texas.

## Last 2 weeks (2026-10-26 → 2026-11-09)

**Nightly runs:** 11 of 14 reported (WARN 11). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-26):

| table | rows |
|---|---|
| Awards | 4749 → 6106 (+1357, +29%) |
| Orgs | 2943 → 3626 (+683, +23%) |
| Opportunities | 471 → 483 (+12, +3%) |
| Events | 521 → 565 (+44, +8%) |

Stale awards 41.0% → 47.3% (+6.4pp); stale orgs 25.6% → 29.3% (+3.7pp); empty `activityType` 15.0% → 23.3% (+8.3pp).

**Shortlist:** 1436 → 1988 Orgs. Runs: 2026-11-02 +24/-1, 2026-11-09 +530/-1.

554 new; by state: TX 223, NV 88, MI 67, MD 37, MO 37, WV 25, WA 15, OK 11.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Charleston Area Medical Center (under Vandalia Health) | WV | 99.2 |
| Broaddus Hospital (under Vandalia Health) | WV | 99.1 |
| Spotted Owl | WV | 95.6 |
| West Virginia United Health System | WV | 92 |
| IBM | WV | 88.5 |

2 dropped: Palo Pinto County Hospital District; Seminole Hospital District of Gaines County, Texas.

## Last 4 weeks (2026-10-12 → 2026-11-09)

**Nightly runs:** 25 of 28 reported (OK 3, WARN 22). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-12):

| table | rows |
|---|---|
| Awards | 5227 → 6106 (+879, +17%) |
| Orgs | 2600 → 3626 (+1026, +39%) |
| Opportunities | 443 → 483 (+40, +9%) |
| Events | 480 → 565 (+85, +18%) |

Stale awards 55.0% → 47.3% (-7.7pp); stale orgs 29.4% → 29.3% (-0.1pp); empty `activityType` 33.1% → 23.3% (-9.8pp).

**Shortlist:** 1214 → 1988 Orgs. Runs: 2026-10-19 +136/-0, 2026-10-19 +0/-42, 2026-10-26 +130/-0, 2026-11-02 +24/-1, 2026-11-09 +530/-1.

815 new; by state: TX 304, NV 99, CA 89, MI 73, MD 44, MO 38, WV 28, OK 24.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| West Virginia United (WVU) Health System | WV | 124.2 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Charleston Area Medical Center (under Vandalia Health) | WV | 99.2 |
| Broaddus Hospital (under Vandalia Health) | WV | 99.1 |
| Monongahela Valley Association of Health Centers | WV | 96.1 |
| Spotted Owl | WV | 95.6 |

41 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices (see linked list of awarded practices); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; CREOKS Mental Health Services, Inc. DBA CREOKS Health Services, Inc. … and 26 more.

**Changes** (excluding nightly and weekly automation):

- 2026-10-19 `88dd8eb` Add docs/OPERATIONS.md and point the README's operations sections at it
- 2026-10-19 `2160eed` Correct .env.example: AIRTABLE_TARGETS_BASE_ID is unused
- 2026-10-19 `a91fca8` Rewrite README around the end-to-end pipeline
- 2026-10-19 `aa8649c` Add root forwarders for the two scripts cron calls
- 2026-10-19 `dc3c152` Organise the repo into scripts/, docs/ and data subfolders
- 2026-10-19 `068c723` Keep the reports branch to report files only
- 2026-10-19 `a1358f4` Close out the RCJ drift review with what was actually done
- 2026-10-19 `383993b` Commit generated reports to a separate `reports` branch, not main
- 2026-10-19 `9da19da` Track how long stale awards have been gone, and check nightly for duplicates
- 2026-10-19 `719ce4b` Prune 1195 superseded award copies and re-record the health baseline
- 2026-10-19 `531e2f2` Add exact-match award prune, shortlist duplicate guard, and weekly digest
- 2026-10-13 `a9f7e86` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `a0e5bec` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `2f6b1e5` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `1c58312` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `e3c0240` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h

## Current warnings

- row counts: Awards: 4459 → 6106 (+37%)
- row counts: Events: 508 → 565 (+11%)
- row counts: Orgs: 2771 → 3626 (+31%)
- null rates: Awards.activityType: 16.01% → 23.32% empty (+7.3pp) — 1424 of 6106 rows
- stale drift: Awards: 2889 of 6106 rows (47.31%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1063 of 3626 rows (29.32%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
- duplicate awards: 3 stale awards are exact copies of a live one (RCJ reissued their ids): DE 2, KS 1 — review `prune_awards.py --generate`, then --apply
