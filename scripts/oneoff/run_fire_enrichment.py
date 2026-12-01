"""One-off: run the whole fire-lead enrichment chain, in order (2026-12-01).

  1. research_fire_leads.py   free sources first, then Firecrawl map + scrape   (credits)
  2. extract_fire_research.py buyer name, phone, email (published or guessed)   (free)
  3. verify_fire_emails.py    Orbisearch deliverability checks                  (credits)
  4. enrich_fire_leads.py     rebuild data/exports/fire-leads-enriched-2026-11-23.csv

Every step saves as it goes and skips work already done, so it is safe to stop and re-run.
Writes nothing to Salesforce or Airtable.

    python scripts/oneoff/run_fire_enrichment.py --dry-run      # free: what would run
    python scripts/oneoff/run_fire_enrichment.py                # research cap 250, verify 150
    python scripts/oneoff/run_fire_enrichment.py --skip-research --verify-cap 50
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def step(title, script, *args):
    print(f"\n=== {title} ===", flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args])
    if r.returncode != 0:
        sys.exit(f"{script} failed (exit {r.returncode}); later steps not run. "
                 "Progress so far is saved; fix and re-run.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--research-cap", type=int, default=250)
    ap.add_argument("--verify-cap", type=int, default=150)
    ap.add_argument("--dry-run", action="store_true",
                    help="no Firecrawl calls: extract, list the emails to check, rebuild")
    ap.add_argument("--skip-research", action="store_true")
    ap.add_argument("--redo-not-found", action="store_true",
                    help="research: one more try for paid leads where nobody was found")
    ap.add_argument("--skip-verify", action="store_true")
    args = ap.parse_args()

    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.dirname(HERE))
    from firecrawl_api import LOCK_ENV, single_run_lock
    from paths import EXPORTS
    single_run_lock(os.path.join(EXPORTS, ".fire-enrichment.lock"))
    os.environ[LOCK_ENV] = "1"            # the steps below run under this lock

    if not (args.dry_run or args.skip_research):
        step("1/4 Research", "research_fire_leads.py", "--cap", str(args.research_cap),
             *(["--redo-not-found"] if args.redo_not_found else []))
    step("2/4 Extract", "extract_fire_research.py")
    if args.dry_run:
        step("3/4 Verify (dry run)", "verify_fire_emails.py", "--dry-run")
    elif not args.skip_verify:
        step("3/4 Verify", "verify_fire_emails.py", "--cap", str(args.verify_cap))
    step("4/4 Build the CSV", "enrich_fire_leads.py")


if __name__ == "__main__":
    main()
