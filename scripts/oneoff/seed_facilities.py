"""
One-time seed: creates the Facilities table and loads it from
data/seeds/facilities_merged.csv (RHC/CAH/FQHC roster, ~9,804 rows).

Not part of the nightly sync — this table has no upstream source that changes,
so there's nothing to re-sync. Safe to rerun: refuses to touch the table if it
already exists rather than inserting duplicates. See FACILITIES.md for the
column-merge rationale and known data-quality quirks in the source CSV.
    python scripts/oneoff/seed_facilities.py
"""

import csv
import os
import sys

import requests
from dotenv import load_dotenv
from pyairtable import Api as AirtableApi
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from paths import SEEDS  # noqa: E402

load_dotenv()

TOKEN = os.environ["AIRTABLE_TOKEN"]
BASE_ID = os.environ["AIRTABLE_BASE_ID"]

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

META_URL = f"https://api.airtable.com/v0/meta/bases/{BASE_ID}/tables"
CSV_PATH = os.path.join(SEEDS, "facilities_merged.csv")

TABLE_NAME = "Facilities"


# ── field helpers (mirrors setup_airtable.py) ──────────────────────────────────

def text(name):
    return {"name": name, "type": "singleLineText"}

def multiline(name):
    return {"name": name, "type": "multilineText"}

def single_select(name, choices: list[str]):
    return {
        "name": name,
        "type": "singleSelect",
        "options": {"choices": [{"name": c} for c in choices]},
    }


FACILITIES_TABLE = {
    "name": TABLE_NAME,
    "description": "RHC/CAH/FQHC facility roster, seeded from data/seeds/facilities_merged.csv",
    "fields": [
        text("orgName"),        # primary field
        text("Legal Name"),
        single_select("Facility Type", ["RHC", "CAH", "FQHC"]),
        text("NPI"),             # text, not number — preserves exactness
        text("CCN"),             # free text; not a reliable unique key, see FACILITIES.md
        text("Address"),
        text("City"),
        text("state"),
        text("Zip"),             # text — a number field would strip leading zeros
        text("Phone"),
        multiline("Website"),
    ],
}


def existing_table_names() -> set[str]:
    r = requests.get(META_URL, headers=HEADERS)
    r.raise_for_status()
    return {t["name"] for t in r.json()["tables"]}


def create_table(payload: dict) -> dict:
    r = requests.post(META_URL, headers=HEADERS, json=payload)
    r.raise_for_status()
    return r.json()


def load_rows(path: str) -> list[dict]:
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        return [
            {k: v for k, v in row.items() if v}  # drop blank fields
            for row in reader
        ]


def main():
    if TABLE_NAME in existing_table_names():
        print(f"✗ '{TABLE_NAME}' already exists — refusing to re-seed. "
              f"Delete the table in Airtable first if you really want to redo this.")
        sys.exit(1)

    print(f"Creating '{TABLE_NAME}' …")
    result = create_table(FACILITIES_TABLE)
    print(f"  ✓ created (id={result.get('id', '?')})")

    rows = load_rows(CSV_PATH)
    print(f"Read {len(rows)} rows from {CSV_PATH}")

    at = AirtableApi(TOKEN)
    table = at.base(BASE_ID).table(TABLE_NAME)

    created = table.batch_create(rows, typecast=True)

    print(f"\nDone — {len(created)} records created in '{TABLE_NAME}'.")
    if len(created) != len(rows):
        print(f"  ⚠ row count mismatch: read {len(rows)}, created {len(created)}")


if __name__ == "__main__":
    main()
