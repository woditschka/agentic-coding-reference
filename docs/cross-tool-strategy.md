# Cross-Tool Strategy: Compatibility, IDE Paths, and Tool Choice

**Status:** Version-stamped snapshot — model names, GA dates, provider counts, and version pins reflect each tool's state as of mid-2026. `update-research` refreshes this document; the durable architecture lives in [`specialist-agent-workflow.md`](specialist-agent-workflow.md).
**Primary Tool:** Claude Code · **Secondary:** GitHub Copilot CLI, OpenCode

> **Scope note:** This guide describes cross-tool support for the sample projects (`samples/go/`, `samples/java-spring-boot/`, and `samples/generic/`). The root of this reference monorepo is itself maintained with Claude Code only. The multi-tool layout (`.github/agents/`, `.opencode/`) lives inside each sample, not at the root.

This document makes three decisions and carries the evidence behind them. They are one rules file (`AGENTS.md`, never a `CLAUDE.md` beside it), one skills tree (`.claude/skills/`), and thin per-tool agent definitions with rendered bodies. § 1 holds the matrices that justify the decisions and the gotchas that enforce them. § 2 covers the IDE paths; § 3 the tool-choice framework.

---

## 1. Cross-Tool Compatibility

### Rules Files

| Feature | Claude Code | GitHub Copilot CLI | OpenCode |
|---|---|---|---|
| **Primary rules file** | `AGENTS.md` (project root); a `CLAUDE.md` variant takes its place | `AGENTS.md`, `CLAUDE.md`, or `.github/copilot-instructions.md` | `AGENTS.md` (project root) |
| **Reads `AGENTS.md`?** | Yes, when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` sits in the working directory and no `CLAUDE.md` sits above it (v2.1.277+) | Yes (always-on, additive) | Yes (native, takes precedence) |
| **Reads `CLAUDE.md`?** | Yes (native, in place of `AGENTS.md`) | Yes (always-on, additive) | Yes (fallback if no `AGENTS.md`) |
| **Global rules** | `~/.claude/CLAUDE.md` | `COPILOT_CUSTOM_INSTRUCTIONS_DIRS` env var | `~/.config/opencode/AGENTS.md` |
| **Nested/directory rules** | `AGENTS.md` or `CLAUDE.md` in subdirs, loaded when a file there is read | `*.instructions.md` files in `.github/instructions/` (with `applyTo` frontmatter) | Glob patterns in `opencode.json` |

**Decision: Use `AGENTS.md` only. Do not create `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, or `copilot-instructions.md`.**

All three tools read `AGENTS.md` at the project root natively. OpenCode reads it as its primary rules file. Copilot CLI reads it as always-on instructions. Claude Code reads it when no `CLAUDE.md` variant exists in the working directory or above it ([ADR 2026-11-24](adr/2026-11-24-agents-md-as-the-rules-file.md)).

A second rules file breaks this. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in place of `AGENTS.md` and gives no error: the session starts without the project rules. Copilot CLI merges `CLAUDE.md` and `.github/copilot-instructions.md` with `AGENTS.md` additively, which duplicates or conflicts. OpenCode ignores `CLAUDE.md` once `AGENTS.md` exists. One file. Three tools. Zero duplication.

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

Three controls hold the Claude Code displacement in a consumer. The harness upgrade folds a legacy `CLAUDE.md` into `AGENTS.md`: `materialize` on the copy and manifest channels, the plugin's setup on the marketplace channel. The doctor's `rules-file-shadow` check fails on a displacing file in the project and warns on a `CLAUDE.md` above it. The `rules-file-guard` hook names a displacing file to every Claude Code session that starts in a harness consumer, a project carrying `scripts/layout.toml`; a plugin's hook is silent everywhere else. No control checks the Claude Code version or `.github/copilot-instructions.md`.

