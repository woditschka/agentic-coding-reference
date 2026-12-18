# Mistral Vibe Is a Fourth Tool, Shipped Experimental

**Status:** Accepted (one key held for every project by [2026-12-02](2026-12-02-vibe-dev-holds-one-key-for-every-project.md); the message guard added and the gap list superseded by [2026-12-03](2026-12-03-vibe-gets-the-message-guard-and-no-entry-text.md); the pinned release replaced by the 3.x line by [2026-12-04](2026-12-04-vibe-dev-follows-the-vibe-major-line.md); mouse capture declared off by [2026-12-04](2026-12-04-vibe-dev-leaves-selection-to-the-terminal.md); the experimental label dropped by the 2026-12-05 amendment; the model pin moved to `mistral-5-flash` by the 2026-12-18 amendment)

> Amendment 2026-12-05: the experimental label is dropped, by the owner's decision, and each surface that carried it states the evidence instead. The target is built from Vibe 3.1.5's source and documentation and passes the battery. One pipeline has completed on Vibe, in a headless run outside the eval bench. One eval task, `owners-page-param`, ran three times on Vibe and passed its held-out test 3 of 3. Those runs are local, outside the trend, with no judged quality score. The known gaps, the two `vibe-dev` conditions not run among them, stay listed in [`cross-tool-strategy.md` § Mistral Vibe Known Gaps](../cross-tool-strategy.md#mistral-vibe-known-gaps). That heading replaces § Mistral Vibe Is Experimental, which the text below names. This overrides § Dropping the Experimental Label: two of its `vibe-dev` conditions, a local-model session and `cleanup --all`, were not run. Claude Code stays the main tool.

> Amendment 2026-12-18: every Vibe agent head pins `mistral-5-flash` in place of `mistral-large-4-0`, by the owner's decision. Mistral announced Mistral 5 Flash on 2026-12-17 as a public preview. Vibe 3.2.5 does not build the alias in. Two headless `vibe-dev` sessions, one per name, did not take `mistral-5-0-flash` or `mistral-5-flash` from the fetched model catalog: Vibe refused every agent file in both. So the project-owned `.vibe/config.toml` defines the alias in a `[[models]]` entry that names the release `mistral-5-0-flash`, and the doctor warns when an agent file pins an alias with no entry. The entry sets the thinking level `high`, the level the built-in alias ran at; without the key Vibe runs the model with thinking off. One model for every role stays. No benchmark reading backs the move, and every recorded Vibe run executed on Mistral Large 4. Two local runs of one eval task, `owners-page-param`, passed its held-out test on Mistral 5 Flash, one with thinking off and one at `high`; the other four tasks are not run. The move trades a measured model for a cheaper preview one on that evidence. The recheck that `docs/mistral-vibe.md` § Trying Another Model asks for, three runs at one setting, is open. Mistral lists it at $0.21 input, $0.025 cached input and $0.60 output per million tokens, against $0.70, $0.07 and $2.10 for Mistral Large 4.

## Context

The harness targeted three tools: Claude Code, Copilot CLI and OpenCode. Every recorded run executed on Claude Code. The [rules-file decision](2026-11-24-agents-md-as-the-rules-file.md) named Mistral Vibe as the next candidate, since it reads `AGENTS.md` and nothing else.

Vibe 3.1.5 was read from its source on 2026-11-28. Five facts decide what a target can be:

- **Agents are TOML.** One file per agent in `.vibe/agents/`, the text in an `instructions` key. The mirror renderer and the parity check assumed markdown with a frontmatter fence.
- **Skills are not read from `.claude/skills/`.** A project config key, `skill_paths`, adds a directory.
- **A project allow-list replaces Vibe's defaults.** Vibe's startup migration also rewrites a project config that lacks its default entries.
- **A heredoc always asks.** The shell tool asks for approval on a heredoc whatever the allow-list holds. Every ledger `append` is a heredoc.
- **A named subagent holds five tools.** Read, write, edit, shell and skill. It has no web tool, no MCP tool and no question tool, and cannot spawn.

A sixth fact is about the reference, not about Vibe. The [distribution-channels decision](2026-06-14-distribution-channels.md) retired the Junie CLI target because nobody had run it: "unrun frontmatter invites misplaced trust". No Mistral key was at hand on 2026-11-28. A first by-hand session followed on 2026-11-29, and no pipeline has completed on Vibe. The [confined-tools decision](2026-07-16-confined-agent-tools.md) gives each tool a container launcher. Vibe keeps one session store for all projects, where Claude Code keeps one per project.

## Options Considered

1. **Wait for a run before building anything.** Rejected: the build is what a run needs, and the battery proves most of it without a key.
2. **Build the target and ship it as supported.** Rejected: that is the Junie case.
3. **Build it and hold the release on a recorded run.** Rejected: the open run would hold the whole lockstep version, including fixes that do not concern Vibe.
4. **Build it, ship it as experimental, and state everywhere what is and is not proven.** Chosen. The label is what the Junie target lacked: a consumer who selects the target reads that no pipeline has completed on it.
5. **Markdown mirrors that Vibe loads through a prompt file, or generated TOML heads.** Rejected: `system_prompt_id` replaces Vibe's own prompt, and `instructions` is the key Vibe documents. A head is a reviewed per-tool decision, as the [maintainer-workflow decision](2026-07-02-tiered-maintainer-workflow.md) gave.
6. **A `.vibe/skills/` copy of the skills.** Rejected: skills live in one tree, and the layout gate forbids a second.
7. **Two Mistral tiers, or one model setting in the project config.** Rejected. Two tiers put the weaker model on the reviewers, where a miss is silent. A config setting reaches no consumer after its first install, and leaves the agent files the only ones of four tools that name no model.
8. **Ship only the engine entry on the allow-list, or leave Vibe's default approval policy alone.** Rejected: the list replaces the defaults, so every `cat` and `ls` would ask. The owner rejected the default policy: under `accept-edits` every ledger append asks, and under `ask` every call does. A flag on each start is forgotten.
9. **Share Vibe's session store, or the host's `config.toml` read-only, with the container.** Rejected: the store holds every project's sessions. Vibe saves `config.toml` at startup when a migration applies, and a failed save stops the session.
10. **Have the launcher trust the launch directory.** Rejected: a hostile repository's startup hook then reads the project's key with no prompt.

## Decision

**The Mistral Vibe target ships experimental.**

- **A consumer may select it.** `init` and `materialize` offer `vibe` beside the other optional tools and say that it is experimental.
- **It is not a supported path until the label drops.** The target is built from Vibe 3.1.5's source and documentation and passes the battery. No pipeline has completed on Vibe.
- **No release waits for a pipeline run on Vibe.** That run is the condition for dropping the label, stated in § Dropping the Experimental Label.
- **The known gaps have one list.** It is [`cross-tool-strategy.md` § Mistral Vibe Is Experimental](../cross-tool-strategy.md#mistral-vibe-is-experimental); every other surface points to it.

**Mistral Vibe is a registry tool, and its agent files are rendered TOML.**

- **The row.** `vibe`, agents in `.vibe/agents/*.toml`, not a plugin target, compatibility name `mistral-vibe`.
- **The mirror has a second format, chosen by the suffix.** A hand-owned head of top-level keys ends in `instructions = '''`; the renderer writes the body and the closing delimiter. It refuses a body that holds the delimiter and a head that opens a table first. It never creates a file.
- **The battery holds the body byte for byte** through `tomllib`, the description to the base, and the head to a vocabulary: `agent_type = "subagent"`, a non-empty `enabled_tools` of known names, and Vibe's 65,536-character limit.
- **One model, pinned in every agent file.** Each head pins `mistral-large-4-0`. Public coding-agent benchmarks of November 2026 place Mistral's strongest model at or near the harness's second Claude tier, so a weaker second tier has no place. The pin stays in the files, as on the other tools: an upgrade replaces them, where the project config is written once. The alias carries Vibe's built-in thinking level, `high`. The routine implementer stays a file on Vibe and runs the same model as the plain one, so the router and its decisions are tool-neutral. Three tools have run them; on Vibe the dispatch of a named agent is untried.
- **No turn cap, no effort pin and no `toolCallBudget` key.** Vibe has none of the first two and warns on an unknown key. No budget reaches a Vibe agent: the bodies point at a key the head cannot carry.
- **Each skill's `compatibility` value is one string.** Vibe accepts one string and refuses a skill that carries a list. The battery requires that form.
- **No head grants the `skill` tool,** as on the other mirrors. A Vibe agent reads its skills by path, and nothing is preloaded.

**Two project-owned files bridge skills, pre-approval and the stop guard.** `init` scaffolds both when the project's tools include `vibe`, and never overwrites either.

- **`.vibe/config.toml`** names `.claude/skills` in `skill_paths`, sets `default_approval_policy = "smart-approve"`, restates Vibe's default allow-list, and adds the three engine entry points: `handoff.py`, `grading.py` and `changeset.py`.
- **`.vibe/hooks.toml`** registers the [stop guard](2026-11-28-the-root-is-held-while-a-dispatch-is-owed.md) as a `post_agent` hook. Vibe 3.1.5 has nine hook types: `post_agent`, `pre_tool`, `post_tool`, `pre_agent`, `notification`, `session_start`, `session_end`, `pre_llm` and `post_llm`. `session_start` and `pre_agent` can add context, and `pre_tool` can refuse a tool call. The harness uses one, `post_agent`.
- **The doctor checks the two entries the harness depends on** and names the fix.
- **A session starts at the project root in a trusted folder.** Vibe resolves `skill_paths` against the working directory and loads no project file from an untrusted one.

**What does not hold on Vibe is stated, not worked around.**

- A raw ledger write is not denied; `handoff.py validate` is the backstop, as on Copilot CLI and OpenCode. No agent reaches the IDE oracle, and the code-quality reviewer has no web access.
- An `append` asks under Vibe's default policy. The project config therefore starts a session on `smart-approve`, where a classifier judges each call; an unattended run uses `auto-approve` inside `vibe-dev`. How the classifier judges the append is unobserved.
- No hook carries a guarantee. Vibe's hooks fail open, and the stop guard is a convenience.
- The target is stated as experimental. The cross-tool guide, the adoption guide, the README and the launcher's README say so, until the run below drops the label.

**The roster rule is unchanged, and the doctor reads an absent `tools` key as the surfaces on disk.** A tool stays optional and an upgrade adds none. No optional tool is pre-selected: `init` and `materialize` ask, and an omitted list means `claude` alone. The samples name all four. `materialize` writes a missing `tools` list after showing the line.

**`vibe-dev` is the third container launcher.**

- **Shared read-only:** the user's agents, prompts, skills, plugins, hooks, and `AGENTS.md`.
- **Shared read-write: nothing.** A session started inside resumes inside. This is the one difference from `claude-dev`.
- **Never shared:** the key file, the trust list, the host's `config.toml`, history, caches and logs. `~/.vibe` and `~/.agents` are protected from writable mounts. The key is entered once inside, per project, and the launcher forwards no host environment.
- **Vibe's own trust prompt stays.** It asks once per project and the answer persists in that project's private state. The launcher writes no trust file: a trusted project's hooks and MCP servers run at startup and can read the project's key.
- **The image pins the version the facts were read from,** 3.1.5. Vibe drops an unknown setting name without a word, and telemetry shares the inference host, so a renamed switch would have no backstop. Update checks and experiments are off by setting. Telemetry is off by setting alone: Vibe sends it to the inference host, so the allow-list cannot hold it back.

**The gate and the build are never reduced on a model's confidence.** A check matters more on a weaker model. The harness skips no part of the gate on a model's confidence or a path pattern. The approval policy is a different matter: it decides when the tool interrupts the human, and no pipeline check depends on it.

## Consequences

**Positive**

- A fourth tool is one registry row, 23 heads and two config skeletons. The renderer, the parity check and the roster gates took it without a second code path per check, and a mirror format no longer has to be markdown.
- A consumer with no `tools` key is checked on what it installed. A release is not held by a run on Vibe. The label carries the target's status until that run passes.

**Negative**

- No pipeline has completed on Vibe, and the samples carry an experimental surface. Apart from the first session's findings, each claim about Vibe rests on its source at one version.
- A tagged version ships a target with known gaps. A consumer who selects `vibe` meets them:
  - A Vibe root session writes code directly and enters the pipeline only when asked. The rules file reaches the session, wrapped by Vibe with the line "this context may or may not be relevant to your tasks".
  - Starting a named agent from a Vibe root (`agents.spawn` with `config_name`) is untried, and the shipped text does not name that tool.
  - Whether a Vibe subagent receives the rules file is untraced.
  - The harness uses one of Vibe's nine hook types. It registers none that adds context at session start or refuses a tool call.
  - `vibe-dev`: the launcher installs and prints its help. The image and a confined session have not been verified by a maintainer run beyond the owner's first session.
- Vibe released about twice a week in autumn 2026, and 3.0.0 removed tools the target would have named. The restated default allow-list in a consumer's `.vibe/config.toml` ages with every release and is never refreshed.
- Whether a regular Vibe session asks as rarely as Claude Code in auto mode rests on a classifier nobody has watched judge a ledger append. The project config sets `smart-approve`, which outranks a stricter policy in the user's own Vibe config.
- The allow-list entry for the handoff engine is a prefix. It also covers the path options (`--file`, `--schemas`, `--layout`) that the Claude Code hook leaves to a prompt.
- Reading an absent `tools` key as the surfaces on disk changes the doctor for every consumer, not for Vibe ones alone. An omitted tool list changed from every tool to `claude` alone.
- Vibe lists at most 30 agent types to the root and cuts each description at 200 characters. Eleven agents fit; the descriptions are longer than the cut.
- A `vibe-dev` session started inside cannot be resumed outside.
- No tier split exists on Vibe: the routine implementer saves nothing there, and every agent bills at the one model's rate. Under a local model a mapped alias keeps the built-in model's context window. A smaller model may overflow before compaction.

## Dropping the Experimental Label

The label drops on one by-hand run on Vibe 3.1.5 or later, in a scratch copy of the generic sample, with the owner's key. No release waits for this run. It passes when:

- a pipeline completes on Vibe;
- the eleven agent types load with no warning that names an agent file, and the alias resolves;
- Vibe leaves `.vibe/config.toml` unchanged and accepts it under `VIBE_STRICT_CONFIG=1`, and a skill loads from `.claude/skills` at the project root;
- `python3 scripts/handoff.py validate` runs without a prompt, and a headless heredoc `append` is denied under `accept-edits` and runs under `auto-approve`;
- the root spawns `pipeline-coordinator` by name and the child runs `route`, and a reviewer agent is refused a tool outside its `enabled_tools`;
- a session on the project's `smart-approve` default appends a record without a prompt, and one slice runs end to end under `auto-approve`, each start named by a recorded decision.

For `vibe-dev`: the image builds, `vibe --version` runs, a session starts with the read-only shares, a local-model session reaches its peer through the reverse listener, and `cleanup --all` leaves the other tools' images.

**Recorded so far, 2026-11-29.** A first by-hand session ran in a fresh Go project installed with tools `claude` and `vibe`. It is not the run above, and the label stands. It found:

1. The harness skills load. Vibe refuses a skill whose `compatibility` value is a list, which is why each skill carries one string and the battery requires that form.
2. With the skills loading, the root session wrote code directly and entered the pipeline only when asked. The rules file reaches the session, wrapped by Vibe with the line "this context may or may not be relevant to your tasks".
3. Starting a named agent from a Vibe root (`agents.spawn` with `config_name`) is untried, and the shipped text does not name that tool.
4. Whether a Vibe subagent receives the rules file is untraced.

No pipeline has completed on Vibe. `vibe-dev`: the launcher installs and prints its help; the image and a confined session have not been verified by a maintainer run beyond the owner's first session.

**Recorded 2026-12-02.** A run on Vibe 3.2.0 in a copy of the generic sample, confined in `vibe-dev`, with the owner's key from the launcher's store. The label stands: two `vibe-dev` conditions were not run.

| Condition | Result |
|---|---|
| A pipeline completes on Vibe | Passed: 76 records, ending on `feature-complete` |
| The agent types load with no warning, and the alias resolves | Passed |
| `.vibe/config.toml` unchanged and accepted under strict mode; a skill loads from `.claude/skills` | Passed, on the host |
| `validate` runs without a prompt; a headless heredoc `append` is denied under `accept-edits` and runs under `auto-approve` | Passed, on the host |
| The root spawns `pipeline-coordinator` by name and the child runs `route` | Passed, on the host |
| A reviewer agent is refused a tool outside its `enabled_tools` | Passed: `edit` denied "by approval policy", the file unchanged |
| A `smart-approve` session appends a record without a prompt | Passed, on the host, headless |
| One slice runs end to end under `auto-approve`, each start named by a recorded decision | Passed in two sessions: the first stopped at its 50-minute limit, and a second continued from the ledger. 99 minutes in all |
| `vibe-dev`: the image builds, `vibe --version` runs, a session starts with the read-only shares | Passed |
| `vibe-dev`: a local-model session reaches its peer | Not run |
| `vibe-dev`: `cleanup --all` leaves the other tools' images | Not run |

The findings of 2026-11-29 are answered in [`docs/cross-tool-strategy.md` § Mistral Vibe Known Gaps](../cross-tool-strategy.md#mistral-vibe-known-gaps), which holds the current list.

## Implementation

- `harness/registry.py`, `harness/render-agent-mirrors.py`, `harness/verify_harness/checks/sync.py` — the row, the TOML mirror format and its checks.
- `harness/core/.vibe/agents/`, `harness/stacks/*/.vibe/agents/` — the 23 heads.
- `harness/init/core/.vibe/config.toml`, `harness/init/core/.vibe/hooks.toml`, `harness/init.py` — the skeletons and their scaffold rule.
- `harness/core/scripts/doctor.py`, `doctor-expectations.toml` — the `vibe-config` check and the absent-key rule.
- `docs/cross-tool-strategy.md` — the fourth column, § What Holds on Each Tool and the known gaps under § Mistral Vibe Is Experimental.
- `harness/core/.claude/skills/*/SKILL.md`, `harness/verify_harness/checks/sync.py` — the one-string `compatibility` value and its check.
- `tools/agent-dev/` — the `VIBE` profile, `vibe-dev`, `vibe-dev.toml`, the image stage, the installer arm.
- `.claude/skills/install-vibe-dev/SKILL.md` — the install front-end.
