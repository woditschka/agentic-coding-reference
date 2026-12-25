---
name: test-review
description: >-
  Test quality checklist, security-testing requirements, and dynamic-analysis
  expectations — language-agnostic, with per-section slots a stack fills in.
  Load when conducting test reviews.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
reads:
  - docs/testing-principles.md
  - docs/system-design.md
metadata:
  version: "1.0"
  author: team
---

## Project Testing Policy (read from the brief)

The policy values this review enforces are project-owned and live in [`docs/testing-principles.md`](../../../docs/testing-principles.md): the test pyramid ratios (§ Test Pyramid), the coverage measure (§ Coverage), the mocking policy (§ Mocking Policy), and the naming school (§ Test Naming). Every other section of the brief is binding too. Read the brief in full before reviewing and enforce what it says, not remembered defaults — the brief is the contract that survives harness upgrades. If the brief contradicts itself or the code under review reveals a gap in it, raise a `clarify` finding against the brief instead of silently substituting your own values.

## Test Placement

The brief's pyramid section is a placement rule, not a ratio to eyeball. The design doc's assignment governs. For every new or changed rule in the diff, find the component `docs/system-design.md` assigns it to, then check where its tests landed:

- [ ] A rule the design doc assigns below the boundary (a domain or service seam) has a unit test at that seam. Covering it only through a framework-booted test (a web-layer slice, a container-backed integration test) is a `blocked` finding, severity per impact, carrying `bar_clause: "tested-as-spec"`. Green coverage does not excuse it.
- [ ] A rule the design doc assigns to the boundary layer — request binding, normalization, response shaping — is correctly exercised at that layer. That its arithmetic could be extracted is never a finding by itself; the pyramid's question applies to rules the design assigns below the boundary.
- [ ] When the design doc assigns a lower seam and the rule landed in a handler, controller, or adapter instead, the cause is placement, not testing. Raise the finding against the test location and name the placement cause; the code-quality-reviewer's Design Placement check owns the landing layer.
- [ ] A production helper widened so a framework test can reach a rule the design assigns to the boundary is a `blocked` finding. The rule is tested where the design places it, never widened for the test.
- [ ] A repeat and a gap are both findings (the brief's § The Cost of a Test). The finding on a repeat names the defect, the test that stays and the tests that go. It is `blocked`, severity `fixable`, because removing a test takes a look at the code. A test the change removes is read too: where no staying test fails for a defect it caught, the removal is a gap, `blocked` at the severity the gap earns
- [ ] A breach of the brief's § Seams, § Coverage or § The Cost of a Test is a finding carrying `bar_clause: "tested-as-spec"`. A missing-test finding names the change it would catch. A rule reachable through no public seam is a placement cause, not a testing gap; name it and leave the landing layer to the code-quality-reviewer's Design Placement check.

Judge placement against the components `docs/system-design.md` assigns first and `docs/testing-principles.md` § Test Pyramid second, never a remembered ratio. A brief sentence that reads unconditionally yields to the design doc's assignment; a conflict between the two briefs is a `clarify` to the system-design-expert. Every placement finding cites the assignment it enforces.

## Test Quality Checklist

The principles below are language-agnostic. Each **Stack-specific rules** slot is where this project records the test conventions its framework imposes.

### The Brief
- [ ] Every changed test is held against every section of the brief, § Language Realization included. A breach names the section it breaks. It carries the clause `review-workflow/reference.md` maps it to, `tested-as-spec` where that names none. The tag follows the `review-workflow` tag rules: `autofix` only where the fix is mechanical, and never for a test that is split, moved or removed. Another line of this skill that sets a tag or severity wins
- [ ] A brief without a § Language Realization is a `clarify` finding against the brief. The idioms in `AGENTS.md` and in the neighboring tests bind until it has one

### Test Coverage
- [ ] A hand-written structure or algorithm `docs/system-design.md` § Scale and Load records has a test per case in its case table. The table covers empty, one, many, duplicates, boundary sizes, and the access pattern the row names. A hand-written structure's bugs sit at its edges (`tdd-principles` § Fit for the Workload)
- [ ] On a fix round, the fix this review asked for stays on the slice's routes. A delta on a route or flow the slice's bullets do not name is `clarify` to `product-requirements-expert` on `changes_requested`, never approved through (review-workflow tag rule). A bullet the slice does not carry has no test to review
- [ ] A missing-case finding whose fix adds a business rule to production code states the case and names no home. It is `blocked` at the severity the gap earns, never `autofix` (review-workflow tag rule)

### Test Structure
- [ ] Test names follow the brief's naming school (§ Test Naming) and the `test_name_pattern` floor in `scripts/layout.toml`
- [ ] Edge cases are included alongside the nominal case. A test proves one behavior: a case that differs in outcome kind, in setup, or by a branch is a distinct behavior with its own named test. Only cases that overlap share a test (`tdd-workflow` § TDD Cycle, step 1). `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` lists each acceptance criterion and each numbered case of the PRD group. Beside each it shows the tests the `build-pass` coverage trace names. Cite the map in the finding. A listed case is a prompt to read the tests, never a finding by itself; the finding is a case the slice's requirement owns that no test covers
- [ ] The coverage trace holds when its tests are read. Each acceptance criterion's named tests prove that criterion; a criterion no test proves is a finding, whatever the trace names. Each edge-case reason states why the case is outside the slice; a reason that does not hold is a finding. A criterion carried by a reason in place of tests is a finding unless no test can prove it. The gate checks only that a named test is present in a test file; a commented-out or disabled test passes it, so read each one. One test may carry several criteria and edge cases only where they overlap; distinct behaviors each keep their own test. The trace excuses no redundancy: two traced tests through the same equivalence class are still a finding (`tested-as-spec`)
- [ ] Every Done-when bullet of the slice's requirement is proven; the map lists the bullets. The `prd-entry`'s acceptance criteria state the bullets' behaviors, one or more criteria per bullet. Check each bullet against the tests the trace names for its criteria; each test's name states the behavior it proves. A bullet no criterion states, or a criterion under no bullet, is a finding located at `docs/prd.md` for the product-requirements-expert, never an implementer fix
- [ ] Comments explain WHY; none narrate what the code or the data already shows; a comment a better name would make redundant is a rename; no requirement ids or edge-case numbers in test comments (`legible-cold`)
- [ ] Construction follows the brief's § Test Data Construction: the type's one entry point and its `with` copies, an irrelevant instance behind the suite's named default; the suite's existing helpers, fixtures, and defaults are reused before new ones are added; a brief that still prescribes test-owned factories binds until it changes. Run `python3 scripts/agent-team/grading.py conventions-map` and judge every construction row it lists; the stack's constructor syntax is the layout's `[conventions]` table. With no `construction` pattern the listing has no construction rows: list them by hand with the stack's syntax and say so in the citation. It also lists the literal-bearing lines. The record cites the rows (`review-workflow` § Claims Carry Their Evidence): a finding quotes its row, a clearance names the counts it walked. Each with unnamed arguments, or one filling mandatory parameters inline where a named default exists, is an `autofix` finding, severity `fixable`
- [ ] The brief binds where it speaks (naming school, mocking policy, data tiers, construction); a host file that predates the brief is debt, not a pattern; host conventions apply only where the brief is silent, and copied setup is renamed to its actual role (`consistent-with-codebase`)
- [ ] Every new fake or stub matches the double the `design-block` or a later `consultation-response` names for that boundary; one neither names is an `autofix` finding, severity `fixable`
- [ ] **Stack-specific rules:** {{FILL: parameterized-test idiom, subtest mechanism}}

### Useful Failure Messages
- [ ] The failure names the operation under test
- [ ] The failure shows actual inputs and got-versus-want
- [ ] Composite values are compared with a structural diff, not field-by-field prose
- [ ] **Stack-specific rules:** {{FILL: assertion/diff helper for this stack}}

### Test Helpers
- [ ] Helpers are marked so a failure points at the calling test, not the helper
- [ ] Teardown is registered to run automatically, not left to manual cleanup
- [ ] Setup failures abort the test; only behavior failures are soft failures
- [ ] **Stack-specific rules:** {{FILL: helper/teardown mechanism}}

### Mocking Policy

The policy is the brief's (§ Mocking Policy). The governing principle is `tested-as-spec`: a test asserts observable outcomes, and a mock interaction is asserted only where the interaction itself is the contract. Each interaction assertion in the changed tests is cleared by naming the behavioral assertion it does not duplicate, or is an `autofix` finding, severity `fixable`.

- [ ] **Stack-specific rules:** {{FILL: mocking/faking tools, boundary seams}}

## Security Testing Requirements

### Edge Cases and Errors
- [ ] Edge cases follow the brief's § Edge Case and Boundary Testing, with malformed, truncated and oversized input for every decoder as the floor. A missing-case finding names the input the unit admits and the defect the test would catch
- [ ] Every error scenario `docs/system-design.md` documents has a test that asserts the reaction the design decides
- [ ] Error messages don't leak sensitive data
- [ ] Where an operation can time out or holds a resource, the timeout and the release on error are tested

### Concurrency Testing
- [ ] Concurrent access patterns are tested
- [ ] Concurrent-unit cleanup is verified
- [ ] Shared-state operations cannot deadlock or race
- [ ] **Stack-specific rules:** {{FILL: race/concurrency tooling, if any}}

## Dynamic Analysis

Run the test verb through the gate (`scripts/agent-team/build-tool.sh test`); static analysis rides the gate's lint verb, which the reviewer never re-runs. Where the stack offers stronger dynamic tools, bind them into the relevant verb and require them:

- [ ] Race / data-race detection, if the stack provides it
- [ ] Static analysis blocks merge on failure (via `scripts/agent-team/build-tool.sh lint`)
- [ ] Fuzz targets for every decoder of untrusted input, where the test code already uses the stack's fuzzer or the brief names one
- [ ] **Stack-specific rules:** {{FILL: race detector, fuzzer, static analyzer commands}}

## Test Organization

- [ ] Test files follow the location and naming declared in `scripts/layout.toml`
- [ ] Integration tests are separated from unit tests by the stack's mechanism
- [ ] Fixtures live in a dedicated test-data directory with descriptive names (`valid_input`, `malformed_response`, `empty`)
- [ ] **Stack-specific rules:** {{FILL: test-file layout, integration-test separation}}

## Common Issues to Flag

### [AUTOFIX] Issues
- Helper not marked, so failures point at the helper instead of the test
- Sleep-based synchronization instead of a deterministic wait
- Values repeated across cases that share one sentence and belong in its table
- Several behaviors under one data-driven test name
- Missing error case (its own named test unless it shares the table's sentence or overlaps a tested case)

### [ESCALATE] Issues
- No concurrent-access testing for shared state
- Missing integration test for an external service
- A decision path of a public seam with no test (the brief's § Coverage)
- An acceptance criterion the trace's tests do not prove, a criterion carried by a reason where a test could prove it, or an edge-case reason that does not hold

### [CLARIFY:security-reviewer] Issues
- Test exposes sensitive-data handling patterns
- Error-message content needs security review
