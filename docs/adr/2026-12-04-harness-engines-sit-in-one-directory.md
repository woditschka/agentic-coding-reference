# Harness Engines Sit in One Directory

**Status:** Accepted

> Amendment 2026-12-28: the copy channel no longer reads the missing engine directory as the mark of a former install. It reads the former router `scripts/handoff.py` that names the ledger path. An install that stopped after its copy lists the former engines again, until the router is gone. A project file with a former engine's name is taken for an engine only beside that router, on both channels. A project's own `scripts/handoff.py` that names the ledger path keeps such files listed on every install. The marketplace setup still needs the engine directory to be missing as well, so its prune stands as recorded.

## Context

A project's `scripts/` directory held 14 entries after an install, and two of them were the project's. The harness delivered its engines, their packages, their suites and two data files there. The project owned `layout.toml` and `backlog.sh`, and `stack.sh` on the generic stack. Nothing in a name said which was which: `backlog.sh` was the project's and `backlog.py` the harness's, `layout.toml` the project's and `layout-defaults.toml` the harness's. A project's own build or deploy script landed in the same directory.

The mixing had three costs beyond the reading.

- **Materialize could not tell ownership by location.** It listed every file under `scripts/` it had not produced as an extra, and the skill classified each one, with the harness's git history as the fallback.
- **The review planner treated the directory as harness runtime.** A file beside a rostered engine counted as the harness's own, so a change to a project's own script widened the review roster.
- **The gitignore block named each engine file,** because a directory entry would have hidden the project's files.

The hook scripts sat apart, in `.claude/hooks/`. Two of the five are run by Mistral Vibe as well, from the same directory. The spawn guard of [ADR 2026-12-04](2026-12-04-a-vibe-root-starts-agents-from-their-definitions.md) is run by Vibe alone and had no home there. The doctor required every script in `.claude/hooks/` to be registered in Claude Code's settings.

Claude Code protects that directory by itself. An edit under `.claude/` meets its own prompt, and its sandbox denies a write to `.claude/hooks/` by any command a session runs. One of the five hooks approves shell commands, so a rewritten copy could approve every later one.

## Options Considered

1. **Keep `scripts/` mixed and mark ownership in a README.** Rejected: the tooling still cannot tell ownership by location, which is where the three costs come from.
2. **One harness-owned directory under `scripts/`, with every hook script below it by who runs it.** Rejected: it takes the hook scripts out of the directory Claude Code protects. A permission rule makes Claude Code ask before an edit, but a script a session runs could still overwrite a hook. The sandbox setting `sandbox.filesystem.denyWrite` might close that; it is untested, and a project could drop it from its settings.
3. **Move the engines, and leave the hooks Claude Code runs in `.claude/hooks/`.** Chosen. The cost is a second harness-owned place, and two scripts Vibe also runs filed under Claude Code's directory.
4. **Forwarding stubs at the former paths for one release.** Rejected: the stubs are the mixing this decision removes, and the harness has few installed projects.

## Decision

**Everything the harness owns under `scripts/` sits in `scripts/agent-team/`. Every file beside that directory is the project's. The hook scripts Claude Code runs stay in `.claude/hooks/`.**

```
scripts/
├── layout.toml, backlog.sh, stack.sh    project-owned
├── <the project's own scripts>
└── agent-team/                          harness-owned, replaced on upgrade
    ├── handoff.py, doctor.py, grading.py, changeset.py, backlog.py, accounting.py
    ├── handoff/, grading/, changeset/, tests/
    └── doctor-expectations.toml, layout-defaults.toml, gate.sh
.claude/hooks/                           harness-owned, protected by Claude Code
.vibe/hooks/                             harness-owned, the script Mistral Vibe alone runs
```

- **The name is the harness's public name.** `agent-team` is the plugin namespace a marketplace consumer already types.
- **The hooks Claude Code runs stay in `.claude/hooks/`.** These are the append form, the ledger write guard, the rules-file guard, the stop guard and the message guard. Vibe runs the last two from the same directory, as before. The protection is Claude Code's own and depends on no setting of the project.
- **The spawn guard sits in `.vibe/hooks/`.** Vibe alone runs it, and a project that did not choose Vibe receives no such directory. A tool's hook scripts sit in that tool's directory, beside its agents. No write protection by Vibe for its directory is known.
- **Claude Code asks before an edit of the engine directory.** The settings skeleton carries `Edit(/scripts/agent-team/**)` under `permissions.ask`, and `/materialize` adds the rule to a project that lacks it. A project's `deny` or `allow` of the same path stands for it. The rule asks and does not deny: a project may evolve its installed harness in place, as it does under `.claude/`. The rule binds the edit tools alone. A command a session runs writes the directory without a prompt, and Claude Code's protection of `.claude/` from a sandboxed command does not extend to it.
- **The project's layout stays where it is.** `scripts/layout.toml` is project-owned, and the engines read it from the directory above their own.
- **A plugin carries its hooks as before.** The scripts sit in `hooks/` under the plugin root, beside `hooks/hooks.json`. The engine payload a marketplace project installs holds no hook script.
- **The review planner follows the layout.** `.claude/hooks/` is harness runtime, as before. Under `scripts/` the harness owns the engine directory, every file in it, whatever the roster in the working tree says. The two project files the engines run, `stack.sh` and `backlog.sh`, stay trust surface. Any other project script is ordinary project code. A tree whose roster cannot be read keeps the broad reading: every path under `scripts/` counts.

