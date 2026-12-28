"""One-off: merge research and email checks into the two prospect lists (2026-12-09).

Inputs: the lists built by `build_top50_academies.py` and `build_fl_fire_prospects.py`, the
extractor's output for the prospects batch, and the shared email-check cache. Writes:

    data/exports/top50-ff-academies-enriched-2026-12-09.csv
    data/exports/fl-fire-depts-50plus-enriched-2026-12-09.csv

Each list keeps all its own columns and gains the buyer (name, title, email, plain-word email
check, how the email was found, phone), the department inbox and its check, and research
confidence. Rows already in Salesforce pass through flagged and unresearched (owner's
decision, 2026-12-09). Free: no network. Run by `run_fire_enrichment.py --batch
prospects-2026-12-09`, or on its own.

    python scripts/oneoff/build_prospect_outputs.py
"""

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402
import fire_batches  # noqa: E402

BATCH = fire_batches.get("prospects-2026-12-09")
OUTS = {
    fire_batches.TOP50: os.path.join(EXPORTS, "top50-ff-academies-enriched-2026-12-09.csv"),
    fire_batches.FL50: os.path.join(EXPORTS, "fl-fire-depts-50plus-enriched-2026-12-09.csv"),
}
ADDED = ["buyer_name", "buyer_title", "buyer_email", "buyer_email_check", "buyer_email_basis",
         "buyer_phone", "dept_email", "dept_email_check", "research_confidence",
         "research_note", "research_source_url", "current_website"]


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def main():
    auto = load(BATCH["auto"])
    checks = load(ef.CHECKS)
    rows_by_key = {r["sf_key"]: r for r in BATCH["rows"]()}
    for src, out in OUTS.items():
        with open(src, encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            base_cols, rows = list(reader.fieldnames), list(reader)
        extra = ["lead_email_check"] if "email" in base_cols else []
        cols = base_cols + extra + ADDED
        n_buyer = n_checked = 0
        for r in rows:
            key = r["proposed_sf_key"]
            a = auto.get(key, {})
            if r["already_in_salesforce"] == "yes":
                a = {"research_confidence": "already in Salesforce; not researched"}
            elif not a:
                a = {"research_confidence": "not researched yet"}
            if extra:
                lead = rows_by_key[key].get("email", "")
                r["lead_email_check"] = ef.email_check(ef.verdict(checks, lead)) if lead else ""
            r.update({c: a.get(c, "") for c in ADDED})
            if ef.is_guess(r):                       # no guessed emails (2026-12-10)
                r["research_note"] = "; ".join(x for x in (
                    r["research_note"], f"guessed email {r['buyer_email']} removed") if x)
                r.update(buyer_email="", buyer_email_basis="",
                         research_confidence="name published; no email")
            r["buyer_email_check"] = (ef.email_check(ef.verdict(checks, r["buyer_email"]))
                                      if r["buyer_email"] else "")
            r["dept_email_check"] = (ef.email_check(ef.verdict(checks, r["dept_email"]))
                                     if r["dept_email"] else "")
            n_buyer += bool(r["buyer_name"])
            n_checked += bool(r["buyer_email_check"])
        with open(out, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        print(f"{len(rows)} rows -> {os.path.relpath(out)}: buyer named {n_buyer}, "
              f"buyer email checked {n_checked}, inbox {sum(bool(r['dept_email']) for r in rows)}")


if __name__ == "__main__":
    main()
