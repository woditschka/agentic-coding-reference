# A Test Is Judged by the Defects It Catches

**Status:** Accepted

## Context

The reference carries about 6,200 Python tests. On 2026-12-22, 25% of the runtime tests, 41% of the harness tests and 51% of the dev-tool tests started a process. Many proved a rule through a repository and a command that a pure function could prove.

- Nothing said when two tests overlap. A comparison by name keeps a duplicate with a different name and removes a guard with a similar one.
- The testing brief had no rule for separating a decision from its I/O, and no slot for a language. The Go and Java samples each carried a brief that had moved away from the template an install writes.
- Nothing held the number of slow tests, the test names, or the samples' briefs.

The testing brief is read by the implementer and the test reviewer on every feature, so each word added to it is paid for on every feature.

## Options Considered

1. **Remove tests by reading them.** No tooling. A lost guard shows only when a defect ships.
2. **Mutation testing in the battery with a score.** Every defect is tried on every run. The first trial took 733 seconds for 269 defects in parts of five files, longer than the whole battery, and a score invites tests written for the score.
3. **Mutation on demand, and cheap checks in the battery.**

## Decision

Option 3.

- **Overlap is decided by defects.** A test is redundant when lower tests catch every defect it catches. A rule is covered when breaking it fails a test of the unit that owns it. `harness/mutation-check.py` plants defects in a runtime engine, compares with the tests at a commit, and marks what a change lost. It runs on demand, plants no new defect after two minutes, and gives no score.
- **The count of tests that start a process is limited.** The battery counts them while it runs the suites, so the count costs no run of its own. `harness/pyramid-limits.toml` holds the most each suite may have.
- **Test names are checked.** Battery step 1j refuses the shapes a scan can judge.
- **The samples' principle briefs are held to the templates.** Step 3c compares their lines with what an install writes, and `harness/sample-brief-delta.expected` holds the judged differences. This narrows the rule that prose is never gated ([2026-07-02](2026-07-02-tiered-maintainer-workflow.md)): these three briefs are generated text with recorded edits, so a difference is drift until it is judged.
- **The testing brief states each rule once and carries a language section.** Go and Java ship a fragment for it, and Go ships one for the security brief too ([2026-06-13](2026-06-13-documentation-standards.md) left both empty). The implementer and the test reviewer take the rules from the brief alone; the reviewer's skill points at it.

## Consequences

**Positive**

- A suite can shrink with evidence. `test_review_baseline.py` went from 36 end-to-end tests to eight. Of 269 defects planted in five engine modules, none was caught by the old tests alone. A review then found two at the command line, outside those modules; both are tested again.
- A new project's agents read each testing rule in one place. The test reviewer's skill is 332 to 624 words shorter, by stack.
- A slow test, an unclear name or a drifting brief fails the battery with the fix in the message.

**Negative**

- **The limit counts test methods.** Two tests merged into one pass it. The review of a change to the test tree has to see that, and the limits file says so.
- **A limit left loose is only reported.** The battery prints the room; lowering the limit is an edit.
- **A new feature that needs a process test raises the limit** or moves another test down.
- **A change to a principle template may need an edit of the pinned lines.** 36 lines are pinned today, none of them in a testing brief.
- **No gain on features is shown yet.** Seven dev runs over five eval tasks, on 2026-12-23 and 24, held the bar. A feature cost $7.70 on average, against $5.70 on v0.7.1. The models moved from 5.5 to 5.6 between the two. One control run each of v0.7.3, on the 5.6 models without these rules, cost $8.18 on vets-specialty-filter and $10.28 on visit-edit. The dev runs cost $9.10 and $9.87 there. The control points to the models as the main cause; one run per task does not prove it. The effect on later changes to the same code is not measured.
- **The brief is longer than before.** Its template has 2,707 words where it had 2,602, and the Go and Java sections add 596 and 555. The rules on independent tests, shared test code and named values account for the growth.
- **An upgraded project keeps its former brief** until its owner accepts the sections `/materialize` proposes.

## Implementation

- `harness/mutation-check.py`, `harness/pyramid-limits.toml`, `harness/verify_harness/counted_suite.py`, `harness/verify_harness/suite_runner.py`.
- `harness/verify_harness/checks/`: `lint.py` (step 1j), `sync.py` (step 3c), `suites.py` (the limit).
- `harness/core/.claude/skills/doctor/templates/testing-principles.md` and the `*.realization.md` fragments under `harness/stacks/`.
- `docs/harness-testing-principles.md`: the root's own brief.

## References

- [2026-07-02-tiered-maintainer-workflow](2026-07-02-tiered-maintainer-workflow.md) — the battery, and the prose rule this decision narrows
- [2026-06-13-documentation-standards](2026-06-13-documentation-standards.md) — the language section and its fragments
