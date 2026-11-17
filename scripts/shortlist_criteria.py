"""
Airotone — BD shortlist criteria.

This is the tuning surface. Everything here is lists and numbers; the mechanics
live in shortlist_leads.py and shouldn't need editing when criteria change.

Scoring, not filtering: every candidate gets a score, and everything at or above
MIN_SCORE for its table is shortlisted. There is no rank cap — the list is meant to be
wide and sifted by hand, so nothing good gets dropped just for placing 76th.

Geography no longer weights the score (see below), so ranking comes from what an award
was actually funded for plus the Phase A state abstract tags.

After editing anything here, re-run:  python scripts/shortlist_leads.py
"""

# ── geography: national, deliberately unweighted ──────────────────────────────

# There is no state bonus. Scoring is national: an org is judged on what its awards
# fund and on its state's abstract signals (abstractFitTier / mentionsRespiratory /
# mentionsRemoteMonitoring), which are read from the RHT plans rather than assumed.
#
# This replaced an 11-state rural COPD/asthma burden bonus worth +40 — the single
# largest weight in the model. It was distorting the list badly: only 69 of 880 orgs
# were in those states, six of the eleven had no awardees upstream at all, and the
# states carrying most of the base (OR 235 orgs, GA 102, TX 71, PA 66) were pushed down
# regardless of fit. Removing it surfaced genuinely relevant orgs that geography had
# been burying — Utah Education and Telehealth Network, Michigan Health Information
# Network, Oklahoma State Department of Health.
#
# To restore burden weighting, put this back and re-add a "burden_state" entry to
# WEIGHTS plus the TARGET_STATES check in shortlist_leads.state_score():
#
#   LEGACY_BURDEN_STATES = [
#       "WV", "KY", "AL", "TN", "MS", "AK", "IN", "LA", "OH", "MO", "ME",
#   ]
#
# That list was user domain knowledge (rural COPD/asthma burden), not derived from the
# RHT data, and deliberately broader than the abstracts' own respiratory signal — only
# OH and WV named respiratory conditions explicitly in their funded plans.

# ── award relevance ───────────────────────────────────────────────────────────

# Award activityType values that plausibly fund an RTM/telemanagement purchase.
# Live counts as of 2026-07-24: POPULATION_HEALTH 167, HEALTH_INFORMATION_TECHNOLOGY
# 121, QUALITY_IMPROVEMENT 107, NETWORK_DEVELOPMENT 16, TECH_INFRASTRUCTURE 8.
RELEVANT_ACTIVITY = {
    "HEALTH_INFORMATION_TECHNOLOGY",
    "POPULATION_HEALTH",
    "QUALITY_IMPROVEMENT",
    "NETWORK_DEVELOPMENT",
    "TECH_INFRASTRUCTURE",
}

# ── award text signal ─────────────────────────────────────────────────────────

