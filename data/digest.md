# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-10-19 (latest nightly health report)

## Last week (2026-10-12 → 2026-10-19)

**Nightly runs:** 7 of 7 reported (OK 1, WARN 6). Missed: none.

**Base** (compared with 2026-10-12):

| table | rows |
|---|---|
| Awards | 5227 → 4459 (-768, -15%) |
| Orgs | 2600 → 2771 (+171, +7%) |
| Opportunities | 443 → 459 (+16, +4%) |
| Events | 480 → 508 (+28, +6%) |

Stale awards 55.0% → 40.7% (-14.3pp); stale orgs 29.4% → 26.2% (-3.2pp); empty `activityType` 33.1% → 16.0% (-17.1pp).

**Shortlist:** 1214 → 1310 Orgs. Runs: 2026-10-19 +136/-0, 2026-10-19 +0/-42.

134 new; by state: TX 78, MN 19, NV 12, OK 4, DE 4, NC 4, WV 3, HI 3.

| top new | state | score |
|---|---|---|
| Hope Christian Health Center | NV | 103.4 |
| West Virginia Primary Care Association | WV | 98.8 |
| West Virginia University | WV | 87.9 |
| NYITCOM-Arkansas / Delta Population Health Institute | AR | 74.7 |
| Monongahela Valley Association of Health Centers | WV | 73.1 |
| NYITCOM-Arkansas (College of Osteopathic Medicine at Arkansas State University) | AR | 70.7 |
| Bluebonnet Trails Community MHMR Center | TX | 62.3 |
| Coryell County Memorial Hospital Authority | TX | 62.3 |
| Frontera Healthcare Network | TX | 62.3 |
| West Texas Centers For MHMR | TX | 62.3 |

38 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices (see linked list of awarded practices); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; CREOKS Mental Health Services, Inc. DBA CREOKS Health Services, Inc. … and 23 more.

**Changes** (excluding nightly and weekly automation):

- 2026-10-19 `ae0a93c` Shortlist re-run with duplicate guard and new exclusions - 2026-10-19 (Orgs:+0/-42 SORHS:+0/-0 SRHAS:+0/-0)
- 2026-10-19 `5cca9c4` Prune 1195 superseded award copies and re-record the health baseline
- 2026-10-19 `16291bf` Add exact-match award prune, shortlist duplicate guard, and weekly digest
- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h

## Last 2 weeks (2026-10-05 → 2026-10-19)

**Nightly runs:** 14 of 14 reported (OK 1, WARN 13). Missed: none.

**Base** (compared with 2026-10-05):

| table | rows |
|---|---|
| Awards | 4468 → 4459 (-9, -0%) |
| Orgs | 2438 → 2771 (+333, +14%) |
| Opportunities | 428 → 459 (+31, +7%) |
| Events | 446 → 508 (+62, +14%) |

Stale awards 38.5% → 40.7% (+2.2pp); stale orgs 13.1% → 26.2% (+13.0pp); empty `activityType` 31.9% → 16.0% (-15.9pp).

**Shortlist:** 1130 → 1310 Orgs. Runs: 2026-10-12 +84/-0, 2026-10-19 +136/-0, 2026-10-19 +0/-42.

216 new; by state: TX 83, MN 19, WV 13, NV 13, OK 10, NY 10, WY 9, AR 7.

| top new | state | score |
|---|---|---|
| Community Care of West Virginia (CCWV) | WV | 108.2 |
| Pioneers Medical Center | CO | 103.6 |
| Hope Christian Health Center | NV | 103.4 |
| Vandalia Health Broaddus Hospital | WV | 99.1 |
| West Virginia Primary Care Association | WV | 98.8 |
| Vandalia Health Mon Stonewall Jackson Memorial Hospital | WV | 89.9 |
| Vandalia Health Webster Memorial Hospital | WV | 89.9 |
| West Virginia University | WV | 87.9 |
| WVHIN | WV | 87.4 |
| Rural Specialty Care on Command | AR | 81.3 |