**The break is clean, and materialize carries the migration.** No stub answers at a former path. Project-owned files name the former engine paths, and materialize rewrites exactly those names:

| File | What moves | Left unmoved, the consequence |
|---|---|---|
| `.vibe/config.toml` | the pre-approved engine commands | a prompt on every engine call |
| `.vibe/hooks.toml` | an engine command a project's own hook entry names | that hook fails on a missing file |
| `scripts/layout.toml`, generic stack | the `[gate] command` naming `gate.sh` | every gate run fails on a missing file |

A name moves only when its script is installed at the new place and the path stands at the project root. Nothing else in a file changes. The hook commands in `.claude/settings.json` and `.vibe/hooks.toml` need no rewrite: they name the paths they named before. A former path in the project's `AGENTS.md` or briefs is prose, and the materialize skill proposes each fix.

**A former engine is removed on one install only.** The former engine files are recorded in the retired-paths manifest. The install that creates the engine directory lists each one as retired, and the marketplace setup prunes the engines on that run, when the former router `scripts/handoff.py` is present and names the ledger path, as every released router does. A prune that fails on that run is not repeated: the setup prints the command that removes the files by hand. On every later install a file beside the engine directory is the project's, whatever its name.

Recorded ledgers and earlier decision records keep the paths they were written with.

## Consequences

**Positive**

- Ownership under `scripts/` reads from the path, for a person and for the tooling.
- Materialize reports as extras only what sits in the engine directory or is retired. A project's own script is never listed.
- A change to a project's own script no longer widens the review roster, where the roster is readable.
- The hook scripts keep the write protection they had: no install loses it on upgrade.

**Negative**

- Every engine command in every agent and skill body is longer: `python3 scripts/agent-team/handoff.py`.
- Beside each tool's agent directory the harness owns three places in a project: `scripts/agent-team/`, `.claude/hooks/` and `.vibe/hooks/`. A project's own hook in `.claude/hooks/` sits beside the harness's, and the doctor requires it to be registered too.
- Two scripts Vibe runs sit under Claude Code's directory. The path exists in every project, because the Claude Code surface is always installed.
- A project file beside the engine directory that carries a former engine's name on the install that creates the directory is taken for the engine. `gate.sh` on a stack that never shipped one is the likely case. On the marketplace channel this needs the former router beside it.
- An installed project must run materialize before its next session. Until then its agents and its Vibe allow-list name engine paths an upgrade has not placed yet.
- A session log, a recorded ledger or a transcript from before the change names paths that no longer exist.
- The contract nets read both layouts, so a baseline from before this decision still compares. The eval runner does the same, because the bench runs each tagged version in its own layout. The runner's branch stays for as long as an earlier version is run.

**Open**

- The ask rule was observed on Claude Code 2.1.337 on 2026-12-05: three edits under `scripts/agent-team/` each met a prompt offering yes and no only. Whether those sessions ran in accept-edits mode was not recorded, and the rule's behaviour in auto mode is not documented.
- A script a session runs can still overwrite an engine, a sandboxed command included. The stop guard in `.claude/hooks/` runs the router from the engine directory as a host process, so an overwritten router runs outside the sandbox at the next stop. That held before this decision, and the ask rule does not close it.
- The runtime roster still names each engine file. One directory entry would do; the roster is also the list the review planner reads, so the change is its own step. *Closed 2026-12-17: the roster and the ignore block name the folder, and an install replaces the lines an older release wrote for each file.*
- The release-upgrade suite upgrades a project from two tagged releases on the copy and manifest channels and holds the doctor green. Listing a former engine as retired is held by the materialize suite, and its prune by the marketplace acceptance suite. One installed project has been migrated by hand at the time of writing.

## Implementation

- `harness/core/scripts/agent-team/`, `harness/stacks/<stack>/scripts/agent-team/`: the engines, their suites, the stack defaults and the generic gate.
- `harness/core/.claude/hooks/`, `harness/core/.vibe/hooks/`: the five hook scripts Claude Code runs and the spawn guard, with their suites.
- `harness/registry.py`: `ENGINE_DIR`, `HOOK_DIRS`, the tool surfaces, the engine sliver and the marketplace exclusions.
- `harness/materialize.py`: the suite runner, the extras scan, and the engine path move in the two Vibe files and the gate command.
- `harness/package-marketplace.py`, `harness/marketplace/setup.sh`, `harness/marketplace/prune-retired.py`: the plugin tree, the installed payload and the pruned namespace.
- `harness/core/scripts/agent-team/doctor.py`: the runtime paths and the hook registration check.
- `harness/init/core/.claude/settings.json`, `harness/refresh-settings.py`: the ask rule and its ensure-present refresh.
- `harness/core/scripts/agent-team/grading/planner.py`: the ownership rule.
- `harness/retired-paths.txt`: the former engine paths.
- `harness/differential.py`, `harness/fuzz-grading.py`: the two-layout read of a baseline tree.
- `evals/run_eval.py`: the engine directory resolved per workspace.
- Every agent body, skill, skeleton and guide that names an engine path.
