# An Override Names an Agent of the Project

**Status:** Accepted

## Context

`route-override` records a dispatch a human or the coordinator orders off the table ([2026-11-26](2026-11-26-the-routing-decision-is-a-record.md)). The append gate then lets the named agent start. The command checked the name's shape alone: any lowercase hyphenated word was recorded. A review on 2026-11-28 reproduced it with a name no agent carries.

A recorded override for such a name opens the named start to an agent that has no definition: the gate admits a `dispatch-start` under it.

## Options Considered

1. **Keep the shape check.** Rejected: the record then names a dispatch that cannot happen from a definition, and the gate honours it.
2. **Accept the shipped agents and the layout's reviewers alone.** Rejected: a project's own agent could no longer be ordered, and the override exists for the dispatch the table does not hold.
3. **A list of the project's own agents in the layout.** Rejected: a second roster to keep beside the definition files.
4. **Accept a name the project carries.** Chosen.

## Decision

**`route-override` refuses a `--next` name that is no agent of the project.**

- **Three sources make a name known.** The agents the harness ships, held as one list in the engine. The reviewers the project's own layout adds under `extra_reviewers`, whatever `--layout` the command was given. A definition file for the name in any tool's agents folder: a regular file under exactly that name, no link.
- **The folders come from the doctor's manifest.** `doctor-expectations.toml` beside the engine names each tool's definition path. The engine reads the paths and runs nothing. A manifest it cannot read leaves the first two sources.
- **The refusal names the three sources.** Nothing is recorded, and the exit code is 1, as for the other refusals.
- **The earlier refusals stand.** `human`, a name of another shape, a slice with no records and an unanswered halt are refused as before.

## Consequences

**Positive**

- An override in the ledger names an agent the harness ships, a reviewer the layout declares, or one with a definition file.
- A mistyped name is refused when it is typed, before a dispatch is attempted.

**Negative**

- An agent defined outside the project's tool folders cannot be ordered: a user-level agent, or a tool's built-in. Neither appends a `dispatch-start`, so neither needed the override.
- A layout that cannot be parsed, or whose `extra_reviewers` is malformed, refuses every override and names the cause.
- The handoff engine reads a file the doctor owns. A producer test holds the engine's list of shipped agents to the agent files.

## Implementation

- `harness/core/scripts/agent-team/handoff.py`: the check and the manifest read.
- `harness/core/scripts/agent-team/handoff/records.py`: `SHIPPED_AGENTS`.
- `harness/core/.claude/skills/handoff-routing/route-spec.md`: the refusal, in § The named start.

## References

- [2026-11-26 The Routing Decision Is a Record](2026-11-26-the-routing-decision-is-a-record.md): the override this record narrows.
