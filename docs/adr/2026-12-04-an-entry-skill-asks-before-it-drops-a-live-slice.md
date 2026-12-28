# An Entry Skill Asks Before It Drops a Live Slice

**Status:** Accepted

> Amendment 2026-12-28: a finished and committed feature no longer stops an entry skill. `feature-complete` clears the removal when three things hold. `route` names no other requirement in flight, no unanswered question to the human and no intake recorded without its owner. `handoff/routing.py` adds them as the context fields `unfinished_requirements`, `unanswered_human_requests` and `owner_absent_intakes`. `.scratch/escalations.md` is absent or empty. The working tree is clean. Every other answer stops and asks as recorded. A live slice still ends only on the owner's word, and the merge after `feature-complete` stays the owner's.

## Context

Two skills clear `.scratch/` before new work starts: `new-feature` and `next`. Both guard the removal by asking the router first. `no-active-slice` clears it. For any other answer the text said the decision "surfaces to the user", and stopped there.

That left three things unsaid: whether the root may act on the router's answer, what the user is asked, and what the removal may touch.

One Mistral Vibe session of 2026-12-04 took each gap the wrong way. The root ran `new-feature` over a slice in review. The router named the grader, and the root dispatched it. An earlier session on the same project had reverted an in-review working tree during a reset.

## Options Considered

1. **Refuse to start while a slice is live.** Rejected: an owner who abandons a slice needs a way to say so, and the skill is where that is said.
2. **Drop the slice without asking, and keep it in a dated copy.** Rejected: the ledger is the slice's state, and a second copy is a second state to reconcile.
3. **Stop, ask discard or resume, and take `.scratch/` alone.** Chosen.

## Decision

**On any router answer but `no-active-slice`, an entry skill stops and asks the owner to discard or resume the slice.**

- **Nothing the answer names is dispatched.** The router's answer belongs to the live slice, and the skill was invoked for new work.
- **The question states the slice and what it owes.**
- **On discard, the owner's word clears the removal.** No further step of that slice runs.
- **On resume, or when no reply can arrive, the skill ends and the root follows the router's decision.** An unattended run never drops a slice.
- **The removal takes `.scratch/` and nothing else.** The working tree and the git history stay. Uncommitted changes of a discarded slice are named in the report and never reverted.
- **A `blocked` `human-consultation` is a paused question, never stale state.** This rule predates the decision and stands.

The rule holds on every tool: the skills are shared, and no hook enforces it.

## Consequences

**Positive**

- A live slice ends only on the owner's word.
- A reset cannot cost uncommitted work.
- An unattended session over a live slice continues that slice.

**Negative**

- An owner who meant to drop the slice answers one more question.
- The rule is instruction. A root that skips the skill's first step is not stopped by anything.

**Open**

- No run on any tool has exercised the wording. The evidence is the one Vibe session that showed the gap.

## Implementation

- `harness/core/.claude/skills/new-feature/SKILL.md`: steps 1 and 2.
- `harness/core/.claude/skills/next/SKILL.md`: step 1, and the fallback in step 6.
