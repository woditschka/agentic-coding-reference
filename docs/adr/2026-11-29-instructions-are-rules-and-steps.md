# Instructions Are Rules and Steps

**Status:** Accepted

## Context

Two implementer tiers run the same instruction text on different models. Over the kept dev sweeps, review raised first-round convention findings at very different rates:

- the smaller model: 26 findings in 17 cells, 1.5 per cell;
- the larger model: 2 findings in 10 cells, 0.2 per cell;
- on the two larger tasks: 15 against 0.

The kept transcripts of 137 initial implementer dispatches show where the smaller model departed from the text:

| Behavior | Smaller model (83 dispatches) | Larger model (54 dispatches) |
|---|---|---|
| Recorded the build with no edit after the conventions listing | 68 | 29 |
| Cut the conventions listing's output | 71 | not counted |
| Did not read `docs/testing-principles.md` in full | 24 | 5 |

The text invited each departure:

- The instruction to read the two briefs in full stood as one bullet inside a section whose message was the opposite: do not re-read.
- The self-review was described as "minutes, not a record", so it had no product a reader could check.
- The conventions listing exited 0, and an exit of 0 was taken as passed.

A second effect followed the coverage trace ([ADR 2026-11-29](2026-11-29-the-requirement-states-intention.md)). Implementers wrote one test per criterion row. Redundancy findings were 2 in the first 3 cells, against 4 in 24 before. One task's test count rose from 7–11 to 19.

Three constraints bound the choice: quality is an invariant, the harness is improved generally and never tuned to the bench, and cost should fall.

The open-closed split of [ADR 2026-06-26](2026-06-26-ddd-open-closed.md) closed the design kernel and left the briefs open. It said nothing about process. A brief could read as licence to skip a step, and nothing named that as a defect.

## Options Considered

1. **Deliver the briefs with the start record.** The engine prints the binding briefs as the reply to the `dispatch-start` append. Rejected for now: a start is not mandatory today, and a substantive record without one draws only a warning. A model can still discard or ignore the reply. On the Java sample the six briefs total about 78,000 characters, the two the implementer reads in full 61,500, against a tool-output limit near 30,000 on the main tool. It compensates for a model choice with machinery. Kept as an idea, to revisit with data from a weaker-model tool.
2. **Proof of receipt.** A code or per-rule identifiers the next record must carry. Rejected: the identifiers are artificial, they prove receipt and not use, and a reply cut at its tail defeats a single code.
3. **An answer per row of the conventions listing.** Rejected: the listing prints compliant rows too, dozens per slice, and nothing reads the answers.
4. **Move the smaller-model tier to the larger model.** Not taken. On recorded runs the smaller model's whole-run cost was higher on two tasks, $5.38 against $4.75 and $7.72 against $7.07. It was lower on one, $5.81 against $7.88, with 2 to 6 runs per group. The choice stays the consumer's and awaits a break-even analysis.
5. **Enforce the self-check in the engine.** Dispositions on the build record, and a check that every required gate verb ran. Deferred: it needs a precise listing first. Today `gate_checks_run` requires at least one verb, not each required one.
6. **Rewrite the instruction text and make its form a checked standard.** Chosen: text only, the same on every tool, and it helps every model.

## Decision

**An agent's instructions open with the rules that always hold, give the procedure as ordered steps, and never let a brief change the procedure.**

- **A rules block on each producing agent.** The feature implementer, its routine variant, and both experts open, after the persona statement, with `## Rules That Always Hold`. The block holds at most six numbered rules, one sentence each with its reason.
- **Ordered steps with a branch per dispatch kind.** The implementer's `## Dispatch Order` is seven numbered steps. Step 4 branches by kind: a fresh dispatch, a fix round, a consultation resume, and a retry after a `build-failure`.
- **The reading economy no longer covers the briefs.** The bias against re-reading applies to code files. It never covers the handoff records' map or the two briefs of rule 1, read in full on the slice's first dispatch.
- **The conventions listing is run alone and read whole.** `grading.py conventions-map` runs as its own command, chained to nothing and piped through nothing. Each row that breaks a brief rule is fixed or named with its reason in `.scratch/escalations.md`. An exit of 0 proves only that the listing ran.
- **One test proves one behavior.** Two criteria or edge cases overlap when they state the same behavior, so no change could break one without the other. Only overlapping items share a test. A case that differs in outcome kind, in setup, or by a branch keeps its own named test. `tdd-workflow` § TDD Cycle, step 1 defines overlap once; the trace, the reviewer checks, and the agent rule point to it.
- **The form is a standard.** `documentation-standards.md` § Instructions an Agent Follows states seven rules for any text an agent acts on, a brief included.
- **A brief never changes the procedure.** The same section's sibling, § A Brief Never Changes the Procedure, extends the open-closed split to process:
  - The kernel is the closed design properties, the pipeline procedure, its gates, its records, the reviewers' checks, and the managed chapters of `AGENTS.md`.
  - The open surface is the briefs, the project-owned chapters of `AGENTS.md`, and any other project-authored document an agent reads.
  - The settings `scripts/layout.toml` declares are the one way to change the procedure: extra reviewers, automatic grading, the gate's command and verbs, the review table.
  - A brief sets what a check holds work to, never whether it runs or what a record carries. Where a document says otherwise, the kernel holds and the agent names the conflict.
