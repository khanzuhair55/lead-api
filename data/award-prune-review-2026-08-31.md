# Award prune — candidates held back for review (2026-08-31)

`prune_awards.py` selects on balanced counts: an Airtable award whose id RCJ
no longer returns, whose `(awardeeName, federalAmount)` matches the same number
of awards RCJ still does return. That is safe for Alaska, where RCJ demonstrably
reissued the whole state under new ids. It is **not** safe in general, which is
why `--states` defaults to `AK`.

## Why the default is not `ALL`

One candidate below is a known false positive, already documented in
`sync.py` as deliberately NOT a duplicate:

```
OK  Oklahoma Health Care Authority (OHCA)  $800,000
    old: Expanding community care referral platform to connect rural patients
    new: Implements remote patient monitoring for maternal health
```

Two genuinely different awards that happen to share an amount. Pruning on
balanced counts alone would have deleted a live record. Any widening of
`--states` must be preceded by reading these descriptions.

## The 17 candidates

`title_match` compares the description title before RCJ's trailing detail. True
is strong evidence of a genuine reissue; False needs eyes.

| State | Awardee | Amount | title_match | Verdict |
|---|---|---|---|---|
| CA | El Centro Regional Medical Center | $11,000,000 | False | needs review |
| CA | Palo Verde Hospital | $3,000,000 | False | needs review |
| CA | Southern Inyo Healthcare District | $400,000 | False | needs review |
| CA | Watsonville Community Hospital | $10,600,000 | False | needs review |
| KS | Hutchinson Regional Healthcare System | $3,000,000 | False | needs review |
| KS | Memorial Health System | $1,500,000 | False | needs review |
| KS | Smith County Memorial Hospital | $550,000 | False | needs review |
| MI | District Health Department #10 | $1,663,636 | False | needs review |
| MI | Michigan Primary Care Association (MPCA) | $2,000,000 | False | needs review |
| MO | Missouri Doula Association (MDA) | $732,660.43 | False | needs review |
| OK | Oklahoma Health Care Authority (OHCA) | $800,000 | False | **DO NOT PRUNE — false positive** |
| OK | South Western Oklahoma Development Authority (SWODA) | $2,700,000 | False | already skiplisted duplicate; pruning would tidy it |
| PA | Fulton County Medical Center | $872,891 | True | likely genuine reissue |
| PA | Geisinger Bloomsburg Hospital | $700,000 | True | likely genuine reissue |
| PA | Geisinger Jersey Shore Hospital | $1,000,000 | True | likely genuine reissue |
| PA | Hyndman Area Health Center, Inc. | $63,579 | True | likely genuine reissue |
| PA | Lehigh Valley Hospital - Pocono | $996,328 | True | likely genuine reissue |

## Detail

### CA — El Centro Regional Medical Center $11,000,000
- `32dd67d2-1419-485e-82d7-f68ff2d6f5fe` → `51d080e0-fedf-47db-8e8d-17f629f86024`, title_match=False
- old: Operational grant for El Centro Regional Medical Center to sustain services and
- new: Grant support for core operational expenses amid extreme financial risk threaten

### CA — Palo Verde Hospital $3,000,000
- `2b0113d2-d8ef-45f1-b839-eb2af1e544bc` → `b205dafa-589f-4c14-8c39-381d09a13b92`, title_match=False
- old: Grant provides emergency financial support for Palo Verde Hospital to address im
- new: Provides emergency funds to a community hospital facing imminent closure due to

### CA — Southern Inyo Healthcare District $400,000
- `fca0a98c-bfd3-41c9-beb4-5f4f2f6c4175` → `2b449f34-1bff-42c8-9b95-38526893ea76`, title_match=False
- old: Grant provides emergency operational funding to prevent imminent closure of Sout
- new: Provides emergency grant funding to prevent closure of financially distressed ru

### CA — Watsonville Community Hospital $10,600,000
- `c3ab28e0-c8f6-4fa9-8d57-f29bb4d9a071` → `a1b63cbf-3f09-4ed7-a8b7-083812d274d9`, title_match=False
- old: Grant prevents imminent closure and addresses financial difficulties at Watsonvi
- new: Supports critical short-term financial needs to prevent closure and stabilize ho

### KS — Hutchinson Regional Healthcare System $3,000,000
- `fe8f9d28-413d-42ee-bf5a-88d70af02260` → `38895fce-e96e-4fe0-9e24-a580f8a3d79d`, title_match=False
- old: Transformative facility renovation and behavioral health expansion as an acute c
- new: Renovation of an idle nursing home facility on campus into an adult acute behavi

### KS — Memorial Health System $1,500,000
- `782604de-90dc-43ad-97e8-7b52a424a974` → `c7e00df5-3b6e-4118-b299-a4e903fb718e`, title_match=False
- old: Critical Access Hospital renovation under REH/CAP.
- new: Modernization of the emergency department, adding a dedicated triage area, ligat

### KS — Smith County Memorial Hospital $550,000
- `428a9059-e265-454c-a785-fa4dfda8ed7a` → `0349d121-2967-492f-a12d-80b38386c728`, title_match=False
- old: Critical Access Hospital with OB department receiving rural transformation fundi
- new: Equip and activate a second operating room, providing backup surgical capacity a

### MI — District Health Department #10 $1,663,636
- `ce97021d-cb75-4c21-bed8-6896ab6ce86c` → `86f742bd-c6b5-4e6a-8272-67cb67d60f35`, title_match=False
- old: Funds rural access and connectivity improvements in health service delivery.
- new: Enhances rural population health through expanded health information connectivit

