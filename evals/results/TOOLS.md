# Harness Runs by Tool

The page shows a harness version run on several tools: the same task texts, the same fixture, the same held-out tests. Each tool brings its own models, so a row describes a tool and model pair. The page describes each tool and ranks none. Version-to-version comparison on Claude Code is in [`TREND.md`](TREND.md). Method: [README](../README.md).

Every figure is derived from a run folder: its manifest, result, ledger and patch. Claude Code runs install the harness as a plugin. The other tools get the same version as files in the project, and the bench's routing sentences in front of the task. Cost is tokens at each provider's API list prices; [`COSTS.md`](COSTS.md) adds it up over every run.

The harness is developed on Claude Code. The project is not affiliated with any of the vendors; see its [Disclaimer](../../README.md#disclaimer).

## Over the versions

![Score, cost and time of every tool over the versions](tools/trend.svg)

Each version links to its full report: every task, what each tool built, and the diffs.

| Version | Tool | Root model | Passed | Score | Cost | Time |
|---|---|---|---|---|---|---|
| [v0.8.2](tools/v0.8.2.md) | Claude Code | `claude-opus-5-6` | 15/15 | 4.0 | $8.67 | 24 min |
| [v0.8.2](tools/v0.8.2.md) | Codex CLI | `gpt-6.3-astra` | 15/15 | 3.8 | $8.52 | 20 min |
| [v0.8.2](tools/v0.8.2.md) | Mistral Vibe | `mistral-5-flash` | 14/15 | 3.4 | $1.36 | 51 min |
| [v0.7.1](tools/v0.7.1.md) | Claude Code | `claude-opus-5-5` | 15/15 | 3.8 | $5.70 | 17 min |
| [v0.7.1](tools/v0.7.1.md) | Codex CLI | `gpt-6.3-astra` | 15/15 | 4.0 | $5.63 | 13 min |
| [v0.7.1](tools/v0.7.1.md) | Mistral Vibe | `mistral-5-flash` | 15/15 | 3.1 | $1.24 | 58 min |
| [v0.6.5](tools/v0.6.5.md) | Claude Code | `claude-opus-5-5` | 15/16 | 3.7 | $5.57 | 17 min |
| [v0.6.5](tools/v0.6.5.md) | Codex CLI | `gpt-6.3-astra` | 15/15 | 3.9 | $9.00 | 20 min |
| [v0.6.5](tools/v0.6.5.md) | Mistral Vibe | `mistral-large-4-0` | 13/15 | 3.0 | $3.50 | 59 min |

- **Score, Cost, Time:** averages over the feature and bugfix tasks every version has run, 4 on record, each task counting once. A tool that has not run every one in a version has no average there yet.
- **Passed:** of all runs, the refusal task's included.
- **What changed:** between two versions the harness changed, and so did the tools, for some the root model and the base commit of the fixture. A difference is not the harness's alone.
- **Chance:** two rounds of the same version differ too. Three runs per task show a large move, not a small one.

## v0.8.2

- **Claude Code:** `2.1.358`, root model `claude-opus-5-6`, 15 runs, time limit 120 minutes per run
- **Codex CLI:** `codex-cli 0.180.0`, root model `gpt-6.3-astra`, 15 runs, time limit 120 minutes per run
- **Mistral Vibe:** `vibe 3.2.9`, root model `mistral-5-flash`, 15 runs, time limit 120 minutes per run

### At a glance

What it takes each tool to build a feature, and whether it builds the project's way: its architecture, its test rules, its docs.

| Tool | Models | Time | Cost | In short |
|---|---|---|---|---|
| Claude Code | `claude-opus-5-6`<br>`claude-sonnet-5-6` | 24 min<br>(13–37) | $8.67<br>(4.24–12.16) | The harness is developed on it. |
| Codex CLI | `gpt-6.3-astra`<br>`gpt-6.2-sol` | 20 min<br>(11–29) | $8.52<br>(3.73–12.71) |  |
| Mistral Vibe | `mistral-5-flash` | 51 min<br>(16–85) | $1.36<br>(0.39–2.85) |  |

- **Passed** the held-out test and the suite, with the reviews finished: Claude Code 12 of 12, Codex CLI 12 of 12, Mistral Vibe 11 of 12.
- **Time:** average of the task averages, with the shortest and longest run in brackets.
- **Cost:** average of the task averages at list prices, with the cheapest and dearest run in brackets.
- **Runs:** feature and bugfix runs on the 4 tasks every tool has run; the refusal task is left out.
- **Reach:** 3 runs per task and tool, on 4 small tasks in one Java project. Small differences can be chance, and other projects may show a different picture.
- **In short:** no note is recorded for this version.

### Quality, cost and time, task by task

![Score, cost and time of every tool on each task](tools/v0.8.2-tasks.svg)

The full report of this version: [`tools/v0.8.2.md`](tools/v0.8.2.md).

## Reading a version

Each version has a page of its own. It names each tool's version and root model, then opens with **At a glance**, one row per tool. The judge's scores follow where one judge scored every tool, then each task. The version closes with the tests held against the project's testing principles. Where one judge scored every tool, the page also draws its figures: each bar an average, each dot one run.

A task's table gives one row per tool. **Outcome** is the router's last answer in each run. **Clear** counts runs that passed the held-out test and the suite and finished their reviews; for the refusal task, runs that refused with no source file changed. A rep that did not clear is named with the part it missed. **Cost** and **Time** are means per run. `†` marks a cost that holds a run priced by the tool's own report alone. **Sent back**, **Findings** and **Tests** are means per run: reviews that requested changes or blocked, review findings, and test methods added. A dated note under the table explains a run that did not clear or that stands out.

A feature or bugfix task then shows **How each tool built it**, read from the first rep of each tool so no run is picked by hand. **Extra** lists existing production files that only this tool's first rep changed. The lines under the table name what every run shares and which reps touch other classes than the first. Folds with the diffs follow. The refusal task has no such part: a correct run there builds nothing.

The folds hold the detail per tool: files with their functions and mappings, the briefs and what they gained, then the code diff, the docs diff and the test names. Names are pattern-matched from the Java patch; a form the pattern misses leaves a cell empty.

**Judge** shows the blind judge's medians for design-fit · test-quality · maintainability · doc-fit · doc-writing. The column appears only where one judge model has scored every tool's runs of the task. The judge is a Claude model, a caveat for its reading of the other tools' runs.
