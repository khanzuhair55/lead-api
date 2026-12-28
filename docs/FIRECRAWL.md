# Firecrawl: web research and email checks for leads

Used to fill in lead details the free sources don't have: the decision-maker's name, email
and phone, the department's general inbox, and whether an email is deliverable. So far it
has been used only for the 100 fire leads already in Salesforce (FFCA booth scans, website
sign-ups, FL BFST academies). Output is a CSV for marketing. **Nothing here writes to
Salesforce or Airtable.**

## Account and access

- **Key.** `FIRECRAWL_API_KEY` in `.env`, which git ignores. It must never go into a
  script, a doc or a commit. The 2026-12-01 commit was checked for it.
- **Two ways in, with different tools:**

  | Route | Used by | Has | Lacks |
  |---|---|---|---|
  | REST API, `https://api.firecrawl.dev/v2`, with the key | the scripts below | everything: scrape, map, search, crawl, credit usage, feedback, data providers | — |
  | Claude chat connector | ad-hoc research in a Claude session (the 2026-11-23 trial) | search, scrape, data-provider catalogue, feedback | map, crawl, credit usage, monitor |

- **Claude cannot spend the key.** In Claude Code's auto mode, the permission check
  blocks Claude from running scripts that use it. Claude writes and tests the scripts
  without credits, and the owner runs them. A second run while one is going refuses to
  start (see "Guards").
- **Balance:** `GET /v2/team/credit-usage` → `data.remainingCredits`. It's free, and
  every script prints it before and after. The balance was 4,703 after the 2026-12-01
  run.

## What we use, and what it costs

Prices are this team's, as measured on 2026-12-01. Where the catalogue lists a higher
public price, the team price is the one in this table.

| Need | Call | Credits |
|---|---|---|
| Find the staff or chief page on a site | `POST /v2/map` from the site root, with `search: "fire chief staff command leadership director"`, `limit: 20` | 1 per call |
| Read one page | `POST /v2/scrape`, `formats: ["markdown"]`, `onlyMainContent: false`, `proxy: "auto"`, `parsers: [{"type":"pdf","maxPages":2}]` | 1 per page; **a PDF is 1 per PDF page** |
| Web search, only when a lead has no website | `POST /v2/search`, `limit: 5` | 2 per 10 results |
| Is this email deliverable? | `POST /v2/scrape` with `{"alexandria": {"provider": "orbisearch", "capability": "people/email-verify", "options": {"email": …}}}` | 1 (the public price is 5) |
| Balance | `GET /v2/team/credit-usage` | free |

