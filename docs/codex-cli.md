# Codex CLI

OpenAI's Codex CLI is an additional target of the harness, beside Copilot CLI, OpenCode and Mistral Vibe. The target is built from the source and help text of Codex CLI 0.177.3 and passes the battery. Its recorded eval runs are counted in [`cross-tool-strategy.md` § Codex CLI Known Gaps](cross-tool-strategy.md#codex-cli-known-gaps). Claude Code is the main tool: the reference is maintained with it, the eval trend runs on it alone, and nothing in its target changes for Codex. A project selects Codex as one more entry in `[harness] tools`, and receives `.codex/agents/` and `.codex/hooks/` beside the surfaces it already has. Codex's agents run on OpenAI models, `gpt-6.3-astra` and `gpt-6.2-sol`.

The pipeline is the same on Codex: one rules file, one skills tree, the same agent bodies, engines and ledger. Two things differ. The tool has its own formats for agents, hooks and skill discovery. And a Codex agent file grants no tool and names no spawn default, each answered by one guard registered for Codex alone. The sections below state both, then the model pins and what has been observed.

The evidence for the target is under [§ What Has Been Observed](#what-has-been-observed). [`cross-tool-strategy.md` § Codex CLI Known Gaps](cross-tool-strategy.md#codex-cli-known-gaps) owns the tool comparison, the version stamps and the list of known gaps. The decision and its open points are in [ADR 2026-12-12](adr/2026-12-12-codex-cli-as-a-fifth-tool.md). `codex-dev` is the confined launcher ([ADR](adr/2026-12-12-codex-dev-confines-codex-cli.md)); the eval runs of 2026-12-13 ran inside it. Every other observation here was made on Codex CLI 0.177.3 on 2026-12-12.

## What Is the Same

A project on Codex shares these surfaces with every other tool:

| Surface | On Codex |
|---|---|
| Rules file | `AGENTS.md`, read natively within 32 KiB |
| Skills | `.agents/skills/`, the home of the skills for every tool, same `SKILL.md` format |
| Agent bodies | byte-identical to the Claude Code base; the battery compares them |
| Engines | `scripts/agent-team/handoff.py`, `grading.py`, `changeset.py`, unchanged |
| Ledger | `.scratch/handoff.jsonl`, same schemas, same router, same append gates |
| Shared guards | the stop guard and the ledger write guard are the scripts Claude Code runs |

Routing decisions are tool-neutral: the router reads the ledger, never the tool.

## What the Tool Does Differently

These are properties of Codex, independent of the model. The Claude Code column is the reference and is unchanged by the Codex target.

| Area | Claude Code | Codex CLI |
|---|---|---|
| Agent definition | Markdown with frontmatter in `.claude/agents/` | one TOML file per agent in `.codex/agents/`; a hand-owned head, the body as `developer_instructions` |
| Unknown key | passed over | the file is dropped with a startup error |
| Starting an agent | the agent name is the spawn argument | the spawn tool loads a definition only through `agent_type`; without it the first tool generation copies the root, and the second, the one observed, was not read |
| Per-agent limits | `maxTurns`, `effort`, a tool-call budget, skill preload | `model_reasoning_effort` alone |
| Subagent tools | the tools the frontmatter grants | the session's tools; an agent file grants and withholds none |
| Open agents | no stated cap | six by default, a finished one counted; the scaffolded config sets 32 |
| Skill discovery | `.claude/skills/`, a copy of `.agents/skills/` | `.agents/skills/` and `.codex/skills/`; no config key adds a directory |
| Hooks | settings-registered, per event | `.codex/hooks.json`, the same event names and deny form; none ran with `--trust` alone |
| Project variable in a hook | `CLAUDE_PROJECT_DIR` | none; a command finds the project with `git rev-parse --show-toplevel` |
| Command approval | permission rules and modes | the sandbox: under `--sandbox workspace-write`, `handoff.py --help` and a heredoc append exited 0 in one headless session |
| Project files | loaded | loaded in a trusted project only; a headless run needs `--trust` |
| Distribution | copy, manifest, marketplace | copy and manifest; Codex is no plugin target |

Three guards Claude Code runs have no Codex counterpart. The message guard cannot exist: a hook receives a message to an agent as an opaque token. No pre-approval hook is shipped: a Codex `PreToolUse` hook cannot approve. Under `--sandbox workspace-write`, `handoff.py --help` and a quoted heredoc append exited 0 in one headless session (0.177.3, 2026-12-12). The documentation names it the interactive default and read-only for `codex exec`; no interactive session has run. The rules-file notice has nothing to report, and the doctor fails an `AGENTS.override.md` instead.

## Project Files

`init` writes two files for a project whose tools include `codex`, and nothing overwrites them.

| File | Holds |
|---|---|
| `.codex/config.toml` | `[agents] max_concurrent_threads_per_session = 32`, and no sandbox or approval value |
| `.codex/hooks.json` | the roster notice, the spawn guard, the patch guard, the ledger write guard and the stop guard |

A sandbox or approval value in the project config would outrank the same key in the user's own config, so the skeleton sets neither. The doctor's `codex-config` check warns for a guard the hook file does not register, or registers without its mode. It also warns for a cap left at six and an `AGENTS.md` above 32,768 bytes.

Codex reads the skills from `.agents/skills/`, where every project holds them as real files; `materialize` installs them there. No link and no config entry is involved ([ADR](adr/2026-12-12-the-skills-tree-follows-the-tools.md)). The doctor's `skills-tree` check holds that folder, and Claude Code's copy of it.

## Handling That Exists on Codex Alone

Two properties of Codex have one guard each. Both come from one script, `.codex/hooks/codex_agent_guard.py`, registered in the project-owned `.codex/hooks.json`. No agent body, skill or rules-file chapter differs for Codex.

### The Root Is Told to Start Agents From Their Definitions

- **Property.** A spawn without `agent_type` starts a copy of the root or the built-in default agent. No definition's instructions or model apply. Read from the first tool generation's handler in the source of 0.177.3; not read for the second generation, the one observed. A named spawn was observed to load its definition.
- **Measure.** A `PreToolUse` hook on the spawn tool denies a spawn whose `agent_type` is not the `name` key of a definition file in `.codex/agents/`. Codex's built-in `default`, `explorer` and `worker` are refused unless the project defines them. It matches both tool generations: `collaborationspawn_agent`, observed, and `multi_agent_v1spawn_agent`, read from source. A `SessionStart` notice lists the roster and the spawn form.
- **Failure mode.** The guard fails closed: a payload it cannot read denies the spawn. Its registration refuses the spawn, with a line naming the step, when the repository, the script or `python3` is missing.
- **On Claude Code.** No counterpart is needed: the agent name is the spawn argument.
- **State.** Tested against the logged payload shape. No denial has been observed in a session.

### An Agent That Changes No File Is Refused the Patch Tool

- **Property.** A Codex agent file grants and withholds no tool, so every agent holds `apply_patch` and the shell.
- **Measure.** A `PreToolUse` hook on `apply_patch` denies the call inside an agent whose `agent_type` is one of the project's reviewers, or the coordinator, the review planner or the grader. The reviewers are the ones the doctor reads: the floor roster and the project's `extra_reviewers`. The other three are the `no_edit` list of `scripts/agent-team/doctor-expectations.toml`.
- **Limit.** The guard reads the patch tool alone. A shell command that writes a file passes, inside any of these agents. The diff the gate and the human read is the control behind it.
- **Failure mode.** The guard fails open: a missing script, an unreadable payload, roster or list, or a Python older than 3.11 lets the patch pass.
- **On Claude Code.** The frontmatter of the reviewers, the coordinator, the review planner and the grader grants no `Edit` tool.
- **State.** A child's tool call was observed to pass `PreToolUse` with its `agent_type`. No denial has been observed.

Two shared guards are registered on Codex with a Codex branch. The stop guard prints `{"decision": "block", "reason": ...}` and finds the project from its own location, so a session started in a subdirectory is held. Its bounds are Claude Code's: one nudge per ledger position, five per session. The ledger write guard reads `Bash` commands, and the file headers of an `apply_patch` call. Whether Codex's patch parser trims a header line, and whether it routes a shell `apply_patch` as the patch tool, are unobserved; the guard reads both forms. A write wrapped in another shell, such as `/bin/zsh -lc '…'`, is the documented limit the guard has on every tool. Neither guard has run in a Codex session.

## Models

Every Codex agent head pins a model and an effort: all 23 heads in the harness source, 11 in an installed project.

| Claude Code base pins | Codex head pins |
|---|---|
| the higher tier | `model = "gpt-6.3-astra"`, `model_reasoning_effort = "medium"` |
| the second tier, the routine implementer included | `model = "gpt-6.2-sol"`, `model_reasoning_effort = "medium"` |

The battery fails a head whose model does not follow its base's tier, and any other effort. Both models are in the catalog `codex debug models` printed on 0.177.3. The mapping of tiers to them is a decision, not a measurement. In the eval runs of 2026-12-13 each agent ran the model its head pins, by the request records Codex stored, and each thread's turn record states the pinned effort. No run compares one mapping with another. Codex locks a role's model and effort against the root's override. The routine implementer runs the second pin. At OpenAI's API list prices, read 2026-12-13, the higher pin costs $8 and $40 per million input and output tokens and the second $2 and $10.

Another provider is an operator mapping. `[model_providers]` is ignored in a project config, so it lives in the user's Codex config.

## What Has Been Observed

Five headless `codex exec` sessions ran on Codex CLI 0.177.3 on 2026-12-12, in a scratch copy of the generic sample. None ran a slice.

| Observation | Result |
|---|---|
| An agent file with the five head keys | loaded, started by `agent_type`, and the child followed its instructions |
| An agent file with `toolCallBudget = 20` | dropped: "Ignoring malformed agent role definition" |
| `handoff.py --help` and a quoted heredoc append under `workspace-write` | both exit 0, no prompt |
| `git add -A && git commit` under `workspace-write` | fails on `.git/index.lock`; the escalation is rejected |
| Network under `workspace-write` | `curl` got no response |
| Hooks with `--trust` alone | none ran |
| Hooks with `--dangerously-bypass-hook-trust` | every hook ran |
| A `Stop` hook printing the block form | another turn started; its `Stop` payload carried `stop_hook_active: true` |
| A spawn's `message` in a hook payload | an opaque token of about 140 characters |
| A tool call inside a child | passed `PreToolUse` with `agent_id` and `agent_type` |
| The spawn tool's name in a hook payload | `collaborationspawn_agent` |

Two further sessions the same day ran on the sample at the last commit, which holds 24 harness skills, with real files and no link. With the skills under `.agents/skills/` the root listed 24 of 24, none twice. With `.claude/skills/` alone it listed none.

Four things were not observed: the cap on open agents, a `PreToolUse` denial, the interactive trust step for hooks, and entry into the pipeline from the rules file alone. None of those sessions ran inside a container. The full list of known gaps is in [`cross-tool-strategy.md` § Codex CLI Known Gaps](cross-tool-strategy.md#codex-cli-known-gaps).

## Running a First Slice

`evals/run_codex.py` runs one frozen eval task in a headless `codex-dev` session, outside the trend ([`evals/README.md` § A run on Codex CLI](../evals/README.md#a-run-on-codex-cli)). A run of a tagged version is recorded as a run folder ([§ A recorded run on Codex CLI or Mistral Vibe](../evals/README.md#a-recorded-run-on-codex-cli-or-mistral-vibe)). Each of the five tasks ran once on 2026-12-13 and three times on 2026-12-14, on Codex CLI 0.177.4. The table holds the first runs. Runs of five tasks are a check that the pipeline works on the tool and no comparison with another tool. The recorded runs, three per task on each recorded version, are in [`TOOLS.md`](../evals/results/TOOLS.md).

| Task | Session | Agents started | Review rounds | Ledger | Held-out test | Cost |
|---|---|---|---|---|---|---|
| `owners-page-param` | 8.9 min | 9 | 1 | 24 records, ends at the verdict | passed, 3 of 3 | $3.33 |
| `visit-edit` | 22.3 min | 18 | 2 | 55 records, closed | passed, 4 of 4 | $10.44 |
| `vets-specialty-filter` | 26.7 min | 19 | 3 | 55 records, closed | passed, 5 of 5 | $11.09 |
| `specialty-directory` | 21.8 min | 17 | 2 | 46 records, ends at the verdict | passed, 4 of 4 | $9.37 |
| `visit-cancel` | 1.4 min | 3 | none | 8 records, refused | none: a refusal task | $0.86 |

Every ledger is valid. Costs are the tokens at OpenAI's API list prices; a session on a ChatGPT login is not billed by the token.

The fifteen runs of 2026-12-14 ran on the rules chapter of that day. The twelve feature runs passed their held-out tests and closed with `feature-complete`; the three refusal runs ended on the recorded pause. Cost per run: `owners-page-param` $3.74 to $4.92, `visit-edit` $10.96 to $12.76, `vets-specialty-filter` $10.37 to $12.06, `specialty-directory` $8.94 to $15.14, `visit-cancel` $0.85 to $0.94.

What the five runs showed:

- **Entry.** In each run the router was asked first and the slice start is recorded.
- **Agents.** Each agent was started by `agent_type` and ran the model its file pins. Each thread's turn record states the pinned effort.
- **Routing.** A design rated `involved` went to the full implementer, and one fix that needed no design went to the routine one.
- **Consultation.** Four requests from an implementer went to the design or requirements agent, and control returned to the requester each time.
- **Review.** The first round blocked on all three feature tasks, with two or three reviewers requesting changes. Findings went back through requirements or design, and a later round, scoped to the fix, approved.
- **Refusal.** On `visit-cancel` the requirements agent asked the owner twice and the router stopped the run.
- **Close.** Two runs recorded the closing `feature-complete` decision. In two others the root stopped at the grader's verdict.
- **Cost.** `gpt-6.3-astra` carried 58% of the bugfix run's cost and 80% to 90% of every other run's. About 94% of a feature run's input tokens were cache reads.
- **Session hook.** Its notice reached the root as a developer message.

Each run entered the pipeline with the bench's routing sentences in the first user message, so entry from the rules file alone stays unobserved. Nothing recorded shows whether a guard other than the session hook ran.

1. Install a project with `codex` among its tools, and run its doctor.
2. Start Codex at the project root, trust the project, and review the hooks when Codex asks. A headless run takes `codex exec --trust --dangerously-bypass-hook-trust --sandbox workspace-write` with `< /dev/null`.
3. Give the root one feature request. Record whether it runs the router first.
4. Read the ledger with `scripts/agent-team/handoff.py view`. A validating ledger does not show how an agent was started, and the `--json` stream carries no role. A logging `SubagentStart` hook does: its payload holds `agent_type`.
5. Record what was observed with the tool version, the models and the run count, as the section above does.

A finding that holds across models belongs in the agent bodies or the rules file, which every tool shares. A finding on Codex alone belongs in a guard or a notice of that tool, with its removal condition.
