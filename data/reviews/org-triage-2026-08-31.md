# Orgs triage — 2026-08-31

**Status: applied.** Both plans ran on 2026-08-31 (`org-merge-plan-2026-08-31.json`
then `-31b.json`). Orgs 1295 → 1237, 58 records removed, shared-award groups 49 → 2,
zero duplicate `orgKeys` aliases. The two remaining groups — ORCHWA/OWN/ORPRN and
Kent/Calvert — are the intended keeps. One duplicate found afterwards by verification
rather than by this triage, `Molina Healthcare of Texas`, is staged in `-31c.json`.

Kept as the record of *why* each call was made; the record IDs below are spent.

Context: until 2026-08-24 `sync.py` matched Orgs on `orgName`, so every UI rename
orphaned a record and the next run recreated it under the raw upstream name. That is
fixed (`FIXES.md`), but the records it already created are still here. They are **inert** —
their `orgKeys` is empty, so the sync never touches them and no new ones can form.

Nothing below is urgent. The only live cost is that both copies carry `BD Shortlisted`,
so the Airtable `Shortlist Review` view shows some orgs twice. Confirmed acceptable.

---

## 1. Safe to delete — 46 records

Each is a sync-created copy whose name is a variant of a keeper that already holds the
`orgKeys` and (usually) the `Target Status`. None carries a decision of its own. The
keeper column is what survives.

