"""One-off: run the whole fire-lead enrichment chain, in order (2026-12-01; batches 2026-12-09).

  0. firecrawl_feedback_flush.py  send ratings a capped day queued (refunds)  (free)
  1. research_fire_leads.py       free sources first, then map + scrape       (credits)
  2. extract_fire_research.py     buyer name, phone, email (published/guessed) (free)
  3. verify_fire_emails.py        Orbisearch deliverability checks             (credits)
  4. build                        enrich_fire_leads.py (leads batch) or
                                  build_prospect_outputs.py (prospects batch)  (free)

`--batch` picks the rows (fire_batches.py): `leads-2026-11-23` (default, the 100 leads
already in Salesforce) or `prospects-2026-12-09` (Top 50 academies + Florida 50+ departments).
Every step saves as it goes and skips work already done, so it is safe to stop and re-run.
Writes nothing to Salesforce or Airtable.

    python scripts/oneoff/run_fire_enrichment.py --batch prospects-2026-12-09 --dry-run
    python scripts/oneoff/run_fire_enrichment.py --batch prospects-2026-12-09 \\
        --research-cap 300 --verify-cap 200
    python scripts/oneoff/run_fire_enrichment.py --skip-research --verify-cap 50
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import fire_batches  # noqa: E402


def step(title, script, *args):
    print(f"\n=== {title} ===", flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args])
    if r.returncode != 0:
        sys.exit(f"{script} failed (exit {r.returncode}); later steps not run. "
                 "Progress so far is saved; fix and re-run.")


def main():
    ap = argparse.ArgumentParser()
    fire_batches.add_arg(ap)
    ap.add_argument("--research-cap", type=int, default=250)
    ap.add_argument("--verify-cap", type=int, default=150)
    ap.add_argument("--dry-run", action="store_true",
                    help="no Firecrawl calls: what research would do, extract, the emails "
                         "to check, rebuild")
    ap.add_argument("--skip-research", action="store_true")
    ap.add_argument("--redo-not-found", action="store_true",
                    help="research: one more try for paid leads where nobody was found")
    ap.add_argument("--skip-verify", action="store_true")
    args = ap.parse_args()
    batch = fire_batches.get(args.batch)
    b = ["--batch", args.batch]

    from firecrawl_api import LOCK_ENV, single_run_lock
    from paths import EXPORTS
    if not args.dry_run:
        single_run_lock(os.path.join(EXPORTS, ".fire-enrichment.lock"))
        os.environ[LOCK_ENV] = "1"            # the steps below run under this lock
        step("0/4 Claim queued refunds", "firecrawl_feedback_flush.py")

    if args.dry_run:
        step("1/4 Research (dry run)", "research_fire_leads.py", *b, "--dry-run",
             "--cap", str(args.research_cap))
    elif not args.skip_research:
        step("1/4 Research", "research_fire_leads.py", *b, "--cap", str(args.research_cap),
             *(["--redo-not-found"] if args.redo_not_found else []))
    step("2/4 Extract", "extract_fire_research.py", *b)
    if args.dry_run:
        step("3/4 Verify (dry run)", "verify_fire_emails.py", *b, "--dry-run")
    elif not args.skip_verify:
        step("3/4 Verify", "verify_fire_emails.py", *b, "--cap", str(args.verify_cap))
    step("4/4 Build", batch["build"])


if __name__ == "__main__":
    main()
