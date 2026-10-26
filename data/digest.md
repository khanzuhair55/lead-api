# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-10-26 (latest nightly health report)

## Last week (2026-10-19 → 2026-10-26)

**Nightly runs:** 7 of 7 reported (OK 2, WARN 5). Missed: none.

**Base** (compared with 2026-10-19):

| table | rows |
|---|---|
| Awards | 4459 → 4749 (+290, +7%) |
| Orgs | 2771 → 2943 (+172, +6%) |
| Opportunities | 459 → 471 (+12, +3%) |
| Events | 508 → 521 (+13, +3%) |

Stale awards 40.7% → 41.0% (+0.3pp); stale orgs 26.2% → 25.6% (-0.5pp); empty `activityType` 16.0% → 15.0% (-1.0pp).

**Shortlist:** 1310 → 1436 Orgs. Runs: 2026-10-26 +130/-0.

130 new; by state: CA 83, OK 9, MD 7, MI 5, KS 5, ID 5, FL 4, DE 3.

| top new | state | score |
|---|---|---|
| West Virginia United (WVU) Health System | WV | 124.2 |
| Access Health Inc. | MI | 76.2 |
| Augusta Family Practice | KS | 74.2 |
| American Indian Health & Family Services of SE MI INC | MI | 70.3 |
| WVU Health System | WV | 68.2 |
| Guidehouse | FL | 67 |
| John C. Fremont Healthcare District | CA | 63.9 |
| Michigan Health & Hospital Association | MI | 63.7 |
| Citizen's Foundations (Citizens Health) | KS | 63.1 |
| AllWays Community Health Center | KS | 62.2 |

4 dropped: Hope Christian Health Center; La Red Health Center; West Virginia Primary Care Association; West Virginia University.

## Last 2 weeks (2026-10-12 → 2026-10-26)

**Nightly runs:** 14 of 14 reported (OK 3, WARN 11). Missed: none.

**Base** (compared with 2026-10-12):

| table | rows |
|---|---|
| Awards | 5227 → 4749 (-478, -9%) |
| Orgs | 2600 → 2943 (+343, +13%) |
| Opportunities | 443 → 471 (+28, +6%) |
| Events | 480 → 521 (+41, +9%) |

Stale awards 55.0% → 41.0% (-14.0pp); stale orgs 29.4% → 25.6% (-3.8pp); empty `activityType` 33.1% → 15.0% (-18.1pp).

**Shortlist:** 1214 → 1436 Orgs. Runs: 2026-10-19 +136/-0, 2026-10-19 +0/-42, 2026-10-26 +130/-0.

261 new; by state: CA 83, TX 81, MN 19, OK 13, NV 11, DE 7, MD 7, MI 6.

| top new | state | score |
|---|---|---|
| West Virginia United (WVU) Health System | WV | 124.2 |
| Access Health Inc. | MI | 76.2 |
| NYITCOM-Arkansas / Delta Population Health Institute | AR | 74.7 |
| Augusta Family Practice | KS | 74.2 |
| Monongahela Valley Association of Health Centers | WV | 73.1 |
| NYITCOM-Arkansas (College of Osteopathic Medicine at Arkansas State University) | AR | 70.7 |
| American Indian Health & Family Services of SE MI INC | MI | 70.3 |
| WVU Health System | WV | 68.2 |
| Guidehouse | FL | 67 |
| John C. Fremont Healthcare District | CA | 63.9 |

39 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices (see linked list of awarded practices); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; CREOKS Mental Health Services, Inc. DBA CREOKS Health Services, Inc. … and 24 more.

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

## Last 4 weeks (2026-09-28 → 2026-10-26)

**Nightly runs:** 27 of 28 reported (OK 3, WARN 24). Missed: 2026-10-01.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-09-28):

| table | rows |
|---|---|
| Awards | 3815 → 4749 (+934, +24%) |
| Orgs | 2150 → 2943 (+793, +37%) |
| Opportunities | 414 → 471 (+57, +14%) |
| Events | 431 → 521 (+90, +21%) |

Stale awards 33.0% → 41.0% (+8.0pp); stale orgs 9.1% → 25.6% (+16.6pp); empty `activityType` 25.5% → 15.0% (-10.5pp).

**Shortlist:** 909 → 1436 Orgs. Runs: 2026-10-05 +249/-0, 2026-10-12 +84/-0, 2026-10-19 +136/-0, 2026-10-19 +0/-42, 2026-10-26 +130/-0.

589 new; by state: TX 123, CO 95, CA 84, NY 53, OK 47, WV 30, MN 19, RI 15.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health Care Center | WV | 136.8 |
| Minnie Hamilton Health System | WV | 130.8 |
| West Virginia United (WVU) Health System | WV | 124.2 |
| Central Oklahoma Family Medical Center, Inc. | OK | 116.9 |
| Community Care of West Virginia (CCWV) | WV | 108.2 |
| Vandalia Health | WV | 107.2 |
| Pioneers Medical Center | CO | 103.6 |
| Community Care of West Virginia | WV | 102.6 |
| Midwest Wellness and Wound Care, LLC | OK | 102 |
| Vandalia Health Broaddus Hospital | WV | 99.1 |

62 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; Bond Community Health Center; Broward Community & Family Health Centers … and 47 more.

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
- 2026-10-02 `91f6783` Dedupe upsert payloads by key so a repeated RCJ row can't abort the sync
- 2026-10-01 `184a273` Gate the Orgs Salesforce segment on the hand-owned sfready checkbox

## Current warnings

- duplicate awards: 3 stale awards are exact copies of a live one (RCJ reissued their ids): KS 3 — review `prune_awards.py --generate`, then --apply
