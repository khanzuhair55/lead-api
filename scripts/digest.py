"""
1 / 2 / 4-week digest of the pipeline, built from git history alone.

    python scripts/digest.py            # writes data/digest.md
    python scripts/digest.py --json     # also writes data/digest.json
    python scripts/digest.py --dashboard DIR   # row tables for the published digest page

Run by `run_shortlist_weekly.sh` right after the Monday shortlist, so each digest
includes that morning's shortlist.

No Airtable or RCJ calls. Everything comes from the committed history of the two
generated reports: `data/base-health.md` (one commit per nightly sync) and
`data/leads-shortlist.md` (one commit per weekly run). That makes the digest
reproducible for any past date, and free to run. The cost is that it can only see
what those reports recorded. A night with no health commit shows up as a missed run,
which is the point: a sync that hung or died writes no report (see FIXES.md,
2026-10-13).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from collections import Counter
from paths import ROOT, DATA

HERE = ROOT  # git runs from the repo root; report paths are root-relative
# Report history lives on the `reports` branch (report_commit.py); main holds only real
# changes, which is where the "Changes" list comes from.
REPORTS_REF = "reports"
MAIN_REF = "main"
HEALTH = "data/base-health.md"
SHORTLIST = "data/leads-shortlist.md"
OUT_MD = os.path.join(DATA, "digest.md")
OUT_JSON = os.path.join(DATA, "digest.json")
WINDOWS = (7, 14, 28)
TABLES = ("Awards", "Orgs", "Opportunities", "Events")
# Commits written by cron. Everything else in a window is a human (or Claude) change
# worth listing.
AUTOMATED = re.compile(r"^(Base health \d|Weekly BD shortlist refresh|Weekly digest - )")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=HERE, check=True,
                          capture_output=True, text=True).stdout


def history(path: str) -> list[tuple[str, dt.datetime]]:
    """(commit, commit time) for every commit touching `path`, oldest first."""
    out = []
    for line in git("log", "--reverse", "--format=%H %cI", REPORTS_REF, "--", path).splitlines():
        sha, when = line.split(" ", 1)
        out.append((sha, dt.datetime.fromisoformat(when)))
    return out


# ── parsing ────────────────────────────────────────────────────────────────────

def parse_health(text: str) -> dict | None:
    m = re.search(r"\*\*Last run:\*\* (\d{4}-\d{2}-\d{2})", text)
    if not m:
        return None
    rep = {"date": dt.date.fromisoformat(m.group(1)),
           "status": (re.search(r"\*\*Status:\*\* (\w+)", text) or [None, "?"])[1],
           "rows": {}, "stale": {}, "warns": [], "errors": []}
    for t, n in re.findall(r"^\| (\w[\w ]*?) \| (\d+) \|$", text, re.M):
        rep["rows"][t] = int(n)
    for t, _base, _touched, stale, pct in re.findall(
            r"^\| (Awards|Orgs) \| (\d+) \| (\d+) \| (\d+) \| ([\d.]+)% \|$", text, re.M):
        rep["stale"][t] = float(pct)
    m = re.search(r"`Awards\.activityType` \| (\d+) \| (\d+) \| ([\d.]+)%", text)
    rep["activity_empty_pct"] = float(m.group(3)) if m else None
    for sev, group, detail in re.findall(r"^\| (WARN|ERROR) \| ([^|]+) \| ([^|]+) \|$", text, re.M):
        rep["warns" if sev == "WARN" else "errors"].append(f"{group.strip()}: {detail.strip()}")
    return rep


ROW = re.compile(r"^\| \d+ \| (.+?) \| ([A-Z,]*) \| ([\d.]+) \| (.*?) \| .*\|$")


def parse_shortlist(text: str) -> dict[str, dict]:
    """Orgs section only: {name: {state, score, why}}."""
    m = re.search(r"## Buyer candidates \(Orgs\)(.*?)(\n## |\Z)", text, re.S)
    rows = {}
    for line in (m.group(1) if m else "").splitlines():
        r = ROW.match(line)
        if r:
            rows[r.group(1)] = {"state": r.group(2), "score": float(r.group(3)),
                                "why": r.group(4)}
    return rows


# ── assembly ───────────────────────────────────────────────────────────────────

def health_by_day() -> dict[dt.date, dict]:
    """Last report per day. A same-day manual re-run supersedes the cron one."""
    days = {}
    for sha, _ in history(HEALTH):
        rep = parse_health(git("show", f"{sha}:{HEALTH}"))
        if rep:
            days[rep["date"]] = rep
    return days


def shortlist_runs() -> list[dict]:
    runs = []
    for sha, when in history(SHORTLIST):
        subject = git("log", "-1", "--format=%s", sha).strip()
        m = re.search(r"Orgs:\+(\d+)/-(\d+)", subject)
        runs.append({"sha": sha, "date": when.date(), "subject": subject,
                     "added": int(m.group(1)) if m else None,
                     "removed": int(m.group(2)) if m else None})
    return runs


def window(days: int, end: dt.date, health: dict, runs: list[dict]) -> dict:
    start = end - dt.timedelta(days=days)
    in_window = [d for d in sorted(health) if start < d <= end]
    # Compare against the last report at or before the window opened; fall back to the
    # first one inside it when history doesn't reach back that far.
    before = [d for d in sorted(health) if d <= start]
    first = health[before[-1]] if before else (health[in_window[0]] if in_window else None)
    last = health[in_window[-1]] if in_window else None

    expected = [start + dt.timedelta(days=i) for i in range(1, days + 1)]
    missed = [d.isoformat() for d in expected if d not in health]

    w_runs = [r for r in runs if start < r["date"] <= end]
    prior = [r for r in runs if r["date"] <= start]
    now_rows = parse_shortlist(git("show", f"{runs[-1]['sha']}:{SHORTLIST}")) if runs else {}
    then_rows = parse_shortlist(git("show", f"{prior[-1]['sha']}:{SHORTLIST}")) if prior else {}
    new = {n: r for n, r in now_rows.items() if n not in then_rows}
    gone = sorted(n for n in then_rows if n not in now_rows)

    commits = [line.split(" ", 2) for line in git(
        "log", MAIN_REF, f"--since={start.isoformat()} 23:59", f"--until={end.isoformat()} 23:59",
        "--format=%h %cs %s").splitlines()]
    notable = [{"sha": c[0], "date": c[1], "subject": c[2]}
               for c in commits if not AUTOMATED.match(c[2])]

    return {
        "days": days,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "compared_from": first["date"].isoformat() if first else None,
        "rows": {t: {"from": first["rows"].get(t) if first else None,
                     "to": last["rows"].get(t) if last else None} for t in TABLES},
        "stale_pct": {t: {"from": first["stale"].get(t) if first else None,
                          "to": last["stale"].get(t) if last else None}
                      for t in ("Awards", "Orgs")},
        "activity_empty_pct": {"from": first["activity_empty_pct"] if first else None,
                               "to": last["activity_empty_pct"] if last else None},
        "nights": {"reported": len(in_window), "expected": days, "missed": missed,
                   "status": dict(Counter(health[d]["status"] for d in in_window))},
        "errors": sorted({e for d in in_window for e in health[d]["errors"]}),
        "latest_warns": last["warns"] if last else [],
        "shortlist": {
            "runs": [{"date": r["date"].isoformat(), "added": r["added"],
                      "removed": r["removed"]} for r in w_runs],
            "total_from": len(then_rows) if prior else None,
            "total_to": len(now_rows),
            "new_count": len(new),
            "new_by_state": dict(Counter(r["state"] for r in new.values()).most_common()),
            "top_new": [{"name": n, **r} for n, r in
                        sorted(new.items(), key=lambda kv: -kv[1]["score"])[:10]],
            "dropped": gone,
        },
        "notable_commits": notable,
    }


def build() -> dict:
    health = health_by_day()
    runs = shortlist_runs()
    if not health:
        sys.exit("no base-health history to digest")
    end = max(health)
    return {"generated": dt.datetime.now().isoformat(timespec="seconds"),
            "as_of": end.isoformat(),
            "windows": [window(n, end, health, runs) for n in WINDOWS]}


# ── rendering ──────────────────────────────────────────────────────────────────

def _count(a, b) -> str:
    """Row counts: '5227 → 5654 (+427, +8%)'."""
    if a is None or b is None:
        return "—" if b is None else f"{b}"
    rel = f", {(b - a) / a * 100:+.0f}%" if a else ""
    return f"{a} → {b} ({b - a:+}{rel})"


def _rate(a, b) -> str:
    """Rates already in percent: '55.0% → 53.2% (-1.8pp)'. A change in a rate is in
    percentage points, not percent."""
    if a is None or b is None:
        return "—" if b is None else f"{b:.1f}%"
    return f"{a:.1f}% → {b:.1f}% ({b - a:+.1f}pp)"


def render(d: dict) -> str:
    L = ["# Pipeline digest", "",
         "Written by `digest.py` after each Monday shortlist run, from the git history of",
         "`data/base-health.md` and `data/leads-shortlist.md`. No API calls, so every",
         "number here is something one of those reports recorded at the time.", "",
         f"**As of:** {d['as_of']} (latest nightly health report)", ""]
    for w in d["windows"]:
        label = {7: "Last week", 14: "Last 2 weeks", 28: "Last 4 weeks"}[w["days"]]
        n, s = w["nights"], w["shortlist"]
        L += [f"## {label} ({w['start']} → {w['end']})", ""]

        missed = ", ".join(n["missed"]) or "none"
        status = ", ".join(f"{k} {v}" for k, v in sorted(n["status"].items()))
        L += [f"**Nightly runs:** {n['reported']} of {n['expected']} reported ({status}). "
              f"Missed: {missed}.", ""]
        if n["missed"]:
            L += ["A missed night means no health report was committed: the sync hung, "
                  "died before the checks, or the machine was off. Check `sync.log`.", ""]
        if w["errors"]:
            L += ["**Errors:**", ""] + [f"- {e}" for e in w["errors"]] + [""]

        L += [f"**Base** (compared with {w['compared_from']}):", "",
              "| table | rows |", "|---|---|"]
        for t in TABLES:
            r = w["rows"][t]
            L.append(f"| {t} | {_count(r['from'], r['to'])} |")
        a = w["stale_pct"]["Awards"]; o = w["stale_pct"]["Orgs"]
        ae = w["activity_empty_pct"]
        L += ["", f"Stale awards {_rate(a['from'], a['to'])}; stale orgs "
              f"{_rate(o['from'], o['to'])}; empty `activityType` "
              f"{_rate(ae['from'], ae['to'])}.", ""]

        runs = ", ".join(f"{r['date']} +{r['added']}/-{r['removed']}" for r in s["runs"]) or "none"
        L += [f"**Shortlist:** {s['total_from'] if s['total_from'] is not None else '?'} → "
              f"{s['total_to']} Orgs. Runs: {runs}.", ""]
        if s["new_count"]:
            states = ", ".join(f"{k or '?'} {v}" for k, v in list(s["new_by_state"].items())[:8])
            L += [f"{s['new_count']} new; by state: {states}.", "",
                  "| top new | state | score |", "|---|---|---|"]
            L += [f"| {r['name']} | {r['state']} | {r['score']:g} |" for r in s["top_new"]]
            L.append("")
        if s["dropped"]:
            shown = s["dropped"][:15]
            more = f" … and {len(s['dropped']) - 15} more" if len(s["dropped"]) > 15 else ""
            L += [f"{len(s['dropped'])} dropped: " + "; ".join(shown) + more + ".", ""]

        if w["notable_commits"]:
            L += ["**Changes** (excluding nightly and weekly automation):", ""]
            L += [f"- {c['date']} `{c['sha']}` {c['subject']}" for c in w["notable_commits"]]
            L.append("")

    latest = d["windows"][0]["latest_warns"]
    if latest:
        L += ["## Current warnings", ""] + [f"- {x}" for x in latest] + [""]
    return "\n".join(L)


def export_tables(out_dir: str) -> None:
    """Row tables behind the published digest page (one JSON array of objects each).

    The page computes its 1 / 2 / 4-week windows from these itself, so they hold the
    full history rather than pre-cut windows. Missed nights are rows with status
    MISSED, so a gap is a visible fact on the page, not just a hole in a line.
    """
    os.makedirs(out_dir, exist_ok=True)
    health = health_by_day()
    runs = shortlist_runs()

    nightly, day, last = [], min(health), max(health)
    while day <= last:
        h = health.get(day)
        nightly.append({
            "day": day.isoformat(),
            "status": h["status"] if h else "MISSED",
            **{t.lower(): (h["rows"].get(t) if h else None) for t in TABLES},
            "stale_awards_pct": h["stale"].get("Awards") if h else None,
            "stale_orgs_pct": h["stale"].get("Orgs") if h else None,
            "activity_empty_pct": h["activity_empty_pct"] if h else None,
            "warnings": len(h["warns"]) if h else None,
            "errors": len(h["errors"]) if h else None,
        })
        day += dt.timedelta(days=1)

    run_rows, new_rows, prev = [], [], None
    for r in runs:
        rows = parse_shortlist(git("show", f"{r['sha']}:{SHORTLIST}"))
        run_rows.append({"day": r["date"].isoformat(), "added": r["added"],
                         "removed": r["removed"], "total": len(rows)})
        if prev is not None:
            for name, row in rows.items():
                if name not in prev:
                    new_rows.append({"week": r["date"].isoformat(), "name": name,
                                     "state": row["state"], "score": row["score"]})
        prev = rows

    changes = [{"day": c[1], "sha": c[0], "subject": c[2]}
               for c in (line.split(" ", 2) for line in git(
                   "log", MAIN_REF, f"--since={(last - dt.timedelta(days=56)).isoformat()}",
                   "--format=%h %cs %s").splitlines())
               if not AUTOMATED.match(c[2])]

    for name, rows in (("nightly", nightly), ("shortlist_runs", run_rows),
                       ("shortlist_new", new_rows), ("changes", changes)):
        with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False)
        print(f"✓ {name}.json ({len(rows)} rows)")


def main() -> None:
    if "--dashboard" in sys.argv:
        export_tables(sys.argv[sys.argv.index("--dashboard") + 1])
        return
    d = build()
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(render(d))
    print(f"✓ {os.path.relpath(OUT_MD, HERE)} (as of {d['as_of']})")
    if "--json" in sys.argv:
        with open(OUT_JSON, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=2, ensure_ascii=False)
        print(f"✓ {os.path.relpath(OUT_JSON, HERE)}")


if __name__ == "__main__":
    main()
