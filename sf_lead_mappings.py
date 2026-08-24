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
# Lead.LastName is required by Salesforce and these are org-level leads with
# no named contact, so the org name goes into both Company and LastName.
_CORE_LEAD_FIELDS = {
    "Company": "orgName",
    "LastName": "orgName",
    "Email": "Email",
    "Phone": "Phone",
    "Website": "Website",
    "State": "state",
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
