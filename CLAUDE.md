# Working conventions for this project

## Git workflow
Follow this order at the end of a session, or after a meaningful chunk of work:
1. Check `git status` at the start of a session to see if anything's uncommitted from before.
2. Make the code/config changes.
3. Update `README.md` and/or `SCHEMA.md` if this session's changes made either stale (see "Docs to keep in sync" below) — do this *before* committing, not as a follow-up commit.
4. Commit — code changes and any doc updates together, in the same commit, with a message describing what changed and why (not just "update").
5. Ask before pushing ("push too?") rather than assuming — pushing is a separate, explicit step from committing.

## Remote
Private GitHub repo: `github.com/khanzuhair55/airotone-api`. Push/pull via the
`github-khanzuhair55` SSH host alias (see `~/.ssh/config`) — not plain `github.com`,
which resolves to a different account's key on this machine.

## Docs to keep in sync
When a change affects any of these, update it as part of the same commit:
- `README.md` — setup and usage instructions
- `SCHEMA.md` — live Airtable schema snapshot. This is a point-in-time reference,
  not auto-generated — re-query the Airtable meta API
  (`GET /v0/meta/bases/{AIRTABLE_BASE_ID}/tables`) if it might be stale before
  trusting it.
- `SHORTLISTING.md` — the BD lead shortlisting workflow: field ownership, tuning
  knobs, data quirks, and how to verify a change.
- `FIXES.md` — log of silent-failure bugs. Add an entry when fixing a bug that
  failed quietly rather than erroring.

## Field ownership (hard rule)
On `Orgs`, `SORHS` and `SRHAS`: **code owns `BD Shortlisted` and `BD Shortlist
Notes`; the human owns `Target Status`.** No script may write `Target Status`, and
no script may modify a record that has one set — any value, including `Candidate`.
Breaking this can silently un-target a committed lead or resurface a rejected one.
See `SHORTLISTING.md`.

## Testing against the live base
Never write sentinel or test values into live records to manufacture a
verification signal. Use a dedicated throwaway record and delete it afterwards, or
ask first. When verifying idempotency, remember a UI edit between snapshot and run
is indistinguishable from a script write — diff the actual fields before concluding
the code did it.

## Known open items
- `fitScore`, `connectorValue`, `rhtpLane` on the Orgs table are TODO — no script
  computes them yet, logic not yet defined.
- `KNOWN_DUPLICATE_AWARD_IDS` in `sync.py` is a manually-audited skiplist of
  duplicate award records — check there before assuming an award is "missing."
- `SORHS`, `SORH Contacts`, `SRHAS`, `rhtp spotlight 50` tables were manually
  seeded from CSVs in `data/` — no script automates re-importing them. (`SORHS`
  and `SRHAS` are now read by `shortlist_leads.py`, which also writes their
  `BD Shortlisted`/`BD Shortlist Notes` fields — but the seeding is still manual.)
- Orgs contains non-organizations — program line-items, evaluation contracts, TBD
  vendors — because it's derived from `Awards.awardeeName`. `EXCLUDE_NAME_PATTERNS`
  in `shortlist_criteria.py` filters the known ones; expect to add more.
