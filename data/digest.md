# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-11-16 (latest nightly health report)

## Last week (2026-11-09 → 2026-11-16)

**Nightly runs:** 7 of 7 reported (WARN 7). Missed: none.

**Base** (compared with 2026-11-09):

| table | rows |
|---|---|
| Awards | 6106 → 7173 (+1067, +17%) |
| Orgs | 3626 → 4201 (+575, +16%) |
| Opportunities | 483 → 497 (+14, +3%) |
| Events | 565 → 574 (+9, +2%) |

Stale awards 47.3% → 45.5% (-1.8pp); stale orgs 29.3% → 27.0% (-2.4pp); empty `activityType` 23.3% → 32.6% (+9.3pp).

**Shortlist:** 1988 → 2167 Orgs. Runs: 2026-11-16 +185/-6.

185 new; by state: MD 51, WV 25, NE 21, ND 18, TN 15, ID 12, AL 9, NC 9.

| top new | state | score |
|---|---|---|
| Community Health IT | ND | 120.6 |
| Marshall University Research Corporation | WV | 104.8 |
| Valley Health Systems | WV | 104 |
| Rainelle Medical Center | WV | 102.9 |
| West Virginia School of Osteopathic Medicine (WVSOM) and Vandalia Health | WV | 88.3 |
| Clair Community Health Clinic | AL | 80.7 |
| Nebraska High Value Network | NE | 80.1 |
| CHI St. Mary’s | NE | 78.4 |
| CHI Health Schuyler | NE | 78.3 |
| Regional West Medical Center | NE | 78.3 |

6 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

## Last 2 weeks (2026-11-02 → 2026-11-16)

**Nightly runs:** 14 of 14 reported (WARN 14). Missed: none.

**Base** (compared with 2026-11-02):

| table | rows |
|---|---|
| Awards | 4840 → 7173 (+2333, +48%) |
| Orgs | 2974 → 4201 (+1227, +41%) |
| Opportunities | 479 → 497 (+18, +4%) |
| Events | 533 → 574 (+41, +8%) |

Stale awards 43.7% → 45.5% (+1.9pp); stale orgs 28.4% → 27.0% (-1.4pp); empty `activityType` 15.0% → 32.6% (+17.7pp).

**Shortlist:** 1459 → 2167 Orgs. Runs: 2026-11-09 +530/-1, 2026-11-16 +185/-6.

715 new; by state: TX 219, NV 88, MD 88, MI 67, WV 49, MO 37, NE 28, ND 18.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| West Virginia United Health System | WV | 124 |
| Community Health IT | ND | 120.6 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Marshall University Research Corporation | WV | 104.8 |
| Valley Health Systems | WV | 104 |
| Rainelle Medical Center | WV | 102.9 |

7 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; Seminole Hospital District of Gaines County, Texas; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair.

## Last 4 weeks (2026-10-19 → 2026-11-16)

**Nightly runs:** 25 of 28 reported (OK 2, WARN 23). Missed: 2026-10-27, 2026-10-28, 2026-10-29.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-10-19):

| table | rows |
|---|---|
| Awards | 4459 → 7173 (+2714, +61%) |
| Orgs | 2771 → 4201 (+1430, +52%) |
| Opportunities | 459 → 497 (+38, +8%) |
| Events | 508 → 574 (+66, +13%) |

Stale awards 40.7% → 45.5% (+4.8pp); stale orgs 26.2% → 27.0% (+0.8pp); empty `activityType` 16.0% → 32.6% (+16.6pp).

**Shortlist:** 1310 → 2167 Orgs. Runs: 2026-10-26 +130/-0, 2026-11-02 +24/-1, 2026-11-09 +530/-1, 2026-11-16 +185/-6.

869 new; by state: TX 226, MD 95, CA 90, NV 88, MI 72, WV 52, MO 38, NE 28.

| top new | state | score |
|---|---|---|
| Minnie Hamilton Health System (under Vandalia Health) | WV | 127.8 |
| West Virginia United (WVU) Health System | WV | 124.2 |
| West Virginia United Health System | WV | 124 |
| Community Health IT | ND | 120.6 |
| Cabell Huntington Hospital Foundation (under Marshall Health Network) | WV | 115.2 |
| Potomac Highlands Guild | WV | 111.1 |
| Box Butte General Hospital | NE | 108.6 |
| West Virginia School of Osteopathic Medicine | WV | 106.3 |
| Marshall University Research Corporation | WV | 104.8 |
| Valley Health Systems | WV | 104 |

12 dropped: HH Health System - Marshall LLC; Healthcare Authority of the City of Greenville - L.V. Stabler Hospital; Hope Christian Health Center; La Red Health Center; Palo Pinto County Hospital District; Seminole Hospital District of Gaines County, Texas; UAB St. Vincent's Blount; UAB St. Vincent's Chilton; UAB St. Vincent's Chilton LLC; UAB St. Vincent's St. Clair; West Virginia Primary Care Association; West Virginia University.

## Current warnings

- row counts: Awards: 4459 → 7173 (+61%)
- row counts: Events: 508 → 574 (+13%)
- row counts: Orgs: 2771 → 4201 (+52%)
- null rates: Awards.activityType: 16.01% → 32.62% empty (+16.6pp) — 2340 of 7173 rows
- stale drift: Awards: 3265 of 7173 rows (45.52%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1133 of 4201 rows (26.97%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
- duplicate awards: 60 stale awards are exact copies of a live one (RCJ reissued their ids): WV 57, DE 2, KS 1 — review `prune_awards.py --generate`, then --apply
