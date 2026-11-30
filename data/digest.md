# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-11-30 (latest nightly health report)

## Last week (2026-11-23 → 2026-11-30)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-11-23):

| table | rows |
|---|---|
| Awards | 7245 → 7529 (+284, +4%) |
| Orgs | 4302 → 4449 (+147, +3%) |
| Opportunities | 504 → 514 (+10, +2%) |
| Events | 591 → 603 (+12, +2%) |

Stale awards 50.1% → 49.1% (-0.9pp); stale orgs 32.5% → 31.2% (-1.3pp); empty `activityType` 31.5% → 32.8% (+1.3pp).

**Shortlist:** 2324 → 2387 Orgs. Runs: 2026-11-30 +63/-0.

63 new; by state: SC 12, DE 12, ND 12, WV 8, KS 6, OH 2, MN 2, CO 2.

| top new | state | score |
|---|---|---|
| Robert C. Byrd Clinic | WV | 140.1 |
| Boone Memorial Hospital | WV | 135.8 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| Presbyterian College | SC | 117.5 |
| Careteam Plus | SC | 109.7 |
| Expand Remote Patient Monitoring (RPM) & Assistive Technology | SC | 102.9 |
| West Virginia School of Osteopathic Medicine (WVSOM) - WISH program | WV | 96.3 |
| Delaware Federally Qualified Health Centers | DE | 95.2 |
| Save the Children | WV | 87.8 |
| Modernize Health IT Infrastructure | SC | 78.6 |

## Last 2 weeks (2026-11-16 → 2026-11-30)

**Nightly runs:** 14 of 14 reported (WARN 14). Missed: none.

**Base** (compared with 2026-11-16):

| table | rows |
|---|---|
| Awards | 7173 → 7529 (+356, +5%) |
| Orgs | 4201 → 4449 (+248, +6%) |
| Opportunities | 497 → 514 (+17, +3%) |
| Events | 574 → 603 (+29, +5%) |

Stale awards 45.5% → 49.1% (+3.6pp); stale orgs 27.0% → 31.2% (+4.2pp); empty `activityType` 32.6% → 32.8% (+0.2pp).

**Shortlist:** 2167 → 2387 Orgs. Runs: 2026-11-17 +115/-0, 2026-11-23 +42/-0, 2026-11-30 +63/-0.

220 new; by state: NC 51, IN 17, DE 16, MO 13, WV 12, SC 12, ND 12, OK 10.

| top new | state | score |
|---|---|---|
| Robert C. Byrd Clinic | WV | 140.1 |
| Boone Memorial Hospital | WV | 135.8 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |
| Presbyterian College | SC | 117.5 |
| Careteam Plus | SC | 109.7 |
| Expand Remote Patient Monitoring (RPM) & Assistive Technology | SC | 102.9 |
| West Virginia University (WVU) Medicine | WV | 101.6 |
| Bring Providers Community Care of West Virginia | WV | 101.2 |
| UVA Health | VA | 99.2 |

**Changes** (excluding nightly and weekly automation):

- 2026-11-23 `8caa5e2` Point CLAUDE.md at the renamed GitHub repo (lead-api)
- 2026-11-23 `88d0a5a` Push Florida's 53 Firefighter I & II academies to Salesforce as Leads
- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Last 4 weeks (2026-11-02 → 2026-11-30)

**Nightly runs:** 28 of 28 reported (WARN 28). Missed: none.

**Base** (compared with 2026-11-02):

| table | rows |
|---|---|
| Awards | 4840 → 7529 (+2689, +56%) |
| Orgs | 2974 → 4449 (+1475, +50%) |
| Opportunities | 479 → 514 (+35, +7%) |
| Events | 533 → 603 (+70, +13%) |

Stale awards 43.7% → 49.1% (+5.5pp); stale orgs 28.4% → 31.2% (+2.9pp); empty `activityType` 15.0% → 32.8% (+17.9pp).

**Shortlist:** 1459 → 2387 Orgs. Runs: 2026-11-09 +530/-1, 2026-11-16 +185/-6, 2026-11-17 +115/-0, 2026-11-23 +42/-0, 2026-11-30 +63/-0.

935 new; by state: TX 221, NV 88, MD 88, MI 68, NC 65, WV 61, MO 50, ND 30.

| top new | state | score |
|---|---|---|
| Robert C. Byrd Clinic | WV | 140.1 |
| Boone Memorial Hospital | WV | 135.8 |
| West Virginia United Health System | WV | 130.2 |
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| Community Health IT | ND | 120.6 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |
| Presbyterian College | SC | 117.5 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |

7 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; Seminole Hospital District of Gaines County, Texas; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

**Changes** (excluding nightly and weekly automation):

- 2026-11-23 `8caa5e2` Point CLAUDE.md at the renamed GitHub repo (lead-api)
- 2026-11-23 `88d0a5a` Push Florida's 53 Firefighter I & II academies to Salesforce as Leads
- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Current warnings

- row counts: Awards: 4459 → 7529 (+69%)
- row counts: Events: 508 → 603 (+19%)
- row counts: Opportunities: 459 → 514 (+12%)
- row counts: Orgs: 2771 → 4449 (+61%)
- null rates: Awards.activityType: 16.01% → 32.81% empty (+16.8pp) — 2470 of 7529 rows
- stale drift: Awards: 3698 of 7529 rows (49.12%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1389 of 4449 rows (31.22%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
