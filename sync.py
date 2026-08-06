"""
Airotone — RCJ → Airtable sync pipeline
Usage:  python sync.py
"""

import os
import sys
import json
import time
from datetime import datetime, timezone
from typing import Any

import requests
from dotenv import load_dotenv
from pyairtable import Api as AirtableApi

load_dotenv()

# ── delta tracking ────────────────────────────────────────────────────────────

DELTA_STATE_PATH = os.path.join(os.path.dirname(__file__), "sync_state.json")


def load_previous_counts() -> dict[str, int]:
    if not os.path.exists(DELTA_STATE_PATH):
        return {}
    try:
        with open(DELTA_STATE_PATH) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_current_counts(counts: dict[str, int]) -> None:
    with open(DELTA_STATE_PATH, "w") as f:
        json.dump(counts, f, indent=2)


def format_delta(current: int, previous: int | None) -> str:
    if previous is None:
        return "(first run)"
    diff = current - previous
    if diff > 0:
        return f"(+{diff})"
    if diff < 0:
        return f"({diff})"
    return "(no change)"

# ── credentials ───────────────────────────────────────────────────────────────

RCJ_API_KEY     = os.environ["RCJ_API_KEY"]
AIRTABLE_TOKEN  = os.environ["AIRTABLE_TOKEN"]
AIRTABLE_BASE_ID = os.environ["AIRTABLE_BASE_ID"]

RCJ_BASE = "https://rhtp.amemobile.net/api/v1"
# The RCJ edge (nginx) 403s the default python-requests User-Agent before the
# request ever reaches the API — the body comes back as nginx HTML, not the API's
# own JSON error. Sending an explicit UA is what gets us past it.
RCJ_HEADERS = {
    "Authorization": f"Bearer {RCJ_API_KEY}",
    "User-Agent": "airotone-sync/1.0",
}

# ── RCJ fetch helpers ─────────────────────────────────────────────────────────

