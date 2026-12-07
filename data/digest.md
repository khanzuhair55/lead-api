# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-12-07 (latest nightly health report)

## Last week (2026-11-30 → 2026-12-07)

**Nightly runs:** 5 of 7 reported (WARN 5). Missed: 2026-12-01, 2026-12-06.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-30):

| table | rows |
|---|---|
| Awards | 7529 → 8049 (+520, +7%) |
| Orgs | 4449 → 4729 (+280, +6%) |
| Opportunities | 514 → 522 (+8, +2%) |
| Events | 603 → 659 (+56, +9%) |

Stale awards 49.1% → 45.3% (-3.8pp); stale orgs 31.2% → 27.1% (-4.1pp); empty `activityType` 32.8% → 35.1% (+2.2pp).

**Shortlist:** 2387 → 2549 Orgs. Runs: 2026-12-07 +165/-3.

165 new; by state: SC 48, KY 41, OH 30, WI 25, WV 5, DE 4, ID 3, TN 3.

| top new | state | score |
|---|---|---|
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Self Regional Healthcare (Lakelands Region AI RPM) | SC | 118.3 |
| WVU Research Corporation | WV | 115.7 |
| West Virginia University (WVU) Research Corporation | WV | 115.7 |
| Lake City Family Medicine, LLC (DBA Family Medicine Associates, LLC) | SC | 104 |
| Healistic Wound Care Management Group | SC | 101.2 |
| R. Bauer Vaughters, III, MD, Inc. | SC | 101.1 |

3 dropped: Healistic Woundcare Management Group; Prisma Health-Upstate; University of Delaware - Department of Plant and Soil Sciences.

**Changes** (excluding nightly and weekly automation):

- 2026-12-01 `8930f1a` Add a 25-column marketing CSV mapped to Salesforce Lead fields; drop lead notes
- 2026-12-01 `1c9d3e5` Document Firecrawl use for lead enrichment in docs/FIRECRAWL.md
- 2026-12-01 `205c276` Enrich the 100 fire leads for marketing: registry, grants, buyers, email checks

## Last 2 weeks (2026-11-23 → 2026-12-07)

**Nightly runs:** 12 of 14 reported (WARN 12). Missed: 2026-12-01, 2026-12-06.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-23):

| table | rows |
|---|---|
| Awards | 7245 → 8049 (+804, +11%) |
| Orgs | 4302 → 4729 (+427, +10%) |
| Opportunities | 504 → 522 (+18, +4%) |
| Events | 591 → 659 (+68, +12%) |

Stale awards 50.1% → 45.3% (-4.8pp); stale orgs 32.5% → 27.1% (-5.4pp); empty `activityType` 31.5% → 35.1% (+3.5pp).

**Shortlist:** 2324 → 2549 Orgs. Runs: 2026-11-30 +63/-0, 2026-12-07 +165/-3.

227 new; by state: SC 60, KY 41, OH 32, WI 25, DE 15, WV 13, ND 12, KS 6.

| top new | state | score |
|---|---|---|
| Careteam Plus | SC | 148.7 |
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Boone Memorial Hospital | WV | 135.8 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| Presbyterian College | SC | 120.5 |
| Self Regional Healthcare (Lakelands Region AI RPM) | SC | 118.3 |
| WVU Research Corporation | WV | 115.7 |

2 dropped: Healistic Woundcare Management Group; Prisma Health-Upstate.

**Changes** (excluding nightly and weekly automation):

- 2026-12-01 `8930f1a` Add a 25-column marketing CSV mapped to Salesforce Lead fields; drop lead notes
- 2026-12-01 `1c9d3e5` Document Firecrawl use for lead enrichment in docs/FIRECRAWL.md
- 2026-12-01 `205c276` Enrich the 100 fire leads for marketing: registry, grants, buyers, email checks

## Last 4 weeks (2026-11-09 → 2026-12-07)

**Nightly runs:** 26 of 28 reported (WARN 26). Missed: 2026-12-01, 2026-12-06.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-09):

| table | rows |
|---|---|
| Awards | 6106 → 8049 (+1943, +32%) |
| Orgs | 3626 → 4729 (+1103, +30%) |
| Opportunities | 483 → 522 (+39, +8%) |
| Events | 565 → 659 (+94, +17%) |

Stale awards 47.3% → 45.3% (-2.0pp); stale orgs 29.3% → 27.1% (-2.2pp); empty `activityType` 23.3% → 35.1% (+11.7pp).

**Shortlist:** 1988 → 2549 Orgs. Runs: 2026-11-16 +185/-6, 2026-11-17 +115/-0, 2026-11-23 +42/-0, 2026-11-30 +63/-0, 2026-12-07 +165/-3.

569 new; by state: SC 65, NC 60, MD 51, WV 42, KY 41, WI 34, OH 33, ND 30.

| top new | state | score |
|---|---|---|
| Careteam Plus | SC | 148.7 |
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Boone Memorial Hospital | WV | 135.8 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Ohio Hills Health Centers - Bellaire School-Based Health Center | OH | 121.1 |
| Community Health IT | ND | 120.6 |
| Presbyterian College | SC | 120.5 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |

8 dropped: HH Health System - Marshall LLC; Healistic Woundcare Management Group; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; Prisma Health-Upstate; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

**Changes** (excluding nightly and weekly automation):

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

- row counts: Awards: 4459 → 8049 (+81%)
- row counts: Events: 508 → 659 (+30%)
- row counts: Opportunities: 459 → 522 (+14%)
- row counts: Orgs: 2771 → 4729 (+71%)
- null rates: Awards.activityType: 16.01% → 35.06% empty (+19.1pp) — 2822 of 8049 rows
- stale drift: Awards: 3644 of 8049 rows (45.27%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1284 of 4729 rows (27.15%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
