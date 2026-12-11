# Cross-Tool Strategy: Compatibility, IDE Paths, and Tool Choice

**Status:** Version-stamped snapshot — model names, GA dates, provider counts, and version pins reflect each tool's state as of mid-2026. `update-research` refreshes this document; the durable architecture lives in [`specialist-agent-workflow.md`](specialist-agent-workflow.md). The OpenCode columns are read from the documentation and source of OpenCode 2.4.5 (2026-12-04). The Mistral Vibe columns are read from Vibe's source at Mistral Vibe 3.1.5 (2026-11-24). The Mistral Vibe target's known gaps are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps).
**Primary Tool:** Claude Code · **Secondary:** GitHub Copilot CLI, OpenCode, Mistral Vibe ([known gaps](#mistral-vibe-known-gaps))

> **Scope note:** This guide describes cross-tool support for the sample projects (`samples/go/`, `samples/java-spring-boot/`, and `samples/generic/`). The root of this reference monorepo is itself maintained with Claude Code only. The multi-tool layout (`.github/agents/`, `.opencode/`, `.vibe/`) lives inside each sample, not at the root.

This document makes three decisions and carries the evidence behind them. They are one rules file (`AGENTS.md`, never a `CLAUDE.md` beside it), one skills tree (`.claude/skills/`), and thin per-tool agent definitions with rendered bodies. § 1 holds the matrices that justify the decisions and the gotchas that enforce them. § 2 covers the IDE paths; § 3 the tool-choice framework.

---

## 1. Cross-Tool Compatibility

### Rules Files

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe |
|---|---|---|---|---|
| **Primary rules file** | `AGENTS.md` (project root); a `CLAUDE.md` variant takes its place | `AGENTS.md`, `CLAUDE.md`, or `.github/copilot-instructions.md` | `AGENTS.md` (project root) | `AGENTS.md` (project root, trusted folder only) |
| **Reads `AGENTS.md`?** | Yes, when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` sits in the working directory and no `CLAUDE.md` sits above it (v2.1.277+) | Yes (always-on, additive) | Yes (native, takes precedence) | Yes, from a trusted folder: the working directory up through the trust chain |
| **Reads `CLAUDE.md`?** | Yes (native, in place of `AGENTS.md`) | Yes (always-on, additive) | Yes (fallback if no `AGENTS.md`) | No |
| **Global rules** | `~/.claude/CLAUDE.md` | `COPILOT_CUSTOM_INSTRUCTIONS_DIRS` env var | `~/.config/opencode/AGENTS.md` | `~/.vibe/AGENTS.md` |
| **Nested/directory rules** | `AGENTS.md` or `CLAUDE.md` in subdirs, loaded when a file there is read | `*.instructions.md` files in `.github/instructions/` (with `applyTo` frontmatter) | Glob patterns in `opencode.json` | `AGENTS.md` in subdirs, loaded when `read_file` reads a file below it |

**Decision: Use `AGENTS.md` only. Do not create `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, or `copilot-instructions.md`.**

All four tools read `AGENTS.md` at the project root natively. OpenCode reads it as its primary rules file. Copilot CLI reads it as always-on instructions. Mistral Vibe reads it from a trusted folder and reads no other rules filename. Claude Code reads it when no `CLAUDE.md` variant exists in the working directory or above it ([ADR 2026-11-24](adr/2026-11-24-agents-md-as-the-rules-file.md)).

A second rules file breaks this. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in place of `AGENTS.md` and gives no error: the session starts without the project rules. Copilot CLI merges `CLAUDE.md` and `.github/copilot-instructions.md` with `AGENTS.md` additively, which duplicates or conflicts. OpenCode reads a `CLAUDE.md` only in a directory that has no `AGENTS.md`. Mistral Vibe never reads one. One file. Four tools. Zero duplication.

Claude Code behavior, measured on 2.1.331 with headless runs and the debug log's list of loaded files (2026-11-24):

| Case | Result |
|---|---|
| `AGENTS.md` in the working directory, no `CLAUDE.md` variant | Loaded |
| `AGENTS.md` in a parent directory and in the working directory | Both loaded |
| `AGENTS.md` in a subdirectory | Loaded when a file there is read |
| `CLAUDE.md` in a subdirectory, `AGENTS.md` at the root | Both loaded |
| `.claude/rules/*.md` beside `AGENTS.md` | Both loaded |
| `CLAUDE.md` in the working directory or any directory above it | `AGENTS.md` not loaded |
| `.claude/CLAUDE.md` beside `AGENTS.md` | `AGENTS.md` not loaded |
| `CLAUDE.local.md` beside `AGENTS.md` | `AGENTS.md` not loaded |
| `CLAUDE.md` holding the line `@AGENTS.md`, beside `AGENTS.md` | `AGENTS.md` loaded through the import |
| The same one-line `CLAUDE.md` in a parent directory | The project's `AGENTS.md` not loaded |
| `AGENTS.md` or `CLAUDE.md` in a granted directory, after a file there is read | Not loaded |

The grant in the last row was tested both as `--add-dir` and as `permissions.additionalDirectories`. The Claude Code documentation names `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD` as the switch that loads a granted directory's `CLAUDE.md`; the harness sets no such variable, and its effect on `AGENTS.md` is unmeasured. Above the project only `CLAUDE.md` is measured, so the doctor and the hook judge that name alone there.

The user-level `~/.claude/CLAUDE.md` displaces nothing and loads beside `AGENTS.md`. A built-in plugin loads `AGENTS.md`; a user can disable it. A user-level instruction setting can restrict Claude Code to `CLAUDE.md`. Before 2.1.281, a session with telemetry disabled reads only `CLAUDE.md`, so 2.1.281 is the floor. A session that cannot load `AGENTS.md` for one of these reasons takes a root `CLAUDE.md` holding the single line `@AGENTS.md`. Claude Code imports the rules file through it and never reads it twice. The import resolves beside the importing file, so the stub works in the project root only.

Three controls hold the Claude Code displacement in a consumer. The harness upgrade folds a legacy `CLAUDE.md` into `AGENTS.md`: the `materialize` skill of the project's channel. The doctor's `rules-file-shadow` check fails on a displacing file in the project and warns on a `CLAUDE.md` above it. The `rules-file-guard` hook names a displacing file to every Claude Code session that starts in a harness consumer, a project carrying `scripts/layout.toml`; a plugin's hook is silent everywhere else. No control checks the Claude Code version or `.github/copilot-instructions.md`.

A setting can switch the reading off with no file involved. `"cc-plugin-agents-md@builtin": false` under `enabledPlugins` disables the built-in plugin (`agents-md@builtin` before v2.1.285; the guards read both ids, and the current one decides), and the session starts without the project rules (measured 2026-11-25 on 2.1.332). The doctor fails on that entry in the project's `.claude/settings.json` or `settings.local.json`, and the hook also reads the user-level `settings.json`. The first layer that names the plugin decides: local, then project, then user. Neither reads an organization's managed settings, so an adopting team checks those by hand. In each case a root `CLAUDE.md` holding `@AGENTS.md` loads the rules again, also measured.

**Path-specific instructions are the exception.** When different file types need different rules (e.g., stricter security rules for `src/auth/**`), use `.github/instructions/*.instructions.md` files with `applyTo` YAML frontmatter. These are Copilot-only, load only when matching files are active, and supplement `AGENTS.md` without duplicating it:

```markdown
---
applyTo: "src/auth/**"
---
All authentication code must use parameterized queries. Never concatenate user input into SQL strings.
```

### Skills

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe |
|---|---|---|---|---|
| **Skill format** | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter |
| **Project path** | `.claude/skills/*/SKILL.md` | `.claude/skills/*/SKILL.md`, `.github/skills/*/SKILL.md` | `.claude/skills/*/SKILL.md` (fallback), `.opencode/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md` | `.vibe/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`; `.claude/skills/` only through `skill_paths` |
| **Global path** | `~/.claude/skills/*/SKILL.md` | `~/.claude/skills/*/SKILL.md`, `~/.copilot/skills/*/SKILL.md` | `~/.claude/skills/*/SKILL.md` (fallback), `~/.config/opencode/skills/*/SKILL.md` | `~/.vibe/skills/*/SKILL.md`, `~/.agents/skills/*/SKILL.md` |
| **Auto-invocation** | Yes (by description match) | Yes (by description match) | Yes (by description match) | Yes (the model loads a skill through the `skill` tool) |
| **Slash command** | `/skill-name` | `/skill-name` | `/skill-name` | `/skill-name` for a `user-invocable` skill |
| **Supporting files** | Scripts, templates, references in skill dir | Scripts, examples in skill dir | Scripts, templates in skill dir | Files in skill dir |

**Decision: Use `.claude/skills/` as the single canonical location.**

Claude Code, Copilot CLI and OpenCode discover skills at `.claude/skills/*/SKILL.md` natively. OpenCode also checks `.opencode/skills/` and `.agents/skills/`. Mistral Vibe searches `.vibe/skills/` and `.agents/skills/` alone. The project-owned `.vibe/config.toml` adds the shared tree with `skill_paths = [".claude/skills"]`, and the doctor fails a Vibe project without that entry. The path resolves against the working directory, while Vibe finds the project config by walking up. A session started in a subdirectory therefore loads the config and finds no skills, so a Vibe session starts at the project root. Do not duplicate: the battery fails a `.vibe/skills/` directory in a sample. The Agent Skills open standard means the same `SKILL.md` file with the same YAML frontmatter is portable across all four tools.

### Agents / Subagents

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe |
|---|---|---|---|---|
| **Agent format** | `.md` with YAML frontmatter | `.agent.md` with YAML frontmatter | `.md` with YAML frontmatter, or an `agents` entry in `opencode.json` | `.toml`, one file per agent; the file name is the agent name |
| **Project path** | `.claude/agents/*.md` | `.github/agents/*.agent.md` | `.opencode/agents/*.md` | `.vibe/agents/*.toml` |
| **Global path** | `~/.claude/agents/*.md` | `~/.copilot/agents/*.agent.md` | `~/.config/opencode/agents/*.md` | `~/.vibe/agents/*.toml` |
| **Key frontmatter** | `name`, `description`, `tools`, `disallowedTools`, `model`, `effort`, `maxTurns`, `hooks`, `skills`, `isolation`, `background` | `name`, `description`, `tools`, `model` (supports fallback chains), `hooks`, `mcp-servers`, `handoffs` | `name`, `description`, `mode`, `model`, `steps`, `permissions`, `hidden`, `color`, `disabled`, `request` | Top-level TOML keys: `description`, `display_name`, `instructions`, `agent_type`, `safety`, `active_model`, `models`, `providers`, `allowed_models`, `compaction_model`, `vision_model`, `auto_compact_threshold`, `enabled_tools`, `disabled_tools`, `enabled_skills`, `disabled_skills`, `skill_paths`, `system_prompt_id`, `system_prompt_behavior`, `tools` |
| **Subagent spawning** | Automatic (by description) or explicit | Automatic or explicit | The model calls the `subagent` tool with the agent's id | The model calls `agents.spawn`; `config_name` loads the definition, and a spawn without it starts a generic subagent |
| **Multi-agent coord** | Agent Teams (experimental) | `/fleet` (parallel subagents) | Subagents one level deep by default; a child continues by its session id | Up to 32 live subagents, one level deep; `agents.send_message` reaches an idle child |
| **Background delegation** | `background` frontmatter field | `&` prefix delegates to cloud agent | Every subagent runs in the background; the parent receives a report when the child goes idle | `agents.spawn` returns at once; the `wait` tool collects child results |
| **Built-in subagents** | Explore, Plan, General-purpose, Bash | Explore, Task, Code Review, Plan | Build, Plan, General, Explore | Explore |

Besides each tool's own keys, the harness adds two of its own on shipped agent files: `toolCallBudget` (`.claude/agents` and `.github/agents`) and `variant-of` (`.claude/agents` only). The latter is the render key marking a tier variant ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)). Both ride as unknown keys those two tools tolerate; a table refresh from upstream docs never carries them. The OpenCode and Vibe files carry neither. OpenCode logs a warning at each load for a key outside its native set. Vibe reports such a key as a config issue and refuses it under `strict_config`. No budget reaches an OpenCode or a Vibe agent: the bodies name the `toolCallBudget` key, the file lacks it, and prose carries no number.

**Decision: Thin agents, portable skills — define agents per-tool.**

Agent definitions are tool-specific. The YAML frontmatter fields differ. The tool permissions differ. The model selection syntax differs. Do not try to make one file work everywhere. Instead, keep the workflow intelligence in skills (portable) and keep agent definitions thin: persona, tool restrictions, and model choice. This is the **thin agents, portable skills** principle, and it makes per-tool duplication cheap: each agent file is hand-owned frontmatter plus a body rendered from the `.claude` copy. A Vibe agent file is TOML: a hand-owned head of top-level keys, then the rendered body as the literal string under `instructions`. The battery parses each one and holds that string to the base body byte for byte.

The model pins name the same release in each tool's syntax on three tools. Mistral Vibe runs one model: every agent file pins the built-in alias `mistral-large-4-0` in `active_model`. Mistral Large 4 is the default of the two models Vibe 3.1.5 builds in. Third-party readings of November 2026 place it at or near the harness's second Claude tier, so a weaker second tier has no place. The Artificial Analysis Coding Agent Index lists Claude Code with Opus 5.5 at 62; Mistral's own post puts Large 4 at 48. LiveBench Agentic Coding lists Sonnet 5.5 at 56.3% and Large 4 at 57.2%. These figures are aggregator-reported and not re-measured here. A model change is one replace over the agent files. The specialists' tier split is [ADR 2026-06-11](adr/2026-06-11-model-tiering.md):

| Pin | Claude Code | OpenCode | GitHub Copilot | Mistral Vibe |
|---|---|---|---|---|
| Sonnet | `claude-sonnet-5-5` | `openrouter/anthropic/claude-sonnet-5.5` | `['Claude Sonnet 5.5 (copilot)', 'Claude Sonnet 5 (copilot)']` | `mistral-large-4-0` |
| Opus | `claude-opus-5-5` | `openrouter/anthropic/claude-opus-5.5` | `['Claude Opus 5.5 (copilot)', 'Claude Opus 5 (copilot)']` | `mistral-large-4-0` |

The Copilot pin is a two-entry fallback chain: Copilot silently substitutes its session default for an unavailable model, so the chain pins the fallback to the prior same-tier release. Running the pins on another provider is an operator-side mapping per tool with the pins untouched; [`open-weight-models.md`](open-weight-models.md#the-mapping) carries it, Copilot CLI's session-level own-provider variables included. Invocation differs per tool. Claude Code invokes skills with `/<skill>` and delegates via the Agent tool. OpenCode loads a skill through its `skill` tool and delegates through its `subagent` tool. Copilot CLI uses `/fleet` for parallel review. Mistral Vibe loads a `user-invocable` skill with `/<skill>` and delegates through `agents.spawn`. Vibe rejects an agent file whose `active_model` names an alias the session does not define, and never falls back to the session's model.

The tier ladder ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)) is tool-neutral: the deterministic router names `feature-implementer-routine` for `routine`-rated initial implementations and all-autofix fix rounds, and its decision is the same on every tool. Every recorded run executed on Claude Code; no run has measured Copilot CLI or OpenCode. On Mistral Vibe the dispatch of a named agent was observed in two interactive sessions. The variant pins the checklist tier's model, so the saving lands on Claude Code, Copilot CLI and OpenCode. On Mistral Vibe the variant stays as a file, so the router needs no per-tool branch, and it runs the same model as the plain implementer. The Claude Code copy also pins the tier's `effort`; the Copilot, OpenCode and Vibe mirrors carry no effort control. The battery fails a Vibe head on any other alias. Adherence is prompt-discipline like every dispatch. `handoff.py tier` re-derives the tier the ledger prescribes; which agent file a tool loaded is not recorded, so adherence shows in cost, never in the ledger.

### What Holds on Each Tool

The pipeline's guarantees sit in two places. The engine is `scripts/agent-team/handoff.py` with its router, append gates and the doctor: any root that runs the commands gets it. The harness's hooks are registered on Claude Code; two of them are also registered on Mistral Vibe, which has one guard of its own. A guarantee the harness depends on belongs in the engine; a hook may add convenience on top.

| Guarantee | Where it lives | Claude Code | Copilot CLI | OpenCode | Mistral Vibe |
|---|---|---|---|---|---|
| Routing decision, gates, ceilings, currency of a review's inputs | router | Yes | Yes | Yes | Yes |
| The decision is recorded, and the `dispatch-start` of an agent it does not name is refused | `route --record`, append gate | Yes | Yes | Yes | Yes |
| A recorded halt stands until a `human-decision` names it; no other record and no override lifts it | router, `route-override`, append gate | Yes | Yes | Yes | Yes |
| An agent that started and appended nothing is recovered: an implementer continues and then re-triages, an expert or reviewer is retried once and then halted | router, from the ledger | Yes | Yes | Yes | Yes |
| A dispatch that returns no record three times halts | router, from the recorded decisions | Yes | Yes | Yes | Yes |
| A record that fails its schema is refused | `append` | Yes | Yes | Yes | Yes |
| A redirect, a `tee`, or a write-tool call onto the ledger is denied | `PreToolUse` hook | Yes | No | No | No |
| The `handoff.py` commands on the default ledger, schemas and layout need no approval prompt | `PreToolUse` hook | Yes, except `append human-decision`, which [keeps the ordinary prompt](#self-declared-authors) | by the tool's own pre-approval | by the tool's default, which allows `shell` | Plain engine commands by the `[tools.bash] allowlist`, whose prefix entry also covers the engine's path options (`--file`, `--schemas`, `--layout`, `--window-tiers`). A heredoc `append` is judged by the classifier under `smart-approve` and asks under `ask` or `accept-edits` |
| A session whose rules file was displaced is told | `SessionStart` hook | Yes | No | No | No; an untrusted folder loads no rules file |
| The root is held while the router names a dispatch | `Stop` hook; `post_agent` hook on Vibe | Yes | No | No | Built from source, not run |
| A message to an existing agent carries only the bare `continue` | `PreToolUse` hook; `pre_tool` hook on Vibe | Yes | No | No | Yes; denied in one probe on 2026-12-03, on a registration that checked for the script first |
| An agent starts from its definition | the tool's spawn argument; `pre_tool` hook on Vibe | Yes; the agent name selects it | Yes; the agent name selects it | Yes; the agent name selects it | Yes, by the spawn guard; one named spawn passed on 2026-12-04, no denial observed |
| A truncated agent resumes in place | agent teams, `continue` filter | Yes | No; a fresh dispatch | No; a fresh dispatch | No; a fresh dispatch |
| A turn cap per agent | frontmatter | `maxTurns` | none | `steps` | none |
| An effort pin per agent | frontmatter | `effort` | none | none | none; `thinking` belongs to a `[[models]]` entry |
| A tool-call budget in the agent file | frontmatter | `toolCallBudget` | `toolCallBudget` | none; no budget reaches the agent | none; no budget reaches the agent |

These statements bound the table.

- The engine rows hold only for a root that runs `route --record` and dispatches what it names. The rules chapter tells every tool to; nothing forces a root that does not.
- The write guard denies `tee` with any options and operands before the log path. It matches the path without regard to case, repeated slashes or `.` segments.
- The pre-approval hook gives a glob spelling of a path option the normal prompt.
- The Claude Code plugin registers the same hook files as a project install. Run from the plugin, the pre-approval hook and the stop guard first compare the project's engine folders with the plugin's checksum list. The pre-approval hook asks from any folder that holds no regular `scripts/layout.toml`. The message guard acts when the session's project or the working folder is a harness project.
- Without the write guard, `handoff.py validate` still catches a corrupting write. A well-formed rewrite or a deleted line goes unseen on Copilot CLI, OpenCode and Mistral Vibe.
- The router assumes nothing about parallel dispatch. Fix owners run one at a time, and a reviewer roster dispatched one by one costs time, not correctness.
- <a id="self-declared-authors"></a>The records carry a self-declared author. An agent with shell access can run `route-override` or append a `human-decision` as root would. Claude Code's pre-approval hook leaves the `human-decision` append to the ordinary prompt; the other tools' pre-approval does not tell it apart. The engine bounds what such a record does: an override never lifts a halt, an answer must name an unanswered one, and an order to grade counts only after the reviews reported. It cannot tell who ran the command.
- The halt, the named start and the silent-dispatch count read recorded decisions. A slice whose root never ran `route --record` has none of the three.
- The engine holds agents, not the human. A halt stops dispatches and leaves the conversation open, and it holds its own requirement only.
- Mistral Vibe reads the project's `AGENTS.md`, `.vibe/agents/`, `.vibe/config.toml` and `.vibe/hooks.toml` from a trusted folder only. An interactive session asks once; a headless `vibe -p` run never asks and takes `--trust`.
- The scaffolded `.vibe/config.toml` starts a session on `smart-approve`: a classifier model judges each call, and it is no sandbox. One headless host session appended a record under it without a prompt.
- A headless Vibe run denies every call that still needs approval. An unattended pipeline on Vibe runs under `--approval-policy auto-approve` inside `vibe-dev`, where the container is the confinement.
- The stop guard nudges the root once per ledger position, at most five times per session, while `route` names agents to dispatch. A halt, a finished feature and every malfunction let the session end.
- On Claude Code the stop guard stands down when a human message is later than the latest record. Vibe's transcript rows carry no time, so that rule is Claude Code's.
- Vibe 3.1.5 has nine hook types: `post_agent`, `pre_tool`, `post_tool`, `pre_agent`, `notification`, `session_start`, `session_end`, `pre_llm` and `post_llm`. `session_start` and `pre_agent` can add context, and `pre_tool` can refuse a tool call.
- The harness uses three of the nine in the project-owned `.vibe/hooks.toml`. `post_agent` runs the stop guard, `pre_tool` the message guard and the spawn guard, and `session_start` the agent roster notice. Vibe's hooks fail open by default, so the stop guard is a convenience that carries no guarantee.
- The message guard is registered `strict`, which turns a failing hook into a denial. It runs the script Claude Code runs, unchanged: the script exits 2 with its reason, and Vibe returns that reason to the root as the tool error.
- The stop guard's registration exits 0 when the script is not found from the working directory, so a turn that ends in a subdirectory is not refused. The message guard's runs the script unchecked, so there it denies every message.
- The spawn guard is a `strict` `pre_tool` entry on `agents_spawn`. It denies a spawn that carries no `config_name`, the one form in which Vibe loads an agent definition. Its reason names the definitions under `.vibe/agents/`.
- The roster notice is a `session_start` entry running the same script. It prints the rule and the roster as context for the session's next message, and it fails open.
- Both entries are a workaround with a stated removal test ([ADR 2026-12-04](adr/2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md)).
- A Vibe agent has no tool-call budget and no turn cap. The Scoping Pre-Check's length estimate has nothing to compare against there, so only its scope check works.
- Read from Vibe's source: the classifier gate exists only in the Unified Harness runtime (`vibe/core/experiments/active.py:55-57`, `vibe/core/agents/models.py:203-211`). Vibe 3.1.5 requires that runtime and refuses to start without it. On the legacy backend the policy carries no override, so every call would ask, as under `ask`.

Every recorded eval run executed on Claude Code. The Copilot CLI and OpenCode columns state what the engine does and what each tool's documentation says; no run has measured either. The Mistral Vibe column states what Vibe's source at 3.1.5 shows, apart from the findings below.

#### Mistral Vibe Known Gaps

<a id="mistral-vibe-is-experimental"></a>

[`mistral-vibe.md`](mistral-vibe.md) states what is shared, what the tool does differently, and the handling that exists on Vibe alone.

A consumer may select the Mistral Vibe target. Proven: the target is built from Vibe 3.1.5's source and documentation and passes the battery, and one slice has run end to end on Vibe 3.2.0 (below). The eval task `owners-page-param` ran three times on Vibe and passed its held-out test 3 of 3. Those runs are local, outside the trend, and carry no judged quality score. Not proven: two `vibe-dev` conditions, a session on a local-model peer and `cleanup --all` beside the other tools' images. Both are conditions of [ADR 2026-11-28 § Dropping the Experimental Label](adr/2026-11-28-mistral-vibe-as-a-fourth-tool.md#dropping-the-experimental-label); the label was dropped without them.

The gaps below are read from four sources. One is a by-hand session on Mistral Vibe 3.1.5 (2026-11-29), in a fresh Go project installed with tools `claude` and `vibe`. One is a set of headless runs on Vibe 3.2.0 (2026-12-02) in a scratch copy of the generic sample. One is a set of runs of the eval task `owners-page-param` on Vibe 3.2.0 (2026-12-03 and 2026-12-04), the later ones through `evals/run_vibe.py`. One is a pair of interactive `vibe-dev` sessions on Vibe 3.2.0 (2026-12-04) in a Go project. This list is the canonical statement of the known gaps; other documents point here.

- **A root on the rules file alone skips the pipeline.** Vibe wraps the rules file with the line "this context may or may not be relevant to your tasks". On one feature request, in runs cut at six turns, a root entered the pipeline in 0 of 5 runs. One ran on the rules file as shipped, four on two entry wordings the harness does not ship. The harness ships no entry text for Vibe. With the bench's entry instruction in front of the request, a root ran the router first and recorded its decision in 3 of 3 full runs ([ADR 2026-12-03](adr/2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md)).
- **A root on the shipped text starts generic subagents.** In an interactive session on 2026-12-04 a root spawned every agent with a name and its own instructions, and no `config_name`. No definition's instructions, tool limits or model applied, and the ledger validated. Named dispatch was observed once before: a root started `pipeline-coordinator` with `config_name` set, through `run_typescript`. The spawn guard and the roster notice address the gap. In a later session the same day, with both registered, the root started `change-grader` by `config_name`; no denial has been observed ([ADR 2026-12-04](adr/2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md)).
- **A subagent reports no rules file.** One spawned agent reported no rules file in its prompt and read it from disk. The report is the agent's own; the prompt was not captured.
- **A subagent is shown tools beyond its `enabled_tools`.** One spawned agent listed eight tools against the two its file grants. One call outside the list, to `skill`, was denied. No write outside the list has been attempted.
- **A root without the message guard hands new work to a finished subagent.** Vibe keeps a subagent's name for the session and refuses a second start under it. In the run of 2026-12-03 the root then sent the next dispatch to the first-round subagent by `agents.send_message`, and did so for every later dispatch. With the guard, one probe session saw the message denied and the root start a subagent under a new name. A project whose `.vibe/hooks.toml` predates the guard lacks it, and the doctor says so.
- **Three of nine hook types are used.** Two entries refuse a tool call: the message guard and the spawn guard.
- **Two `vibe-dev` conditions are not run.** The image builds, `vibe --version` prints 3.2.0 inside it, and confined sessions ran with the read-only shares and the launcher-held key. A session on a local-model peer (`--ow`) and `cleanup --all` have not been run. The terminal copy with mouse capture off is unconfirmed as well.
- **Four behaviours are not yet observed.** A spawn-guard denial, and whether `enabled_tools` binds after `config_name`. The stop guard firing on Vibe. Whether a bare `continue` resumes a finished subagent. An interactive entry without the bench instruction.
- **A slice is slow and needs a resume.** The recorded slice took 99 minutes in two sessions. The first stopped at its 50-minute limit in review round 1, and a second continued it from the ledger. With the bench's entry instruction, the eval task took 41 minutes in one review round and 46 minutes in two, both on 2026-12-04, and passed its held-out test both times. Two Claude Code runs of the same task that day took 7 and 10 minutes.

**The run of 2026-12-02.** One slice ran end to end on Vibe 3.2.0, confined in `vibe-dev`, headless under `auto-approve`, in a copy of the generic sample. The request was a small tool with a unit test, and the owner was declared absent. The ledger holds 76 records and ends on `feature-complete`. Every agent start follows a recorded routing decision that names it. The slice took four review rounds; all four reviewers approved in the last, and the grader recorded its verdict. In a separate confined session a reviewer agent called `edit`, a tool outside its `enabled_tools`, and Vibe denied the call.

Vibe accepts one string as a skill's `compatibility` value and refuses a skill that carries a list. Every harness skill carries one string, and the battery requires that form.

### Reaching a Second Root

A product workspace ([`product-workspace.md`](product-workspace.md)) starts every session in the umbrella and reaches each member repository beside it through the tool's own grant. The four grants live in different places, so an umbrella carries two of them and the operator the other two.

| Tool | Grant | Where it lives |
|---|---|---|
| Claude Code | `permissions.additionalDirectories`, plus the native sandbox's `sandbox.filesystem.allowWrite` | `.claude/settings.json`, committed |
| OpenCode | None by default: OpenCode 2 allows a path outside the project. A project that adds an `external_directory` ask rule follows it with one allow rule per member | `opencode.json`, committed; `read` and `edit` rules on the same path split reading from writing |
| GitHub Copilot CLI | `allowed_directories` per project location, or `/add-dir` in a session | The user's `permissions-config.json`; no launch flag replaces it |
| Mistral Vibe | `--add-dir <member>`, once per member | The launch command; no config key replaces it |

A member repository carries no rules file beyond one deferring line and no agents or skills. Every harness session starts in the umbrella, and the line redirects a session started inside the member. Claude Code loads no rules file from a granted directory. Copilot CLI loads a granted directory's `.github/agents` and `.github/skills` as trusted configuration. Mistral Vibe treats an `--add-dir` directory as trusted and loads its `AGENTS.md`, `.vibe/agents` and `.vibe/skills`. Without the flag, a call outside the working directory asks for approval.

### The Gotchas

1. **A second rules file breaks two tools.** The failure modes and their mechanics are § 1's Decision block. The fix: `AGENTS.md` only. The Claude Code failure is silent, so the doctor and the session-start hook check for it.

2. **Copilot CLI skills path duality.** Copilot CLI checks both `.github/skills/` and `.claude/skills/`. Use `.claude/skills/` for cross-tool portability; Copilot-specific skills (those using Copilot-only features) belong in `.github/skills/`.

3. **OpenCode `permissions` is an ordered list, and the last match wins.** Markdown agents and `opencode.json` both use `permissions`: rules of `action`, `resource` and `effect`, where the effect is `allow`, `ask` or `deny`. Action and resource match as wildcard patterns (`mymcp_*` covers one MCP server). The `edit` action governs the `edit`, `write` and `patch` tools; `shell` and `subagent` are the names of the 1.x `bash` and `task`. An agent file's rules apply after the project's, and a subagent runs on its own rules, not its parent's. A path outside the project is allowed by default. The rule `{ action: external_directory, resource: "*", effect: ask }` in the project's `opencode.json` brings the question back, and the shipped agents state no rule that overrides it. Every agent starts from a policy that allows each action, so the harness agents state their denials alone. An allow rule in an agent file would override a project's own denial, and the battery fails one. An agent without a web grant denies `webfetch`, `websearch` and `browser`. An action without a denial stays allowed, which leaves every connected MCP tool, `execute` and `generate_image` open to each agent. A project narrows them with rules in its `opencode.json`, which an agent file without a matching rule does not override. Every shipped agent denies `question`: a dispatched agent never converses. A file with `permissions` is read as native, and a 1.x key in it (`permission`, `tools`, `temperature`, `maxSteps`) is ignored with a warning. The battery's frontmatter-vocabulary step pins the native key set, the action names, the one-rule-per-line form and the `question` denial. The pins transcribe each tool's documentation, not a verified runtime load; `update-research` re-checks them against upstream.

4. **Copilot path-specific instructions are Copilot-only.** `.github/instructions/*.instructions.md` files with `applyTo` are supported by Copilot coding agent, Copilot code review, and Copilot CLI. They are not read by Claude Code or OpenCode.

5. **Plugin installs key on first trust and on each machine (Claude Code).** The marketplace install offer fires when a collaborator first *trusts* the folder. An already-trusted project gets no prompt on restart (observed on 2.1.220). An externally-sourced plugin that only project settings enable never auto-installs (v2.1.195+): each machine runs `/plugin install <entry>` once; the committed declaration then keeps it enabled and pinned.

6. **One registration route per marketplace name.** A project must not both declare a marketplace in `extraKnownMarketplaces` and CLI-register the same name. The collision breaks plugin resolution. Inside a container, a marketplace added from a local clone must be reachable from the container: mount the clone read-only or use the GitHub source. An unreachable source loads as `cache-miss` and the session silently runs harness-less. Both were measured in the eval bench's marketplace installs.

7. **Mistral Vibe loads project configuration from a trusted folder only.** `AGENTS.md`, `.vibe/agents/` and `.vibe/config.toml` are ignored until the folder is trusted. An interactive session asks on first start. A headless `vibe -p` run never asks and takes `--trust` for that run. Nothing in the harness depends on a file under `~/.vibe`.

8. **A Vibe subagent holds five built-in tools and nothing else.** `enabled_tools` narrows `read_file`, `write_file`, `edit`, `bash` and `skill`; search runs through `bash`. The shipped heads withhold `skill`, by the rule that no harness agent holds a skill tool. Vibe preloads nothing, so each dispatch reads its skills by path with `read_file`. A retired name such as `grep` matches no tool a subagent holds. Vibe starts a project subagent without the session's MCP servers, connectors and question tool, and a subagent spawns none of its own. The web grant of the `code-quality-reviewer` therefore has no Vibe counterpart. The system prompt lists each agent's description cut at 200 characters. Instructions above 65,536 characters reject the agent file. The battery pins the key set, the tool names, `agent_type = "subagent"` and the length. The pins transcribe Vibe's source at 3.1.5, not a verified runtime load.

9. **A Vibe allow-list replaces the built-in list, and a heredoc always asks.** A `[tools.bash] allowlist` in `.vibe/config.toml` replaces Vibe's default list, so the skeleton restates the 3.1.5 defaults unchanged before the harness engines. A listed prefix is not the whole decision: Vibe's command policy still asks for a `find` with `-exec` or `-delete` (`vibe/core/tools/builtins/_shell_command_policy.py:481-497`). Vibe rewrites a config whose list lacks the `bash_read_only_defaults_v1` entry in `applied_migrations`; the skeleton carries it. Vibe's shell analysis marks a heredoc as syntax that needs approval, whatever the list holds. Each `handoff.py append` therefore goes to the approval policy. The skeleton sets `default_approval_policy = "smart-approve"`, which a trusted project config may set and which outranks the user's own default. Under it a classifier judges the call; under `ask` or `accept-edits` it asks; a headless run denies what still asks. The list also carries `grading.py` and `changeset.py`, and no build or test command.

---

## 2. IDE Compatibility

**This project targets CLI use.** The committed agent definitions target Claude Code, GitHub Copilot CLI, OpenCode, and Mistral Vibe. This section serves users extending the same filesystem-based pipeline into an IDE workflow. The IDE path is not a maintained first-class target.

The pipeline runs unchanged in IDE plugins that delegate to the same CLIs: filesystem layout, skills, and `.scratch/` state are tool-agnostic. Plugin ecosystems diverge on where they look for skills and agents, and not every CLI feature (parallel subagents, `/fleet`, Agent Teams) has an IDE equivalent today.

### Plugin Matrix

| IDE plugin | `AGENTS.md` (recorded for `CLAUDE.md`; unverified for `AGENTS.md`) | `.claude/skills/` | Agents path | Notes |
|---|---|---|---|---|
| Claude Code — VS Code extension | Yes | Yes | `.claude/agents/` | Wraps the Claude Code CLI; behavior identical |
| Claude Code — IntelliJ plugin (Beta) | Yes | Yes | `.claude/agents/` | Wraps the Claude Code CLI; behavior identical |
| GitHub Copilot — VS Code | Yes (+ `copilot-instructions.md`) | Yes | `.github/agents/` | Agent skills shared with Copilot CLI and cloud agent |
| GitHub Copilot — JetBrains plugin | Partial (`copilot-instructions.md` primary) | Limited | `.github/agents/` | Chat/completion focus; no `/fleet` |
| Cursor / Windsurf | `AGENTS.md` via convention | Windsurf reads `.claude/skills/` with Claude-config flag; native path is `.agents/skills/` | Tool-specific | OpenSkills-style wrappers can bridge skills, but add a dependency for what a symlink solves |

### Extending to an IDE Without Duplicating Content

Keep `.claude/skills/` as the single source. Where a tool insists on its own path, symlink instead of copy:

- **Cursor/Windsurf native path:** `.agents/skills → .claude/skills` when native discovery is preferred over the Claude-config flag.
- **Agent definitions** stay per-tool, following §1's [thin agents, portable skills](#agents--subagents) principle. Because agents carry only persona and frontmatter, per-tool duplication is cheap, and rendering the bodies from the `.claude` copy removes what little remains.

Symlinks work on Linux/macOS natively and on Windows with `git config core.symlinks true`. Do not commit duplicated skill content.

### A JetBrains IDE as a Semantic Oracle

The plugin matrix above covers running the pipeline *inside* an IDE. A separate, opposite option exists: the CLI queries a running IDE's MCP server (IntelliJ IDEA for Java, GoLand for Go) as a read-only semantic oracle. The doctrine is owned by the [Adoption Guide § JetBrains Semantic Oracle](adoption-guide.md#jetbrains-semantic-oracle); this table is the cross-tool map:

| Concern | Where it lives (Java / Go) |
|---|---|
| Setup and exposed-tool rationale | [`intellij-mcp-integration.md`](../samples/java-spring-boot/.claude/skills/intellij-idea/intellij-mcp-integration.md) / [`goland-mcp-integration.md`](../samples/go/.claude/skills/goland/goland-mcp-integration.md) |
| Runtime routing and the resolution-claim citation rule | `intellij-idea` skill / `goland` skill |
| Connection health check (connected ≠ usable) | `intellij-idea-doctor` skill / `goland-doctor` skill |

**Maturity:** IntelliJ IDEA and GoLand bundle and enable the MCP server by default since 2025.2. Per-client wiring status (which clients are wired, working, or gated upstream) lives in the integration docs above, each carrying the version-stamped client table. Those two samples ship this integration: IntelliJ IDEA in Java Spring Boot, GoLand in Go.

---

## 3. Tool Comparison: Decision Framework

Each tool's capabilities below are a snapshot; the `Status:` line at the top of this document carries the date, and `update-research` refreshes it. Read the comparison for the durable shape of each tool's strengths, not the version-stamped specifics.

### When to Use Claude Code

**Use it when:**
- The primary workflow is terminal-based coding
- Review fan-out needs parallel subagent execution
- The team standardizes on Anthropic models
- The workflow leans on the skill and agent features listed below, and the other three tools lack an equivalent for the larger part of them
- A confined run is wanted: `claude-dev` runs Claude Code in a container behind a filtering proxy ([tools/agent-dev](../tools/agent-dev/README.md))

**Where it is strongest:**
- Subagent architecture ships four built-in agents (Explore, Plan, General-purpose, Bash) that cover the common delegation needs out of the box
- Subagent configuration surface covers `effort`, `maxTurns`, `disallowedTools`, inline `hooks`, `skills` preloading, `isolation: worktree` for conflict-free parallel work, and `background` mode
- Skills system supports `context: fork`, `agent:` delegation, dynamic context injection, and `allowed-tools` scoping
- Hooks (`PreToolUse`, `PostToolUse`, `Stop`, `SubagentStop`, `SessionStart`) give fine-grained control, including agent-based hooks that spawn verification subagents
- Plugin ecosystem with marketplaces for distributing skills, agents, hooks, and MCP servers

**Where it falls short:**
- Claude models only: no GPT, no Gemini, no open models
- Core system prompt is not customizable without third-party tools
- Agent Teams is experimental with known limitations
- Pro plan rate limits hit quickly with parallel subagents

### When to Use OpenCode

**Use it when:**
- Multi-provider flexibility is needed (75+ providers)
- The workflow splits models: e.g. Gemini for exploration, Claude for implementation
- Cost optimization routes cheap tasks to cheaper models
- The team has mixed model subscriptions
- Full control over system prompts matters
- A confined run is wanted: `opencode-dev` runs OpenCode in the confinement `claude-dev` gives Claude Code ([tools/agent-dev](../tools/agent-dev/README.md#opencode-dev))

**Where it is strongest:**
- Provider-agnostic: any model, any provider, per-agent model selection; powered by Models.dev provider list
- Fully open-source and customizable: everything is a markdown file
- TUI with Vim-like keybindings; Tauri desktop app on all platforms
- Agent definitions are more granular: ordered `permissions` rules matched by action and resource, `steps`, `hidden`, a `subagent` rule for controlling which agents an agent can launch, `color` for UI customization
- Skill permissions with pattern-based access control (`allow`/`deny`/`ask`) per agent
- GitHub agent for repository automation (`opencode github install`)
- ACP (Agent Client Protocol) support for integration with external tools

**Where it falls short:**
- No equivalent to Agent Teams: no built-in multi-session orchestration
- Community-driven, not backed by a model provider: new Claude Code features (skills frontmatter fields, Agent Teams, hooks surface) reach OpenCode only after a community reimplementation, if at all
- Skills ecosystem is smaller; skill frontmatter reads `name`, `description`, `disable-model-invocation` and `metadata` (no `allowed-tools`, `context: fork`, or `agent:` delegation like Claude Code)
- Hooks exist only through the TypeScript plugin interface: no declarative frontmatter or JSON-config hooks like Claude Code. A plugin is a directory under `.opencode/plugins/`, and a plugin written for OpenCode 1 does not run

### When to Use Mistral Vibe

This section states what Vibe's source at 3.1.5 shows. One slice has run end to end on Vibe, in a headless session, and one eval task passed its held-out test in three of three local runs outside the trend. The known gaps are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps).

**Use it when:**
- The team standardizes on Mistral models
- A headless run needs a hard bound: `--max-turns`, `--max-price` and `--max-tokens` stop a `vibe -p` run, subagents included
- The approval rules must stay out of the repository's reach

**Where it is strongest:**
- The approval policy is chosen apart from the agent: `ask`, `accept-edits`, `smart-approve` or `auto-approve`. A project's agent file cannot redefine a policy
- A subagent's tool grants only narrow the session's: a profile refuses or prompts, and never allows what the session refuses
- Programmatic mode prints `text`, `json` or `streaming` output and lists each denied call
- Custom models and providers are config entries (`[[models]]`, `[[providers]]`), with a per-agent `active_model`; the harness pins one alias for every agent

**Where it falls short:**
- It reads no skill from `.claude/skills/` without the `skill_paths` entry
- A project subagent gets no MCP tool, no web tool and no question tool, so the IDE oracle stays unwired
- An agent file has no turn-cap key, and the thinking level belongs to a `[[models]]` entry, not to the agent
- A heredoc never passes on the allow-list, so each ledger append rests on the approval policy
- Hooks fail open unless a hook sets `strict = true`
- The known gaps of the harness target are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps)

### When to Use GitHub Copilot CLI

**Use it when:**
- Native GitHub integration (issues → PRs → reviews) from the terminal is needed
- Async cloud-based work should run through the Copilot coding agent
- `/fleet` parallel subagent execution with multi-model support is needed
- The organization has a Copilot Enterprise subscription
- One tool must offer multi-model choice (Claude Opus 5, GPT-5.3-Codex, Gemini 3 Pro)

**Where it is strongest:**
- Reads `AGENTS.md` natively: no redirect file needed, shares rules with Claude Code, OpenCode and Mistral Vibe
- Full terminal-native coding agent (GA Feb 2026) with autopilot mode, `/fleet` for parallel subagent execution, built-in specialized agents (Explore, Task, Code Review, Plan), and cloud delegation with `&` prefix
- Multi-model support with model fallback chains in agent profiles: `model: ['Claude Opus 5 (copilot)', 'GPT-5.3-Codex']`
- Path-specific `.instructions.md` files with `applyTo` for granular rules per file type
- Copilot coding agent runs asynchronously in the cloud: `&` prefix delegates, `/resume` pulls results back
- Organization-level custom agents via `.github-private` repos
- Native MCP server integration in agent profiles (GitHub MCP and Playwright MCP enabled by default)
- Plugin system with marketplaces
- Plan mode → autopilot + `/fleet` workflow for large tasks

**Where it falls short:**
- CLI and coding agent are different surfaces: agent profiles are not fully interchangeable (`argument-hint` ignored by coding agent on GitHub.com)
- Custom agents are a newer feature, less battle-tested than Claude Code's subagents
- Context window is mediated through Copilot's Agent Control Plane, not raw model context like Claude Code's direct model-context window
- `/fleet` orchestration overhead may not suit small tasks
- Premium request economics: each subagent spawn counts as a separate billable request under Copilot's premium-request model

### Cross-Tool Strategy Matrix

| Scenario | Recommended Tool | Why |
|---|---|---|
| Full pipeline execution (stages 4–5) | Claude Code | Four built-in subagents, skills integration, coordinator pattern |
| Parallel review execution | Claude Code or Copilot CLI | CC subagents for tight integration; CLI `/fleet` for GitHub-native workflows |
| Cost-sensitive exploration | OpenCode | Route to Haiku/Gemini Flash for read-only tasks |
| Terminal-native autonomous work | Copilot CLI or Claude Code | CLI autopilot + `/fleet` for GitHub-integrated flow; CC for Anthropic-native flow |
| Async PR creation from issues | Copilot CLI | `&` delegates to cloud coding agent; `/resume` pulls results back |
| Cross-model quality comparison | Any of the four | OpenCode has 75+ providers with a per-agent model; Claude Code remaps the pins per tier and Copilot CLI per session; Mistral Vibe redefines an alias under `[[models]]` ([open-weight models](open-weight-models.md#the-mapping)) |
| Enterprise-wide standards | Copilot CLI | Organization agents via `.github-private`, instruction inheritance, policy controls |
| Cloud-delegated background tasks | Copilot CLI | `&` prefix delegates to cloud agent, freeing terminal; `/resume` to check progress |

---

## 4. Sources

This section lists the community collections and the pages each tool's rows were read from. [`references.md`](references.md) indexes the reference's outside sources by theme.

### Community
- [awesome-copilot](https://github.com/github/awesome-copilot) — community agents, skills, and instructions
- [anthropics/skills](https://github.com/anthropics/skills) — cross-compatible skills marketplace
- [everything-claude-code](https://github.com/affaan-m/everything-claude-code) — cross-harness agent optimization

### Claude Code
- [Agent Teams documentation](https://code.claude.com/docs/en/agent-teams) — multi-session orchestration, team creation, teammate communication
- [Memory and project instructions](https://code.claude.com/docs/en/memory) — `AGENTS.md` reading, the `CLAUDE.md` precedence gate, `@` imports, the instruction-files setting
- [Custom subagents](https://code.claude.com/docs/en/sub-agents) — agent format, built-in subagents, YAML frontmatter reference
- [Skills documentation](https://code.claude.com/docs/en/skills) — SKILL.md format, frontmatter fields, progressive disclosure, auto-invocation
- [Agent Skills open standard](https://resources.anthropic.com/hubfs/The-Complete-Guide-to-Building-Skill-for-Claude.pdf) — portable skill format specification

### OpenCode
- [Instructions documentation](https://opencode.ai/docs/instructions/) — AGENTS.md format, CLAUDE.md fallback behavior, precedence rules
- [Agents documentation](https://opencode.ai/docs/agents/) — agent types, markdown/JSON formats, the native keys
- [Permissions documentation](https://opencode.ai/docs/permissions/) — the rule list, the actions, paths outside the project
- [Migration from OpenCode 1](https://opencode.ai/docs/migrate-v1/) — the renamed keys and tools, and how a 1.x file is read
- [Agent Skills](https://opencode.ai/docs/skills/) — skill discovery paths, frontmatter fields, Claude Code compatibility

### Mistral Vibe
- [mistral-vibe source](https://github.com/mistralai/mistral-vibe) — read at v3.1.5: the agent loader, the tool and permission resolvers, the config schema, the built-in self-reference skill
- [Mistral Vibe documentation](https://docs.mistral.ai/vibe/code/cli) — installation, configuration, agents, skills

### GitHub Copilot CLI
- [Copilot CLI overview](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli-agents/overview) — terminal-native agents, subagents, autopilot mode
- [Fleet mode](https://docs.github.com/en/copilot/concepts/agents/copilot-cli/fleet) — parallel subagent execution with `/fleet`
- [CLI custom agents](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-custom-agents-for-cli) — agent profiles, creation wizard, `.agent.md` format
- [CLI custom instructions](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions) — CLAUDE.md, AGENTS.md, GEMINI.md support, path-specific `.instructions.md`
- [CLI agent skills](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/create-skills) — SKILL.md format, project/personal paths, skill discovery
- [Custom agents configuration](https://docs.github.com/en/copilot/reference/custom-agents-configuration) — full YAML reference, MCP servers, tool names
- [Custom agents concepts](https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-custom-agents) — agent profiles, organization-level agents
- [Custom instructions](https://docs.github.com/copilot/customizing-copilot/adding-custom-instructions-for-github-copilot) — copilot-instructions.md, CLAUDE.md, AGENTS.md, instruction hierarchy
- [Autopilot mode](https://docs.github.com/en/copilot/concepts/agents/copilot-cli/autopilot) — autonomous task completion without per-step approval
