---
name: review-workflow
description: >-
  Review process overview, feedback tag definitions, and output format.
  Load when conducting or processing code reviews.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
reads:
  - docs/testing-principles.md
  - docs/architecture-principles.md
  - docs/security-principles.md
metadata:
  version: "1.0"
  author: team
---

## Review Phase

The roster is the mandatory four-reviewer floor below plus any `extra_reviewers` declared in `scripts/layout.toml [harness]`:

| Reviewer | `author` value | Focus |
|---|---|---|
| code-quality-reviewer | `"code-quality-reviewer"` | Readability, project style guide, design placement against the recorded briefs, scope and vocabulary |
| test-reviewer | `"test-reviewer"` | Test pyramid and test placement, coverage, edge cases |
| security-reviewer | `"security-reviewer"` | OWASP, vulnerabilities, supply chain |
| doc-reviewer | `"doc-reviewer"` | Documentation coherence, structure |

The floor cannot be dropped from the roster; a project only adds reviewers. Which floor reviewers a given pass dispatches is the review plan's call, so a pass may run a subset of the floor. A declared extra reviewer is named `*-reviewer` and focuses on the dimension it is built for. It joins the gate exactly like a floor reviewer: when a pass dispatches it, its `review-feedback` record must read `approved` before the feature is complete. Each reviewer appends one `review-feedback` record. Schema: `schemas/scratch/review-feedback.schema.json`.

### Risk-Proportional Roster (the review-plan)

Which of the roster reviews a given pass is proportional to a logged risk estimate, not always the whole battery. The `build-pass` append runs the engine automatically — `scripts/agent-team/handoff.py` composes it at the same tree state, and the transcript shows its `review-plan: appended …` line. The command also runs by hand (after an append-time engine failure, or to re-plan):

```bash
python3 scripts/agent-team/grading.py review-plan --feature <req_id>
```

The engine appends a `review-plan` record (schema: `schemas/scratch/review-plan.schema.json`) naming the roster and read scope for the pass. The engine decides the clear cases. On the first pass, a docs/test/config change gets a surface-matched subset. A docs glob classifies documentation file types only; a script or source file under it takes its other classification. Anything sensitive, multi-module, oversize, unclassifiable, or on a noisy slice gets the full battery, with the security reviewer following the surface as stated below. The whole roster also reads a change the engine cannot prove it sees whole. That covers a path in the harness runtime tree (`.claude/`, `.agents/`, `.github/`, `.opencode/`, `.vibe/`, `.codex/`, `schemas/`, `scripts/agent-team/`), the project's `scripts/backlog.sh` and, where the stack binds through one, its `scripts/stack.sh`, an edited `scripts/layout.toml` or `scripts/agent-team/layout-defaults.toml`, and a rule in the clone's own `.git/info/exclude` or `.git/info/attributes`. It also covers an empty change set, a slice history the ledger could not yield, and a slice with no usable recorded start. A workspace member the governing plan read that is now absent is one more case. An edited layout also drops the exclude filter from the change set. One exception: `oversize` as the only trigger, with the excess entirely in test lines, defers to the planner — added tests raise no security surface. A small, clean production change defers to the `review-planner` (`risk: "gray"`). A fix pass sizes risk over the fix delta alone: a contained, clean delta re-dispatches the dissenters, the bar-clause-implicated reviewers, and the reviewers of the delta's own surface. A production delta brings the code-quality and test reviewers; a docs, test, or config delta brings that surface's reviewers. Dissent is cycle-wide — the latest verdict per reviewer, so an interrupted round never orphans it — and only a superseding `design-block` (a re-triage) resets the cycle. A sensitive, oversize, or unclassifiable delta re-runs the full battery. So does a delta that touches the harness runtime tree, whether or not the slice touched the file before. So does a delta escaping the reviewed surface into production or unclassifiable files; an escape confined to docs/test/config surface instead widens the pass with that surface's reviewers. A fix round after a critical finding re-runs the full battery when the critical sits on production code or the harness runtime. It also does when the security reviewer raised the critical or its clause maps there, when the location cannot be placed, or when the fix itself touches production code. A critical confined to docs, test, or config surface keeps its raiser plus that surface's reviewers. A slice that touched sensitive paths keeps the security reviewer on every fix round. A fix delta that touches a file the surface probe hit re-dispatches it too, since a fix can remove the guard the first pass approved. Where the project declares no probe, nothing names the guards, so any production delta re-dispatches it. `route` then dispatches exactly the plan's roster in parallel; a gray plan dispatches the planner first to resolve it. If no plan is on record (an engine failure at append time), `route` fails closed to the full battery, so review is never *less* than today by accident. The floor is never subtracted — a plan only narrows which floor reviewers a pass dispatches. On a high first pass the security reviewer follows the surface. It is dispatched on a sensitive, config, unclassifiable, or binary path, a prior critical, or a hit of the layout's `security_surface` probe. The probe ships with the stack in `scripts/agent-team/layout-defaults.toml`; a project overrides it in `layout.toml`. An empty list keeps the reviewer on every high and gray plan. A gray plan carries the same probe result, with the probe's pattern list, in `basis.security_surface`. On it the planner leaves the security reviewer off a no-hit change, with three exceptions it names in the rationale. The diff adds a secret or changes a dependency. It removes or weakens an existing check: an auth annotation, an ownership test, a validation, an escaping call. Or an added line reaches an input or sink no pattern in the probe's list matches, quoted with the line. New logic over an input the probe already covers is not an exception. An empty probe, a null result, or a config-surface file keeps the reviewer.

