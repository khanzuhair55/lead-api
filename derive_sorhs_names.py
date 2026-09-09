"""
Airotone — derive firstName / lastName for SORHS rows

Salesforce requires `Lead.LastName`, and the sync used to satisfy that by putting
the org name in it. To put a real person there, SORHS needs person names — but
`SORHS` carries the email and no name, while `SORH Contacts` carries names and no
email. Neither alone is enough; crossing them is.

Two tiers, in confidence order:

  tier 1 — contacts-verified. The email local part matches exactly one person in
           `SORH Contacts` for that org, under the local-part patterns below.
           The name written is the string a human typed into `SORH Contacts`, so
           nothing about its capitalisation is guessed. Ambiguous matches (more
           than one candidate) are rejected, not broken by a tiebreak.

  tier 2 — email-parsed. No contacts match, but the local part is unambiguously
           `first.last` or `first.m.last`. Title-cased per hyphen-separated token
           so compound surnames survive ("love-tillotson" -> "Love-Tillotson").

Role addresses and opaque locals (wellahead@, ruralhealth@, lad3@, mm@) resolve to
neither tier and are left empty.

Field ownership:
    the human owns `firstName` / `lastName` — this only ever fills a blank cell,
    and never overwrites a name you typed. That is what makes it rerunnable.

`Unknown` is never written to Airtable. An empty `lastName` *is* the research
queue; a placeholder there would erase the only thing separating "researched,
nobody found" from "not yet researched". The `Unknown` literal is substituted at
Salesforce payload time instead — see sf_lead_mappings.py.

Usage:  python derive_sorhs_names.py            # report only (default)
        python derive_sorhs_names.py --apply    # write the blanks
"""

import os
import re
import sys
from collections import defaultdict

from dotenv import load_dotenv
from pyairtable import Api as AirtableApi

load_dotenv()

TABLE = "SORHS"
CONTACTS_TABLE = "SORH Contacts"

FIRST_FIELD = "firstName"
LAST_FIELD = "lastName"

REPORT_PATH = os.path.join(os.path.dirname(__file__), "data", "sorhs-name-derivation.md")


def norm(text: str) -> str:
    """Lowercase letters only — the comparable form of a name or an email local."""
    return re.sub(r"[^a-z]", "", text.lower())


def split_name(full: str) -> tuple[str, str] | None:
    """'Jennifer Love-Tillotson' -> ('Jennifer', 'Love-Tillotson'). Middles dropped."""
    parts = full.split()
    if len(parts) < 2:
        return None
    first, last = parts[0], parts[-1]
    if not norm(first) or not norm(last):
        return None
    return first, last


def local_part_patterns(full: str) -> set[str]:
    """Every normalised email-local shape this person's name could plausibly take."""
    parts = full.split()
    split = split_name(full)
    if not split:
        return set()
    first, last = norm(split[0]), norm(split[1])
    out = {first + last, first[0] + last, last + first[0], last, first + last[0]}
    if len(parts) > 2:
        middle = norm(parts[1])
        if middle:
            out |= {first + middle[0] + last, first + middle + last}
    return out


def match_contacts(local: str, candidates: list[str]) -> str | None:
    """The one candidate whose name shapes contain this local part, or None.

    None on zero matches *and* on more than one — an ambiguous match is a guess,
    and a wrong person's name is worse than no name.
    """
    hits = {c for c in candidates if local in local_part_patterns(c)}
    return hits.pop() if len(hits) == 1 else None


def parse_email_name(local_raw: str) -> tuple[str, str] | None:
    """'mindy.a.goff' -> ('Mindy', 'Goff'). None unless it parses unambiguously."""
    tokens = [t for t in local_raw.split(".") if t]
    if not 2 <= len(tokens) <= 3:
        return None
    # Middle token may be a bare initial; the outer two must be real words.
    if len(tokens[0]) < 2 or len(tokens[-1]) < 2:
        return None
    if not all(re.fullmatch(r"[a-z][a-z'-]*", t) for t in tokens):
        return None
    titlecase = lambda w: "-".join(p.capitalize() for p in w.split("-"))
    return titlecase(tokens[0]), titlecase(tokens[-1])