36 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 Rhode Island primary care practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; CREOKS Mental Health Services, Inc. DBA CREOKS Health Services, Inc.; Cancer Centers of Southwest Oklahoma LLC … and 21 more.

**Changes** (excluding nightly and weekly automation):

- 2026-10-19 `ae0a93c` Shortlist re-run with duplicate guard and new exclusions - 2026-10-19 (Orgs:+0/-42 SORHS:+0/-0 SRHAS:+0/-0)
- 2026-10-19 `5cca9c4` Prune 1195 superseded award copies and re-record the health baseline
- 2026-10-19 `16291bf` Add exact-match award prune, shortlist duplicate guard, and weekly digest
- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h
- 2026-10-12 `a64b70f` Document RCJ drift behind the base-health WARNs; correct shortlist scoring note

## Last 4 weeks (2026-09-21 → 2026-10-19)

**Nightly runs:** 27 of 28 reported (OK 1, WARN 26). Missed: 2026-10-01.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-09-21):

| table | rows |
|---|---|
| Awards | 3450 → 4459 (+1009, +29%) |
| Orgs | 2075 → 2771 (+696, +34%) |
| Opportunities | 407 → 459 (+52, +13%) |
| Events | 412 → 508 (+96, +23%) |

Stale awards 27.5% → 40.7% (+13.2pp); stale orgs 7.7% → 26.2% (+18.5pp); empty `activityType` 20.9% → 16.0% (-4.9pp).

**Shortlist:** 845 → 1310 Orgs. Runs: 2026-09-28 +64/-0, 2026-10-05 +249/-0, 2026-10-12 +84/-0, 2026-10-19 +136/-0, 2026-10-19 +0/-42.

524 new; by state: TX 120, CO 96, NY 53, OK 41, WV 32, AR 32, MN 25, RI 14.

| top new | state | score |
|---|---|---|
| La Red Health Center | DE | 136.8 |
| Minnie Hamilton Health Care Center | WV | 136.8 |
| Minnie Hamilton Health System | WV | 130.8 |
| Henrietta Johnson Medical Center | DE | 129.6 |
| Central Oklahoma Family Medical Center, Inc. | OK | 116.9 |
| CHANGE, Inc. | WV | 115.1 |
| Community Care of West Virginia (CCWV) | WV | 108.2 |
| Vandalia Health | WV | 107.2 |
| Pioneers Medical Center | CO | 103.6 |
| Hope Christian Health Center | NV | 103.4 |

59 dropped: 15 selected CAHs; 24 Alaska-based entities and organizations (see linked award notice); 32 projects (community organizations selected via RHTP); 85 Rhode Island Primary Care Practices; 85 primary care practices; 85 primary care practices (names in linked list per document); 85 primary care practices (not individually specified); 85 primary care practices (see awarded list); 85 primary care practices (see awarded practices list linked in document); 85 primary care practices in Rhode Island; 87 rural Georgia hospitals; Alabama EMS Treat-in-Place Pilot Program; Bond Community Health Center; Broward Community & Family Health Centers; Calhoun Liberty Hospital Association … and 44 more.

**Changes** (excluding nightly and weekly automation):

- 2026-10-19 `ae0a93c` Shortlist re-run with duplicate guard and new exclusions - 2026-10-19 (Orgs:+0/-42 SORHS:+0/-0 SRHAS:+0/-0)
- 2026-10-19 `5cca9c4` Prune 1195 superseded award copies and re-record the health baseline
- 2026-10-19 `16291bf` Add exact-match award prune, shortlist duplicate guard, and weekly digest
- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h
- 2026-10-12 `a64b70f` Document RCJ drift behind the base-health WARNs; correct shortlist scoring note
- 2026-10-02 `954df9f` Dedupe upsert payloads by key so a repeated RCJ row can't abort the sync
- 2026-10-01 `e8798ed` Gate the Orgs Salesforce segment on the hand-owned sfready checkbox