| Delete | Duplicate name | Keeper | Keeper name |
|---|---|---|---|
| `recEpyWhI2klNaDyD` | Anson Hospital District, dba Anson General Hospital | `recrtzpFAp1YayygT` | Anson General Hospital |
| `recKRRBQ4maucrKlv` | Carbon Schuylkill Community Hospital dba St. Luke's Miner's Memorial | `recz3HFMu3QfY0kov` | Carbon Schuylkill Community Hospital |
| `recsxT5xAlwiTfrDx` | Central Michigan University (CMU) … (Technical Assistance for Hubs) | `recDsk8A7KpheRbXd` | Central Michigan University (CMU) |
| `rects6prlsWgdLkNi` | Windber Hospital, Inc. dba Chan Soon-Shiong Medical Center | `rec8HhyeqrqMqPT6I` | Chan Soon-Shiong Medical Center at Windber |
| `recCqB6YbILpT1DNU` | Scurry County Hospital District dba Cogdell Memorial Hospital | `recr0rRgeI944IaSH` | Cogdell Memorial Hospital |
| `recHc749h2EVwiyh4` | Scurry County Hospital District, dba Cogdell Memorial Hospital | `recr0rRgeI944IaSH` | Cogdell Memorial Hospital |
| `recVVMF91OFbI12Bn` | Preferred Hospital Leasing Coleman, Inc. dba Coleman County Medical Center | `recSDQzIMJy36RskE` | Coleman County Medical Center |
| `recS3UCF1LtF1QB5W` | Preferred Hospital Leasing Inc. dba Collingsworth General Hospital | `reclpcWGN8y2ohY7Q` | Collingsworth General Hospital |
| `recFyr2ThmQBAS92a` | Dallam Hartley Counties Hospital District, dba Coon Memorial | `recaoaQVCojren3jY` | Coon Memorial Hospital and Home |
| `rec3EomEo0hZeiwnk` | Cornerstone Care, Inc. dba Cornerstone Care Greensboro Health Center | `recarSUJeZ9zjEGZP` | Cornerstone Care Greensboro Health Center |
| `recwPPAp9S1t5DUWA` | Preferred Hospital Leasing Van Horn, Inc. dba Culberson Hospital | `recQ1hHj4BIaXAIkZ` | Culberson Hospital |
| `recNPXxeTzCHQSnjo` | Delaware DHSS / Mobile Health Hubs Grantee Pool | `recyspzLXOjbu2upt` | Delaware DHSS |
| `recEHuYTBimEBTcbE` | ELVPHD - Elkhorn Logan Valley Public Health District | `recm0linFKJ15T875` | Elkhorn Logan Valley Public Health District |
| `recrqWE3PNMgyYccb` | Jack County Hospital District, dba Faith Community Hospital | `recnH0HdBs6zkpOV2` | Faith Community Hospital |
| `recGGO9NhCrhtvSzc` | Fairfield Hospital District dba Freestone Medical Center | `rec3RvKJT4xKnSuEW` | Freestone Medical Center |
| `recwRLw83pkx6irGS` | Fairfield Hospital District, dba Freestone Medical Center | `rec3RvKJT4xKnSuEW` | Freestone Medical Center |
| `recwBXF3dr1c9ovAU` | GSL Hospital dba Geisinger St. Luke's Hospital | `recuxQn1kKO8p31Qx` | Geisinger St. Luke's Hospital |
| `recGxy68T3hLZnhok` | Somervell County Hospital District dba Glen Rose Medical Center | `recklYBjLPbrj4itK` | Glen Rose Medical Center |
| `rec8PbRX8ivvjiiVs` | Bosque County Hospital District, dba Goodall-Witcher Hospital | `rec9vOixfsnPaL8XF` | Goodall-Witcher Hospital |
| `recpLCOk3XZSmlKxT` | Haskell County Hospital District, dba Haskell Memorial Hospital | `rec7h5PYxfS9wfLRi` | Haskell Memorial Hospital |
| `recTXfDuXCMKiBczu` | Corry Memorial Hospital dba LECOM Health Corry Memorial Hospital | `recUAAd1C7NYyKKoy` | LECOM Health Corry Memorial Hospital |
| `reckTmuq8KBlaqwS6` | Lavaca Hospital District dba Lavaca Medical Center | `recctIT9jqfXXWYoU` | Lavaca Medical Center |
| `recmXGhEiY4cIjmNC` | Lynn County Hospital District dba Lynn County Health Care System | `recKlSMqMXeRa4HLc` | Lynn County Health Care System |
| `recO67J66p4t1GVx9` | Meadville Medical Center dba Meadville Medical Center Health Services | `recy6ta0olkcEsZTa` | Meadville Medical Center Health Services |
| `recGcyVBC1EXTOfY6` | Dawson County Hospital District dba Medical Arts Hospital | `rec6aTs9qGOq69GqH` | Medical Arts Hospital |
| `recva5HZdq8vnZVpD` | Medina County Hospital District dba Medina Healthcare System | `rec3vbxjdQ7mFy1F5` | Medina Healthcare System |
| `recQGxgVT6VuECmri` | Muleshoe Area Hospital District, dba Muleshoe Area Medical Center | `rec7XaQ0HKHEfAOzd` | Muleshoe Area Medical Center |
| `rec5xqosgjbxcmSte` | North Runnels County Hospital, dba North Runnels Hospital | `recyv4NnRZYyAUfGZ` | North Runnels Hospital |
| `recO5mHPnFvaVqUUX` | Gainesville Community Hospital, Inc., dba North Texas Medical Center | `recPgDa28mgS7pQnb` | North Texas Medical Center (NTMC) |
| `recOIA54SPuzlUkYE` | Northern Michigan Center for Rural Health (Technical Assistance for Hubs) | `recYeb4GGjuhOwfpt` | Northern Michigan Center for Rural Health |
| `recbUCKqkWxYHqKhr` | ORPRN, ORCHWA, Familias en Acción, OWN (long form) | `recWFsFdOKQc2YLBJ` | Oregon Rural Practice-based Research Network |
| `recxdwXbKqIcLAOCw` | Parmer County Community Hospital dba Parmer Medical Center | `recy9nK9x2qCgyIpf` | Parmer Medical Center |
| `recAwvhjn8ptx7MbI` | Castro County Hospital District, dba Plains Memorial Hospital | `rechYZ8AKiERtU1Bz` | Plains Memorial Hospital |
| `rect05CZhaJYL79f4` | Preferred Hospital Leasing Junction, Inc. dba Kimble Hospital | `rec6eLTcgtJPscqCb` | (see §3 — this keeper is mislabeled) |
| `recg70tty13yZro5B` | CAHRMC, dba Rice Medical Center | `recnekA6ZwrZFtGy7` | Rice Medical Center |
| `recqQWkjEJ0US1hgn` | Nolan County Hospital District dba Rolling Plains Memorial Hospital | `recYjRPgq9QiM5i1j` | Rolling Plains Memorial Hospital |
| `rec9WTanlvTuaFx5l` | Preferred Hospital Leasing Hemphill, Inc. dba Sabine County Hospital | `rec0nY8cmRh2jjcOS` | Sabine County Hospital |
| `recph2xhLvyVSt4KO` | Preferred Hospital Leasing Eldorado, Inc. dba Schleicher County | `recSuNCFbRacoOlQx` | Schleicher County Medical Center |
| `reczcDvnKYLcKXMtt` | Preferred Hospital Leasing Shamrock, Inc. dba Shamrock General | `recETVG9tYTIiTHQ6` | Shamrock General Hospital |
| `recNlKzx2LRq3Gso6` | St. Luke's Hospital of Bethlehem, PA dba St. Luke's - Lehighton Campus | `recH4SS57q9gwPQgd` | St. Luke's Hospital - Lehighton Campus |
| `recKYRbwE3vxbV0zH` | Stephens Memorial Hospital District dba Stephens Memorial Hospital | `recg687EYpepriYgb` | Stephens Memorial Hospital |
| `reczQQoxOAVUwgnoM` | Stonewall County Hospital District dba Stonewall Memorial Hospital | `recQaSJ30uPbRUdf9` | Stonewall Memorial Hospital |
| `rec3kXILPJOqd00yt` | Swisher Memorial Healthcare System, dba Swisher Memorial Hospital | `recdMbqRx0mKgai0o` | Swisher Memorial Hospital |
| `recLCTt9qTVfx0XGK` | Titus County Hospital District dba Titus Regional Medical Center | `recCl4O7KyKafmD2q` | Titus Regional Medical Center |
| `recnnIqRpKFX7dmDD` | Val Verde Hospital Corporation, dba Val Verde Regional Medical Center | `recjUaR3E1twXXSGU` | Val Verde Regional Medical Center |
| `recwF1ceXE2SA4t7h` | Wyoming County Healthcare Center II dba Wyoming County Healthcare Center | `recpYeP3kXRJoaHU9` | Wyoming County Healthcare Center |