# activityType is a coarse bucket — it has no "telehealth" or "respiratory" value in
# practice. The real detail is in Awards.programDescription (populated on 928 of 1066
# awards), so these regexes read what each award actually funds.
#
# This is award-level signal, which beats the state-level abstract tags: it's what
# THIS awardee got money for, not what their state wrote in its plan.
#
# Scored as a union across all of an org's awards: each distinct pattern counts once,
# however many awards it appears in, so an org with 30 awards isn't inflated. Patterns
# do stack with each other, though — an award saying both "telehealth" and
# "telemedicine" scores both — so values within a family are kept low deliberately.
#
# The trailing count on each line is how many ORGS that pattern hits today (measured
# 2026-08-03 across 874 orgs). Treat it as ground truth when retuning: a pattern
# hitting 0 costs nothing, but one hitting 500 is nearly a constant and sharpens
# nothing. Descriptions are short free prose (median 122 chars), which is why long
# clinical phrases mostly miss and single words carry the load.
DESCRIPTION_KEYWORDS = {
    # ── respiratory: direct product fit, scored highest ────────────────────────
    # copd/asthma/emphysema/spirometry match nothing in the base today. They stay as
    # future-proofing: they cost nothing, and each sync can bring new awards in.
    r"\bcopd\b":                          30,   # 0 orgs
    r"\basthma\b":                        30,   # 0
    r"emphysema|bronchit":                25,   # 0
    r"respiratory|pulmonar":              25,   # 4 — e.g. NV pulmonary/critical care
    r"spirometr|oximet|pulse\s+ox":       25,   # 0
    r"\blung\b":                          15,   # 2
    r"tobacco|smoking\s+cessation":        8,   # 3

    # ── remote monitoring ──────────────────────────────────────────────────────
    r"remote\s+(patient\s+)?monitor":     20,   # 3
    r"\brtm\b|\brpm\b":                   20,   # 1 — word-bounded: bare "rtm" is noise
    r"tele-?monitor":                     18,   # 0
    r"patient\s+monitor":                 12,   # 2
    r"wearable|biosensor":                12,   # 0
    r"\bmonitor":                          4,   # 16 — broad catch-all, low value

    # ── telehealth ─────────────────────────────────────────────────────────────
    r"telehealth|virtual\s+care":         12,   # 25 — the strongest live signal
    r"telemedicine":                      12,   # 5
    r"tele-?care|e-?consult|teleconsult":  8,   # 5

    # ── chronic care management ────────────────────────────────────────────────
    r"chronic\s+care\s+management|\bccm\b":         15,   # 0
    r"chronic\s+disease\s+(self-?)?management":     12,   # 6
    r"\bchronic\b":                                  8,   # 46 (was 10)
    r"disease\s+management":                         8,   # 6
    r"care\s+coordinat":                             6,   # 10
    r"self-?manage":                                 6,   # 1

    # ── digital health / technology ────────────────────────────────────────────
    r"digital\s+health":                                        10,   # 4
    r"health\s+information\s+technology|\bhealth\s+it\b":        8,   # 4
    r"\bhie\b|health\s+information\s+exchange|interoperab":      6,   # 11
    r"artificial\s+intelligence|machine\s+learning|predictive":  6,   # 6
    r"\behr\b|\bemr\b|electronic\s+health\s+record":             5,   # 4
    r"analytics|dashboard|registry":                             5,   # 5
    r"\bdigital\b":                                              4,   # 7
    r"technolog":                                                3,   # 43
    r"moderniz":                                                 3,   # 12
    r"broadband|connectivity":                                   3,   # 3
    r"platform|software":                                        3,   # 9

    # ── innovation ─────────────────────────────────────────────────────────────
    r"innovat":                                                  5,   # 17
}

# Deliberately NOT keywords. These read like signal but are RHTP program boilerplate —
# they appear in most descriptions, so adding them would hand nearly every org the same
# points and flatten the ranking rather than sharpen it. Org hit counts, 2026-08-03:
#
#   workforce            92     value-based        87     transformation     80
#   infrastructure       76     behavioral health  75     navigat|triage     27
#
# Same test before adding anything here: if a pattern hits a large fraction of the 874
# orgs, it is describing the funding program, not the buyer.

# ── Fire / EMS lane ───────────────────────────────────────────────────────────

# A second, independent score for Orgs: fire departments, EMS agencies, paramedic and
# first-responder programs, and the workforce that trains them. Added 2026-11-17.
#
# It runs alongside the RPM score above and never changes it. An undecided Org is
# shortlisted if EITHER score clears its gate, and `Orgs.BD Lanes` records which lane(s)
# it qualifies for. The state abstract tags (respiratory / remote monitoring / fit tier)
# are deliberately NOT part of this lane: they describe RPM fit, not fire/EMS fit.
#
# Matching is kept deliberately loose. Fire departments often have a blank or generic
# award description ("Nevada Rural Health System Flex Fund ..."), so the org NAME carries
# most of the signal, and any name containing "fire" counts.
#
# Org-hit counts in the trailing comments are measured on 2026-11-17 across 4,105
# non-excluded Orgs, same convention as DESCRIPTION_KEYWORDS.

