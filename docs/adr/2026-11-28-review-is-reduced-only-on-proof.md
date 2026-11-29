# Review Is Reduced Only on Proof

**Status:** Accepted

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
- **Documentation is a file type under a documentation path.** Any other file there keeps its other class. A path under the harness's own trees, a changed layout, an unknown path, a nested repository and a local git exclude or attribute rule each trigger the full roster.
- **Review compares against the commit the slice started from.** The first routing decision of a slice records it, with each workspace member's. No recorded start, an unreachable one, or one that is no ancestor falls back to everything not on the default branch, at the full roster.
- **A fix round's roster follows what the fix touched.** Production code brings the code and test reviewers beside the dissenters.
- **Plans add up.** A later plan never narrows an earlier one in the same pass. An agent cannot append a plan under the engine's name. `always-full` binds the router.
- **Missing history and an empty change set are not low risk.**

**The router's gates hold where their record sits.**

- The requirement gate runs on the latest product entry wherever it sits. The scope lock stays with the latest record, since it compares against the last commit.
- A human re-intake newer than the requirement re-steers the slice, whatever arrives after it.
- A refactor sibling's resume is recorded under the original requirement.
- A consultation response closes only the question it names.

## Consequences

**Positive**

- A commit made mid-slice hides nothing from review.
- No recorded ledger routes differently except where a gate that was skipped is now run.
- Each reduction names its reason in the plan, and each fallback names why it is full.

**Negative**

- Fix rounds cost more review. No sweep has measured it.
- The scope lock still compares against the last commit, so a committed requirement change escapes it.
- Files that a committed `.gitignore` or a global exclude hides are still invisible to the snapshot, and clean filters are not neutralised.
- A slice in progress during an upgrade takes one full review over everything unpushed.
- Findings of the same review stay open: review-side bounce loops without a bound, a split entry that drops open dissent, a scope-lock quote matched as a substring, and raw records honoured without their schema.

## Implementation

- `harness/core/scripts/changeset/` — `baseline.py`, the engine's diff, both sides of a rename.
- `harness/core/scripts/grading/planner.py`, `config.py`, `features.py` — the triggers and the documentation file types.
- `harness/core/scripts/handoff/roster.py`, `routing.py`, `ledger.py` — the plan union, the gates.
- `harness/core/scripts/handoff.py` — the recorded start and the append refusals.
