"""
Airotone — BD shortlist criteria.

This is the tuning surface. Everything here is lists and numbers; the mechanics
live in shortlist_leads.py and shouldn't need editing when criteria change.

Scoring, not filtering: every candidate gets a score and the top N per table are
shortlisted. That's deliberate — a hard filter on TARGET_STATES yields only 9 orgs,
because 6 of the 11 burden states have no awardees reported upstream yet (their RHT
abstracts said "Subrecipients: To be determined"). Scoring keeps burden states at the
top of the list without letting upstream data gaps produce an empty queue.

After editing anything here, re-run:  python shortlist_leads.py
"""

# ── target states ─────────────────────────────────────────────────────────────

# Rural COPD/asthma burden — user domain knowledge, not derived from the RHT data.
# Deliberately broader than the abstracts' own respiratory signal: only OH and WV
# named respiratory conditions explicitly in their funded plans, but the disease
# burden is real in all of these.
TARGET_STATES = [
    "WV", "KY", "AL", "TN", "MS", "AK", "IN", "LA", "OH", "MO", "ME",
]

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
]
# Expect to keep adding to this. Orgs is keyed on Awards.awardeeName, which mixes
# real entities with program line-items, so new junk surfaces as criteria loosen —
# add a pattern when you spot one in the report.

# Cap how many rows one state can take, so a single well-populated state can't
# crowd out the rest of the list. Michigan alone took 9 of 32 slots without this.
# Set to None to disable.
MAX_PER_STATE = 4

# ── how many to shortlist per table ───────────────────────────────────────────

COUNTS = {
    "Orgs":  32,   # buyer candidates
    "SORHS": 12,   # state offices of rural health — connectors, all have Primary Email
    "SRHAS":  6,   # state rural health associations — connectors, multi-state
}

# ── scoring weights ───────────────────────────────────────────────────────────

# Score is the sum of whichever components apply. Tune these freely — that's the
# whole point of this file. For reference, a West Virginia org currently scores
# 40 (burden) + 20 (High tier) + 25 (respiratory) + 15 (remote monitoring) = 100
# before any award signal, so OH and WV rise to the top on their own.
WEIGHTS = {
    "burden_state":      40,   # state is in TARGET_STATES
    "tier_high":         20,   # States.abstractFitTier == "High"
    "tier_med":          10,   # States.abstractFitTier == "Med"
    "respiratory":       25,   # States.mentionsRespiratory == "Y"        (only OH, WV)
    "remote_monitoring": 15,   # States.mentionsRemoteMonitoring == "Y"
    "relevant_activity": 20,   # org holds an award in RELEVANT_ACTIVITY
    "award_amount_max":  10,   # log-scaled by federalAmount, capped at this
}

# ── per-table extras ──────────────────────────────────────────────────────────

# SORHS and SRHAS carry no enrichment fields of their own, so they score off the
# state(s) they cover (via the States join) plus their own native columns.

SORHS_RULES = {
    "require_email":       True,   # drop rows with no Primary Email — unreachable
    "contact_count_bonus":    5,   # flat bonus if Contact Count > 0
}

SRHAS_RULES = {
    "per_burden_state_covered": 10,   # per TARGET_STATES entry in "States Covered"
    "cap":                      40,   # ceiling on that overlap bonus
}