# Org name → points. Highest single match wins (they don't stack: "Fire and EMS" is one
# fire department, not two signals). The label is what appears in the notes.
FIRE_NAME_PATTERNS = {
    # "fire" as a substring on purpose: Firefighters, Fire/EMS, Fire-Rescue, Fire
    # Protection District, Fire College all match. VFD/FPD/VFC are the abbreviations.
    "fire dept":  (r"fire|\bv\.?f\.?d\b|\bf\.?p\.?d\b|\bvfc\b|hose\s+co", 40),   # 24 orgs
    # Standalone EMS agencies. NOT bare "ESD": in Oregon that is an Education Service
    # District. NOT bare "rescue": "Cultivate Food Rescue" is a food bank.
    "EMS agency": (r"\bems\b|ambulance|paramedic|emergency\s+medical|rescue\s+squad"
                   r"|emergency\s+services?\s+district|\bretac\b|\bmih\b"
                   r"|mobile\s+integrated|pre-?hospital|air\s+medical", 30),    # 138 (fire-named orgs score as fire dept)
}

# Words that sit right after "fire" in building / IT / violence contexts. The text is
# stripped of these phrases before the fire keyword is looked for, so "fire sprinkler
# system" and "firewall" never count, while "fire department" and "Fire/EMS" still do.
# Measured 2026-11-17: this removes exactly 5 hospitals (sprinkler, fire door, fire
# suppression, firewall ×2) and 3 firearm-violence programs. Add to it when a building
# project turns up in the Fire/EMS lane.
FIRE_NOISE_CONTEXT = (
    r"fire\s*-?\s*(?:sprinkler|door|suppression|alarm|wall|code|extinguish|proof|rated"
    r"|resistant|panel|escape|exit|place|works?|arm)\w*"
    r"|fire\s+(?:and\s+)?life\s+safety|bonfire|campfire"
    # Not fire, but stripped here for the same reason: Pennsylvania files its rural
    # transportation grants (buses, ride programs) under the initiative "EMS &
    # Transportation", tagged EMS_DEVELOPMENT, and appends that label to every
    # description. 11 treatment centers and clinics scored ~38 in this lane on that
    # boilerplate alone. A real PA EMS agency still matches on its name.
    r"|initiative:\s*ems\s*(?:&|and)\s*transportation"
)

# Award text → points, union across the org's awards (each pattern counts once), the
# same mechanics as DESCRIPTION_KEYWORDS.
FIRE_DESCRIPTION_KEYWORDS = {
    r"fire|\bvfd\b":                                            25,   # 9 — after FIRE_NOISE_CONTEXT
    r"paramedic":                                               12,   # 23
    r"\bems\b":                                                 12,   # 152
    r"emergency\s+medical":                                     10,   # 51
    r"ambulance":                                               10,   # 16
    r"community\s+paramedic|mobile\s+integrated\s+health|\bmih\b":  10,   # 86 — mostly NC's county EMS roster
    r"\bemts?\b|\baemt\b":                                       8,   # 9
    r"first\s+responder|emergency\s+responder":                  8,   # 3
    r"pre-?hospital":                                            8,   # 6
    r"treat\s+in\s+place|treat-in-place|non-?transport|treat\s+(?:and|&)\s+(?:release|refer)":  8,   # 10
    r"air\s+(?:medical|ambulance)|medevac|life\s*flight":        6,   # 3
    r"rescue\s+(?:squad|unit|service|team|equipment)|search\s+and\s+rescue":  6,   # 4
    r"\b911\b|\bpsap\b|dispatch":                                4,   # 11 — "dispatch" also hits ride dispatch
    r"\btrauma\b":                                               3,   # 15 — also trauma-informed care
    r"\bstroke\b|\bstemi\b":                                     3,   # 13
}

# Workforce counts ONLY for an org that already has a fire/EMS signal (a name match, a
# FIRE_DESCRIPTION_KEYWORDS hit or an EMS_DEVELOPMENT award). On its own it describes
# ~500 nursing schools, AHECs and hospital programs, which is the RPM base, not this lane.
FIRE_WORKFORCE_KEYWORDS = {
    # first alternative is "ems training" so the note label reads that way
    r"ems\s+training|(?:ems|paramedic|emt|fire)\s+(?:education|training|course|academy|certification|program)"
    r"|fire\s+(?:college|academy)":                             10,   # 11 with a signal
    r"workforce":                                                6,   # 498 overall, 43 with a signal
    r"training":                                                 5,   # 257 overall, 39
    r"certif":                                                   4,   # 63 overall, 5
    r"recruit|retention":                                        4,   # 255 overall, 14
    r"simulation":                                               4,   # 35 overall, 16
    r"continuing\s+education":                                   3,   # 4 overall, 2
}