A setting can switch the reading off with no file involved. `"cc-plugin-agents-md@builtin": false` under `enabledPlugins` disables the built-in plugin (`agents-md@builtin` before v2.1.285; the guards read both ids, and the current one decides), and the session starts without the project rules (measured 2026-11-25 on 2.1.332). The doctor fails on that entry in the project's `.claude/settings.json` or `settings.local.json`, and the hook also reads the user-level `settings.json`. The first layer that names the plugin decides: local, then project, then user. Neither reads an organization's managed settings, so an adopting team checks those by hand. In each case a root `CLAUDE.md` holding `@AGENTS.md` loads the rules again, also measured.

**Path-specific instructions are the exception.** When different file types need different rules (e.g., stricter security rules for `src/auth/**`), use `.github/instructions/*.instructions.md` files with `applyTo` YAML frontmatter. These are Copilot-only, load only when matching files are active, and supplement `AGENTS.md` without duplicating it:

```markdown
---
applyTo: "src/auth/**"
---
All authentication code must use parameterized queries. Never concatenate user input into SQL strings.
```

### Skills

| Feature | Claude Code | GitHub Copilot CLI | OpenCode |
|---|---|---|---|
| **Skill format** | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter | `SKILL.md` + YAML frontmatter |
| **Project path** | `.claude/skills/*/SKILL.md` | `.claude/skills/*/SKILL.md`, `.github/skills/*/SKILL.md` | `.claude/skills/*/SKILL.md` (fallback), `.opencode/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md` |
| **Global path** | `~/.claude/skills/*/SKILL.md` | `~/.claude/skills/*/SKILL.md`, `~/.copilot/skills/*/SKILL.md` | `~/.claude/skills/*/SKILL.md` (fallback), `~/.config/opencode/skills/*/SKILL.md` |
| **Auto-invocation** | Yes (by description match) | Yes (by description match) | Yes (by description match) |
| **Slash command** | `/skill-name` | `/skill-name` | `/skill-name` |
| **Supporting files** | Scripts, templates, references in skill dir | Scripts, examples in skill dir | Scripts, templates in skill dir |

**Decision: Use `.claude/skills/` as the single canonical location.**

All three tools discover skills at `.claude/skills/*/SKILL.md`. OpenCode also checks `.opencode/skills/` and `.agents/skills/`, but `.claude/skills/` works everywhere. Do not duplicate. The Agent Skills open standard means the same `SKILL.md` file with the same YAML frontmatter is portable across all three tools.

### Agents / Subagents

| Feature | Claude Code | GitHub Copilot CLI | OpenCode |
|---|---|---|---|
| **Agent format** | `.md` with YAML frontmatter | `.agent.md` with YAML frontmatter | `.md` with YAML frontmatter or JSON in `opencode.json` |
| **Project path** | `.claude/agents/*.md` | `.github/agents/*.agent.md` | `.opencode/agents/*.md` |
| **Global path** | `~/.claude/agents/*.md` | `~/.copilot/agents/*.agent.md` | `~/.config/opencode/agents/*.md` |
| **Key frontmatter** | `name`, `description`, `tools`, `disallowedTools`, `model`, `effort`, `maxTurns`, `hooks`, `skills`, `isolation`, `background` | `name`, `description`, `tools`, `model` (supports fallback chains), `hooks`, `mcp-servers`, `handoffs` | `description`, `mode`, `model`, `temperature`, `permission`, `steps`, `hidden`, `top_p`, `color`, `prompt`, `disable` |
| **Subagent spawning** | Automatic (by description) or explicit | Automatic or explicit | Automatic or `@mention` |
| **Multi-agent coord** | Agent Teams (experimental) | `/fleet` (parallel subagents) | Not built-in |
| **Background delegation** | `background` frontmatter field | `&` prefix delegates to cloud agent | Not built-in |
| **Built-in subagents** | Explore, Plan, General-purpose, Bash | Explore, Task, Code Review, Plan | Build, Plan, General, Explore |

