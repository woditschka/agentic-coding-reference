# Producers Check What Reviewers Check

**Status:** Accepted

## Context

A dev sweep, `dev-fe53594b`, ran with the wider review of fix rounds in place and was stopped after 9 of its 15 cells. Of the 7 feature pipelines that finished, 6 drew review findings, 27 in all. None was a behavior bug. Six of the 7 pipelines needed at least one further review round. On the cost per passing run the sweep's five task figures total $24.68 against $19.82 for v0.5.1, 24.5% more, on 9 of 15 cells.

A review sorted the 27 findings into 12 classes. It judged 4 classes "rule clear, simply missed". The rest traced to a rule only the reviewer reads, or to two rules in tension. Five classes hold 14 of the 27 findings:

- A domain term the change introduced had no glossary entry: 4 findings. Only the doc-reviewer reads the coverage check. Neither expert's self-check names it, and no rule says what counts as a term.
- A fact elsewhere in the briefs went stale: 3 findings. Both experts' self-checks re-read only the lines the dispatch wrote, so a stale line elsewhere is out of their scope by construction.
- A line narrated history or provenance: 3 findings. The current-state rule bans dated history, the derived-brief rules mandate a dated `(confirmed <date>)` mark, and no rule says what a requirement the owner stated carries.
- A size in the workload table was read off sample data: 2 findings. The abstraction self-test that catches it is outside the design expert's read set.
- A condition was repeated across sibling sites: 2 findings. The rule's stack hint sits in the code-quality reviewer's checklist; the implementer's self-review asks no such question.

Two rules were also in tension. The design skill told the design expert to add the terms it introduces, while its write scope allowed the glossary only on the foundational path. The glossary rule lets a term resolve only on the human's word, while an unattended run records the owner absent.

The sweep ran on one stack and one fixture of five tasks. Some findings name the fixture's own briefs; correcting those is a fixture change, a separate step.

## Options Considered

1. **Lower what the reviewers check.** Rejected: the quality bar is an invariant.
2. **Preload the `document-writing` skill for both experts.** Rejected: about 6,000 words per expert dispatch, against about 450 for the chosen option across both experts.
3. **Add each reviewer check to the producer's self-check by reference, and settle the two tensions.** Chosen.

## Decision

**A producer checks before handover what its reviewer will check.** The rule sits where the producer reads when it applies, as a reference to its home, never a copy.

- **The self-checks cover the reviewer's checks.** Both experts' self-checks add three: each new term has its entry, the text is current-state prose, and a grep finds facts made stale elsewhere. The design expert's also runs the abstraction self-test.
- **The introducer of a term writes its entry.** The product expert writes requirement terms, the design expert the terms its design introduces, on any dispatch. Any other change to the glossary stays with its steward.
- **An unattended run resolves a term without the human.** The term takes the word the quoted request or decisions use, or the plainest unclaimed word. The entry is written and the term recorded as an open point for the owner.
- **Provenance has one form, the mark.** A mark states how a statement is known and is no history. A requirement the owner stated takes `(confirmed <intake date>)` on a brief that carries marks, and nothing on one without.
- **A workload size is a bound or an order of magnitude,** never a figure read off seed, fixture, or sample data.
- **The implementer's self-review asks the sibling-repetition question.** The stack's hint reaches the implementer where the reviewer already carries it.

One tension is not settled here: a declared test the coverage map marks absent is written, while the test reviewer flags a second test through one equivalence class. [ADR 2026-11-29](2026-11-29-the-requirement-states-intention.md) settles it by taking the test names out of the requirement.

## Consequences

**Positive**

- A finding of these classes costs one edit before handover instead of a review round.
- A term the design introduces gets its entry in the dispatch that introduces it, on every triage path. Before, it cost a review round and a second triage.
- The date rules no longer contradict each other.

**Negative**

- Each expert dispatch reads more: about 260 words for the product expert, 200 for the design expert, 20 for the implementer.
- The classes came from one bench of five tasks on one stack, so the change risks fitting the bench. Each rule is stated as a principle that holds for a project that has never seen it. The acceptance arm reads the whole bar and the cost, not only the finding count.
- The design expert now writes glossary entries the product expert might word otherwise.
- An unattended run's term is an agent's word until the owner confirms it.

## Acceptance

One dev sweep of five tasks, three reps each, read under [`evals/README.md` § Accepting a sweep](../../evals/README.md#accepting-a-sweep). It also passes only when the ledgers hold fewer review findings of the five classes named here per finished feature pipeline than `dev-fe53594b`, 14 in 7.

**Result:** passed. The dev sweep `dev-9f7464e1`, a local arm, ran five tasks at three reps on 2026-11-30. One change followed it: only the design expert's own entry opens a refactor. No bench task takes that path, and a replay of 630 ledgers shows routing unchanged. All 15 runs clear bar 2, and the refusal task refuses in 3 of 3. The five-task cost per passing run totals $21.61 against $19.83 for v0.5.1, 9.0% above, inside the 12% threshold. The judge's median per facet is 4.5, 4, 4 and 5 for design fit, maintainability, test quality and doc fit, against 4, 4, 4 and 5. One task is flagged, not judged: `visit-edit` reads $7.77 against $6.19, inside its own ±27% range. The 12 feature pipelines hold 6 review findings of the five classes, 0.5 per pipeline against 2.0 in `dev-fe53594b`: two glossary entries, one stale line raised twice, one restated count, and no size read off sample data or repeated sibling condition. The classing is by hand.

## Implementation

- `harness/core/.claude/skills/prd-authoring/SKILL.md` — § Ubiquitous Language Discipline (owner absent, who writes an entry, the test for a term) and the self-check.
- `harness/stacks/*/.claude/skills/design-validation/SKILL.md` — the self-check, the workload-size rule, the term row, and the seeding note.
- `harness/stacks/*/.claude/agents/system-design-expert.md`, `harness/stacks/*/.claude/agents/README.md` — the glossary write scope.
- `harness/core/.claude/skills/review-workflow/reference.md` — § Artifact Ownership, the glossary row.
- `harness/core/.claude/skills/document-writing/documentation-standards.md` — § Describe the Current State and § When Editing a Derived Brief.
- `harness/core/.claude/skills/tdd-workflow/SKILL.md` — the `legible-cold` self-review question.
- `harness/stacks/java-spring-boot/.claude/agents/feature-implementer.md` — the stack's hint.
- `harness/core/.claude/skills/doctor/templates/ubiquitous-language.md` — the design expert's line among the consumers.
- `docs/agentic-harness.md`, `harness/core/.claude/skills/handoff-routing/agentic-harness.md`, `docs/harness-project-api.md`, `harness/core/.claude/skills/audit-agents/SKILL.md`, `harness/core/scripts/doctor-expectations.toml` — the glossary ownership lines.
