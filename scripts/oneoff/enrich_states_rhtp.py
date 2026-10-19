"""
Airotone — Enrich Airtable States table from rhtp_50state_airotone_bd.csv

Step 1: Create 9 new fields on States (skip if already exist)
Step 2: Patch each State record matched by stateCode → code

Usage:  python scripts/oneoff/enrich_states_rhtp.py
"""

import csv
import os
import time
import requests
from dotenv import load_dotenv
from pyairtable import Api as AirtableApi
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from paths import SEEDS  # noqa: E402

load_dotenv()

TOKEN        = os.environ["AIRTABLE_TOKEN"]
BASE_ID      = os.environ["AIRTABLE_BASE_ID"]
CSV_PATH     = os.path.join(SEEDS, "rhtp_50state_airotone_bd.csv")
TABLE_NAME   = "States"
META_BASE    = f"https://api.airtable.com/v0/meta/bases/{BASE_ID}/tables"
HEADERS      = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

# ── field definitions ─────────────────────────────────────────────────────────

NEW_FIELDS = [
    {"name": "fundingFY26_M",          "type": "number",       "options": {"precision": 1}},
    {"name": "airotoneFitScore",        "type": "number",       "options": {"precision": 0}},
    {"name": "airotoneFitTier",         "type": "singleSelect", "options": {"choices": [{"name": "High"}, {"name": "Med"}, {"name": "Low"}]}},
    {"name": "rpmPolicyCommitment",     "type": "singleSelect", "options": {"choices": [{"name": "Y"}, {"name": "N"}]}},
    {"name": "techStartupFund",         "type": "singleSelect", "options": {"choices": [{"name": "Y"}, {"name": "N"}]}},
    {"name": "mentionsTelehealth",      "type": "singleSelect", "options": {"choices": [{"name": "Y"}, {"name": "N"}]}},
    {"name": "mentionsRPM",             "type": "singleSelect", "options": {"choices": [{"name": "Y"}, {"name": "N"}]}},
    {"name": "mentionsChronicDisease",  "type": "singleSelect", "options": {"choices": [{"name": "Y"}, {"name": "N"}]}},
    {"name": "airotoneFitNotes",        "type": "multilineText"},
]

# ── Step 1: create fields ─────────────────────────────────────────────────────

def get_existing_fields(table_id: str) -> set[str]:
    r = requests.get(META_BASE, headers=HEADERS)
    r.raise_for_status()
    for t in r.json()["tables"]:
        if t["id"] == table_id:
            return {f["name"] for f in t["fields"]}
    return set()


def create_fields(table_id: str) -> int:
    existing = get_existing_fields(table_id)
    created = 0
    for field in NEW_FIELDS:
        if field["name"] in existing:
            print(f"  ↳ '{field['name']}' already exists — skipping")
            continue
        r = requests.post(
            f"{META_BASE}/{table_id}/fields",
            headers=HEADERS,
            json=field,
        )
        if r.status_code == 200:
            print(f"  ✓ created '{field['name']}'")
            created += 1
        else:
            print(f"  ✗ failed '{field['name']}': {r.status_code} {r.text[:120]}")
    return created


# ── Step 2: read CSV and patch records ────────────────────────────────────────

def read_csv() -> dict[str, dict]:
    """Return dict keyed by stateCode."""
    rows = {}
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["stateCode"].strip()] = row
    return rows


def coerce_number(val: str):
    try:
        return float(val) if val.strip() else None
    except ValueError:
        return None


def build_patch(row: dict) -> dict:
    """Map CSV columns to Airtable field values."""
    def yn(col):
        v = row.get(col, "").strip()
        return v if v in ("Y", "N") else None

    fields = {}

    n = coerce_number(row.get("fundingFY26_M", ""))
    if n is not None:
        fields["fundingFY26_M"] = n * 1_000_000

    s = coerce_number(row.get("airotoneFitScore", ""))
    if s is not None:
        fields["airotoneFitScore"] = int(s)

    tier = row.get("airotoneFitTier", "").strip()
    if tier in ("High", "Med", "Low"):
        fields["airotoneFitTier"] = tier

    for col in ("rpmPolicyCommitment", "techStartupFund",
                "mentionsTelehealth", "mentionsRPM", "mentionsChronicDisease"):
        v = yn(col)
        if v:
            fields[col] = v

    notes = row.get("airotoneFitNotes", "").strip()
    if notes:
        fields["airotoneFitNotes"] = notes

    return fields


def patch_records(table, csv_rows: dict[str, dict]) -> tuple[int, list[str]]:
    # Fetch all State records to build code → record_id map
    at_records = table.all(fields=["code"])
    code_to_id = {r["fields"].get("code", ""): r["id"] for r in at_records}

    updated = 0
    not_found = []

    for state_code, row in csv_rows.items():
        if state_code not in code_to_id:
            not_found.append(state_code)
            continue

        record_id = code_to_id[state_code]
        fields = build_patch(row)
        if not fields:
            print(f"  {state_code} — no data to write, skipping")
            continue

        table.update(record_id, fields)
        print(f"  {state_code} — updated ({len(fields)} fields)")
        updated += 1
        time.sleep(0.25)

    return updated, not_found


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    at = AirtableApi(TOKEN)
    base = at.base(BASE_ID)
    table = base.table(TABLE_NAME)

    # Get States table ID for metadata API
    r = requests.get(META_BASE, headers=HEADERS)
    r.raise_for_status()
    table_id = next(t["id"] for t in r.json()["tables"] if t["name"] == TABLE_NAME)

    print("=" * 60)
    print("Airotone — States enrichment")
    print("=" * 60)

    print(f"\n[1/2] Creating fields on '{TABLE_NAME}' …")
    n_created = create_fields(table_id)

    print(f"\n[2/2] Patching state records from CSV …")
    csv_rows = read_csv()
    print(f"  {len(csv_rows)} states in CSV")
    n_updated, not_found = patch_records(table, csv_rows)

    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"  Fields created  : {n_created}")
    print(f"  Records updated : {n_updated}")
    if not_found:
        print(f"  Not found ({len(not_found)}): {', '.join(not_found)}")
    else:
        print(f"  Not found       : none")
    print("=" * 60)


if __name__ == "__main__":
    main()
