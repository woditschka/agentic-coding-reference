# Codex CLI Is a Fifth Tool, Shipped Experimental

**Status:** Accepted (the reviewer edit guard widened to three more agents, and the doctor's hook check to the mode, 2026-12-13; see note; the experimental label dropped by the 2026-12-19 amendment)

> Amendment 2026-12-13: the reviewer edit guard also refuses the coordinator, the review planner and the grader, the three agents without `Edit` on Claude Code. The list is harness-owned, `[agents] no_edit` in `scripts/agent-team/doctor-expectations.toml`, and the guard reads it there; a list in the guard script would be a second roster. The doctor checks the mode of each guard entry: an `apply_patch` entry without `patch` would deny every patch. It splits the hook command and never runs it, so a wrapper script or a mode held in a variable draws the warning. The guard still reads the patch tool alone and fails open. No recorded run shows it denying a call.

> Amendment 2026-12-19: the experimental label is dropped, by the owner's decision, and each surface that carried it states the evidence or links to it. The target is built from the source and help text of Codex CLI 0.177.3 and passes the battery. Fifteen recorded eval runs on v0.6.5 and fifteen on v0.7.1, three per task on five tasks, ran in headless `codex-dev` sessions on Codex CLI 0.177.4 and 0.179.0. All 30 cleared the bench's bar, and one judge scored the 24 feature and bugfix runs. All 30 ran with hook trust bypassed and with the bench's routing sentences in the first message. So they stand in for none of the by-hand conditions on the interactive trust step, the entry from the rules file alone, or a denial. This overrides § Dropping the Experimental Label: its by-hand runs, three entry attempts and one full slice in an interactive session, were not run. Not observed: the hooks running after the interactive trust step, the router run first in three of three entries from the rules file alone, a spawn without `agent_type` denied, a reviewer's `apply_patch` denied, a redirect onto the ledger denied. They stay listed as not proven in [`cross-tool-strategy.md` § Codex CLI Known Gaps](../cross-tool-strategy.md#codex-cli-known-gaps). `init` and `materialize` say, in place of the label, that the recorded runs were headless. Claude Code stays the main tool.

## Context

The harness targets four tools: Claude Code, Copilot CLI, OpenCode and Mistral Vibe. Every recorded eval run executed on Claude Code. Vibe has one recorded slice and three local eval runs ([2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md)).

Codex CLI 0.177.3 was read on 2026-12-12 from its source at tag `rust-v0.177.3`, its help text and its documentation. The documentation pages carry no version. Five headless `codex exec` sessions followed the same day, in a scratch copy of the generic sample. Where a session and the reading differ, the session is stated. These facts decide what a target can be:

- **The rules file is shared.** Codex reads `AGENTS.md` from the project root down to the working directory, within 32 KiB. `AGENTS.override.md` is read in its place. `CLAUDE.md` is not read.
- **Agents are TOML with a different body key.** One file per agent in `.codex/agents/`, the text under `developer_instructions`. A file with an unknown key is dropped with a startup error, observed with `toolCallBudget`.
- **An agent file grants no tool.** It sets instructions, model and effort. Every agent holds the session's shell and patch tools.
- **Skills are read from `.agents/skills`.** No config key adds `.claude/skills`. A root listed every skill of the sample from `.agents/skills`, observed.
- **Hooks follow Claude Code's shape.** `PreToolUse` denies and never approves. A `Stop` hook continued a session, observed. With `--trust` alone no project hook ran, and with `--dangerously-bypass-hook-trust` every hook ran, both observed. The review step the documentation names is unobserved.
- **A hook sees the role and not the message.** A tool call inside a child reaches `PreToolUse` with the child's `agent_type`. The `message` of a spawn or a follow-up arrives as an opaque token. Both observed.
- **The second tool generation is live.** The observed install named the spawn tool `collaborationspawn_agent`. The source marks the first generation, `multi_agent_v1`, as the default.
- **`workspace-write` lets a shell append run.** Under `--sandbox workspace-write`, `handoff.py --help` and a quoted heredoc append exited 0 in one headless session. A commit failed, and the network was off. All observed. The documentation names `workspace-write` the interactive default and read-only for `codex exec`; no interactive session has run.
- **Six agents may be open.** A finished agent counts until closed. The first tool generation nests one level deep; the source ignores `max_depth` on the second. Read from source, unobserved.

The Junie precedent stands: the [distribution-channels decision](2026-06-14-distribution-channels.md) retired a target nobody had run, since "unrun frontmatter invites misplaced trust".

## Options Considered

1. **Wait for a slice before building anything.** Rejected: the build is what a slice needs. The battery holds the 23 agent files and the two skeletons without a session.
2. **Build the target and ship it as supported.** Rejected: that is the Junie case.
3. **Build it, ship it as experimental, and state everywhere what is and is not proven.** Chosen, as for Vibe.
4. **The tree under `.codex/skills`.** Rejected: three other tools read `.agents/skills`, and none reads `.codex/skills`.
5. **A third mirror format.** Rejected: a Codex agent file differs from a Vibe one by its body key alone. The registry row names the key.
6. **Generated heads.** Rejected: a head is a reviewed per-tool decision, as the [maintainer-workflow decision](2026-07-02-tiered-maintainer-workflow.md) gave.
7. **One model for every agent.** Rejected: Codex locks a role's model and effort, so the routine implementer runs the second pin. No price was read.
8. **Sandbox or approval lines in the project config.** Rejected: a project value outranks the user's own, and the default already runs the engines.
9. **The message guard on Codex.** Rejected: a hook cannot read the message.
10. **State the reviewer's write access and build nothing.** Rejected once the sessions showed the role in the payload: a guard on the patch tool is buildable.
11. **A Codex plugin.** Rejected: a Codex plugin carries no agent roles, and the [marketplace decision](2026-12-06-the-marketplace-serves-claude-code-alone.md) keeps the plugins to Claude Code.

## Decision

**The Codex CLI target ships experimental.**

- **A consumer may select it.** `init` and `materialize` offer `codex` beside the other optional tools and say that it is experimental.
- **It is not a supported path until the label drops.** The target is built from the source and help text of Codex CLI 0.177.3 and undated documentation fetched 2026-12-12, and passes the battery.
- **No release waits for a slice on Codex.** That run is the condition in § Dropping the Experimental Label.
- **The known gaps have one list.** It is [`cross-tool-strategy.md` § Codex CLI Known Gaps](../cross-tool-strategy.md#codex-cli-known-gaps); every other surface points to it. [`codex-cli.md`](../codex-cli.md) is the tool page.

**Codex CLI is a registry tool, and its agent files are the TOML mirror with another body key.**

- **The row.** `codex`, agents in `.codex/agents/*.toml`, hook directory `.codex/hooks/`, not a plugin target, label "Codex CLI", compatibility name `openai-codex`.
- **The body key comes from the row.** `instructions` on Vibe, `developer_instructions` on Codex. The renderer and the battery's parity check read it there. No third format exists.
- **A head holds five keys and no other.** `name`, equal to the file name; `description`, from the Claude Code base; `model`; `model_reasoning_effort`; then the rendered `developer_instructions`. The battery pins the set.
- **Two pins and one effort.** `gpt-6.3-astra` where the base pins the higher tier, `gpt-6.2-sol` elsewhere, `medium` everywhere. The mapping is unmeasured.
- **No turn cap, no budget, no tool grant.** Codex has none of the three in an agent file. Stated, not worked around.

**Three project-owned pieces carry the rest.** `init` places each for a project whose tools include `codex`, and never overwrites one.

- **`.codex/config.toml`** sets `[agents] max_concurrent_threads_per_session = 32` and nothing about sandbox or approval.
- **`.codex/hooks.json`** registers five entries. Each command finds its script from `git rev-parse --show-toplevel`.
- **The skills** sit in `.agents/skills` as real files, where Codex reads them. That layout is its own decision, for all five tools ([ADR](2026-12-12-the-skills-tree-follows-the-tools.md)).

**The hooks.**

- **The stop guard** is the shared script. For a Codex payload it prints `{"decision": "block", "reason": ...}`. It finds the project from its own location. Its bounds are the ones Claude Code has: one nudge per ledger position, five per session.
- **The ledger write guard** is the shared script, on `Bash` and on `apply_patch`. For a patch it reads the file headers, also in a shell command that calls `apply_patch`.
- **The spawn guard** is Codex-only. It denies a spawn whose `agent_type` names no definition in `.codex/agents/`, and matches both tool generations and the bare tool name. It fails closed: a missing script or interpreter refuses the spawn and says so.
- **The roster notice** runs the same script on `SessionStart`.
- **The reviewer edit guard** is Codex-only. It denies `apply_patch` inside an agent whose `agent_type` is a reviewer, by the roster the doctor reads. It covers the patch tool alone, never a shell write, and fails open.
- **No message guard and no pre-approval hook.** The first cannot read its input. The second cannot approve.

**The doctor checks** the hook entries, the agent cap, an `AGENTS.override.md` and the rules-file size. On the marketplace channel the row says that no plugin serves Codex CLI.

**A local eval runner, and no marketplace support.** `evals/run_codex.py` runs one frozen eval task in a headless `codex-dev` session, outside the trend. `codex-dev` is the confined launcher, decided in [its own record](2026-12-12-codex-dev-confines-codex-cli.md).

### Further Choices

These choices were made while the target was built:

- the tool id `codex`, the label and the compatibility name;
- the two model pins and the `medium` effort;
- the cap of 32, and no sandbox or approval value in the project config;
- which hooks are registered, and that the reviewer edit guard is built;
- the experimental label and what counts as proven;
- no marketplace support.

The local eval runner is the owner's request of 2026-12-13.

Choices made while building, in the same standing:

- a Codex payload is told from the others by `hook_event_name` with `turn_id`;
- the stop guard takes the project from its own location;
- one Codex-only script serves the notice and both guards;
- the spawn guard's registration refuses the spawn when its script or the interpreter is missing; every other entry passes then;
- the stop guard keeps Claude Code's bounds and does not read `stop_hook_active`;
- the spawn guard checks that `agent_type` names a file in `.codex/agents/`, so the built-in `default`, `explorer` and `worker` are refused;
- Codex joins the bookstore umbrella's tools;
- the doctor also warns for a cap left at six and for a project below its repository's top folder.

## Consequences

**Positive**

- A fifth tool is one registry row, 23 heads, two skeletons, one Codex-only script, two branches in shared scripts and one doctor check. The renderer gains one row field, not a third format.
- Two Claude Code guards are registered on Codex from the same scripts. No recorded run shows either one acting there.
- Codex is the first mirror with an effort pin and with model pins the root cannot override.
- A reviewer's role reaches a hook, so a guard that refuses a reviewer the patch tool is registered on the first tool without tool grants. No recorded run shows it acting.

**Negative**

- Each eval task has run once on Codex, headless and with the bench's routing sentences in the first message. The session hook is the one harness hook seen to run. Every other claim rests on source at one version, on undated documentation, or on five probe sessions.
- A root can hand new work to an existing agent. Nothing reads the message.
- A reviewer can write through the shell. The diff and `handoff.py validate` are the controls.
- The documentation says Codex skips a changed hook until it is reviewed again, keyed to a hash. Read from documentation, unobserved. If the hash covers the registration alone, an upgrade asks nothing and the review does not cover the script. Whether Codex reports a skipped hook was not recorded.
- The doctor cannot see hook trust. Its `codex-config` check passes with every guard skipped.
- The guards match two tool generations by name. A third name passes the spawn guard's matcher unseen.
- Codex released several versions in the weeks around the reading. Nothing but `update-research` notices a changed fact.

## Dropping the Experimental Label

The label drops on by-hand runs on Codex CLI 0.177.3 or later, in a scratch copy of the generic sample: three entry attempts and one full slice. No release waits for them. They pass when:

- the eleven agent files load with no startup error;
- a skill loads from `.agents/skills`;
- the hooks run after the interactive trust step;
- in three of three attempts on the rules file alone, the root runs the router first;
- the root starts `pipeline-coordinator` by `agent_type`, and a spawn without it is denied;
- a reviewer's `apply_patch` is denied, and the reviewer still appends its record;
- a redirect onto the ledger is denied, and a ledger append runs without a prompt;
- the stop guard continues a session;
- more than six agents are started in one session;
- one slice runs end to end, each start named by a recorded decision and by a `SubagentStart` hook's log of `agent_type`.

**Recorded so far, 2026-12-12.** Five headless sessions on Codex CLI 0.177.3, in a scratch copy of the generic sample. They are not the run above, and the label stands. They showed nine things. Agent files load and are started by `agent_type`. An unknown key drops the file. The root lists the skills from `.agents/skills`. `handoff.py --help` and a heredoc append exit 0 under `--sandbox workspace-write`. A commit fails. No hook runs with `--trust` alone. A `Stop` hook continues a session. A child's tool call carries its role. A message is opaque to a hook.

They did not show the agent cap, a `PreToolUse` denial, the interactive trust step, or entry into the pipeline from the rules file. No interactive session ran.

**Recorded 2026-12-13.** Each of the five eval tasks ran once on Codex CLI 0.177.4, headless inside `codex-dev`, through `evals/run_codex.py`, outside the trend. The four with a held-out test passed, and the refusal task was refused. They are not the run above either: they ran on the eval fixture, and the bench's routing sentences opened the first user message. The label stands, and the pins stay as decided.

Of the conditions above, the runs met one: a session started more than six agents, 19 at most. They met part of two more. The root started each agent by `agent_type`; a denied spawn was not observed. Four pipelines ran from the router's first decision to the grader's verdict. Two of them recorded no closing `feature-complete` decision, and no `SubagentStart` log was kept. Entry from the rules file alone, an interactive session with its trust step, and any guard denying a call stay unobserved.

## Implementation

- `harness/registry.py`, `harness/render-agent-mirrors.py`, `harness/verify_harness/checks/sync.py` — the row, the body key, the head and layout checks.
- `harness/core/.codex/agents/`, `harness/stacks/*/.codex/agents/` — the 23 heads.
- `harness/core/.codex/hooks/codex_agent_guard.py` — the notice, the spawn guard and the reviewer edit guard.
- `harness/core/.claude/hooks/intake-stop-guard.py`, `handoff-log-guard.py` — the Codex branches.
- `harness/init/core/.codex/config.toml`, `hooks.json`, `harness/init.py` — the skeletons and their scaffold rule.
- `harness/core/scripts/agent-team/doctor.py`, `doctor-expectations.toml`, `grading/planner.py` — the `codex-config` check, the reviewer directory and the runtime prefix.
- `docs/cross-tool-strategy.md`, `docs/codex-cli.md` — the fifth column, the known gaps and the tool page.
- `evals/run_codex.py` — the local eval runner.