def derive(record: dict, contacts_by_org: dict[str, list[str]]) -> dict:
    """Resolve one SORHS row to (firstName, lastName, tier, evidence)."""
    f = record["fields"]
    email = str(f.get("Email") or "").strip()
    org = str(f.get("orgName") or "").strip()
    local_raw = re.sub(r"\d+$", "", email.split("@")[0].lower()) if email else ""

    out = {
        "id": record["id"],
        "state": str(f.get("state") or ""),
        "org": org,
        "email": email,
        "first": "",
        "last": "",
        "tier": "unresolved",
        "evidence": "",
        "current_first": str(f.get(FIRST_FIELD) or "").strip(),
        "current_last": str(f.get(LAST_FIELD) or "").strip(),
    }
    if not local_raw:
        return out

    matched = match_contacts(norm(local_raw), contacts_by_org.get(org, []))
    if matched:
        first, last = split_name(matched)
        out.update(first=first, last=last, tier="contacts",
                   evidence=f"SORH Contacts: {matched}")
        return out

    parsed = parse_email_name(local_raw)
    if parsed:
        out.update(first=parsed[0], last=parsed[1], tier="email",
                   evidence=f"parsed from {local_raw}")
    return out


def load(base) -> list[dict]:
    rows = base.table(TABLE).all(
        fields=["orgName", "state", "Email", FIRST_FIELD, LAST_FIELD])
    contacts = base.table(CONTACTS_TABLE).all(fields=["Organization Name", "Contact Name"])

    by_org = defaultdict(list)
    for r in contacts:
        f = r["fields"]
        name = str(f.get("Contact Name") or "").strip()
        org = str(f.get("Organization Name") or "").strip()
        if name and org:
            by_org[org].append(name)

    return [derive(r, by_org) for r in rows]


def build_updates(results: list[dict]) -> list[dict]:
    """Only ever fills a blank. A name already in the cell is the human's."""
    updates = []
    for r in results:
        if r["tier"] == "unresolved":
            continue
        fields = {}
        if r["first"] and not r["current_first"]:
            fields[FIRST_FIELD] = r["first"]
        if r["last"] and not r["current_last"]:
            fields[LAST_FIELD] = r["last"]
        if fields:
            updates.append({"id": r["id"], "fields": fields})
    return updates


def write_report(results: list[dict], updates: list[dict]) -> None:
    by_tier = lambda t: [r for r in results if r["tier"] == t]
    pending = {u["id"] for u in updates}

    lines = [
        "# SORHS name derivation",
        "",
        "Generated by `derive_sorhs_names.py`. Review before `--apply`.",
        "",
        f"- **contacts-verified (tier 1):** {len(by_tier('contacts'))} — "
        "email local part uniquely matched one person in `SORH Contacts`",
        f"- **email-parsed (tier 2):** {len(by_tier('email'))} — "
        "no contacts match; local part parsed as `first.last` / `first.m.last`",
        f"- **unresolved:** {len(by_tier('unresolved'))} — "
        "left empty; these push to Salesforce as `LastName = Unknown`",
        f"- **rows this run would write:** {len(updates)} "
        "(blank cells only; existing names are never overwritten)",
        "",
        "Tier 2 is the tier worth eyeballing: the name is inferred from the address,",
        "not corroborated against a human-typed record.",
        "",
        "| State | Tier | First | Last | Email | Evidence | Write? |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in sorted(results, key=lambda x: (x["tier"], x["state"])):
        mark = "yes" if r["id"] in pending else ("has value" if r["tier"] != "unresolved" else "—")
        lines.append(
            f"| {r['state']} | {r['tier']} | {r['first'] or '—'} | {r['last'] or '—'} "
            f"| `{r['email'] or '—'}` | {r['evidence'] or '—'} | {mark} |")

    lines += ["", "## Unresolved", "",
              "No person is derivable from these addresses — role accounts and opaque",
              "locals. They stay blank in Airtable, which is what makes",
              "`LastName = \"Unknown\"` in Salesforce a usable research queue.", ""]
    for r in sorted(by_tier("unresolved"), key=lambda x: x["state"]):
        lines.append(f"- **{r['state']}** `{r['email'] or 'no email'}` — {r['org']}")
    lines.append("")

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w") as fh:
        fh.write("\n".join(lines))


def main():
    apply = "--apply" in sys.argv
    at = AirtableApi(os.environ["AIRTABLE_TOKEN"], timeout=(10, 30))
    base = at.base(os.environ["AIRTABLE_BASE_ID"])

    results = load(base)
    updates = build_updates(results)
    write_report(results, updates)

    for tier in ("contacts", "email", "unresolved"):
        print(f"  {tier:<12} {sum(1 for r in results if r['tier'] == tier):>3}")
    print(f"\nrows to write: {len(updates)} of {len(results)}")
    print(f"report: {os.path.relpath(REPORT_PATH)}")

    if not apply:
        print("\nreport only — re-run with --apply to write.")
        return
    if updates:
        base.table(TABLE).batch_update(updates)
    print(f"\nwrote {len(updates)} rows to {TABLE}.")


if __name__ == "__main__":
    main()
