# A Vibe Root Starts Agents From Their Definitions

**Status:** Accepted

## Context

An interactive `vibe-dev` session on 2026-12-04 ran one slice in a Go project on the copy channel, on Mistral Vibe 3.2.0 with Mistral Large 4 as the root. The project held the eleven agent definitions in `.vibe/agents/`. The ledger validated at 17 records, and the slice moved from intake to the implementer's dispatch in order.

No subagent ran from its definition. Vibe's spawn call has two forms, in the words of its tool description:

- **With `config_name`:** "The child runs with that configuration: its tools and its instructions."
- **Without it:** the child is generic, and the caller gives "`instructions` written for the child's role."

The root used the second form for every spawn. The session log records each one with `agentType: null`, and the interface listed them as `Generic (System Design Expert)` and the like. Three things followed:

- **The role text was the root's own.** The implementer's spawn carried 4,064 characters of instructions. Its definition holds 13,005.
- **No tool limit applied.** A definition's `enabled_tools` binds only when the definition is loaded.
- **No model pin applied.** A generic subagent inherits the main agent's configuration.

The ledger showed none of it. Each subagent wrote its canonical role as the record's author, under names the root chose, such as `prd-expert-gate-fix`.

The harness text says to dispatch an agent by name. On Claude Code, Copilot and OpenCode the name is the spawn argument. On Vibe the subagent's `name` is a session label, unrelated to the definition file of the same name. The documentation that ships in the Vibe 3.2.0 package states the rule (`vibe/plugins/builtins/vibe/skills/vibe/SKILL.md`, § Subagents). A custom subagent is spawned by its `config_name`, and one spawned with only a name inherits the main agent's configuration.

[ADR 2026-12-03](2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md) rejected a `session_start` notice that states the entry rule. Its two reasons: such a notice is an instruction no other tool receives, and the bench's entry instruction did the same work. Neither reason covers the spawn form. It is a fact of Vibe alone, so the other tools have nothing to receive, and no bench instruction states it. The shared text stays the text the recorded measurements ran on; a Vibe session reads one notice more.

## Options Considered

1. **State the call in the rules file or the agent bodies.** Rejected: all four tools read that text, and it is the text the recorded measurements ran on.
2. **A `session_start` notice alone.** Rejected: the same documentation (§ Hooks) forbids `strict` on that hook type, so a root that ignores the notice runs as before, and the ledger still validates.
3. **A `pre_tool` guard alone.** Rejected: the root learns the rule from a denied call in every session.
4. **Rewrite the spawn in the hook.** A `pre_tool` hook may replace the tool input, so it could set `config_name` from `name`. Rejected: the root's names are its own inventions, and a guess at the role would start the wrong agent without a word.
5. **A `session_start` notice and a `strict` `pre_tool` guard, both reading the roster from `.vibe/agents/`.** Chosen.

## Decision

**On Vibe, a spawn names a configuration, and the session is told so when it opens.**

- **One script serves both hooks.** `.vibe/hooks/vibe_spawn_guard.py` reads the payload's `hook_event_name`.
- **`.vibe/hooks/` is a harness-owned surface of the Vibe tool,** as `.vibe/agents/` is. A project that did not choose Vibe gets neither. [The layout decision](2026-12-04-harness-engines-sit-in-one-directory.md) keeps a tool's hook scripts in that tool's directory, so the doctor asks no Claude Code registration of it.
- **The notice.** A `session_start` entry in the project-owned `.vibe/hooks.toml` prints the rule and the roster as `additional_context`. Vibe adds that text to the session's next user message. The entry carries no `match`, so it runs on `startup`, `resume`, `clear` and `fork`.
- **The guard.** A `pre_tool` entry on `agents_spawn`, registered `strict`, denies a spawn whose `tool_input` has no `config_name`. The denial's reason is the same rule and roster, which Vibe returns to the root as the tool error.
- **The roster is the directory.** The script lists the file names under `.vibe/agents/`. A project's own reviewer is listed once its definition is there, with no second registration.
- **Only a plain file name is listed.** A name outside lowercase letters, digits and hyphens is left out, and the list stops at 64, because the text reaches the model's context.
- **Vibe judges whether the configuration exists.** The guard requires a name and checks no further, so Vibe's built-in `explore` subagent and a plugin's agents stay usable.
- **The doctor advises a Vibe project whose hook file lacks the guard,** as it does for the message guard. The notice draws no row.

