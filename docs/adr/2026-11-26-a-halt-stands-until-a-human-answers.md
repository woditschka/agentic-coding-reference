# A Recorded Halt Stands Until a Human Answers

**Status:** Accepted

## Context

The 2026-11-26 process review found the pipeline's halts did not hold. `escalate-finding-halt` cleared on any later reviewer record, and a second `build-pass` lifted it, the round cap, and the stalled-reviewer halt. A human's decision at a halt had no record: "overrule and approve" could not be written down, and root dispatched agents while `route` still returned the halt.

A halt held only while it is the slice's latest recorded decision does not hold either. A five-view review on 2026-11-27 lifted such a halt without a human three ways:

- an override recorded after the halt became the latest decision;
- so did a question to the human, or a transient layout error;
- a `human-decision` written ahead of the halt answered it in advance.

The same review found two ceilings whose count no answer reset, so they halted again right after any answer. It also found an escalate round that reached `feature-complete` with no halt when the implementer's build landed first. A dispatch whose agent returned no record at all repeated without end.

Two constraints bound the answer. The harness runs on Claude Code, GitHub Copilot CLI and OpenCode, so no gap may be closed by a hook only one tool has. And the main session is a conversation with a research partner ([`agentic-harness.md` § How the Harness Behaves](../agentic-harness.md#how-the-harness-behaves)): what holds agents must not hold the human.

## Options Considered

1. **Hold every unanswered halt in the engine, and bound what an answer can be.** Chosen.
2. **Hold a halt while it is the slice's latest recorded decision.** Rejected: an override, a question, a layout error or an early answer lifts it, as the review showed.
3. **A hook appends a return marker when a subagent stops.** Rejected: hooks exist in one tool. A guarantee lives in the engine, and a hook may add convenience on top.
4. **Make every `blocked` decision stand.** Rejected: `feature-complete` is a halt, and the next requirement follows it.
5. **Let the answer carry the next dispatch.** Rejected: each halt would need its own vocabulary. The answer says continue or stop; `route` or a recorded override decides what runs.
6. **Keep the escalate round as a dispatch that halts afterwards.** Rejected: the halt then depends on which owner's record lands last. A halt that comes first has no order to depend on.
7. **Put the override and the answer behind a permission prompt.** Rejected: the prompt asks the human to approve an order the human just gave, and exists on one tool. A quoted subcommand passed the hook that tried it.
8. **Let a halt hold every requirement in the ledger.** Rejected: a human who opens or resumes another requirement would be answered with the halted one.

## Decision

**A halt recorded under a standing rule holds until a `human-decision` record lets the run continue.**

- **Every unanswered halt holds, not the latest decision.** `route` checks the slice's recorded halts before every other row.
- **Nothing else lifts one.** No agent record, no question to the human, no later decision and no override. `route-override` is refused while a halt has no answer.
- **The answer is bounded.** A `human-decision` names the halt's line, follows it, belongs to its requirement, and carries `outcome`: `continue` lifts, `stop` records the answer and the halt stands. The append refuses a record that names no unanswered halt. Root transcribes the human's words verbatim.
- **The standing rules** are the two escalate halts, `review-non-convergence`, the reviewer, planner, expert and grader stall halts, `dispatch-silent`, `design-conflict`, `abort-prerequisite`, `owner-absent-repeat`, and the five ceilings.

**The halt holds agents, not the human.**

- **A halt stops dispatches, not the conversation.** The human discusses it in the main session for as long as wanted, and the instruction given there is the answer.
- **A halt holds its own requirement.** Another requirement in the same ledger routes on its own records.
- **No prompt stands between the human's order and its record.**

**An answer lets the run go on.**

- **A count restarts at the answer.** The dispatch budget, the re-triage cap, the abort repeat, the consultation cap, the bounce cap, a stalled expert, a stalled grader and a silent dispatch each start a new count.
- **An answered halt whose state is unchanged is named as such.** `route` returns `halt-answered`, and root records the dispatch the human ordered with `route-override`. The halt is not recorded a second time. A record written after the halt is a state the human was not asked about, and makes the next halt a fresh one. The human's own earlier `stop`, a root-applied autofix record and a record of an unknown type are not.
- **Overruling the reviews has a record form.** An override that names the grader earns the grading, and the verdict that follows closes the slice. It counts after the latest `build-pass`, once that build's reviews reported or a reviewer stalled, and while no newer requirement, design or failure follows the build. It never overrules an escalate finding, which takes its answer first.

**An escalate finding halts before anything else in the review phase.**

- **The halt is the round's first decision.** Only a recorded halt with no answer, a question to the human and the dispatch budget come before it, so no fix owner, no reviewer retry, no later failure and no grading runs ahead of it. A reviewer the pass plan dropped counts; a pass-roster verdict Gate 4 bounces for its schema or shape does not, until re-recorded.
- **The answered round's dispatches name the answer's line** for root to relay: the findings dispatch, the two gate dispatches, a build retry, a continuation and an expert's retry. A gate bounce names none, and the owner reads the slice's latest `human-decision`.
- **The owner of an escalate finding resolves it on the human's words,** and may push back through a question to the human.

**A dispatch that returns nothing is bounded.**

- **`route --record` records a repeated dispatch.** Three in a row with no record between halt the fourth as `dispatch-silent`. A root-applied autofix record or a record of an unknown type does not restart the count.
- **A grader that records features and no verdict a fourth time halts** as `grader-stalled`.

All of it reads recorded decisions. A slice whose root never ran `route --record` has no halt to hold. Its escalate halt is still decided; answering it takes one `route --record` call, which records the halt the answer names.

## Consequences

**Positive**

- No record other than the human's answer lifts a recorded halt, and no override does.
- An answered halt is not asked twice, and no ceiling ends a run the human wants continued.
- No arrival order and no stalled reviewer decides an escalate round.
- Every loop the model check ran ends at a named halt in a slice that records its decisions.
- The ledger shows who decided to continue past a halt, and in whose words.

**Negative**

- The record's author is self-declared, and no tool prompts for either command. An agent with shell access can append a `human-decision` or run `route-override` as root would. The engine bounds what each does and cannot tell who ran it. An agent that forges an order to grade closes a slice whose reviews dissent.
- A root that omits `route --record` has no standing halt, no named start and no silent-dispatch count.
- The escalate halt reads the verdicts on the latest build. An agent that appends a new `build-pass` before root records the halt makes the finding one of an earlier build, and no halt follows.
- Plain `route` follows the latest record's requirement. An agent that appends a record under another requirement makes the next plain call answer for that one; the halted requirement keeps its halt.
- An escalate finding stops the round's other fixes until the human answers. An unattended run ends one fix round earlier than under option 6, which processes the findings before it halts.
- Root calling `route --record` four times with no dispatch between halts the slice. The count cannot tell a silent agent from a root that never dispatched.
- For a stalled reviewer or planner, a design conflict, a missing prerequisite, a repeated owner-absent question and a review that does not converge, the answer leads to `halt-answered`. What runs next is the human's order, recorded as an override.
- A human who drops a halted requirement leaves its halt in the ledger. `route --req-id` on it returns the halt until an answer is recorded.
- Some loops end only at the dispatch budget, after about 150 dispatches: a consultation the target answers with a design record, a re-triage that supersedes nothing, alternating failing build records, and the review-side gate bounces.
- An unrecorded escalate finding ends with its review cycle. A superseding design-block or a next-slice entry opens a new cycle, and only the new review can raise the finding again. A recorded halt holds, since no agent is named to write either.
- An order to grade that does not count, because the reviews had not reported, is still recorded and its grader still runs. Nothing warns root.
- A round past the review cap that also holds an escalate finding takes two answers: one to the finding, one to the cap.
- The ceilings' figures are set by judgment and a project cannot tune them.

## Acceptance

One dev sweep, three reps per task, on the tree that carries the change. It passes when:

- every rep clears the bench's bar;
- each task's mean whole-run spend is at or below its v0.4.13 mean plus 20%;
- every `dispatch-start` in the fifteen ledgers is named by the decision before it;
- no ledger holds a `dispatch-silent` halt;
- the only standing halt in a ledger is the refusal task's `owner-absent-repeat`.

A sweep reaches no ceiling and no answered halt on its own. Those rest on the suites and on a bounded model check run on 2026-11-27 over about 3 million router states with recorded decisions, human answers and an adversary in the model. It found no crash, no order dependence, no review of a stale build, and no record or record pair that moved a standing halt. The checker is not part of the repository.

**Result, 2026-11-27.** Arm `dev-1b5b8add-dirty`, on Claude Code, meets the five readings. 15 of 15 clear the bar. The task means are $2.80, $6.53, $8.10, $0.93 and $6.42 against v0.4.13's $2.71, $5.61, $7.57, $0.91 and $5.51: between 2% and 16% above, each inside the limit. The fifteen ledgers hold 128 decisions and 162 agent starts, every start named; one override; no `dispatch-silent`; the three refusal reps end on `owner-absent-repeat`.

The rep-set costs $24.78 against $22.33, 11% more, and the spread between reps on `specialty-directory` and `vets-specialty-filter` is five times v0.4.13's. Three reps carry it. One split the feature into two slices, the first split since v0.4.13's sweep, at $11.46. One sent a doc autofix root could not apply to its owner, whose rewrite pulled a triage, a build and a full review behind it, at $8.05. One spent a third review round on a single question about a brief, at $8.62. None is a routing error and no instruction of the agents that started them changed. The arm shows the change is safe on the path a sweep takes; it does not show the cost is level.

**Second arm, 2026-11-27.** Arm `dev-1fb61734-dirty` ran the same fifteen cells on the runtime as it ships, which adds the conversation wording and the doc-autofix order. 15 of 15 clear the bar, every one of 131 starts is named, and the rep-set costs $18.89, 15% under v0.4.13. Over the six reps of both arms the rep-set is $21.83 against $22.33, 2% under, and the task means sit between 13% under and 9% over. The two arms differ in what the agents found: 8 doc-reviewer dissents and one split in the first, 4 and none in the second, 26 builds against 21. Taken one rep index at a time, the two arms' six rep-sets range from $17.35 to $27.49. One three-rep arm does not resolve a 10% difference on this bench.

## Implementation

- `harness/core/schemas/scratch/human-decision.schema.json`, `harness/core/scripts/handoff/records.py` — the record and its `outcome`.
- `harness/core/scripts/handoff/ledger.py` — `STANDING_HALTS`, `unanswered_halt`, `halt_answer`, `answered_line`, `latest_answered`.
- `harness/core/scripts/handoff/routing.py` — `_standing_halt_row`, `_answered_halt`, `_silent_repeat`, `_escalate_row`, `_grading_ordered`, and the counts from the answer.
- `harness/core/scripts/handoff/gates.py` — `answer_names_no_halt`.
- `harness/core/scripts/handoff.py` — the override's refusals and the recorded repeat.
- `harness/core/.claude/skills/handoff-routing/route-spec.md` — § Recorded decisions and § Ceilings.
- `harness/rules-file/managed-chapters.md` — the human's instruction at a halt as its answer.
