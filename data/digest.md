# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-12-14 (latest nightly health report)

## Last week (2026-12-07 → 2026-12-14)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-12-07):

| table | rows |
|---|---|
| Awards | 8049 → 8205 (+156, +2%) |
| Orgs | 4729 → 4832 (+103, +2%) |
| Opportunities | 522 → 531 (+9, +2%) |
| Events | 659 → 700 (+41, +6%) |

Stale awards 45.3% → 44.8% (-0.5pp); stale orgs 27.1% → 26.8% (-0.3pp); empty `activityType` 35.1% → 34.6% (-0.5pp).

**Shortlist:** 2549 → 2607 Orgs. Runs: 2026-12-14 +58/-0.

58 new; by state: ME 16, WV 9, SD 8, CT 8, TN 4, WY 3, NH 3, VA 2.

| top new | state | score |
|---|---|---|
| Williamson Memorial | WV | 150.7 |
| Appalachian Healthy Aging at Home Initiative | WV | 115.3 |
| McDowell County Commission on Aging (MCCOA) | WV | 101.7 |
| Central Maine Highland Fire & EMS District 1 | ME | 89.8 |
| McDowell County Commission on Aging | WV | 87.9 |
| West Virginia University Institute for Community and Rural Health | WV | 87.7 |
| MAHA Center | WV | 87.5 |
| Williamson Memorial Hospital | VA | 86.7 |
| Emergency Medical Services (EMS) grant recipients (25 projects) | SD | 84.6 |
| Lincoln Emergency Medical Services | WV | 79.7 |

**Changes** (excluding nightly and weekly automation):

- 2026-12-10 `5fa8855` Research the Top 50 academies and FL 50+ departments: buyers, inboxes, email checks
- 2026-12-09 `5fa541a` Research the Top 50 academies and FL 50+ departments; queue refunds past the daily limit
- 2026-12-09 `b8ff712` Build the Top 50 FF I & II academy and Florida 50+ career department prospect lists

## Last 2 weeks (2026-11-30 → 2026-12-14)

**Nightly runs:** 12 of 14 reported (WARN 12). Missed: 2026-12-01, 2026-12-06.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-30):

| table | rows |
|---|---|
| Awards | 7529 → 8205 (+676, +9%) |
| Orgs | 4449 → 4832 (+383, +9%) |
| Opportunities | 514 → 531 (+17, +3%) |
| Events | 603 → 700 (+97, +16%) |

Stale awards 49.1% → 44.8% (-4.3pp); stale orgs 31.2% → 26.8% (-4.4pp); empty `activityType` 32.8% → 34.6% (+1.8pp).

**Shortlist:** 2387 → 2607 Orgs. Runs: 2026-12-07 +165/-3, 2026-12-14 +58/-0.

223 new; by state: SC 48, KY 41, OH 31, WI 25, ME 17, WV 14, CT 9, SD 8.

| top new | state | score |
|---|---|---|
| Williamson Memorial | WV | 150.7 |
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Self Regional Healthcare (Lakelands Region AI RPM) | SC | 118.3 |
| WVU Research Corporation | WV | 115.7 |
| West Virginia University (WVU) Research Corporation | WV | 115.7 |
| Appalachian Healthy Aging at Home Initiative | WV | 115.3 |
| Lake City Family Medicine, LLC (DBA Family Medicine Associates, LLC) | SC | 104 |

3 dropped: Healistic Woundcare Management Group; Prisma Health-Upstate; University of Delaware - Department of Plant and Soil Sciences.

**Changes** (excluding nightly and weekly automation):

- 2026-12-10 `5fa8855` Research the Top 50 academies and FL 50+ departments: buyers, inboxes, email checks
- 2026-12-09 `5fa541a` Research the Top 50 academies and FL 50+ departments; queue refunds past the daily limit
- 2026-12-09 `b8ff712` Build the Top 50 FF I & II academy and Florida 50+ career department prospect lists
- 2026-12-01 `8930f1a` Add a 25-column marketing CSV mapped to Salesforce Lead fields; drop lead notes
- 2026-12-01 `1c9d3e5` Document Firecrawl use for lead enrichment in docs/FIRECRAWL.md
- 2026-12-01 `205c276` Enrich the 100 fire leads for marketing: registry, grants, buyers, email checks

## Last 4 weeks (2026-11-16 → 2026-12-14)

**Nightly runs:** 26 of 28 reported (WARN 26). Missed: 2026-12-01, 2026-12-06.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-16):

| table | rows |
|---|---|
| Awards | 7173 → 8205 (+1032, +14%) |
| Orgs | 4201 → 4832 (+631, +15%) |
| Opportunities | 497 → 531 (+34, +7%) |
| Events | 574 → 700 (+126, +22%) |

Stale awards 45.5% → 44.8% (-0.8pp); stale orgs 27.0% → 26.8% (-0.1pp); empty `activityType` 32.6% → 34.6% (+2.0pp).

**Shortlist:** 2167 → 2607 Orgs. Runs: 2026-11-17 +115/-0, 2026-11-23 +42/-0, 2026-11-30 +63/-0, 2026-12-07 +165/-3, 2026-12-14 +58/-0.

442 new; by state: SC 60, NC 51, KY 41, WI 34, OH 33, WV 26, DE 19, IN 19.

| top new | state | score |
|---|---|---|
| Williamson Memorial | WV | 150.7 |
| Careteam Plus | SC | 148.7 |
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Boone Memorial Hospital | WV | 135.8 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| Presbyterian College | SC | 120.5 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |

2 dropped: Healistic Woundcare Management Group; Prisma Health-Upstate.

**Changes** (excluding nightly and weekly automation):

- 2026-12-10 `5fa8855` Research the Top 50 academies and FL 50+ departments: buyers, inboxes, email checks
- 2026-12-09 `5fa541a` Research the Top 50 academies and FL 50+ departments; queue refunds past the daily limit
- 2026-12-09 `b8ff712` Build the Top 50 FF I & II academy and Florida 50+ career department prospect lists
- 2026-12-01 `8930f1a` Add a 25-column marketing CSV mapped to Salesforce Lead fields; drop lead notes
- 2026-12-01 `1c9d3e5` Document Firecrawl use for lead enrichment in docs/FIRECRAWL.md
- 2026-12-01 `205c276` Enrich the 100 fire leads for marketing: registry, grants, buyers, email checks
- 2026-11-23 `8caa5e2` Point CLAUDE.md at the renamed GitHub repo (lead-api)
- 2026-11-23 `88d0a5a` Push Florida's 53 Firefighter I & II academies to Salesforce as Leads
- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Current warnings

- row counts: Awards: 4459 → 8205 (+84%)
- row counts: Events: 508 → 700 (+38%)
- row counts: Opportunities: 459 → 531 (+16%)
- row counts: Orgs: 2771 → 4832 (+74%)
- null rates: Awards.activityType: 16.01% → 34.58% empty (+18.6pp) — 2837 of 8205 rows
- stale drift: Awards: 3673 of 8205 rows (44.77%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1297 of 4832 rows (26.84%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