Besides each tool's own keys, the harness adds two of its own on shipped agent files: `toolCallBudget` (every surface) and `variant-of` (`.claude/agents` only). The latter is the render key marking a tier variant ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)). Both ride as unknown keys the tools tolerate; a table refresh from upstream docs never carries them.

**Decision: Thin agents, portable skills — define agents per-tool.**

Agent definitions are tool-specific. The YAML frontmatter fields differ. The tool permissions differ. The model selection syntax differs. Do not try to make one file work everywhere. Instead, keep the workflow intelligence in skills (portable) and keep agent definitions thin: persona, tool restrictions, and model choice. This is the **thin agents, portable skills** principle, and it makes per-tool duplication cheap: each agent file is hand-owned frontmatter plus a body rendered from the `.claude` copy.

The model pins, per tool, name the same release in each tool's syntax; the specialists' tier split is [ADR 2026-06-11](adr/2026-06-11-model-tiering.md):

| Pin | Claude Code | OpenCode | GitHub Copilot |
|---|---|---|---|
| Sonnet | `claude-sonnet-5-5` | `openrouter/anthropic/claude-sonnet-5.5` | `['Claude Sonnet 5.5 (copilot)', 'Claude Sonnet 5 (copilot)']` |
| Opus | `claude-opus-5-5` | `openrouter/anthropic/claude-opus-5.5` | `['Claude Opus 5.5 (copilot)', 'Claude Opus 5 (copilot)']` |

