# Pipeline digest

Written by `digest.py` after each Monday shortlist run, from the git history of
`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every
number here is something one of those reports recorded at the time.

**As of:** 2026-12-28 (latest nightly health report)

## Last week (2026-12-21 → 2026-12-28)

**Nightly runs:** 6 of 7 reported (WARN 6). Missed: 2026-12-22.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-12-20):

| table | rows |
|---|---|
| Awards | 8512 → 9329 (+817, +10%) |
| Orgs | 5019 → 5542 (+523, +10%) |
| Opportunities | 548 → 559 (+11, +2%) |
| Events | 723 → 734 (+11, +2%) |

Stale awards 45.2% → 42.5% (-2.6pp); stale orgs 27.0% → 25.9% (-1.1pp); empty `activityType` 35.7% → 36.9% (+1.2pp).

**Shortlist:** 2607 → 3058 Orgs. Runs: 2026-12-28 +455/-4.

455 new; by state: ND 267, VA 43, PA 40, VT 26, WV 15, AK 14, NJ 12, MD 12.

| top new | state | score |
|---|---|---|
| Roane General Hospital | WV | 140.7 |
| CHI Health | NE | 118 |
| Girdwood Fire & Rescue Inc | AK | 110.4 |
| Richford Health Center Inc | VT | 107.2 |
| Community Health Centers of the Rutland Region | VT | 104.9 |
| Northern Counties Health Care | VT | 104 |
| War Memorial Hospital | WV | 104 |
| Coplin Health Systems | WV | 99.4 |
| Wirt County Health Services (Coplin Health Systems) | WV | 99 |
| The University of Vermont Health Network | VT | 97.4 |

4 dropped: CHI St. Alexius Health – Williston; Healthcare Association of Hawaii; Physicians of Southwest Washington, LLC; University of Delaware - Extension Entomology Program.

## Last 2 weeks (2026-12-14 → 2026-12-28)

**Nightly runs:** 12 of 14 reported (WARN 12). Missed: 2026-12-21, 2026-12-22.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-12-14):

| table | rows |
|---|---|
| Awards | 8205 → 9329 (+1124, +14%) |
| Orgs | 4832 → 5542 (+710, +15%) |
| Opportunities | 531 → 559 (+28, +5%) |
| Events | 700 → 734 (+34, +5%) |

Stale awards 44.8% → 42.5% (-2.2pp); stale orgs 26.8% → 25.9% (-0.9pp); empty `activityType` 34.6% → 36.9% (+2.3pp).

**Shortlist:** 2607 → 3058 Orgs. Runs: 2026-12-28 +455/-4.

455 new; by state: ND 267, VA 43, PA 40, VT 26, WV 15, AK 14, NJ 12, MD 12.

| top new | state | score |
|---|---|---|
| Roane General Hospital | WV | 140.7 |
| CHI Health | NE | 118 |
| Girdwood Fire & Rescue Inc | AK | 110.4 |
| Richford Health Center Inc | VT | 107.2 |
| Community Health Centers of the Rutland Region | VT | 104.9 |
| Northern Counties Health Care | VT | 104 |
| War Memorial Hospital | WV | 104 |
| Coplin Health Systems | WV | 99.4 |
| Wirt County Health Services (Coplin Health Systems) | WV | 99 |
| The University of Vermont Health Network | VT | 97.4 |

4 dropped: CHI St. Alexius Health – Williston; Healthcare Association of Hawaii; Physicians of Southwest Washington, LLC; University of Delaware - Extension Entomology Program.

## Last 4 weeks (2026-11-30 → 2026-12-28)

**Nightly runs:** 24 of 28 reported (WARN 24). Missed: 2026-12-01, 2026-12-06, 2026-12-21, 2026-12-22.

A missed night means no health report was committed: the sync hung, died before the checks, or the machine was off. Check `sync.log`.

**Base** (compared with 2026-11-30):

| table | rows |
|---|---|
| Awards | 7529 → 9329 (+1800, +24%) |
| Orgs | 4449 → 5542 (+1093, +25%) |
| Opportunities | 514 → 559 (+45, +9%) |
| Events | 603 → 734 (+131, +22%) |

Stale awards 49.1% → 42.5% (-6.6pp); stale orgs 31.2% → 25.9% (-5.3pp); empty `activityType` 32.8% → 36.9% (+4.1pp).

**Shortlist:** 2387 → 3058 Orgs. Runs: 2026-12-07 +165/-3, 2026-12-14 +58/-0, 2026-12-28 +455/-4.

678 new; by state: ND 267, SC 48, VA 47, KY 41, PA 40, OH 31, WV 27, VT 26.

| top new | state | score |
|---|---|---|
| Williamson Memorial | WV | 150.7 |
| Roane General Hospital | WV | 140.7 |
| West Virginia School of Osteopathic Medicine (WVSOM) - Robert C. Byrd Clinic | WV | 140.1 |
| Infinity Medical Solutions (DBA Infinity Family Healthcare) | SC | 137.1 |
| Prisma Health - Upstate | SC | 132.7 |
| Expand Remote Patient Monitoring & Assistive Technology | SC | 122.9 |
| Self Regional Healthcare (Lakelands Region AI RPM) | SC | 118.3 |
| CHI Health | NE | 118 |
| WVU Research Corporation | WV | 115.7 |
| West Virginia University (WVU) Research Corporation | WV | 115.7 |

7 dropped: CHI St. Alexius Health – Williston; Healistic Woundcare Management Group; Healthcare Association of Hawaii; Physicians of Southwest Washington, LLC; Prisma Health-Upstate; University of Delaware - Department of Plant and Soil Sciences; University of Delaware - Extension Entomology Program.

**Changes** (excluding nightly and weekly automation):

- 2026-12-10 `5fa8855` Research the Top 50 academies and FL 50+ departments: buyers, inboxes, email checks
- 2026-12-09 `5fa541a` Research the Top 50 academies and FL 50+ departments; queue refunds past the daily limit
- 2026-12-09 `b8ff712` Build the Top 50 FF I & II academy and Florida 50+ career department prospect lists
- 2026-12-01 `8930f1a` Add a 25-column marketing CSV mapped to Salesforce Lead fields; drop lead notes
- 2026-12-01 `1c9d3e5` Document Firecrawl use for lead enrichment in docs/FIRECRAWL.md
- 2026-12-01 `205c276` Enrich the 100 fire leads for marketing: registry, grants, buyers, email checks

## Current warnings

- row counts: Awards: 4459 → 9329 (+109%)
- row counts: Events: 508 → 734 (+44%)
- row counts: Opportunities: 459 → 559 (+22%)
- row counts: Orgs: 2771 → 5542 (+100%)
- null rates: Awards.activityType: 16.01% → 36.91% empty (+20.9pp) — 3443 of 9329 rows
- stale drift: Awards: 3967 of 9329 rows (42.52%) not in this run's payload (baseline 1814) — growing; consider prune_awards.py
- stale drift: Orgs: 1437 of 5542 rows (25.93%) not in this run's payload (baseline 725) — growing; consider prune_awards.py
- duplicate awards: 6 stale awards are exact copies of a live one (RCJ reissued their ids): AK 6 — review `prune_awards.py --generate`, then --apply
