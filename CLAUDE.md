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
When a change affects either of these, update it as part of the same commit:
- `README.md` — setup and usage instructions
- `SCHEMA.md` — live Airtable schema snapshot. This is a point-in-time reference,
  not auto-generated — re-query the Airtable meta API
  (`GET /v0/meta/bases/{AIRTABLE_BASE_ID}/tables`) if it might be stale before
  trusting it.

## Known open items
- `fitScore`, `connectorValue`, `rhtpLane` on the Orgs table are TODO — no script
  computes them yet, logic not yet defined.
- `KNOWN_DUPLICATE_AWARD_IDS` in `sync.py` is a manually-audited skiplist of
  duplicate award records — check there before assuming an award is "missing."
- `SORHS`, `SORH Contacts`, `SRHAS`, `rhtp spotlight 50` tables were manually
  seeded from CSVs in `data/` — no script automates re-importing them.
