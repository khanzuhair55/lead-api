"""Per-segment configuration for the Airtable -> Salesforce lead sync.

The tuning surface for `sf_lead_sync.py`, in the same spirit as
`shortlist_criteria.py` is for `shortlist_leads.py`: this file holds what
differs between segments, that one holds the mechanics.

Source of truth is the **main** base (`AIRTABLE_BASE_ID`), filtered on
`Target Status = "Target"` — not the `Rural Pipeline` staging base. The
staging base stays the human review surface; code reads the operational base
directly so contact-enrichment has writable fields to land in (synced fields
in the staging base are read-only). See RURAL_PIPELINE.md.

Segments are rolled out one at a time as contact data becomes available.
`enabled: False` means the segment is defined but refuses to run — the
`blocked_on` string says why.
"""

# Airtable field names are shared across all four tables for the core
# contact/identity fields, so this base mapping is reused per segment.
_CORE_LEAD_FIELDS = {
    "Company":   "orgName",
    "FirstName": "firstName",
    "LastName":  "lastName",
    "Email":     "Email",
    "Phone":     "Phone",
    "Website":   "Website",
    "State":     "fullState",
}

# What to do when the preferred Airtable field above is empty:
# (fallback Airtable field or None, literal default or None).
#
# `State` prefers the spelled-out `fullState` (written by fill_full_state.py from
# States.name) so email-template merge fields read "Alaska", not "AK". It falls
# back to the 2-letter code rather than sending nothing, so an unfilled row — a
# new Org before the nightly fill, or a Facilities territory code that `States`
# has no row for — degrades to the old behaviour instead of going blank.
#
# `LastName` is required by Salesforce and rejects the insert if blank, so it
# always resolves to something. It has no fallback *field*: chaining it back to
# `orgName` is exactly the bug this replaces — it put the organization in the
# salutation and carried the org name onto the Contact at Lead conversion.
# "Unknown" is a deliberate literal placeholder, greppable and obviously not a
# real name. `LastName = "Unknown"` is the research queue: every row where no
# person has been identified yet. Do not rename it to something cleverer, and do
# not write it back into Airtable — a blank `lastName` there is what separates
# "researched, nobody found" from "not yet researched".
FIELD_FALLBACKS = {
    "State":    ("state", None),
    "LastName": (None, "Unknown"),
}

TARGET_FILTER = "{Target Status}='Target'"

SEGMENTS = {
    "sorhs": {
        "table": "SORHS",
        "source_table_value": "SORHS",
        "enabled": True,
        "blocked_on": None,
        "lead_fields": _CORE_LEAD_FIELDS,
        # (label, airtable field) — label of None means the value goes in bare
        "description_parts": [
            ("Org type", "orgType"),
            ("NOSORH profile", "NOSORH Profile URL"),
            (None, "BD Shortlist Notes"),
        ],
    },
    "orgs": {
        "table": "Orgs",
        "source_table_value": "Orgs",
        "enabled": False,
        # Reading the main base also sidesteps the staging base's stale rows —
        # 15 of its 385 Orgz rows are records already decided against. See
        # RURAL_PIPELINE.md.
        "blocked_on": "no contact data — 0 of 370 Target rows have Email or Phone",
        "lead_fields": _CORE_LEAD_FIELDS,
        "description_parts": [
            ("Org type", "orgType"),
            (None, "BD Shortlist Notes"),
        ],
    },
    "srhas": {
        "table": "SRHAS",
        "source_table_value": "SRHAS",
        "enabled": False,
        "blocked_on": "no contact data — 0 of 39 Target rows have Email or Phone",
        "lead_fields": _CORE_LEAD_FIELDS,
        "description_parts": [
            ("Org type", "orgType"),
            ("RHIhub", "RHIhub Detail URL"),
            (None, "Description"),
            (None, "BD Shortlist Notes"),
        ],
    },
    "facilities": {
        "table": "Facilities",
        "source_table_value": "Facilities",
        "enabled": False,
        "blocked_on": (
            "deliberately deferred — 75 of 105 Target rows have Phone but 0 have "
            "Email; rolling segments out one at a time"
        ),
        "lead_fields": {
            **_CORE_LEAD_FIELDS,
            "Street": "Address",
            "City": "City",
            "PostalCode": "Zip",
        },
        "description_parts": [
            ("Facility type", "orgType"),
            ("NPI", "NPI"),
            ("CCN", "CCN"),
            (None, "BD Shortlist Notes"),
        ],
    },
}
