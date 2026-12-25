# The Design Expert Keeps the README and the Member Designs

**Status:** Accepted

## Context

Two kinds of document had no owning agent.

- **`README.md`.** No write scope named it. The implementer may not write documentation, and the design expert's scope named `docs/system-design.md` and `docs/adr/` alone.
- **A workspace member's documents.** A member holds its module design and module decisions ([2026-09-13](2026-09-13-product-workspace-with-member-modules.md)). The design expert's scope ended at the umbrella.

The routing engine sent a review finding on either to the implementer, which may not edit it. Three builds of one bookstore feature, on 2026-12-24 and 2026-12-25, each stopped there. The documentation reviewer reported two README lines and two module designs that the change had made stale. The pipeline then asked the human who should edit them. In each build the reviewer's finding already held the wording, and the wording decided nothing new.

A stop of this kind hands the human a decision the harness can settle. The sample is one feature in one project; the gap itself is in the write scopes every project receives.

## Options Considered

1. **The implementer writes them.** No extra dispatch. The implementer then writes design statements, and the rule that it writes source alone goes.
2. **A separate documentation writer.** One more agent and one more dispatch for a few lines per feature.
3. **The design expert writes them, on every finding.** Every `design-block` goes to the implementer next, so two changed README lines cost a design dispatch, an implementer dispatch and a gate run.
4. **The design expert owns them, and root applies a ready fix.**

## Decision

Option 4.

- **The design expert owns `README.md`, and a member's `README.md`, `docs/system-design.md` and `docs/adr/`.** It updates them in the dispatch that changes the design, so the review finds nothing stale.
- **Root applies an `autofix` finding on these files**, under the rules that hold for the design doc: literal text, five lines, 200 characters, one file, a `design-doc-autofix` record, and the design expert's audit.
- **A README takes one more category, `restatement`.** The fix copies a fact the design doc or a contract file records, and the finding quotes that line. A member's module design takes no restatement.
- **Every other finding on these files routes to the design expert.**
- **The implementer's scope is unchanged.** Its text names `README.md` beside `docs/`.

## Consequences

**Positive**

- A stale README line is fixed in the review round by root, and no owner is dispatched for it.
- A stale module design is fixed inside the review loop, with no question to the human.

**Negative**

- Root applies content, not only mechanics, to a README. Root checks that the quoted source line exists and that a member's path is declared. The gate's audit checks the declared member again and counts the size from the content.
- A round of ready fixes alone runs no gate. The audit reads their records when the gate next runs for a feature (`verify --feature`); a plain `verify` before a commit does not. The design expert judges a fix only at a later dispatch on the same ledger, and a new feature clears the ledger. The doc reviewer's quoted line, root's check of it and the commit's diff then stand alone.
- A README fix over five lines costs the design expert's dispatch, where the implementer's fix round took it before.
- A finding that needs the design expert still costs its dispatch and the implementer dispatch that follows every `design-block`.
- The design expert writes into member repositories. The directory grants a workspace already carries cover it; no grant is added.
- Direct-edit detection reads the umbrella's `docs/system-design.md` and `docs/adr/` alone. An edit to a README or a member document is not held to a record.
- More workspace wording ships to a single repository: the design expert's write scope, the autofix protocol and the ownership tables. The 2026-09-13 record counted two clauses; `docs/product-workspace.md` names the set.
- Other documents keep the old route. A README below a root, a member's brief, and a member nested deeper than a sibling folder still go to the implementer.

## Implementation

- `harness/core/scripts/agent-team/handoff/findings.py`: `finding_owner` and the two path patterns. `handoff/autofix.py`: the eligible paths and the `restatement` category. Tests beside both.
- `harness/core/schemas/scratch/design-doc-autofix.schema.json` and `review-feedback.schema.json`.
- `harness/stacks/<stack>/.claude/agents/system-design-expert.md`, `feature-implementer.md` and `README.md`; the `design-validation` skill's pipeline contract and autofix audit.
- `harness/core/.claude/skills/document-writing/autofix-protocol.md`, `review-workflow/reference.md`, `handoff-routing/SKILL.md`.
- `docs/agentic-harness.md` with its installed copy, and `docs/product-workspace.md`.
