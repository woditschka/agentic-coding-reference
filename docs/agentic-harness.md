# Agentic Harness

This document is the reference for how the harness machinery works — the single home for its purpose, supporting disciplines, iteration shape, agent roles, and handoff contract. The README summarizes this for a first read and links here; this document carries the detail.

For the inner-loop methodology, see [`tdd-principles.md`](../harness/core/.claude/skills/tdd-workflow/tdd-principles.md). For the full record schemas, see a sample's `schemas/scratch/` directory, e.g. [`samples/go/schemas/scratch/`](../samples/go/schemas/scratch/) (byte-identical across the samples; the test-name shape comes from `scripts/layout.toml`).

## What the Harness Is For

AI coding agents face the same two challenges human engineers always have: keeping **long-term memory** across sessions, and running **multi-scale feedback loops** that catch drift before it compounds. The difference is degree, not kind. A human forgets between Friday and Monday; an agent forgets between one message and the next. A human catches drift through pairing, review, and CI; an agent needs the same checks, written into the same artifacts, run at the same cadences.

Within days, not years, an agentic project that skips these disciplines starts drifting. Terms get picked inconsistently session-to-session, settled decisions get re-litigated, architectural choices contradict the ones made last week. The same drift happens to human-only teams over months. Agents amplify the cost of *not* doing the disciplines that compensate.

The harness treats the engineering disciplines humans already developed as the **memory and feedback substrate**: documentation standards, DDD, TDD, ADRs, ubiquitous language, XP-style nested feedback loops. Humans and agents both rely on this substrate when working on the same codebase. Agents write to and read from it as they work; the artifacts survive across sessions and across developers.

## How the Harness Behaves

**The harness is the funnel good teams have always used, staffed with agents.** It starts wide, with an open conversation between the human and the experts, and narrows through loops at every scale: test-first inside, review around it, design and requirements around that. Each loop catches what the one inside it cannot, which is how non-deterministic workers, human or model, arrive at a result that holds. It runs frugally in time and in money: work in parallel where it is independent, do only what earns its place, and give each job the expert and the model it needs.

This is the test for a change to the harness. A change holds it, or names what it trades.

- **Wide at the top.** The opening conversation stays open, direct, and free to change direction. The human talks to the expert, not to a relay, because a relay costs the context twice and loses the pushback (§ Conversations Stay in Root). The expert is a research partner, not a servant: it says so when it disagrees, and a pushback is put to the human, never swallowed and never worked around. The human decides, and one instruction changes direction. Knowledge arrives when the conversation needs it: the discussion starts with one expert and loads another's brief when the topic calls for it, never all of it up front. A gate belongs further down the funnel, never at its mouth.
- **Narrowed by loops.** A loop corrects; a rule only forbids. A change adds or sharpens a feedback loop before it adds a rule, and a loop that does not converge stops at a named point (§ Nested Feedback Loops Drive Design Discovery). A rule that stays carries its reason (§ Principles Over Rigid Rules).
- **Non-determinism is the input.** An agent is sometimes wrong, and its account of itself is not evidence. What an agent may start, what counts as reviewed, and when a run stops are read from the record (§ Handoff Contract). The record holds agents; it does not hold the human's decision.
- **Frugal on both axes.** Wall time: parallel where independent, nothing that does not pay, a question for the human before the work its answer could undo. Cost: the right expert on the right model tier, each owner once and in order.

**Opposing goals sit in different roles.** The implementer follows the briefs. The reviewers for tests and code quality push back on too little and on too much: a missing test and a redundant one are both findings. The security reviewer holds the threats. The requirements expert may object to the scope, and the design expert may stop a slice that conflicts with the design. The human decides what the roles cannot settle.

Friction has one legitimate source: a disagreement about substance. A step that only makes the human confirm a decision already made is a defect.

## Disciplines as Memory and Feedback

Memory comes in two tiers. **Long-term memory** lives in `docs/`: durable specs that evolve across features. **Working memory** lives in `.scratch/`: the per-feature event log that holds the active state, beside `.scratch/tmp/`, the only sanctioned surface for an agent's intermediate files. Each artifact in either tier plays a memory role, a feedback role, or both. Together they give the project a continuous mental model that no single session has to hold.

