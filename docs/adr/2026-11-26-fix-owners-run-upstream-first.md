# A Findings Round Runs Its Owners Upstream First

**Status:** Accepted

## Context

A one-rep sweep of v0.5.0 ran on 2026-11-26. It stayed local and uncommitted, like a dev arm, so this section is its record. Its `specialty-directory` rep dispatched the design expert three times. The doc reviewer had raised two `clarify` findings, one for each doc owner. `route` dispatched both owners at once. The design expert closed its fix at 03:08:47. The product expert closed 17 seconds later with a superseding `prd-entry`. Gate 1 then sent that entry to triage, and the design expert ran again to state that its triage stood. That second dispatch cost $0.43 of a $6.82 rep.

The same sweep's `vets-specialty-filter` rep took the other branch. The product expert rewrote the entry at 03:33:46 and the implementer's `build-pass` landed 20 seconds later. `route` read the `build-pass` and went to review. The rewritten requirement was never triaged.

`route` is stateless and decides on the latest substantive record. A findings round with several owners therefore routes by arrival order. The product expert's only closing record is a `prd-entry`, which the routing skill states re-enters the pipeline at design triage. With that owner in a parallel round, triage ran or did not run by a margin of seconds.

A scan of the recorded ledgers found a `prd-entry` written after a review round in a minority of reps of most versions since v0.1.28. Where the full chain ran, it cost $0.75 to $1.10 per rep.

## Options Considered

1. **Dispatch the product expert first and alone.** The existing gates then carry the round downstream: Gate 1 to the design expert, Gate 2 to the implementer. Chosen.
2. **Triage a rewritten entry only when it changes what triage reads.** `route` would compare the entry with the one it supersedes. Rejected for now: it moves a judgment the design expert owns into a field comparison, and it leaves the arrival-order branch in place.
3. **Give the product expert a closing record that keeps the round's approvals.** It mirrors the design expert's `design-block` without a supersession pointer. Rejected for now: a new record type, schema, and gate for a round the first option makes deterministic.

## Decision

**A findings round with more than one owner dispatches the most upstream owner alone: `product-requirements-expert`, else `system-design-expert`.**

- **The decision names who follows.** The `process-findings` decision lists the remaining owners under `then`.
- **The gates carry the round.** The superseding `prd-entry` passes Gate 1 to the design expert, and the `design-block` passes Gate 2 to the implementer. No new rule exists.
- **Each downstream dispatch carries what it owes.** A `prd-approved` or `design-approved` decision names, under `open_findings`, the reviewers whose dissent since the latest `build-pass` holds findings that agent owns. A `prompt_note` states the instruction, and root appends it verbatim.
- **One design dispatch covers both jobs.** The design expert resolves its own findings and triages the rewritten entry in one `design-block`.
- **An escalate round runs the same order.** Its halt comes first ([the standing halt](2026-11-26-a-halt-stands-until-a-human-answers.md)); after the human's answer the owners run upstream first like any round.
- **The implementer follows the design expert.** The implementer's gate audits every uncommitted design-doc edit against a covering record. Run beside the design expert, it can fail on an edit whose `design-block` is not yet appended. The two are a dependency, like the product expert and the triage.
- **Root applies doc autofixes before it dispatches the round.** A fix root cannot apply goes to its owning expert. When that owner is upstream of the agent the decision names, it runs in that agent's place and the gates carry the round on; otherwise the round runs as decided and the owner takes the fix when the gates reach it. The other order, implementer first and owner afterwards, builds the slice twice; arm `dev-fc33f96b-dirty` recorded it once. Arms `dev-1b5b8add-dirty` and `dev-1fb61734-dirty` recorded one override each, and root sent the owner first in both, the first on a tree without this instruction. The instruction has no measured gain.
- **A prose design fix keeps the round's tier.** Inside a review round the tier fold reads a `design-block` that neither follows a new `prd-entry` nor supersedes a triage as no new triage, so an all-autofix round keeps the routine tier. Before the first build a second block corrects the triage, and its rating counts.

## Consequences

**Positive**

- A rewritten requirement is always triaged. The branch that skipped Gate 1 is gone.
- A round with findings for both doc owners runs the design expert once.
- The outcome of a findings round no longer depends on which agent finishes last: no two fix owners run at once.
- The implementer's design-doc audit no longer races the design expert's edits.

**Negative**

- A round with a requirement finding runs its owners in sequence, so its wall time grows by the dispatches that ran in parallel.
- A round with findings for the implementer and the product expert always pays for triage. Reps that reached review by arrival order paid about $0.40 less.
- The implementer in such a round runs after a fresh `design-block`, at the tier a fresh dispatch runs. An all-autofix round loses the routine tier there.
- A round with findings for the implementer and the design expert runs them in sequence, so its wall time grows by one dispatch.
- The triage of a wording-only rewrite still costs a dispatch. The second option addresses that and stays open.
- The doc-autofix order is root's instruction, not an engine rule. A root that dispatches the named agent first still builds twice.

## Implementation

- `harness/core/scripts/handoff/routing.py` — `_findings_dispatch` orders the round; `_open_findings_context` feeds the `prd-approved` and `design-approved` dispatches.
- `harness/core/scripts/handoff/tiers.py` — the fold tells a prose fix from a triage.
- `harness/core/scripts/tests/handoff/test_routing.py` — the order, the `then` list, and the open-findings context.
- `harness/core/.claude/skills/handoff-routing/route-spec.md` — Gate 4 routing and the `prompt_note` rule.
- `harness/core/.claude/skills/handoff-routing/SKILL.md` — which dispatches carry a `prompt_note`.
- `harness/core/.claude/skills/design-validation/pipeline-contract.md` — the triage dispatch that also resolves findings.
