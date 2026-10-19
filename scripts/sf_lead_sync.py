"""Airtable -> Salesforce lead sync: pushes one segment's Target records to Leads.

Reads a segment's table from the **main** base (`AIRTABLE_BASE_ID`), filtered
to `Target Status = "Target"`, and upserts each row into Salesforce as a Lead
keyed on `Airtable_Record_Id__c`. Safe to re-run: the external-ID upsert
updates existing Leads rather than duplicating them.

    python scripts/sf_lead_sync.py sorhs --dry-run   # print payloads, no writes
    python scripts/sf_lead_sync.py sorhs             # create/update Leads

Segments are rolled out one at a time as contact data becomes available — see
`sf_lead_mappings.py` for which are enabled and what the rest are blocked on.

Reads `Target Status` but never writes it, per the field-ownership rule in
CLAUDE.md.
"""

import os
import sys

import requests
from dotenv import load_dotenv
from airtable_client import make_api

from sf_auth_test import SF_API_VERSION, sf_authenticate
from sf_lead_mappings import FIELD_FALLBACKS, SEGMENTS, TARGET_FILTER

load_dotenv()

AIRTABLE_TOKEN = os.environ["AIRTABLE_TOKEN"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]


def parse_args():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1 or args[0] not in SEGMENTS:
        print(f"usage: python scripts/sf_lead_sync.py <segment> [--dry-run]")
        print(f"segments: {', '.join(SEGMENTS)}")
        sys.exit(1)
    return args[0], "--dry-run" in sys.argv


def fetch_records(segment):
    table = make_api(AIRTABLE_TOKEN).table(AIRTABLE_BASE_ID, segment["table"])
    return table.all(formula=segment_filter(segment))


def segment_filter(segment):
    gate = segment.get("require_checkbox")
    if gate:
        return f"AND({TARGET_FILTER}, {{{gate}}})"
    return TARGET_FILTER


def resolve_field(fields, sf_field, at_field):
    """The Airtable value for one Lead field, honouring FIELD_FALLBACKS.

    Preferred field, then the fallback field, then the literal default. Returns
    None when nothing resolves, which the caller drops from the payload — an
    empty Airtable field should leave the existing Salesforce value alone, not
    blank it.
    """
    value = _clean(fields.get(at_field))
    if value:
        return value

    fallback_field, default = FIELD_FALLBACKS.get(sf_field, (None, None))
    if fallback_field:
        value = _clean(fields.get(fallback_field))
        if value:
            return value
    return default


def _clean(value):
    """Strip edge whitespace from a string cell; leave everything else alone.

    Hand-entered contact cells carry stray spaces (`'andy@x.org '`, `' 928-...'`),
    and Salesforce rejects an Email with any whitespace in it — which, because
    upsert_lead raises, used to abort the run for every record after it. Only
    the edges are touched: an internal space (`'info@ x.org'`) is a data error
    to fix in Airtable, not something to guess at here.
    """
    if isinstance(value, str):
        return value.strip()
    return value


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
    print(f"Found {len(records)} {segment['table']} records matching {segment_filter(segment)}")

    skip_ids = segment.get("skip_record_ids", set())
    if skip_ids:
        skipped = [r for r in records if r["id"] in skip_ids]
        records = [r for r in records if r["id"] not in skip_ids]
        for r in skipped:
            print(f"skipping {r['id']} ({r['fields'].get('orgName')}): in skip_record_ids")
        missing = skip_ids - {r["id"] for r in skipped}
        if missing:
            # A skip id that matched nothing is either a deleted row or a typo;
            # either way the list is stale and should be looked at, not trusted.
            print(f"WARNING: {len(missing)} skip_record_ids not found in Target rows: {sorted(missing)}")
        print(f"{len(records)} records after skips")

    if not dry_run:
        access_token, instance_url = sf_authenticate()

    created = updated = 0
    failed = []
    for record in records:
        payload = build_lead_payload(record["fields"], segment)
        if dry_run:
            print(f"[dry-run] would upsert {record['id']}: {payload}")
            continue
        try:
            status = upsert_lead(access_token, instance_url, record["id"], payload)
        except requests.HTTPError as e:
            # One bad row (an Email Salesforce won't accept, say) must not take
            # the rest of the segment down with it. Report and keep going; the
            # non-zero exit at the end is what says the run was not clean.
            failed.append(record["id"])
            print(f"FAILED {record['id']} ({payload.get('Company')}): {e.response.text}")
            continue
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
        print(f"\n{name}: {created} created, {updated} updated, {len(failed)} failed ({len(records)} total).")
        if failed:
            sys.exit(1)


if __name__ == "__main__":
    main()
