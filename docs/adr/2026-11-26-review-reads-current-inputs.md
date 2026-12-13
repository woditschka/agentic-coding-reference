# A Review Counts Only for Current Inputs, and Recovery Is Bounded

**Status:** Accepted (the bounce count reads the recorded decisions since 2026-12-13; see note)

> Amendment 2026-12-13: `bounce-non-convergence` stops counting at a record the engine's recorded decisions show was not sent back at its gate. A record with no recorded decision after it still counts. A loop a human keeps alive by override after a passed gate is not capped; each round needs a typed override.

## Context

Ten reviewers examined the pipeline process on 2026-11-26: order dependence, the state machine, the recorded ledgers, prose against engine, recovery paths, event sourcing, workflow patterns, scale-out, a bounded model check, and the day's own changes. Each drove the real router. The reviewer fan-out held in every test: 692 recorded parallel windows and every interleaving the model check enumerated gave one decision.

Two causes sat under most of the remaining findings.

`route` decides on the type of the latest substantive record, and its review phase takes the latest `build-pass` without asking whether a newer record has overtaken it. One late `review-feedback` after a `build-failure`, a `conflicting` design, or a rewritten requirement revived the stale build and reached `grade`. A `grader-verdict` as the last record closed a slice with no review check. A gate ran only while its record was the latest one, so a `build-pass` after an invalid `design-block` went to review.

Each recovery ladder is bounded, and the ladders reset one another. A superseding `design-block` restarts the review round; a reviewer ran 40 rounds at round 1. Three build failures hand to a re-triage that resets the retry count. A gate bounce re-dispatches its author with no count. Consultations have no ceiling and reset the truncation run. No requirement carries a budget.

The reviewers also found a question dropped when another agent's record landed after it, in two recorded runs, and a product or design expert that started and closed nothing left to the coordinator with no retry and no halt.

## Options Considered

1. **Check currency where the review phase starts.** Before any review-phase decision, `route` confirms the build answers the latest requirement, design, and build result. Chosen.
2. **Record the dispatch as an event and derive currency from it.** It would also remove the inference behind joins, open branches, and timeouts. Not taken here: it adds a record type, an append gate, and a contract change for every agent. [The recorded routing decision](2026-11-26-the-routing-decision-is-a-record.md) is its own decision, and currency stays a check on record order.
3. **Make each halt sticky until a human-authored record lifts it.** It needs a human-decision record type, so [the standing halt](2026-11-26-a-halt-stands-until-a-human-answers.md) is its own decision.
4. **One counter per recovery ladder, composed.** Rejected: the ladders already count; what is missing is a bound on their composition. Five ceilings give that bound.

## Decision

**A review, a grading, and a completion count only for a build that answers the slice's latest upstream records.**

- **Three checks open the review phase.** The latest `prd-entry` is older than the latest `design-block`, a designer-authored sibling entry excepted. The latest `design-block` passes Gate 2 with an implementable verdict and is older than the build. No `build-failure` is newer than the build.
- **A failed check routes as that record would have as the latest one.** No new rule exists for it.
- **A grader record decides only an earned grading.** `route` reads the ledger up to the record; unless the review there had reached grading or completion, the record is no decision.
- **A question stays pending until answered.** A response that names it closes it, and so does a later substantive record by its own author, or a later response to a newer question. Another agent's record does not.

**Recovery is bounded in composition, and every bound halts for the human.**

- **`bounce-non-convergence`** after three bounces of a `prd-entry`, `design-block`, `build-pass` or `build-failure` at its gate.
- **`retriage-non-convergence`** at the fourth superseding `design-block` on one `prd-entry`.
- **`abort-repeat`** at the second abort with the same reason on one slice.
- **`consultation-non-convergence`** at one author's sixth request on one `design-block`.
- **`dispatch-budget`** past 150 dispatches on one slice.
- **A silent expert earns one retry.** A product or design expert that appends a `dispatch-start` and nothing after it is dispatched once more (`expert-stall-retry`), then halts (`expert-stalled`).

## Consequences

**Positive**

- A stale build cannot reach grading through a late review record.
- A slice cannot close on a grader record its review did not earn.
- Gates 1 and 2 hold wherever their record sits, not only while it is the latest.
- The loops the reviewers ran for 30 and 40 rounds halt at a named rule.

**Negative**

- The checks read the ledger's order, not the working tree. An edit with no record still passes; binding a `build-pass` to a tree stays open.
- A halt decided here is held by [the standing halt](2026-11-26-a-halt-stands-until-a-human-answers.md), and each ceiling counts from the human's answer to it.
- The gate bounces of review and consultation records have no ceiling of their own; the dispatch budget is their only bound. An agent that returns no record at all is bounded by the recorded decisions, not here.
- The five figures are set by judgment, from recorded maxima of 29 dispatches and 4 consultations in one run. A project cannot tune them.
- A rewritten requirement always costs a triage. In arm `dev-fc33f96b-dirty` that lifted `visit-edit` by 17% against v0.4.13, below the bench's 30% escalation trigger. A light closing record for the product expert stays open.
- `route` called while agents are in flight still reads them as stalled. The [recorded decision](2026-11-26-the-routing-decision-is-a-record.md) names whom the router sent, not who returned.
- The replay net reaches less than it appears to: in 173 of 434 recorded ledgers the current router bounces a record the live run accepted, because the first gate's inputs were never recorded.

## Implementation

- `harness/core/scripts/handoff/routing.py` — `_stale_inputs`, `_grading_earned`, `_pending_request_row`, `_expert_stall`, `_bounce_cap`, `_budget_row`, and the ceilings.
- `harness/core/scripts/handoff/findings.py` — a tag that is no string; a `truncation` finding's owner.
- `harness/core/scripts/tests/handoff/test_routing.py` — one test per check and per ceiling.
- `harness/core/.claude/skills/handoff-routing/route-spec.md` — § Current inputs and § Ceilings.
