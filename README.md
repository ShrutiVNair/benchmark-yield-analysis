# Effort is not yield: what predicts task acceptance in a benchmark pipeline

A study of 63 tasks in a frontier coding-benchmark pipeline. The question was whether rework (hardening rounds, commits, hours) predicts whether a task gets accepted. It does not. Task type predicts acceptance much better than effort does.

This repository has the write-up and a small script that computes the same statistics from a documented CSV schema, with a synthetic CSV to run it on. The real tracker data, the task names and the per-author figures stay private.

## Context

At Deccan AI I ran delivery for FrontierSWE, a benchmark of long-horizon coding tasks. To be accepted, a task has to score inside a target reward band on the benchmark model: hard enough that the model usually fails, but not so hard that it scores nothing. When a task scores too high, it goes back to its author for "hardening" (a rework round), then gets benchmarked again.

## Problem

Hardening is expensive. Each round costs author hours and a benchmark run. By mid-December the pipeline had 63 tasks across six task types. Some tasks had gone through three rounds and still were not accepted. Before planning the next batch, I needed to know where author time actually turned into accepted tasks.

## What I did and my role

**Role:** I did the analysis myself, with Claude Code. The framing, the task-type grouping and the conclusions are mine. I then used the result to propose process changes for the next batches.

1. Defined how to count rework:
   - **rounds**: hardening rounds recorded in the tracker;
   - **commits**: commits that changed the task, across all branches, which also catches small in-place fixes;
   - **hours**: authoring hours from the tracker;
   - **accepted**: the tasks on the accepted branch, with their benchmark reward.
2. Grouped the tasks by type: port, science/simulation, speed, size, optimisation, game/agent.
3. Compared rework across outcome groups, round counts and task types. Then I checked the accepted set against the benchmark's own bars.
4. Wrote down the caveats: the tracker status had drifted from the branch, some commit counts were missing, and the type grouping was my own.
5. Turned the result into two process recommendations for the next batches.

## Architecture

```mermaid
flowchart LR
    S[Task tracker<br/>rounds, hours, status] --> J[Join on task]
    G[Git history, all branches<br/>commits per task] --> J
    B[Accepted branch<br/>benchmark reward] --> J
    J --> Y[yield_stats.py]
    Y --> O[By outcome]
    Y --> R[By round count]
    Y --> T[By task type]
    Y --> H[Headline checks:<br/>band, mean bar,<br/>max-round tasks]
    O & R & T & H --> D[Process changes]
```

## Stack

Python (standard library only), CSV, Markdown reporting. The original analysis was done interactively with Claude Code against the private tracker and repository. `yield_stats.py` is a clean rebuild of that computation on a documented schema. It is not the original session's code.

## Results

All figures are aggregates over the 63 tasks, as of 18 Dec 2026.

**Most tasks got little rework.**
- A task averaged 0.73 hardening rounds, about 6.7 commits and about 14.9 hours.
- 33 of 63 tasks (52%) never had a hardening round.

**More rework did not lead to acceptance.**
- Tasks still waiting had more rework (0.90 rounds, 8.8 commits) than accepted tasks (0.66 rounds, 5.3 commits).
- None of the tasks that went through three rounds was accepted.
- Nearly half of the 29 accepted tasks (13) passed with no hardening round at all.
- When rework did work, it worked within one or two rounds.

**Task type predicts the outcome better than effort does.**

| Type | Acceptance | Avg hardening rounds |
|---|--:|--:|
| Size | 83% | 0.33 |
| Game / agent | 80% | 0.40 |
| Speed | 50% | 0.50 |
| Optimisation | 50% | 0.00 |
| Science / simulation | 44% | 0.64 |
| Port | 24% | 1.35 |

- Ports had the most rework and the lowest acceptance.
- Ports of well-known libraries with public test suites stayed near the top of the reward range through every round.
- Science and simulation tasks were the largest group among the accepted tasks. They passed without much hardening, but took the most authoring time.

**Hardening moves a task down the band but does not push it out.** Accepted tasks with no rework averaged a reward of 0.47. With one round they averaged 0.39, and with two rounds 0.34.

**The accepted set met the benchmark's bar.** The mean reward was 0.42, under the 0.50 bar, and all 29 accepted tasks were inside the 0.05–0.70 band.

**Recommendations that came out of it:**
1. **Stop at two rounds.** Tasks whose score had not moved after two rounds had never been accepted.
2. **Move authoring time** away from ports of popular libraries and toward size, game and science tasks.

## What I learned

- **Count rework two ways.** The tracker's round count understated rework, because fixes made in place on the same branch did not show up as rounds. Commit counts caught them. Each measure missed something the other caught.
- **Check the tracker against the source of truth.** Several tasks were marked "Accepted" in the tracker but were not on the accepted branch, and the reverse also happened. I used the branch as the source of truth.
- **"Try harder" is the wrong lever when the task type is the problem.** A port of a famous library can be recalled by the model, and no amount of hardening changes that. Picking task types well gave more accepted tasks than more rework did.
- **Per-author numbers need context.** An author with a hard task mix will show more rework and fewer acceptances. Read per-author numbers next to task type, or not at all. That table is not published here.

## Repo layout

```
yield_stats.py              computes the report from a CSV (schema in the docstring)
sample/synthetic_tasks.csv  40 invented tasks (synthetic)
sample/example_report.md    the script's output for the synthetic file
docs/counting-rework.md     definitions, joins and caveats
```

## How to run

```bash
python3 yield_stats.py sample/synthetic_tasks.csv
python3 yield_stats.py your_tasks.csv --band 0.05 0.70 --bar 0.50 --out report.md
```

CSV columns: `task_id, task_type, rounds, commits, hours, status (accepted|pending|rejected), reward`. Leave `commits`, `hours` or `reward` blank when they are unknown.

---

By [Shruti Vinod Nair](https://github.com/ShrutiVNair) · Portfolio: [shrutivnair.vercel.app](https://shrutivnair.vercel.app) · [LinkedIn](https://www.linkedin.com/in/shrutivnair/)
