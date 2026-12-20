# Counting rework: definitions, joins and caveats

## Definitions

| Measure | Source | What it catches | What it misses |
|---|---|---|---|
| Hardening rounds | Tracker: how many "hardened / round N" link columns are filled (0–3) | Formal rework cycles with a new benchmark run | Fixes made in place on the same branch |
| Commits | Git history across all branches, counting commits that touch the task's folder | Every change, including small fixes and fixes that came out of automated review | Tasks that are not tracked in the benchmark repository (left blank) |
| Hours | Tracker: hours-spent column | Author time as reported | Reviewer and benchmark time |
| Accepted | Membership of the accepted-tasks branch, with the benchmark reward of that version | The real delivered set | Nothing, as long as the branch is kept current |

## Joins

1. Start from the tracker: one row per task, with type, rounds, hours and status.
2. Add commit counts from git, matched on the task's folder name. Some tracker names differ from folder names, so keep an explicit alias map. Do not rely on fuzzy matching.
3. Take acceptance and reward from the accepted branch. Do not use the tracker's status column for this.

## Outcome groups

- **Accepted:** on the accepted branch.
- **Rejected:** marked rejected in the tracker.
- **Not accepted yet:** everything else, including tasks that are still benchmarking or in rework.

## Caveats to publish with the numbers

- The round count understates rework, so report commits next to it.
- The tracker status drifts from the branch. List the mismatches, then use the branch as the source of truth.
- Commit counts can be missing for tasks outside benchmark tracking. Averages skip blanks, and the report says how many are missing.
- Task type is an analyst's grouping based on each task's name and description. State that it is a judgment, and keep the grouping rules short.
- Small groups move a lot with one task. Optimisation and game/agent had only four or five tasks each.

## Using the result

A finding is only useful if it changes a decision. The two rules this study recommended:

1. A task that has not moved after two hardening rounds is dropped or redesigned. It does not get a third round.
2. Authoring time is planned by task type, weighted toward the types that turn into accepted tasks.