### MI — Michigan Primary Care Association (MPCA) $2,000,000
- `1b490a5d-d0d8-4323-8a55-981d314cfde5` → `f6476524-f175-4950-8eca-11a32527ed59`, title_match=False
- old: Funding for primary care provider rural health IT projects.
- new: Facilitates care integration and interoperability across rural primary care.

### MO — Missouri Doula Association (MDA) $732,660.43
- `217341e4-3198-4e1e-bc0a-edaa6365d72b` → `773dbb2f-8cc4-4ae9-8c87-dcb0740bb07e`, title_match=False
- old: RHTP-funded partnership between the Missouri Department of Social Services (DSS)
- new: Funding awarded to the Missouri Doula Association (MDA) to expand the rural mate

### OK — Oklahoma Health Care Authority (OHCA) $800,000
- `0bd312f2-7f82-4928-ac7b-f4d9219551d0` → `108b004f-50c0-4873-aabe-6be5a664acb5`, title_match=False
- old: Expanding community care referral platform to connect rural patients to services
- new: Implements remote patient monitoring for maternal health by providing connected

### OK — South Western Oklahoma Development Authority (SWODA) $2,700,000
- `07655a07-6814-4488-bc21-56573fe5aff8` → `44c941d0-4faf-4f34-9a75-31b645fa01ea`, title_match=False
- old: Expanding access to transportation to care by extending Southwest OK pilots to t
- new: Expands the current rural health transportation system in Southwest Oklahoma sta

### PA — Fulton County Medical Center $872,891
- `1243e3a1-f288-4388-9833-0a5e6255052c` → `3d0992b8-9c2e-424f-981c-e005885aa79a`, title_match=True
- old: Replaces HVAC system at Fulton County Medical Center to provide reliable, effici
- new: Replaces HVAC system at Fulton County Medical Center to provide reliable, effici

### PA — Geisinger Bloomsburg Hospital $700,000
- `61c198f9-9b3f-4c39-b7b1-12af667495b4` → `dd9c28c8-c8e1-4758-8712-01d4ce74a583`, title_match=True
- old: Funds replacement of aging radiographic (X-ray) unit to reduce equipment downtim
- new: Funds replacement of aging radiographic (X-ray) unit to reduce equipment downtim

### PA — Geisinger Jersey Shore Hospital $1,000,000
- `105271a1-592b-4842-9ccb-d241e8b2f67d` → `6d39677b-ceee-4f8d-8125-03e97132a76d`, title_match=True
- old: Supports deployment of a portable CT imaging unit to expand advanced diagnostic
- new: Supports deployment of a portable CT imaging unit to expand advanced diagnostic

### PA — Hyndman Area Health Center, Inc. $63,579
- `573d24db-91e1-492d-915d-2d5fba5fef56` → `778bc4f6-2665-4910-b04c-72ab4c29a4f1`, title_match=True
- old: Funds purchase of wheelchair-accessible van for patient transportation to improv
- new: Funds purchase of wheelchair-accessible van for patient transportation to improv

### PA — Lehigh Valley Hospital - Pocono $996,328
- `979e5776-1b73-4b1d-a6e1-2accb59bbfb7` → `c2777628-6fc7-48e9-bce7-86f4655cff03`, title_match=True
- old: Modifies behavioral health unit, purchases ultrasound for maternal fetal medicin
- new: Modifies behavioral health unit, purchases ultrasound for maternal fetal medicin

## Also skipped: unbalanced groups

Left alone because the counts do not balance, so what happened is unclear.
Several are Delaware/Michigan `$1` placeholder rows (20 dead vs 1 live):

```
'Access Health' $600000: 6 dead vs 1 live — counts do not balance, left alone
'Bay-Saginaw County Partnership' $300000: 4 dead vs 1 live — counts do not balance, left alone
'Beebe Healthcare – Georgetown Middle School' $1: 20 dead vs 1 live — counts do not balance, left alone
'Beebe Healthcare – Sussex Central Middle School' $1: 20 dead vs 1 live — counts do not balance, left alone
'Center for Health & Research Transformation (CHRT)' $600000: 3 dead vs 1 live — counts do not balance, left alone
'Community Behavioral Health Association (CBHA)' $1: 2 dead vs 1 live — counts do not balance, left alone
'Michigan Association of Local Public Health (MALPH)' $250000: 2 dead vs 1 live — counts do not balance, left alone
'Michigan Center for Rural Health (MCRH)' $3000000: 4 dead vs 1 live — counts do not balance, left alone
'Michigan Community Health Worker Alliance (MiCHWA)' $250000: 2 dead vs 1 live — counts do not balance, left alone
'Michigan Health Information Network (MiHIN)' $1450000: 2 dead vs 1 live — counts do not balance, left alone
'Michigan Health and Hospital Association (MHA)' $6000000: 3 dead vs 1 live — counts do not balance, left alone
'NORC at University of Chicago' $1: 2 dead vs 1 live — counts do not balance, left alone
'Nemours Children’s Health – Seaford Middle School' $1: 19 dead vs 1 live — counts do not balance, left alone
'Superior Health Foundation' $1615000: 2 dead vs 1 live — counts do not balance, left alone
'TidalHealth – Selbyville Middle School' $1: 20 dead vs 1 live — counts do not balance, left alone
```