Plus the 7 already merged onto their keepers on 2026-08-24, backed up in
`data/audit/org-merge-backup-2026-08-24.json`: `recGGO9NhCrhtvSzc`, `recw1Zl3Pohr6iRQL`,
`recwRLw83pkx6irGS`, `recCqB6YbILpT1DNU`, `recHc749h2EVwiyh4`, `recrcsLHTR1aVbfwl`,
`recUdzcC0F1kiMEXn`. (Three overlap with the table above.)

---

## 2. Decided 2026-08-31

**St. Luke's Miner's Memorial = Carbon Schuylkill Community Hospital — one org.**
The award reads `Carbon Schuylkill Community Hospital dba St. Luke's Miner's Memorial
Hospital`. Both had been targeted separately. Keep `recz3HFMu3QfY0kov`
(Carbon Schuylkill, holds the `orgKeys`); fold in `recoqhzmzUcP5s2DX`
(St. Luke's Miner's Memorial, `Target`) and delete `recKRRBQ4maucrKlv`.

**Oregon clinic aggregates — drop.** `rec9mcTzCwRSjyjqr`
("100 Rural Health Clinics in Oregon") and `recWWW97lERj6a4KH` (the 100-clinic
semicolon list) are pools, not buyers. Neither was ever targeted. Add a pattern to
`EXCLUDE_NAME_PATTERNS` in `shortlist_criteria.py` so they stop being scored, then
delete. Note `recWWW97lERj6a4KH` is *keyed*, so the sync maintains it — excluding it
from scoring matters more than deleting it.

**ORCHWA — keep the four partners.** `ORPRN` `recWFsFdOKQc2YLBJ`, `ORCHWA`
`recAV9zt5xyFg3xIl`, `OWN` `recSUDJ7ujxhBHKEU`, `Familias en Acción`
`recjCtVTWDQ9negha` are distinct organisations sharing one joint award. The two
combined records are not: `recbUCKqkWxYHqKhr` (long form, in §1) and
`rec3SWIX5IfaKe1Eg` ("ORPRN, ORCHWA, Familias en Acción, OWN"). The short-form one is
keyed, so it is refreshed nightly and scored — exclude it like the Oregon pools above.

Known limitation: `ORCHWA` and `OWN` are stranded and will never receive sync updates.
One award naming four organisations cannot be expressed by a model that derives one
Org per `awardeeName`. Hand-split records sit outside what the sync can maintain.

**Kent Health Department / Calvert County Health Department — keep both, no action.**
Distinct county health departments on one joint award. `Kent` `recFVtZCMqeONjWjX` is
stranded (inert), `Calvert` `recUbplPAILEDHqNg` is keyed. Fine as it stands.

---

## 3. Preferred Hospital Leasing — parent company, locations are the orgs

Seven locations, seven separate $350k awards, one record each. There is no aggregate
record: `rec6eLTcgtJPscqCb`, currently *named* `Preferred Hospital Leasing`, holds
exactly one `orgKeys` line —
`Preferred Hospital Leasing Junction, Inc. dba Kimble Hospital`. It is the Kimble
Hospital record under the parent's name.

