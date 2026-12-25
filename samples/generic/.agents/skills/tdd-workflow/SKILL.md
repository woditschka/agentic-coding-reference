---
name: tdd-workflow
description: >-
  TDD cycle process and design-check decision tree for feature implementation.
  Load when implementing features using test-driven development.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
reads:
  - docs/system-design.md
  - docs/ubiquitous-language.md
  - docs/architecture-principles.md
  - docs/testing-principles.md
  - docs/security-principles.md
metadata:
  version: "1.0"
  author: team
---

For principles and rationale behind this cycle — including the nine-clause bar a passing cycle must meet — see [`tdd-principles.md`](tdd-principles.md) (§ Scope Discipline, § Code That Reads Cold, § Operationally Honest, § Secure by Design, § The Conjunctive Bar).

## Pipeline Position

This skill drives the **inner loop** of the four-nested-loop pipeline (inner / middle / outer / architectural). The design-check decision tree in step 2 is the consultation interface to the middle loop (system-design-expert) and the outer loop (product-requirements-expert). See [`agentic-harness.md`](../handoff-routing/agentic-harness.md) for the loop model.

## Design is Discovered, Not Planned

The `design-block` record from the middle-loop triage is a **starting hypothesis**, not a contract. The inner loop is free — and expected — to discover better shape as red → green → refactor cycles run. Tests force interface decisions; refactoring at each green forces structural improvement. When the loop discovers something worth recording in durable memory, route it back through a consultation-request (see step 2 below) so the system-design-expert can crystallize it for the next slice to inherit.

What the inner loop must not do is silently absorb a discovery that contradicts durable memory. That's how drift takes hold. Surface it via consultation.

## TDD Cycle

1. **Start from the contract** — the active `prd-entry`'s `acceptance_criteria` and the numbered edge cases of the requirement's PRD group state what the slice owes. `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` lists both. The first step derives a test list from them: the behaviors to prove, in the order the cycles will take them. The list and every test decision belong to the implementer: name, cut, merge, split, and refactor tests as the code shows the seams. One obligation stays fixed: each criterion ends with a test that proves it, and each edge case ends with a test or the reason it is outside the slice. Criteria map to tests many-to-many inside one rule: a test proves one behavior. Two criteria or edge cases **overlap** when they state the same behavior, so no change could break one without the other; only those share a test. Cases that are rows of one data-driven test under the testing brief's § Coverage share it too. A case that differs in outcome kind, in setup, or by a branch is a distinct behavior with its own named test. A criterion no test can prove, as in a documentation, schema, or configuration slice, carries a reason stating how it is proven. The list takes the existing tests into account. Read the tests beside the triaged files; opening one widens nothing, editing one outside the set does. Mark each behavior as already proven there, a row of an existing table, or a new test at the lowest layer that can hold it. The rows of one table are one item. The first failing test comes from that list; each later test emerges from the cycle before it. Keep no plan file: the working tree is the record of progress, and the ledger is the record of decisions. The target file set is the union of `design-block.primary_paths`, `supporting_paths`, and `patterns[*].ref` — treat that union as exhaustive. Widening it is a Requirement or Design gap (step 2), not an exploration task: append a `consultation-request` rather than `grep`ping for additional files. Every file in that set is opened once in this dispatch before its first edit, whatever tool performs the edit, a scripted shell edit included. An edit to a file not opened in this dispatch rests on no basis, whatever the model recalls of the codebase. A call site the caller check finds outside the set means the public name stays as it was; the set widens only by consultation. **Slice-size sanity check:** fix the cycle count the derived test list implies at the Pre-Check (§ Partial-Artifact Contract defines N). More than twelve acceptance criteria, or a second behavior the Scope check finds, means the slice was mis-sized at intake. Edge cases are not counted. Stop and append the `wrong-shape-slice` abort record (§ Wrong-Shape Slice Abort) before starting Red; its route reaches the re-split. If the slice needs only 1–2 cycles and is not a coherent standalone behavior, consider batching with a sibling slice instead.
2. **Design check** — before each cycle, verify the current design supports the behavior:
   - **Ready** — proceed to Red.
   - **Small code gap** — refactor first (keep tests green), then Red.
   - **Design gap** — append a `consultation-request` to `.scratch/handoff.jsonl` targeting `system-design-expert`. State where the work stopped in the request's `stop_state`. The answer reaches the slice through `route`, which acts once this dispatch has ended, so the request closes the dispatch: report the request's line and stop. `route` dispatches the specialist and then returns control to the requester, which resumes the inner loop from the ledger and the working tree. Every request below closes the dispatch for the same reason. Schema: [`schemas/scratch/consultation-request.schema.json`](../../../schemas/scratch/consultation-request.schema.json).
   - **Requirement gap** — a requirement is missing, unclear or contradictory: append a `consultation-request` targeting `product-requirements-expert`. When the answer changed `docs/prd.md` (its `memory_updates` name the file), append a second `consultation-request` to `system-design-expert`, asking it to carry the change into `docs/system-design.md` before the gate. `append build-pass` refuses until that answer or a re-triage is on record. Includes "slice too big realized mid-stream" — if the cycle count is climbing past the pre-check estimate, the slice was mis-sized at intake; split rather than push through.
   - **Architecture misfit** — stop. Append a `consultation-request` to `system-design-expert` whose `context` states the architectural misfit. The response resumes this slice under the recorded answer; a real misfit returns as a `conflicting` or `foundational` triage on the next slice.

   Each branch routes by who owns the gap: a code gap is yours to refactor, a design gap the system-design-expert's, a requirement gap the product-requirements-expert's. A gap only the human can close targets `human` (`handoff-routing` § Mid-Implementation Consultation). On an `owner-absent` dispatch the question stays recorded: proceed at the narrowest reading consistent with the intake's `decisions` and append the open question to `.scratch/escalations.md`. An architecture misfit is a design gap large enough to re-triage the slice. The inner loop surfaces a decision that isn't its to make; it never absorbs one silently, because silent absorption is how drift takes hold.