The Copilot pin is a two-entry fallback chain: Copilot silently substitutes its session default for an unavailable model, so the chain pins the fallback to the prior same-tier release. Running the pins on another provider is an operator-side mapping per tool with the pins untouched; [`open-weight-models.md`](open-weight-models.md#the-mapping) carries it, Copilot CLI's session-level own-provider variables included. Invocation differs per tool. Claude Code invokes skills with `/<skill>` and delegates via the Agent tool. OpenCode references `.claude/skills/<skill>/SKILL.md` and delegates with `@mention`. Copilot CLI uses `/fleet` for parallel review.

The tier ladder ([ADR 2026-09-01](adr/2026-06-11-model-tiering.md)) runs on every tool: the deterministic router names `feature-implementer-routine` for `routine`-rated initial implementations and all-autofix fix rounds, and all three tools dispatch what the router names. The variant pins the checklist tier's model, so the saving lands on every tool. The Claude Code copy also pins the tier's `effort`; the Copilot and OpenCode mirrors carry no effort control. Adherence is prompt-discipline like every dispatch. `handoff.py tier` re-derives the tier the ledger prescribes; which agent file a tool loaded is not recorded, so adherence shows in cost, never in the ledger.

### What Holds on Each Tool

The pipeline's guarantees sit in two places. The engine is `scripts/handoff.py` with its router, append gates and the doctor: any root that runs the commands gets it. The hooks are Claude Code's. A guarantee the harness depends on belongs in the engine; a hook may add convenience on top.

| Guarantee | Where it lives | Claude Code | Copilot CLI | OpenCode |
|---|---|---|---|---|
| Routing decision, gates, ceilings, currency of a review's inputs | router | Yes | Yes | Yes |
| The decision is recorded, and the `dispatch-start` of an agent it does not name is refused | `route --record`, append gate | Yes | Yes | Yes |
| A recorded halt stands until a `human-decision` names it; no other record and no override lifts it | router, `route-override`, append gate | Yes | Yes | Yes |
| An agent that started and appended nothing is recovered: an implementer continues and then re-triages, an expert or reviewer is retried once and then halted | router, from the ledger | Yes | Yes | Yes |
| A dispatch that returns no record three times halts | router, from the recorded decisions | Yes | Yes | Yes |
| A record that fails its schema is refused | `append` | Yes | Yes | Yes |
| A raw write to the ledger is denied | `PreToolUse` hook | Yes | No | No |
| The `handoff.py` commands need no approval prompt | `PreToolUse` hook | Yes | by the tool's own pre-approval | by the tool's own pre-approval |
| A session whose rules file was displaced is told | `SessionStart` hook | Yes | No | No |
| The root is held at the intake decision | `Stop` hook | Yes | No | No |
| A truncated agent resumes in place | agent teams, `continue` filter | Yes | No; a fresh dispatch | No; a fresh dispatch |
| A turn cap per agent | frontmatter | `maxTurns` | none | `steps` |
| An effort pin per agent | frontmatter | `effort` | none | none |

These statements bound the table.

- The engine rows hold only for a root that runs `route --record` and dispatches what it names. The rules chapter tells every tool to; nothing forces a root that does not.
- Without the write guard, `handoff.py validate` still catches a corrupting write. A well-formed rewrite or a deleted line goes unseen on Copilot CLI and OpenCode.
- The router assumes nothing about parallel dispatch. Fix owners run one at a time, and a reviewer roster dispatched one by one costs time, not correctness.
- The records carry a self-declared author. An agent with shell access can run `route-override` or append a `human-decision` as root would, and no tool prompts for either. The engine bounds what such a record does: an override never lifts a halt, an answer must name an unanswered one, and an order to grade counts only after the reviews reported. It cannot tell who ran the command.
- The halt, the named start and the silent-dispatch count read recorded decisions. A slice whose root never ran `route --record` has none of the three.
- The engine holds agents, not the human. A halt stops dispatches and leaves the conversation open, and it holds its own requirement only.

Every recorded eval run executed on Claude Code. The Copilot CLI and OpenCode columns state what the engine does and what each tool's documentation says; no run has measured either.

### Reaching a Second Root

A product workspace ([`product-workspace.md`](product-workspace.md)) starts every session in the umbrella and reaches each member repository beside it through the tool's own grant. The three grants live in different places, so an umbrella carries two of them and the operator the third.

| Tool | Grant | Where it lives |
|---|---|---|
| Claude Code | `permissions.additionalDirectories`, plus the native sandbox's `sandbox.filesystem.allowWrite` | `.claude/settings.json`, committed |
| OpenCode | `permission.external_directory` allow rules, one glob per member | `opencode.json`, committed; the rule has no read and write split |
| GitHub Copilot CLI | `allowed_directories` per project location, or `/add-dir` in a session | The user's `permissions-config.json`; no launch flag replaces it |

A member repository carries no rules file beyond one deferring line and no agents or skills. Every harness session starts in the umbrella, and the line redirects a session started inside the member. Claude Code loads no rules file from a granted directory. Copilot CLI loads a granted directory's `.github/agents` and `.github/skills` as trusted configuration.

### The Gotchas

1. **A second rules file breaks two tools.** The failure modes and their mechanics are § 1's Decision block. The fix: `AGENTS.md` only. The Claude Code failure is silent, so the doctor and the session-start hook check for it.

2. **Copilot CLI skills path duality.** Copilot CLI checks both `.github/skills/` and `.claude/skills/`. Use `.claude/skills/` for cross-tool portability; Copilot-specific skills (those using Copilot-only features) belong in `.github/skills/`.

3. **OpenCode `permission` is singular and pattern-matched.** Markdown agents and `opencode.json` both use `permission` with `allow`/`ask`/`deny` values; keys match as wildcard patterns against tool names (`mymcp_*` denies one MCP server). The `edit` key governs `write`, `edit`, and `apply_patch`. There is no separate `write` or `mcp` key. An unlisted key falls to the tool's defaults, so the harness agents state their denials explicitly. Every shipped agent denies `question`: a dispatched agent never converses, and a subagent does not inherit its parent session's denials. The boolean `tools` map, `maxSteps`, and the `mode` config option are deprecated. The battery's frontmatter-vocabulary step pins the exact key sets for the shipped agents and the `question` denial. The pins transcribe each tool's documentation, not a verified runtime load; `update-research` re-checks them against upstream.

4. **Copilot path-specific instructions are Copilot-only.** `.github/instructions/*.instructions.md` files with `applyTo` are supported by Copilot coding agent, Copilot code review, and Copilot CLI. They are not read by Claude Code or OpenCode.

5. **Plugin installs key on first trust and on each machine (Claude Code).** The marketplace install offer fires when a collaborator first *trusts* the folder. An already-trusted project gets no prompt on restart (observed on 2.1.220). An externally-sourced plugin that only project settings enable never auto-installs (v2.1.195+): each machine runs `/plugin install <entry>` once; the committed declaration then keeps it enabled and pinned.

6. **One registration route per marketplace name.** A project must not both declare a marketplace in `extraKnownMarketplaces` and CLI-register the same name. The collision breaks plugin resolution. Inside a container, a marketplace added from a local clone must be reachable from the container: mount the clone read-only or use the GitHub source. An unreachable source loads as `cache-miss` and the session silently runs harness-less. Both were measured in the eval bench's marketplace installs.

---

## 2. IDE Compatibility

**This project targets CLI use.** The committed agent definitions target Claude Code, GitHub Copilot CLI, and OpenCode. This section serves users extending the same filesystem-based pipeline into an IDE workflow. The IDE path is not a maintained first-class target.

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
- The workflow leans on the skill and agent features listed below, and the other two tools lack an equivalent for the larger part of them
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
- Agent definitions are more granular: `permission` (wildcard-matched per tool name), `temperature`, `steps`, `top_p`, `hidden`, `task` permission for controlling which subagents an agent can invoke, `color` for UI customization
- Skill permissions with pattern-based access control (`allow`/`deny`/`ask`) per agent
- GitHub agent for repository automation (`opencode github install`)
- ACP (Agent Client Protocol) support for integration with external tools

**Where it falls short:**
- No equivalent to Agent Teams: no built-in multi-session orchestration
- Community-driven, not backed by a model provider: new Claude Code features (skills frontmatter fields, Agent Teams, hooks surface) reach OpenCode only after a community reimplementation, if at all
- Skills ecosystem is smaller; skill frontmatter only recognizes `name`, `description`, `license`, `compatibility`, `metadata` (no `allowed-tools`, `context: fork`, or `agent:` delegation like Claude Code)
- Hooks exist only via JavaScript/TypeScript plugin system: no declarative frontmatter or JSON-config hooks like Claude Code; requires writing JS/TS code in `.opencode/plugins/`

### When to Use GitHub Copilot CLI

**Use it when:**
- Native GitHub integration (issues → PRs → reviews) from the terminal is needed
- Async cloud-based work should run through the Copilot coding agent
- `/fleet` parallel subagent execution with multi-model support is needed
- The organization has a Copilot Enterprise subscription
- One tool must offer multi-model choice (Claude Opus 5, GPT-5.3-Codex, Gemini 3 Pro)

**Where it is strongest:**
- Reads `AGENTS.md` natively: no redirect file needed, shares rules with Claude Code and OpenCode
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
| Cross-model quality comparison | Any of the three | OpenCode has 75+ providers with a per-agent model; Claude Code remaps the pins per tier and Copilot CLI per session ([open-weight models](open-weight-models.md#the-mapping)) |
| Enterprise-wide standards | Copilot CLI | Organization agents via `.github-private`, instruction inheritance, policy controls |
| Cloud-delegated background tasks | Copilot CLI | `&` prefix delegates to cloud agent, freeing terminal; `/resume` to check progress |

---

## 4. Sources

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
- [Rules documentation](https://opencode.ai/docs/rules/) — AGENTS.md format, CLAUDE.md fallback behavior, precedence rules
- [Agents documentation](https://opencode.ai/docs/agents/) — agent types, markdown/JSON formats, the permission model
- [Agent Skills](https://opencode.ai/docs/skills/) — skill discovery paths, frontmatter fields, Claude Code compatibility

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
