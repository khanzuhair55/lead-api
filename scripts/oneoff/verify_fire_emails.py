"""One-off: check that the fire leads' emails are deliverable before marketing sends (2026-12-01).

Uses Orbisearch `people/email-verify` through Firecrawl's REST API (1 credit per address at
this team's price). Checked, for the FFCA booth and FL academy leads only (never the website
sign-ups, owner's decision 2026-11-23):
  - the lead's own email
  - the buyer email (hand-reviewed research first, else the extractor's)
  - the department inbox

Every verdict is cached in `fire-leads-email-checks-2026-12-01.json`, keyed by address, so
no address is ever paid for twice; the verdicts from the 2026-11-23 trial are seeded into it.
`enrich_fire_leads.py` reads the cache for the CSV's status columns.

    python scripts/oneoff/verify_fire_emails.py --dry-run          # what it would check, free
    python scripts/oneoff/verify_fire_emails.py --probe a@b.gov    # one address, shows raw reply
    python scripts/oneoff/verify_fire_emails.py                    # all, cap 150 credits
"""

import argparse
import csv
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from paths import EXPORTS  # noqa: E402

import enrich_fire_leads as ef  # noqa: E402

CACHE = os.path.join(EXPORTS, "fire-leads-email-checks-2026-12-01.json")


def load_json(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def load_cache():
    """The cache, seeded once with the trial's verdicts from the reviewed research file."""
    cache = load_json(CACHE)
    reviewed = load_json(ef.RESEARCH)
    with open(ef.OUT_FULL, encoding="utf-8") as fh:
        emails = {r["sf_key"]: r["email"].lower() for r in csv.DictReader(fh)}
    for key, r in reviewed.items():
        pairs = [(emails.get(key, ""), r.get("email_status"), r.get("email_substatus")),
                 (r.get("buyer_email", "").lower(),
                  (r.get("buyer_email_status") or "").split(" ")[0], "")]
        for addr, status, sub in pairs:
            if addr and status and addr not in cache:
                cache[addr] = {"status": status, "substatus": sub or "",
                               "checked": "2026-11-23 trial"}
    return cache


def targets(batch_name=None):
    """[(email, why)] to check for one batch (fire_batches.py), deduplicated. Leads batch:
    booth and academy leads only. Prospects: every row not already in Salesforce."""
    import fire_batches
    batch = fire_batches.get(batch_name or fire_batches.DEFAULT)
    reviewed = load_json(batch["reviewed"]) if batch["reviewed"] else {}
    auto = load_json(batch["auto"])
    out, seen = [], set()
    for row in batch["rows"]():
        if not batch["verify"](row):
            continue
        key = row["sf_key"]
        r = {**auto.get(key, {}), **{k: v for k, v in reviewed.get(key, {}).items() if v}}
        for addr, why in ((row["email"], "lead"), (r.get("buyer_email", ""), "buyer"),
                          (r.get("dept_email", ""), "inbox")):
            addr = (addr or "").strip().lower()
            if addr and "@" in addr and addr not in seen:
                seen.add(addr)
                out.append((addr, f"{why}: {row['company'][:40]}"))
    return out


def save(cache):
    from firecrawl_api import merge_save
    merge_save(CACHE, cache, sort_keys=True)


def record(cache, addr, rec):
    cache[addr] = {"status": rec.get("status", ""), "substatus": rec.get("substatus", ""),
                   "catch_all": rec.get("is_domain_catch_all"),
                   "role_account": rec.get("is_role_account"),
                   "checked": time.strftime("%Y-%m-%d")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cap", type=int, default=150, help="Firecrawl credit cap for this run")
    ap.add_argument("--dry-run", action="store_true", help="list what would be checked; free")
    ap.add_argument("--probe", metavar="EMAIL", help="check one address and show the raw reply")
    import fire_batches
    fire_batches.add_arg(ap)
    args = ap.parse_args()
    if not args.dry_run:
        from firecrawl_api import single_run_lock
        single_run_lock(os.path.join(EXPORTS, ".fire-enrichment.lock"))

    cache = load_cache()
    save(cache)
    if args.probe:
        from firecrawl_api import Firecrawl
        fc = Firecrawl(cap=1)
        rec, raw = fc.verify(args.probe.strip())
        shown = re.sub(r'("feedbackToken":\s*")[^"]+', r"\1<hidden>", json.dumps(raw, indent=1))
        print(shown[:3000])
        if rec:
            record(cache, args.probe.strip().lower(), rec)
            save(cache)
            print(f"\nparsed: {rec.get('status')} / {rec.get('substatus')} -> cached")
        else:
            print("\nNo verdict found in the reply; nothing cached. Send me the output above.")
        return

    todo = [(a, why) for a, why in targets(args.batch) if a not in cache]
    print(f"[{args.batch}] {len(targets(args.batch))} addresses to check; "
          f"{len(targets(args.batch)) - len(todo)} already checked; {len(todo)} to check "
          f"(~{len(todo)} credits, cap {args.cap})")
    if args.dry_run:
        for a, why in todo:
            print(f"  {a:<45} {why}")
        return

    from firecrawl_api import Firecrawl, OutOfCredits
    fc = Firecrawl(args.cap)
    start = fc.balance()
    done, statuses = 0, {}
    try:
        for addr, why in todo:
            if not fc.can("verify"):
                print("Credit cap reached; stopping. Re-run to continue.")
                break
            rec, raw = fc.verify(addr)
            if not rec:
                print(f"  {addr:<45} no verdict ({str(raw)[:120]})")
                continue
            record(cache, addr, rec)
            save(cache)                                   # save as we go
            done += 1
            if done % 10 == 0:
                fc.guard(start)                           # real balance vs the cap
            # Honest rating: a definite verdict (deliverable or not) is what we asked for;
            # catch-all, risky and unknown answer the question only partly.
            definite = rec.get("status") in ("safe", "invalid")
            fc.alexandria_feedback(
                "good" if definite else "partial",
                f"verdict {rec.get('status')}/{rec.get('substatus')}"
                + ("" if definite else "; not a definite answer"),
                rec.get("_feedback_token"), addr.split("@")[1])
            statuses[rec.get("status")] = statuses.get(rec.get("status"), 0) + 1
            print(f"  {addr:<45} {rec.get('status'):<8} {rec.get('substatus', '')}")
    except OutOfCredits as e:
        print(f"Stopped: out of credits ({e}). Progress saved.")

    end = fc.balance()
    print("\n" + fc.summary())
    if None not in (start, end):
        print(f"Balance {start} -> {end}: {start - end} credits net of refunds")
    print(f"verdicts this run: {statuses}; cache -> {os.path.relpath(CACHE)}")


if __name__ == "__main__":
    main()