3. **Red** — write a failing test. One at a time, to the last item of the list; never a batch after the code.
   - **An awkward test speaks about the design.** Setup that outweighs the assertion, or a framework started for a rule the design assigns below the boundary, is a small code gap: refactor first (step 2). It is a design gap only where a recorded design line must change. A test the design places at the boundary may need its setup.
   - **A test that passes on its first run drove nothing.** Where the existing tests fail for every defect it would catch, it goes, or becomes a row of their table; in doubt, the testing brief's § The Cost of a Test decides. Otherwise plant the defect it guards and see it fail; a test that still passes is rewritten. Undo the defect by hand, never through git, which would drop the slice's uncommitted work, and see the suite green. Where the framework holds the behavior, the defect is the setting or annotation that turns it on; with none, the test stays as it is.
4. **Green** — write minimum code to pass.
5. **Refactor** — clean up the code and its tests, keep tests green. Change one side at a time: the code under unchanged tests, then the tests over unchanged code. Read the new test beside the slice's other tests, in every file. Repeats become rows of one table. A rule proven at its owner leaves the client's suite, except the one assertion that shows its result is used. A test of the slice goes where the tests that stay, at its layer or a lower one, fail for every defect it catches. Removing it then improves the suite as much as adding a missing one (the testing brief's § The Cost of a Test). An older test goes only when a slice test replaces it. In any step, the only proof of a criterion, an edge case, a decision path, a security refusal or a connection stays. State in one transcript line what was cleaned up, or why nothing needed it; a removed test is named there with the tests that cover its defects. The refactor step is where an agent under-delivers, and the line keeps it deliberate.
6. **Next cycle** — return to step 2.

### Fast inner-loop verification (optional)

When your toolchain provides an IDE semantic oracle, use it between cycles for a fast inspection pre-check instead of a full build every iteration, and to ground a Refactor's "matches the existing pattern" decision by resolving the neighbor rather than recalling it. The oracle reads and inspects; it does not compile — the toolchain gate does that. The inspection pre-check is optional, but the pattern decision is not: when an oracle is connected, a "reuses pattern X" / "matches the existing pattern" justification **must cite the symbol-resolution call** that resolves the neighbor — without an oracle, cite the grep and label it the weaker basis. Accelerator only otherwise: tests and the canonical quality gate (`code-quality-gate`) are unchanged. Where a stack provides oracle mechanics, they live in that stack's IDE-oracle skill.

## Self-Review Pass

After the last TDD cycle, run the pass in this order:

1. Run `python3 scripts/agent-team/grading.py conventions-map` as its own command, chained to nothing and piped through nothing, and read its whole output. A shortened listing hides the rows the walk works from.
2. Run the rest of the final gate (`code-quality-gate` skill § Required Checks).
3. Walk the nine clauses below against the diff, with the listing in context, then the Test-Conventions Walk.
4. Walk every row the listing prints. Fix each row that breaks a brief rule, or record why it stands (step 6). A compliant row needs no answer. An exit of 0 says the listing ran, never that its rows pass.
5. After any fix, re-run the gate, the listing included, and walk its new rows the same way. `build-pass` follows a green run on the walked tree.
6. Name each rule-breaking row left standing, with its reason, in `.scratch/escalations.md`. The human reads that file (`handoff-routing` § State Files); no reviewer does.

The canonical slug list and the clauses themselves live in [`tdd-principles.md`](tdd-principles.md) (§§ Scope Discipline, Code That Reads Cold, Operationally Honest, Secure by Design). For each clause, ask the question and fix any honest "no":

| Clause | Question |
|---|---|
| `fit-for-purpose` | Anything here that the spec did not ask for? |
| `spec-grounded` | Is every change traceable to a requirement, or am I drifting? |
| `legible-cold` | Would a stranger reading this in two years understand intent without me? Does every function read at one level of abstraction and call only one level down or sideways? Is a condition or computation repeated at sibling sites, in code or a template, written once and referenced? |
| `correct` | Does the code handle every spec case and every listed failure mode? Did a rename or signature change keep every call site, a framework-bound name such as a request parameter included? |
| `tested-as-spec` | Do test names read as the spec? Any tests of implementation detail? Any mocks inside the boundary? Is each rule tested once, at the unit that owns it, never again through a client's suite? Then run the Test-Conventions Walk below. |
| `consistent-with-codebase` | Does the change match neighboring patterns? Any unjustified deviations? Does a matched neighbor break a security law? Then the match is the defect, not the deviation. Does each new decision, mapping, and parse sit where `docs/architecture-principles.md` places it, or did a neighbor's placement win? |
| `operationally-honest` | Do errors carry 3am-debuggable context? Does each path that scales with data fit the § Scale and Load row the design record cites, or did I raise the gap? Is anything hand-written that the standard library or an approved source provides? Does a performance claim name its measurement? |
| `human-maintainable` | Would this still be comfortable to own with the agents turned off? |
| `secure-by-design` | Does any input, boundary, secret, or privilege appear in this diff? If so: does it validate at the boundary, keep secrets out of logs and errors, grant least privilege, and fail closed? Does a request bind into a persisted type whole? Then it binds a request-scoped object or an allow-list instead. |

### Test-Conventions Walk

Every class below is a write-time decision — the right form costs the same keystrokes as the wrong one, and a coverage trace costs one read of the records already in context. Walk the new tests once against these classes as part of the `tested-as-spec` check:

- Each new test holds against [`testing-principles.md`](../../../docs/testing-principles.md), § Language Realization included. The walk takes one test at a time and names the sections that led to a change, or none. A fix round walks the sections it read. A brief that still prescribes test-owned factories binds until it changes (`tested-as-spec`).
- A new framework stub is the double the `design-block` names for that boundary, or a consultation (`tested-as-spec`).
- The brief binds where it speaks: naming school, mocking policy, data tiers, construction. A host file that predates the brief is debt to leave, never a pattern to copy. The brief records such code as a gap against its principle (`derive-briefs` § Defects, gaps, and open questions). New tests match the host file's idiom only where the brief is silent, such as helpers and assertion patterns, and copied setup is renamed to its actual role (`consistent-with-codebase`).
- Comments explain WHY; none narrate what the code or the data already shows. A comment a better name would make redundant is a rename. A doc comment states purpose and never restates a signature; the brief sets its scope (`legible-cold`).
- Every acceptance criterion and edge case the slice owes has a test that proves it; a multi-part case is covered part by part (`tested-as-spec`). Run `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` and work from its rows. Record the coverage trace in the `build-pass`'s `coverage` field (`handoff-append` skill § Build-Pass Coverage Trace). The trace names each criterion with the tests that prove it, and each edge case the map lists with its tests. One test stands under several items only where they overlap (§ TDD Cycle, step 1). An edge case outside the slice carries its reason in place of tests. So does a criterion no test can prove; the reviewer judges that reason, and a test is the rule. The append gate refuses a trace with a gap and names it. Its check is a presence check on the test files' text, never proof that a test runs. The `prd-entry`'s acceptance criteria state the behaviors of the PRD's Done-when bullets, one or more criteria per bullet. A bullet is proven through its criteria, whose tests the trace names. Each test's name states the behavior it proves. A bullet with no criterion, or a criterion with no bullet, is a defect of the requirement, owned by the product-requirements-expert; the implementer invents no test for it.
- Work from every row of the final gate's `python3 scripts/agent-team/grading.py conventions-map` listing (`code-quality-gate` § Required Checks), read in full. Every added comment block is a WHY or a rename. Every raw construction in a test is the type's entry point with named arguments, or a named default. Every literal-bearing test line names its value or declares it irrelevant (`legible-cold`, `tested-as-spec`).
- New domain-facing names use the terms `docs/ubiquitous-language.md` defines (`consistent-with-codebase`).
- Every testable risk the slice's `design-block` names has a test exercising it; a risk with a design-level mitigation instead gets a walk note naming it (`correct`). A workload row the record cites is a walk note naming the chosen form, never a benchmark.

The walk narrows what reviewers find, never what they check. Every class stays on the reviewer checklists, the roster floor is untouched, and reviewers keep reading the change set with fresh eyes. Single-shot on conventions is the goal; the independent review cycle stays load-bearing for everything that needs judgment.

The pass is mandatory because it is where most quality comes from and costs less than a reviewer-driven retry. Its output is the walked listing: every rule-breaking row fixed, or named with its reason in `.scratch/escalations.md`. No record field carries the walk. A reviewer finding the walk would have caught is the implementer's to close in the next round.

## Scoping Pre-Check

Every creator and verifier dispatch — including this one — runs a three-step Scoping Pre-Check before its first edit, finding, or record draft. The `dispatch-start` append is the first tool call, the step-1 reads follow it, and the step-3 decision closes the check:

1. **Read the inbound and the durable memory.** Read the active `prd-entry`, `design-block`, and any `review-feedback` records for the current `req_id`. Read the durable memory the role normally reads (for the feature-implementer that is `docs/system-design.md`, `docs/architecture-principles.md`, `docs/testing-principles.md`, and the files named in `design-block.primary_paths` + `supporting_paths` + `patterns[*].ref`). The two principle briefs are read in full before the first edit of the slice's first dispatch. On a fix round, the sections the findings and the design record cite are read. The fewer-reads bias never applies to them. The ADR directory is outside the read set. The design doc's current-state lines are what the implementer executes from; an ADR is the decision log behind one of them, for humans. The conventions the reviewers hold the change to live in the briefs, not in this skill's summary of them.
2. **Estimate by category.** Break the dispatch down by tool category — reads, edits, bash invocations (the checkpoint gate run included), writes — and sum. Single-digit precision is sufficient; the goal is to catch 3× overruns, not to forecast accurately.
3. **Decide.** Run two independent checks:
   - **Scope (semantic, budget-free).** Does the work span more than one behavior or bounded context? Answer it from the inbound records, *not* from the step-2 estimate — a two-behavior slice is mis-sized even when it would fit the budget. If yes, **stop before the first edit and append a `consultation-request`**; the `dispatch-start` stands and the request closes the dispatch. Target `product-requirements-expert` when the slice itself is too big, `system-design-expert` when the design surface is too broad. The request body names the behaviors driving the re-scope.
   - **Length (effort).** For a single-behavior slice, hold the step-2 estimate and, for every dispatch of two or more cycles, fix the planned checkpoint (§ Partial-Artifact Contract below). Neither is written down; the checkpoint gate run is the trace. If the estimate fits `toolCallBudget`, proceed. If it exceeds `toolCallBudget`, still proceed — a single behavior has nothing to split. The checkpoint's gate run hands off a red tree halfway. A cap hit after a green one is a no-record truncation that continuation recovers from the working tree and the coverage map (`handoff-routing` § Truncation Recovery).

   `toolCallBudget` governs only the length check; the scope check never references it.

The pre-check is prompt-side discipline. There is no runtime enforcement, no transcript line, and no separate record type. The audit trail is the checkpoint gate run in the transcript, `cycles` on the build record, or the `consultation-request` of a scope stop.

## Partial-Artifact Contract

The model cannot count its own tool calls precisely. The contract is therefore **planned-checkpoint**, not running-count. At Scoping Pre-Check time, name one explicit milestone in the cycle sequence where the dispatch checkpoints, regardless of whether the work feels close to done. The checkpoint is the trigger; the model's own tool-call count is not.

**Choosing the checkpoint.** N is the cycle count the derived test list implies: one per planned test. On a re-dispatch N counts the work left, not the slice. It is the criteria and edge cases no test in the working tree proves yet, and any present test the last gate run left red. The coverage map lists the obligations; before the first `build-pass` the working tree shows which are met. On a fix round it is the findings that change behavior. Fix it at the Pre-Check beside the tool estimate. For an N-cycle estimate, set the checkpoint at the end of cycle ⌈N/2⌉. A one-cycle slice names no checkpoint: its final gate is the checkpoint. The checkpoint is fixed before the first edit; its gate run is the trace.

**At the checkpoint, the action is unconditional: run the full quality gate (`code-quality-gate` skill).** Run the stack's formatter first where the gate names one. Green: proceed — no record. The `build-pass` waits for the final gate. The green run establishes that the tree built at the midpoint. The edits after it stay in the tree unrecorded, so a later cap hit is a no-record truncation. The continuation reads the working tree and the coverage map. Red: append the partial-artifact `build-failure` record below with the gate output, then stop. A red check whose gate procedure prescribes its own record (`autofix-audit`, `contracts-sync`, `handoff-log`) appends that record, never a partial. Do not assess "am I close to done" — that assessment is exactly the introspection the contract rejects. A partial handed off over green tests buys nothing but a re-dispatch; one gate run costs less.

**Record shape.** Copy this, fill in the fields, append it via `python3 scripts/agent-team/handoff.py append build-failure` (`handoff-append` skill):

```json
{"type":"build-failure","req_id":"<active req>","author":"feature-implementer","retry":<count>,"partial":true,"failed_check":"<gate step that failed, e.g. test or build>","attempted":"<one-sentence summary of what the dispatch was working on>","cycles":<cycles this dispatch ran>,"error_output":"<gate output, then progress: which tests pass, which files have been edited, which acceptance criteria remain>"}
```

- **`partial: true`** signals a red gate at the planned checkpoint, handed off with its progress. The router treats it as a progress handoff, never as a verdict on the slice. The retry counter still ticks (1 → 2 → 3 → re-triage), so a runaway partial-artifact stream eventually surfaces to the system-design-expert the same way three real failures do.
- **`failed_check`** carries the gate step that failed at the checkpoint.
- **`error_output`** carries the gate output and the progress description; the next dispatch starts from inspectable progress instead of from scratch.

The contract complement to a clean `build-pass` is this partial `build-failure`. Both are first-class outputs of a dispatch; neither is a verdict on the slice.

## Wrong-Shape Slice Abort

The implementer may discover mid-loop that the slice cannot be implemented as triaged — not because the quality gate failed, but because the slice's shape is wrong, the design-block's design does not fit the code, or an external prerequisite is missing. Burning the full 3-retry cycle to surface this is wasteful. The implementer instead appends a `build-failure` record with the `abort_reason` field set, then exits. Build-Failure Recovery (`route`) short-circuits past the retry counter on these records.

**Trigger:** stop and write the abort record when, before completing TDD cycle 2, you have concluded that one of the three abort reasons applies. After cycle 2 the cost of one more retry is comparable to the abort overhead — finish the cycle and let the normal recovery path run.

**The three `abort_reason` values:**

- **`wrong-shape-slice`** — the slice scope is wrong (too big, two unrelated behaviors bundled, or the deliverable surface is mis-identified).
- **`design-mismatch`** — the design-block's `architectural_fit`, `primary_paths`, or `patterns` do not match the codebase as it actually is. Triage was based on stale or wrong information.
- **`prerequisite-missing`** — an external prerequisite (dependency upgrade, schema migration, third-party API change, operator action) blocks the slice.

Where each value routes is owned by `handoff-routing` § Build-Failure Recovery. A fourth value, `prd-mismatch`, belongs to the quality gate's autofix audit (`code-quality-gate` § Autofix Audit Procedure), never to a mid-loop diagnosis — do not use it here.

**Record shape.** Copy this, fill in the fields, append it via `python3 scripts/agent-team/handoff.py append build-failure` (`handoff-append` skill):

```json
{"type":"build-failure","req_id":"<active req>","author":"feature-implementer","retry":<count>,"failed_check":"<gate step not reached, e.g. build>","attempted":"<one-sentence summary of what the dispatch discovered>","error_output":"<diagnosis: why the slice cannot proceed as-is, what specifically blocks it, what re-scoping/re-triaging/escalation should address>","abort_reason":"<wrong-shape-slice | design-mismatch | prerequisite-missing>"}
```

- The `retry` field SHOULD be set to the value it would have on a normal failure, so the retry trail remains coherent. The router ignores it when `abort_reason` is set.
- `error_output` carries the diagnosis (not an error stacktrace) — it is the next dispatch's primary input.
- `partial: true` and `abort_reason` are mutually exclusive — a wrong-shape abort is not a partial-artifact handoff. If both apply (the checkpoint gate is red while the dispatch discovers the slice is wrong-shape), choose `abort_reason` and carry the gate output in `error_output`.

## Document Ownership

Never modify `docs/prd.md`, `docs/system-design.md`, `docs/ubiquitous-language.md`, or `docs/adr/` directly. Route through the owning agent by appending a `consultation-request` targeting them; the owning agent updates durable memory through its `consultation-response` if the discovery warrants crystallizing. The ledger's `consultation-request` records are the log; keep no second one.
