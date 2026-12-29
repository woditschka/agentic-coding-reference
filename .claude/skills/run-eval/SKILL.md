---
name: run-eval
description: >-
  Run an eval sweep of the harness and report it while it runs. Sizes the
  sweep from the recorded trend and asks before starting. Runs the cells one
  at a time through evals/run_eval.py and keeps a watch armed. Reports each
  cell beside the recorded range for its task, and reads each ledger for what
  the result alone does not show. Closes with one table for the sweep, what
  it did and did not exercise, and where the result lives. Running and
  reporting only: a dev arm stays local, and recording a tagged sweep is a
  separate step. Also runs one tagged version on every tool for the tools
  page. Use when the user asks to run an eval, a sweep, a dev arm, an
  acceptance arm, or a comparison of the tools. Root-only (Claude Code).
compatibility: claude-code
metadata:
  version: "1.0"
  author: team
---

# run-eval

A sweep runs for hours, and its operator does something else meanwhile; one three-rep sweep of five tasks ran 3.1 hours and cost $64. This skill makes one sweep predictable before it starts and readable while it runs. Method, tiers and the quality bar are [`evals/README.md`](../../../evals/README.md)'s; nothing here restates them.

**Usage:** `/run-eval [--version <tag>|dev] [--reps N] [--task <id>]`, or `/run-eval --compare <tag> [--reps N]` for the tools side by side

## Before the start

1. **Size it from the record.** Count the cells: tasks times reps. One rep-set costs the latest tagged row's Agent spend plus Grading spend in `evals/results/TREND.md`. Its duration is the sum of that row's per-task wall medians. Multiply by the reps, and add the row's Judge spend for a sweep that runs the judge. Never estimate a set's cost from memory.
2. **Say what the sweep is for.** A dev arm reads a candidate beside a recorded row; an acceptance arm answers an ADR; a tagged sweep adds a trend row. Name the readings that decide it. An acceptance sweep is sized and read under [`evals/README.md` § Accepting a sweep](../../../evals/README.md#accepting-a-sweep): three reps per task, accepted on the total. A version comparison that decides a release runs both arms in one call, as the README's § Usage requires. A tagged sweep runs with `--judge`. The pass bar cannot see a quality regression that keeps the pass rate, and the judge's facets are the one quality reading the pipeline under test does not author.
3. **Ask once.** State cells, cost, duration and purpose, and wait for the user's go. A sweep the user ordered with its rep count needs no second ask.
4. **Check the tree.** `git status --short` and the commit under test. A dev label carries `-dirty` for any uncommitted or untracked file outside `evals/results/`; say which it is. The runner builds the plugins from the working tree's `harness/` itself.

## The run

5. **One sweep, one cell at a time.** Never start a second sweep or a probe beside it: the bench measures wall time, and a parallel run moves it. The runners hold one lock, so a second run waits for the first; a session of a dev launcher outside the bench is not held back and still moves the wall time.
6. **Start it in the background with its own log.**
   ```bash
   python3 evals/run_eval.py --version <v> --reps <n> [--task <id>] [--judge] --exec claude-dev --keep-workdir > <log> 2>&1
   ```
7. **Arm a watch before the first cell,** on the log, for cell starts, cell results, errors and the exit. Match failures as well as results. A watch expires; re-arm it each time and read the log for anything it missed.
8. **Do not edit the repository while a dev arm runs.** The harness is copied once, before the first cell, so a later harness edit is not measured. Oracles and the rubric are read from the repository per cell, so an edit under `evals/` changes later cells.

## The reports

9. **Per cell,** post one compact update: result, oracle, dispatches, reviews sent back, time, and cost beside the recorded range for that task.
   ```bash
   python3 evals/progress.py <label> --reps <n> --log <log> [--base <version>] [--task <id>]
   ```
   The report's cost is whole-run spend, agent and grading together, on the bench's own bar. A run that did not finish its pipeline does not clear that bar, whatever its oracle says. Post a batch every few cells when the user asked for few interruptions.
10. **Read the ledger, not only the result.** The report's last column names an agent start no decision named, an override, a halt, and a round that ran its owners in order. Open the run folder's `handoff.jsonl` for any cell that costs more than its range, and say what the extra rounds were.
11. **Answer "is it stuck?" from the log.** The report appends the running cell's milestones when given `--log`.
12. **A cost above the range is a finding to explain, not to explain away.** Compare like with like: the same task, the recorded reps. The escalation rule in `evals/README.md` decides whether more reps are owed.

## The close

13. **One table for the whole sweep:** per task the reps, the mean, the recorded mean, and the change; the rep-set total against the record, both as whole-run spend.
14. **State what the sweep exercised and what it did not.** A change that no cell reached is not verified by the sweep. A tagged row with no judge scores is incomplete: `python3 evals/run_eval.py --judge-runs --version <v>` grades its recorded runs from their committed patches, with no agent run.
15. **Say where the result lives.** A dev arm's folders and `TREND-dev.md` stay local and uncommitted; an ADR's Result paragraph is their record. A tagged sweep leaves run folders and regenerated trend views in the tree, to be recorded as their own commit. A tagged folder with a manifest, no `result.json`, and nothing tracked by git is a running or crashed cell. `python3 evals/summarize.py --check` notes it and passes; a tracked folder without `result.json` fails.

## A comparison of the tools

`/run-eval --compare <tag> [--reps N]` runs one tagged version on Claude Code, Codex CLI and Mistral Vibe. The steps above hold, with these in their place:

1. **Size it with the command.** `python3 evals/compare_tools.py --version <tag> --plan` prints the missing runs per tool with their cost and time. Show the plan and ask once. The v0.6.5 comparison cost about $248 and took about 20 hours.
2. **Start it after the yes,** in the background with its own log, outside the sandbox:
   ```bash
   python3 evals/compare_tools.py --version <tag> --reps <n> --yes > <log> 2>&1
   ```
   To pause, send the command one interrupt (`kill -INT <pid>`): it stops after the run in progress, and the same command continues. A second interrupt ends that run. A run that broke, as on a lost login, stops the command. It starts again only once the folder is removed, or with `--keep-broken`. Say what broke, and let the owner choose.
3. **Report each run as it ends.** `progress.py` reads Claude Code folders alone. For the other two tools, read the run folder's `result.json` and give the same facts.
4. **Never repeat a run because it missed the bar.** An extra run on one tool tilts the comparison. The owner may order one, and the page then states it.
5. **Draft the overview texts from the counts.** `python3 evals/overview_facts.py <tag>` prints them. State what each tool did, in the same order for every tool, with no rank, label or verdict. Write a note for each run that missed the bar, from its folder.
6. **The owner approves the texts before they are recorded** as `[[tool_note]]` entries in `evals/results/notes.toml`. Then run `python3 evals/summarize.py` and `python3 evals/overview_facts.py <tag> --check`, and show the rendered page.

## What it does NOT do

- **Does not record a tagged sweep.** The notes, the figure and the commit are a separate step. A comparison adds its overview texts, and its commit waits for the owner too.
- **Does not define the judge.** The rubric, its blindness and its pin are the README's; the skill only passes the flag.
- **Does not touch the fixture repository.**
- **Does not start a sweep without the user's word on its cost.**
