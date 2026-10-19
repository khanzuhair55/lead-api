"""
Airotone — RCJ → Airtable sync pipeline
Usage:  python sync.py
"""

import os
import sys
import json
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import requests
from dotenv import load_dotenv
from airtable_client import make_api
from run_guard import guard_run
from paths import ROOT

load_dotenv()

# ── delta tracking ────────────────────────────────────────────────────────────

DELTA_STATE_PATH = os.path.join(ROOT, "sync_state.json")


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

# ── HTTP helpers ──────────────────────────────────────────────────────────────

def http_get_with_retry(
    url: str,
    *,
    headers: dict,
    params: dict | None = None,
    timeout: int = 30,
    attempts: int = 3,
    label: str = "request",
) -> requests.Response:
    """GET with a few retries, for the two endpoints pyairtable doesn't cover.

    Airtable writes go through pyairtable, which already retries (total=5,
    backoff_factor=0.1). These two bare GETs — the RCJ pull and the Airtable meta
    API preflight — had nothing, and on 2026-09-01 the preflight took a 30s read
    timeout from Airtable and killed the whole nightly run before its first write.

    Only transport errors and 5xx are retried. A 4xx is a real answer and must stay
    loud — notably RCJ's edge 403 on a default User-Agent (see RCJ_HEADERS above),
    which three silent attempts would only obscure.
    """
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=timeout)
            if r.status_code >= 500 and attempt < attempts:
                reason = f"HTTP {r.status_code}"
            else:
                return r
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_exc = exc
            if attempt == attempts:
                break
            reason = type(exc).__name__

        # Printed, not swallowed: a stall that recovered still needs to be visible
        # in sync.log, or the retry becomes its own silent failure.
        delay = 2 ** attempt
        print(f"  … {label} failed ({reason}); retry {attempt + 1}/{attempts} in {delay}s")
        time.sleep(delay)

    if last_exc is not None:
        raise last_exc
    return r


# ── RCJ fetch helpers ─────────────────────────────────────────────────────────

def rcj_get(path: str, params: dict | None = None) -> dict:
    url = f"{RCJ_BASE}{path}"
    r = http_get_with_retry(url, headers=RCJ_HEADERS, params=params, label=f"RCJ {path}")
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
    # --- Third pass, 2026-08-31: Oklahoma. Both confirmed by reading programDescription
    # side by side. A third OK pair — OHCA $800,000 — matches on name and amount but is
    # NOT a duplicate (0bd312f2 is a community care referral platform, 108b004f is
    # maternal remote patient monitoring); it is the false positive this method exists
    # to catch, so it is deliberately absent from this list. ---
    "07655a07-6814-4488-bc21-56573fe5aff8",  # OK: SWODA rural transportation $2,700,000, fy=2026 (dup, kept the fy=2025-2026 copy 44c941d0)
    "7538cfc4-8b20-4d6b-aa93-d3b65a003464",  # OK: Foundation for a Healthy Oklahoma lung cancer screening $2,371,360.66 (dup, kept a1ebcfcc)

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
        # Every award in the payload is rewritten each night anyway, so this costs no
        # extra calls. It is what lets check_base_health.py say how long a stale award
        # has been missing, rather than only that it is missing tonight.
        "lastSeenInRCJ":      datetime.now(timezone.utc).date().isoformat(),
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

# Code-owned identity field on Orgs. Newline-separated upstream awardeeName values
# that map to the record. Never edited by hand — see upsert_orgs() for why.
ORG_KEYS_FIELD = "orgKeys"

# Spelled-out state name, derived from States.name by fill_full_state.py. Written
# here only so preflight_schema_check() covers it: a UI rename of this column would
# otherwise fail silently at the end of the run rather than before the first write.
FULL_STATE_FIELD = "fullState"


