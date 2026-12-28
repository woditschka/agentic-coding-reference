# Review Is Reduced Only on Proof

**Status:** Accepted

> Amendment 2026-12-28: the scope lock no longer stays with the latest record as a whole. A changed Non-Goals row that no override on the log names bounces the latest product entry wherever it sits, so an entry written beside a consultation response is held too. A baseline git cannot read bounces nothing there. The check of each override's quote and source stays with the latest record, and so does the refusal of an unreadable baseline. A committed requirement change still escapes the lock.

## Context

A review on 2026-11-28 tested the engine that sizes a review and the router that closes a slice. Each case below was reproduced beside a control that took the full roster.

A risky change drew a reduced review by honest mistake:

- A git external diff tool left the engine an empty diff. The security probe found nothing and reviewers were handed nothing.
- A renamed file was classified by the rename's display string. A move out of a sensitive directory lost its flag.
- Source, an agent definition and a settings file under a documentation glob took the doc reviewer alone.
- The layout that defines the review surface was read from the change under review.
- Work committed mid-slice left the change set, which started at the last commit.
- A fix round that also changed production code went to the dissenters alone.
- An agent could append a plan under the engine's name, and a later plan narrowed an earlier one. `mode = "always-full"` did not bind the router.

Four router guarantees broke on paths a fallible agent takes:

- The requirement gate ran only while the entry was the latest record.
- A human re-intake during review was dropped by one late reviewer record.
- A refactor sibling could not resume in a recorded run.
- Any consultation response cleared a question addressed to the human.

Two earlier records accepted part of this. [Fresh-eyes review](2026-06-21-fresh-eyes-review-changeset.md) set the base at the last commit. [Review convergence](2026-07-14-review-convergence.md) accepted a mid-slice commit moving the baseline and sent a contained fix to the dissenters only.

## Options Considered

1. **Leave the reductions and rely on instructions.** Rejected: each case needs no bad intent.
2. **Run the full roster on every pass.** Rejected: the project setting for that exists, and a provable reduction costs no quality.
3. **Keep the reductions and require proof for each.** Chosen.

## Decision

**A review is reduced only when the engine can prove what changed; anything it cannot prove takes the full roster.**

- **The diff is the engine's own.** Every diff ignores external drivers, text conversions and prefix settings. A file counted as changed with no hunk is a null feature.
- **Both sides of a rename are classified.** Sensitive on either side, or production on the new side, wins.
- **Documentation is a file type under a documentation path.** Any other file there keeps its other class. A harness file, a changed layout, an unknown path and a nested repository each trigger the full roster.
- **A harness file is one of the harness's own.** Every file under `.claude/`, `.opencode/`, `.vibe/` and `.agents/` matches, and every file under `.github/` except `.github/workflows/`. Under `scripts/` and `schemas/` the trigger reads the doctor's runtime roster: a path it names, and any file that is not documentation beside a file it names. A workspace member's path never matches. With no readable roster, every path under a shared directory counts.
- **A clone-local rule triggers the full roster when it changes the snapshot.** A rule in `.git/info/attributes` always does. A rule in `.git/info/exclude` does only when it hides an existing untracked path.
- **Review compares against the commit the slice started from.** The first routing decision of a slice records it, with each workspace member's. A start is recorded only when the requirement holds no record but its intake, and its first record is not older than the last commit. No recorded start, an unreachable one, or one that is no ancestor falls back to everything not on the default branch, at the full roster.
- **A fix round's roster follows what the fix touched.** Production code brings the code and test reviewers beside the dissenters.
- **Plans add up.** A later plan never narrows an earlier one in the same pass. An agent cannot append a plan under the engine's name. `always-full` binds the router.
- **Missing history and an empty change set are not low risk.**
- **`changeset.py` refuses to guess.** A ledger with more than one open requirement needs `--feature <req_id>`.

**The router's gates hold where their record sits.**

