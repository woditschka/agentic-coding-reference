# AGENTS.md Is the Rules File

**Status:** Accepted

## Context

The harness shipped one rules file, `CLAUDE.md`, because every supported tool read it. Claude Code read nothing else. Copilot CLI read it as always-on instructions. OpenCode read it as a fallback when no `AGENTS.md` existed. An `AGENTS.md` beside it broke two tools, so the cross-tool rule forbade one.

Two facts now hold.

**A candidate tool reads `AGENTS.md` only.** Mistral's Vibe CLI 3.1.5 loads `AGENTS.md` from the user directory, the project chain, and subdirectories. Its documentation names no other file and no setting for the filename. The resilience-first doctrine declined generated `AGENTS.md` shims, with the trigger to revisit when a target tool does not read `CLAUDE.md`. Vibe is the first candidate that does not.

**Claude Code reads `AGENTS.md` natively.** From v2.1.277 a built-in plugin loads `AGENTS.md` as the project instructions when no `CLAUDE.md` variant exists. Headless probes on 2.1.331 measured the behavior from the debug log's list of loaded files:

| Case | Result |
|---|---|
| `AGENTS.md` in the working directory, no `CLAUDE.md` variant | Loaded |
| `AGENTS.md` in a parent directory and in the working directory | Both loaded |
| `AGENTS.md` in a subdirectory | Loaded when a file there is read |
| `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in the working directory, or `CLAUDE.md` above it | `AGENTS.md` not loaded |
| Root `CLAUDE.md` holding the line `@AGENTS.md`, beside `AGENTS.md` | `AGENTS.md` loaded through the import |
| The same one-line `CLAUDE.md` in a parent directory | The project's `AGENTS.md` not loaded |
| `AGENTS.md` or `CLAUDE.md` in a granted directory, after a file there is read | Not loaded |

The fourth row is the hazard. The displaced session starts, loads no project rules, and reports no error. Before v2.1.281 a session with telemetry disabled reads `CLAUDE.md` only, and `claude-dev` disables telemetry.

The last row differs from a standing record. The product-workspace spike recorded that a member's rules file loads once a file under the granted directory is read. On 2.1.331 neither name loads there, with the grant given as `--add-dir` or as `permissions.additionalDirectories`.

## Options Considered

1. **Keep `CLAUDE.md`; add an `AGENTS.md` symlink for projects that list Vibe** — rejected: two layouts to test, and Copilot CLI loads the rules twice through both names.
2. **Keep `CLAUDE.md`; ship a thin `AGENTS.md` that points at it** — rejected: OpenCode stops reading `CLAUDE.md` once `AGENTS.md` exists and would receive the pointer alone. Vibe documents no import syntax.
3. **`AGENTS.md` canonical, with a one-line `CLAUDE.md` importing it in every consumer** — rejected as the default. The stub protects only a session below the version floor or with the built-in plugin off. Its price is a second file in every project, which Copilot CLI also reads. Kept as the sanctioned fallback.
4. **`AGENTS.md` canonical for consumers, the root of this repository left on `CLAUDE.md`** — rejected: a `CLAUDE.md` above the working directory displaces `AGENTS.md`, so every sample below the root would run without its rules.
5. **Members of a product workspace keep `CLAUDE.md`** — rejected: the harness sets no switch that loads a granted directory's rules file, so the exception buys nothing. A Vibe session started in a member would read no rules.
6. **`AGENTS.md` is the one rules file everywhere, with the migration and two guards against a displacing file** (chosen).

## Decision

**`AGENTS.md` is the single rules file of every consumer, every sample, every workspace member, and the root of this repository; `CLAUDE.md` is retired.** Every supported tool reads it natively, and a tool that reads only `AGENTS.md` needs no bridge.

**One authored file.** No project carries `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, or `.github/copilot-instructions.md` beside it. The managed Memory chapter states the rule, with all four names, to every agent. The one tolerated exception is a root `CLAUDE.md` holding the single line `@AGENTS.md`. Claude Code imports the rules file through it and never reads it twice. It serves a session that cannot load `AGENTS.md`: a version below the floor, a disabled built-in plugin, or a user-level instruction setting restricted to `CLAUDE.md`. The import resolves beside the importing file, so the exception holds in the project root only.

**Version floor.** Claude Code 2.1.281 is the lowest supported version. The user-level `~/.claude/CLAUDE.md` is unaffected: it loads beside `AGENTS.md` and displaces nothing.

**Migration.** `harness/rules-file/migrate-rules-file.py` folds a legacy file on upgrade. `materialize.py` runs it on the copy and manifest channels and `setup.sh` on the marketplace channel. Both plan it before the first write. A legacy file with no `AGENTS.md` is renamed in one atomic step. A symlink between the two names is removed. A root `CLAUDE.md` that imports `AGENTS.md` is kept; the exemption does not extend to `CLAUDE.local.md`. Two authored files, a symlink that leaves the project, and an unwritable directory are refused with nothing installed. A `CLAUDE.local.md` is reported and left, since it is the user's untracked file. `init` scaffolds no `AGENTS.md` beside an authored legacy file.

