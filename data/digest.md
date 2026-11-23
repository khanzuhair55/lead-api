# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-11-23 (latest nightly health report)

## Last week (2026-11-16 → 2026-11-23)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-11-16):

| table | rows |
|---|---|
| Awards | 7173 → 7245 (+72, +1%) |
| Orgs | 4201 → 4302 (+101, +2%) |
| Opportunities | 497 → 504 (+7, +1%) |
| Events | 574 → 591 (+17, +3%) |

Stale awards 45.5% → 50.1% (+4.5pp); stale orgs 27.0% → 32.5% (+5.6pp); empty `activityType` 32.6% → 31.5% (-1.1pp).

**Shortlist:** 2167 → 2324 Orgs. Runs: 2026-11-17 +115/-0, 2026-11-23 +42/-0.

157 new; by state: NC 51, IN 17, MO 13, OK 10, WI 9, ID 7, WY 6, MT 5.

| top new | state | score |
|---|---|---|
| West Virginia University Hospitals, Inc. | WV | 119.1 |
| West Virginia University (WVU) Medicine | WV | 101.6 |
| Bring Providers Community Care of West Virginia | WV | 101.2 |
| UVA Health | VA | 99.2 |
| EMS Mobile Integrated Health | NC | 92.8 |
| Missouri Emergency Medical Services Association (MEMSA) | MO | 92.5 |
| Avon Volunteer Fire and EMS | MT | 88.9 |
| Alleghany County EMS | NC | 84.8 |
| Anson County EMS | NC | 84.8 |
| Brunswick County EMS | NC | 84.8 |

**Changes** (excluding nightly and weekly automation):

- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Last 2 weeks (2026-11-09 → 2026-11-23)

**Nightly runs:** 14 of 14 reported (WARN 14). Missed: none.

**Base** (compared with 2026-11-09):

| table | rows |
|---|---|
| Awards | 6106 → 7245 (+1139, +19%) |
| Orgs | 3626 → 4302 (+676, +19%) |
| Opportunities | 483 → 504 (+21, +4%) |
| Events | 565 → 591 (+26, +5%) |

Stale awards 47.3% → 50.1% (+2.8pp); stale orgs 29.3% → 32.5% (+3.2pp); empty `activityType` 23.3% → 31.5% (+8.2pp).

**Shortlist:** 1988 → 2324 Orgs. Runs: 2026-11-16 +185/-6, 2026-11-17 +115/-0, 2026-11-23 +42/-0.

342 new; by state: NC 60, MD 51, WV 29, NE 21, ID 19, ND 18, IN 17, TN 15.

| top new | state | score |
|---|---|---|
| Community Health IT | ND | 120.6 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |
| Marshall University Research Corporation | WV | 104.8 |
| Valley Health Systems | WV | 104 |
| Rainelle Medical Center | WV | 102.9 |
| West Virginia University (WVU) Medicine | WV | 101.6 |
| Bring Providers Community Care of West Virginia | WV | 101.2 |
| UVA Health | VA | 99.2 |
| EMS Mobile Integrated Health | NC | 92.8 |
| Missouri Emergency Medical Services Association (MEMSA) | MO | 92.5 |

6 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

**Changes** (excluding nightly and weekly automation):

- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Last 4 weeks (2026-10-26 → 2026-11-23)

**Nightly runs:** 25 of 28 reported (WARN 25). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-26):

| table | rows |
|---|---|
| Awards | 4749 → 7245 (+2496, +53%) |
| Orgs | 2943 → 4302 (+1359, +46%) |
| Opportunities | 471 → 504 (+33, +7%) |
| Events | 521 → 591 (+70, +13%) |

Stale awards 41.0% → 50.1% (+9.1pp); stale orgs 25.6% → 32.5% (+6.9pp); empty `activityType` 15.0% → 31.5% (+16.5pp).

**Shortlist:** 1436 → 2324 Orgs. Runs: 2026-11-02 +24/-1, 2026-11-09 +530/-1, 2026-11-16 +185/-6, 2026-11-17 +115/-0, 2026-11-23 +42/-0.

896 new; by state: TX 225, NV 88, MD 88, MI 67, NC 65, WV 54, MO 51, NE 28.

| top new | state | score |
|---|---|---|
| West Virginia United Health System | WV | 130.2 |
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| Community Health IT | ND | 120.6 |
| West Virginia University Hospitals, Inc. | WV | 119.1 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Marshall University Research Corporation | WV | 104.8 |
| Valley Health Systems | WV | 104 |

8 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; Palo Pinto County Hospital District; Seminole Hospital District of Gaines County, Texas; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

**Changes** (excluding nightly and weekly automation):

- 2026-11-19 `9c55538` Remove the empty heading left at the top of the README
- 2026-11-19 `ac25c1a` Push FFCA booth and website sign-up leads to Salesforce; check the FL USFA directory
- 2026-11-19 `d620539` Update README.md
- 2026-11-17 `adeb11a` Push all fire orgs to Salesforce as Leads, tagged with their shortlist lane
- 2026-11-17 `7713105` Add a Fire/EMS lane to the weekly shortlist
- 2026-11-17 `ec329f5` Prune 60 reissued-id duplicate awards (WV 57, DE 2, KS 1)

## Current warnings

- row counts: Awards: 4459 → 7245 (+62%)
- row counts: Events: 508 → 591 (+16%)
- row counts: Orgs: 2771 → 4302 (+55%)
- null rates: Awards.activityType: 16.01% → 31.54% empty (+15.5pp) — 2285 of 7245 rows
- stale drift: Awards: 3627 of 7245 rows (50.06%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1399 of 4302 rows (32.52%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
