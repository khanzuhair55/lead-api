"""Which rows the fire research pipeline works on, and where each batch keeps its files.

Every step (`research_fire_leads.py`, `extract_fire_research.py`, `verify_fire_emails.py`,
`run_fire_enrichment.py`) takes `--batch`; the default is the original 2026-11-23 leads, so
that batch behaves exactly as before. The email-check cache is shared across batches, so no
address is ever paid for twice.

A row is a dict with: sf_key, source, company, first_name, last_name, title, email, phone,
city, state (full name), registry_website, plus optional flags:
  skip_research   already a Salesforce Lead (owner's decision 2026-12-09: kept and flagged,
                  never researched, never pushed)
  force_research  look the decision-maker up even if the row's title looks like one (Top 50
                  rows whose contact is unconfirmed, or has no email)
  academy_mode    "yes": look for an academy/program director; "no": a fire chief
  dept_email      a main inbox the source already lists (e.g. "fsi@illinois.edu (main)")
"""

import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402

TOP50 = os.path.join(EXPORTS, "top50-ff-academies-2026-12-09.csv")
FL50 = os.path.join(EXPORTS, "fl-fire-depts-50plus-2026-12-09.csv")
SUFFIX = re.compile(r",?\s+(Jr|Sr|II|III|IV)\.?$", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def leads_rows():
    return _read(ef.OUT_FULL)


def split_name(full):
    full = SUFFIX.sub("", (full or "").strip())
    if not full or "not published" in full.lower() or "(" in full:
        return "", ""
    parts = full.split()
    return (parts[0], parts[-1]) if len(parts) > 1 else ("", parts[0])


def prospect_rows():
    rows = []
    for r in _read(TOP50):
        first, last = split_name(r["program_lead"])
        raw = r["email"]
        addr = (EMAIL.search(raw).group(0).lower() if EMAIL.search(raw) else "")
        main_inbox = "(main)" in raw.lower() or (addr and not last)
        unconfirmed = not r["contact_confidence"].startswith("Verified")
        rows.append({
            "sf_key": r["proposed_sf_key"], "source": "Top 50 academy",
            "company": r["academy"], "first_name": first, "last_name": last,
            "title": r["title"], "email": "" if main_inbox else addr,
            "dept_email": addr if main_inbox else "", "phone": r["phone"],
            "city": r["city"], "state": ef.ev.STATES.get(r["state"], r["state"]),
            "registry_website": r["website"],
            "skip_research": r["already_in_salesforce"] == "yes",
            # Unconfirmed or title-only: find the director. Confirmed but no email: still
            # look, to find the email (the extractor keeps the sheet's name if it reappears).
            "force_research": unconfirmed or not last or not addr or main_inbox,
            # Department-run academies too: the buyer is the training chief, not the fire chief.
            "academy_mode": "yes",
            "sheet_lead": r["program_lead"], "contact_confidence": r["contact_confidence"],
        })
    for r in _read(FL50):
        rows.append({
            "sf_key": r["proposed_sf_key"], "source": "FL 50+ registry",
            "company": r["dept_name"], "first_name": "", "last_name": "", "title": "",
            "email": "", "dept_email": "", "phone": r["hq_phone"], "city": r["hq_city"],
            "state": "Florida", "registry_website": r["website"],
            "skip_research": r["already_in_salesforce"] == "yes",
            "force_research": True, "academy_mode": "no",
        })
    keys = [r["sf_key"] for r in rows]
    assert len(keys) == len(set(keys)), "duplicate sf_key across the prospect lists"
    return rows


BATCHES = {
    "leads-2026-11-23": {
        "rows": leads_rows,
        "candidates": os.path.join(EXPORTS, "fire-leads-research-candidates-2026-12-01.json"),
        "auto": os.path.join(EXPORTS, "fire-leads-research-auto-2026-12-01.json"),
        "reviewed": ef.RESEARCH,
        # Email checks: booth and academy leads only, never the website sign-ups.
        "verify": lambda r: r["source"] != "Website sign-up",
        "build": "enrich_fire_leads.py",
    },
    "prospects-2026-12-09": {
        "rows": prospect_rows,
        "candidates": os.path.join(EXPORTS, "prospects-research-candidates-2026-12-09.json"),
        "auto": os.path.join(EXPORTS, "prospects-research-auto-2026-12-09.json"),
        "reviewed": None,
        "verify": lambda r: not r.get("skip_research"),
        "build": "build_prospect_outputs.py",
    },
}
DEFAULT = "leads-2026-11-23"


def get(name):
    if name not in BATCHES:
        sys.exit(f"unknown batch {name!r}; choose from {', '.join(BATCHES)}")
    return BATCHES[name]


def add_arg(ap):
    ap.add_argument("--batch", default=DEFAULT, choices=list(BATCHES),
                    help=f"which rows to work on (default {DEFAULT})")
