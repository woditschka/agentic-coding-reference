---
name: ideas
description: >-
  Keep the owner's private ideas list: add an idea in one step, rank the list,
  and take one entry up as work. The list is ideas.md at the repository root,
  ignored by git and never quoted in anything public without the owner's word
  on that entry. Use when the owner mentions a thought in passing that is not
  today's work, when a review, an eval or the session's own work turns up
  something worth remembering, when the owner asks what to do next or a
  release approaches, or when the owner picks an idea to build. Root-only
  (Claude Code).
compatibility:
  - claude-code
metadata:
  version: "1.0"
  author: team
---

# ideas

An idea that does not go straight into the product is lost unless something holds it. This skill holds it without breaking the flow that produced it, and brings it back when work is chosen. The list sits above intake: an idea carries no requirement, starts no pipeline, and becomes work only when the owner takes it up.

**Usage:** `/ideas add <thought>`, `/ideas rank`, `/ideas take <heading>`, or `/ideas` to read the list.

## The list

`ideas.md` at the repository root. `.gitignore` names it, so git never tracks it.

An entry is three parts:

```markdown
## <the idea as a short statement>

<The idea in two to five sentences, in the owner's words where the owner said it.>

Why: <the evidence: a figure, a run, a file, a date. Who raised it, when it was not the owner.>
```

Entry order is the priority: the first entry is the one to take up next. An entry longer than a short paragraph is a design, and belongs in a decision record once it is taken up.

## Privacy

The repository is public and the list is not. Three rules hold on every verb.

1. **Check first.** Run `git ls-files --error-unmatch ideas.md`. It must fail. When it succeeds, the file is tracked: stop and tell the owner.
2. **Nothing leaves the file.** Never copy an entry, its heading or its evidence into a tracked file, a commit message, a decision record or a trend note. The same holds for a prompt to a subagent that writes tracked files.
3. **Public text is written fresh.** Work that grows out of an idea states its own case, from evidence that is fit to publish, and the owner reads it before it is committed.

## add

One step, then back to the work in hand.

1. Write the entry at the end of the list, in the shape above. Use the owner's wording for the idea.
2. Confirm in one line: the heading, and that it is on the list.
3. Ask nothing. A missing "Why" is written as what prompted the thought.

Add without being asked in two cases. The owner mentions, in passing, something that is not the current task. A review, an eval or the session's own work turns up something worth keeping. Say so in one line.

A subagent never writes the list. Its recommendations and notes reach the main session, which adds the ones worth keeping and names their source.

## rank

A conversation, not a sort.

1. Read the list. Read what is already decided and measured: `docs/adr/README.md` and the records it points to, `docs/project-history.md`, `evals/results/TREND.md`, and `docs/agentic-harness.md` § How the Harness Behaves.
2. For each entry, say one of: already decided, with the record; contradicted by a decision, with the record; open.
3. Size each open entry: a text change, an engine change, or a design that needs its own decision. Name what would measure it.
4. Propose an order with one reason per entry. Weigh what the four tests weigh. Does it keep the top of the funnel open? Does it add a loop? Does it stop trusting an agent's word? Does it save time or money that is measured?
5. Argue it with the owner. Hold a position where the evidence is clear; the owner decides.
6. Rewrite the file in the agreed order. Remove an entry only on the owner's word.

## take

1. Read the entry and any entry that depends on it.
2. Open the work through the maintainer loop in the root `AGENTS.md`. A change that alters behavior starts with a decision record.
3. Write the public text fresh, per § Privacy, and show it to the owner before the first commit.
4. When the work ships, remove the entry from the list. A part left undone becomes its own entry.

## While working

When work starts in an area, read the list for entries that touch it and name them in one line. An idea found that way is offered, never folded in unasked.

## What it does NOT do

- **Does not publish.** No entry reaches a tracked file through this skill.
- **Does not decide.** The order and every removal are the owner's.
- **Does not replace intake or a decision record.** It holds an idea until one of them takes it.