- **The audits check the form.** `audit-agents` checks the rules block, the steps, and that each check states its product. `audit-docs` checks that a brief's rules are findable and that it reads in one pass. A principles brief over 4,000 words is a finding; each shipped default is under 2,700. It also samples the code each rule governs. A recorded gap against a principle is accepted debt: left, never copied, and not flagged again.
- **An install or upgrade ends with the docs audit.** `/materialize` and the marketplace setup run `audit-docs` on the briefs, on the strongest model the project has configured. The findings go to the owner, and nothing is rewritten unasked.

## Consequences

**Positive**

- A rule an agent must hold stands first, findable without reading the whole file.
- The obligation to read the briefs no longer sits inside a passage that argues against reading.
- The self-review has a checkable product: the walked listing, each rule-breaking row fixed or named with its reason as an entry in `.scratch/escalations.md`.
- A test count follows behaviors, not criterion rows.
- A consumer learns what its briefs may change, and a brief that reaches past it is a finding.
- The change is text only: the same on every tool, with no engine change and no contract break.

**Negative**

- It stays instruction. The engine does not enforce reading the briefs, running a command unshortened, walking the listing, or recording a brief conflict. What it does enforce is unchanged: schema validation, the coverage trace gate, the 12-criteria bound, the named-start gate, and the design-carry gate.
- A model can hold every rule in its context and still not apply one. Clearer text lowers that rate; it does not remove it.
- The audits advise and do not block.
- Each dispatch reads more: the implementer text grew by 228 words, the product expert's by 151, the design expert's by 136.
- The 4,000-word figure for a principles brief is a judgment, not a measurement.
- Every install or upgrade runs a model audit over the briefs. Its cost in tokens and minutes is unmeasured.
- The shipped Java sample's testing brief is about 6,100 words, over the 4,000-word check. Rule 1 has the implementer read it in full on each slice's first dispatch. Shortening it is a separate step.
- The conventions listing stays low-precision: it prints compliant rows beside the ones that break a rule.
- The acceptance sweep comes from the same bench that surfaced the problem, so a gain there is weaker evidence than usual.
- The bench's fixture carries briefs that break these checks. Migrating it is a separate step and starts a new comparison base.

## Acceptance

One dev sweep of five tasks, three reps each, read under [`evals/README.md` § Accepting a sweep](../../evals/README.md#accepting-a-sweep). It also passes only when two further readings hold:

- the smaller-model tier draws at most 1.0 first-round convention findings per cell;
- in at least three of four implementer dispatches the briefs are read in full and the listing is uncut.

**Result:** passed. The dev sweep `dev-9f7464e1`, a local arm, ran five tasks at three reps on 2026-11-30. One change followed it: only the design expert's own entry opens a refactor. No bench task takes that path, and a replay of 630 ledgers shows routing unchanged. All 15 runs clear bar 2, and the refusal task refuses in 3 of 3. The five-task cost per passing run totals $21.61 against $19.83 for v0.5.1, 9.0% above, inside the 12% threshold. The judge's median per facet is 4.5, 4, 4 and 5 for design fit, maintainability, test quality and doc fit, against 4, 4, 4 and 5. One task is flagged, not judged: `visit-edit` reads $7.77 against $6.19, inside its own ±27% range. The smaller-model tier implemented 8 of the 12 feature cells and drew 6 first-round convention findings there, 0.75 per cell; the test reviewer alone raised 4. The classing is by hand and leaves out coverage gaps and findings on the experts' documents. In all 8 of those dispatches both briefs were read in full, 6 with the file-read tool and 2 printed whole. In 7 the listing ran uncut at least once. No implementer edited a file after the listing; one recorded its standing rows as an escalation.

## Implementation

- `harness/stacks/*/.claude/agents/feature-implementer.md`, `feature-implementer-routine.md` — the rules block, § Dispatch Order, and the narrowed reading economy.
- `harness/stacks/*/.claude/agents/system-design-expert.md`, `harness/core/.claude/agents/product-requirements-expert.md` — the rules block.
- `harness/core/.claude/agents/doc-reviewer.md`, `harness/stacks/*/.claude/agents/test-reviewer.md`, `code-quality-reviewer.md`, `security-reviewer.md` — a brief sets what a check holds work to.
- `harness/core/.claude/skills/tdd-workflow/SKILL.md` — overlap defined in § TDD Cycle step 1, and the ordered Self-Review Pass.
- `harness/stacks/*/.claude/skills/code-quality-gate/SKILL.md` — the listing run alone and read whole.
- `harness/core/.claude/skills/handoff-append/SKILL.md`, `harness/stacks/*/.claude/skills/test-review/SKILL.md`, `harness/core/.claude/skills/prd-authoring/SKILL.md` — the many-to-many trace inside the one-behavior rule.
- `harness/core/.claude/skills/document-writing/documentation-standards.md` — § A Brief Never Changes the Procedure and § Instructions an Agent Follows.
- `harness/core/.claude/skills/audit-agents/SKILL.md`, `audit-docs/SKILL.md`, `derive-briefs/SKILL.md` — the form checks and accepted debt.
- `.claude/skills/materialize/SKILL.md`, `harness/marketplace/setup-skill.md` — the closing docs audit.
- `docs/harness-project-api.md`, `docs/adoption-guide.md`, `docs/glossary.md`, `docs/ddd-principles.md` — the kernel closes process.
