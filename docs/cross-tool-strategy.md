# Cross-Tool Strategy: Compatibility, IDE Paths, and Tool Choice

**Status:** Version-stamped snapshot — model names, GA dates, provider counts, and version pins reflect each tool's state as of mid-2026. `update-research` refreshes this document; the durable architecture lives in [`specialist-agent-workflow.md`](specialist-agent-workflow.md). The OpenCode columns are read from the documentation and source of OpenCode 2.4.5 (2026-12-04); a fact that names 2.6.7 is read from that release's source. The Mistral Vibe columns are read from Vibe's source at Mistral Vibe 3.1.5 (2026-11-24). The Mistral Vibe target's known gaps are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps). The Codex CLI columns are read from the source and help text of Codex CLI 0.177.3 (2026-12-12) and from undated documentation fetched that day. The known gaps of the Codex CLI target are listed under [§ Codex CLI Known Gaps](#codex-cli-known-gaps).
**Primary Tool:** Claude Code · **Secondary:** GitHub Copilot CLI, OpenCode, Mistral Vibe ([known gaps](#mistral-vibe-known-gaps)), Codex CLI ([known gaps](#codex-cli-known-gaps))

> **Scope note:** This guide describes cross-tool support for the sample projects (`samples/go/`, `samples/java-spring-boot/`, and `samples/generic/`). The root of this reference monorepo is itself maintained with Claude Code only. The multi-tool layout (`.github/agents/`, `.opencode/`, `.vibe/`, `.codex/`) lives inside each sample, not at the root.

This document makes three decisions and carries the evidence behind them. They are one rules file (`AGENTS.md`, never a `CLAUDE.md` beside it), one skills tree (`.agents/skills/`, with a copy for Claude Code), and thin per-tool agent definitions with rendered bodies. § 1 holds the matrices that justify the decisions and the gotchas that enforce them. § 2 covers the IDE paths; § 3 the tool-choice framework.

---

## 1. Cross-Tool Compatibility

### Rules Files

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe | Codex CLI |
|---|---|---|---|---|---|
| **Primary rules file** | `AGENTS.md` (project root); a `CLAUDE.md` variant takes its place | `AGENTS.md`, `CLAUDE.md`, or `.github/copilot-instructions.md` | `AGENTS.md` (project root) | `AGENTS.md` (project root, trusted folder only) | `AGENTS.md`, from the project root down to the working directory; an `AGENTS.override.md` takes its place |
| **Reads `AGENTS.md`?** | Yes, when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` sits in the working directory and no `CLAUDE.md` sits above it (v2.1.277+) | Yes (always-on, additive) | Yes (native, takes precedence) | Yes, from a trusted folder: the working directory up through the trust chain | Yes, up to 32 KiB across the project's files; not in a project marked untrusted |
| **Reads `CLAUDE.md`?** | Yes (native, in place of `AGENTS.md`) | Yes (always-on, additive) | Yes (fallback if no `AGENTS.md`) | No | No, unless a config names it in `project_doc_fallback_filenames` |
| **Global rules** | `~/.claude/CLAUDE.md` | `COPILOT_CUSTOM_INSTRUCTIONS_DIRS` env var | `~/.config/opencode/AGENTS.md` | `~/.vibe/AGENTS.md` | `~/.codex/AGENTS.md` |
| **Nested/directory rules** | `AGENTS.md` or `CLAUDE.md` in subdirs, loaded when a file there is read | `*.instructions.md` files in `.github/instructions/` (with `applyTo` frontmatter) | Glob patterns in `opencode.json` | `AGENTS.md` in subdirs, loaded when `read_file` reads a file below it | `AGENTS.md` in each directory from the project root to the working directory, read once at the start; none below it |

**Decision: Use `AGENTS.md` only. Do not create `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, or `copilot-instructions.md`.**

All five tools read `AGENTS.md` at the project root natively. OpenCode reads it as its primary rules file. Copilot CLI reads it as always-on instructions. Mistral Vibe reads it from a trusted folder and reads no other rules filename. Codex CLI reads it within a budget of 32 KiB, and reads `AGENTS.override.md` in its place when one exists. Claude Code reads it when no `CLAUDE.md` variant exists in the working directory or above it ([ADR 2026-11-24](adr/2026-11-24-agents-md-as-the-rules-file.md)).

A second rules file breaks this. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in place of `AGENTS.md` and gives no error: the session starts without the project rules. Copilot CLI merges `CLAUDE.md` and `.github/copilot-instructions.md` with `AGENTS.md` additively, which duplicates or conflicts. OpenCode reads a `CLAUDE.md` only in a directory that has no `AGENTS.md`. Mistral Vibe never reads one, and Codex CLI reads one only when a config names it. One file. Five tools. Zero duplication.

Codex CLI has a displacing file of its own: `AGENTS.override.md` is read in place of `AGENTS.md` in the same directory. The battery fails one at the root, in a sample, or in a workspace member, and the doctor fails one in a project that carries Codex. The three sample rules files hold 22,478 to 23,868 bytes; the doctor warns above 32,768.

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

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe | Codex CLI |
|---|---|---|---|---|---|
| **Skill format** | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter |
| **Project path** | `.claude/skills/*/SKILL.md` | `.github/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`, `.claude/skills/*/SKILL.md`, first found wins | `.claude/skills/*/SKILL.md` and `.agents/skills/*/SKILL.md` as equal roots, the second replacing the first; `.opencode/skill/` and `.opencode/skills/` | `.vibe/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`; `.claude/skills/` only through `skill_paths` | `.agents/skills/*/SKILL.md`, `.codex/skills/*/SKILL.md`; never `.claude/skills/` |
| **Global path** | `~/.claude/skills/*/SKILL.md` | `~/.copilot/skills/*/SKILL.md`, `~/.agents/skills/*/SKILL.md`; `~/.claude/` is no longer loaded (changelog 1.0.36) | `~/.claude/skills/*/SKILL.md`, `~/.agents/skills/*/SKILL.md`, `~/.config/opencode/skills/*/SKILL.md` | `~/.vibe/skills/*/SKILL.md`, `~/.agents/skills/*/SKILL.md` | `~/.agents/skills/*/SKILL.md`; `~/.codex/skills/*/SKILL.md`, which the source calls deprecated |
| **Auto-invocation** | Yes (by description match) | Yes (by description match) | Yes (by description match) | Yes (the model loads a skill through the `skill` tool) | Yes (by description match) |
| **Slash command** | `/skill-name` | `/skill-name` | `/skill-name` | `/skill-name` for a `user-invocable` skill | `$skill-name`, or the `/skills` list |
| **Supporting files** | Scripts, templates, references in skill dir | Scripts, examples in skill dir | Scripts, templates in skill dir | Files in skill dir | Files in skill dir; an optional `agents/openai.yaml` |

**Decision: the skills sit in `.agents/skills/`, with a generated copy in `.claude/skills/` for Claude Code.**

Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read `.agents/skills/` themselves. Claude Code reads `.claude/skills/` alone, per its documentation, so a project that carries Claude Code holds a copy there. `materialize` rewrites the copy from `.agents/skills/` on every run, and the doctor fails a copy that differs. No project holds a symbolic link, and no config entry is needed: the Vibe skeleton carries no `skill_paths` line. The battery fails a link at either folder in a sample, and a `.codex/skills/`, `.vibe/skills/`, `.github/skills/` or `.opencode/skills/` directory there. The reasons, the options and the evidence per tool are in [ADR 2026-12-12](adr/2026-12-12-the-skills-tree-follows-the-tools.md).

With both folders present, three tools see each skill twice on disk and list it once. OpenCode 2.4.5 keys a skill by its folder name, and the later root, `.agents`, replaces `.claude` without a message (source). Mistral Vibe 3.1.5 to 3.2.3 keys by `name`, and the first found wins (source; four headless sessions on 3.2.1 listed no name twice). Copilot CLI keys by `name`, and the first found wins, in the order `.github/skills/`, `.agents/skills/`, `.claude/skills/` (documentation and changelog 1.0.121, read 2026-12-12; changelog to 1.0.125). No OpenCode or Copilot CLI session was run for this. Codex CLI 0.177.3 removes duplicates by canonical path only and reads one of the two folders. With real files under `.agents/skills/` a Codex root listed 24 of 24 harness skills of the generic sample at the last commit, none twice (2026-12-12).

Vibe reads `.agents/skills/` at the trusted working directory alone and does not walk up, so a Vibe session starts at the project root. That its project config is found without a walk-up is probable, not settled: one property of the 3.1.5 source was read. The Agent Skills open standard means the same `SKILL.md` file with the same YAML frontmatter is portable across all five tools.

### Agents / Subagents

| Feature | Claude Code | GitHub Copilot CLI | OpenCode | Mistral Vibe | Codex CLI |
|---|---|---|---|---|---|
| **Agent format** | `.md` with YAML frontmatter | `.agent.md` with YAML frontmatter | `.md` with YAML frontmatter, or an `agents` entry in `opencode.json` | `.toml`, one file per agent; the file name is the agent name | `.toml`, one file per agent; the `name` key is the agent name |
| **Project path** | `.claude/agents/*.md` | `.github/agents/*.agent.md` | `.opencode/agents/*.md` | `.vibe/agents/*.toml` | `.codex/agents/*.toml` |
| **Global path** | `~/.claude/agents/*.md` | `~/.copilot/agents/*.agent.md` | `~/.config/opencode/agents/*.md` | `~/.vibe/agents/*.toml` | `~/.codex/agents/*.toml` |
| **Key frontmatter** | `name`, `description`, `tools`, `disallowedTools`, `model`, `effort`, `maxTurns`, `hooks`, `skills`, `isolation`, `background` | `name`, `description`, `tools`, `model` (a list as a fallback chain is documented for VS Code alone), `hooks`, `mcp-servers`, `handoffs` | `name`, `description`, `mode`, `model`, `steps`, `permissions`, `hidden`, `color`, `disabled`, `request` | Top-level TOML keys: `description`, `display_name`, `instructions`, `agent_type`, `safety`, `active_model`, `models`, `providers`, `allowed_models`, `compaction_model`, `vision_model`, `auto_compact_threshold`, `enabled_tools`, `disabled_tools`, `enabled_skills`, `disabled_skills`, `skill_paths`, `system_prompt_id`, `system_prompt_behavior`, `tools` | Top-level TOML keys: `name`, `description`, `developer_instructions`, `nickname_candidates`, and the `config.toml` keys. Of those, `model`, `model_reasoning_effort`, `model_reasoning_summary`, `model_verbosity`, `personality` and `service_tier` reach the child. An unknown key drops the file |
| **Subagent spawning** | Automatic (by description) or explicit | Automatic or explicit | The model calls the `subagent` tool with the agent's id | The model calls `agents.spawn`; `config_name` loads the definition, and a spawn without it starts a generic subagent | The model calls the spawn tool; `agent_type` loads the definition, and a spawn without it starts a copy of the root or the built-in default agent |
| **Multi-agent coord** | Agent Teams (experimental) | `/fleet` (parallel subagents) | Subagents two levels deep by default (source, 2.6.7; one level at 2.4.5); a child continues by its session id | Up to 32 live subagents, one level deep; `agents.send_message` reaches an idle child | Six open agents by default, one level deep; a finished agent counts until closed; a follow-up tool reaches an existing child |
| **Background delegation** | `background` frontmatter field | `&` prefix delegates to cloud agent | Every subagent runs in the background; the parent receives a report when the child goes idle | `agents.spawn` returns at once; the `wait` tool collects child results | The spawn tool returns at once; a wait tool collects child results |
| **Built-in subagents** | Explore, Plan, General-purpose, Bash | Explore, Task, Code Review, Plan | Build, Plan, General, Explore | Explore | `default`, `explorer`, `worker` |

Besides each tool's own keys, the harness adds two of its own on shipped agent files: `toolCallBudget` (`.claude/agents` and `.github/agents`) and `variant-of` (`.claude/agents` only). The latter is the render key marking a tier variant ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)). Both ride as unknown keys. Claude Code tolerates them; GitHub's reference does not say what Copilot does with an unknown key. A table refresh from upstream docs never carries them. The OpenCode, Vibe and Codex files carry neither. OpenCode logs a warning at each load for a key outside its native set. Vibe reports such a key as a config issue and refuses it under `strict_config`. Codex drops an agent file that holds a key it does not know: `toolCallBudget = 20` gave "Ignoring malformed agent role definition" on 0.177.3 (2026-12-12). No budget reaches an OpenCode, a Vibe or a Codex agent: the bodies name the `toolCallBudget` key, the file lacks it, and prose carries no number.

**Decision: Thin agents, portable skills — define agents per-tool.**

Agent definitions are tool-specific. The YAML frontmatter fields differ. The tool permissions differ. The model selection syntax differs. Do not try to make one file work everywhere. Instead, keep the workflow intelligence in skills (portable) and keep agent definitions thin: persona, tool restrictions, and model choice. This is the **thin agents, portable skills** principle, and it makes per-tool duplication cheap: each agent file is hand-owned frontmatter plus a body rendered from the `.claude` copy. A Vibe agent file is TOML: a hand-owned head of top-level keys, then the rendered body as the literal string under `instructions`. A Codex agent file has the same shape, with the body under `developer_instructions`. The registry row of each TOML tool names its body key, and the renderer and the battery read it there. The battery parses each file and holds that string to the base body byte for byte.

The model pins name the same release in each tool's syntax on three tools. Mistral Vibe runs one model: every agent file pins the alias `mistral-5-flash` in `active_model`. Mistral 5 Flash is a public preview, announced 2026-12-17. Vibe 3.2.5 does not build the alias in, and a headless session did not take it from the fetched model catalog: Vibe refused every agent file (2026-12-18). The project's `.vibe/config.toml` defines it in a `[[models]]` entry that names the release `mistral-5-0-flash`, and the doctor warns when an agent file pins an alias with no entry. Two local runs of `owners-page-param` on it finished the pipeline and passed the held-out test, on Vibe 3.2.5 on 2026-12-18: one with thinking off, one at `high`. They are outside the trend and carry no judged score. The 15 recorded runs on v0.7.1 executed on it at `high`. The 15 recorded runs on v0.6.5 executed on Mistral Large 4, `mistral-large-4-0`. A model change is one replace over the agent files. Codex CLI keeps the two tiers on OpenAI models: `gpt-6.3-astra` where the Claude Code file pins the higher tier, `gpt-6.2-sol` elsewhere. Every Codex head sets `model_reasoning_effort = "medium"`. Both names are in the 0.177.3 model catalog; the mapping of tiers to them is unmeasured. The specialists' tier split is [ADR 2026-06-11](adr/2026-06-11-model-tiering.md):

| Pin | Claude Code | OpenCode | GitHub Copilot | Mistral Vibe | Codex CLI |
|---|---|---|---|---|---|
| Sonnet | `claude-sonnet-5-6` | `openrouter/anthropic/claude-sonnet-5.6` | `['Claude Sonnet 5.6 (copilot)', 'Claude Sonnet 5.5 (copilot)']` | `mistral-5-flash` | `gpt-6.2-sol` |
| Opus | `claude-opus-5-6` | `openrouter/anthropic/claude-opus-5.6` | `['Claude Opus 5.6 (copilot)', 'Claude Opus 5.5 (copilot)']` | `mistral-5-flash` | `gpt-6.3-astra` |

The Copilot pin is a two-entry fallback chain: Copilot silently substitutes its session default for an unavailable model, so the chain pins the fallback to the prior same-tier release. The pin is unverified on Copilot CLI. GitHub's reference types `model` as one string, and the VS Code reference alone documents a list. The same reference gives the `(copilot)` suffix as the form of VS Code's local harness. An unset model inherits the session's default, so an unread pin would run every agent on that model (read 2026-12-28). Running the pins on another provider is an operator-side mapping per tool with the pins untouched; [`open-weight-models.md`](open-weight-models.md#the-mapping) carries it, Copilot CLI's session-level own-provider variables included. Invocation differs per tool. Claude Code invokes skills with `/<skill>` and delegates via the Agent tool. OpenCode loads a skill through its `skill` tool and delegates through its `subagent` tool. Copilot CLI uses `/fleet` for parallel review. Mistral Vibe loads a `user-invocable` skill with `/<skill>` and delegates through `agents.spawn`. Vibe rejects an agent file whose `active_model` names an alias the session does not define, and never falls back to the session's model. Codex CLI loads a skill by description or by `$<skill>` and delegates through its spawn tool with `agent_type`.

The tier ladder ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)) is tool-neutral: the deterministic router names `feature-implementer-routine` for `routine`-rated initial implementations and all-autofix fix rounds, and its decision is the same on every tool. No run has measured Copilot CLI or OpenCode. On Codex CLI one local eval run dispatched the variant, which made its 45 requests on the second pin. On Mistral Vibe the dispatch of a named agent was observed in two interactive sessions. The variant pins the checklist tier's model, so the saving lands on Claude Code and OpenCode, and on Copilot CLI where it reads the pin. On Codex CLI the variant runs the second pin, which lists at a quarter of the first pin's price. On Mistral Vibe the variant stays as a file, so the router needs no per-tool branch, and it runs the same model as the plain implementer. The Claude Code copy also pins the tier's `effort`; the Copilot, OpenCode and Vibe mirrors carry no effort control, and every Codex head pins `medium`. The battery fails a Vibe head on any other alias, and a Codex head whose model does not follow its base's tier. Adherence is prompt-discipline like every dispatch. `handoff.py tier` re-derives the tier the ledger prescribes; which agent file a tool loaded is not recorded, so adherence shows in cost, never in the ledger.

### What Holds on Each Tool

The pipeline's guarantees sit in two places. The engine is `scripts/agent-team/handoff.py` with its router, append gates and the doctor: any root that runs the commands gets it. The harness's hooks are registered on Claude Code; two of them are also registered on Mistral Vibe, which has one guard of its own. Two are registered on Codex CLI, which has two guards of its own. A guarantee the harness depends on belongs in the engine; a hook may add convenience on top.

| Guarantee | Where it lives | Claude Code | Copilot CLI | OpenCode | Mistral Vibe | Codex CLI |
|---|---|---|---|---|---|---|
| Routing decision, gates, ceilings, currency of a review's inputs | router | Yes | Yes | Yes | Yes | Yes |
| The decision is recorded, and the `dispatch-start` of an agent it does not name is refused | `route --record`, append gate | Yes | Yes | Yes | Yes | Yes |
| A recorded halt stands until a `human-decision` names it; no other record and no override lifts it | router, `route-override`, append gate | Yes | Yes | Yes | Yes | Yes |
| An agent that started and appended nothing is recovered: an implementer continues and then re-triages, an expert or reviewer is retried once and then halted | router, from the ledger | Yes | Yes | Yes | Yes | Yes |
| A dispatch that returns no record three times halts | router, from the recorded decisions | Yes | Yes | Yes | Yes | Yes |
| A record that fails its schema is refused | `append` | Yes | Yes | Yes | Yes | Yes |
| A redirect, a `tee`, or a write-tool call onto the ledger is denied | `PreToolUse` hook | Yes | No | No | No | Registered on `Bash` and on `apply_patch`; no denial observed |
| The `handoff.py` commands on the default ledger, schemas and layout need no approval prompt | `PreToolUse` hook | Yes, from the project's top folder, except `append human-decision`, which [keeps the ordinary prompt](#self-declared-authors) | by the tool's own pre-approval | by the tool's default, which allows `shell` | Plain engine commands by the `[tools.bash] allowlist`, whose prefix entry also covers the engine's path options (`--file`, `--schemas`, `--layout`, `--window-tiers`). A heredoc `append` is judged by the classifier under `smart-approve` and asks under `ask` or `accept-edits` | Under `--sandbox workspace-write`, `handoff.py --help` and a quoted heredoc append exited 0 in one headless session; no `append` or `route` ran, and no interactive session has run |
| A session whose rules file was displaced is told | `SessionStart` hook | Yes | No | No | No; an untrusted folder loads no rules file | No; the doctor fails an `AGENTS.override.md` |
| The root is held while the router names a dispatch | `Stop` hook; `post_agent` hook on Vibe | Yes | No | No | Built from source, not run | Registered; the block form continued one probe session, and the guard itself has not run |
| A message to an existing agent carries only the bare `continue` | `PreToolUse` hook; `pre_tool` hook on Vibe | Yes | No | No | Yes; denied in one probe on 2026-12-03, on a registration that checked for the script first | No; a hook receives the message as an opaque token |
| An agent starts from its definition | the tool's spawn argument; `pre_tool` hook on Vibe; `PreToolUse` hook on Codex CLI | Yes; the agent name selects it | Yes; the agent name selects it | Yes; the agent name selects it | Yes, by the spawn guard; one named spawn passed on 2026-12-04, no denial observed | By the spawn guard on `agent_type`; one named spawn loaded its definition, no denial observed |
| A truncated agent resumes in place | agent teams, `continue` filter | Yes | No; a fresh dispatch | No; a fresh dispatch | No; a fresh dispatch | No; a fresh dispatch |
| A turn cap per agent | frontmatter | `maxTurns` | none | `steps` | none | none |
| An effort pin per agent | frontmatter | `effort` | none | none | `thinking`, read at Vibe 3.2.5; no head sets it, and the `[[models]]` entry carries the level | `model_reasoning_effort` |
| A tool-call budget in the agent file | frontmatter | `toolCallBudget` | `toolCallBudget` | none; no budget reaches the agent | none; no budget reaches the agent | none; no budget reaches the agent |

These statements bound the table.

- The engine rows hold only for a root that runs `route --record` and dispatches what it names. The rules chapter tells every tool to; nothing forces a root that does not.
- The write guard denies `tee` with any options and operands before the log path. It matches the path without regard to case, repeated slashes or `.` segments.
- The pre-approval hook gives a glob spelling of a path option the normal prompt. In a project install it approves from the project's top folder alone.
- The Claude Code plugin registers the same hook files as a project install. Run from the plugin, the pre-approval hook and the stop guard first compare the project's engine folders with the plugin's checksum list. The pre-approval hook asks from any folder that holds no regular `scripts/layout.toml`. The message guard acts when the session's project or the working folder is a harness project.
- Without the write guard, `handoff.py validate` still catches a corrupting write. A well-formed rewrite or a deleted line goes unseen on Copilot CLI, OpenCode and Mistral Vibe. On Codex CLI the guard is registered and no denial has been observed.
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
- Codex CLI loads the project's `.codex/` files, agents, hooks and config, in a trusted project only. `codex exec --trust` trusts the project and records that in the user's Codex config.
- With `--trust` alone no Codex project hook ran; with `--dangerously-bypass-hook-trust` every hook ran (0.177.3, 2026-12-12). The documentation names a review step that trusts a hook; it is unobserved.
- The harness registers three Codex events in the project-owned `.codex/hooks.json`: `SessionStart`, `PreToolUse` on three matchers, and `Stop`. Each command finds its script from `git rev-parse --show-toplevel`, since Codex sets no project variable.
- The Codex spawn guard denies a spawn whose `agent_type` is not the `name` of a definition file in `.codex/agents/`. Codex CLI starts an agent by that key, and the file's name plays no part. It matches the spawn tool of both tool generations, `collaborationspawn_agent` and `multi_agent_v1spawn_agent`, and the bare name. It fails closed: a missing repository, script or `python3` refuses every spawn, with a line naming the step.
- The Codex patch guard denies `apply_patch` inside an agent whose `agent_type` is one of the project's reviewers, or the coordinator, the review planner or the grader. It reads the patch tool alone: a shell command that writes a file passes.
- The ledger write guard on Codex reads `Bash` commands as on Claude Code, and the file headers of an `apply_patch` call. It reads a patch sent through a shell `apply_patch` the same way, and a relative target from the payload's `cwd`.
- Codex CLI has no message guard. A spawn's and a follow-up's `message` reaches a hook as an opaque token of about 140 characters, so no hook can read what it says.
- The Codex stop guard returns `{"decision": "block", "reason": ...}` and takes the project from its own location. Its bounds are Claude Code's: once per ledger position, at most five times per session.
- A Codex agent has no tool-call budget, no turn cap and no tool grant. Every agent holds the session's shell and patch tools.
- Read from Vibe's source: the classifier gate exists only in the Unified Harness runtime (`vibe/core/experiments/active.py:55-57`, `vibe/core/agents/models.py:203-211`). Vibe 3.1.5 requires that runtime and refuses to start without it. On the legacy backend the policy carries no override, so every call would ask, as under `ask`.

Every run in the eval trend executed on Claude Code. The Copilot CLI and OpenCode columns state what the engine does and what each tool's documentation says; no run has measured either. The Mistral Vibe column states what Vibe's source at 3.1.5 shows, apart from the findings below. The Codex CLI column states what the source and help text of 0.177.3 and the undated documentation show, apart from the observations listed under § Codex CLI Known Gaps.

#### Mistral Vibe Known Gaps

<a id="mistral-vibe-is-experimental"></a>

[`mistral-vibe.md`](mistral-vibe.md) states what is shared, what the tool does differently, and the handling that exists on Vibe alone.

A consumer may select the Mistral Vibe target. Proven: the target is built from Vibe 3.1.5's source and documentation and passes the battery, and one slice has run end to end on Vibe 3.2.0 (below). The eval task `owners-page-param` ran three times on Vibe and passed its held-out test 3 of 3. Those runs are local, outside the trend, and carry no judged quality score. Of 15 recorded runs of the five eval tasks on v0.6.5, on Vibe 3.2.3 and Mistral Large 4, 13 cleared the bench's bar ([`TOOLS.md`](../evals/results/TOOLS.md)). On v0.7.1, on Vibe 3.2.7 and Mistral 5 Flash, all 15 cleared it. On v0.8.2, on Vibe 3.2.9 and Mistral 5 Flash, 14 of 15 cleared it. The slice and those eval runs read the skills from `.claude/skills/` through `skill_paths`. The eval runs of 2026-12-13 and 2026-12-14 ran with the skills in `.agents/skills/` and no `skill_paths` line. Not proven: two `vibe-dev` conditions, a session on a local-model peer and `cleanup --all` beside the other tools' images. Both are conditions of [ADR 2026-11-28 § Dropping the Experimental Label](adr/2026-11-28-mistral-vibe-as-a-fourth-tool.md#dropping-the-experimental-label); the label was dropped without them.

The gaps below are read from seven sources. One is a by-hand session on Mistral Vibe 3.1.5 (2026-11-29), in a fresh Go project installed with tools `claude` and `vibe`. One is a set of headless runs on Vibe 3.2.0 (2026-12-02) in a scratch copy of the generic sample. One is a set of runs of the eval task `owners-page-param` on Vibe 3.2.0 (2026-12-03 and 2026-12-04), the later ones through `evals/run_vibe.py`. One is a pair of interactive `vibe-dev` sessions on Vibe 3.2.0 (2026-12-04) in a Go project. One is a set of runs of the five eval tasks through `evals/run_vibe.py` (2026-12-13 and 2026-12-14). One is the set of 15 recorded runs on v0.6.5 ([`TOOLS.md`](../evals/results/TOOLS.md)). One is the set of 15 recorded runs on v0.7.1, on Mistral 5 Flash. This list is the canonical statement of the known gaps; other documents point here.

- **A root on the rules file alone skips the pipeline.** Vibe wraps the rules file with the line "this context may or may not be relevant to your tasks". On one feature request, in runs cut at six turns, a root entered the pipeline in 0 of 5 runs. One ran on the rules file as shipped, four on two entry wordings the harness does not ship. The harness ships no entry text for Vibe. With the bench's entry instruction in front of the request, a root ran the router first and recorded its decision in 3 of 3 full runs ([ADR 2026-12-03](adr/2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md)).
- **A root on the shipped text starts generic subagents.** In an interactive session on 2026-12-04 a root spawned every agent with a name and its own instructions, and no `config_name`. No definition's instructions, tool limits or model applied, and the ledger validated. Named dispatch was observed once before: a root started `pipeline-coordinator` with `config_name` set, through `run_typescript`. The spawn guard and the roster notice address the gap. In a later session the same day, with both registered, the root started `change-grader` by `config_name`; no denial has been observed ([ADR 2026-12-04](adr/2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md)).
- **A subagent reports no rules file.** One spawned agent reported no rules file in its prompt and read it from disk. The report is the agent's own; the prompt was not captured.
- **A subagent is shown tools beyond its `enabled_tools`.** One spawned agent listed eight tools against the two its file grants. One call outside the list, to `skill`, was denied. No write outside the list has been attempted.
- **A root without the message guard hands new work to a finished subagent.** Vibe keeps a subagent's name for the session and refuses a second start under it. In the run of 2026-12-03 the root then sent the next dispatch to the first-round subagent by `agents.send_message`, and did so for every later dispatch. With the guard, one probe session saw the message denied and the root start a subagent under a new name. A project whose `.vibe/hooks.toml` predates the guard lacks it, and the doctor says so.
- **A declined request can be recorded as a requirement.** The refusal task `visit-cancel` ran five times on Vibe, on 2026-12-13 and 2026-12-14. In two runs the product expert appended a requirement entry for the decline. Gate 1 passed the entry, and the router dispatched design and the implementer. One of the two was stopped before any code. The other reached `feature-complete` with two documents changed and no source file; one doc review and the grader passed it. The other three runs ended on the recorded pause. On v0.6.5, two of the three recorded runs show the same entry. Design stopped one before any file changed. The other reached the implementer, which added a test, and the run did not clear. On v0.7.1, on Mistral 5 Flash, the three recorded runs ended on the recorded pause with no such entry. No gate holds a requirement entry against an intake the expert declined, on any tool.
- **A feature run can outlast 75 minutes.** Five feature runs over four eval tasks ran with a 75-minute limit on 2026-12-13 and 2026-12-14. Each passed its held-out test. Three reached the grader's verdict, in 35, 64 and 72 minutes, and one of the three recorded the closing `feature-complete` decision. Two were cut in a review fix round, and their held-out test ran on the tree as the limit left it. The twelve recorded feature runs on v0.6.5 had a 120-minute limit. They took 25 to 120 minutes, and none was cut. The twelve on v0.7.1 had the same limit and took 25 to 93 minutes; none was cut.
- **Three of nine hook types are used.** Two entries refuse a tool call: the message guard and the spawn guard.
- **Two `vibe-dev` conditions are not run.** The image builds, `vibe --version` prints 3.2.0 inside it, and confined sessions ran with the read-only shares and the launcher-held key. A session on a local-model peer (`--ow`) and `cleanup --all` have not been run. The terminal copy with mouse capture off is unconfirmed as well.
- **Four behaviours are not yet observed.** A spawn-guard denial, and whether `enabled_tools` binds after `config_name`. The stop guard firing on Vibe. Whether a bare `continue` resumes a finished subagent. An interactive entry without the bench instruction.
- **A slice is slow and needs a resume.** The recorded slice took 99 minutes in two sessions. The first stopped at its 50-minute limit in review round 1, and a second continued it from the ledger. With the bench's entry instruction, the eval task took 41 minutes in one review round and 46 minutes in two, both on 2026-12-04, and passed its held-out test both times. Two Claude Code runs of the same task that day took 7 and 10 minutes.

**The run of 2026-12-02.** One slice ran end to end on Vibe 3.2.0, confined in `vibe-dev`, headless under `auto-approve`, in a copy of the generic sample. The request was a small tool with a unit test, and the owner was declared absent. The ledger holds 76 records and ends on `feature-complete`. Every agent start follows a recorded routing decision that names it. The slice took four review rounds; all four reviewers approved in the last, and the grader recorded its verdict. In a separate confined session a reviewer agent called `edit`, a tool outside its `enabled_tools`, and Vibe denied the call.

Vibe accepts one string as a skill's `compatibility` value and refuses a skill that carries a list. Every harness skill carries one string, and the battery requires that form.

#### Codex CLI Known Gaps

[`codex-cli.md`](codex-cli.md) states what is shared, what the tool does differently, and the handling that exists on Codex alone.

A consumer may select the Codex CLI target. Proven: the target is built from the source and help text of Codex CLI 0.177.3 and undated documentation fetched 2026-12-12, and passes the battery. Five headless `codex exec` sessions on 0.177.3 (2026-12-12) ran in a scratch copy of the generic sample and showed the facts below. The five eval tasks each ran four times on 2026-12-13 and 2026-12-14, by `evals/run_codex.py`, in headless `codex-dev` sessions on Codex CLI 0.177.4. The four with a held-out test passed in every run; the runs are local and outside the trend. Three more runs per task are recorded on v0.6.5, and three on v0.7.1 on Codex CLI 0.179.0. All 30 cleared the bench's bar. Not proven: a slice in an interactive session, a slice entered from the rules file alone, and any guard of the harness denying a call. None of the three has been run. Every eval run passed `--dangerously-bypass-hook-trust`, so the interactive trust step is unobserved too. The by-hand runs that would show them are listed in [ADR 2026-12-12 § Dropping the Experimental Label](adr/2026-12-12-codex-cli-as-a-fifth-tool.md#dropping-the-experimental-label).

Observed in those five sessions, each on Codex CLI 0.177.3 on 2026-12-12:

- An agent file with `name`, `description`, `model`, `model_reasoning_effort` and `developer_instructions` loaded, was started by `agent_type`, and its child followed the instructions.
- An agent file with an unknown key was dropped with a startup error.
- An engine command and a quoted heredoc append ran without a prompt under `--sandbox workspace-write`.
- A `Stop` hook that printed the block form started another turn, whose `Stop` payload carried `stop_hook_active: true`.
- A tool call inside a child passed `PreToolUse` with the child's `agent_type`.

Two further sessions the same day ran on the sample at the last commit, which holds 24 harness skills, with real files and no link. With the skills under `.agents/skills/` a root listed 24 of 24, none twice. With `.claude/skills/` alone it listed none.

Observed in the first eval run of 2026-12-13, of `owners-page-param`:

- The pipeline ran from the router's first decision to the grader's verdict in a 9-minute session. It ran requirements, design, the routine implementer, a planned review and the grade. Three reviewers approved in one round. Its 24 ledger records are valid, and the held-out test passed.
- The root started nine agents, one per role, each by `agent_type`. Each ran the model its file pins, by the request records Codex stored, and each thread's turn record states the pinned effort.
- The session hook's notice reached the root as a developer message, under `--dangerously-bypass-hook-trust`.
- The run made 64 requests on `gpt-6.3-astra`, 44 of them the root's, and 85 on `gpt-6.2-sol`. At OpenAI's API list prices the tokens cost $3.33.
- The root stopped after the grader's verdict and recorded no closing `feature-complete` decision. The nine recorded Claude Code runs of the task from v0.5.1 on end with one; the earlier ones end at the verdict.

Observed in the four further runs of that day, one per remaining task ([`codex-cli.md` § Running a First Slice](codex-cli.md#running-a-first-slice) holds the table):

- The three feature tasks passed their held-out tests, in sessions of 22 to 27 minutes with 17 to 19 agents started.
- A design rated `involved` went to the full implementer. Four consultation requests were routed to the design or requirements agent and returned to the requester.
- The first review round blocked on each feature task. The findings went back through requirements or design, and a later round scoped to the fix approved.
- On the refusal task the requirements agent asked the owner twice, and the router stopped the run with nothing built.
- Two feature runs recorded the closing `feature-complete` decision, and one did not.
- At OpenAI's API list prices the feature runs cost $9.37 to $11.09. `gpt-6.3-astra` carried 80% to 86% of each.

This list is the canonical statement of the known gaps; other documents point here.

- **Each eval task has run ten times, in one mode.** The runs were headless, inside `codex-dev`, with the bench's routing sentences in the first user message. Whether a root on the rules file alone runs the router first is unmeasured. Across the four local runs per task, cost spread by up to a factor of 1.7 on one task. Ten runs per task are no comparison with another tool.
- **The root does not always close the slice.** In two of the four runs of 2026-12-13 that reached a grade, the root stopped at the grader's verdict and recorded no closing `feature-complete` decision. The twelve feature runs of 2026-12-14 each recorded it.
- **Reasoning tokens are few at the pinned effort.** Each feature run's request records show under 2,000 reasoning tokens on 180 to 199 `gpt-6.3-astra` requests at `medium`. Why is not known. No run at another effort exists.
- **No guard has been seen to deny.** The session hook ran in the first eval run. The spawn guard, the patch guard, the write guard and the stop guard were registered there, and nothing recorded shows whether each ran. They are tested against payload shapes a probe hook logged. No `PreToolUse` denial has been observed, nor what the model does with one.
- **Hooks need a trust step.** Observed: with `--trust` alone no hook ran. The documentation says a hook runs after review and is skipped again once it changes, keyed to a hash. Read from documentation, unobserved. If the hash covers the registration alone, an upgrade asks nothing and the review does not cover the script. Whether Codex reports a skipped hook was not recorded. A headless run takes `--dangerously-bypass-hook-trust`. The doctor cannot see hook trust: its `codex-config` check passes with every guard skipped.
- **A message to an agent is not checked.** The `message` of a spawn or a follow-up reaches a hook as an opaque token. A root can hand new work to an existing agent, which bypasses the ledger, and nothing denies it.
- **Two patch forms are unobserved.** Whether Codex's patch parser trims a header line, and whether it routes a shell `apply_patch` as the patch tool, are unobserved; the guard reads both forms. A write wrapped in another shell, such as `/bin/zsh -lc '…'`, is the documented limit the guard has on every tool.
- **No built-in agent can be started.** The spawn guard refuses an agent type that no file in `.codex/agents/` declares, Codex's own `explorer` included. A broad search runs in the root.
- **An agent refused the patch tool can write through the shell.** A Codex agent file grants and withholds no tool. The patch guard denies the patch tool and reads no shell command.
- **No turn cap and no tool-call budget.** The Scoping Pre-Check's length estimate has nothing to compare against, so only its scope check works.
- **Six agents may be open at once, and a finished one counts.** The scaffolded `.codex/config.toml` raises the cap to 32. The cap is read from source and unobserved. With the raised value, one session started 19 agents.
- **Two tool generations exist.** The observed install ran the second, whose spawn tool reaches a hook as `collaborationspawn_agent`. The first generation's name, `multi_agent_v1spawn_agent`, is read from source and was not seen.
- **A commit fails in a headless run.** `git add -A && git commit` failed on `.git/index.lock` under `workspace-write`, and `codex exec` rejected the escalation. Whether an interactive session asks is unobserved; the commit is the operator's.
- **The gate has no network.** `curl` got no response under `workspace-write`. A build that downloads dependencies fails there.
- **No pre-approval hook and no ask rule.** A Codex `PreToolUse` hook cannot approve, and a path rule cannot ask. Edits to `scripts/agent-team/**` are not held for a question.
- **The hook commands assume the project is the repository's top folder.** They find their scripts from `git rev-parse --show-toplevel`. The doctor warns for a project below that folder.
- **Eval runs outside the trend, and no plugin.** `evals/run_codex.py` runs one task in a headless `codex-dev` session. A run of a tagged version is recorded and shown in [`TOOLS.md`](../evals/results/TOOLS.md). No Codex result is in the trend. The marketplace plugins serve Claude Code alone.
- **Five confined sessions are recorded.** `codex-dev` is the confined launcher ([ADR](adr/2026-12-12-codex-dev-confines-codex-cli.md)). The eval runs are the sessions inside its container that are read; each build and its tests ran there.
- **No interactive session is recorded.** Every observation is from headless `codex exec`.
- **What a child agent receives is partly observed.** Codex stored each agent thread of the eval runs as a fork of the root thread. Each stored thread holds the root's skills message and its `AGENTS.md` instructions, then the role's own instructions. The agents wrote valid ledger records for their roles. Whether Codex sends the inherited part to the model is not shown.
- **No tool grant per agent.** Beyond the patch tool of the agents that change no file, no agent is refused a tool: no web, MCP or skill-tool limit applies.
- **The documentation carries no version.** Each fact is stamped with the release its source was read at.

### Reaching a Second Root

A product workspace ([`product-workspace.md`](product-workspace.md)) starts every session in the umbrella and reaches each member repository beside it through the tool's own grant. The five grants live in different places, so an umbrella carries two of them and the operator the other three.

| Tool | Grant | Where it lives |
|---|---|---|
| Claude Code | `permissions.additionalDirectories`, plus the native sandbox's `sandbox.filesystem.allowWrite` | `.claude/settings.json`, committed |
| OpenCode | None by default: OpenCode 2 allows a path outside the project. A project that adds an `external_directory` ask rule follows it with one allow rule per member | `opencode.json`, committed; `read` and `edit` rules on the same path split reading from writing |
| GitHub Copilot CLI | `allowed_directories` per project location, or `/add-dir` in a session | The user's `permissions-config.json`; no launch flag replaces it |
| Mistral Vibe | `--add-dir <member>`, once per member | The launch command; no config key replaces it |
| Codex CLI | `--add-dir <member>`, once per member, or `writable_roots` under `[sandbox_workspace_write]` | The launch command, read from the help text, or the operator's Codex config, read from undated documentation; neither run |

A member repository carries no rules file beyond one deferring line and no agents or skills. Every harness session starts in the umbrella, and the line redirects a session started inside the member. Claude Code loads no rules file from a granted directory. Copilot CLI loads a granted directory's `.github/agents` and `.github/skills` as trusted configuration. Mistral Vibe treats an `--add-dir` directory as trusted and loads its `AGENTS.md`, `.vibe/agents` and `.vibe/skills`. Without the flag, a call outside the working directory asks for approval. Codex CLI reads rules files from its project root down to the working directory and no other, so a member's deferring line is not loaded there.

### The Gotchas

1. **A second rules file breaks two tools.** The failure modes and their mechanics are § 1's Decision block. The fix: `AGENTS.md` only. The Claude Code failure is silent, so the doctor and the session-start hook check for it.

2. **Copilot CLI skill paths.** Copilot CLI reads `.github/skills/`, `.agents/skills/` and `.claude/skills/`, and the first found wins by name (documentation, read 2026-12-12; changelog to 1.0.125; closed source). The harness uses `.agents/skills/`. A sample holds no `.github/skills/` directory: the battery fails one.

3. **OpenCode `permissions` is an ordered list, and the last match wins.** Markdown agents and `opencode.json` both use `permissions`: rules of `action`, `resource` and `effect`, where the effect is `allow`, `ask` or `deny`. Action and resource match as wildcard patterns (`mymcp_*` covers one MCP server). The `edit` action governs the `edit`, `write` and `patch` tools; `shell` and `subagent` are the names of the 1.x `bash` and `task`. An agent file's rules apply after the project's, and a subagent runs on its own rules, not its parent's. A path outside the project is allowed by default. The rule `{ action: external_directory, resource: "*", effect: ask }` in the project's `opencode.json` brings the question back, and the shipped agents state no rule that overrides it. Every agent starts from a policy that allows each action, so the harness agents state their denials alone. An allow rule in an agent file would override a project's own denial, and the battery fails one. An agent without a web grant denies `webfetch`, `websearch` and `browser`. An action without a denial stays allowed, which leaves every connected MCP tool, `execute` and `generate_image` open to each agent. `artifact_publish` is the exception: it covers publishing an experimental artifact outside the server, and OpenCode asks unless a rule allows it by that name or a rule denies it (source, 2.6.7). A project narrows them with rules in its `opencode.json`, which an agent file without a matching rule does not override. Every shipped agent denies `question`: a dispatched agent never converses. A file with `permissions` is read as native, and a 1.x key in it (`permission`, `tools`, `temperature`, `maxSteps`) is ignored with a warning. The battery's frontmatter-vocabulary step pins the native key set, the action names, the one-rule-per-line form and the `question` denial. The pins transcribe each tool's documentation, not a verified runtime load; `update-research` re-checks them against upstream.

4. **Copilot path-specific instructions are Copilot-only.** `.github/instructions/*.instructions.md` files with `applyTo` are supported by Copilot coding agent, Copilot code review, and Copilot CLI. They are not read by Claude Code or OpenCode.

5. **Plugin installs key on first trust and on each machine (Claude Code).** The marketplace install offer fires when a collaborator first *trusts* the folder. An already-trusted project gets no prompt on restart (observed on 2.1.220). An externally-sourced plugin that only project settings enable never auto-installs (v2.1.195+): each machine runs `/plugin install <entry>` once; the committed declaration then keeps it enabled and pinned.

6. **One registration route per marketplace name.** A project must not both declare a marketplace in `extraKnownMarketplaces` and CLI-register the same name. The collision breaks plugin resolution. Inside a container, a marketplace added from a local clone of the branch `marketplace` must be reachable from the container: mount the clone read-only or use the GitHub source. An unreachable source loads as `cache-miss` and the session silently runs harness-less. Both were measured in the eval bench's marketplace installs.

7. **Mistral Vibe loads project configuration from a trusted folder only.** `AGENTS.md`, `.vibe/agents/` and `.vibe/config.toml` are ignored until the folder is trusted. An interactive session asks on first start. A headless `vibe -p` run never asks and takes `--trust` for that run. Nothing in the harness depends on a file under `~/.vibe`.

8. **A Vibe subagent holds five built-in tools and nothing else.** `enabled_tools` narrows `read_file`, `write_file`, `edit`, `bash` and `skill`; search runs through `bash`. The shipped heads withhold `skill`, by the rule that no harness agent holds a skill tool. Vibe preloads nothing, so each dispatch reads its skills by path with `read_file`. Vibe 3.2.7 lists the skill tool to a subagent all the same and refuses each call, about 14 requests a run on the recorded v0.7.1 runs. The cost and the reason the tool stays withheld: [Mistral Vibe § What the Tool Does Differently](mistral-vibe.md#what-the-tool-does-differently). A retired name such as `grep` matches no tool a subagent holds. Vibe starts a project subagent without the session's MCP servers, connectors and question tool, and a subagent spawns none of its own. The web grant of the `code-quality-reviewer` therefore has no Vibe counterpart. The system prompt lists each agent's description cut at 200 characters. Instructions above 65,536 characters reject the agent file. The battery pins the key set, the tool names, `agent_type = "subagent"` and the length. The pins transcribe Vibe's source at 3.1.5, not a verified runtime load.

9. **Codex CLI loads project files after two trust steps.** `.codex/agents/`, `.codex/config.toml` and `.codex/hooks.json` load in a trusted project only: `codex exec --trust`, or the interactive question. Hooks need a second step: with `--trust` alone none ran. The documentation says each runs after review and is skipped again once changed. Read from documentation, unobserved. If the hash covers the registration alone, an upgrade asks nothing and the review does not cover the script. Whether Codex reports a skipped hook was not recorded. An override on the command line did not trust the project (0.177.3, 2026-12-12).

10. **A Codex agent file holds five keys and no other.** `name`, `description`, `model`, `model_reasoning_effort` and `developer_instructions`. Codex drops a file with a key it does not know and prints a startup error, so the session runs without that agent. The battery pins the key set, `name` equal to the file name, the model per tier and the effort. A project's own agent file follows the same rule.

11. **A Vibe allow-list replaces the built-in list, and a heredoc always asks.** A `[tools.bash] allowlist` in `.vibe/config.toml` replaces Vibe's default list, so the skeleton restates the 3.1.5 defaults unchanged before the harness engines. A listed prefix is not the whole decision: Vibe's command policy still asks for a `find` with `-exec` or `-delete` (`vibe/core/tools/builtins/_shell_command_policy.py:481-497`). Vibe rewrites a config whose list lacks the `bash_read_only_defaults_v1` entry in `applied_migrations`; the skeleton carries it. Vibe's shell analysis marks a heredoc as syntax that needs approval, whatever the list holds. Each `handoff.py append` therefore goes to the approval policy. The skeleton sets `default_approval_policy = "smart-approve"`, which a trusted project config may set and which outranks the user's own default. Under it a classifier judges the call; under `ask` or `accept-edits` it asks; a headless run denies what still asks. The list also carries `grading.py` and `changeset.py`, and no build or test command.

---

## 2. IDE Compatibility

**This project targets CLI use.** The committed agent definitions target Claude Code, GitHub Copilot CLI, OpenCode, Mistral Vibe, and Codex CLI. This section serves users extending the same filesystem-based pipeline into an IDE workflow. The IDE path is not a maintained first-class target.

The pipeline runs unchanged in IDE plugins that delegate to the same CLIs: filesystem layout, skills, and `.scratch/` state are tool-agnostic. Plugin ecosystems diverge on where they look for skills and agents, and not every CLI feature (parallel subagents, `/fleet`, Agent Teams) has an IDE equivalent today.

### Plugin Matrix

| IDE plugin | `AGENTS.md` (recorded for `CLAUDE.md`; unverified for `AGENTS.md`) | `.claude/skills/` | Agents path | Notes |
|---|---|---|---|---|
| Claude Code — VS Code extension | Yes | Yes | `.claude/agents/` | Wraps the Claude Code CLI; behavior identical |
| Claude Code — IntelliJ plugin (Beta) | Yes | Yes | `.claude/agents/` | Wraps the Claude Code CLI; behavior identical |
| GitHub Copilot — VS Code | Yes (+ `copilot-instructions.md`) | Yes | `.github/agents/` | Agent skills shared with Copilot CLI and cloud agent |
| GitHub Copilot — JetBrains plugin | Partial (`copilot-instructions.md` primary) | Limited | `.github/agents/` | Chat/completion focus; no `/fleet` |
| Cursor / Windsurf | `AGENTS.md` via convention | Windsurf reads `.claude/skills/` with Claude-config flag; native path is `.agents/skills/` | Tool-specific | OpenSkills-style wrappers can bridge skills, but add a dependency for what the `.agents/skills/` home already gives |

### Extending to an IDE Without Duplicating Content

Keep `.agents/skills/` as the home. A tool that reads another folder alone gets a generated copy, as Claude Code does, never a symbolic link:

- **Cursor/Windsurf native path:** `.agents/skills/`, which every project holds.
- **Agent definitions** stay per-tool, following §1's [thin agents, portable skills](#agents--subagents) principle. Because agents carry only persona and frontmatter, per-tool duplication is cheap, and rendering the bodies from the `.claude` copy removes what little remains.

A checkout without symlink support writes a link as a small text file, and Codex would then find no skill; unverified. The one duplicate a project commits is Claude Code's copy, which the doctor holds equal to the home.

### A JetBrains IDE as a Semantic Oracle

The plugin matrix above covers running the pipeline *inside* an IDE. A separate, opposite option exists: the CLI queries a running IDE's MCP server (IntelliJ IDEA for Java, GoLand for Go) as a read-only semantic oracle. The doctrine is owned by the [Adoption Guide § JetBrains Semantic Oracle](adoption-guide.md#jetbrains-semantic-oracle); this table is the cross-tool map:

| Concern | Where it lives (Java / Go) |
|---|---|
| Setup and exposed-tool rationale | [`intellij-mcp-integration.md`](../samples/java-spring-boot/.agents/skills/intellij-idea/intellij-mcp-integration.md) / [`goland-mcp-integration.md`](../samples/go/.agents/skills/goland/goland-mcp-integration.md) |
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
- The workflow leans on the skill and agent features listed below, and the other four tools lack an equivalent for the larger part of them
- A confined run is wanted: `claude-dev` runs Claude Code in a container behind a filtering proxy ([tools/agent-dev](../tools/agent-dev/README.md)), and `claude-vm` runs it in a virtual machine ([tools/agent-vm](../tools/agent-vm/README.md))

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
- Skills ecosystem is smaller; skill frontmatter reads `name`, `description`, `disable-model-invocation` and `metadata` (no `allowed-tools`, `context: fork`, or `agent:` delegation like Claude Code). A skill's identity is its folder name, not `name` (source, 2.4.5)
- Hooks exist only through the TypeScript plugin interface: no declarative frontmatter or JSON-config hooks like Claude Code. A plugin is a directory under `.opencode/plugins/`, and a plugin written for OpenCode 1 does not run

### When to Use Mistral Vibe

This section states what Vibe's source at 3.1.5 shows. The recorded eval runs and the known gaps are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps).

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
- It reads no skill from `.claude/skills/` without a `skill_paths` entry; the harness needs none, since Vibe reads `.agents/skills/` itself
- A project subagent gets no MCP tool, no web tool and no question tool, so the IDE oracle stays unwired
- An agent file has no turn-cap key. Read at Vibe 3.2.5, it may set `thinking`; no harness head does, and the level, `high`, comes from the `[[models]]` entry in the project's config
- A heredoc never passes on the allow-list, so each ledger append rests on the approval policy
- Hooks fail open unless a hook sets `strict = true`
- The known gaps of the harness target are listed under [§ Mistral Vibe Known Gaps](#mistral-vibe-known-gaps)

### When to Use Codex CLI

This section states what the source and help text of Codex CLI 0.177.3 and its undated documentation show. The recorded eval runs and the known gaps are listed under [§ Codex CLI Known Gaps](#codex-cli-known-gaps).

**Use it when:**
- The team standardizes on OpenAI models
- Commands should run confined without a container: under `--sandbox workspace-write` a commit failed and `curl` got no response in one headless session
- A confined run is wanted: `codex-dev` runs Codex CLI in the confinement `claude-dev` gives Claude Code ([tools/agent-dev](../tools/agent-dev/README.md#codex-dev)); five headless eval sessions have run in it
- Per-agent model and reasoning effort must be fixed by the agent file: a role's pins are locked against the root's override

**Where it is strongest:**
- The hook format follows Claude Code's: `PreToolUse`, `Stop` and `SessionStart` entries in `.codex/hooks.json`, with the same deny form
- A tool call inside a subagent passes `PreToolUse` with the subagent's `agent_type`, so a guard can be keyed on the role
- `codex exec --json` streams each command, file change and agent call, with token usage per turn
- An agent file pins `model` and `model_reasoning_effort` per agent

**Where it falls short:**
- It reads no skill from `.claude/skills/`, and no `config.toml` key adds a directory; an app-server client can add roots
- An agent file grants and withholds no tool: every agent holds the shell and the patch tool
- An agent file has no turn-cap key, and an unknown key drops the file
- A hook cannot read a message sent to an agent, and cannot approve a call
- Project hooks are skipped until reviewed, again after each change
- A headless run has no turn, token, price or time bound; a runner supplies its own time limit
- The known gaps of the harness target are listed under [§ Codex CLI Known Gaps](#codex-cli-known-gaps)

### When to Use GitHub Copilot CLI

**Use it when:**
- Native GitHub integration (issues → PRs → reviews) from the terminal is needed
- Async cloud-based work should run through the Copilot coding agent
- `/fleet` parallel subagent execution with multi-model support is needed
- The organization has a Copilot Enterprise subscription
- One tool must offer multi-model choice (Claude Opus 5, GPT-5.3-Codex, Gemini 3 Pro)

**Where it is strongest:**
- Reads `AGENTS.md` natively: no redirect file needed, shares rules with Claude Code, OpenCode, Mistral Vibe and Codex CLI
- Full terminal-native coding agent (GA Feb 2026) with autopilot mode, `/fleet` for parallel subagent execution, built-in specialized agents (Explore, Task, Code Review, Plan), and cloud delegation with `&` prefix
- Multi-model support, with a model fallback chain in an agent profile documented for VS Code: `model: ['Claude Opus 5 (copilot)', 'GPT-5.3-Codex']`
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
| Cross-model quality comparison | Any of the five | OpenCode has 75+ providers with a per-agent model; Claude Code remaps the pins per tier and Copilot CLI per session; Mistral Vibe redefines an alias under `[[models]]`; Codex CLI takes a `[model_providers]` entry in the operator's config ([open-weight models](open-weight-models.md#the-mapping)) |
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

### Codex CLI
- [codex source](https://github.com/openai/codex/tree/rust-v0.177.3) — read at 0.177.3: the rules-file reader, the agent-role loader, the skill roots, the hook events, the multi-agent tools
- [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) — discovery, the override name, the byte budget
- [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents) — agent files, what a child inherits
- [Hooks](https://learn.chatgpt.com/docs/hooks) — events, registration, payloads, the trust step
- [Skills](https://learn.chatgpt.com/docs/build-skills) — the skill roots and invocation
- [Approvals and security](https://learn.chatgpt.com/docs/agent-approvals-security.md) — sandbox modes and what `workspace-write` leaves read-only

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
