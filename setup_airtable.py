"""
Creates the 4 Airtable tables (States, Awards, Opportunities, Events)
in the base specified by AIRTABLE_BASE_ID.

Run once before the first sync:
    python setup_airtable.py
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ["AIRTABLE_TOKEN"]
BASE_ID = os.environ["AIRTABLE_BASE_ID"]

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

META_URL = f"https://api.airtable.com/v0/meta/bases/{BASE_ID}/tables"


def existing_table_names() -> set[str]:
    r = requests.get(META_URL, headers=HEADERS)
    r.raise_for_status()
    return {t["name"] for t in r.json()["tables"]}


def create_table(payload: dict) -> dict:
    r = requests.post(META_URL, headers=HEADERS, json=payload)
    if r.status_code == 422 and "already exists" in r.text:
        print(f"  ↳ table '{payload['name']}' already exists, skipping")
        return {}
    r.raise_for_status()
    return r.json()


# ── field helpers ─────────────────────────────────────────────────────────────

def text(name):
    return {"name": name, "type": "singleLineText"}

def multiline(name):
    return {"name": name, "type": "multilineText"}

def number(name):
    return {"name": name, "type": "number", "options": {"precision": 0}}

def currency(name):
    return {
        "name": name,
        "type": "currency",
        "options": {"precision": 2, "symbol": "$"},
    }

def date_field(name):
    return {
        "name": name,
        "type": "date",
        "options": {"dateFormat": {"name": "iso"}},
    }

def single_select(name, choices: list[str]):
    return {
        "name": name,
        "type": "singleSelect",
        "options": {"choices": [{"name": c} for c in choices]},
    }

def multi_select(name, choices: list[str]):
    return {
        "name": name,
        "type": "multipleSelects",
        "options": {"choices": [{"name": c} for c in choices]},
    }

def url_field(name):
    return {"name": name, "type": "url"}


# ── table definitions ─────────────────────────────────────────────────────────

TABLES = [
    {
        "name": "States",
        "description": "RCJ state-level summary data",
        "fields": [
            text("code"),          # primary field
            text("name"),
            text("region"),
            number("cahCount"),
            currency("awardTotal"),
            number("awardeeCount"),
            date_field("lastActivity"),
        ],
    },
    {
        "name": "Awards",
        "description": "RCJ award records",
        "fields": [
            text("id"),            # primary field
            text("state"),
            text("fiscalYear"),
            text("awardeeName"),
            currency("federalAmount"),
            single_select("activityType", [
                "Centers of Excellence",
                "Workforce",
                "Telehealth",
                "Infrastructure",
                "Care Delivery",
                "Planning",
                "Other",
            ]),
            multiline("programDescription"),
        ],
    },
    {
        "name": "Opportunities",
        "description": "RCJ funding opportunities",
        "fields": [
            text("id"),            # primary field
            text("title"),
            single_select("type", ["RFP", "RFA", "NOFO", "GRANT", "AWARD", "IFB"]),
            text("state"),
            single_select("status", ["OPEN", "CLOSING_SOON", "UPCOMING", "AMENDED", "CLOSED"]),
            multiline("summary"),
            currency("budgetMax"),
            date_field("dueDate"),
            url_field("sourceUrl"),
        ],
    },
    {
        "name": "Events",
        "description": "RCJ upcoming events",
        "fields": [
            text("id"),            # primary field
            text("title"),
            text("state"),
            single_select("eventType", [
                "WEBINAR", "CONFERENCE", "WORKSHOP", "MEETING",
                "TRAINING", "OTHER",
            ]),
            single_select("status", ["UPCOMING", "LIVE", "COMPLETED", "CANCELLED"]),
            date_field("startAt"),
            text("hostAgency"),
            url_field("registrationUrl"),
            multi_select("topics", [
                "Workforce", "Care Delivery", "Quality", "Implementation",
                "Technology", "Finance", "Policy", "Community Health", "Other",
            ]),
        ],
    },
]


def link_field(name, linked_table_id):
    return {"name": name, "type": "multipleRecordLinks", "options": {"linkedTableId": linked_table_id}}


def get_table_id(name: str) -> str:
    r = requests.get(META_URL, headers=HEADERS)
    r.raise_for_status()
    return next(t["id"] for t in r.json()["tables"] if t["name"] == name)


def main():
    existing = existing_table_names()
    for table in TABLES:
        if table["name"] in existing:
            print(f"✓ '{table['name']}' already exists — skipping")
            continue
        print(f"Creating '{table['name']}' …")
        result = create_table(table)
        if result:
            print(f"  ✓ created (id={result.get('id', '?')})")

    # Orgs depends on Awards' table id for its linkedAwards field, so it's built
    # after Awards is guaranteed to exist rather than being a static TABLES entry.
    orgs_table = {
        "name": "Orgs",
        "description": "Unique awardee organizations derived from Awards",
        "fields": [
            text("orgName"),        # primary field
            text("state"),
            text("entityType"),
            number("awardCount"),
            link_field("linkedAwards", get_table_id("Awards")),
            text("layer"),
            number("fitScore"),
            text("connectorValue"),
            text("rhtpLane"),
        ],
    }
    if orgs_table["name"] in existing:
        print(f"✓ '{orgs_table['name']}' already exists — skipping")
    else:
        print(f"Creating '{orgs_table['name']}' …")
        result = create_table(orgs_table)
        if result:
            print(f"  ✓ created (id={result.get('id', '?')})")

    print("\nDone — Airtable schema ready.")


if __name__ == "__main__":
    main()
