# The Requirement States Intention

**Status:** Accepted

## Context

The `prd-entry` record carries `test_names`: test function names the product expert writes before any code exists. The implementer owes each named test. The coverage map string-matches the names against the test tree.

The agent that names the tests has not seen the code. It decides how the behaviors are cut into tests, and the cut it picks is the one the implementer is held to. Recorded runs show the result as redundant tests: a second test through an equivalence class a first test already covers.

The 24 `prd-entry` records of the recorded v0.5 runs show how little the names add. Test names run from 1 to 12 per entry, median 7. Acceptance criteria run from 2 to 12, median 7. The two counts are equal in 14 of the 24 entries: the names restate the criteria one for one.

Two parts of the rule had no mechanism behind them:

- The upper bound of twelve was instruction text only. No engine refused a larger entry.
- A renamed or merged test was legitimate when the implementer's walk noted it. The walk is "minutes, not a record", and `build-pass` had no field for the note. A reviewer could not tell a deliberate merge from a forgotten test.

## Options Considered

1. **Keep the names and add a recorded name mapping.** Each rename or merge lands in a field on `build-pass`. Rejected: the product expert still cuts the tests without the code, and the mapping records the repair of a decision made in the wrong place.
2. **Let the product expert name one test per equivalence class.** Rejected: an equivalence class is a fact of the code's decision paths, which the product expert does not read.
3. **Let the reviewer exempt declared tests from the redundancy finding.** Rejected: it weakens the bar to protect an upstream guess.
4. **State intention in the requirement, and trace coverage on the build record.** Chosen.

## Decision

**The requirement and the design state intention. The implementer owns every test decision. A recorded trace keeps "fully tested" provable.**

- **Intention upstream.** A `prd-entry` carries behaviors as `acceptance_criteria`, one criterion per behavior, and the PRD group carries the edge cases. Neither the requirement nor the design names a test. `test_names` is deprecated and optional: a ledger that carries it validates and routes as before.
- **Test decisions with the code.** The implementer's first step derives its own test list from the criteria and the edge cases. It names, cuts, merges, splits and refactors tests as the code shows the seams. One test still proves one behavior: criteria share a test only where they state the same behavior ([ADR 2026-11-29](2026-11-29-instructions-are-rules-and-steps.md)).
- **A coverage trace on every `build-pass`.** The `coverage` field names, for each acceptance criterion and each numbered edge case, the tests that prove it. An edge case outside the slice carries a reason in place of tests. A criterion no test can prove, as in a documentation, schema, or configuration slice, carries a reason stating how it is proven. Every `build-pass` of a fix round carries the full trace, and the latest one counts.
- **The engine checks the trace mechanically.** The append gate refuses a `build-pass` and names each gap. A gap is a criterion or an edge case with neither tests nor a reason. A named test the test tree does not define is a gap, and so is a number the slice does not carry. The gate applies to every slice with a `prd-entry`, whether or not the entry carries `test_names`, and to every ledger path an append names. A check that cannot run refuses the append.
- **The reviewer judges the proof.** The test reviewer reads the trace and checks that each criterion's tests prove it and each reason holds. Redundancy stays a finding. An unproven criterion stays a finding. A criterion carried by a reason is a finding unless no test can prove it.
- **Slice size counts acceptance criteria.** The band stays 3 to 12, and edge cases are not counted. The append gate refuses a `prd-entry` with more than twelve acceptance criteria. The bound is enforced at append, never on read: four recorded entries carry thirteen, and their ledgers route unchanged.

## Consequences

**Positive**

- The cut of the tests is decided by the one agent that sees the code.
- A merge or a split needs no note: the trace names the tests that carry each criterion.
- The upper bound of a slice has an engine behind it.
- The reviewer's question changes from "does a test with this name exist" to "is this criterion proven".

**Negative**

- The trace is self-reported. The engine runs a presence check on text: a name counts as defined when a test file carries it as a whole word or a quoted title. A commented-out or disabled test passes it. Whether a test proves its criterion stays the reviewer's judgment.
- A reason on a criterion is an escape from the test obligation. The engine accepts any reason, so a reviewer must judge each one.
- The gate reads the PRD's numbered edge-case list and the test tree at append. A PRD form the parser does not read yields no edge case to trace, and the map's notes say so.
- The gate fails closed. A broken layout or a check that times out refuses every `build-pass` until it is fixed.
- The record contract breaks. A `build-pass` without a trace is refused for any slice with a `prd-entry`, so the next version is a minor bump.
- A weaker model receives less ready-made structure. It derives its own test list where it used to receive one.
- Before the first `build-pass` of a slice the coverage map lists what is owed and cannot mark progress. A continued dispatch reads the working tree for the tests already written.
- One sweep cannot separate this change from the two before it, the wider review of fix rounds and the producer self-checks.
- A trace keyed by criterion invites one test per criterion. The first runs showed it: one task's test count rose from 7–11 to 19, with two redundancy findings in three cells.
- The eval bench's `Required tests` figure reads `test_names` and reads `0/0` for a version that records none.

## Acceptance

One dev sweep of five tasks, three reps each, read under [`evals/README.md` § Accepting a sweep](../../evals/README.md#accepting-a-sweep).

**Result:** passed. The dev sweep `dev-9f7464e1`, a local arm, ran five tasks at three reps on 2026-11-30. One change followed it: only the design expert's own entry opens a refactor. No bench task takes that path, and a replay of 630 ledgers shows routing unchanged. All 15 runs clear bar 2, and the refusal task refuses in 3 of 3. The five-task cost per passing run totals $21.61 against $19.83 for v0.5.1, 9.0% above, inside the 12% threshold. The judge's median per facet is 4.5, 4, 4 and 5 for design fit, maintainability, test quality and doc fit, against 4, 4, 4 and 5. One task is flagged, not judged: `visit-edit` reads $7.77 against $6.19, inside its own ±27% range. Every `prd-entry` of the sweep names no test, and every `build-pass` was accepted with its trace: the coverage gate refused none in 12 feature pipelines.

## Implementation

- `harness/core/schemas/scratch/prd-entry.schema.json`, `build-pass.schema.json` — `test_names` optional and deprecated; the `coverage` field.
- `harness/core/scripts/grading/coverage.py`, `grading/handoff_facts.py`, `grading.py` — the trace check, the map over criteria and edge cases, the `coverage-check` command.
- `harness/core/scripts/handoff/gates.py`, `handoff/records.py`, `handoff.py` — the criteria bound and the trace gate at append.
- `harness/core/.claude/skills/prd-authoring/SKILL.md`, `tdd-workflow/`, `design-validation/pipeline-contract.md`, `handoff-append/SKILL.md`, `handoff-routing/route-spec.md` — the contract, the derived test list, the trace, Gate 1 and Gate 3.
- `harness/stacks/*/.claude/agents/feature-implementer.md`, `test-reviewer.md`, `harness/stacks/*/.claude/skills/test-review/SKILL.md`, `code-quality-gate/SKILL.md` — the implementer's inputs and the reviewer's checks.
- `harness/init/stacks/*/scripts/layout.toml`, `docs/glossary.md`, `docs/harness-system-design.md`, `evals/README.md` — the pattern's role, the term, the contract row, the bench figure.