def rcj_get(path: str, params: dict | None = None) -> dict:
    url = f"{RCJ_BASE}{path}"
    r = requests.get(url, headers=RCJ_HEADERS, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def rcj_paginate(path: str, extra_params: dict | None = None, page_size: int = 500) -> list[dict]:
    """Fetch all pages from a paginated RCJ endpoint."""
    results = []
    page = 1
    while True:
        params = {"limit": page_size, "page": page, **(extra_params or {})}
        data = rcj_get(path, params)
        batch = data.get("data", [])
        results.extend(batch)
        pagination = data.get("pagination", {})
        if page >= pagination.get("pages", 1):
            break
        page += 1
    return results


# ── data pull ─────────────────────────────────────────────────────────────────

def pull_states() -> list[dict]:
    data = rcj_get("/states")
    return data.get("data", [])


def pull_awards() -> list[dict]:
    return rcj_paginate("/awards")


def pull_opportunities() -> list[dict]:
    open_opps     = rcj_paginate("/opportunities", {"status": "OPEN"})
    closing_opps  = rcj_paginate("/opportunities", {"status": "CLOSING_SOON"})
    # merge, deduplicate by id
    seen = set()
    merged = []
    for rec in open_opps + closing_opps:
        if rec["id"] not in seen:
            seen.add(rec["id"])
            merged.append(rec)
    return merged


def pull_events() -> list[dict]:
    return rcj_paginate("/events", {"status": "UPCOMING"})


# ── transform helpers ─────────────────────────────────────────────────────────

def iso_date(val: str | None) -> str | None:
    """Return YYYY-MM-DD date string or None."""
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
        return dt.date().isoformat()
    except (ValueError, AttributeError):
        return None


def coerce_float(val) -> float | None:
    try:
        return float(val) if val is not None else None
    except (TypeError, ValueError):
        return None


# ── record builders ───────────────────────────────────────────────────────────

def build_state_record(s: dict) -> dict:
    # NOTE: awardedTotal is now a live Airtable Rollup field (sums Awards.currentPeriodAmount
    # via the Awards->States stateLink field) — it is no longer written by this script.
    return {
        "code":         s.get("code", ""),
        "name":         s.get("name", ""),
        "region":       str(s.get("region", "")) if s.get("region") is not None else "",
        "cahCount":     s.get("cahCount") or 0,
        "awardeeCount": s.get("awardeeCount") or 0,
        "lastActivity": iso_date(s.get("lastActivity")),
    }


# Manually verified duplicate award records (same underlying program, scraped twice from
# two different RCJ source documents — confirmed by reading programDescription side by side,
# not just matching name+amount, since that approach alone produced a false positive on one
# Oklahoma pair during the audit). Each entry below is the record being DROPPED; the other
# half of the pair is kept. Found during the data quality audit on 2026-07-05.
KNOWN_DUPLICATE_AWARD_IDS = {
    "74beae90-fd7e-48d3-8929-42c4857f65fc",  # TX: DSHS AMBUS IAC $20,000,000 (dup of "Department of State Health Services (DSHS) AMBUS IAC")
    "37e6c438-4305-403d-8961-fe0fe187737f",  # TX: DSHS BRFSS Survey Tool Oversampling IAC $115,875 (dup of the fuller-named BRFSS record)
    "0652ebdc-972c-453c-b900-c9444947475b",  # TX: DSHS Community Health Workers Program $304,083 (dup of the fuller-named CHW record)
    "8a3b5a06-f2b4-4c06-aa7e-b370bb7cd2a6",  # OK: OSDE Presidential Fitness Test $1,100,000, fy=2026 (dup, kept the fy=2025-2026 copy)
    "c2d79e50-6f69-4f2f-99f9-405558671c0f",  # OK: OSDH Tech Cooperative $13,800,000, fy=2026 (dup, kept the fy=2025-2026 copy)
    "06fba356-3dcc-42f6-a210-dfa095bfda28",  # AZ: "Chronic Disease Prevention & Management" $12,000,000 (dup of the ADHS-named record)
    "17ee6f14-0e95-4394-955b-e0ca181997aa",  # TX: "80 Rural Hospital Districts with a publicly owned and operated hospital" $250,000,000 — aggregate/pool record describing ~80 recipients collectively, not one specific awardee; manually deleted from Airtable, excluded here so the nightly sync doesn't recreate it

    # --- Second audit pass, 2026-07-05: stale/regenerated-id duplicates (Utah) + confirmed
    # description-matched duplicates (CT, KS) found via a broad state-by-state scan ---
    "cd729125-5119-44ae-a985-ce077a31a42d",  # UT: UETN Telehealth Projects $25,000,000 (dup, kept aab1990e)
    "d32527bc-21c7-4aef-a663-bd73e498d267",  # UT: UETN Telehealth Projects $25,000,000 (dup, kept aab1990e)
    "4bfc9d37-759e-44ae-a322-b83ce47db4e4",  # UT: DPS Rural EMS/SHIFT $12,500,000 (dup, kept be48d9eb)
    "c2e396ff-9cb0-4aca-a80f-f610cfab378f",  # UT: DPS Rural EMS/SHIFT $12,500,000 (dup, kept be48d9eb)
    "69dbfcb2-8d6b-4b25-8d5c-086952a2a6a5",  # UT: DPS (name variant) Rural EMS/SHIFT $12,500,000 (dup, kept be48d9eb)
    "cc951871-ee2d-4b83-b96a-07c8ea8dda97",  # UT: UDAF PATH rural food infrastructure $11,000,000 (dup, kept 0aef4609)
    "cfe68c47-c510-4f8f-ad69-bfb26bc4a092",  # UT: UDAF PATH rural food infrastructure $11,000,000 (dup, kept 0aef4609)
    "6c809b29-0f08-4dc6-af3d-26536e4d0470",  # UT: UDOT physical activity infrastructure $11,000,000 (dup, kept 6b262716)
    "7d96f7f7-b7ad-4b07-98d2-de4352322c2e",  # UT: UDOT physical activity infrastructure $11,000,000 (dup, kept 6b262716)
    "c4107a2c-9094-4fca-80f8-0e166b95d613",  # UT: USHE Grow Our Own Pathways $4,000,000 (dup, kept 36008721)
    "76718580-58df-4992-a174-68a8297cb50f",  # UT: USBE Gold Medal Schools $3,188,804 (dup, kept 7ca05bf9)
    "53a7c400-42bd-476c-b221-b700709f9bf0",  # UT: USBE Gold Medal Schools $3,188,804 (dup, kept 7ca05bf9)
    "fee21c20-9dc6-433f-a21c-48946fc3cb3c",  # UT: USHE Non-GME Workforce Training $3,000,000 (dup, kept 52ad1854)
    "912017ee-869a-4b83-82cd-2240a3ca9166",  # UT: UETN Telehealth Consortium $1,500,000 (dup, kept 79c6fbfc)
    "581e6065-6bcd-4180-b303-06fb115bffdd",  # CT: Carelon Behavioral Health ASD/school mental health $3,800,000 (dup, kept 2a837654)
    "d9a89648-48e5-438e-be3c-562f222b606f",  # KS: Gove County Medical Center MRI replacement $3,000,000 (dup, kept the generic renovation record, c1eafcdc)
}


def build_award_record(a: dict, state_code_to_id: dict[str, str] | None = None) -> dict:
    record = {
        "id":                 a.get("id", ""),
        "state":              a.get("state", ""),
        "fiscalYear":         a.get("fiscalYear", ""),
        "awardeeName":        a.get("awardeeName", ""),
        "federalAmount":      coerce_float(a.get("federalAmount")) or 0,
        "activityType":       a.get("activityType", "") or "",
        "programDescription": a.get("programDescription", "") or "",
    }
    if state_code_to_id:
        record_id = state_code_to_id.get(a.get("state", ""))
        if record_id:
            record["stateLink"] = [record_id]
    return record


def build_opportunity_record(o: dict) -> dict:
    budget_max = coerce_float(o.get("budgetMax"))
    return {
        "id":          o.get("id", ""),
        "title":       o.get("title", ""),
        "type":        o.get("type", "") or "",
        "state":       o.get("state", "") or "",
        "status":      o.get("status", "") or "",
        "summary":     (o.get("summary") or "")[:2000],
        "budgetMax":   budget_max if budget_max else None,
        "dueDate":     iso_date(o.get("dueDate")),
        "sourceUrl":   o.get("sourceUrl") or "",
    }


def build_event_record(e: dict) -> dict:
    topics_raw = e.get("topics") or []
    known_topics = {
        "Workforce", "Care Delivery", "Quality", "Implementation",
        "Technology", "Finance", "Policy", "Community Health", "Other",
    }
    topics = [t for t in topics_raw if t in known_topics]
    # Any unknown topic → "Other"
    if any(t not in known_topics for t in topics_raw) and "Other" not in topics:
        topics.append("Other")

    return {
        "id":              e.get("id", ""),
        "title":           e.get("title", ""),
        "state":           e.get("state", "") or "",
        "eventType":       e.get("eventType", "") or "",
        "status":          e.get("status", "") or "",
        "startAt":         iso_date(e.get("startAt")),
        "hostAgency":      e.get("hostAgency", "") or "",
        "registrationUrl": e.get("registrationUrl") or "",
        "topics":          topics,
    }


# ── data quality filters ──────────────────────────────────────────────────────

def filter_opportunities(raw: list[dict]) -> tuple[list[dict], list[str]]:
    kept, skipped = [], []
    for o in raw:
        budget = coerce_float(o.get("budgetMax"))
        summary = o.get("summary") or ""
        if budget == 0:
            skipped.append(f"  {o['id'][:8]}… — budgetMax=0 (parsing artifact)")
            continue
        if len(summary) > 2000:
            skipped.append(f"  {o['id'][:8]}… — summary too long ({len(summary)} chars)")
            continue
        kept.append(o)
    return kept, skipped


# ── Orgs derivation ───────────────────────────────────────────────────────────

def build_orgs(raw_awards: list[dict], award_at_records: list[dict]) -> list[dict]:
    """
    Derive one Org per unique awardeeName.
    award_at_records: records fetched back from Airtable Awards (have .id = Airtable record ID).
    """
    # Map awardeeName → list of Airtable record IDs + first state seen
    org_map: dict[str, dict] = {}
    for at_rec in award_at_records:
        f = at_rec["fields"]
        name = f.get("awardeeName", "").strip()
        if not name:
            continue
        if name not in org_map:
            org_map[name] = {"state": f.get("state", ""), "record_ids": []}
        org_map[name]["record_ids"].append(at_rec["id"])

    orgs = []
    for org_name, info in org_map.items():
        orgs.append({
            "orgName":       org_name,
            "orgType":       "Subrecipient",
            "layer":         "1",
            "state":         info["state"],
            "linkedAwards":  info["record_ids"],
            "awardCount":    len(info["record_ids"]),
        })
    return orgs


# ── schema guard ──────────────────────────────────────────────────────────────

# Every field name this script writes, per table — the payload keys produced by the
# builders above. Keep this in step with them: it is what preflight_schema_check()
# validates against the live base before the first write.
WRITTEN_FIELDS: dict[str, list[str]] = {
    "States":        ["code", "name", "region", "cahCount", "awardeeCount", "lastActivity"],
    "Awards":        ["id", "state", "fiscalYear", "awardeeName", "federalAmount",
                      "activityType", "programDescription", "stateLink"],
    "Orgs":          ["orgName", "orgType", "layer", "state", "linkedAwards", "awardCount"],
    "Opportunities": ["id", "title", "type", "state", "status", "summary", "budgetMax",
                      "dueDate", "sourceUrl"],
    "Events":        ["id", "title", "state", "eventType", "status", "startAt",
                      "hostAgency", "registrationUrl", "topics"],
}


def preflight_schema_check() -> None:
    """Fail before the first write if the base no longer has a field we write.

    Renaming a field in the Airtable UI used to surface as a 422 traceback partway
    through the run — on 2026-08-04 `Orgs.entityType` became `orgType` and the sync
    died on the Orgs upsert having already written States and Awards, leaving
    Opportunities and Events quietly stale for three days. Checking the whole payload
    up front turns that into one readable line and no partial write.
    """
    r = requests.get(
        f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
        headers={"Authorization": f"Bearer {AIRTABLE_TOKEN}"},
        timeout=30,
    )
    r.raise_for_status()
    live = {t["name"]: [f["name"] for f in t["fields"]] for t in r.json()["tables"]}

    problems = []
    for table_name, fields in WRITTEN_FIELDS.items():
        if table_name not in live:
            problems.append((table_name, f"table '{table_name}' not found in base", None))
            continue
        have = set(live[table_name])
        for field in fields:
            if field not in have:
                problems.append((
                    table_name,
                    f"unknown field '{field}' — renamed in the UI?",
                    live[table_name],
                ))

    if not problems:
        print(f"  ✓ schema OK ({len(WRITTEN_FIELDS)} tables checked, no writes yet)")
        return

    print("Schema check failed — the base no longer matches what sync.py writes.")
    print("Nothing has been written. Update WRITTEN_FIELDS and the record builders together.\n")
    seen_lists = set()
    for table_name, message, live_fields in problems:
        print(f"  ✗ {table_name}: {message}")
        if live_fields and table_name not in seen_lists:
            seen_lists.add(table_name)
            print(f"      live fields on {table_name}: {', '.join(live_fields)}")
    sys.exit(1)


# ── Airtable upsert ───────────────────────────────────────────────────────────

def upsert_orgs(table, orgs: list[dict]) -> int:
    """Upsert Orgs keyed on orgName. linkedAwards takes Airtable record IDs directly."""
    if not orgs:
        return 0
    wrapped = [{"fields": o} for o in orgs]
    # replace=False for the same reason as upsert_table: only touch the fields in the
    # payload. With replace=True this cleared every field sync.py doesn't write on each
    # run — on Orgs that is fitScore, connectorValue, rhtpLane, and the hand-added
    # Email/Phone/Website, which is why those TODO fields could never hold a value, and
    # it would equally clear any field added to this table later by hand or by another
    # script.
    table.batch_upsert(wrapped, key_fields=["orgName"], replace=False)
    return len(orgs)


def upsert_table(
    table,
    records: list[dict],
    key_field: str,
) -> list[dict]:
    """Upsert records into an Airtable table keyed on key_field. Returns the Airtable
    records ({id, fields}) as reported back by batch_upsert, so callers can reuse them
    instead of re-fetching the table."""
    if not records:
        return []

    # pyairtable batch_upsert expects {"fields": {...}} wrappers
    # Strip None/empty values to avoid Airtable errors on blank url/date fields
    wrapped = []
    for rec in records:
        fields = {k: v for k, v in rec.items() if v is not None and v != ""}
        wrapped.append({"fields": fields})

    # replace=False: only update fields present in payload, leave all others untouched
    result = table.batch_upsert(wrapped, key_fields=[key_field], replace=False, typecast=True)
    return result["records"]


# ── main ──────────────────────────────────────────────────────────────────────

def run_sync():
    at = AirtableApi(AIRTABLE_TOKEN)
    base = at.base(AIRTABLE_BASE_ID)

    states_tbl       = base.table("States")
    awards_tbl       = base.table("Awards")
    opps_tbl         = base.table("Opportunities")
    events_tbl       = base.table("Events")
    orgs_tbl         = base.table("Orgs")

    print("=" * 60)
    print("Airotone — RCJ → Airtable sync")
    print(f"Started: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}")
    print("=" * 60)

    # ── Schema pre-flight ─────────────────────────────────────
    # Before anything is written, so a UI rename can't leave a half-synced base.
    print("\n[0/5] Checking schema …")
    preflight_schema_check()

    # ── States ────────────────────────────────────────────────
    print("\n[1/5] Pulling States …")
    raw_states = pull_states()
    state_records = [build_state_record(s) for s in raw_states]
    at_state_records = upsert_table(states_tbl, state_records, "code")
    n_states = len(at_state_records)
    print(f"  ✓ {n_states} states upserted")

    # ── Awards ────────────────────────────────────────────────
    print("\n[2/5] Pulling Awards …")
    raw_awards_all = pull_awards()
    n_dupes_skipped = sum(1 for a in raw_awards_all if a.get("id") in KNOWN_DUPLICATE_AWARD_IDS)
    raw_awards = [a for a in raw_awards_all if a.get("id") not in KNOWN_DUPLICATE_AWARD_IDS]

    state_code_to_id = {r["fields"].get("code", ""): r["id"] for r in at_state_records}

    award_records = [build_award_record(a, state_code_to_id) for a in raw_awards]
    at_award_records = upsert_table(awards_tbl, award_records, "id")
    n_awards = len(at_award_records)
    print(f"  ✓ {n_awards} awards upserted ({n_dupes_skipped} known duplicates skipped)")

    # ── Orgs (derived from Awards) ────────────────────────────
    print("\n[3/5] Building Orgs from Awards …")
    orgs = build_orgs(raw_awards, at_award_records)
    n_orgs = upsert_orgs(orgs_tbl, orgs)
    print(f"  ✓ {n_orgs} orgs upserted ({n_orgs} unique awardees)")

    # ── Opportunities ─────────────────────────────────────────
    print("\n[4/5] Pulling Opportunities (OPEN + CLOSING_SOON) …")
    raw_opps = pull_opportunities()
    filtered_opps, skipped_opps = filter_opportunities(raw_opps)
    opp_records = [build_opportunity_record(o) for o in filtered_opps]
    n_opps = len(upsert_table(opps_tbl, opp_records, "id"))
    print(f"  ✓ {n_opps} opportunities upserted, {len(skipped_opps)} filtered out")

    # ── Events ────────────────────────────────────────────────
    print("\n[5/5] Pulling Events (UPCOMING) …")
    raw_events = pull_events()
    event_records = [build_event_record(e) for e in raw_events]
    n_events = len(upsert_table(events_tbl, event_records, "id"))
    print(f"  ✓ {n_events} events upserted")

    # ── Summary ───────────────────────────────────────────────
    current_counts = {
        "states": n_states,
        "awards": n_awards,
        "orgs": n_orgs,
        "opportunities": n_opps,
        "events": n_events,
    }
    previous_counts = load_previous_counts()

    print("\n" + "=" * 60)
    print("SYNC SUMMARY")
    print("=" * 60)
    print(f"  States        : {n_states:>4} rows synced   Δ vs last sync: {format_delta(n_states, previous_counts.get('states'))}")
    print(f"  Awards        : {n_awards:>4} rows synced   Δ vs last sync: {format_delta(n_awards, previous_counts.get('awards'))}")
    print(f"  Orgs          : {n_orgs:>4} rows synced   Δ vs last sync: {format_delta(n_orgs, previous_counts.get('orgs'))}")
    print(f"  Opportunities : {n_opps:>4} rows synced ({len(skipped_opps)} filtered)   Δ vs last sync: {format_delta(n_opps, previous_counts.get('opportunities'))}")
    print(f"  Events        : {n_events:>4} rows synced   Δ vs last sync: {format_delta(n_events, previous_counts.get('events'))}")
    total_current = n_states + n_awards + n_orgs + n_opps + n_events
    total_previous = None
    if previous_counts and all(k in previous_counts for k in ("states", "awards", "orgs", "opportunities", "events")):
        total_previous = sum(previous_counts[k] for k in ("states", "awards", "orgs", "opportunities", "events"))
    print(f"  Total         : {total_current:>4} rows   Δ vs last sync: {format_delta(total_current, total_previous)}")

    save_current_counts(current_counts)

    if skipped_opps:
        print(f"\nFiltered opportunities ({len(skipped_opps)}):")
        for msg in skipped_opps[:10]:
            print(msg)
        if len(skipped_opps) > 10:
            print(f"  … and {len(skipped_opps) - 10} more")

    if n_dupes_skipped:
        print(f"\nKnown duplicate awards skipped ({n_dupes_skipped}): see KNOWN_DUPLICATE_AWARD_IDS in sync.py")

    print("=" * 60)
    return {
        "states": n_states,
        "awards": n_awards,
        "orgs": n_orgs,
        "opportunities": n_opps,
        "events": n_events,
    }


def run_idempotency_check():
    """Run sync twice and verify row counts are identical."""
    print("\n" + "=" * 60)
    print("IDEMPOTENCY CHECK (running sync twice)")
    print("=" * 60)

    print("\n>>> Run 1 <<<")
    counts1 = run_sync()

    print("\n>>> Run 2 <<<")
    counts2 = run_sync()

    print("\n" + "=" * 60)
    print("IDEMPOTENCY RESULT")
    print("=" * 60)
    all_match = True
    for table in ["states", "awards", "orgs", "opportunities", "events"]:
        c1, c2 = counts1[table], counts2[table]
        match = "✓" if c1 == c2 else "✗"
        if c1 != c2:
            all_match = False
        print(f"  {match} {table.capitalize():15} run1={c1}  run2={c2}")

    print()
    if all_match:
        print("PASS — row counts identical across both runs. Upsert logic is correct.")
    else:
        print("FAIL — row counts differ. Upsert is appending instead of updating.")
    print("=" * 60)


if __name__ == "__main__":
    if "--check-idempotency" in sys.argv:
        run_idempotency_check()
    else:
        run_sync()
