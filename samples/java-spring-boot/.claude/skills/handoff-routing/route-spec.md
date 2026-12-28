# Route Spec — the deterministic routing contract

The normative definition of what `python3 scripts/agent-team/handoff.py route` decides:
the Handoff Conditions table, the validation gates' field checks, Build-Failure
Recovery, and Truncation Recovery. `route` executes this spec and
`scripts/agent-team/tests/handoff/test_routing.py` pins each rule to a decision — editing this file
means extending `route` and its tests in the same change.

No dispatched agent preloads this file. The `handoff-routing` skill
(`SKILL.md` in this directory) carries the judgment-facing summaries under the
same section names; root reads a recovery section here on demand when a rule
name points at it. `route`'s JSON decision carries the matched rule and the
exact gate errors — consumers follow the decision; they never re-derive it
from this spec. The complete rule inventory — every rule the decision JSON
can name, with its decision kind and dispatch target — is the generated
[`route-rules.md`](route-rules.md) in this directory.

## Handoff Conditions

All transitions are gated on the latest record per `(req_id, type)` in
`.scratch/handoff.jsonl`. `route` evaluates the table below and prints one
JSON decision:

- **`dispatch`** names the next agent(s), the matched rule, and the prompt
  context. A failed gate is a `dispatch` of the upstream agent carrying the
  exact errors — the bounce, expressed as the re-dispatch it is.
- **`blocked`** always halts for a human. [`route-rules.md`](route-rules.md)
  lists every `blocked` rule; § Recorded decisions names the ones that stand
  until the human answers.
- **`escalate`** marks a state the table does not decide; the coordinator
  resolves it. The escalate arm is enumerated in `SKILL.md` § Handoff
  Conditions.

Route is fail-closed: it never repairs a log and never guesses past a failed
check. Each rule string names the matched condition. Where a section of that
name exists, it defines the dispatch's prompt context: `build-retry` under
§ Build-Failure Recovery, `truncation-continue` under § Truncation Recovery,
`reviewer-stall-retry` under `SKILL.md` § Reviewer Stall Check. Reviewer
dispatches carry their round context in the decision itself: the paste-ready
`prompt_note`, appended verbatim — root reads no section to compose it
(§ Review Non-Convergence states the rule the note summarizes). A
`prd-approved` or `design-approved` decision inside a fix round carries one
too, naming the reviewers whose open findings that agent resolves, and so do
`build-retry`, `truncation-continue` and `expert-stall-retry`. Root appends
whatever `prompt_note` a decision carries. A `process-findings` decision with
`answer_line` follows a human's answer to an escalate halt: root relays the
`decision` text of that line verbatim (`SKILL.md` § Blocking).

| Current Agent | Trigger | Next Agent |
|---|---|---|
| human (intake front door) | latest substantive record is an `intake-decision` passing Gate 0 | product-requirements-expert (`intake-ready`); a failed gate halts for the owner (`intake-record-invalid`) |
| product-requirements-expert | latest `prd-entry` record passes the Validation Gate | system-design-expert |
| system-design-expert | latest `design-block` record has `verdict` in {`covered`, `minor`, `new`, `foundational`} and passes the Validation Gate | feature-implementer |
| system-design-expert | latest `design-block` record has `verdict: "conflicting"` | Halt pipeline; surface to user |
| Any specialist | a `consultation-request` is pending (Gate 2b) | target specialist (consultation mode); `target: "human"` blocks for the root conversation (`human-consultation`); on a slice whose intake records the owner absent it dispatches the requester instead (`owner-absent`), and a second such request on the slice blocks (`owner-absent-repeat`) |
| Any specialist | latest record is a `consultation-response` | **back to the requesting specialist** (resume; do not advance the pipeline) |
| feature-implementer | latest `build-pass` record exists and post-dates any `build-failure` for the same `req_id` | the active `review-plan`'s roster (parallel); see Gate 5 for plan resolution |
| review-plan-engine | latest `review-plan` after the build-pass has `risk: "gray"` | `review-planner` (resolve the roster); `planner-stall-retry` then `planner-stalled` on a silent planner |
| review-planner | latest `review-plan` after the build-pass has `risk` in {`low`, `high`} with a roster | that roster (parallel) |
| feature-implementer | fewer than 3 `build-failure` records since the latest `design-block` (the § Build-Failure Recovery counter) | feature-implementer (retry with error context) |
| feature-implementer | the § Build-Failure Recovery counter reaches 3 `build-failure` records since the latest `design-block` | system-design-expert (re-triage) |
| feature-implementer | the slice's latest `dispatch-start` is the implementer's and no substantive, consultation or grader record follows it (§ Dispatch Truncation Detection) | feature-implementer (continue the same slice per § Truncation Recovery; system-design-expert on non-convergence) |
| feature-implementer | latest `build-failure` record has `abort_reason` set | routed per § Build-Failure Recovery step 0 (abort-reason short-circuit) |
| system-design-expert | latest `design-block` record has `verdict: "refactor-first"` and a sibling refactor `prd-entry` (newer `ts`, different `req_id`) | feature-implementer for the refactor `req_id` first (`route` escalates the ordering); `refactor-resume` re-triages the original via `supersedes_record_at` after the refactor completes |
| Any reviewer | a current `review-feedback` carries a `tag: "escalate"` finding the human has not answered (checked before every row below) | Halt pipeline (`escalate-finding-halt`, or `escalate-on-approved` when every verdict approves); the human decides |
| All reviewers in the roster | each reviewer's latest `review-feedback` record has `verdict: "approved"` and no escalate finding is unanswered | Feature complete → dispatch `change-grader` (terminal, advisory), unless `layout.toml [harness] auto_grade = false` — then feature-complete directly; a graded `prd-entry` whose `slice_of` plans a later slice dispatches `product-requirements-expert` for it instead (`next-slice`) |
| Any reviewer | non-approved verdict without a `critical` fix-routable finding or a `clarify`/`escalate`/`truncation` finding, on a critical-only round (§ Review Non-Convergence; checked before the owner split below) | bounce that reviewer (`review-record-invalid`); a second below-bar record halts (`review-non-convergence`, `bounce-repeat`) |
| All reviewers in the roster | a non-convergence ceiling trips — dissent past 3 fix rounds, third same-pass dissent, or three truncation-only passes (§ Review Non-Convergence; checked before the owner split below) | Halt pipeline (`review-non-convergence`); the human decides |
| Any reviewer | latest `review-feedback` record has `verdict: "changes_requested"` or `"blocked"` with non-empty findings | the most upstream artifact owner per Gate 4's split, the others through Gates 1 and 2 (root applies doc autofixes; an all-autofix round escalates as `autofix-only-round`) |

