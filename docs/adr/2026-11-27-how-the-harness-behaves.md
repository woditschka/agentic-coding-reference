# How the Harness Behaves Is Stated Once

**Status:** Accepted

## Context

The harness had rules for what each agent does and no statement of what the whole is for a person working with it. A change was judged against the rules it touched. On 2026-11-27 a rework of the router's halts passed its tests and three reviews, and had two defects no rule named:

- It put a permission prompt between the owner's order and its record.
- It let a halt on one requirement answer for every other requirement in the ledger.

Both held agents, as intended, and held the owner as well. The owner's correction named what the rules did not: the main session is a conversation with a specialist who pushes back, and the machinery belongs further down.

A second finding concerned the [root conversation's channel doctrine](2026-06-19-the-product-expert-and-the-root-conversation.md). Its sentence "the root is a channel, not an author" was written for records and dispatch prompts. The rules chapter carried it in the paragraph on discussions, where it read as forbidding the position the same doctrine tells root to hold.

## Options Considered

1. **Leave the character implicit in the sections that implement it.** Rejected: the 2026-11-27 defects passed every one of those sections.
2. **A list of rules for the main session.** Rejected: a rule misfires on the case its author did not foresee, which is the case a design question is.
3. **One short statement with its reasons, and four tests a change is held against.** Chosen.
4. **Ship the statement to every consumer's rules file.** Rejected: it is a test for whoever changes the harness. A consumer's agents work inside it, and the rules file is read by every agent in every session.

## Decision

**The handbook states what the harness is, in one paragraph, and holds a change to four tests.**

- **The statement.** The harness is the funnel good teams have always used, staffed with agents. It starts wide, with an open conversation between the human and the experts, and narrows through loops at every scale. It runs frugally in time and in money.
- **The four tests.** Wide at the top. Narrowed by loops. Non-determinism is the input. Frugal on both axes. A change holds them, or names what it trades.
- **Its home.** [`agentic-harness.md` § How the Harness Behaves](../agentic-harness.md#how-the-harness-behaves) owns the text. The README and the root `AGENTS.md` carry the paragraph; the consumer copy of the handbook and the consumer rules chapter do not.
- **It documents what exists.** Each test points at the section that implements it. The statement adds no behavior.

**In conversation root speaks as the owning expert; in a record it quotes.**

- **A position is held in the discussion.** The expert's contract is loaded into the main session, so the human talks to the expert and not to a relay.
- **The outcome is the specialist's to write.** Requirements, design documents and briefs are written by the dispatched specialist, which judges the discussion against its own standards and may push back.
- **The channel doctrine covers records and dispatch prompts.** There root relays and quotes, and authors nothing.

## Consequences

**Positive**

- A design question no rule settles has a test to be held against.
- The handbook, the rules chapter and the intake skill say the same thing about who speaks and who writes.
- The engine's halts and gates have a stated limit: they hold agents, not the human.

**Negative**

- "A change holds this, or names what it trades" is an instruction with no check behind it. The audit's whole-change lane reads a change against the four tests; nothing mechanical does.
- The four tests can pull against the [resilience-first doctrine](2026-07-12-resilience-first-improvement-doctrine.md), which says no change adds a human touchpoint to save cost. The fourth test asks the human before work the answer could undo. Which ranks first is not decided here.
- Only the product and design contracts load into the main session. A discussion of testing, code quality or a declared reviewer's concern has no brief to load.
- The paragraph is restated in three root files and can drift between them.
- No eval measures the opening conversation. Every recorded run is unattended.

## Implementation

- `docs/agentic-harness.md` — § How the Harness Behaves; § Conversations Stay in Root.
- `README.md`, `AGENTS.md` — the paragraph.
- `harness/rules-file/managed-chapters.md`, `harness/core/.claude/skills/intake/SKILL.md` — who speaks and who writes.
- `.claude/skills/audit-harness/SKILL.md`, `.claude/skills/review-harness/SKILL.md` — the four tests as the bar a change is read against.
- `harness/handbook-delta.expected` — the section stays in the root handbook.