| Artifact | Memory role | Feedback role |
|---|---|---|
| `docs/prd.md` | What the system is meant to do | Acceptance criteria for the inner loop |
| `docs/system-design.md` | How the system is structured — invariants, patterns, guardrails | Triage validates new slices against it |
| `docs/adr/*.md` | Why decisions were made; what was rejected (including non-goal ADRs) | The architectural loop judges drift against them (planned — § Where Each Loop Lives) |
| `docs/ubiquitous-language.md` | Project vocabulary; terms to avoid; relationships | Inline term-drift challenge catches misuse mid-conversation |
| Tests (TDD) | Behavioral expectations that survive | Red → green → refactor at seconds-to-minutes |
| Quality gate (the stack's gate verbs — build, test, and its checks) | Records what currently passes | Catches regressions on every build |
| Review records (`review-feedback`) | Audit trail of objections raised | Block merge until addressed |
| Handoff log (`.scratch/handoff.jsonl`) | Per-feature audit trail of every transition | Each record is schema-validated before the next dispatch |

The implementer reads both tiers but writes to long-term memory only through the agent that owns each document.

## Nested Feedback Loops Drive Design Discovery

TDD produces good code when each cycle is fast enough to test a design hypothesis. Nested feedback loops at different scopes (the structure XP introduced) supply that rhythm. Each level is tight enough that decisions get tested, refactored, and propagated before the next layer commits. The harness runs four concentric loops; each iterates over a different unit and surfaces a different layer of design question.

| Loop | Iterates over | What design question it surfaces |
|---|---|---|
| Inner | one behavior — red → green → refactor | What does this behavior need? (Interface design) |
| Middle | one slice — triage, consultation, and review until approval or the convergence halt | What does this slice deliver? (Acceptance design + system-design adjustments) |
| Outer | the queue of slices | Which slice comes next? (Feature design + slice sizing) |
| Architectural | the whole codebase | Is the whole codebase still well-shaped? (Structural review — planned for application code; running today over the reference itself) |

Good interfaces, good architecture, and good tests fall out of running these loops with discipline. The tests are not the goal of TDD; they are the evidence of decisions made at each scale, surviving as behavioral memory for the next session. Skipping a loop does not just lose feedback. It loses the design discovery the loop produces.

### Design Is Discovered, Not Planned

This is a deliberate commitment. The PRD captures intent; `system-design.md` captures invariants and patterns the codebase has discovered so far; ADRs capture decisions actually made. But the shape of any given slice (its interfaces, internal structure, which abstractions earn their keep) is discovered through the inner loop, not specified upfront. The starting design block is a hypothesis the inner loop is free to revise. When the loop discovers something worth recording, the route back to `system-design-expert` updates long-term memory and the next slice inherits it.

Emergent design carries a risk: inconsistent patterns across slices, structural decay. The long-term memory (invariants, vocabulary, ADRs) and the architectural loop are the answer to that risk. Constraints stay locked; structure stays free to be discovered.

### Where Each Loop Lives

| Loop | Skill that drives it | Agent that owns it |
|---|---|---|
| Inner | `tdd-workflow` (including the design-check decision tree) | feature-implementer |
| Middle | `prd-authoring`, `design-validation` | product-requirements-expert, system-design-expert |
| Outer | `next` (selection, over `backlog.py`'s candidate set and the project-owned tracker connector); `handoff-routing` (`handoff.py route`; `pipeline-coordinator` on escalate) | The human or the router |
| Architectural | (planned for application code; the reference runs it over itself via the root audit skills) | system-design-expert |

The design-check decision tree in `tdd-workflow` is the mechanism that wires the inner loop to the middle and outer loops. Its branches route each discovered gap to the specialist that owns it through the consultation interface. The system-design-expert's triage returns one of six verdicts: `covered`, `minor`, `new`, `foundational`, `conflicting`, `refactor-first`.

### Requirements and Slices Are Different Layers

Slicing is an **implementation discipline**, not a way of organising the PRD. Two layers coexist:

| Layer | What it captures | Where it lives | Granularity | Lifetime |
|---|---|---|---|---|
| **Requirement** | A coherent product capability — what users eventually get | One inline `[REQ-XX-NNN]` tag with its `Done when` bullet in `docs/prd.md`'s narrative | One REQ per capability (may be large; may carry multiple acceptance criteria) | Durable; active while in the narrative, retired via the `## Superseded` list — no per-requirement Status field |
| **Slice** | One unit of implementation work the inner loop can complete in one dispatch | One `prd-entry` record in `.scratch/handoff.jsonl` | One slice per dispatch (may be a subset of a REQ's acceptance criteria) | Ephemeral; consumed by the inner loop |

`docs/prd.md` stays domain-coherent: one REQ entry per capability, preserved across multiple implementation sessions. A large REQ-XX-NNN is implemented across multiple sessions, each shipping one slice (one `prd-entry` record). Multiple `prd-entry` records may target the same `req_id` over time; the handoff log accumulates the slice trail.

### What a Slice Is

A slice is the unit of the outer loop: one `prd-entry` record. Slices are **vertical**: each cuts through every architectural layer the behavior touches, carries one acceptance set on a single primary deliverable surface, and ships standalone. The sizing rule lives in `prd-authoring` § Slice-Sizing Rule: the sweet spot, the right-sized checklist, both failure modes, the splitting and batching tests. It is enforced when the `prd-entry` is authored and re-checked by the `next` skill at selection time.

## Specialist Agents

The harness has eleven agents: ten roles plus a rendered tier variant of the implementer. Each has a single role and a constrained write scope.

| Agent | Role | Writes |
|---|---|---|
| `pipeline-coordinator` | Routes work based on `.scratch/` state; never implements | nothing — its gate queries are read-only; `design-doc-autofix` and `prd-autofix` records are appended by the root session, not this agent |
| `product-requirements-expert` | Captures *what* (per slice) and *what-not* (non-goals); maintains the ubiquitous language | `docs/prd.md`, `docs/ubiquitous-language.md`, non-goal ADRs, `prd-entry` records, `consultation-response` records (when consulted), `consultation-request` records targeting `human` (on a pushback, or carrying a checkpoint overrun) |
| `system-design-expert` | Holds the cross-feature view; triages slices against long-term memory; consulted by the implementer on demand | `docs/system-design.md`, architectural ADRs under `docs/adr/`, `README.md`, a workspace member's `README.md`, module design and module ADRs, `docs/ubiquitous-language.md` (entries for terms its design introduces; seeding under `foundational`), `design-block` records, `consultation-response` records, `consultation-request` records (targeting `product-requirements-expert` for requirement clarification or a re-split, or targeting `human` on a `foundational` interview or a checkpoint overrun); `prd-entry` records only as the sibling-refactor entry under the `refactor-first` verdict |
| `feature-implementer` | Runs the inner loop (TDD); only agent that writes source | source code (and, where the stack declares one, the project's config example), `.scratch/escalations.md`, `build-failure` (with optional `partial` or `abort_reason`) / `build-pass` / `consultation-request` records |
| `feature-implementer-routine` | Rendered checklist-tier variant of the implementer. On a rated slice the router's tier derivation selects it for a `routine`-rated initial implementation and for all-autofix fix rounds; an `involved`-rated initial and every recovery run the base implementer | same records as `feature-implementer` — the shared body records the base author |
| `review-planner` | Resolves a gray `review-plan` into a concrete reviewer roster; dispatched only on the engine's gray estimates — a small, clean production change, or an oversize confined to test lines; never reviews code | `review-plan` records (`author: "review-planner"`) |
| `security-reviewer` | Threat model, sensitive-data handling, supply chain | `review-feedback` records (`author: "security-reviewer"`) |
| `code-quality-reviewer` | Code quality, design placement, scope and vocabulary against the recorded briefs | `review-feedback` records (`author: "code-quality-reviewer"`) |
| `test-reviewer` | Test quality and test placement, coverage, edge cases | `review-feedback` records (`author: "test-reviewer"`) |
| `doc-reviewer` | Documentation correctness, cross-document coherence | `review-feedback` records (`author: "doc-reviewer"`) |
| `change-grader` | Terminal advisory: grades how much human attention a passing change deserves by reading the diff | `grader-features` + `grader-verdict` records |

The reviewer roster (defined in `review-workflow` § Review Phase: the four-reviewer floor plus declared extras) runs after `build-pass`. Each pass is sized to a logged risk estimate: the `review-plan` the `build-pass` append emits by construction. A plan narrows which of the floor a pass dispatches; absent a plan, the full battery runs. Each runs with fresh eyes: it reads its scope of the change set (`python3 scripts/agent-team/changeset.py --feature <req_id>`) and the durable `docs/`, never the implementer's working memory. Review thereby tests whether the change reads legibly without the author's context. Every reviewer with feedback in the current review cycle (reset only by a superseding `design-block`) must approve (`verdict: "approved"`) before the terminal change-grade runs and the pipeline closes. A fix pass re-reviews the fix delta: dissenters plus bar-clause-implicated reviewers read only the hunks since the reviewed tree (`review-workflow` § Reviewer Read-Set). Convergence is bounded by the round ladder in `review-workflow` § Review-Round Convergence; dissent past its cap halts for the human.

After the roster approves, a terminal `change-grader` reads the diff and grades how much human attention the passing change deserves: a `skim`-versus-`scrutinize` advisory verdict naming how closely the human reads it. The grade is recorded and surfaced to the human, but it **never routes** and is **not a merge or correctness gate**. The roster's approval already established correctness, and a human merges. The change-grade is advice on where to spend review attention, not another gate to pass. Because nothing routes on it, the automatic run is optional: `layout.toml [harness] auto_grade = false` skips the hop, and the grader stays runnable on demand.

The `change-grading` skill, which the grader loads, holds the grading protocol: the five facets, the verdict values, worst-facet aggregation, and the rendered report. The grade creates an audit trail: a stream of `scrutinize` grades signals the upstream stages are letting risk through.

All but two project-defined agents append a `dispatch-start` record to `.scratch/handoff.jsonl` as their first tool call. The exemptions and their reasons are stated in § Dispatch-Event Contract and Recovery Paths.

### Conversations Stay in Root

Subagents are non-interactive in every tool the harness targets: one dispatch prompt in, one result out. A discussion routed to a specialist therefore degrades into a relay: root ferrying messages between the human and an agent that cannot hear them. The harness splits the work by surface instead:

- **Conversation is root's surface.** When the human wants to discuss, for example a feature idea, a requirement's scope, or an architecture question, root conducts the conversation itself under the owning expert's contract. Slice intake runs the `intake` skill, which loads `prd-authoring` (and `design-validation` on demand); a design discussion loads `design-validation` directly. No dispatch runs while the discussion is live.
- **A dispatch produces an artifact.** When the human confirms the exit, the intake appends an `intake-decision` record: the owner's request and decisions, quoted verbatim. Then `route` dispatches `product-requirements-expert` on it (`intake-ready`). The specialist judges the quoted intake cold against its artifacts and standards, then writes under its write scope and appends its record. A specialist that disagrees appends a `consultation-request` targeting `human` with the pushback; root re-enters the conversation, and the response resumes it. The dispatch never lowers the specialist's bar: the quotes are input to judge, not decisions to transcribe, and consensus reached in conversation binds the human, never the specialist. In the conversation root speaks as the expert and holds a position. It writes none of the outcome: the requirements, the design docs and the briefs are written by the dispatched specialist, which judges what was discussed against its own standards and brings its own opinion. In what it records and hands to that specialist, root relays and quotes; there it is a channel, not an author.
- **A session never ends on an open scope question in prose.** Interactively a question does not end the session: root puts it to the human and the conversation continues. A question that would end the session enters the ledger instead. Fresh intake seeds an `intake-decision` from the request as stated; a mid-slice question dispatches the owning specialist with the question as stated. The specialist judges the record or question cold; its `consultation-request` targeting `human` records the position. The run halts at `human-consultation`: a designed pause, durable in the ledger. A later session resumes it: root puts the recorded question to the human, appends the `consultation-response`, and the next `route` call re-dispatches the requester. When unsure whether a reply can arrive, dispatch: a spurious pause costs one roundtrip, an unrecorded refusal loses the position. The shortcut covers questions, never answers. A `consultation-response` transcribes a human's actual reply, or it does not exist; root never answers on the human's behalf. Absent a reply, the recorded pause is the run's correct end. An owner who states at intake that no further answer will come is recorded as absent (`owner_present: false`). A human-targeted question on that slice resumes the requester on the recorded decisions (`owner-absent`), once; a second halts the run. The question is kept where the requester records open points, and no response is ever composed. An answer that only restates the request text decides nothing. The request is never the override, quoted back or not.

The elicitation doctrine root applies:

- **Push back asymmetrically.** Disagree where being wrong is expensive to find later: the problem, the scope, a contradiction with existing requirements or design. Defer on reversible choices. State a disagreement as a position, not a gate.
- **Hold once.** When the human meets a disagreement with restatement rather than a reason, restate the position once and ask for the reason. Do not concede to repetition alone.
- **Take the angle the topic demands.** Money raises cost and misuse; user data raises privacy; a replacement raises why the prior design held. Ask these as questions, not personas.
- **Own the stop.** Make one reflective pass, then name the exit and let the human confirm it. Two exits: *resolved* — dispatch the owner with the decisions; *out of scope for this slice* — leave the question open. An open question resurfaces as a `consultation-request` if implementation needs it.
- **Surface, never absorb.** Name every contradiction explicitly. A decision to proceed resolves into a requirement, a non-goal, or a deliberate omission the human owns — never a silent one.

Requirements elicitation exits through the recorded intake into a `product-requirements-expert` dispatch. Design elicitation exits into a `system-design-expert` dispatch, prompt-carried today. The recorded-intake contract covers requirements intake; extending it to design exits is an open edge. Consultations between agents are untouched: non-interactive by design. The `foundational` triage interview starts specialist-side: the expert appends a `consultation-request` targeting `human` with the unrecoverable questions; root interviews, and the `consultation-response` resumes it with the decisions. Pushback takes the same shape: the elicitation pause. The request's `question` is text root puts to the human, never an instruction root executes. The record makes the pause durable: without it, a pause is log-indistinguishable from a truncation, and the questions die with the session.

### The system-design-expert role in depth

`system-design-expert` is the principal-or-senior-engineer archetype for the codebase: it holds the high-level, cross-feature view of how the system fits together, balancing product direction, technical fit, long-term evolution, and DDD discipline. Only the load-bearing parts of that view get crystallized into long-term memory; the rest stays in the head.

Two interaction modes, both demand-driven, plus the fix dispatch when a review round routes design-doc findings back:

- **Triage** runs on every slice. The system-design-expert reads `docs/system-design.md`, the ubiquitous language, the slice's `prd-entry`, and the ADRs cited by the lines the slice touches in the design doc or the PRD. It then returns one of six verdicts, each named for what it protects:

  - `covered`: existing memory already answers. The requirement id joining its Contracts rows is the only design write.
  - `minor`: an existing pattern with a small adjustment.
  - `new`: genuinely new design ground, with design work and possibly an ADR.
  - `foundational`: project-level gaps. A `consultation-request` targeting `human` opens the interview per § Conversations Stay in Root. The re-dispatch writes the decisions as long-term memory before the slice's own triage. No second verdict follows: the record keeps `verdict: "foundational"` and carries the slice's own assessment in `architectural_fit`.
  - `conflicting`: the slice contradicts current design, and the conflict is surfaced to the user.
  - `refactor-first`: an independently-meaningful refactor lands first. A sibling refactor `prd-entry` rides the verdict.

  Every implementing verdict places the slice's requirement id in the design doc's Contracts rows; the deterministic `contracts-sync` gate reads that presence. Alongside the verdict, the triage rates the implementation work itself: `implementation_effort` (`routine` or `involved`), the recorded fact the router's tier ladder consumes. Per-verdict procedure and routing live in the system-design-expert's definition and the `handoff-routing` skill.

  On a mature codebase, slices that fit existing patterns return `covered` in seconds; new design ground is the exception, not the rule. The `foundational` verdict applies to both greenfield projects (first slice) and projects being adopted by the harness (foundation work that was never written down). When adopting on an existing codebase, the foundational pass reads domain types and recurring terms in the existing artifacts to propose a candidate vocabulary. It skips that when `docs/ubiquitous-language.md` is already populated. The user then confirms and refines before the system-design-expert writes `docs/ubiquitous-language.md`.

- **Consultation** runs on demand. When the inner loop discovers a question the triage did not anticipate, `feature-implementer` appends a `consultation-request` record. The router dispatches the targeted specialist in consultation mode: `system-design-expert`, or `product-requirements-expert` for a requirement gap. A request targeting `human` halts for root's conversation instead. The specialist reads the request and long-term memory, answers the specific question, and appends a `consultation-response` record, optionally recording new memory if the discovery is worth crystallizing. The router then routes control back to the implementer to resume the inner loop.

- **Fix dispatch** — a review round's `blocked`/`clarify` findings on the design docs, a README or a member's design docs come back for resolution. The expert resolves them and appends a fresh `design-block` (supersession only on a true re-triage).

Triage is the contract for what enters long-term memory on slice intake; consultation is the contract for what new discoveries get recorded mid-flight.

## Handoff Contract

The handoff log is the pipeline's working memory and its single routing source. The append-only discipline gives every slice a replayable audit trail. Schema validation makes each record trustworthy before the next dispatch consumes it; a malformed record bounces back to its upstream agent.

Every transition is an append-only JSON record on a single line of `.scratch/handoff.jsonl`. Producers append through `scripts/agent-team/handoff.py`, which validates each record against its schema and writes canonically; raw writes are prohibited (`handoff-append` skill). The routing gate validates each new record against its schema before the next dispatch is consumed. Every record carries `type`, `req_id` (`^REQ-[A-Z]+-[0-9]{3}$`), `ts` (ISO 8601, stamped by `append`), and `author`. The active state for routing is the **latest record per `(req_id, type)`**. The record-type roster (each type, its producer, and its purpose) lives in the `handoff-routing` skill § State Files; each type's schema is `schemas/scratch/<type>.schema.json`.

**Routing is two-part.** `scripts/agent-team/handoff.py route` executes the Handoff Conditions table deterministically and prints one decision: `dispatch`, `blocked`, or `escalate`. Root follows it directly; the `pipeline-coordinator` is dispatched only for `escalate` decisions and untriaged fresh-intake classification. A pick the `next` skill already triaged dispatches `product-requirements-expert` directly. A dirty log yields `blocked` with the exact errors; a failed gate is a `dispatch` bounce of the upstream agent carrying them. The script never repairs and never guesses. The full contract lives in the `handoff-routing` skill.

**The router records what it decides, and a halt stands.** In the pipeline loop root runs `route --record`, which appends the decision as a `route-decision` record. An agent that decision does not name is refused at its `dispatch-start`. A dispatch a human, the coordinator or a root-applied procedure orders off the table is recorded first with `route-override`. A `blocked` decision of a standing rule holds whatever is appended after it, until root transcribes the human's answer as a `human-decision` record naming the halt's line. An escalate finding is such a halt, and it comes before any fix owner runs. Fix owners run one at a time, the most upstream first. A review counts only for a build newer than the slice's latest requirement, design and failure records. Five ceilings bound what the recovery ladders compose into, and each halts for the human (`route-spec.md` § Recorded decisions, § Current inputs, § Ceilings). A halt stops dispatches and leaves the conversation open: the human's instruction at a halt is its answer.

**Intention upstream, tests with the code.** A `prd-entry` states behaviors as acceptance criteria, one per behavior, and names no test. The implementer owns every test decision. Each `build-pass` carries a coverage trace: the tests that prove each criterion and each edge case. The append refuses a trace with a gap. The test reviewer judges whether each test proves its criterion.

A consultation roundtrip keeps the slice at the requester's stage. The request closes the requester's dispatch, and after a `consultation-response`, the router routes back to the requester, not forward to the next pipeline stage.

## Dispatch-Event Contract and Recovery Paths

Every dispatch is observable to the router through `.scratch/handoff.jsonl` alone: no runtime telemetry, no transcript reading, no tool-specific signals. The contract has three parts.

**Start.** Every project-defined agent except `pipeline-coordinator` and the terminal `change-grader` appends a `dispatch-start` record as its first tool call. That covers the agent table's specialists and any declared extra reviewer. The record names the agent (`author`) and the inbound record line(s) it is responding to (`responding_to`, 1-indexed line numbers in the handoff log). The literal `[0]` is the sentinel for a dispatch with no inbound record at all. The coordinator is exempt because its output is a routing recommendation in the response stream, not a substantive record. The change-grader is exempt because it is a terminal advisory node outside the truncation-recovery routing graph; `route` re-dispatches it on features without a verdict.

**Stop.** A substantive record (`build-pass`, `build-failure`, `review-feedback`, `review-plan`, `prd-entry`, `design-block`, `consultation-response`, or `intake-decision`) is the implicit stop signal, and detection keys on the slice's latest `dispatch-start`: a substantive, consultation or grader record after it closes the dispatch. For the reviewer and planner stall ladders a record counts only for its own author: an engine `review-plan` closes no planner dispatch. The slice's latest `dispatch-start` with no such record after its line is the deterministic truncation signal: readable from filesystem state alone, portable across runtimes. A pending `consultation-request` also closes the dispatch for detection; it routes as a consultation, never a truncation.

**Budget.** Every project-defined agent carries a `toolCallBudget` in its front-matter where the tool passes over a key it does not know: Claude Code and Copilot CLI. An OpenCode, Mistral Vibe or Codex CLI agent has none and plans its checkpoint without a number. Each creator and verifier agent also runs a Scoping Pre-Check after its `dispatch-start` and before its first edit or finding, held in the dispatch rather than written. The `pipeline-coordinator`, `review-planner`, and `change-grader` carry a budget like the rest, and are exempt from the Pre-Check and the Partial-Artifact Contract; their own bodies state the exemption. The Pre-Check fixes a tool-call estimate and a planned-checkpoint milestone; the implementer names a checkpoint only for two or more cycles. It judges two orthogonal axes, each with its own remedy:

- **Slice size** is semantic: how many behaviors the work spans, judged from the inbound records *independent of any tool-call estimate*. If the slice spans more than one behavior or bounded context, the dispatch stops and files a `consultation-request` instead of starting. Too big a slice targets `product-requirements-expert`; too broad a design surface targets `system-design-expert`. A two-behavior slice is mis-sized even when it would fit the budget; size does not key on `toolCallBudget`.
- **Dispatch length** is effort, and the only axis `toolCallBudget` governs. A single coherent behavior can exceed the budget on file count, test-matrix breadth, or exhaustive sweeps alone. That is *not* a re-scope: a single behavior has nothing to split. The dispatch proceeds through its planned checkpoint. A red gate there hands off a partial-artifact record; after a green one the dispatch continues. A cap hit later is a no-record truncation that continuation recovers from the working tree.

At the planned checkpoint the implementer runs the quality gate and continues on green. On red it emits a `build-failure` with `partial: true` before exiting, unless the failing check prescribes its own record. A reviewer whose checkpoint fires before the review is complete emits a `review-feedback` with `verdict: "blocked"` plus a `tag: "truncation"` finding. An expert whose checkpoint fires before its record is complete appends a `consultation-request` targeting `human`, naming what was done and what remains. The truncation tag is a progress marker, not an escalation; it never halts the pipeline.

The router routes on the ledger's signals alone: every recovery path is grounded in records already in `.scratch/handoff.jsonl`, no out-of-band channel required. The signal-by-signal recovery actions, the validation gates, and the per-record schemas live in the `handoff-routing` skill and its `route-spec.md`.

**The detection rule is cause-agnostic.** A `dispatch-start` without a subsequent substantive record means the same thing regardless of cause: runtime cap-hit, mid-stream truncation, an abandoned dispatch, or a network drop. The router routes on the signal, not the cause. Per the Stop contract, the elicitation pause (§ Conversations Stay in Root) routes as `human-consultation`, never as a truncation. For the implementer the default recovery is to **continue the same slice**; a product or design expert earns one retry, then a halt. Where the runtime offers a bare-`continue` in-place resume, that is the fast-path: the constrained payload carries no new instructions. Otherwise re-dispatch the same agent; it reads the working tree and any partial-artifact record. Neither path re-splits. Re-splitting is reserved for the Scoping Pre-Check's over-scope diagnosis, and repeated non-convergence escalates to `system-design-expert` for re-triage instead of continuing forever. Successive `dispatch-start` records resolve under the same latest-record rule as every other type. The `new-feature` skill handles cross-session staleness (`.scratch/` carrying records from yesterday's feature) by clearing `.scratch/` before the next feature cycle begins. Its route guard surfaces a pending pause rather than wiping it.

**Prevention before recovery.** The Scoping Pre-Check and the planned checkpoint (§ Budget, above) exist so a red tree or an over-scoped slice leaves a substantive record *before* the runtime cap. Truncation Recovery covers a cap-hit that leaves no record, before or after a green checkpoint: the tree stays as the dispatch left it. Prevention shrinks the population recovery sees. The recovery paths in the `handoff-routing` skill's `route-spec.md` are the residual after prevention: the cases that slip through.

## Document Architecture

The pipeline reads from and writes to a small set of long-lived documents. Each has a single owner and a defined cadence.

| Document | Captures | Owner | Cadence |
|---|---|---|---|
| `docs/ubiquitous-language.md` | Domain vocabulary (DDD) | product-requirements-expert; system-design-expert for entries its design introduces, and the seed under the `foundational` triage verdict | Slow; inline updates as terms resolve |
| `docs/prd.md` | *What* the system does (current state, per slice) | product-requirements-expert | Per slice |
| `docs/system-design.md` | *How* the system is built (invariants and patterns, current state) | system-design-expert | Triage outcomes that warrant recording |
| `docs/adr/*.md` | *Why* decisions were made (a draft is edited in place until published; a published ADR is amended or superseded) | system-design-expert (architectural ADRs); product-requirements-expert (non-goal ADRs) | Per decision |
| `.agents/skills/document-writing/` | Doc-form rules, validation checklist, writing standards | Harness-owned (skill) | On harness upgrade |
| `.agents/skills/tdd-workflow/tdd-principles.md`, `docs/architecture-principles.md`, `docs/testing-principles.md`, `docs/security-principles.md`, this doc | Methodology and project briefs | tdd-principles and this doc: harness-owned, overwritten on upgrade. The three briefs: project-owned, never overwritten | Slow |

PRDs and system-design are **projections of current state**: concise, consistent, coherent, current. The PRD is narrative prose with inline `[REQ-XX-NNN]` tags and a "Done when" acceptance bullet per requirement; rationale lives in ADRs, linked via the `**ADR:**` field. Both carry a word budget the doctor enforces. The ubiquitous language is the shared vocabulary all documents and source code use.

## Principles Over Rigid Rules

Harness prose carries two kinds of instruction, written differently. The split follows Anthropic's [Claude constitution](https://www.anthropic.com/news/claude-new-constitution): keep hard constraints for high-stakes behaviors. For everything else, explain *why* a behavior is wanted, so the agent generalizes to cases no rule anticipated. Rigid rules misfire when a case falls outside what their authors foresaw, or when they are obeyed too literally. That is the failure mode a specialist hits when it meets a case the checklist never named.

- **Hard contract.** Coordination correctness depends on exact compliance: schema shapes, append-only records, `dispatch-start` as the first tool call, the Handoff Conditions table, write scopes, and the three invariants in § Harness Invariants. Write these as bare imperatives. Do not soften them into preferences. They are the harness's high-stakes constraints; the stake is replayable, cross-runtime determinism.
- **Judgment.** The agent must classify, size, or decide where no enumeration is complete. These surfaces include the six triage verdicts, the design-check decision tree, review-feedback tags, the slice-sizing tests, the consultation push-versus-escalate call, and each agent's role scope. Attach one compact rationale clause to each such instruction. An agent that knows what a verdict protects applies it to a case the list never named; an agent given only the list guesses.

Authors classify each instruction before writing it. A hard contract stays a bare imperative. A judgment instruction carries its reason in one clause, not a paragraph. The deterministic spine stays rigid while the judgment surfaces gain enough intent to generalize. The form follows the same split. The rules an agent always holds stand first in its text, numbered, one sentence each with its reason. A procedure whose order matters is numbered steps. A project's briefs extend the procedure and never change it (`document-writing` skill § Instructions an Agent Follows and § A Brief Never Changes the Procedure). The writing standards still govern: imperative mood, one idea per sentence, no padding (see the `document-writing` skill § Writing Standards).

## Harness Invariants

The harness is the deployable product. Three invariants keep it portable and safely self-modifiable: harness prose cites no project history (1), harness prose carries no runtime-specific number (2), and harness edits bypass the pipeline they modify (3).

**1. Self-containment: no ADR or REQ references in harness prose.** Files under `.claude/` (agent prompts, hooks, templates), the skills in `.agents/skills/`, the tool mirrors (`.github/agents/`, `.opencode/agents/`, `.vibe/agents/`, `.codex/agents/`), and `schemas/scratch/` must function without `docs/adr/` or `docs/prd.md` being reachable. The harness states *what* to do; ADRs capture *why* the decision was made; the PRD captures *what is wanted*. Coupling the deployable to project-specific historical records breaks the harness when it deploys into a downstream project that does not carry them.

- Agent prompts, skills, and schema descriptions do not link to or cite `docs/adr/*.md`, nor do they cite REQ-XX-NNN identifiers from `docs/prd.md`.
- ADRs may freely reference each other, the PRD, the system-design doc, and the harness. The dependency direction is harness-from-ADR, never ADR-into-harness.
- Adding a *what* to the harness (new contract, new verdict, new field) lands with its *why* in an ADR; the harness picks up the contract by name only. The ADR's existence is not the harness's concern.
- Mentions of `docs/adr/` as a *write target* or *path pattern* are not citations and are fine (system-design-expert writes ADRs; doc-reviewer reads ADRs; the autofix protocol operates on `docs/adr/*.md`).

**2. Tool-agnostic prose: no runtime-specific numbers in harness text.** The harness must work on whatever runtime the host project uses — Claude Code, Copilot, Cursor, OpenCode, Mistral Vibe, Codex CLI. Numbers reflecting one runtime's characteristics (a runtime's per-message tool-call cap, a specific `toolCallBudget` value) are false on others. They belong in per-agent front-matter where they are per-deployment configuration, not in prose where they read as universal facts.

- Agent prose uses generic phrasing: name `toolCallBudget` as a front-matter field, or say "your runtime's tool-call ceiling" / "within budget", never a number.
- Runtime-specific tool and field identifiers are the same class: shared bodies name the action ("fetch the page", "list the directory"), never one runtime's tool or field name.
- Concrete numerical values live in agent front-matter (`toolCallBudget: NN`, `maxTurns: NN`). Per-deployment configuration.
- Skills explaining budget mechanisms refer to `toolCallBudget` as a *name* (it is a per-agent metadata field), never as a specific value.
- Harness-level structural constants (3-retry cycle, the 3-fix-round review ladder, the four-reviewer floor, 6 verdicts) are fine: those are harness invariants, not runtime accidents. The floor is the mandatory minimum; a project may declare additional reviewers, never fewer.

**3. Editing the harness bypasses the harness pipeline.** Changes to files under `.claude/` and `.agents/skills/`, the tool mirrors, the engine scripts, and `schemas/scratch/` are applied directly by root, the human session driver. They are not routed through `product-requirements-expert` → `system-design-expert` → `feature-implementer`. Two reasons make this mandatory: the dispatched specialists *are* the artifacts being changed (circular dependency), and mid-flight contract changes would break the in-flight dispatches that the pipeline depends on. Bypassing the pipeline does not bypass the project's standards.

- The same writing standards apply (`document-writing` skill § Writing Standards): clear prose, no padding, sentence-level discipline.
- The same thinness applies: agents stay focused, skills cover one concern, schemas describe just enough to validate.
- Invariants 1 and 2 apply to the new content (no ADR/REQ refs in prose; no runtime-specific numbers in prose).
- The project's quality gate still runs to verify code health even when the change touches only harness files.
- A harness change earns an ADR in `docs/adr/` for its rationale; user-visible behaviour changes also earn a PRD entry. The harness picks up the *what* by name only. The ADR's existence is not the harness's concern (per invariant 1).
- The audit trail for a bypass-edit is git (commit message + ADR), not `.scratch/handoff.jsonl` (the latter is the pipeline's medium, used only when the pipeline runs).

A project adopting the harness picks up the harness-owned runtime: `.claude/`, `.agents/skills/`, the tool mirrors, the engine scripts, and `schemas/`. The ADRs are optional documentation, and the per-agent budgets get tuned for the host runtime. Changes to the harness itself follow the bypass-edit discipline rather than dispatching through agents that may be mid-modification.

## Where the Deeper Docs Live

- Inner-loop methodology and the nine-clause conjunctive bar: [`tdd-principles.md`](../harness/core/.claude/skills/tdd-workflow/tdd-principles.md)
- Strategic DDD and the four kernel properties: [`ddd-principles.md`](ddd-principles.md); tactical patterns: each project's `docs/architecture-principles.md` brief
- Test structure, naming, mocking policy: each project's `testing-principles` brief (the harness default ships as a doctor template)
- Trust boundaries and stack security defaults: each project's `security-principles` brief (the harness default ships as a doctor template)
- Doc-form rules and validation checklist: the `document-writing` skill