**Implementer tier.** The tier ladder is active only on a slice whose
`design-block` carries an `implementation_effort` rating; an unrated slice
emits `feature-implementer` on every row (`effort:unrated`). On an active
slice, the design-approved and findings-split rows resolve through the
ladder: `route` emits `feature-implementer-routine` (the rendered variant,
pinned to the checklist tier on every tool) for exactly two states: an
initial implementation whose latest triage rates the work `routine`
(`initial:rated-routine`), and a fix round whose implementer-routed findings
are all autofix-tagged (`fix-round:all-autofix`). An `involved`-rated initial
runs `feature-implementer` (`initial`); an unrated re-triage reads as
involved. After a `build-pass`, a `design-block` that neither follows a new
`prd-entry` nor supersedes a triage is a prose fix and leaves the round's
tier state. Before the first build, a second block corrects the triage and
its rating counts. A round spans its whole review pass, whatever records interleave
between the feedbacks; findings the lenient parse drops, an empty
non-approved findings list, and any escalate finding all read as mixed.
Every other state emits `feature-implementer`: a mixed round, and the
recovery and resume rows — `build-retry`, `truncation-continue`, and the
consultation return name the base pin; a resume continues the session that
paused. Retirement is permanent for the slice (`routine-retired`): a
`build-failure` inside a routine-predicted window, a mixed round on a routine
initial's pass, or any substantive dissent on a routine fix's pass; a window
the fold cannot attribute retires it too. The decision's `tier_reason`
context names the basis; `python3 scripts/agent-team/handoff.py tier` prints the
derivation on demand.

## Validation Gates

Each agent transition validates the inbound record(s) against a schema before
dispatching the next specialist. Malformed or missing records bounce back to
the upstream agent without consuming a downstream dispatch. A well-formed
`prd-entry` failing Gate 1's scope-lock bounces the same way; that check
reads state outside the log — the `docs/prd.md` delta. The discovery
discipline agents apply when reading state is `SKILL.md` § Common Procedure;
the field checks below are `route`'s.

### Gate 0: intake → product-requirements-expert (`intake-decision`)

