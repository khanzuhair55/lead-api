"""One-off: push every fire org in Orgs to Salesforce as a Lead (2026-11-17).

Asked for explicitly by the owner: all fire departments and fire-related orgs that
are in Airtable now go to Salesforce, **bypassing the `orgs` segment's gate**
(`Target Status = Target` AND `sfready`). Same precedent as the 2026-10-13 Florida
batch (SALESFORCE.md), except this script is committed so the batch is auditable.

"Fire org" uses the Fire/EMS shortlist lane's own rule, so the two can't disagree:
`shortlist_leads.fire_score()` labels an org `fire dept` (name contains "fire", VFD,
FPD ...) or `fire` (award text mentions fire, after FIRE_NOISE_CONTEXT). It is not
the whole Fire/EMS lane: standalone EMS agencies are not pushed by this script.

Payloads come from `sf_lead_sync.build_lead_payload()` with the `orgs` segment, and
each Lead is keyed on the Airtable record id, so when the `orgs` segment is enabled
later it updates these Leads in place rather than duplicating them. Rows pushed
outside the gate say so in `Description`.

Reads Airtable, never writes it. Writes Salesforce only with --apply.

    python scripts/oneoff/sf_push_fire_orgs.py            # dry run: list + payloads
    python scripts/oneoff/sf_push_fire_orgs.py --apply    # create/update the Leads
"""

import os
import sys
from collections import defaultdict

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # scripts/
from dotenv import load_dotenv  # noqa: E402

from paths import ROOT  # noqa: E402

load_dotenv(os.path.join(ROOT, ".env"))

from airtable_client import make_api  # noqa: E402
from sf_auth_test import SF_API_VERSION, sf_authenticate  # noqa: E402
from sf_lead_mappings import SEGMENTS  # noqa: E402
from sf_lead_sync import build_lead_payload, upsert_lead  # noqa: E402
from shortlist_leads import fire_score, is_excluded  # noqa: E402

BATCH_NOTE = "Pushed outside Target/sfready gate (fire batch 2026-11-17)"

# Matched by the fire rule but deliberately not pushed. Pinned by record id, as in
# `skip_record_ids` on the srhas segment, so the list can't widen silently.
SKIP = {
    "recncwCem4iJ0Lfe6": "Pulsara: a vendor whose award serves Fire/EMS providers, not a fire org",
    "reciInrv1QCHqxDHm": "City of Ponca City - Ponca City Fire Department/Ambulance Service: "
                         "empty twin of recwGTbsSTZtxLX49, which is pushed instead",
    "rec2T7gR4fGIysKcA": "Red White & Blue Fire Protection District: already a hand-made Lead "
                         "(00QVq00000wfQa2MAE, 'Red White & Blue Fire', 2026-11-04, no Airtable "
                         "key); pushing would create a second Lead for the same org",
}

ORG_FIELDS = ["orgName", "state", "fullState", "orgType", "firstName", "lastName", "Email",
              "Phone", "Website", "Target Status", "sfready", "BD Shortlist Notes", "BD Lanes"]


def fire_orgs():
    base = make_api(os.environ["AIRTABLE_TOKEN"]).base(os.environ["AIRTABLE_BASE_ID"])
    awards = defaultdict(list)
    for r in base.table("Awards").all(
            fields=["awardeeName", "activityType", "federalAmount", "programDescription"]):
        awards[(r["fields"].get("awardeeName") or "").strip()].append(r["fields"])

    picked = []
    for rec in base.table("Orgs").all(fields=ORG_FIELDS):
        name = (rec["fields"].get("orgName") or "").strip()
        if not name or is_excluded(name):
            continue
        _, why = fire_score(name, awards.get(name, []))
        if "fire dept" in why or "fire" in why:
            picked.append(rec)
    return sorted(picked, key=lambda r: ((r["fields"].get("state") or ""),
                                         r["fields"].get("orgName") or ""))


def payload_for(rec):
    f = rec["fields"]
    payload = build_lead_payload(f, SEGMENTS["orgs"])
    gated = f.get("Target Status") == "Target" and f.get("sfready")
    if not gated:
        payload["Description"] = "\n".join(
            p for p in (payload.get("Description"), BATCH_NOTE) if p)
    return payload


def main():
    apply = "--apply" in sys.argv
    recs = fire_orgs()
    skipped = [r for r in recs if r["id"] in SKIP]
    recs = [r for r in recs if r["id"] not in SKIP]
    missing = set(SKIP) - {r["id"] for r in skipped}
    for r in skipped:
        print(f"skipping {r['id']}: {SKIP[r['id']]}")
    if missing:
        print(f"WARNING: SKIP ids not matched by the fire rule: {sorted(missing)}")

    print(f"\n{len(recs)} fire orgs to push" + ("" if apply else " (dry run)") + "\n")
    payloads = [(r, payload_for(r)) for r in recs]
    for r, p in payloads:
        f = r["fields"]
        gate = "Target+sfready" if (f.get("Target Status") == "Target" and f.get("sfready")) \
            else (f.get("Target Status") or "undecided")
        print(f"{r['id']}  [{gate}]  {p.get('Company')}  ({p.get('State')})")
        for k in ("FirstName", "LastName", "Email", "Phone", "Website"):
            if k in p:
                print(f"    {k}: {p[k]}")
        print("    Description: " + p.get("Description", "").replace("\n", " | "))

    if not apply:
        print(f"\n[dry run] would upsert {len(payloads)} Leads. Re-run with --apply.")
        return

    token, instance = sf_authenticate()
    created = updated = 0
    failed = []
    for r, p in payloads:
        try:
            status = upsert_lead(token, instance, r["id"], p)
        except requests.HTTPError as e:
            failed.append(r["id"])
            print(f"FAILED {r['id']} ({p.get('Company')}): {e.response.text}")
            continue
        created += status == 201
        updated += status != 201
        print(f"{'created' if status == 201 else 'updated'} Lead for {r['id']} ({p.get('Company')})")

    print(f"\n{created} created, {updated} updated, {len(failed)} failed ({len(payloads)} total)")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    print(f"Salesforce API {SF_API_VERSION}")
    main()
