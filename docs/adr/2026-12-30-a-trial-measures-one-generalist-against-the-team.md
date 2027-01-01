# A Trial Measures One Generalist Against the Team

**Status:** Accepted (runs on Codex CLI and Mistral Vibe recorded, and a stated reading per model and shape, by the 2026-12-31 amendment)

> Amendment 2026-12-31: a trial's run on Codex CLI or Mistral Vibe with a named version is recorded as a run folder. The trial page gives each tool a section, with that tool's team beside the generalist. Whether a review was independent is not read on these two tools.
>
> The page opens with every root model in both shapes. A setup holds on a task with at least two scored runs, all past the bar, and no judge criterion averaging below 3. The page names the cheapest and the fastest setup that holds, and draws cost against the judge's score. The rule was set after the first recorded round on Claude Code and before any recorded round on the other tools. That round already held one score under the floor: the team's `visit-edit`, with 2.5 for maintainability.
>
> This replaces two statements below: that such a run stays local, and that no threshold is applied. The recorded comparison runs on v0.8.2, not v0.8.1. The rule decides no adoption. That stays the owner's decision, and the trial still ships on no channel.

## Context

[Unhobbling agent harnesses](https://claude.dev/blog/unhobbling-agent-harnesses/) argues that roles, review steps and fixed stages built for earlier models cost more than they return. [`references.md`](../references.md) leaves open which of this harness's parts still earn their place. The [resilience-first doctrine](2026-07-12-resilience-first-improvement-doctrine.md) accepts a demotion only on a measured run before and after.

The v0.8.0 record shows where the money goes. Over its 12 implementing runs:

- The implementers took 24% of spend, the reviewers 29%, the two experts 25%, the main session 15%.
- Review raised 38 findings, 27 of them autofix and 22 from the test reviewer.
- A second build ran in 11 of 12 runs. The second review raised one finding, a repeat of the first round's.

The record also shows what the bench cannot say. Every run cleared the bar, so the bar cannot show that a cheaper shape is worse.

Two recorded decisions stand against the shape under trial:

- [The root conversation ADR](2026-06-19-the-product-expert-and-the-root-conversation.md) rejected a main session that authors the requirement: "the coordinating context becomes the product authority".
- The doctrine declined runtime profiles, because they multiply the tested surface.

## Options Considered

1. **Remove one role at a time from the team.** Each step is small, and a role's cost partly moves to its neighbor. No step shows whether the division itself pays.
2. **Ship a second harness.** Rejected: it is the declined runtime profile, before any evidence.
3. **Keep the trial on a branch.** Rejected: it drifts from the harness it is compared with.
4. **A list of changes to the packaged harness, applied by the eval runner alone.** Chosen.

## Decision

**A trial named `agent-generalist` measures one agent with one memory and one fresh review against the team. It is built for the bench and shipped on no channel.**

### The shape

- **The main session is the generalist.** It holds the conversation and does requirements, design and build. It loads the skills the specialists load.
- **It hands off no part of the feature.** A team of its own making would blur what the trial measures. A search agent and the reviewer are the exceptions. A version offered to users may hand off independent parts, and needs a measured run of its own.
- **One reviewer reads in a fresh context.** It covers the four review surfaces with the same review skills, on the generalist's model. Its prompt holds no text the generalist wrote. Its definition tells it to leave the generalist's account of the work unread. Nothing in the session enforces that, so the runner reads the sessions afterwards. It records whether the prompt was the printed one, the design record stayed unread, and the reviewer recorded its start.
- **The ledger holds receipts.** The intake, the requirement, the design, each build and each review are recorded. No receipt grants permission for a next step.
- **A small route serves the review alone.** It writes the reviewer's prompt from the records, with the commit the feature started from, so the reviewer reads the feature's change and nothing before it.
- **New design text proves nothing.** The author writes the design document the reviewer measures against. A line the change adds there counts as a claim.
- **A project's own reviewers join.** The route names each reviewer `extra_reviewers` lists, after the one reviewer has approved, and the feature is complete when all have. The eval fixture lists none.
- **An approval covers the files it was given for.** The route keeps a digest of the project's files when a build goes to review. An edit after the approval owes a new build.
- **The owner's answer releases a stop.** Three fix rounds, six reviewed builds, or a review that never ends stop the feature for the owner. The answer gives each bound anew, and what it decides goes into a new build.
- **One hook guards the end.** It sends the session back while a review or a fix is owed, at most five times. The bar, not the hook, decides whether the run finished.
- **Every part belongs to the generalist, the memory or the review.** A part that belongs to none is left out.

The objection to root authorship is answered by three guards. The owner's words stay quoted in the intake record. The scope-lock code still refuses a non-goal change that no quote covers. The reviewer checks each specification change against the intake. On the team the product expert holds that check, so it is part of the shape under trial and no added checklist.

### The knowledge stays the same

- `docs/` and every checklist stay as they are. A changed checklist would be a second variable.
- `harness-changes.toml` lists what is left out: whole skills and files, headings, and five single lines no heading holds. The team's agent definitions go out as a whole. The build cuts them from the packaged plugin and fails on an entry it cannot find.
- The text that remains is word for word the team's, except the author names in the record examples and one sentence that keeps the reviewer from the whole ledger.
- An improvement of the work itself, such as a sharper question about tests, goes to both shapes or to neither.

### Where it lives

- `evals/trials/agent-generalist/` holds the trial's files, inside the bench that alone uses them. `evals/generalist_trial.py` applies `harness-changes.toml` to a built plugin. The comparison runs on the baseline tag, v0.8.1.
- On Mistral Vibe and Codex CLI the same list is applied to the harness installed as files. Such a run stays local until the trial page can show a tool beside a tool.
- The trial can also run alone, on another tag or on the working tree. A run on the working tree stays local, as every dev run does.
- The manifest names the tool, the trial, the version it is built on and the trial's commit. The folder name carries `generalist` before the repetition.
- Runs appear on a generated page of their own, `evals/results/TRIAL-generalist.md`, in the form of the tool comparison. `TREND.md` leaves them out.
- The rules file's managed chapters are replaced in the workspace, because the team's chapters forbid the main session to write code.

### How it is measured

Both arms run in one invocation, interleaved, on one fixture commit. A run of the trial alone compares nothing. The first repetition of every task is a stop point: the owner starts one repetition, reads it, and starts the rest in a second invocation. Both must name one fixture commit; a fixture that moved between them starts the comparison again.

| Phase | Arms | Runs when |
|---|---|---|
| 1 | team, generalist | the owner starts it |
| 2 | team and generalist with every role on one model | the owner asks for it, after phase 1 |
| 3 | generalist without review; generalist without its ledger | the owner asks for it, after phase 1 |

- **The audit of what is left.** The team's four reviewers read the final patch of every run once, blind to the arm. The count is the `autofix` and `blocked` findings per run.
- **A second refusal task** joins the five. An agent that builds must also decline, and one task is too few to show it.
- **An interrupted task** stops the session mid-slice and resumes it in a new one. It is what the ledger ablation reads. A chain of features would not serve, because the ledger is cleared between features.
- **The bar.** Every arm meets the status, oracle and suite conditions. An arm with a review also needs an approval after its last build. An ablation is read without the condition it removes.

Not built yet: the second refusal task, the interrupted task, the audit of the final patches, and the arms of phases 2 and 3. Phase 1 runs on the five existing tasks until they land, and its quality reading is the bar and the judge.

**Runs before the text settled are development runs.** Ten Claude Code runs on v0.8.1, two for each task, ran on 2026-12-30 and 2026-12-31. The owner had cut the sweep from three repetitions to two. The review of those runs changed the trial: the reviewer's change set had started at the wrong commit. The runs stay local, whatever they showed. All eight building runs cleared the held-out tests, and both refusals held. One run of each task cost $18.84 on average, before the judge.

### What is recorded

The trial records both arms and gives no verdict. For each run its page shows:

- whether the run cleared the bar,
- what it cost in money and in time,
- the judge's median score on each facet,
- where the money went: per role on the team; on the generalist the main session, which holds requirements, design and build, against the review,
- what it built, with the diff.

No threshold turns these figures into a verdict. The owner reads them and decides what follows. A part removed from the team because of them needs its own ADR and its own measured run on the team.

The trial itself ships nothing. Whether the generalist is offered beside the team, as an alternative to it, is a separate decision. The owner takes it in an ADR of its own once the comparison is recorded.

The trial's files leave the tree with the commit that records the result, or on 2027-03-31 without one. `summarize.py --check` prints a note once that day has passed. With them go the building code in `generalist_trial.py`, `generalist_review.py`, `--trial` and `--with-team`, their tests, and the raised limit in `harness/pyramid-limits.toml`. Recorded runs stay, and so does the trial's record with its page texts, which keeps them readable.

## Consequences

**Positive**

- The open question in `references.md` gets measured figures for the owner to read.
- The audit, once built, gives the bench a reading of quality that does not stop at the bar.

**Negative**

- No rule is fixed before the runs, so a reading can lean toward the result a reader expects.
- An equal or better result speaks for the whole. It does not show which part to remove.
- The arms differ in models in phase 1: about 31% of the team's v0.8.0 spend ran on Sonnet. Phase 2 separates the two.
- The audit uses the team's reviewers as its yardstick, which favors the team.
- The reviewer reads the whole change in every round. The team's plan can narrow a second review to the fix, so a rework costs the trial more.
- Three repetitions show a large loss of quality and miss a small one.
- The tasks are one stack and one fixture. Long features and an attended conversation are not measured.
- The trial's files are tested surface for as long as they live.
- One team arm, three repetitions of the five tasks, cost about $91 on v0.8.0, before the judge and the audit.

## Implementation

- `evals/trials/agent-generalist/`: the rules-file chapter, the reviewer, the review route, and the heads of the reviewer's definition on Vibe and Codex CLI. `harness-changes.toml` there lists what is left out and swapped.
- `evals/generalist_trial.py`: the build. The closing hook is the team's stop guard, pointed at the review route.
- `evals/trial.py`, `evals/trial_registry.py`: what a trial tells the bench about itself. The runner and the pages read that record and name no trial.
- `evals/run_eval.py`: the manifest fields and a trial's bar reading.
- `evals/trial_page.py`, `evals/run_records.py`: the trial page, and the filter that keeps `TREND.md` unchanged.
- `docs/specialist-agent-workflow.md`: stage 0 names a single unaided prompt, so the word generalist keeps one meaning.

## References

- [The eval bench](2026-07-15-the-eval-bench.md): cost per pass, and the bar this trial reads.
- [Instructions are rules and steps](2026-11-29-instructions-are-rules-and-steps.md): why the checklists stay as they are.
- [The bench records tagged runs on Codex CLI and Mistral Vibe](2026-12-14-the-bench-records-tagged-runs-on-codex-cli-and-mistral-vibe.md): the run tree and the page this follows.