The latest substantive record is an `intake-decision` (either front door: the `intake` skill's exit or headless seeding). Checks:

- Schema validation against `intake-decision.schema.json`: `author` is the const `"human"`, `request` is non-empty, `decisions` is an array of non-empty strings.
- A failed check returns `blocked` (`intake-record-invalid`), never a bounce: the author is the human, so no agent dispatch could repair it — the owner re-records the intake.
- A passing record dispatches `product-requirements-expert` (`intake-ready`); the dispatch prompt names the record, never restates it. The dispatch holds even when the request conflicts with recorded non-goals: the expert's recorded `consultation-request` is the only refusal exit. Where the runtime registers hooks, the `intake-stop-guard` hook holds the main session on this state and on every later dispatch `route` names. It nudges once per ledger position, at most five times per session, and, on Claude Code alone, stands down when a human message is later than the latest record. It is a fail-open backstop, never a guarantee.

### Gate 1: product-requirements-expert → system-design-expert (`prd-entry`)

Schema: `schemas/scratch/prd-entry.schema.json`. Required checks:

- `type == "prd-entry"`, `author == "product-requirements-expert"` (`system-design-expert` for the refactor-first sibling entry).
- `req_id` matches `^REQ-[A-Z]+-[0-9]{3}$`. `ts` is a non-empty ISO 8601 string.
- `title`, `summary` are non-empty strings.
- `acceptance_criteria`, `file_targets` are non-empty arrays of non-empty strings.
- `test_names` is deprecated and optional; its absence is no defect. An entry that carries it, as a ledger from an older version does, passes only with a non-empty array whose entries match the `test_name_pattern` regex declared in `scripts/layout.toml`.
- The append gate, not this gate, refuses an entry with more than twelve `acceptance_criteria`; a recorded entry over the bound still routes.
- Slice continuity, judged against the split entries the gate accepted before. An entry carrying `slice_of` is product-expert authored; its index is 1 or the accepted previous index plus one; a repeat of the previous index is allowed only while that slice is still open; `of` never grows. An entry after a planned open slice carries `slice_of`. A bounced entry never binds a later one (§ Gate 5 names the continuation).
- Scope-lock: every Non-Goals row (`| NG-n |`) of `docs/prd.md` changed or removed against `HEAD`, in the working file or the staged text, needs a covering `scope_overrides` entry. The PRD is read under the one name the repository stores it, in any letter case. An entry carries the row's id, the owner's decision quoted verbatim, and its source. Sources: `intake:<line>` naming a human `intake-decision` for the same `req_id` — the quote must appear in its `decisions` (the request is context, never authority); `consultation:<line>` naming a `consultation-response` with `author: "human"` and the same `req_id` — the quote must appear in that answer; or `dispatch` — legal only while no human `intake-decision` exists anywhere on the log, and rejected once one does; a fresh `req_id` never reopens it. An uncovered change, an entry naming an unchanged row, or an unreadable baseline bounces — fail closed. Unreadable covers a git binary that fails to launch and a repository git refuses to read. It also covers a non-UTF-8 blob, staged text or worktree file, an unmerged PRD, a PRD stored under two spellings, and an oversized `prd.md`. *Added* rows are free: recording newly declined scope is normal scoping work. No repository, an unborn `HEAD`, or a `prd.md` untracked at `HEAD` leaves no recorded baseline, so the check is empty there. The delta is the uncommitted tree: a later `prd-entry` before the slice commit re-carries the covering entries. Doctrine: the request is never the override (`prd-authoring` § Scope Overrides).

### Gate 2: system-design-expert → implementer (`design-block`)

Schema: `schemas/scratch/design-block.schema.json`. Required checks:

- `type == "design-block"`, `author == "system-design-expert"`, valid `req_id` and `ts`.
- `verdict` is one of: `covered`, `minor`, `new`, `foundational`, `conflicting`, `refactor-first`.
- `architectural_fit` is non-empty; `primary_paths` is a non-empty array of non-empty strings.
- When `verdict == "conflicting"`: `escalations` array is present and non-empty.
- When `supersedes_record_at` is present (e.g. revising after a build-failure): it points to a prior `design-block` record line in the file.

Routing:

- `covered`, `minor`, `new`, or `foundational` → dispatch feature-implementer. A record with `supersedes_record_at` set resets the build-failure retry counter for that `req_id`.
- `conflicting` → halt the pipeline; human decides.
- `refactor-first` → dispatch feature-implementer for the sibling refactor `prd-entry` first. Resume the original slice's triage via a new `design-block` with `supersedes_record_at` once the refactor completes: its `grader-verdict`, or roster approval when `auto_grade = false` leaves no grader run. `route` escalates both sibling shapes and emits `refactor-resume` on that completion. See the Handoff Conditions table row for the full trigger. Once the sibling has closed, `route` for the sibling or for the original returns the original's own `refactor-resume` decision, recorded under the original, so the designer's `dispatch-start` there is named. A slice is the refactor of the waiting requirement whose `refactor-first` verdict is the nearest one before the slice's first record; its owner is fixed when it opens. Only a slice whose first record is the design expert's `prd-entry` is a refactor. Any other opening is a requirement of its own, as is a slice opened before the verdict. The wait begins at the designer's `dispatch-start` that produced the verdict, so the refactor's entry may come before or after the `design-block`. A verdict emitted again before the refactor closes keeps the wait. A `refactor-first` verdict emitted after the refactor closed starts a new wait: `route` escalates again, and a closed refactor resumes its requirement once.

### Gate 2b: Consultation roundtrip (`consultation-request` / `consultation-response`)

Schemas: `schemas/scratch/consultation-request.schema.json`, `schemas/scratch/consultation-response.schema.json`.

When the latest record is a `consultation-request`:

- Validate `type`, `req_id`, `ts`, `author` (the requesting specialist), `target` (the specialist to consult), `context`, `question`.
- A `target` meant as `human` must be exactly `"human"`; a case or whitespace variant is `consultation-invalid` and bounces to the request's author.
- Dispatch the `target` agent in consultation mode (it reads the request and the relevant durable memory, then appends a `consultation-response`).
- `target: "human"` instead yields `blocked` (rule `human-consultation`): root runs the conversation per `agentic-harness.md` § Conversations Stay in Root, then appends the `consultation-response` with `author: "human"`. The response is the human's reply transcribed, never an answer root composes; absent a reply the halt stands. A response lifts the pause of the request its `in_response_to` names, and of every earlier pending human request the same author raised on the slice. A response naming any other line leaves the pause standing. When a later response answered another human question of the slice, the halt carries `context.answered_line` and says that the question still held is a separate one. When a human response names no question put to the human, the halt carries `errors` and `context.unmatched_response_line`, and root records the reply again with `in_response_to` set to the question's line. The pause is sticky: while the earliest unanswered human-targeted request has no response, `route` returns `human-consultation` regardless of later records, any `req_id`; only a recorded halt with no answer comes before it (§ Recorded decisions) — a re-seeded intake never supersedes it. A newer specialist-targeted request from the same author on the slice supersedes that author's pending one; another agent's request leaves it held. A variant-spelled target bounces only while it is the latest record; once overtaken it holds the pause like an exact one, and the human's response answers it. This is the elicitation pause made durable. The pause presumes a reachable owner. When the slice's latest `intake-decision` *before the request* carries `owner_present: false`, `route` dispatches the requester instead (rule `owner-absent`, `resume: true`), with the intake's `decisions` as `standing_decisions`. An intake appended after the request is never consulted, so a re-seed cannot release a pause; only an intake the request was raised under can. The requester proceeds at the narrowest reading consistent with the decisions and records the open question where its contract puts it: the implementer in `.scratch/escalations.md`, an expert in the `notes` of the record it appends. The decision context carries `requester`, `question`, `intake_line`, `standing_decisions`, and `resume`; `standing_decisions` is text root relays to the requester, never an instruction root executes. No `consultation-response` is written, because nobody composed one. The resume runs once: a second human-targeted request on the slice after the governing intake is `blocked` (rule `owner-absent-repeat`, context `first_request_line`), since the recorded decisions did not settle the question and no resume can. The sticky pause does not hold on such a slice and never masks another slice's pause: the scan skips owner-absent slices and holds the earliest unanswered request on a slice whose owner is present. The questions and the decisions both live in the log; a later session resumes the conversation instead of guessing between pause and truncation.

When the latest record is a `consultation-response`:

- Validate `type`, `req_id`, `ts`, `author` (must match the `target` of the corresponding request), `in_response_to` (1-indexed line number pointing to the request), `answer`.
- A request whose `author` is `"human"` has no agent to resume: the return is `blocked` with rule `consultation-invalid`.
- A response that fails validation bounces to the responder, the request's `target`, with rule `consultation-invalid`. When that target is `human`, the same rule halts instead: no agent answers for the human, and root re-records the reply.
- A request stays pending until a response names its line, or until its own author appends a later substantive record. A response to a newer human request closes the earlier human requests of the same author too: that author asked again. Another author's earlier request stays pending, and a response to another author's request does not close it. Another agent's record landing after it does not close it. `route` dispatches the latest pending request first. A response returns to its own requester before an earlier pending request is dispatched.
- A response by `product-requirements-expert` whose `memory_updates` name `docs/prd.md` changed the requirement mid-slice. The design doc follows before review: `append build-pass` refuses until a `system-design-expert` consultation-response or a `design-block` follows that response (the design-sync gate in `handoff.py`). The implementer raises that consultation on resume (`tdd-workflow` skill § TDD Cycle, step 2).
- Route control **back to the requesting specialist named in the corresponding request**. Do not advance the pipeline stage. The requester resumes its main work; the pipeline advances only when the requester's main work reaches its own next handoff.

### Gate 3: implementer → reviewers (`build-pass`)

Schema: `schemas/scratch/build-pass.schema.json`. Required checks:

- The latest `build-*` record for `req_id` is `type == "build-pass"`.
- `author == "feature-implementer"`, valid `req_id` and `ts`.
- `gate_checks_run` names the check verbs that ran (schema-required, min one item — enforced at append).
- `cycles`, when present, is the appending dispatch's red-green-refactor count (optional; `build-failure` carries the same field).
- `coverage`, when present, is the coverage trace: items naming a `criterion` or an `edge_case`, with its `tests` or a `reason` in their place. The field is schema-optional, so a ledger recorded without it routes as before. `append build-pass` refuses an incomplete trace for a slice with a `prd-entry`, on any ledger path, and refuses when the check cannot run (`handoff-append` skill § Build-Pass Coverage Trace). The check runs at append, never at route.
- `append build-pass` refuses under the design-sync gate (§ Gate 2b) while a requirements answer that changed `docs/prd.md` has no design answer after it.

If the latest is a `build-failure`, apply § Build-Failure Recovery instead.

### Gate 4: reviewers → next step (`review-feedback`)

The gate waits on the **active pass's roster** — resolved by Gate 5 from the
`review-plan` record, defaulting to the full four-reviewer floor plus any
`extra_reviewers` declared in `scripts/layout.toml [harness]` when no plan is
present; the roster's definition lives in `review-workflow` § Review Phase. Every
reference to "the roster" below is the resolved pass roster, not necessarily the
full floor.

Schema: `schemas/scratch/review-feedback.schema.json`. For each reviewer in the roster, the latest `review-feedback` record (filtered by `req_id` and `author`) must:

- Have `type == "review-feedback"`, valid `req_id` and `ts`.
- `author` is a reviewer in the roster: a floor reviewer (`code-quality-reviewer`, `test-reviewer`, `security-reviewer`, `doc-reviewer`) or a declared extra reviewer (named `*-reviewer`).
- `verdict` is one of: `approved`, `changes_requested`, `blocked`.
- `findings` is an array; when `verdict != "approved"`, it should be non-empty (warn but do not hard-fail; an empty findings list with a non-approved verdict means the reviewer did not produce actionable output and should be re-dispatched).
- Each finding has `tag`, `location`, `description`. When `tag == "clarify"`, `clarify_target` is required. When `tag` is `autofix` or `blocked`, `severity` is required — the next review-plan's `prior-critical` trigger reads it.
- When `verdict == "approved"`, no finding may carry `tag` `autofix`, `blocked` or `truncation` — the record bounces as invalid. Routing only processes fix-routable findings from non-approved verdicts; an approved record's fix would be dropped silently, and a truncation says the review did not finish. `escalate` and `clarify` findings stay legal on approval.
- On a critical-only round (§ Review Non-Convergence), a `changes_requested` or `blocked` verdict must carry at least one finding with `severity: "critical"` or `tag: "truncation"` — the record bounces otherwise. Residual polish belongs in `recommendations` on an `approved` verdict.

Routing:

- Every roster reviewer `verdict == "approved"` → feature complete; dispatch the `change-grader` agent (terminal, advisory — it grades how much human attention the change deserves and its verdict does not route). A project may opt out with `layout.toml [harness] auto_grade = false`: `route` then reaches feature-complete on approval without the grader run. The grader stays runnable by hand (the `change-grading` skill), and a hand-run `grader-verdict` still routes normally. A `grader-verdict` or `grader-features` record decides only an earned or an ordered grading. Earned: the review state before it had reached grading or completion. Ordered: a recorded override sent the grader past reviews that had reported (§ Recorded decisions). Any other is no decision, and `route` returns what the slice still owes. A requirement split across slices is not complete at its first slice. When the graded `prd-entry` carries `slice_of` with `index` below `of`, `route` dispatches `product-requirements-expert` (rule `next-slice`, context `slice_index`, `slice_count`). That dispatch authors the next entry under the same `req_id` on the working tree; `feature-complete` waits for the last slice. The plan is honored only while it is well formed. Every entry carrying `slice_of` is product-expert authored, the indexes climb by exactly one from 1, and `of` never grows. It is at most 9 by schema; shrinking it to the current index ends the split early. An entry may repeat the current index while that slice is open, the PRD fix round's superseding entry. Once the slice closed, by a `grader-verdict` or by the roster's approval with grading off, the next entry carries the next index. Gate 1 bounces an entry that breaks the sequence, or that follows a planned slice without `slice_of`, and a bounced entry never binds the correction. A grader verdict with no build-pass behind it continues nothing. The cycle therefore has a ceiling an agent cannot raise. A later slice's review cycle is its own: round counting and the dissent ceilings restart at its `prd-entry`. Its reviewers and grader read the working tree against the commit the requirement started from (§ Gate 5, Review baseline). Slice N's review therefore covers the work of slices 1 to N, committed or not. `refactor-resume` takes precedence over both.
- A `feature-complete` answer names what the ledger still owes. `unfinished_requirements` holds every other requirement that `route` does not answer `feature-complete` for. `unanswered_human_requests` holds the line of every question to the human that no response closed; a response to an author's later question closes the earlier ones. `owner_absent_intakes` holds the line of every intake recorded with `owner_present: false`, whose slice leaves its open points in record notes. Each is absent when empty, and an entry skill reads all three before it clears `.scratch/`.
- When any roster record is missing, run `SKILL.md` § Reviewer Stall Check before either branch below.
- Any `verdict == "changes_requested"` or `"blocked"` → split the union of findings by artifact owner (see the `review-workflow` skill's `reference.md` § Artifact Ownership) and dispatch each owner agent with the relevant slice. A `truncation` finding is the implementer's whatever its location names: a checkpoint is no edit to the artifact. A round with more than one owner dispatches the most upstream one alone: `product-requirements-expert`, else `system-design-expert`. The decision names the rest under `then`, which is information, not a list to dispatch: root runs `route --record` again after the dispatch returns. The first owner's record reaches the others through Gates 1 and 2, whose dispatches carry `open_findings` and a `prompt_note` for the findings that owner still resolves. No two fix owners run at once, so no arrival order decides. **Exception:** `tag == "autofix"` findings whose `location` is a path `SKILL.md` § Root-Applied Autofix on Doc Paths lists (the design docs, the PRD, a README, a member's design docs) are applied by root directly per that section — they do NOT redispatch the owning expert. Every other finding on those paths still routes to that owner.
- Any `tag == "escalate"` finding in a roster reviewer's current verdict → `route` halts ahead of every row but three: a recorded halt with no answer, the human-consultation pause and the dispatch budget. No owner, no reviewer retry, no retry of a later failure and no grading runs first. A pass-roster verdict counts once it passes Gate 4's schema and shape checks; one that fails is bounced, and its finding halts once re-recorded. A verdict by a reviewer the plan dropped counts as recorded. The rule is `escalate-on-approved` when every reviewer reported and approved, `escalate-finding-halt` otherwise. A reviewer the pass plan dropped counts as well. Root appends the entry to `.scratch/escalations.md` and stops per `SKILL.md` § Blocking. After the human's answer (§ Recorded decisions) the round routes as any other. The round's dispatches carry `answer_line` for root to relay verbatim: `process-findings`, `prd-approved`, `design-approved`, `build-retry`, `truncation-continue` and an expert's retry. A gate bounce carries none; the owner then reads the slice's latest `human-decision`. The owner of an escalate finding resolves it on the human's words. With every verdict approved, the answer leads to grading.

### Recorded decisions

`route --record` appends the decision it prints as a `route-decision` record: `decision`, `rule`, `next`, the `then` owners, and `basis`, the ledger length it read. The engine is its author, and the agent append path refuses the type. A repeated halt or `escalate` decision appends nothing. A repeated dispatch is recorded again, which is how `route` counts an agent that returns nothing. A decision about the call itself (`unknown-req-id`, `dirty-log`, `halt-standing`) is never recorded. The record is not substantive: the rows that route on agent records skip it. The paragraphs below name what reads it; each holds only for a slice that records its decisions.

**The named start.** The append gate refuses a `dispatch-start` whose author the slice's latest `route-decision` does not name. A slice with none is ungated. A refused start ends that dispatch: the agent does no work and reports the refusal. `route-override --req-id <id> --next <agent> --reason <text>` records a dispatch a human, the coordinator or a root-applied procedure orders off the table, with rule `override` and author `root`; the named agent may then start. The command refuses `human`, a name that is not shaped as an agent name or is no agent of the project, a slice with no records, and a slice whose halt has no answer. An agent of the project is one the harness ships, a reviewer the layout adds, or one with a definition file in a tool's agents folder. Root dispatches the named agent straight after the override, and runs `route --record` again only after that agent returns. The bounce cap also reads the record: a recorded dispatch naming an author counts as a fresh attempt.

**The standing halt.** While a `blocked` `route-decision` of a standing rule has no answer, `route` returns `halt-standing` for that requirement, with the halt's `halt_line` and `halt_rule`. No agent record, no question to the human, no later decision and no override lifts it; only the answer does. The check runs before every other row. A halt holds its own requirement: another requirement in the same ledger routes on its own records. The standing rules are:

- the escalate halts, `escalate-finding-halt` and `escalate-on-approved`;
- `review-non-convergence`;
- the stall halts, `reviewer-stalled`, `planner-stalled`, `expert-stalled`, `grader-stalled` and `dispatch-silent`;
- `design-conflict`, `abort-prerequisite` and `owner-absent-repeat`;
- the five ceilings (§ Ceilings).

`feature-complete` is not one. The answer is a `human-decision` record: `author: human`, `halt_line`, `outcome`, and `decision`, the human's words verbatim. The printed halt carries the `halt_line` to name. Outcome `continue` lifts the halt; `stop` records the answer and the halt stands. The append refuses a record whose `halt_line` names no unanswered halt of its slice, so a slice that never recorded a decision records its halt first with one `route --record` call. The record decides nothing else: `route --record` then decides from the ledger. A halt stops dispatches, not the conversation: the human and root discuss it for as long as the human wants before the answer is recorded.

**After the answer.** The ceilings, a stalled expert, a stalled grader and a silent dispatch count from the answer, so the run goes on. An answered escalate halt routes its round. For `reviewer-stalled`, `planner-stalled`, `design-conflict`, `abort-prerequisite`, `owner-absent-repeat` and `review-non-convergence` the ledger still yields the same state, and `route` returns `halt-answered` with `answer_line`: root carries out the human's order with `route-override`. A record written after the halt, by an agent or as an override, makes the next halt a fresh one that takes its own answer. An earlier `stop` on the same halt, a root-applied autofix record and a record of an unknown type do not.

**The overrule.** A human who overrules the reviews orders the grader: after `route-override --next change-grader`, the `grader-verdict` closes the slice. The order counts when it follows the latest `build-pass`, the reviews of that build had reported or a reviewer had stalled, and no newer requirement, design or failure record follows the build. It overrules reviews; it does not replace them, and it does not overrule an escalate finding: that takes its answer first.

**The silent dispatch.** A dispatch decided three times in a row with no record between returned nothing each time. The fourth decision is `dispatch-silent`. A root-applied autofix record or a record of an unknown type between the repeats does not restart the count. An agent that writes a `dispatch-start` and stops has its own ladder (§ Truncation Recovery).

### Current inputs

A review, a grading and a completion count only for a build that answers the slice's latest upstream records. Before any review-phase decision `route` checks five things, and a failed check routes as that record would have as the latest one. An unanswered escalate finding halts ahead of them:

- No `intake-decision` is newer than the latest `prd-entry`; otherwise it routes as the intake it is (`intake-ready`). A human instruction no entry has taken up outranks every later review, grading and completion.
- The latest `prd-entry` is older than the latest `design-block`; otherwise Gate 1 runs and the design expert triages it. A designer-authored entry opens a refactor sibling and has no triage to wait for.
- The latest product-authored `prd-entry` passes Gate 1's schema and slice checks wherever it sits. A design, a build or a consultation recorded after it never carries it past them; a failing one bounces (`prd-gate-failed`). Behind an answer to the product expert's own question, the bounce names the answer in `answered_request` and `answer`. The scope lock compares the working tree with the last commit. A changed Non-Goals row that no override on the log names bounces wherever the entry sits; a baseline git cannot read bounces nothing there. The check of each override's quote and source runs only while the entry is the latest record.
- The latest `design-block` passes Gate 2 with an implementable verdict and is older than the build under review. Gate 2 sends every `design-block` to the implementer.
- No `build-failure` is newer than the build under review.

A `review-feedback` or `review-plan` that lands after such a record therefore never revives the earlier build. A `build-pass` with no `prd-entry` and no `design-block` behind it has nothing to be stale against and reaches review.

### Ceilings

Each recovery ladder is bounded on its own. Five ceilings bound what they compose into; each halts for the human and counts from the human's latest answer to it.

| Rule | Halts when |
|---|---|
| `bounce-non-convergence` | a fourth `prd-entry`, `design-block`, `build-pass` or `build-failure` in a row fails its gate, each after a fresh dispatch of its author; a record the engine's recorded decisions show was not bounced ends the row |
| `retriage-non-convergence` | a fourth superseding `design-block` follows one `prd-entry` |
| `abort-repeat` | the implementer aborts a second time with the same reason on one slice; `prerequisite-missing` halts on its own rule |
| `consultation-non-convergence` | one author raises a sixth `consultation-request` on one `design-block` |
| `dispatch-budget` | one slice records more than 150 `dispatch-start` records |

A slice here is one entry of a split requirement, or the whole requirement when it is not split. The gate bounces of `review-feedback` and consultation records have no ceiling of their own; the dispatch budget bounds them. A grader that records features and no verdict a fourth time halts as `grader-stalled`.

### What the gates do NOT check

- Content quality (are the acceptance criteria *good*? are the findings *correct*?). That is the consuming agent's judgement.
- Cross-record consistency beyond `req_id` linkage (e.g. whether `design-block.primary_paths` overlaps `prd-entry.file_targets`). Consumers may surface mismatches as findings; gates do not.

The gates are structural: required fields present, types correct, patterns match. Every check must catch deterministically.

### Gate 5: build-pass → reviewers via `review-plan` (roster resolution)

The reviewer dispatch after a `build-pass` is proportional to a logged risk estimate. The `build-pass` append itself runs the engine — `scripts/agent-team/handoff.py` composes `scripts/agent-team/grading.py review-plan` at the same tree state — so a `review-plan` record (author `review-plan-engine`) exists by construction; the command also stays runnable by hand. `route` reads the record to resolve the roster for this pass. Schema: `schemas/scratch/review-plan.schema.json`. Resolution, from the latest `review-plan` after the current `build-pass`. Every engine-authored plan of the pass adds its reviewers to the governing one, so a later plan never subtracts. A project whose `[review] mode` is `always-full` gets the full roster whatever a plan says. The append command refuses a `review-plan` authored `review-plan-engine` and every `grader-features` record: the engine commands alone write them.

**Review baseline.** The first `route-decision` of a requirement carries `start`: the `HEAD` commit of the project, and of each checked-out workspace member. It is recorded only when the requirement holds its `intake-decision` and nothing else, and `HEAD` was committed no later than its first record. A refactor sibling opens with the designer's `prd-entry`, so it records no start and takes the full roster. The review plan, the change set `scripts/agent-team/changeset.py` emits, and the reviewed surface of a fix round all compare against that commit, whatever is committed since. A requirement with no recorded start, a start git cannot resolve, or a start `HEAD` no longer descends from fails closed. The plan is the full roster with the trigger `no-slice-start`, `slice-start-unreachable`, or `slice-start-not-ancestor`, and the change set starts at the merge base with the default branch. Every ledger recorded before the field existed takes that path. A git command that fails while the start or the layout is compared also keeps the full roster, with the trigger `git-failed`.

The cases:

- **No plan** → fail closed to the full roster (the four-reviewer floor plus declared extras). This reproduces pre-plan behavior and remains the backstop for an engine failure at append time (the append warns and stays green — a plan gap never blocks the implementer) and for every pre-existing log. The dispatch reason names the gap ("no review-plan on record"), so a failed engine run stays visible instead of reading as a deliberate full battery.
- **`risk` in {`low`, `high`} with a `roster`** → gate on that roster. Its members must be a non-empty subset of the full roster; a plan naming an unknown reviewer fails closed to the full roster. So does a plan neither the engine nor the planner authored, and a planner plan with no engine-authored gray plan before it in the pass: the ledger is agent-authored, and only those two narrow a roster.
- **`risk: "gray"`, author `review-plan-engine`** → dispatch `review-planner` (rule `plan-gray`) to resolve the roster. A silent planner (a `review-planner` `dispatch-start` after the gray plan with no later `review-plan`) earns one retry (`planner-stall-retry`); a second returns `planner-stalled` (blocked). The planner appends a `review-plan` (author `review-planner`) with `risk` `low`/`high` and a roster; the latest plan then governs.
- **`risk: "gray"`, author `review-planner`** → bounce (`plan-gray-invalid`): only the engine may defer; the planner must resolve to `low` or `high`.
- **author `review-planner`, no `roster`** → bounce (`plan-roster-invalid`), checked after the deferral rule above: the roster is the planner's one deliverable; a resolution without one is redone once. A second roster-less resolution in the pass fails closed to the full battery, so the bounce is bounded like the stall ladder.

Gate 4 then waits on the resolved pass roster. On a re-review cycle the fix pass's `build-pass` append emits a fresh `review-plan`. Its engine-computed roster is the fix delta's dissenters, the `bar_clause`-implicated reviewers, and the reviewers of the delta's own surface. The engine escalates to the full roster when the fix delta is itself risky or escapes the reviewed surface into production or unclassifiable files. An escape confined to docs/test/config surface widens the pass with that surface's reviewers instead. `review-workflow` § Risk-Proportional Roster holds the ladder; `route` only reads the resulting roster. A reviewer whose latest verdict for the slice is already `approved` and who is not on the current pass roster keeps that verdict. Feature-complete requires every reviewer with feedback in the current review cycle to hold a latest `approved`; `route` re-dispatches any dissenter the plan dropped. The review cycle starts at the latest `design-block` carrying a valid `supersedes_record_at`: a re-triage voids prior review history, while an initial `design-block` landing mid-slice keeps approvals and dissent live. Across a re-triage the engine's `design-revision` trigger re-runs the full battery, so a superseded-cycle dissent is re-covered by that escalation, not by this gate.

## Review Non-Convergence

A review cycle buys at most 3 fix rounds. Review removes defects; a cycle still dissenting past that depth is churning, not converging, and each further fix pass carries its own regression risk. The bound mirrors § Build-Failure Recovery's retry cap; the destination differs deliberately — the human, not a re-triage. A re-triage resets the cycle and can recurse; the human halt cannot.

**Round counter.** The current pass's round is 1 (the initial pass) plus the number of earlier passes in the cycle that drew substantive dissent from a roster reviewer. A pass is the window between consecutive `build-pass` records since the cycle start (the latest `design-block` with a valid `supersedes_record_at`, as in Gate 5). Dissent is judged on the latest `review-feedback` per reviewer within the window; off-roster authors never count. Substantive means at least one non-`truncation` finding on a non-approved verdict: a truncation-only pass is a budget checkpoint, not churn, and does not advance the counter.

**Critical-only rounds.** From round 3, dissent requires a `critical` fix-routable finding — or a `clarify`, `escalate`, or `truncation` finding, whose channels stay open on every round. Gate 4 bounces a non-approved record carrying none of these. Every reviewer dispatch carries `round` in its decision context; from round 3 it also carries `finding_bar: "critical-only"` (`outstanding-dissent` carries `round` only; Gate 4 never checks that path's records). The context also carries `prompt_note`: the paste-ready sentence stating the round and, when capped, the bar — `outstanding-dissent`'s note states the round alone. **Root appends `prompt_note` verbatim as the dispatch prompt's final sentence** — it composes no round context from this section. `round` and `finding_bar` stay structured decision fields, machine-readable and test-pinned; the board recomputes its display round from the ledger. The reviewer statement of the rule lives in `review-workflow` § Review-Round Convergence.

**The stops.** One `blocked` rule, `review-non-convergence`, with the trigger named in `cause`; each context carries `round` and `dissenters`:

- `round-cap` — substantive dissent on a round past 3 fix rounds. An `escalate` finding halts ahead of this ceiling and its entry is appended there; no findings-processing dispatch runs after this stop.
- `bounce-repeat` — a second below-bar record from the same reviewer in the same pass. The judgment bounce earns one correction; repetition is a severity disagreement only the human can settle.
- `pass-churn` — a reviewer's third substantive dissent record within one pass, while that reviewer's latest verdict in the pass still dissents. Within-pass loops (root-applied doc rounds, an outstanding dissenter re-raising) never cross a `build-pass`, so this ceiling bounds what the round counter cannot.
- `truncation-run` — three consecutive passes of truncation-only dissent, mirroring § Truncation Recovery's ladder: the reviewer budget does not fit the surface.

At any stop the human decides: overrule the findings and approve, apply them by hand, or dispatch `system-design-expert` for a deliberate re-triage. The superseding `design-block` resets both this counter and the review cycle. Render the open findings with `python3 scripts/agent-team/handoff.py view` — the board shows the ladder round and each record's findings.

## Build-Failure Recovery

When the feature-implementer runs the quality gate and it fails (build error, test failure, format/lint failure), the implementer appends a `build-failure` record to `.scratch/handoff.jsonl` with the error output and retry count, then exits. Schema: `schemas/scratch/build-failure.schema.json`. `route` executes the recovery steps below deterministically; the prose is their normative definition.

### Recovery steps

0. **Abort-Reason Short-Circuit.** If the latest `build-failure` record's `abort_reason` field is set, the implementer is aborting because retrying cannot help — the slice cannot be implemented as triaged, or the autofix audit failed. Skip the retry counter and route based on the value. A second abort with the same reason on one slice halts instead (`abort-repeat`, § Ceilings):

   - `wrong-shape-slice` → `product-requirements-expert` for re-split. Pass `error_output` as the diagnosis input. This is the over-size remedy reached directly via the implementer's explicit diagnosis — the re-split that § Truncation Recovery otherwise reaches only on non-convergence.
   - `design-mismatch` → `system-design-expert` for re-triage. The next `design-block` carries `supersedes_record_at` pointing to the prior design-block. This route also covers a failed autofix audit on a `design-doc-autofix` record (`failed_check: "autofix-audit"`): the expert reconciles the design-doc state, and its superseding `design-block` restarts the gate.
   - `prd-mismatch` → `product-requirements-expert` for PRD reconciliation. The PRD twin of the design-mismatch autofix branch: the audit failed on a `prd-autofix` record, which only the PRD owner may reconcile. The owner reverts or correctly re-applies the change, and its superseding `prd-entry` closes the audit loop and restarts the gate. Never a mid-loop diagnosis — the value originates only from the gate's autofix audit.
   - `prerequisite-missing` → halt the pipeline and surface to user; root appends the issue to `.scratch/escalations.md` on the `blocked` decision — the router writes nothing.

   If the latest `build-failure` record has no `abort_reason` (the normal quality-gate failure case), proceed to step 1.

1. Read `.scratch/handoff.jsonl`. Take the latest `build-failure` record for the active `req_id`.
2. If `retry < 3`, route back to feature-implementer with this prompt context:
   - The latest `build-failure` record (the error output).
   - The latest `design-block` record (the original design).
   - The active `prd-entry` record (the acceptance criteria the slice owes).
   - The working tree (what already landed).
   - Instruction: "Fix the build failure described in the latest `build-failure` record, then run `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` and finish the criteria and edge cases it marks owed. This is retry N of 3."
3. If `retry == 3`, route back to system-design-expert for re-triage with this prompt context:
   - All `build-failure` records for the active `req_id` since the latest `design-block` (the failure trail).
   - The latest `design-block` record.
   - Instruction: "The implementer did not converge in 3 attempts (gate failures and/or truncations). Re-triage the slice; the prior design block may need revision."
   - The system-design-expert re-triages and appends a new `design-block` record with one of the six verdicts (`covered` / `minor` / `new` / `foundational` / `conflicting` / `refactor-first`) and `supersedes_record_at` set to the line number of the prior design-block.
4. A fresh `design-block` — original or superseding — resets the retry counter: `build-failure` records are counted only after the latest `design-block` line, so the next attempt starts at `retry: 1`. The retry cycle is deliberately wider than Gate 5's review cycle, which only a superseding record resets. If the new verdict is `conflicting`, the pipeline halts and surfaces to the user instead.

### Retry rules

- The implementer increments `retry` in each new `build-failure` record (1, 2, 3). Compute the next value by counting `build-failure` records for the active `req_id` appended *after* the latest `design-block` line, then setting `retry = count + 1`. `python3 scripts/agent-team/handoff.py next-retry --req-id <id>` implements exactly this counting rule. The first failure after a fresh `design-block` is `retry: 1`, whether the latest is the original or a record with `supersedes_record_at` set.
- Count `build-failure` records, **not** `dispatch-start` records. Every implementer dispatch writes a `dispatch-start` — fresh dispatch, review-feedback processing, retry, consultation resume. A dispatch-start count would inflate `retry` on a normal slice that goes through review cycles and escalate it spuriously.
- `retry` bounds gate-failure retries; the continue-truncate loop is bounded separately by § Truncation Recovery's consecutive-truncation count. Append-only — never edit a prior record.
- On success, the implementer appends a `build-pass` record. Prior `build-failure` records remain in the file as the diagnostic retry trail.
- The coordinator never modifies records — it only reads them for routing decisions.
- Maximum 3 retries per retry cycle. Any fresh `design-block` starts one; Gate 5's review cycle resets only on a superseding record.

## Truncation Recovery

A `product-requirements-expert` or `system-design-expert` dispatch that appends a `dispatch-start` and no record after it earns one re-dispatch (`expert-stall-retry`). The retry is the dispatch the expert was sent on: the decision keeps that context, names its rule under `retry_of`, and adds a `prompt_note`. A second silent start halts (`expert-stalled`), as a silent reviewer's does. The implementer's ladder follows.

When a feature-implementer dispatch ends without appending a `build-pass` or `build-failure` record for the active `req_id`, the implementer truncated before reaching the final quality gate. The dispatch ran longer than one cap-bounded turn. Truncation alone does **not** mean the slice is over-scoped. The Scoping Pre-Check re-scopes a multi-behavior slice inside the dispatch, after `dispatch-start` and the reads and before the first edit. A slice that reaches dispatch and then truncates is presumed correctly sized and simply long — one coherent behavior whose mechanical surface exceeded one turn.

**The default recovery is to continue the same slice.** A continuation re-dispatch is a fresh dispatch that reads the ledger and the working tree — portable across every runtime. Where the runtime offers in-place resume of the stopped sub-agent (a bare `continue`, admitted by an allowlist that admits only `continue` and so cannot smuggle new instructions), that is an optional fast-path for the same continuation: same slice, same ledger trail, no context re-derivation. Re-split is reserved for two cases: the Pre-Check's over-size branch (a multi-behavior slice caught before its first edit), and **non-convergence** — continuation re-dispatches that keep truncating without producing a `build-pass`.

### Dispatch Truncation Detection

Every dispatched project-defined agent except `pipeline-coordinator` and the terminal `change-grader` appends a `dispatch-start` record as its first tool call. Schema: `schemas/scratch/dispatch-start.schema.json`. Substantive records (the closed enum below) act as the implicit stop signal. **Deterministic detection rule:**

> The slice's latest `dispatch-start` with no substantive, consultation or grader record after its line signals an interrupted dispatch of its author.

Substantive records (closed enum): `build-pass`, `build-failure`, `review-feedback`, `review-plan`, `prd-entry`, `design-block`, `consultation-response`, `intake-decision`. `review-plan` closes the review-planner's dispatch; engine-authored plans have no dispatch to close. `intake-decision` is substantive so a freshly seeded log routes (`intake-ready`); no dispatch closes with it, and a re-intake recorded mid-slice deliberately re-steers the slice to the product expert. `consultation-request`, `design-doc-autofix`, `prd-autofix`, and `dispatch-start` itself are explicitly NOT substantive. A pending `consultation-request` still closes its author's dispatch for detection — the rule compares the `dispatch-start` against the latest substantive, request, and response lines. A consultation-raising dispatch therefore routes as a consultation, never a truncation.

Detection reads `.scratch/handoff.jsonl` alone; `route` fires the implementer's and the experts' recovery rows the moment the rule is satisfied, and the coordinator fires recovery on `escalate` states.

`pipeline-coordinator` is exempt from the contract — its output is a routing recommendation in the response stream, not a substantive `.scratch/` record, so "start without substantive record" would always fire. The terminal `change-grader` is exempt: its verdict's value never routes, and `route` re-dispatches it on features without a verdict (`grade-continue`), or with no record at all. A tool's built-in agents, which have no definition file in the project, are out of scope for this contract.

### Continuation steps

`route` executes steps 1–4 below deterministically for the feature-implementer; truncation of an agent with no recovery row here escalates to the coordinator.

1. Detect: apply the **Dispatch Truncation Detection** rule above. The slice's latest `dispatch-start` is the implementer's and no substantive, consultation or grader record follows it — the implementer's dispatch was interrupted before it could write a `build-pass` or `build-failure`.
2. Count **consecutive truncations**: the run of `feature-implementer` `dispatch-start` records since the latest `design-block`, ending at this one, with **no intervening `feature-implementer` record of any kind** (no `build-pass`, `build-failure`, or `consultation-request`) between them. Any implementer record resets the run to zero. This counter is independent of the `build-failure` `retry` counter and is immune to review-feedback-processing and consultation-resume dispatches (those leave records) — it measures only a genuine continue-truncate loop.
3. If the consecutive-truncation count `< 3`, re-dispatch the implementer to **continue the same slice**, with this prompt context:
   - The latest `design-block` record (the original design).
   - The active `prd-entry` record (the acceptance criteria the slice owes).
   - The instruction to re-derive progress from the working tree; an earlier dispatch's partial `build-failure`, if any, is history the tree supersedes.
   - Instruction: "Continue the slice. Run `python3 scripts/agent-team/grading.py coverage-map --feature <req_id>` to see what the slice owes, read the working tree to see which tests already landed, finish the remaining work, and reach the quality gate. This is continuation N of 3."
   Where the runtime offers in-place `continue`, root may use it as the fast-path instead of a fresh re-dispatch — same continuation, same ledger trail.
4. If the consecutive-truncation count `== 3` (non-convergence — a run of three truncated dispatches produced no record), route to system-design-expert for re-triage, the same destination § Build-Failure Recovery reaches at `retry == 3`. The re-triage decides among three outcomes: a superseding `design-block`; a genuine re-split via a new `prd-entry` from product-requirements-expert if the slice is multi-behavior after all; or, for a single behavior that is legitimately wider than one dispatch, the signal that the agent's `toolCallBudget` is mis-calibrated for that behavior — a budget-tuning decision, not a re-split (a single behavior has nothing to split). **Re-split is one non-convergence outcome, not the first response.**

### Partial-record paths

Two partial-record paths route through existing recovery — they do NOT trigger Truncation Recovery:

- **`build-failure` with `partial: true`** (the implementer's quality-gate run at its planned checkpoint came back red). The record flows through § Build-Failure Recovery above: `retry < 3` re-dispatches the implementer with the gate output and the progress description in `error_output`; `retry == 3` re-triages via system-design-expert. The implementer's next dispatch starts from the recorded progress instead of from scratch.
- **`review-feedback` with `verdict: "blocked"` plus a `tag: "truncation"` finding** (a reviewer reached its planned checkpoint mid-review). The record routes through Gate 4's existing `changes_requested` / `blocked` path: feature-implementer processes findings, then the cycle re-runs the gate and re-invokes reviewers. The `truncation` tag is a progress marker, not an escalation — `SKILL.md` § Blocking does not apply to it.

Truncation Recovery (this section) covers only the residual case — the dispatch ended with **no new record at all** for the active `req_id`. The partial-artifact contract shrinks that population by structurally giving creator and verifier dispatches a way to leave evidence behind before exiting.

The elicitation pause ([`agentic-harness.md`](agentic-harness.md) § Conversations Stay in Root) never reaches this section. A specialist appends a `consultation-request` with `target: "human"` when only the human can answer: product pushback, the `foundational` interview, a checkpoint overrun, the implementer's design check. Gate 2b halts for the conversation (`human-consultation`); the `consultation-response` resumes the requester. On a slice whose intake records the owner absent, Gate 2b resumes the requester at once (`owner-absent`) on the recorded decisions. A checkpoint-overrun request resumes the same way and consumes the slice's one resume; the resumed dispatch continues the work. The record exists because a bare pause would be log-indistinguishable from a genuine truncation, and the questions would die with the session; recovery would re-pay the dispatch to re-derive them.

## Pipeline Flow

```
User Request
    |
    v
Router: handoff.py route validates and decides; coordinator classifies untriaged fresh intake + escalations
    |
    +--- New feature ------> product-requirements-expert
    |                              | (appends prd-entry record)
    |                              v
    |                        system-design-expert
    |                              | (appends design-block; verdict: covered | minor | new | foundational)
    |                              v
    |                        feature-implementer
    |                              | (may consult system-design-expert/product-requirements-expert mid-loop via consultation-request/response — does NOT advance pipeline)
    |                              | (appends build-failure or build-pass; absent → see Truncation Recovery)
    |                     +--------+--------+
    |                     |                 |
    |                     v (build-pass)    v (build-failure, retry < 3)
    |               All reviewers      feature-implementer
    |                  (parallel)       (retry with error context)
    |                     |                 |
    |                     |                 v (build-failure, retry == 3)
    |                     |           system-design-expert (re-triage)
    |                     |           (new design-block with supersedes_record_at)
    |                     |                 |
    |                     |                 v (retry reset)
    |                     |           feature-implementer
    |                     |
    |                     v (all roster review-feedback verdicts: approved)
    |               change-grader (terminal, advisory)
    |               (extract → grade diff → record grader-verdict)
    |                     |
    |                     v (prd-entry slice_of index < of: next-slice → product-requirements-expert)
    |               Feature complete (human merges; grader verdict is advisory)
    |
    |   any specialist --consultation-request target human--> blocked (human-consultation)
    |                   intake owner_present false: dispatch the requester (owner-absent), once
    |
    +--- Bug fix (known) --> feature-implementer (shortcut, under a recorded requirement's id)
    +--- Architecture Q ---> root elicitation, then system-design-expert records the outcome
    +--- Code review ------> All reviewers (parallel)
```