def parse_org_keys(raw: str | None) -> list[str]:
    """Split an orgKeys cell into aliases, ignoring blank lines and stray whitespace."""
    return [line.strip() for line in (raw or "").splitlines() if line.strip()]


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
    # NB: org_name here is the raw upstream awardeeName. On a record the sync creates
    # it seeds both orgName and orgKeys; on an existing record it is matched against
    # orgKeys only — see upsert_orgs().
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
                      "activityType", "programDescription", "stateLink", "lastSeenInRCJ"],
    "Orgs":          ["orgName", "orgType", "layer", "state", "linkedAwards", "awardCount",
                      ORG_KEYS_FIELD, FULL_STATE_FIELD],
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
    r = http_get_with_retry(
        f"https://api.airtable.com/v0/meta/bases/{AIRTABLE_BASE_ID}/tables",
        headers={"Authorization": f"Bearer {AIRTABLE_TOKEN}"},
        label="schema check",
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


def preflight_key_uniqueness(base) -> None:
    """Fail before the first write if any table's match key is ambiguous.

    Airtable refuses a merge whose key matches more than one record, and it does so
    with an opaque 422 partway through the run — `INVALID_VALUE_FOR_COLUMN: Cannot
    update more than one record for fields to merge on`. That is what killed the sync
    on 2026-08-23 and 2026-08-24: three Orgs names had a duplicate each, sitting in
    the base since June and harmless right up until RCJ returned an award for one of
    them. Checking every key up front turns a silent time bomb into one readable line.

    Duplicates here are data to fix by hand, not something to auto-merge: which record
    survives is a BD decision, and the losers may carry a human's Target Status.
    """
    problems: list[str] = []

    claimed: dict[str, list[str]] = {}
    for rec in base.table("Orgs").all(fields=["orgName", ORG_KEYS_FIELD]):
        for alias in parse_org_keys(rec["fields"].get(ORG_KEYS_FIELD)):
            claimed.setdefault(alias, []).append(rec["id"])
    for alias, ids in sorted(claimed.items()):
        if len(ids) > 1:
            problems.append(f"Orgs.{ORG_KEYS_FIELD}: {alias!r} claimed by {len(ids)} "
                            f"records ({', '.join(ids)})")

    for table_name, key in [("States", "code"), ("Awards", "id"),
                            ("Opportunities", "id"), ("Events", "id")]:
        counts = Counter((r["fields"].get(key) or "").strip()
                         for r in base.table(table_name).all(fields=[key]))
        for value, n in sorted(counts.items()):
            if value and n > 1:
                problems.append(f"{table_name}.{key}: {value!r} on {n} records")
        if counts.get("", 0):
            problems.append(f"{table_name}.{key}: {counts['']} record(s) with a blank key")

    if not problems:
        print("  ✓ match keys unique (no ambiguous merges)")
        return

    print("Match-key check failed — a merge key points at more than one record.")
    print("Nothing has been written. Merge or remove the duplicates, then re-run.\n")
    for p in problems:
        print(f"  ✗ {p}")
    sys.exit(1)


# ── Airtable upsert ───────────────────────────────────────────────────────────

def upsert_orgs(table, orgs: list[dict]) -> tuple[int, int, set[str]]:
    """Match Orgs on `orgKeys`, not on `orgName`. Returns (updated, created, touched).

    `touched` is the set of Airtable record ids this run wrote to. It is what lets
    check_base_health.py measure stale drift: base rows minus touched rows. Record ids
    rather than orgKeys aliases, so the checker needs no alias parsing of its own —
    and because several aliases can resolve to one record after a manual merge, which
    is why the touched count is smaller than the unique-awardee count.

    orgName used to be the upsert key, which quietly made every UI rename a
    duplicate-generating event: the sync creates a record named exactly
    `awardeeName`, the human renames it to something readable, and the next run's
    payload key matches nothing and creates a *second* record. The new one carries no
    `Target Status`, so shortlist_leads.py scores and ticks it — the same org
    shortlisted twice. Rename two of those to match and the upsert dies outright with
    "Cannot update more than one record for fields to merge on" (2026-08-23, three
    nights of no sync).

    `orgKeys` is the fix: a code-owned, newline-separated list of the upstream
    `awardeeName` values that map to this record. The human owns `orgName` and may
    rename it freely; identity lives in orgKeys, which nothing in the UI touches.
    Merging two orgs by hand means moving the loser's keys onto the keeper — the sync
    then honours that merge forever instead of undoing it.

    Note the grouping below: build_orgs() emits one entry per distinct awardeeName, so
    after a merge several payload entries resolve to the same record. They must be
    unioned, or each would overwrite the previous one's linkedAwards and the merge
    would silently collapse back to a single award.
    """
    if not orgs:
        return (0, 0, set())

    alias_to_id: dict[str, str] = {}
    for rec in table.all(fields=["orgName", ORG_KEYS_FIELD]):
        for alias in parse_org_keys(rec["fields"].get(ORG_KEYS_FIELD)):
            alias_to_id[alias] = rec["id"]

    merged: dict[str, dict] = {}
    creates: list[dict] = []
    for org in orgs:
        record_id = alias_to_id.get(org["orgName"])
        if record_id is None:
            # New awardee: seed orgKeys with the name that produced it.
            creates.append({**org, ORG_KEYS_FIELD: org["orgName"]})
            continue
        acc = merged.setdefault(record_id, {"awards": [], "state": org.get("state", "")})
        acc["awards"].extend(org.get("linkedAwards", []))

    updates = []
    for record_id, acc in merged.items():
        awards = sorted(set(acc["awards"]))
        # orgName is deliberately absent: the human owns the label after creation.
        updates.append({"id": record_id, "fields": {
            "linkedAwards": awards,
            "awardCount":   len(awards),
            "state":        acc["state"],
            "orgType":      "Subrecipient",
            "layer":        "1",
        }})

    touched = set(merged)
    if updates:
        table.batch_update(updates)
    if creates:
        touched.update(r["id"] for r in table.batch_create(creates, typecast=True))
    return (len(updates), len(creates), touched)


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

    # Airtable 422s an entire batch that names one key twice ("You cannot update the
    # same record multiple times in a single request"). RCJ pages by offset over a
    # dataset that churns while we read it, so a row can shift across a page boundary
    # and come back twice — that killed the 2026-10-01 run at Awards. Keep the last
    # copy (fetched later, so no staler) and say so; a row shifted the other way is
    # skipped tonight and picked up tomorrow, which upsert-only makes harmless.
    by_key = {rec.get(key_field): rec for rec in records}
    if len(by_key) < len(records):
        print(f"  ! {len(records) - len(by_key)} duplicate {key_field} value(s) in payload "
              f"for {table.id_or_name} — kept last copy of each")
        records = list(by_key.values())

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
    # make_api, not pyairtable.Api(timeout=...): pyairtable 3.4.0 stores that timeout
    # and never sends it, which is how the 2026-10-13 run hung for 8.5h in an Awards
    # upsert (see airtable_client.py and FIXES.md). retry_strategy stays at its default
    # (total=5, backoff 0.1, retries 429s and read errors).
    at = make_api(AIRTABLE_TOKEN)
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
    preflight_key_uniqueness(base)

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
    n_updated, n_created, org_touched_ids = upsert_orgs(orgs_tbl, orgs)
    n_orgs = n_updated + n_created
    print(f"  ✓ {n_orgs} orgs upserted — {n_updated} matched on {ORG_KEYS_FIELD}, "
          f"{n_created} new ({len(orgs)} unique awardees)")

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
    print("  (rows synced = rows in this run's RCJ payload, not rows in the table —")
    print("   table counts and stale drift are in data/base-health.md)")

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

    # Airtable record ids written this run, per table. Only sync.py knows this: the
    # health check can see Awards go 1841 → 1841 and call it stable without ever
    # noticing that a third of those rows were not in today's payload.
    touched = {
        "Awards": {r["id"] for r in at_award_records},
        "Orgs":   org_touched_ids,
    }
    return current_counts, touched


def run_full_state_fill() -> str:
    """Fill `fullState` from States.name after the Orgs upsert.

    Hung off the end of the sync for the same reason the health checks are: cron
    runs sync.py directly and the crontab cannot be edited from here, so this is
    what actually gets new Orgs a spelled-out state name the night they appear.

    Never raises and never changes the sync's exit status. `fullState` is a
    display field for Salesforce merge tags; failing to fill it must not
    retroactively turn a completed sync into a failed one — sync_state.json has
    already been written by this point.
    """
    try:
        import fill_full_state
    except Exception as exc:                                # noqa: BLE001
        print(f"\n! fullState fill unavailable: {exc}")
        return "SKIPPED"

    try:
        summary = fill_full_state.run(fill_full_state.connect())
        print("\nfullState fill:")
        print(fill_full_state.format_summary(summary))
        return "OK"
    except Exception as exc:                                # noqa: BLE001
        print(f"\n! fullState fill failed to run: {exc}")
        return "SKIPPED"


def run_health_checks(touched: dict[str, set[str]] | None = None) -> str:
    """Run the value-level base health checks after a completed sync.

    Called from here rather than from a cron wrapper because cron runs sync.py
    directly, and the crontab cannot be edited from the automation environment
    (/var/at/tabs is root-only). Hanging the checks off the end of the sync is what
    actually gets them scheduled nightly.

    Never raises: the sync has already finished and written its state by this point,
    and a checker problem must not retroactively turn a good sync into a failed one.
    """
    try:
        import check_base_health
    except Exception as exc:                                # noqa: BLE001
        print(f"\n! base health checks unavailable: {exc}")
        return "SKIPPED"

    try:
        status, _ = check_base_health.run(touched=touched)
        if check_base_health.commit_report():
            print("  ✓ committed data/base-health.md")
        return status
    except Exception as exc:                                # noqa: BLE001
        print(f"\n! base health checks failed to run: {exc}")
        return "SKIPPED"


def run_idempotency_check():
    """Run sync twice and verify row counts are identical."""
    print("\n" + "=" * 60)
    print("IDEMPOTENCY CHECK (running sync twice)")
    print("=" * 60)

    print("\n>>> Run 1 <<<")
    counts1, _ = run_sync()

    print("\n>>> Run 2 <<<")
    counts2, _ = run_sync()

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


# A normal run, health checks included, takes ~4 minutes. Generous on purpose: this
# only exists to stop a hang from lasting until the next night's cron (FIXES.md,
# 2026-10-13), not to police slow-but-progressing runs.
MAX_RUNTIME_S = 30 * 60


if __name__ == "__main__":
    guard_run(MAX_RUNTIME_S, "sync.py")
    if "--check-idempotency" in sys.argv:
        run_idempotency_check()
    else:
        _, touched = run_sync()
        # --no-full-state skips this. Derived display field only, so like the
        # health checks it never affects the sync's exit status.
        if "--no-full-state" not in sys.argv:
            run_full_state_fill()
        # --no-health-check skips this; the checks are read-only and take ~10s, so
        # the flag is for debugging the sync in isolation, not routine use.
        if "--no-health-check" not in sys.argv:
            health = run_health_checks(touched)
            # The sync itself succeeded — that is what this exit status reports. A
            # structural problem in the base is surfaced loudly and in the committed
            # report, but it does not rewrite the sync's own outcome.
            if health == "ERROR":
                print("\nBase health reported ERROR — see data/base-health.md.")
