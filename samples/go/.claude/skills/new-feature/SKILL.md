---
name: new-feature
description: >-
  Clear the scratch directory and start a fresh feature context.
  Load when the user invokes /new-feature, or asks in those words to start a
  new feature or to reset the pipeline state. A feature mentioned in passing
  is not a request to clear anything.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
metadata:
  version: "1.0"
  author: team
---

# New Feature

Clear the `.scratch/` directory and start a fresh feature context.

## Instructions

1. Guard the removal: when `.scratch/handoff.jsonl` exists, run `python3 scripts/agent-team/handoff.py route` first — `no-active-slice` clears it. A `feature-complete` clears it too when three things hold. Its context names none of `unfinished_requirements`, `unanswered_human_requests` and `owner_absent_intakes`. `.scratch/escalations.md` is absent or empty. `git status --porcelain` prints nothing, in the project and in each workspace member. These show that the feature is committed and that its ledger owes nothing. Any other decision stops the removal: dispatch nothing the decision names, state the slice and what it owes, and ask the user to discard or resume it. On discard, the user's word clears the removal and no further step of that slice runs. On resume, or when no reply can arrive, end this skill and follow the decision. A `blocked` `human-consultation` is a paused elicitation awaiting the human's answer, never stale state.
2. Remove the entire `.scratch/` directory, and nothing else: the working tree and the git history stay as they are. Name uncommitted changes of a discarded slice in the report; never revert them.
3. Recreate `.scratch/tmp/`. The `handoff.jsonl` file is created on first append by the product-requirements-expert; do not pre-create it.
4. Report what was cleared and confirm the directory is ready. For a finished feature, name its requirement and the grader's verdict, when the decision carries one.
5. When the request needs discussion, load the `intake` skill: the discussion runs in this session under the product expert's contract and exits by recording an `intake-decision` — the owner's request and decisions, quoted verbatim. `route` then dispatches `product-requirements-expert` on the record (`intake-ready`). When no reply can arrive, skip the discussion and seed the `intake-decision` from the request as stated (`source: "task-prompt"`). Never seed while a `consultation-request` targeting `human` is pending — that pause resolves only through the human's reply. Invoke the `pipeline-coordinator` only for intake that neither the `intake` skill nor the `next` triage covers.

## Execution

```bash
rm -rf .scratch && mkdir -p .scratch/tmp
```