- The requirement gate runs on the latest product entry wherever it sits. The scope lock stays with the latest record, since it compares against the last commit.
- A human re-intake newer than the requirement re-steers the slice, whatever arrives after it.
- A refactor sibling's resume is returned by the original requirement's own routing. A closed refactor resumes its requirement once; a further `refactor-first` verdict starts a new wait, and a requirement that opens with its own intake is no one's refactor.
- A consultation response closes the question it names and the same author's earlier ones, never another author's.
- An autofix record is checked by the audit at the gate, not at append.

## Consequences

**Positive**

- A commit made mid-slice hides nothing from review.
- The v0.5.1 ledgers route identically on replay.
- Each reduction names its reason in the plan, and each fallback names why it is full.

**Negative**

- Fix rounds cost more review. With the wider review alone, the dev sweep `dev-fe53594b` read 24.5% above v0.5.1 on the cost per passing run, against a 12% threshold, on 9 of 15 cells. Six of its 7 feature pipelines needed a further review round. The acceptance stays pending on a complete sweep.
- The scope lock still compares against the last commit, so a committed requirement change escapes it.
- Files that a committed `.gitignore` or a global exclude hides are still invisible to the snapshot, and clean filters are not neutralised.
- A slice in progress during an upgrade takes one full review over everything not on the default branch.
- The review planner, a model, still sizes a gray plan.
- A documentation change still takes a subset of the roster, chosen by path and file type.
- A pull or merge mid-slice enters the change set.
- A fix round that touches only tests or only documentation also brings that surface's reviewer.
- A refactor sibling records no start and takes the full roster.
- The `refactor-first` path has run in no recorded pipeline. A scripted simulation of its flows through the real router is its evidence.
- With two requirements waiting on refactors at once, a refactor's owner is inferred from record order and can be the wrong one. No record links a refactor to its requirement. Two tests state what the router does in the known cases.
- A refactor slice has no `design-block`, so a stalled implementer or a failed build inside it escalates each time instead of continuing or retrying.
- A refactor split into slices hands back to its requirement after the first slice.
- Only a slice the design expert opens with its own `prd-entry` counts as a refactor. The ordinary single-refactor flow is the part of this path that is sound.
- A project's own script beside the engine, such as `scripts/stack.sh`, takes the full roster.
- Any requirement opened while another waits on a refactor counts as that refactor.
- Four defects of the same review are not fixed here:
  - review-side bounce loops have no bound;
  - a split entry can drop open dissent;
  - the scope-lock quote is matched as a substring;
  - a raw record is honoured without its schema.

## Acceptance

One three-rep sweep on the tree that carries the change, read under [`evals/README.md` § Accepting a sweep](../../evals/README.md#accepting-a-sweep). It also passes only when no ledger ends with a dispatch owed and every reduced plan names its reason.

**Result:** passed. The dev sweep `dev-9f7464e1`, a local arm, ran five tasks at three reps on 2026-11-30. One change followed it: only the design expert's own entry opens a refactor. No bench task takes that path, and a replay of 630 ledgers shows routing unchanged. All 15 runs clear bar 2, and the refusal task refuses in 3 of 3. The five-task cost per passing run totals $21.61 against $19.83 for v0.5.1, 9.0% above, inside the 12% threshold. The judge's median per facet is 4.5, 4, 4 and 5 for design fit, maintainability, test quality and doc fit, against 4, 4, 4 and 5. One task is flagged, not judged: `visit-edit` reads $7.77 against $6.19, inside its own ±27% range. No ledger ends with a dispatch owed: 13 end on a closing decision and 2 on the grader's verdict, where `route` answers `feature-complete`. All 8 reduced plans carry a rationale. The sweep finds no cost regression above 12%; it does not show a saving.

## Implementation

- `harness/core/scripts/changeset/` — `baseline.py`, `git_facts.py`, the engine's diff, both sides of a rename, the clone-local rules.
- `harness/core/scripts/grading/planner.py`, `config.py`, `features.py` — the triggers and the documentation file types.
- `harness/core/scripts/handoff/roster.py`, `routing.py`, `ledger.py` — the plan union, the gates.
- `harness/core/scripts/handoff.py` — the recorded start and the append refusals.