# activityType bonuses for the lane. Both respect MIN_AWARD_AMOUNT, like the RPM bonus.
FIRE_RELEVANT_ACTIVITY = {"EMS_DEVELOPMENT"}
FIRE_WEIGHTS = {
    "relevant_activity": 20,   # an EMS_DEVELOPMENT award >= MIN_AWARD_AMOUNT (59 orgs)
    "workforce_activity": 10,  # a *WORKFORCE* award, only with a fire/EMS signal
    "award_amount_max":  10,   # same log scale as WEIGHTS, only with a fire/EMS signal
}

# ── noise filters ─────────────────────────────────────────────────────────────

# The Orgs table is derived from Awards.awardeeName, which includes project
# line-items and placeholders alongside real organizations. These drop the rows
# that aren't things you could actually sell to.

# Awards below this are placeholders, not funding — several sit at exactly $1.
# An org whose only relevant award is below this doesn't earn the relevance bonus.
MIN_AWARD_AMOUNT = 25_000

# Case-insensitive substring match on org name. Anything hit here is skipped
# outright: these are project titles, evaluation contracts, and unnamed vendors,
# not organizations with someone to call.
EXCLUDE_NAME_PATTERNS = [
    "tbd",
    "to be determined",
    "program evaluator",
    "landscape assessment",
    "external monitoring contract",
    "presentation",
    "survey tool",
    "at your service",       # "IT Technician At Your Service" — a role, not an org
    "mobile health units",   # program line-item
    "rural hospitals in",    # "35 Rural Hospitals in Oregon" — an aggregate, not a buyer
    "rural health clinics in",
    "public health authorities in",
    ";",                     # a semicolon means the row lists several orgs at once, not
                             # one buyer — e.g. Oregon's 100-clinic pool, or the
                             # AmeriHealth Caritas NH / Boston Medical Center pair. Only
                             # 3 rows match and none was ever targeted; a real single
                             # organisation's name does not contain one
    "orprn, orchwa",         # the ORCHWA joint award listed as one combined row
    "familias en acción,",   # same award, long form. The trailing comma is what keeps
                             # this off the standalone "Familias en Acción" record
    # Added 2026-10-19. Each was checked against all 2771 org names; every hit is a
    # program, bucket or aggregate, and none is a buyer. Hit counts in brackets.
    "various ",              # [2] "Various West Virginia rural hospitals and providers"
    "subgrants",             # [9] "Rural EHR Program Subgrants", "Maternal & Child Health Subgrants"
    "performance monitoring contract",  # [1] "Performance Monitoring Contract, BRFSS"
    "grant program",         # [3] "Rural Health Innovation & Technology (RHIT) Grant Program"
    "rural strong grants",   # [3] South Dakota's grant pool, under three spellings
    "state health program",  # [1] "West Virginia State Health Program"
    "accelerator program",   # [1] "Rural Health Outcomes Accelerator Program (RHOAP)"
    "pilot program",         # [1] "Alabama EMS Treat-in-Place Pilot Program"
    "hub program",           # [1] "Combat Cancer Health Hub Program"
    "health workers program",  # [2] the DSHS Community Health Workers Program, twice
    "wellness program",      # [1] a school district's wellness program line item
    # Added 2026-11-17 with the Fire/EMS lane, which surfaced them. All aggregates or
    # pass-through buckets, none on the RPM shortlist before.
    "ems agencies",          # [1] "Minnesota EMS Agencies"; the "78 EMS agencies ..." forms
                             #     are already caught by ^\d+
    "medical services agencies",  # [1] "Emergency Medical Services agencies" (NC's pool)
    "ems projects",          # [1] "South Dakota Rural Health Transformation EMS Projects"
    "fiscal agent for",      # [1] "Fiscal agent for EMS sustainability and labor & delivery grants"
    # Deliberately NOT patterns: "program" alone would catch "BAART Community Healthcare
    # DBA BAART Programs Omaha"; "council" would catch the Statewide Independent Living
    # Council, a real org.
]