**To do:** rename `rec6eLTcgtJPscqCb` to `Kimble Hospital` (renaming is safe now), then
delete the duplicate `recylz54KfO5rfeA2` (`Kimble Hospital`, `Target`) and
`rect05CZhaJYL79f4`. If you want a real parent record to roll the seven up under, that
is a new record — none of these is it.

The other six locations already have a correctly-named keyed record plus a stranded
copy listed in §1: Sabine County, Shamrock General, Coleman County, Culberson,
Schleicher County, Collingsworth General.

---

## 4. Oklahoma

The rename bug never touched OK — **zero stranded records**. Two separate issues.

### 4a. Bare acronym records duplicate their full-name counterparts

RCJ names the same agency inconsistently across awards, so each spelling became its own
Org. These are the same entity and can be merged permanently by moving the `orgKeys`
lines onto one record:

| Keep | Fold in |
|---|---|
| `recjRntIoEVStlVwm` Oklahoma Health Care Authority (OHCA) `Target` | `rec1Np1INkcMxAIVG` OHCA |
| `recvySCBZMprmEaCx` Oklahoma State Department of Health (OSDH) `Target` | `recfnOKaCTFp1n8py` OSDH |
| `recip7jI71CplXNhj` Oklahoma State Department of Education (OSDE) | `recykemRah3IaA6Wu` OSDE |
| `recZCLtiYwyaQkHCN` OSU `Target` — rename to Oklahoma State University (OSU) | `recWCzHiI7m5sPzKF` Oklahoma State University (OSU) |

None of the folded-in records carries a `Target Status`, so no decision is lost.

### 4b. Program line-items — leave them alone

`OHCA - CHWs`, `- EHR expansion`, `- PACE expansion`, `- RPM: Maternal`,
`– Maternal Health VBP`, `- Community care platform`, `- PCP clinical extension`,
`– Data and analytics`, and the OSDE `ROOTS` / `Presidential` / `School-based` rows are
one agency's separately funded programs.

They look like the "Orgs contains non-organizations" problem, and consolidating them was
the first instinct — but **four already carry a `Passed`** and one carries `Target`.
Those are per-program BD decisions, and merging would erase them. They are distinct
opportunities within one agency, which is genuinely useful granularity. Left as is.

**Resolved 2026-08-31: OHA stays two records.** `reczLJh2FyDcFlRuZ` Foundation for a
Healthy Oklahoma and `recmLwTn7LYdlhX0I` Oklahoma Hospital Association are treated as
separate buyers. No action — they share no award and neither is stranded.

**Resolved 2026-08-31: the OSDH-prefixed rows go to the performing university.** OSDH
is the funder; the university does the work. Confirmed against award amounts, not
names — `OSDH: OSU` is the same $1,843,358 community paramedicine award already on OSU,
and `OSDH: OUHSC` the same $749,555 telestroke award already on OUHSC. Applied in
`org-merge-plan-2026-08-31b.json`.

`OSDH: OUHSC/OSU` ($5,193,379, MFM telehealth) is **not** merged. It is a joint
OU/OSU program, and two records for that same work — `OU + Oklahoma State University
(OSU)` and `University of Oklahoma (OU) / Oklahoma State University (OSU)` — are
already marked `Passed`. Folding a joint program wholly into OSU would misattribute
it. Left for a later call.

### 4c. Two duplicate awards to skiplist, one that is NOT a duplicate

Verified by reading `programDescription` side by side, per the method in `sync.py` —
name+amount alone previously produced a false positive on an Oklahoma pair.

Added to `KNOWN_DUPLICATE_AWARD_IDS`:
- `07655a07-6814-4488-bc21-56573fe5aff8` — SWODA $2.7M, same statewide transportation
  expansion as `44c941d0`, split across `fy=2026` / `fy=2025-2026`. Kept the
  `2025-2026` copy, matching the existing OSDE/OSDH convention.
- `7538cfc4-8b20-4d6b-aa93-d3b65a003464` — Foundation for a Healthy Oklahoma
  $2,371,360.66, same lung cancer screening program as `a1ebcfcc`, same FY and activity.

**Deliberately not skiplisted:** `Oklahoma Health Care Authority (OHCA)` $800,000
appears twice, but `0bd312f2` is a community care referral platform and `108b004f` is
remote patient monitoring for maternal health. Two real awards colliding on amount.
This is the false positive the audit note warns about — do not "fix" it.