The notice is the one context a hook adds to a Vibe session, and it states the spawn form alone. The harness ships no entry text for Vibe ([ADR 2026-12-03](2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md)).

**A run through `evals/run_vibe.py` carries both entries.** Its workspace is scaffolded from the skeleton, so the notice shares the first user message with the bench's entry instruction, and every spawn passes the guard. The runs of 2026-12-03 and 2026-12-04 before this change had neither, and are not comparable on the spawn form.

**The two entries are a workaround with a stated end.** They exist because a Vibe root chose the generic form on the shipped text. They go when a root on that text, with neither entry registered, starts every agent by `config_name` in three by-hand slices. The slices run when the pinned Vibe model changes, on an interactive session without the bench's instruction, and are read from the session log's `agentType`.

**Removal runs in two releases, because the hooks file is project-owned.** The strict entry runs the script unchecked, so a project that keeps the entry after the script is gone is denied every spawn. The first release drops the two entries from the skeleton, and its doctor fails a hook file that still names the script. The second removes the script with its suite. The `vibe/` directory then holds nothing and stays a surface for a later script. A later Vibe release that binds a subagent's `name` to its definition file removes the need the same way.

## Consequences

**Positive**

- A harness agent on Vibe starts from its definition or does not start. Whether Vibe then holds it to the definition's tool list is open, below.
- The rules file and every agent body are unchanged by this decision, so the other three tools read what they read before.
- A project's own reviewers need no entry beyond their definition file.

**Negative**

- The evidence on Vibe is one session. Later on 2026-12-04, with both entries registered, a root started `change-grader` by `config_name`, and the log records `agentType: "change-grader"`. No denial has been observed, and nothing shows whether the root acted on the notice. The payload fields and the response shape are read from the documentation that ships in the 3.2.0 package.
- One fact is observed: the 2026-12-04 session log holds `pre_tool` requests for calls made inside `run_typescript`, the path the root spawns through. No `pre_tool` hook was registered on the spawn call in that session.
- A generic subagent is no longer available to a Vibe root. A root that wants a helper outside the roster uses `explore` or is denied.
- The guard checks that a configuration is named, not that it fits the step. The router and the `dispatch-start` record remain that check.
- The notice arrives in the first user message, not in the system prompt. A failing notice passes with a warning, and one whose script is not found passes without a word.
- The same documentation says a subagent inherits the session's hook config. Vibe keeps subagents one level deep, so no subagent spawn has been seen to test it.
- Nothing protects the script or the hooks file on Vibe. A root that moves the script is denied every spawn; one that edits it removes the guard.
- `.vibe/hooks.toml` is project-owned and never overwritten. A project that installed the Vibe target before this change adds both entries by hand, and the doctor names the guard's.
- Whether a subagent started by `config_name` is held to its `enabled_tools` is still open. One earlier run showed a subagent being offered tools beyond its list.
- The removal test is by hand. No eval cell measures the spawn form.

## Implementation

- `harness/core/.vibe/hooks/vibe_spawn_guard.py`, `test_vibe_spawn_guard.py`: the script and its suite.
- `harness/registry.py`, `harness/materialize.py`, the battery's suite roster: the `.vibe/hooks/` surface and its suites.
- `harness/init/core/.vibe/hooks.toml`: the `session_start` and `pre_tool` entries.
- `harness/core/scripts/agent-team/doctor.py`, `tests/test_doctor.py`: the advisory on a hook file without the guard, and the surface among the runtime paths.
- `docs/cross-tool-strategy.md`: the hooks the harness uses on Vibe, and the gap as observed.
- `docs/adoption-guide.md`, `harness/core/.claude/skills/doctor/SKILL.md`: the entries a Vibe project keeps.
