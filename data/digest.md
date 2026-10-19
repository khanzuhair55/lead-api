# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-10-19 (latest nightly health report)

## Last week (2026-10-12 → 2026-10-19)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-10-12):

| table | rows |
|---|---|
| Awards | 5227 → 5654 (+427, +8%) |
| Orgs | 2600 → 2771 (+171, +7%) |
| Opportunities | 443 → 459 (+16, +4%) |
| Events | 480 → 507 (+27, +6%) |

Stale awards 55.0% → 53.2% (-1.8pp); stale orgs 29.4% → 26.2% (-3.2pp); empty `activityType` 33.1% → 30.6% (-2.5pp).

**Shortlist:** 1214 → 1350 Orgs. Runs: 2026-10-19 +136/-0.

136 new; by state: TX 80, MN 19, NV 12, OK 4, DE 4, NC 4, WV 3, HI 3.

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
| Mid Coast Medical Center - Bellville | TX | 62.3 |

**Changes** (excluding nightly and weekly automation):

- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h

## Last 2 weeks (2026-10-05 → 2026-10-19)

**Nightly runs:** 14 of 14 reported (WARN 14). Missed: none.

**Base** (compared with 2026-10-05):

| table | rows |
|---|---|
| Awards | 4468 → 5654 (+1186, +27%) |
| Orgs | 2438 → 2771 (+333, +14%) |
| Opportunities | 428 → 459 (+31, +7%) |
| Events | 446 → 507 (+61, +14%) |

Stale awards 38.5% → 53.2% (+14.8pp); stale orgs 13.1% → 26.2% (+13.0pp); empty `activityType` 31.9% → 30.6% (-1.2pp).

**Shortlist:** 1130 → 1350 Orgs. Runs: 2026-10-12 +84/-0, 2026-10-19 +136/-0.

220 new; by state: TX 85, MN 19, WV 14, NV 13, OK 10, NY 10, WY 9, AR 7.

| top new | state | score |
|---|---|---|
| Community Care of West Virginia (CCWV) | WV | 108.2 |
| Pioneers Medical Center | CO | 103.6 |
| Hope Christian Health Center | NV | 103.4 |
| Vandalia Health Broaddus Hospital | WV | 99.1 |
| West Virginia Primary Care Association | WV | 98.8 |
| Vandalia Health Mon Stonewall Jackson Memorial Hospital | WV | 89.9 |
| Vandalia Health Webster Memorial Hospital | WV | 89.9 |
| Various West Virginia rural hospitals and providers | WV | 89.4 |
| West Virginia University | WV | 87.9 |
| WVHIN | WV | 87.4 |

**Changes** (excluding nightly and weekly automation):

- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h
- 2026-10-12 `a64b70f` Document RCJ drift behind the base-health WARNs; correct shortlist scoring note

## Last 4 weeks (2026-09-21 → 2026-10-19)

**Nightly runs:** 27 of 28 reported (WARN 27). Missed: 2026-10-01.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-09-21):

| table | rows |
|---|---|
| Awards | 3450 → 5654 (+2204, +64%) |
| Orgs | 2075 → 2771 (+696, +34%) |
| Opportunities | 407 → 459 (+52, +13%) |
| Events | 412 → 507 (+95, +23%) |

Stale awards 27.5% → 53.2% (+25.7pp); stale orgs 7.7% → 26.2% (+18.5pp); empty `activityType` 20.9% → 30.6% (+9.7pp).

**Shortlist:** 845 → 1350 Orgs. Runs: 2026-09-28 +64/-0, 2026-10-05 +249/-0, 2026-10-12 +84/-0, 2026-10-19 +136/-0.

533 new; by state: TX 123, CO 96, NY 53, OK 43, WV 33, AR 32, MN 25, RI 16.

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

28 dropped: Bond Community Health Center; Broward Community & Family Health Centers; Calhoun Liberty Hospital Association; Calhoun-Liberty Hospital; Central Florida Health Care; CommunityHealth IT; Complete Care Management Services ACO; Empowerq Health Care; Escambia Community Clinics (Community Health Northwest Florida); Florida Agricultural and Mechanical University; Florida Community Health Centers; Florida State University; Holmes County Hospital Corporation (Doctors Memorial Hospital); MCR Health; Madison County Hospital Health System … and 13 more.

**Changes** (excluding nightly and weekly automation):

- 2026-10-13 `194f05e` Push 65 Michigan RHC outreach targets to Salesforce as Leads
- 2026-10-13 `5611163` Record one-off FL Orgs push to Salesforce outside the sfready gate
- 2026-10-13 `5e9e905` Add export of all 210 Michigan RHC targets from Facilities
- 2026-10-13 `6bf4018` Document Facilities.orgType rename and MI RHC bulk Target
- 2026-10-13 `f351219` Fix silent no-op Airtable timeout that hung the nightly sync for 8.5h
- 2026-10-12 `a64b70f` Document RCJ drift behind the base-health WARNs; correct shortlist scoring note
- 2026-10-02 `954df9f` Dedupe upsert payloads by key so a repeated RCJ row can't abort the sync
- 2026-10-01 `e8798ed` Gate the Orgs Salesforce segment on the hand-owned sfready checkbox

## Current warnings

- row counts: Awards: 1841 → 5654 (+207%)
- row counts: Events: 328 → 507 (+55%)
- row counts: Opportunities: 369 → 459 (+24%)
- row counts: Orgs: 1271 → 2771 (+118%)
- null rates: Awards.activityType: 11.62% → 30.65% empty (+19.0pp) — 1733 of 5654 rows