# Regexes for what a substring can't express. A name that *starts* with a number is a
# count of recipients, not a recipient: all 27 such names on 2026-10-19 were aggregates
# ("87 rural Georgia hospitals", "85 primary care practices (see awarded list)",
# "33 Immediate Impact Award projects"). A number inside a name ("Region 4 ...") is fine.
EXCLUDE_NAME_REGEXES = [
    r"^\d+\s",
]
# This list is load-bearing now. With no rank cap, junk names are no longer quietly
# out-ranked off the bottom of the list — they get ticked. Add a pattern whenever one
# shows up in data/leads-shortlist.md.

# Cap on how many rows one state can take. Currently off — the list is meant to be
# inclusive and sifted through by hand, and a cap silently drops well-scoring orgs
# just for sharing a state. Set it to a number (e.g. 4) if one state ever swamps the
# list badly enough to be a problem.
MAX_PER_STATE = None

# ── how many to shortlist per table ───────────────────────────────────────────

# No rank cap on any table: MIN_SCORE below is what decides who gets ticked. Set a
# number here to re-impose a "top N by score" ceiling on a table.
COUNTS = {
    "Orgs":  None,   # buyer candidates — 874 scored after EXCLUDE_NAME_PATTERNS
    "SORHS": None,   # state offices of rural health — 51, all with Email
    "SRHAS": None,   # state rural health associations — 39
}

# Score at or above which a candidate is shortlisted. This is the real gate.
#
# The three tables score on different scales and are NOT comparable — tune each
# separately. Orgs reaches 102 because it stacks award text, activity and amount
# signal; SORHS tops out at 65 and SRHAS at 75, since neither has any award to score.
# A gate of 30 on the connector tables would drop 29 of 51 SORHS and 21 of 39 SRHAS,
# which is why they sit at 0 — every connector is reachable and worth surfacing.
#
# Orgs distribution as of 2026-08-03 (median 35.4, p90 57.5, max 102.5):
#
#     0 → 874 orgs      25 → 548      40 → 295
#    10 → 675           30 → 467      50 → 105
#
MIN_SCORE = {
    "Orgs":  30,   # 467 orgs, spanning 30 of the 36 states present in the base
    # Fire / EMS lane gate, on its own scale (see FIRE_NAME_PATTERNS). A fire-named
    # org clears it on name alone (40), so does a named EMS agency (30). Award text
    # alone needs more than a passing mention: "EMS" (12) plus a large award (~8) is 20.
    "Orgs_fire": 30,
    "SORHS":  0,   # all 51
    "SRHAS":  0,   # all 39
}

# ── scoring weights ───────────────────────────────────────────────────────────

# Score is the sum of whichever components apply. Tune these freely — that's the
# whole point of this file. There is no geography component; see the top of the file.
WEIGHTS = {
    "tier_high":         20,   # States.abstractFitTier == "High"
    "tier_med":          10,   # States.abstractFitTier == "Med"
    "respiratory":       25,   # States.mentionsRespiratory == "Y"        (only OH, WV)
    "remote_monitoring": 15,   # States.mentionsRemoteMonitoring == "Y"   (21 states)
    "relevant_activity": 20,   # org holds an award in RELEVANT_ACTIVITY
    "award_amount_max":  10,   # log-scaled by federalAmount, capped at this
}

# ── per-table extras ──────────────────────────────────────────────────────────

# SORHS and SRHAS carry no enrichment fields of their own, so they score off the
# state(s) they cover (via the States join) plus their own native columns.

SORHS_RULES = {
    "require_email":       True,   # drop rows with no Email — unreachable
    "contact_count_bonus":    5,   # flat bonus if Contact Count > 0
}

# Breadth bonus: an association covering more states is a wider connector. 38 of the 39
# cover a single state (→10); the one multi-state association covers six (→40).
SRHAS_RULES = {
    "per_state_covered": 10,   # per entry in "States Covered"
    "cap":               40,   # ceiling on that breadth bonus
}
