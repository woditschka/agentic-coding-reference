# Mistral Vibe

Mistral Vibe is an additional target of the harness, beside Copilot CLI, OpenCode and Codex CLI. Claude Code is the main tool: the reference is maintained with it, the eval trend runs on it alone, and nothing in its target changes for Vibe. A project selects Vibe as one more entry in `[harness] tools`, and receives `.vibe/agents/` and `.vibe/hooks/` beside the surfaces it already has. Vibe's agents run on a Mistral model, `mistral-5-flash`, where Claude Code, Copilot CLI and OpenCode pin Anthropic models.

The pipeline is the same on Vibe: one rules file, one skills tree, the same agent bodies, engines and ledger. Two things differ. The tool has its own formats for agents, hooks and permissions. And a Vibe root session on Mistral Large 4 showed three behaviours that Claude Code did not, each answered by one measure registered for Vibe alone. The sections below state both, then the model pin, the measurements, and the procedure for a different model.

The evidence for the target is under [§ What Has Been Measured](#what-has-been-measured). [`cross-tool-strategy.md` § Mistral Vibe Known Gaps](cross-tool-strategy.md#mistral-vibe-known-gaps) owns the tool comparison, the version stamps and the list of known gaps; [`open-weight-models.md`](open-weight-models.md) owns the model mapping; [`tools/agent-dev/README.md`](../tools/agent-dev/README.md) owns `vibe-dev`, the confined launcher. Every observation here was made on Vibe 3.1.5 or 3.2.0 with Mistral Large 4 as the root model.

## What Is the Same

A project on Vibe shares these surfaces with every other tool:

| Surface | On Vibe |
|---|---|
| Rules file | `AGENTS.md`, read natively |
| Skills | the one `.agents/skills/` tree, same `SKILL.md` format |
| Agent bodies | byte-identical to the Claude Code base; the battery compares them |
| Engines | `scripts/agent-team/handoff.py`, `grading.py`, `changeset.py`, unchanged |
| Ledger | `.scratch/handoff.jsonl`, same schemas, same router, same append gates |
| Shared guards | the stop guard and the message guard are the scripts Claude Code runs |

Routing decisions are tool-neutral: the router reads the ledger, never the tool.

## What the Tool Does Differently

These are properties of Vibe, independent of the model. The Claude Code column is the reference and is unchanged by the Vibe target.

| Area | Claude Code | Mistral Vibe |
|---|---|---|
| Agent definition | Markdown with frontmatter in `.claude/agents/` | one TOML file per agent in `.vibe/agents/`; a hand-owned head, the body as `instructions` |
| Starting an agent | the agent name is the spawn argument | `agents.spawn` loads a definition only through `config_name`; `name` is a session label |
| Per-agent limits | `maxTurns`, `effort`, a tool-call budget, skill preload | none of the four |
| Subagent tools | the tools the frontmatter grants | five built-ins; the heads withhold `skill`, and skills are read by path |
| Skill discovery | `.claude/skills/`, a copy of `.agents/skills/` | `.vibe/skills/` and `.agents/skills/`, in a trusted folder; the harness skills sit in the second |
| Hooks | settings-registered, per event | `.vibe/hooks.toml`; a hook fails open unless marked `strict` |
| Command approval | permission rules and modes | a bash allow-list, which the skeleton restates with the three engines added |
| Project files | loaded | loaded from a trusted folder only; a headless run needs `--trust` |
| Distribution | copy, manifest, marketplace | copy and manifest; Vibe is no plugin target |

Vibe needs no `skill_paths` entry, and the skeleton carries none ([ADR](adr/2026-12-12-the-skills-tree-follows-the-tools.md)). An older project's entry naming `.claude/skills` is harmless while that copy exists: Vibe keys a skill by `name`, and the first found wins (source, 3.1.5 to 3.2.3). The doctor warns with the step to delete the entry. Four headless sessions on 3.2.1 listed the same 30 names in four layouts, none twice; one layout held `.agents/skills/` alone, without the entry. The count is the model's own listing.

The Vibe heads withhold the `skill` tool, as every harness agent does, and a subagent reads a skill by its project path. Vibe 3.2.7 lists the tool to a subagent all the same and refuses each call. An agent told to load a skill often calls it first: about 14 refused requests a run on the 15 recorded v0.7.1 runs, 1.5% of their elapsed time. A grant removes the refusals: one local `visit-cancel` session on 2026-12-20 showed 5 calls completed and none refused. The heads keep withholding it, because the tool resolves a name in Vibe's own order: `skill_paths` entries, then the project's trees, then the user's (source, 3.2.1). A same-named skill earlier in that order would replace the harness one, and a read by path cannot be replaced.

Two guards Claude Code runs have no Vibe counterpart: the ledger write guard and the rules-file notice. `handoff.py validate` in the quality gate is the control behind both.

## Handling That Exists on Vibe Alone

Three behaviours of the root session were observed on Vibe with Mistral Large 4 and not on Claude Code. Each has one measure and, where one is stated, a condition for its removal. The measures live in the project-owned `.vibe/hooks.toml` and in one Vibe-only script. No agent body, skill or rules-file chapter differs for Vibe.

### The Root Is Told to Start Agents From Their Definitions

- **Observation.** In an interactive session on 2026-12-04, every spawn omitted `config_name`. The subagents ran without their definitions: the implementer received 4,064 characters where its definition holds 13,005. The ledger still validated.
- **Measure.** A strict `pre_tool` hook on `agents_spawn` denies a spawn that carries no `config_name`; whether the name exists is left to Vibe. A `session_start` notice lists the roster and the spawn form. Both come from `.vibe/hooks/vibe_spawn_guard.py`.
- **On Claude Code.** No counterpart is needed: the agent name is the spawn argument.
- **Removal.** Three by-hand slices with neither entry registered, every agent started by `config_name`. The check reruns when the pinned model changes.
- **Record.** [ADR 2026-12-04](adr/2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md).

### A Message to a Subagent Carries No New Work

- **Observation.** In a by-hand run on 2026-12-03, the root sent each later dispatch to a finished subagent by `agents.send_message`. Work handed over that way bypasses the ledger.
- **Measure.** The message guard, registered as a strict `pre_tool` hook on `agents_send_message`, allows the literal `continue` and denies everything else.
- **On Claude Code.** The same script runs as a `PreToolUse` hook. The guard is shared; its registration is per tool.
- **Record.** [ADR 2026-12-03](adr/2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md).

### The Pipeline Entry Is Part of the First Message

- **Observation.** On the rules file alone, a Vibe root entered the pipeline in 0 of 5 runs cut at six turns. With an entry instruction in the first user message, `evals/run_vibe.py` recorded the router's decision first in 3 of 3 runs.
- **Measure.** The harness ships no entry text for Vibe. The eval runner places the bench's routing sentences in the first user message. An interactive entry without that instruction has not been measured.
- **On Claude Code.** The bench appends the same instruction to the system prompt. No tool has been measured without it.
- **Record.** [ADR 2026-12-03](adr/2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md).

One guard is registered on Vibe without a Vibe observation behind it: the stop guard, which holds a session while the router names a dispatch. Its origin is a Claude Code eval run. On Vibe it is built from the tool's source and has not fired in a run.

The doctor warns, and never fails, when a strict guard is missing from `.vibe/hooks.toml`. That file is project-owned, so the project decides.

## Models

Every Vibe agent head pins one alias, `mistral-5-flash`: all 23 heads in the harness source, 11 in an installed project. The battery fails any other alias. Mistral 5 Flash is a public preview. Vibe 3.2.5 does not build the alias in. The project's `.vibe/config.toml` defines it in a `[[models]]` entry that names the release `mistral-5-0-flash`, and the doctor warns when an agent file pins an alias with no entry. Two local runs of `owners-page-param` on it finished the pipeline and passed the held-out test, on Vibe 3.2.5 on 2026-12-18: one with thinking off, one at `high`. They are outside the trend and carry no judged score, and the other four tasks are not run on it. Every other observation and recorded run in this document is on Mistral Large 4. The three measures below are not rechecked on Mistral 5 Flash: [§ Trying Another Model](#trying-another-model) asks for three runs at one setting. There is no tier split on Vibe: the routine implementer runs the same model as the full one.

A different model is reached without editing a head. The alias is a name the session resolves, by one of three paths:

| Path | Where | State |
|---|---|---|
| Mistral's API | the default; `vibe-dev key` stores the one key | every run |
| Another provider under the same alias | a `[[providers]]` entry, and the `provider` and `name` of the project's `[[models]]` entry, which outranks the operator's | read from Vibe's source at 3.2.5, not run |
| A local or self-hosted peer | `vibe-dev --ow`; `[open-weight.models]` in `vibe-dev.toml` maps the alias to the tag the peer serves | built; a session on a local peer has not been run |

## What Has Been Measured

One eval task, `owners-page-param`, ran three times on each tool.

| | Claude Code | Mistral Vibe |
|---|---|---|
| Model | Opus 5.5 and Sonnet 5.5, by role | Mistral Large 4, every role |
| Held-out test passed | 3 of 3 | 3 of 3 |
| Router ran first | 3 of 3 | 3 of 3 |
| Wall time per run | 7 minutes | 41 to 59 minutes |
| Cost per run | 2.79 USD | 1.90 USD, estimated |

The Vibe runs reached the same pass rate through the same gates, at about two thirds of the cost and six to eight times the wall time. The comparison is one task, and the Vibe runs carry no judged quality score. They are local and stay out of the trend ([`evals/README.md`](../evals/README.md)).

The recorded runs cover all five tasks, three times each on every recorded version. They stand beside the Claude Code and Codex CLI runs in [`TOOLS.md`](../evals/results/TOOLS.md). The counts per version are in [`cross-tool-strategy.md` § Mistral Vibe Known Gaps](cross-tool-strategy.md#mistral-vibe-known-gaps).

What has not been run or observed is in the list of known gaps: [`cross-tool-strategy.md` § Mistral Vibe Known Gaps](cross-tool-strategy.md#mistral-vibe-known-gaps).

## Trying Another Model

The three measures answer observations on one model. A model change is the event that rechecks each of them in both directions: a measure may no longer be needed, or a new behaviour may need one. The steps stay inside the Vibe target and touch nothing Claude Code reads.

1. Map the alias to the model, by provider entry or through `vibe-dev --ow`.
2. Run `evals/run_vibe.py` on `owners-page-param` three times. It reports whether the router ran first and whether the held-out test passed.
3. Read each ledger with `scripts/agent-team/handoff.py view`. A validating ledger does not show how an agent was started; the session log does.
4. Record what was observed with the tool version, the model and the run count, as the sections above do.

A finding that holds across models belongs in the agent bodies or the rules file, which every tool shares. A finding on one model belongs in a guard or a notice of that tool, with its removal condition.