**Read scope.** The plan's `scope` tells each dispatched reviewer what to read:

- `full-diff` — the whole change set: `python3 scripts/agent-team/changeset.py --feature <req_id>` (hunks), `python3 scripts/agent-team/changeset.py --feature <req_id> --name-only` (scope).
- `fix-delta` — only the fix hunks since the plan's basis (the tree the oldest outstanding dissent reviewed), plus your own open findings: `python3 scripts/agent-team/changeset.py --feature <req_id> --base-tree <basis.prev_tree_sha>`, plus one `--base-tree <key>=<basis.members.<key>.prev_tree_sha>` per present member when the plan carries `basis.members`; a member whose `prev_tree_sha` is null gets no override and is read whole. A re-review reads what changed since it last spoke, not the whole slice again. After a checkpoint the plan's scope is `full-diff`; the reviewer that stopped starts with the surface its `truncation` finding names.

A reviewer dispatched on a fix cycle receives its own prior open findings in the dispatch prompt (its record, never the implementer's narrative — fresh eyes hold). Feature-complete is `route`'s call (`route-spec.md` § Gate 5); a reviewer's part is one honest verdict. A reviewer the current pass did not dispatch keeps its prior `approved`; a superseded cycle's dissent is re-covered by the `design-revision` full battery, not by this gate.

## Review-Round Convergence

A review cycle buys at most 3 fix rounds; the router enforces the ladder (`handoff-routing` `route-spec.md` § Review Non-Convergence). Round 1 is the initial pass, so the fix rounds are rounds 2–4. The dispatch prompt names the pass's `round`. The reason for the bound: each pass over the same artifact yields fewer findings, while every fix risks injecting a new defect — late rounds trade regression risk for polish.

- **Rounds 1–2** run the normal contract (§ Output Protocol, § Feedback Tags below): any finding worth fixing may carry `changes_requested`.
- **From round 3** (the dispatch prompt's appended note reads "Review round N: critical-only. …"), dissent needs a defect that must not merge: at least one `autofix`/`blocked` finding with `severity: "critical"` — the severity field's own question. Ask it directly: would shipping this be wrong? If yes, `critical` is the honest rating at any round; the bar on defects never moves. If it can ship and be fixed later, it is polish now: record it in `recommendations` on an `approved` verdict — rendered on the board, read by the change-grader, buying no further cycle.
- **The channels stay open at every round.** A question still rides `clarify`; a human decision still rides `escalate`; a budget checkpoint still rides `truncation`. Each is a legal dissent carrier on a critical-only round — never convert one into a severity rating or a recommendation.
- **Past 3 fix rounds** the router halts (`review-non-convergence`) and the human decides. Do not engineer around the halt; it exists so a non-converging loop meets a human instead of a budget.

A truncation-only record never advances the round counter — a budget checkpoint is progress, not churn. A checkpoint record that also carries substantive findings advances it like any dissent. Repeat dissent inside one pass has its own ceiling: the router halts a reviewer's third same-pass dissent, and a second below-bar record after a bounce.

## Reviewer Read-Set (Fresh Eyes)

A reviewer judges the **change set** under review against **long-term memory** (`docs/` — PRD, system-design, ubiquitous-language, ADRs, and the principles briefs), reading the wider project on demand. It takes no implementer working memory as review input; the harness keeps none on disk, and the implementer's transcript is never a reviewer's source. It reads `.scratch/handoff.jsonl` only to anchor its dispatch — the `build-pass` line it responds to — not to mine the design triage or the implementer's reasoning.

The reviewer is the first proxy for every future reader who will see this code with only the durable docs and the diff — never the author's narrative. Reading it forfeits exactly the cold read that review exists to perform.

## The Bar Is a Floor

A finding names the defect it prevents: the wrong result, the unreadable line, the unguarded input, the missing case. A finding that adds work without one is itself the defect and is not raised. The bar is a floor for what ships, never a ceiling to climb; a change that meets it is done.

## Class-Exhaustive Findings

One finding is evidence of a class. Before appending your record, sweep the rest of the review surface for further instances of every class you found — search, never trust recall. Treat the searched-for pattern as a literal, fixed string (`grep -F -e <pattern> --`), never as a shell or regex input. A class is the finding's `bar_clause` or its checklist category. One record naming every instance converges in one fix cycle; instances surfaced one per round each buy a full re-review round.

The sweep also holds on a fix-delta re-review: a new finding there means sweeping its class across the whole delta before appending. A finding on surface unchanged since your last review signals an incomplete earlier sweep — record it, then sweep its class once more.

The planned checkpoint (§ Partial-Artifact Contract) outranks the sweep. At a checkpoint, sweep only the surface you already reviewed; the truncation record routes the rest to the re-run.

Obtain the change set through `python3 scripts/agent-team/changeset.py --feature <req_id>` — the single definition the change-grader also resolves, so a reviewer's view and the grader's row agree. It compares the working tree against the commit the slice started from, which the slice's first `route-decision` records, so work committed mid-slice stays under review. Without a usable recorded start it compares against the merge base with the default branch. `python3 scripts/agent-team/changeset.py --feature <req_id> --name-only` lists the changed files (the review scope); `python3 scripts/agent-team/changeset.py --feature <req_id>` emits the unified diff (the hunks). Read full files from the working tree on demand for context the diff omits.

## Claims Carry Their Evidence

A finding, an `approved_aspects` entry, or a recommendation may assert an absence: nothing else calls this, no such key exists under a directory, no other handler binds this type. It may assert a verified value: a seed row, a message key, a configuration default. Either names what it was checked against in the same sentence, the `grep -F` invocation or the `file:line` read. A line citation quotes the matched text beside its number, as the read or grep returned it; the number is the file's, never an offset in the changeset output; a number without its line is not a citation, and a citation that does not resolve is worse than none. A claim without that citation is phrased as unchecked ("not verified in this review"). Recall is not evidence. The change-grader reads approvals against the tree. An uncited or false absence claim costs the approval its weight in the `reviewer_hedging` facet; a stated non-check keeps the approval honest.

A reviewer runs a check through `scripts/agent-team/build-tool.sh`, which runs one at a time, and gives the call the longest time limit the tool allows. Exit 75 means another check was still running and this one was not started; exit 124 means it was stopped at its limit. Neither is a pass or a finding. On exit 75 the reviewer goes on reading and calls again. After three such calls, or after one exit 124, it names the check as not run and finishes the review without it.

Two clearances carry a named evidence form. A test-reviewer clearance of construction or test data cites the `conventions-map` rows it walked. It names the per-file construction and literal counts, or quotes the rows it cleared as the listing printed them. A code-quality-reviewer clearance of placement walks the rules: one `approved_aspects` entry per new or moved business rule, naming its landing component and the catalog row or principle that assigns it. A change that adds or moves no rule says so in one entry. A full-pass record without the entry its change calls for, whatever its verdict, is an unwalked check. The change-grader reads an approval missing it as a hedge in the same facet.

## Output Protocol (Reviewers)

Your sole deliverable is the appended `review-feedback` record. The pipeline cannot proceed without it.

1. **Read** `.scratch/handoff.jsonl` first. If the file does not exist, the implementer has not signalled gate-pass — abort and report the missing precondition.
2. **Append one line** to `.scratch/handoff.jsonl`: a single JSON object conforming to the `review-feedback` schema. Feed it to `append` through a quoted heredoc placed **directly on the `python3` command**, per the `handoff-append` skill:

   ```bash
   python3 scripts/agent-team/handoff.py append review-feedback <<'EOF'
   {"type":"review-feedback","req_id":"<req-id>","author":"<your-reviewer-name>","verdict":"<approved|changes_requested|blocked>","findings":[…]}
   EOF
   ```

   Required fields: `type` (`"review-feedback"`), `req_id`, `author` (your reviewer name), `verdict` (`approved` | `changes_requested` | `blocked`), `findings` (array, possibly empty when `verdict: "approved"`). An `approved` verdict carries no `autofix`, `blocked` or `truncation` finding — the router bounces the record as invalid. Wanting a fix applied means the verdict is `changes_requested`; `escalate` and `clarify` findings stay legal on approval. On a critical-only round, dissent additionally requires a `critical` fix-routable finding or a `clarify`/`escalate`/`truncation` finding (§ Review-Round Convergence).
3. Each finding requires `tag`, `location`, `description`. Add `fix` for `tag: "autofix"`. Add `clarify_target` for `tag: "clarify"`. `severity` (`critical` | `fixable`) is required on `autofix` and `blocked` findings — the next fix round's escalation reads it. The Issue Classification table in [`reference.md`](reference.md) gives the default per category.
4. **Append-only is non-negotiable** — never edit, reorder, or delete prior records.
5. **Verify**: `append` prints the new record's line number on success; a non-zero exit means the record was rejected — fix the record, never the file.
6. Your reply to the caller MUST be exactly one line: `Appended review-feedback (<verdict>) for <req_id>`.
7. Do NOT include review content, summaries, or analysis in your reply. The caller reads the record.

**Why:** when review content lands in the reply instead of the file, the dispatcher cannot route fixes, artifact-owner agents cannot read findings, and the audit trail is lost. Stopping before the append forces the user to re-run the review — this is a recurring reviewer failure mode.

### Example Record

```json
{"type":"review-feedback","req_id":"REQ-XX-099","author":"code-quality-reviewer","verdict":"changes_requested","findings":[{"tag":"autofix","location":"report/summary:142","description":"Loop variable `r` shadows an outer binding of the same name.","fix":"Rename loop variable to `row`.","severity":"fixable"},{"tag":"blocked","location":"report/summary:160","description":"Possible divide-by-zero when the denominator (cache-eligible token count) is 0.","severity":"critical"}],"approved_aspects":["Test naming follows conventions","Errors wrapped with context"]}
```

## Feedback Tags

| Tag | Meaning | Action |
|---|---|---|
| `autofix` | Clear fix, no decision needed | Route to artifact owner |
| `blocked` | Defect that must not merge unfixed; `severity` rates it | Route to artifact owner; escalate if unclear |
| `escalate` | Needs human decision | `route` halts before any fix; root appends it to `.scratch/escalations.md` |
| `clarify` (with `clarify_target`) | Requirement, design, or review question | Route to the named agent |
| `truncation` | Reviewer reached its planned checkpoint mid-review | Nothing to fix — the record's `blocked` verdict routes the partial findings to the implementer; the re-run cycle re-invokes the reviewer for the unreviewed surface |

Choose the tag by what the finding needs next, not by its severity. `autofix` when the fix is mechanical and decision-free; `blocked` when merging would ship a defect; `escalate` when only a human can decide; `clarify` when the finding is really a question for another agent. The tag is a routing decision — pick the one that moves the finding to whoever can resolve it. A finding whose fix would change behavior on a route or flow the slice's bullets do not name is never `autofix`. It never rides an `approved` verdict either, where a `clarify` routes nowhere. Raise it on `changes_requested`: `clarify` with `clarify_target: "product-requirements-expert"` for a scope question, or `blocked` when merging without the fix ships a defect. The implementer carries the scope question to the requirements expert as a consultation before the fix lands. A fix delta that already changed such behavior is a `blocked` finding under `spec-grounded`. `truncation` is reserved for the partial-record checkpoint below — a progress marker, not an escalation; it needs no human and never halts the pipeline.

A finding whose fix adds a business rule — a conditional, a validation, a computation encoding a domain decision — is never `autofix` either. Where the rule lands is a design decision. Raise it on `changes_requested` as `blocked`, at the `severity` the defect earns: the re-tag never raises it. The finding states the defect, never a placement question, and names no home unless it cites the `docs/system-design.md` or `docs/architecture-principles.md` row that assigns one. When no brief row or record places the rule, the implementer carries the placement question to the design expert as a consultation before the fix lands (`reference.md` § Processing Reviews). A fix that merges or renames an existing rule in place adds none; neither does an escaping call or a test assertion.

## Reference Tables

[`reference.md`](reference.md) in this skill directory holds the consult-on-demand tables; read the section you need when the case arises:

- **Quality-Bar Clause Mapping** — the canonical `bar_clause` slug list. Set the optional `bar_clause` on every finding that violates a bar clause; look the slug up there.
- **Artifact Ownership** — which agent owns the fix for each artifact.
- **Root-Applied Autofix Eligibility** — when doc-reviewer may tag `autofix` on the root-applied doc paths (the design docs, a README, a member's design docs and the PRD).
- **Issue Classification** — default severity and tag per checklist category.
- **Processing Reviews** — the feature-implementer's steps for processing the roster's findings.

## Partial-Artifact Contract

Reviewers carry the verifier half of the partial-artifact contract. Two halves: a Scoping Pre-Check after the `dispatch-start` append and before the first finding, and a planned checkpoint named in that pre-check.

### Scoping Pre-Check (reviewer)

After the `dispatch-start` append and before the first finding, run the three-step pre-check below — the reviewer statement of the contract whose canonical home is the `tdd-workflow` skill § Scoping Pre-Check; it is complete here, no load of that skill is needed. The estimate is held, not written:

1. **Read-set:** the latest `build-pass` record for the active `req_id`, then the change set under review — `python3 scripts/agent-team/changeset.py --feature <req_id> --name-only` for the changed files, `python3 scripts/agent-team/changeset.py --feature <req_id>` for their diff (§ Reviewer Read-Set). Do not read the implementer's working memory.
2. **Estimate:** reads (one per changed file plus the durable memory the review checklist points at), the bash commands your review process lists, and the single `review-feedback` append. Add the class sweeps findings will trigger (§ Class-Exhaustive Findings). Each checklist is bounded; single-digit precision suffices.
3. **Decide:** run the two independent checks. **Scope** is semantic and budget-free — does the change span more than one behavior or bounded context? If yes, stop and append a `consultation-request` (`product-requirements-expert` when the slice itself is too big; `system-design-expert` when the diff surface is too broad) without starting the review. **Length** is the only check that reads `toolCallBudget`: an estimate that fits proceeds; one that exceeds it on mechanical surface never re-scopes — proceed with the planned checkpoint below, where a partial `review-feedback` carries the findings so far so the review completes on re-invocation.

### Planned-checkpoint trigger

The model cannot count its own tool calls precisely. The trigger is therefore a **planned checkpoint** named at Pre-Check time, not a running count.

**Choosing the checkpoint.** For a review of K changed files, set the checkpoint at "after reviewing ⌈K/2⌉ files." For a checklist-driven review (security threat model, dynamic-analysis run), set it at "after completing the first half of the checklist steps." The checkpoint is fixed at Pre-Check time, before the first finding; the partial record, when it fires, is its trace.

**At the checkpoint, the decision is unconditional.** If the review is complete, write the final `review-feedback` as normal. If not, **append a partial `review-feedback` record now** with the findings collected so far, then stop. Do not assess "am I close to done" — that assessment is the introspection the contract rejects.

**Partial-record shape.** The `review-feedback` carries:

- `verdict: "blocked"`
- `findings`: every finding collected so far, in their normal shape
- One additional `truncation` finding naming the checkpoint:

```json
{"tag":"truncation","location":"<review surface, e.g. internal/report/>","description":"Reviewer reached planned checkpoint with <unreviewed surface> not yet reviewed. Findings above cover <reviewed surface> only."}
```

The downstream loop (feature-implementer processing findings) sees a real record with inspectable partial progress instead of a missing reviewer. The `truncation` tag is a progress marker, not an escalation: it never touches `.scratch/escalations.md`. § Blocking in `handoff-routing` does not apply to it; that halt is for `escalate` findings — human decisions.

The contract complement to an `approved` `review-feedback` is this `blocked` + truncation finding. Both are first-class outputs of a dispatch; neither is a failure mode. The review-feedback routing (`handoff-routing` Gate 4) already handles `blocked` verdicts by dispatching the feature-implementer for findings processing — no new routing is needed.
