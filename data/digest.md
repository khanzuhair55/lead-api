# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-11-02 (latest nightly health report)

## Last week (2026-10-26 → 2026-11-02)

**Nightly runs:** 4 of 7 reported (WARN 4). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-26):

| table | rows |
|---|---|
| Awards | 4749 → 4840 (+91, +2%) |
| Orgs | 2943 → 2974 (+31, +1%) |
| Opportunities | 471 → 479 (+8, +2%) |
| Events | 521 → 533 (+12, +2%) |

Stale awards 41.0% → 43.7% (+2.7pp); stale orgs 25.6% → 28.4% (+2.7pp); empty `activityType` 15.0% → 15.0% (-0.1pp).

**Shortlist:** 1436 → 1459 Orgs. Runs: 2026-11-02 +24/-1.

24 new; by state: SD 7, CA 5, TX 4, NH 3, CO 2, WV 1, MO 1, UT 1.

| top new | state | score |
|---|---|---|
| Charleston Area Medical Center | WV | 87.8 |
| TYLER COUNTY HOSPITAL DISTRICT | TX | 63.6 |
| Preferred Hospital Leasing Van Horn Inc. | TX | 63.3 |
| Preferred Hospital Leasing Incorporated | TX | 63.2 |
| PALO PINTO COUNTY HOSPITAL DISTRICT | TX | 62.9 |
| EHR Modernization Grants (Budget Period 1) | CA | 61.8 |
| Colorado Health Institute (CHI) | CO | 56 |
| Accelerator Partners (Budget Period 1) | CA | 54.5 |
| Mathematica | CO | 51.9 |
| Huron Regional Medical Center | SD | 50.6 |

1 dropped: Palo Pinto County Hospital District.

## Last 2 weeks (2026-10-19 → 2026-11-02)

**Nightly runs:** 11 of 14 reported (OK 2, WARN 9). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-19):

| table | rows |
|---|---|
| Awards | 4459 → 4840 (+381, +9%) |
| Orgs | 2771 → 2974 (+203, +7%) |
| Opportunities | 459 → 479 (+20, +4%) |
| Events | 508 → 533 (+25, +5%) |

Stale awards 40.7% → 43.7% (+3.0pp); stale orgs 26.2% → 28.4% (+2.2pp); empty `activityType` 16.0% → 15.0% (-1.1pp).

**Shortlist:** 1310 → 1459 Orgs. Runs: 2026-10-26 +130/-0, 2026-11-02 +24/-1.

154 new; by state: CA 88, OK 9, TX 7, SD 7, MD 7, MI 5, KS 5, ID 5.

| top new | state | score |
|---|---|---|
| West Virginia United (WVU) Health System | WV | 124.2 |
| Charleston Area Medical Center | WV | 87.8 |
| Access Health Inc. | MI | 76.2 |
| Augusta Family Practice | KS | 74.2 |
| American Indian Health & Family Services of SE MI INC | MI | 70.3 |
| WVU Health System | WV | 68.2 |
| Guidehouse | FL | 67 |
| John C. Fremont Healthcare District | CA | 63.9 |
| Michigan Health & Hospital Association | MI | 63.7 |
| TYLER COUNTY HOSPITAL DISTRICT | TX | 63.6 |

5 dropped: Hope Christian Health Center; La Red Health Center; Palo Pinto County Hospital District; West Virginia Primary Care Association; West Virginia University.

## Last 4 weeks (2026-10-05 → 2026-11-02)

**Nightly runs:** 25 of 28 reported (OK 3, WARN 22). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-05):

| table | rows |
|---|---|
| Awards | 4468 → 4840 (+372, +8%) |
| Orgs | 2438 → 2974 (+536, +22%) |
| Opportunities | 428 → 479 (+51, +12%) |
| Events | 446 → 533 (+87, +20%) |

Stale awards 38.5% → 43.7% (+5.2pp); stale orgs 13.1% → 28.4% (+15.2pp); empty `activityType` 31.9% → 15.0% (-16.9pp).

**Shortlist:** 1130 → 1459 Orgs. Runs: 2026-10-12 +84/-0, 2026-10-19 +136/-0, 2026-10-19 +0/-42, 2026-10-26 +130/-0, 2026-11-02 +24/-1.

367 new; by state: TX 90, CA 88, OK 19, MN 19, WV 14, NV 12, SD 12, MI 11.

| top new | state | score |
|---|---|---|
| West Virginia United (WVU) Health System | WV | 124.2 |
| Community Care of West Virginia (CCWV) | WV | 108.2 |
| Pioneers Medical Center | CO | 103.6 |
| Vandalia Health Broaddus Hospital | WV | 99.1 |
| Vandalia Health Mon Stonewall Jackson Memorial Hospital | WV | 89.9 |
| Vandalia Health Webster Memorial Hospital | WV | 89.9 |
| Charleston Area Medical Center | WV | 87.8 |
| WVHIN | WV | 87.4 |
| Rural Specialty Care on Command | AR | 81.3 |
| Community Health Centers of Arkansas Inc. | AR | 79.9 |

38 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; CREOKS Mental Health Services, Inc. DBA CREOKS Health Services, Inc.; Cancer Centers of Southwest Oklahoma LLC … and 23 more.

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
- 2026-10-12 `0bc32f0` Document RCJ drift behind the base-health WARNs; correct shortlist scoring note

## Current warnings

- stale drift: Awards: 2113 of 4840 rows (43.66%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 843 of 2974 rows (28.35%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
- duplicate awards: 7 stale awards are exact copies of a live one (RCJ reissued their ids): KS 4, DE 2, UT 1 — review `prune_awards.py --generate`, then --apply