**Two guards.** The failure is silent, so a check at install time is not enough. The doctor's `rules-file-shadow` check fails on a displacing file in the project and warns on a `CLAUDE.md` in a directory above it. The `rules-file-guard` hook runs at every Claude Code session start and speaks only in a harness consumer, a project carrying `scripts/layout.toml` or an installed `scripts/doctor.py`. It names a displacing file in the session context and tells the session to read `AGENTS.md`. In a project whose rules are still `CLAUDE.md`, it tells the session to create no `AGENTS.md` and to ask for the upgrade. Both also catch a settings entry that switches off `cc-plugin-agents-md@builtin`, the built-in plugin that reads `AGENTS.md`, or `agents-md@builtin`, its id before v2.1.285: the doctor in the project's settings, the hook in the user's as well. The hook fails open.

**Eval bench.** The era contract writes the rules file under the name the version's own skeleton ships and removes every other instruction file from the workspace. An older arm keeps its `CLAUDE.md` and its exact entry prompt. Without the era contract, the plugin's setup renames the fixture's `CLAUDE.md` in the workspace during prep, and the manifest records the rename. The runner pins every other plugin off in a workspace and never the one that reads `AGENTS.md`. Before each agent turn it starts one short session and fails the cell unless that session's debug log names the workspace's `AGENTS.md` as loaded.

## Consequences

Positive:

- A tool that reads only `AGENTS.md` joins without a rules-file bridge.
- OpenCode reads its primary file where it read a fallback.
- The single-file rule keeps its form; only the name changes.

Negative:

- The rule now rests on a Claude Code feature introduced in v2.1.277 and on its default instruction setting. `update-research` watches the memory page.
- An organization's managed settings can switch the reading off, by disabling the built-in plugin or restricting the instruction setting. Neither guard reads managed settings.
- Nothing checks the Claude Code version. A session below the floor, a plugin disabled in managed settings, and a restricted instruction setting each load no rules, and no guard sees them. The import stub is the remedy.
- The hook's notice reaches the root session only. In a displaced project, dispatched agents still load the displacing file.
- Copilot CLI and OpenCode have no session-start guard. A `CLAUDE.md` created between upgrades is read twice by Copilot CLI until the doctor runs. No consumer control checks `.github/copilot-instructions.md`; the rule sentence and the agent audit carry it.
- Tooling older than this decision expects `CLAUDE.md`. An old reference clone or plugin scaffolds a second rules file, and its doctor passes. A team upgrades clones, plugins, and the project together.
- `CLAUDE.local.md` is lost as a per-project personal file. Its content moves to `AGENTS.md` or the user-level file.
- A renamed file keeps its own mentions of `CLAUDE.md`. The upgrade names its title line and each `docs/` line that carries the old name; nothing rewrites project text.
- The migration renames in the umbrella of a product workspace only. It and the doctor name each declared member that still carries `CLAUDE.md`, and the owner renames it there. The hook is silent in a member, which carries no layout file.
- A consumer nested under a directory that holds a `CLAUDE.md` loaded both files before the upgrade and is displaced after it. The doctor warns and the hook names the import stub as the remedy; the warning depends on the machine it runs on.
- First adoption renames an authored `CLAUDE.md` unasked, on the same path as an upgrade. The doctor then lists the managed chapters the file lacks.
- A plugin's hook runs in every project on the machine. It speaks only where `scripts/layout.toml` or `scripts/doctor.py` exists, so a repository that removes both silences it; the engines then fail without a layout.
- A branch that edits `CLAUDE.md` and merges after the rename brings the file back as a modify/delete conflict. The doctor and the hook report the result.
- No reviewer agent checks for a created `CLAUDE.md`. The rule sentence, the doctor, and the Claude Code hook carry it; a Copilot CLI or OpenCode slice can commit one until the doctor runs.
- In host mode the eval bench leaves this repository's root `AGENTS.md` above every workspace. A sweep across the rename runs confined, where only the workspace is mounted.
- The installers refuse a destination that leaves the project through a symlink. They do not defend against a repository that plants code under `scripts/`; the system design states that trust boundary.
- Published ADRs and committed run records keep the retired name as written.

### Acceptance arm

The rules content is unchanged; only the way Claude Code finds the file is new. The question is therefore binary: after the upgrade renames the file, does a confined session have `AGENTS.md` in its context and run the pipeline? The arm is sized to that question, and the cut waits for its result.

One `--version dev` sweep at two reps per task, all five tasks, in the `claude-dev` executor on the current fixture base, without `--era-contract`. Cells run one at a time. The readings, every one required:

