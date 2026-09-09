"""
Airotone — fill `fullState` from the States table

`Orgs`, `SORHS` and `SRHAS` all store the state as a 2-letter code in `state`.
Salesforce email templates need the spelled-out name, so each table also carries a
`fullState` column. This joins `state` -> `States.code` -> `States.name` and writes
the result.

`States` is the base's own source of truth for the code/name pair — the same join
`shortlist_leads.py` uses — so nothing here hardcodes a state list. A code that
isn't in `States` (territories, which only `Facilities` carries) is reported as
unresolved rather than guessed at.

Field ownership:
    code owns `fullState` — it is derived, so a wrong value is corrected in place
    the human owns `Target Status`, which is never read or written here

Writing a derived display field onto a `Target` record is contact-enrichment-class
work and is explicitly allowed: it can neither un-target nor resurface anything.
Rows already holding the right value are skipped, so a re-run writes nothing.

Usage:  python fill_full_state.py              # write
        python fill_full_state.py --dry-run    # report only
"""

import os
import sys

from dotenv import load_dotenv
from pyairtable import Api as AirtableApi

load_dotenv()

TABLES = ["Orgs", "SORHS", "SRHAS"]

CODE_FIELD = "state"        # 2-letter code, source
FULL_FIELD = "fullState"    # spelled-out name, code-owned


def connect():
    """The Airtable base. Timeout matches sync.py: pyairtable defaults to none,
    so a stalled read would hang a cron run forever with nothing in the log."""
    at = AirtableApi(os.environ["AIRTABLE_TOKEN"], timeout=(10, 30))
    return at.base(os.environ["AIRTABLE_BASE_ID"])


def load_state_names(base) -> dict[str, str]:
    """code -> name, from the States table.

    Same join surface as shortlist_leads.py: States is the only place both the
    code and the full name live.
    """
    rows = base.table("States").all(fields=["code", "name"])
    return {
        str(f["code"]).strip(): str(f["name"]).strip()
        for f in (r["fields"] for r in rows)
        if f.get("code") and f.get("name")
    }


def plan_table(base, table_name: str, names: dict[str, str]) -> tuple[list[dict], int, list[str]]:
    """Return (updates, already_correct, unresolved_codes) for one table."""
    table = base.table(table_name)
    rows = table.all(fields=[CODE_FIELD, FULL_FIELD])

    updates, correct, unresolved = [], 0, []
    for r in rows:
        code = str(r["fields"].get(CODE_FIELD) or "").strip()
        current = str(r["fields"].get(FULL_FIELD) or "").strip()
        want = names.get(code)

        if not want:
            # Blank state, or a code States doesn't carry. Leave whatever is there
            # alone — blanking a cell we can't derive is worse than a stale one.
            if code:
                unresolved.append(code)
            continue
        if current == want:
            correct += 1
            continue
        updates.append({"id": r["id"], "fields": {FULL_FIELD: want}})

    return updates, correct, unresolved


def run(base, dry_run: bool = False) -> dict[str, dict]:
    """Fill `fullState` across TABLES. Returns per-table counts."""
    names = load_state_names(base)
    summary = {}

    for table_name in TABLES:
        updates, correct, unresolved = plan_table(base, table_name, names)
        if updates and not dry_run:
            base.table(table_name).batch_update(updates)
        summary[table_name] = {
            "written": len(updates),
            "already_correct": correct,
            "unresolved": sorted(set(unresolved)),
            "unresolved_rows": len(unresolved),
        }

    return summary


def format_summary(summary: dict[str, dict], dry_run: bool = False) -> str:
    prefix = "[dry-run] would write" if dry_run else "wrote"
    lines = []
    for table_name, s in summary.items():
        line = (f"  {table_name:<7} {prefix} {s['written']:>4}, "
                f"{s['already_correct']:>4} already correct")
        if s["unresolved_rows"]:
            line += (f", {s['unresolved_rows']} unresolved "
                     f"({', '.join(s['unresolved'])})")
        lines.append(line)
    return "\n".join(lines)


def main():
    dry_run = "--dry-run" in sys.argv
    base = connect()

    print(f"Filling {FULL_FIELD} from States.name" + (" (dry run)" if dry_run else ""))
    summary = run(base, dry_run=dry_run)
    print(format_summary(summary, dry_run))

    total = sum(s["written"] for s in summary.values())
    print(f"\n{'would write' if dry_run else 'wrote'} {total} rows across {len(TABLES)} tables.")


if __name__ == "__main__":
    main()
