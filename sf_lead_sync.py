"""Airtable -> Salesforce lead sync: pushes one segment's Target records to Leads.

Reads a segment's table from the **main** base (`AIRTABLE_BASE_ID`), filtered
to `Target Status = "Target"`, and upserts each row into Salesforce as a Lead
keyed on `Airtable_Record_Id__c`. Safe to re-run: the external-ID upsert
updates existing Leads rather than duplicating them.

    python sf_lead_sync.py sorhs --dry-run   # print payloads, no writes
    python sf_lead_sync.py sorhs             # create/update Leads

Segments are rolled out one at a time as contact data becomes available — see
`sf_lead_mappings.py` for which are enabled and what the rest are blocked on.

Reads `Target Status` but never writes it, per the field-ownership rule in
CLAUDE.md.
"""

import os
import sys

import requests
from dotenv import load_dotenv
from pyairtable import Api as AirtableApi

from sf_auth_test import SF_API_VERSION, sf_authenticate
from sf_lead_mappings import FIELD_FALLBACKS, SEGMENTS, TARGET_FILTER

load_dotenv()

AIRTABLE_TOKEN = os.environ["AIRTABLE_TOKEN"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]


def parse_args():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or args[0] not in SEGMENTS:
        print(f"usage: python sf_lead_sync.py <segment> [--dry-run]")
        print(f"segments: {', '.join(SEGMENTS)}")
        sys.exit(1)
    return args[0], "--dry-run" in sys.argv


def fetch_records(segment):
    table = AirtableApi(AIRTABLE_TOKEN).table(AIRTABLE_BASE_ID, segment["table"])
    return table.all(formula=TARGET_FILTER)


def resolve_field(fields, sf_field, at_field):
    """The Airtable value for one Lead field, honouring FIELD_FALLBACKS.

    Preferred field, then the fallback field, then the literal default. Returns
    None when nothing resolves, which the caller drops from the payload — an
    empty Airtable field should leave the existing Salesforce value alone, not
    blank it.
    """
    value = fields.get(at_field)
    if value:
        return value

    fallback_field, default = FIELD_FALLBACKS.get(sf_field, (None, None))
    if fallback_field:
        value = fields.get(fallback_field)
        if value:
            return value
    return default


def build_lead_payload(fields, segment):
    payload = {}
    for sf_field, at_field in segment["lead_fields"].items():
        value = resolve_field(fields, sf_field, at_field)
        if value:
            payload[sf_field] = value

    parts = []
    for label, at_field in segment["description_parts"]:
        value = fields.get(at_field)
        if value:
            parts.append(f"{label}: {value}" if label else value)
    if parts:
        payload["Description"] = "\n".join(parts)

    payload["Airtable_Source_Table__c"] = segment["source_table_value"]
    return payload


def upsert_lead(access_token, instance_url, record_id, payload):
    url = (
        f"{instance_url}/services/data/{SF_API_VERSION}/sobjects/"
        f"Lead/Airtable_Record_Id__c/{record_id}"
    )
    r = requests.patch(
        url, json=payload, headers={"Authorization": f"Bearer {access_token}"}, timeout=30
    )
    r.raise_for_status()
    return r.status_code


def main():
    name, dry_run = parse_args()
    segment = SEGMENTS[name]

    if not segment["enabled"]:
        print(f"Segment '{name}' is not enabled: {segment['blocked_on']}")
        print("Enable it in sf_lead_mappings.py once that's resolved.")
        sys.exit(1)

    records = fetch_records(segment)
    print(f"Found {len(records)} {segment['table']} records at Target Status = 'Target'")

    if not dry_run:
        access_token, instance_url = sf_authenticate()

    created = updated = 0
    for record in records:
        payload = build_lead_payload(record["fields"], segment)
        if dry_run:
            print(f"[dry-run] would upsert {record['id']}: {payload}")
            continue
        status = upsert_lead(access_token, instance_url, record["id"], payload)
        if status == 201:
            created += 1
            action = "created"
        else:
            updated += 1
            action = "updated"
        print(f"{action} Lead for {record['id']} ({payload.get('Company')})")

    if dry_run:
        print(f"\n[dry-run] would upsert {len(records)} Leads from {name}.")
    else:
        print(f"\n{name}: {created} created, {updated} updated ({len(records)} total).")


if __name__ == "__main__":
    main()