Verdicts are `safe`, `risky` (usually a catch-all domain or webmail), `invalid` (it
will bounce) or `unknown` (the mail server didn't answer). On a catch-all domain,
`safe` only proves the domain accepts mail, so treat it as weak.

**Map + scrape, not crawl.** Tested on Ocoee and Punta Gorda, two sites the free fetch
can't read (`compare_map_vs_crawl.py`, results in `data/exports/map-vs-crawl-2026-12-01.json`):

| | Map + scrape | Crawl capped at 5 pages |
|---|---|---|
| Punta Gorda | found the chief; 2 credits net | found the chief; 5 credits |
| Ocoee | ranked the right page first; missed the chief only because `onlyMainContent: true` stripped the side panel (now `false`) | started from the dead registry link, got a 404 and stopped |

### Not used, and why
- **`/v2/crawl`.** It charges for every page it reads, useful or not, and can't recover
  from a dead starting URL.
- **JSON, `query` and `summary` formats** (+4 credits a page) **and `/v2/agent`** (a few
  hundred credits a run). Names, emails and phones are pulled out locally with regex
  instead, which is free.
- **Search with `scrapeOptions`.** It bills every result as a scrape. We search once and
  then fetch the results ourselves, free first.
- **Batch scrape.** It costs the same per page and shares the stricter crawl rate limit.

## Feedback refunds

Firecrawl gives back 1 credit for each job rated with feedback, up to a daily limit.
Every rating is honest: `good` only when that job produced what we needed, otherwise
`bad` or `partial` with what was missing.

- **Map and scrape:** `POST /v2/feedback` with `endpoint`, `jobId` and `rating`.
- **Search:** `POST /v2/search/{id}/feedback`, listing the useful results in
  `valuableResults`.
- **Email checks:** `POST /v2/feedback` with `endpoint: "alexandria"` and the result's
  `feedbackToken` in `tokens`. `definite` (safe or invalid) is rated `good`; anything else
  is `partial`. The probe hides the token when it prints the response.
- **Observed on 2026-12-01:**
  - research: 47 of 57 calls refunded
  - email checks: 73 of 87 refunded
  - repeat jobs on the same website sometimes get nothing
  - **PDF pages are never refunded**
- **The refund queue (since 2026-12-09).** Once Firecrawl reports `dailyCapReached`, a
  rating sent that day earns nothing and probably counts as the job's first. The scripts
  stop sending at that point and queue the rest in
  `data/exports/firecrawl-feedback-queue.json`. That file is git-ignored because it holds
  feedback tokens. `firecrawl_feedback_flush.py` sends the queue: it's free, it stops at
  the limit again, and it drops anything Firecrawl rejects as too old. The runner flushes
  before every paid run. Before this, about 85 refunds on 2026-12-01 were simply thrown
  away. Firecrawl doesn't publish how long a job stays rateable, so the flush reports what
  was actually accepted.

## Guards

A silent overspend on 2026-12-01 is why these exist: about 1,200 credits went on long
PDFs while the script counted 1 credit per scrape. The full story is in `FIXES.md`.

1. **Document links are never scraped:** `.pdf`, Office files, `/DocumentCenter/`,
   `/docs/default-source/` and `/files/<hash>/`. Every scrape also caps PDF parsing at 2
   pages.
2. **Cost is counted from each response's `creditsUsed`.** Any single call over 5 credits
   stops the run.
3. **The real balance is checked after every lead** (and every 10 email checks). The run
   stops once the balance has fallen by more than the cap.
4. **Free fetch always comes first.** Firecrawl is used only when a site blocks a plain
   request or finds nobody. A free fetch has a hard limit of 25 seconds and 3 MB per page.
5. **No retries on billable errors.** A 403, 404 or 5xx page is billed, so it isn't
   retried. A 429 is waited out (that isn't billed), and a 402 (out of credits) stops the
   run.
6. **At most one paid call every 6.5 seconds**, to stay under the Free plan's 10 per
   minute.
7. **One run at a time.** An OS file lock (`data/exports/.fire-enrichment.lock`, which git
   ignores) is released automatically when the process ends. Saves merge into the file on
   disk rather than replacing it.
8. **Every step can be resumed.** Progress is saved after each lead or email, and a
   re-run skips what's done. No email address is ever checked twice, across batches too.

`python scripts/oneoff/test_firecrawl_guards.py` checks guards 1–3, the spend counter and
the refund queue against simulated Firecrawl replies. It's free, makes no network call,
and should be run before any paid run and after any change to `firecrawl_api.py`.

## The scripts

All are in `scripts/oneoff/`. One command runs the whole chain:

```
python scripts/oneoff/test_firecrawl_guards.py                  # free: guards and refund queue
python scripts/oneoff/run_fire_enrichment.py --dry-run          # free: what would run
python scripts/oneoff/run_fire_enrichment.py                    # research cap 250, verify cap 150
python scripts/oneoff/run_fire_enrichment.py --redo-not-found   # one more try for paid misses
python scripts/oneoff/run_fire_enrichment.py --batch prospects-2026-12-09 --research-cap 300 --verify-cap 200
python scripts/oneoff/firecrawl_feedback_flush.py               # free: claim queued refunds
python scripts/oneoff/verify_fire_emails.py --probe a@b.gov     # 1 credit, prints the raw reply
```

| Step | Script | Writes | Credits |
|---|---|---|---|
| Grants | `fetch_fire_grants.py` (USAspending AFG, FP&S and SAFER since FY2022) | `data/seeds/usfa-afg-safer-awards-2026-12-01.csv` | free, no key |
| 1. Research | `research_fire_leads.py` | `data/exports/fire-leads-research-candidates-2026-12-01.json` | cap 250 |
| 2. Extract | `extract_fire_research.py` | `data/exports/fire-leads-research-auto-2026-12-01.json` | free |
| 3. Verify | `verify_fire_emails.py` | `data/exports/fire-leads-email-checks-2026-12-01.json` | cap 150 |
| 4. Build | `enrich_fire_leads.py` | `data/exports/fire-leads-enriched-2026-11-23.csv` and `data/exports/fire-leads-marketing-2026-12-01.csv` | free |

The Firecrawl client itself is `firecrawl_api.py`.

**Who gets what:**

| Leads | Free sources | Firecrawl | Email check |
|---|---|---|---|
| FFCA booth departments (20) | yes | yes, if free finds nobody | lead, chief, inbox |
| FFCA booth non-departments (5: vendor, architect, peer-support groups) | — | — | lead only |
| FL academies whose contact already runs the program (31) | yes, for the inbox | — | lead |
| FL academies whose contact doesn't (22) | yes | yes, if free finds nobody | lead, chief, inbox |
| Website sign-ups (22) | yes | **never** (owner's decision, 2026-11-23) | **never** |

**Free sources:**
- the FFCA SERP ERC contact-list PDF
- the department's own site: the registry website or the lead's email domain, plus up to
  4 linked staff or contact pages
- the USFA national registry (`data/seeds/usfa-registry-national-2026-11-19.csv`)
- USAspending grants

**How a buyer is chosen (`extract_fire_research.py`):**
- **Name.** Taken from "Fire Chief \<Name\>" or "\<Name\>, Fire Chief" (for a college,
  the academy or program director), on the department's own domain. Rejected:
  - deputy, assistant or retired titles
  - a name followed by its own lower title
  - common words, months and placeholders such as `Unknown`
- **FFCA PDF.** A name only counts when the department's name directly follows it on the
  same row.
- **Other sites** (news, social) are used only when the department's own site has nothing,
  and are flagged "check".
- **Email.** Published only. Guessing from an address pattern was turned off on
  2026-12-10 (`GUESS_EMAILS = False` in `extract_fire_research.py`), and earlier guesses
  are stripped at build time (`enrich_fire_leads.is_guess`) with a note "guessed email X
  removed". A published address must match the person's surname plus first name or
  initial.
- **Hand-checked research wins.** `data/exports/fire-leads-research-2026-11-23.json` is
  checked by hand and always overrides the automatic result. `research_source` says which
  one a row used.

## Marketing CSV

`enrich_fire_leads.py` writes two files from the same rows, so they can't drift apart:
- **`data/exports/fire-leads-enriched-2026-11-23.csv`** (45 columns): the working copy
  for checking. It keeps every source, match and basis column.
- **`data/exports/fire-leads-marketing-2026-12-01.csv`** (25 columns): what marketing
  gets. The email checks are in plain words (Deliverable, Risky, Will bounce,
  Unverified), the Salesforce placeholder `Unknown` is blanked out, and one **Notes**
  column carries the confidence and any "check this" warning.

Each marketing column already records the Salesforce Lead field it would go into: the
`MARKETING` list in `enrich_fire_leads.py`. That's the starting point for a
Salesforce-specific export.

| Marketing column | Salesforce Lead field |
|---|---|
| Source | `Airtable_Source_Table__c` |
| Company, First Name, Last Name, Email, Phone, City, State, Website | the standard field of the same name (pushes already write these) |
| Title | `Title` exists, but the pushes put it in Description today |
| Email Check | Description |
| Department Type, Career Firefighters, Stations, Size | Description |
| Federal Grants (FY22+), Grant Total ($) | Description |
| Buyer Name, Title, Email, Email Check, Phone | Description; a Lead has no field for a second person |
| Department Inbox | Description |
| Notes | Description |
| Salesforce Key | `Airtable_Record_Id__c` (the match key) |

Before a Salesforce push:
- **Field permissions.** `Title` and any new custom fields need field-level security
  for the integration user (see [SALESFORCE.md](SALESFORCE.md)).
- **Where the buyer goes.** Lump it into Description, add custom fields (`Buyer_Name__c`
  and so on), or make the buyer a Lead of their own. That's the open enrichment-precedence
  decision.
- **`LastName` can't be blank.** The push sends `Unknown`, which is the research queue
  convention.

## Batches

Every step takes `--batch`; the batches are defined in `scripts/oneoff/fire_batches.py`.
The default is `leads-2026-11-23`, and on 2026-12-09 that batch was checked to produce
byte-identical output to before.

| Batch | Rows | Researched | Email-checked | Build step and output |
|---|---|---|---|---|
| `leads-2026-11-23` | the 100 leads in Salesforce | booth + academy (paid), sign-ups free only | booth + academy | `enrich_fire_leads.py` → `fire-leads-enriched-2026-11-23.csv` and the marketing CSV |
| `prospects-2026-12-09` | the Top 50 academies + the FL 50+ departments (178) | the 139 not yet in Salesforce: 94 FL, 45 Top 50 | the same 139 | `build_prospect_outputs.py` → `top50-ff-academies-enriched-2026-12-09.csv`, `fl-fire-depts-50plus-enriched-2026-12-09.csv` |

**Prospects-batch rules** (they don't apply to the old batch):
- **Rows already in Salesforce are never researched.**
- **Top 50 academies** look for the academy or training director. Titles also include
  Executive Director, Superintendent, Chief of Training and State Fire Marshal.
  - The **9 rows with a confirmed name and email get no lookup.**
  - The rest are looked up. If the academy's site still shows the sheet's name, it's
    marked confirmed. If it shows someone else, the note says so.
- **Florida departments:** a chief email counts only when it is published. No guessing
  (since 2026-12-10).

## Prospect lists (2026-12-09, researched 2026-12-10)

Two new lists, built for free from files already in hand: no Firecrawl, nothing written to
Salesforce. Each has a `proposed_sf_key` for a later upsert. Rows whose organization
already has a Lead are kept but flagged `already_in_salesforce = yes`, and stay out of any
push (owner's decision, 2026-12-09).

| List | Script | Output | Rows | Already a Lead | Contacts in hand |
|---|---|---|---|---|---|
| Top 50 Firefighter I & II academies, nationwide | `build_top50_academies.py` | `data/exports/top50-ff-academies-2026-12-09.csv` | 50 (tiers A 10 / B 20 / C 20) | 5 (FDNY, FL State Fire College, Valencia, Miami Dade College, Palm Beach State) | 43 named, 18 emails, 36 phones |
| Florida fire departments with 50+ career firefighters | `build_fl_fire_prospects.py` | `data/exports/fl-fire-depts-50plus-2026-12-09.csv` | 128 (114 local, 14 military / NASA / airport / tribal / state) | 34 | HQ phone for all; no people yet |

- **The Top 50 was ranked elsewhere.** The source is
  `data/seeds/top50-ff12-academies-2026-11-09.xlsx`, compiled 2026-11-09; its Methodology
  sheet gives the ranking. The script doesn't re-rank anything.
- **What the script adds:**
  - the Salesforce overlap, pinned by rank in `IN_SALESFORCE`
  - registry size (career firefighters, stations) for the 11 department-run academies.
    Four are pinned in `DEPT_FDID` because the name rule can't place them: "LA County",
    "LA", and Dallas, which ties with DFW Airport.
- **The Florida list is filtered on `Active Firefighters - Career ≥ 50`.** One row sits at
  exactly 50 (Homestead AFB). It comes from the registry seed; the "USFA National
  Directory List - Sorted.xlsx" handed over on 2026-12-09 has the same 389 Florida rows.

## Spend log

| Date | What | Credits |
|---|---|---|
| 2026-11-23 | 10-lead trial through the chat connector. Question-style scrapes cost 5 each. | 48 |
| 2026-12-01 | 4-lead research test | 8 |
| 2026-12-01 | Map vs crawl test | 8 net |
| 2026-12-01 | Verifier probe | 1 |
| 2026-12-01 | Full run. Research counted 57, but the balance fell 1,267 (the PDF bug). Two overlapping runs added ~35. | ~1,300 |
| 2026-12-01 | Email checks, about 140, mostly refunded | ~28 net |
| 2026-12-09 | Prospects research, **stopped by hand at 27 of 139** (Top 50 ranks 1–29, academies only so far). Of the 27: 13 used no paid call, 10 used 1 map (1 credit), and 4 used a map plus 1–2 scrapes (2–3 credits). No search, no PDF, no call over 1 credit. Saved in `prospects-research-candidates-2026-12-09.json`; a re-run skips them. The run was stopped with Ctrl+C, so it printed no balance line; check the dashboard. | ~21 by saved calls |
| 2026-12-10 | Prospects research resumed for the other 112, with free page fetches 4 at a time: 157 gross (map 73, scrape 52, search 16), 50 refunded, **64 ratings queued** for `firecrawl_feedback_flush.py` once the daily limit resets. Email checks: 50 addresses, all refunded. Balance 4,703 → 4,586 across both days. | **117 net** for both lists |

On 2026-12-01 the balance went from 6,008 to 4,703. With today's guards, the same run
would cost about 100 credits.

## Results (2026-12-01)

The CSV has 100 rows. 58 name a buyer; for 36 of them the lead is the buyer.

| | Count |
|---|---|
| Booth + academy lead emails | 60 safe, 11 risky, 4 unknown, **2 invalid**, 1 no email |
| Buyer emails | 43 safe, 4 risky, 1 unknown, 1 invalid |
| Department inboxes | 15 |
| Leads with federal grants | 32 |
| Registry matches | 59 |

Two addresses will bounce: `chad.cawby@brevardfl.gov` and
`mjimenez@northcollierfire.com`. The extractor was checked against the 10 hand-reviewed
trial leads: it named no wrong person, agreed on 2, and missed 3.

# Open items

## 1. 40 leads have no buyer
22 of them are website sign-ups, which get free sources only. The paid misses are mostly
county sites where the chief is named only inside PDFs or on pages map didn't rank.
Options:
- research by hand
- the catalogue's `people_company_search`
- a PDF scrape capped at 2 pages for a known staff-directory PDF

None has been tried yet.

## 2. Names that need a human check
These are flagged in `research_note`:
- Barron (Washington County): Facebook only
- Hevia (City of Miami): miami.gov, which isn't the domain of the lead's email
- DeWitt (Bonita Springs): from a 2021 budget

Guessed emails were removed on 2026-12-10 and are never pushed. A catch-all `safe` is
still weak evidence.

## 3. Salesforce

Pushed 2026-12-28 to the 100 Leads of the "all florida" campaign; see `SALESFORCE.md`.
The text below predates that push.

### Before 2026-12-28: nothing went to Salesforce
The CSV goes to marketing first; Salesforce writes wait for their approval. The
marketing CSV's columns already say which Lead field each would go into (see "Marketing
CSV"). A Salesforce-specific export is still to be built. Where enriched
values would live, and which wins, is open in
[SALESFORCE.md](SALESFORCE.md#2-enrichment-precedence--undecided).

## 4. Monitoring is not set up
The full Firecrawl MCP server (`https://mcp.firecrawl.dev/v2/mcp`) adds `monitor_*`, which
would watch target departments for a new chief, a bid or a budget change. That is the
main thing it offers beyond the API we already use. It isn't configured. If it ever is,
it goes in `~/.claude.json` at local scope, not in `.mcp.json`, which would commit the
key.

## 5. Prospect lists: researched, not pushed
Researched on 2026-12-10, for 117 credits net. Of the rows not already in Salesforce:
- **Top 50 academies (45):** 38 have a named buyer and 16 an email, 12 of them
  deliverable.
- **Florida departments (94):** 42 have a named chief, mostly with no email: 12 emails,
  10 deliverable.

Still to do:
- **Florida emails.** City sites rarely publish them; 52 departments have no chief name
  either.
- **Names that need a check.** The `research_note` flags third-party sources and
  "the sheet named X; the site now shows Y".
- **The push to Salesforce,** which waits on open item 3.

A national version of the Florida filter is one parameter away. Don't apply the "no
volunteers" filter to existing warm leads.
