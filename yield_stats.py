"""Does rework buy acceptance? Rework and yield statistics for a benchmark task pipeline.

Reads one row per task and prints a Markdown report:
  - averages of rounds, commits, hours and reward, by outcome group
  - the distribution of hardening rounds, with acceptance and mean reward per round count
  - the same by task type, sorted by acceptance rate
  - headline checks: share of tasks with no hardening, whether heavily reworked tasks were ever
    accepted, whether the accepted set sits inside the target reward band and under the mean bar

Input CSV columns (header required):
  task_id    any id
  task_type  your own grouping, e.g. port, science, speed, size, optimisation, game
  rounds     hardening rounds recorded for the task (integer, 0 if none)
  commits    commits that changed the task across all branches (blank if unknown)
  hours      authoring hours (blank if unknown)
  status     accepted | pending | rejected
  reward     benchmark reward of the accepted version (blank unless accepted)

Usage:
  python3 yield_stats.py tasks.csv [--band 0.05 0.70] [--bar 0.50] [--out report.md]
"""
import argparse
import csv
import sys
from collections import defaultdict

GROUPS = [("All tasks", lambda r: True),
          ("Accepted", lambda r: r["status"] == "accepted"),
          ("Not accepted yet", lambda r: r["status"] == "pending"),
          ("Rejected", lambda r: r["status"] == "rejected")]


def fnum(v):
    v = (v or "").strip()
    return float(v) if v not in ("", "-") else None


def load(path):
    rows = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            rows.append({
                "task_id": r["task_id"], "task_type": r["task_type"].strip(),
                "rounds": int(float(r["rounds"] or 0)), "commits": fnum(r.get("commits")),
                "hours": fnum(r.get("hours")), "status": r["status"].strip().lower(),
                "reward": fnum(r.get("reward")),
            })
    bad = [r["task_id"] for r in rows if r["status"] not in ("accepted", "pending", "rejected")]
    if bad:
        sys.exit(f"unknown status for: {', '.join(bad)}")
    return rows


def mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def fmt(v, nd=2):
    return "–" if v is None else f"{v:.{nd}f}"


def pct(a, b):
    return "–" if not b else f"{100 * a / b:.0f}%"


def table(headers, rows, align):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(align) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def report(rows, band, bar):
    acc = [r for r in rows if r["status"] == "accepted"]
    L = [f"# Rework and yield report ({len(rows)} tasks)", ""]

    L += ["## Averages by outcome", ""]
    L.append(table(["Group", "Tasks", "Avg rounds", "Avg commits", "Avg hours", "Avg reward"],
                   [[name, len(g), fmt(mean(r["rounds"] for r in g)), fmt(mean(r["commits"] for r in g), 1),
                     fmt(mean(r["hours"] for r in g), 1),
                     fmt(mean(r["reward"] for r in g if r["status"] == "accepted"))]
                    for name, f in GROUPS for g in [[r for r in rows if f(r)]] if g],
                   ["---", "--:", "--:", "--:", "--:", "--:"]))

    L += ["", "## Hardening rounds per task", ""]
    by_rounds = defaultdict(list)
    for r in rows:
        by_rounds[r["rounds"]].append(r)
    L.append(table(["Rounds", "Tasks", "Accepted", "Acceptance", "Avg reward (accepted)"],
                   [[k, len(g), sum(r["status"] == "accepted" for r in g),
                     pct(sum(r["status"] == "accepted" for r in g), len(g)),
                     fmt(mean(r["reward"] for r in g if r["status"] == "accepted"))]
                    for k, g in sorted(by_rounds.items())],
                   ["--:", "--:", "--:", "--:", "--:"]))

    L += ["", "## By task type", ""]
    by_type = defaultdict(list)
    for r in rows:
        by_type[r["task_type"]].append(r)
    type_rows = []
    for t, g in by_type.items():
        n_acc = sum(r["status"] == "accepted" for r in g)
        type_rows.append((n_acc / len(g), [t, len(g), n_acc, pct(n_acc, len(g)), fmt(mean(r["rounds"] for r in g)),
                                           fmt(mean(r["commits"] for r in g), 1), fmt(mean(r["hours"] for r in g), 1),
                                           fmt(mean(r["reward"] for r in g if r["status"] == "accepted"))]))
    L.append(table(["Type", "Tasks", "Accepted", "Acceptance", "Avg rounds", "Avg commits", "Avg hours",
                    "Avg reward (accepted)"],
                   [r for _, r in sorted(type_rows, key=lambda x: x[0])],
                   ["---", "--:", "--:", "--:", "--:", "--:", "--:", "--:"]))

    # Headline checks
    pend = [r for r in rows if r["status"] == "pending"]
    no_hard = [r for r in rows if r["rounds"] == 0]
    max_r = max(by_rounds)
    top = by_rounds[max_r]
    in_band = [r for r in acc if r["reward"] is not None and band[0] <= r["reward"] <= band[1]]
    acc_mean = mean(r["reward"] for r in acc)
    L += ["", "## Headline checks", ""]
    L.append(f"- {len(no_hard)} of {len(rows)} tasks ({pct(len(no_hard), len(rows))}) never had a hardening round; "
             f"{sum(r['status'] == 'accepted' for r in no_hard)} of the {len(acc)} accepted tasks are among them.")
    L.append(f"- Rework vs outcome: accepted tasks averaged {fmt(mean(r['rounds'] for r in acc))} rounds and "
             f"{fmt(mean(r['commits'] for r in acc), 1)} commits; tasks still waiting averaged "
             f"{fmt(mean(r['rounds'] for r in pend))} rounds and {fmt(mean(r['commits'] for r in pend), 1)} commits.")
    L.append(f"- Tasks with the most rounds ({max_r}): {len(top)}, of which "
             f"{sum(r['status'] == 'accepted' for r in top)} accepted.")
    if type_rows:
        lo, hi = min(type_rows, key=lambda x: x[0]), max(type_rows, key=lambda x: x[0])
        L.append(f"- Acceptance by type ranges from {hi[1][3]} ({hi[1][0]}) down to {lo[1][3]} ({lo[1][0]}).")
    L.append(f"- Accepted set: mean reward {fmt(acc_mean)} (bar {bar:.2f}: "
             f"{'met' if acc_mean is not None and acc_mean <= bar else 'not met'}); "
             f"{len(in_band)} of {len(acc)} inside the {band[0]:.2f}–{band[1]:.2f} band.")
    miss_c = sum(r["commits"] is None for r in rows)
    miss_h = sum(r["hours"] is None for r in rows)
    if miss_c or miss_h:
        L.append(f"- Missing values (skipped in averages): commits for {miss_c} task(s), hours for {miss_h}.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--band", nargs=2, type=float, default=[0.05, 0.70], metavar=("LOW", "HIGH"))
    ap.add_argument("--bar", type=float, default=0.50, help="the accepted set's mean reward must be at or below this")
    ap.add_argument("--out")
    a = ap.parse_args()
    text = report(load(a.csv), a.band, a.bar)
    if a.out:
        open(a.out, "w").write(text)
        print(f"report -> {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
