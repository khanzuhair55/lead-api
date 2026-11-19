# Is the Florida USFA fire department directory outdated? (2026-11-19)

**Short answer:** the list of departments is current, but the contact details are not.
The `USFA National Directory List - Sorted.xlsx` export matches FEMA's live National Fire
Department Registry almost exactly. The registry itself is self-reported, though, and its
websites are badly out of date. Use it for *which* departments exist, not for how to reach
them.

Per-department results: [`data/exports/usfa-fl-directory-check-2026-11-19.csv`](../exports/usfa-fl-directory-check-2026-11-19.csv).
The current registry's Florida rows, as downloaded today, are in
[`data/seeds/usfa-registry-fl-2026-11-19.csv`](../seeds/usfa-registry-fl-2026-11-19.csv).

## 1. Your export vs FEMA's current registry

Compared with the national CSV downloaded from `apps.usfa.fema.gov/registry/api/download/national`
on 2026-11-19 (27,117 departments nationally; your file has 27,102).

| | Florida departments |
|---|---|
| In both, identical | 388 |
| In both, changed | 1: Gulfport Fire Department, career firefighters 15 → 20 |
| In your file only (gone) | 0 |
| In the registry only (new) | 0 |

The match was on FDID (306) or on normalised name + city (83). Florida FDIDs lost their
leading zeros in the spreadsheet, so those 83 didn't match on FDID. Fields compared: name,
HQ address, city, zip, phone, website, department type, organisation type, stations,
firefighter counts and county.

So re-downloading the registry would change nothing for Florida. If the directory is wrong,
the registry is wrong too.

## 2. Where it actually is stale: websites

149 of the 389 departments list no website at all, 103 of them volunteer or mostly-volunteer.
The other 240 were each requested once on 2026-11-19:

| Result | Count |
|---|---|
| Loads at the listed address | 119 |
| Loads, but on a **different domain** | 35 |
| Page gone (404) | 34 |
| Unreachable (DNS, connection or SSL failure) | 35 |
| Server error | 4 |
| Blocks automated checks (probably fine) | 13 |

**About half the listed websites are wrong:** 73 are dead and 35 have moved. Broken sites
are spread across department types, so this isn't just small volunteer departments.

**The moves follow one pattern: Florida local governments moving to `.gov` domains.**
- Apopka: `apopka.net` → `apopka.gov`
- Coral Springs: `coralsprings.org` → `coralsprings.gov`
- Daytona Beach: `dbfd.us` → `daytonabeach.gov`
- Destin Fire: `destinfire.com` → `destinfire.gov`
- Dunedin: `dunedingov.com` → `dunedin.gov`
- Citrus County: `citruscountyfire.com` → `citruscounty.gov`

The FFCA booth emails show the same thing:
- Fort Myers Beach Fire uses `@fmbfirefl.gov`, but the registry has `fmbfire.org`.
- Davie uses `@davie-fl.gov`, but the registry has `daviefire.com`.
- Temple Terrace uses `@templeterrace.gov`, but the registry has `templeterrace.com`.
- Punta Gorda uses `@puntagordafl.gov`, but the registry has `ci.punta-gorda.fl.us`.

**Practical rule:** for any department you reach out to, take its domain from a current
contact's email, not from the registry. Treat registry websites as a hint at best.

The registry has no email addresses or named contacts at all, so it can't be a contact
source either way.

## 3. Coverage spot-check with the FFCA departments

Every Florida department from the booth and website lists is in the registry, except
**Washington County Fire Department** (Al Gothard, District Chief), which isn't listed.

The Lee County independent fire districts are still listed separately: Iona McGregor, Fort
Myers Beach, South Trail, San Carlos Park, Bayshore, Tice, Fort Myers Shores. Lee County's
own 2026 All Hazards Guide lists them the same way, so the registry is right there. One
pending change: Florida **HB 4013 (2026)** orders a merger of **Iona McGregor Fire and Fort
Myers Beach Fire**, subject to a referendum in both districts on **2026-11-03**. The result
wasn't checked. If it passed, those two rows become one department. That matters because
Alejandro Krause (Fort Myers Beach Fire) is one of the booth contacts.

## Method notes
- The website check was a single GET per site, with an 8 s connect / 15 s read timeout and
  redirects followed. A site that was briefly down shows as unreachable, so treat single
  failures as "check by hand", not "dead".
- "Moved to new domain" compares hostnames after redirects, ignoring `www.` and ports.
- Department counts and types come from the registry's own self-reported numbers and were
  not verified.
