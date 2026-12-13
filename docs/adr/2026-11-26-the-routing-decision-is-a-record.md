# The Routing Decision Is a Record

**Status:** Accepted (the override refuses a name that is no agent of the project, by [2026-12-13](2026-12-13-an-override-names-an-agent-of-the-project.md))

> Amendment 2026-12-13 ([an override names an agent of the project](2026-12-13-an-override-names-an-agent-of-the-project.md)): `route-override` also refuses a name the project carries no agent for. The record's form and the other refusals stand.

## Context

`route` folds the ledger and prints one decision. Nothing writes that decision down. The ledger holds what agents append afterwards, and every later `route` call infers from those records what was decided before: who was dispatched together, who started without being named, and whether a call repeats one already made.

The 2026-11-26 process review traced three defect classes to that inference.

- **Members of a round are guessed.** A findings round or an escalate round dispatches several owners, and the next call re-derives the set from the findings. The owners root actually dispatched may differ.
- **A dispatch no decision named is invisible.** In 25 of 97 runs, the tagged sweeps from v0.4.7 to v0.4.13 and a local one-rep sweep of v0.5.0, the product or design expert ran although `route` had not named it. The 31 dispatches cost $12.16, with $3.35 of follow-on work. Root made them on a prose fallback in the doc-autofix procedure.
- **A repeated call is indistinguishable from a new one.** `route` returns the same decision for the same ledger. Root acting on it twice dispatches twice.

The prose contract states the rule: root dispatches exactly `next`. No mechanism holds it, and on GitHub Copilot CLI and OpenCode no hook exists to hold anything.

## Options Considered

1. **Record every routing decision, written by the engine.** One record type, appended by the same call that prints the decision. Chosen.
2. **Record dispatches only.** Rejected: a halt and an escalation are decisions too, and a recorded halt is what a later human-decision record answers.
3. **Have root append the record.** Rejected: the root is a language model following a manual. A fact the engine computed is the engine's to assert.
4. **Make `route` stateful.** Rejected: the pure fold is what the replay, the fuzzers, and the model check drive. The record is written by the command-line wrapper, and `route_decision` stays a function of its input.
5. **Infer harder.** Rejected: the upstream-first order and the currency checks already removed the inference a rule can remove. What remains is a fact the ledger does not hold.

## Decision

**`route --record` appends a `route-decision` record for the decision it prints.**

- **The engine is the author.** The record's `author` is `route-engine`, and the agent append path refuses the type.
- **It holds the decision.** `decision`, `rule`, `next`, the `then` owners when present, and `basis`, the ledger length the decision read.
- **A repeated halt appends nothing.** A `blocked` or `escalate` decision that repeats the slice's last record is printed and not written again. A repeated dispatch is written: the repeats are the trace of an agent that returns nothing ([the standing halt](2026-11-26-a-halt-stands-until-a-human-answers.md)).
- **It is not substantive.** The rows that route on agent records skip it. The named-start gate reads it, and so do the standing halt, its answer, the silent-dispatch count, the bounce cap's fresh attempt and an order to grade.
- **An agent start must be named.** Once a slice holds a `route-decision`, the append gate refuses a `dispatch-start` whose author the slice's latest decision does not name, so every start after a halt is refused. A refused start ends the agent's dispatch. A slice with no `route-decision` is ungated, so a ledger from an older harness and a root that omits the flag behave as before.
- **A decision off the table is recorded as one.** `handoff.py route-override --req-id <id> --next <agent> --reason <text>` appends a `route-decision` with rule `override`, for the dispatches a human or the coordinator orders. It refuses `human` or a name that is no agent name, a requirement with no records, and a slice whose halt has no answer.
- **Root runs `route --record` in the pipeline loop.** A guard that only inspects the state runs `route` without the flag.

## Consequences

**Positive**

- The `dispatch-start` of an agent the router did not name is refused, on every tool.
- The members of a round are read from the ledger.
- The ledger alone shows what the router decided and when, halts included.
- An off-table dispatch leaves a record with its reason.

**Negative**

- The record does not say whether a named agent returned. A `route` call made while agents run still reads them as stalled. A return marker needs a hook and is a separate decision.
- The ledger grows by about one line per decision.
- The gate refuses the doc-autofix fallback that tells root to dispatch the owning expert. That procedure changes with this decision: the fallback becomes a recorded override.
- Root's manual changes, and every agent's first append can be refused. The arms below measured agents and root following it on Claude Code only.
- A root that never passes the flag gets none of this, and nothing forces the flag.
- The gate checks a self-declared author on one record type. An agent that skips its `dispatch-start`, or writes it under a named agent's name, passes.

## Acceptance

One dev sweep, one rep per task, on the tree that carries the change. It passes when every rep clears the bar, every ledger holds a `route-decision` before each agent start, and no start was refused for an agent the decision named.

**Result, 2026-11-26.** Arm `dev-6679718b-dirty`, on Claude Code 2.1.332, clears every reading. 5 of 5 hold the bar. The five ledgers hold 35 routing decisions and 38 agent starts; the decision before each start names its agent. No start was refused and no override was recorded. Four ledgers end on a recorded halt; one ends on the grader's verdict after a recorded `grade`. The `vets-specialty-filter` rep rewrote its requirement in a fix round, and the rewrite was triaged before the implementer ran. The rep-set costs $19.77 against $23.28 for a local one-rep sweep of v0.5.0 on the same accounting, read beside it and not as a gate. The label's `-dirty` marks one untracked notes file.

The arm ran Claude Code only. No round held findings for two owners, and no ceiling was reached.

**Second arm, 2026-11-27.** Arm `dev-fc33f96b-dirty` ran three reps per task on a tree whose recorded halt held only while it was the slice's latest decision. 15 of 15 hold the bar. The fifteen ledgers hold 118 routing decisions and 152 agent starts; the decision before each start names its agent, and no start was refused. Four rounds held findings for more than one owner and ran them upstream first. One override was recorded: a doc-reviewer autofix on `docs/prd.md` whose fix was no literal replacement, redispatched to its owner with that reason. That rep ran its owners downstream first, since the implementer had already built. The rep-set mean is $21.39 against v0.4.13's $22.33, both as whole-run spend with grading included; the trend's agent-spend column reads $19.70 against $20.68. Four tasks cost the same or less; `visit-edit` costs 17% more, on two reps whose doc finding sent the product expert through a rewrite and a triage. No ceiling was reached. The refusal task's three reps end on `owner-absent-repeat`. The arm did not exercise that halt as a standing one, or the count of repeated dispatches: its tree held neither. [The standing halt's arms](2026-11-26-a-halt-stands-until-a-human-answers.md#acceptance) ran on trees that hold both.

## Implementation

- `harness/core/schemas/scratch/route-decision.schema.json` — the record.
- `harness/core/scripts/handoff.py` — `route --record` and `route-override`.
- `harness/core/scripts/handoff/gates.py` — the named-start gate.
- `harness/core/scripts/handoff/records.py` — the record type.
- `harness/core/.claude/skills/handoff-routing/SKILL.md`, `route-spec.md` — the loop and the gate.
