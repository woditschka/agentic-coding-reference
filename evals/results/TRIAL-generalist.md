# Trial: Generalist beside the Team

Each version below is shown in up to two shapes: the team of specialist agents, and one generalist with one reviewer. Both get the same task texts, the same fixture and the same held-out tests. The page records and gives no verdict. The trial's question and its end date are in its [ADR](../../docs/adr/2026-12-30-a-trial-measures-one-generalist-against-the-team.md).

Time and cost cover the whole run. The team's include its change grader, a step the generalist does not have. Each version's report states both without it, as [`TREND.md`](TREND.md) does.

Every figure is derived from a run folder. [`COSTS.md`](COSTS.md) adds up what the runs used. How to read a version, its tables and its folds is stated in [`TOOLS.md`](TOOLS.md#reading-a-version); a side stands here where a tool stands there. Only team runs on the same tool, root model, version, fixture commit and task as a trial run are shown. Team runs from another invocation are among them; each run's folder carries its date. Each version sets every model and shape against one stated rule. That reads these runs and gives no verdict on which shape to use: the choice stays the owner's.

## Over the versions

Each version links to its full report: every task, what each side built, and the diffs.

| Version | Tool | Shape | Root model | Passed | Score | Cost | Time |
|---|---|---|---|---|---|---|---|
| [v0.8.2](trials/generalist-v0.8.2.md) | Claude Code | Team | `claude-opus-5-6` | 15/15 | 4.0 | $8.67 | 24 min |
| [v0.8.2](trials/generalist-v0.8.2.md) | Claude Code | Generalist | `claude-opus-5-6` | 15/15 | 4.0 | $4.88 | 16 min |
| [v0.8.2](trials/generalist-v0.8.2.md) | Codex CLI | Team | `gpt-6.3-astra` | 15/15 | 3.8 | $8.52 | 20 min |
| [v0.8.2](trials/generalist-v0.8.2.md) | Codex CLI | Generalist | `gpt-6.3-astra` | 15/15 | 3.8 | $6.09 | 13 min |
| [v0.8.2](trials/generalist-v0.8.2.md) | Mistral Vibe | Team | `mistral-5-flash` | 14/15 | 3.4 | $1.36 | 51 min |
| [v0.8.2](trials/generalist-v0.8.2.md) | Mistral Vibe | Generalist | `mistral-5-flash` | 14/15 | 3.5 | $1.04 | 40 min |

| Version | Against the team | Score | Cost | Time |
|---|---|---|---|---|
| v0.8.2 | Claude Code, `claude-opus-5-6` | **0.0**<br>−0.1 to +0.2 | **−44%**<br>−53% to −35% | **−31%**<br>−49% to −13% |
| v0.8.2 | Codex CLI, `gpt-6.3-astra` | **0.0**<br>−0.2 to +0.2 | **−28%**<br>−35% to −22% | **−36%**<br>−42% to −29% |
| v0.8.2 | Mistral Vibe, `mistral-5-flash` | **+0.2**<br>0.0 to +0.4 | **−24%**<br>−37% to −10% | **−21%**<br>−36% to −7% |

- **Against the team:** in each version over the building tasks both shapes have run there, with the 95 percent range under it. Two versions moved apart only where their ranges do.
- **Score, Cost, Time:** averages over the feature and bugfix tasks every version has run, 4 on record, each task counting once. A tool that has not run every one in a version has no average there yet.
- **Passed:** of all runs, the refusal task's included.
- **What changed:** between two versions the harness changed, and so did the tools, for some the root model and the base commit of the fixture. A difference is not the harness's alone.
- **Chance:** two rounds of the same version differ too. Three runs per task show a large move, not a small one.

## Models and shapes on v0.8.2

### Every setup overall

![Quality, cost and time of every model and shape](trials/generalist-v0.8.2-overall.svg)

- **Sweet spot:** Generalist on Claude Code, `claude-opus-5-6`, is the cheapest that holds on every task: $4.88 per run, score 4.0. None that holds scores higher.
- **Holds:** at least 2 runs, every one passed, and no criterion of the judge averages below 3.

### Quality, cost and time, task by task

![Quality, cost and time of each shape per task and model](trials/generalist-v0.8.2-shapes.svg)

The full report of this version: [`trials/generalist-v0.8.2.md`](trials/generalist-v0.8.2.md). It adds the aspects of quality, the defects the judge still finds, every task, and links to the diffs per tool.

### What this does not show

- **One task alone:** its percentage is a hint. All three runs of one shape below all three of the other happens by chance in one of ten cases.
- **Other work:** the tasks are small to medium changes in one Java project. Large or unclear work is not measured.
- **Unseen tasks:** both shapes were developed while the bench used these tasks.
- **The judge:** one Claude model scores every change. It is not told who made it, which does not rule out a taste for its own style. No person has checked its scores. Two readings of one change can differ by a point.
- **Equal quality:** a score without a visible difference can still hide a small one.
- **Which model is better:** the harness is built for Claude Code first, so a difference between models is also one of fit.
- **More runs:** they give a setup more chances to fall short.
- **Exact times:** the runs share one computer with other work, so a run's time can move by some minutes.