- Every rep's manifest recording `rules file: AGENTS.md in the session context (debug log)`. This is the loading evidence: the runner's prep probe, through the cell's own executor, reading Claude Code's own record of the load.
- Every rep's manifest recording the `CLAUDE.md` to `AGENTS.md` rename in its `prep` list, and a `cc_version` of 2.1.281 or later.
- The bar at 10 of 10.

The bar is no loading evidence. A first sweep on 2026-11-25, `dev-1881c42f`, passed 5 of 5 with no rules file in any session. The runner had pinned the reading plugin off, and the plugin's skills carried the pipeline alone. That sweep is void, and it is why the probe exists.

**Result, 2026-11-25.** Arm `dev-5cb3df5f-dirty`, two reps per task on Claude Code 2.1.332, clears every reading. All ten manifests record `AGENTS.md` in the session context from the debug log, and the rename. The bar is 10 of 10. Eight reps pass their oracle with a converged review cycle and no build failure. Both refusal reps end on two recorded requests with no source change. The rep-set costs $18.91 against v0.4.13's $20.68, read beside it and not as a gate. The two tasks that ran long in the void sweep, `specialty-directory` and `vets-specialty-filter`, returned to their v0.4.13 ranges in all four reps.

The label's `-dirty` marks one untracked notes file. Dev results stay local and uncommitted, so this paragraph is their record. The review that followed the arm changed the doctor's rows, the migration's notes, and the hook's notice conditions. It changed the probe: the cell's own model, no saved session, and a loaded path matched by its ending. It changed the chapter refresh, which writes the rules file during prep, to keep CRLF and a byte-order mark. The fixture's rules file is LF, so none changes what its sessions load. The shipped matcher accepts all ten recorded log lines. The arm covers the marketplace channel on the Spring Boot fixture, confined, on 2.1.332; the 2.1.281 floor and the copy channel's hook registration ran in no live session.

**Confirmation, 2026-11-26.** Arm `dev-8aa1ae49-dirty` ran the shipped tree, one rep per task, on Claude Code 2.1.332. All five manifests record `AGENTS.md` in the session context from the debug log, and the rename. Four reps pass their oracle with a converged review cycle and no build failure; the refusal rep ends on two recorded requests with no source change. Each rep's cost and duration sits inside its task's v0.4.13 range. The rep-set costs $22.03 against v0.4.13's $20.68, read beside it and not as a gate.

The arm gates on no comparison against v0.4.13 and on no cost figure. Two reps per task show a spread; a cost effect of the rename would surface on the next tagged sweep.

## Implementation

`harness/rules-file/` (the migration script beside the managed chapters and their refresher); `harness/materialize.py`, `harness/init.py`, `harness/marketplace/setup.sh`, `harness/registry.py`. `harness/core/scripts/doctor.py` (`rules-file-shadow`) and `harness/core/.claude/hooks/rules-file-guard.py`, registered on `SessionStart` in `harness/init/core/.claude/settings.json`. The init skeletons under `harness/init/stacks/*/AGENTS.md`; `evals/run_eval.py` (`era_rules_file`). The layout-invariants step of the battery forbids `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md`, and `.github/copilot-instructions.md` in a sample, the workspace, the directories above them, and the repository root. `harness/tests/rules-file/test_migrate_rules_file.py` holds the migration, the doctor, and the hook to one reading of an import. Over every layout of the four names, it holds each doctor remedy that names the upgrade to a migration that acts or refuses aloud.

## References

- [Resilience-First Improvement Doctrine](2026-07-12-resilience-first-improvement-doctrine.md) — declined `AGENTS.md` shims with the revisit trigger this decision acts on.
- [The Project's Docs Are the Harness–Project API](2026-06-12-docs-as-harness-project-api.md) — the managed chapters and the stamp, which move to `AGENTS.md` unchanged.
- [Distribution Channels](2026-06-14-distribution-channels.md) — why the migration runs from both `materialize.py` and `setup.sh`.
- [Product Workspace with Member Modules](2026-09-13-product-workspace-with-member-modules.md) — the member's one-line rules file, and the spike whose loading result the probes no longer reproduce.
- [The Eval Bench](2026-07-15-the-eval-bench.md) — the era contract and the executors.
- [`cross-tool-strategy.md` § Rules Files](../cross-tool-strategy.md#rules-files) — the per-tool matrix and the full measured table.
- `harness/tests/test_upgrade_from_release.py` — consumers built by two past releases, upgraded on each stack and channel.
- [Claude Code memory documentation](https://code.claude.com/docs/en/memory) — the `AGENTS.md` reading rule, read 2026-11-24.
- [Mistral Vibe CLI agents documentation](https://docs.mistral.ai/vibe/code/cli/agents) — `AGENTS.md` loading in Vibe, read 2026-11-24.
