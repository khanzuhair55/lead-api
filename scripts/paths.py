"""Where things live in the repo.

Scripts sit in `scripts/` (one-off ones in `scripts/oneoff/`), but data, logs, `.env`
and `sync_state.json` live at the repo root. So every path is built from ROOT here,
never from a script's own `__file__`, which would point inside `scripts/`.

    data/                    generated reports + base-health-baseline.json
    data/seeds/              input CSVs the base was seeded from
    data/audit/              prune / merge plans and their backups (the way back)
    data/reviews/            written analyses (triage, drift review, name derivation)
    data/exports/            one-off CSV exports
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SEEDS = os.path.join(DATA, "seeds")
AUDIT = os.path.join(DATA, "audit")
REVIEWS = os.path.join(DATA, "reviews")
EXPORTS = os.path.join(DATA, "exports")
