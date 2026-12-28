---
name: materialize
description: Install or upgrade this harness plugin's project-side half. Scaffolds the project-owned files when they are missing, installs the engines (scripts, schemas, templates) into the project and gitignores them, refreshes the managed AGENTS.md chapters, classifies what an older release left behind, compares the briefs with their templates, and runs the doctor. Run after installing the plugin and again after every plugin update.
---

# Materialize

This plugin ships the harness **surfaces** (skills, agents, and hooks) into Claude Code's read-only plugin cache. Its skills invoke deterministic **engines** by project-relative paths: `scripts/agent-team/handoff.py`, `scripts/agent-team/doctor.py`, `schemas/scratch/…`. Those engines live in the project, not the cache. This skill installs them, keeps them untracked, and brings the project's harness-owned content to the plugin's release.

The steps are the shared procedure's, [`procedure.md`](procedure.md) beside this file: read it first, then follow its ten steps with the bindings and the plugin's part of each step below. A clone of the reference binds the same procedure as `/materialize <project-path>`.

Plugin skills load at session start, so **restart Claude Code after installing the plugin** before this skill is invoked. It carries the shared skill namespace: `/{{PLUGIN_NAMESPACE}}:materialize`.

## Plugin Bindings

| Binding in the procedure | In the plugin |
|---|---|
| `<project>` | The working directory, the project root |
| the stack | {{STACK}}, this plugin's: § Step 1 in the plugin |
| the installer | `bash "${CLAUDE_PLUGIN_ROOT}/setup.sh"`; preview `--preview`; fresh install with `--fresh` appended |
| the init skill | `/{{PLUGIN_NAMESPACE}}:init` |
| `<SRC>` | `${CLAUDE_PLUGIN_ROOT}/` |
| `<BRIEF-TEMPLATES>` | `${CLAUDE_PLUGIN_ROOT}/skills/doctor/templates/` |
| the questions of step 3 | None: § Step 3 in the plugin |
| the list of step 5 | Built by hand from the plugin's checksum list, with the runtime another channel left: § Step 5 in the plugin |
| the removal of step 6 | `rm`, or a scoped `git rm` for a tracked path, after the user's yes: § Step 6 in the plugin |
| the doctor | `python3 scripts/agent-team/doctor.py check --plugin-version-date "${CLAUDE_PLUGIN_ROOT}/VERSION-DATE"` |

Claude Code expands `${CLAUDE_PLUGIN_ROOT}` when the skill loads. The plugin's folder in the cache is keyed by the marketplace entry name, such as `{{PLUGIN_NAMESPACE}}/agent-team-go/<version>`, never by the shared skill namespace. Outside a session the installer runs by hand as `bash <plugin-folder>/setup.sh` from the project root.

## Step 1 in the plugin

This plugin serves the {{STACK}} stack, so the procedure's detection is not run. On a project without the harness, the init skill's first step checks the build marker against it. A set-up project skips that skill, so look at the root once: a project whose marker names another stack needs that stack's plugin. Say so and stop.

## Step 2 in the plugin

The plugin's init skill scaffolds from the skeletons the plugin bundles and declares `channel = "marketplace"`. Follow it, then continue here with step 3. A project scaffolded from a clone of the reference is equivalent, with the channel named: `/init <project-path> marketplace`. Without the argument a clone's `/init` infers `manifest` from the gitignored engines, and a clone's `/materialize` then installs the full runtime beside the plugin.

## Step 3 in the plugin

The channel is `marketplace`. A layout that declares another channel ends the run here, before the installer starts. Say that a project on the copy or the manifest channel installs from a clone of the reference, and that the adoption guide holds the steps of a channel switch. The installer refuses such a project too, but it checks the upgrade window first.

The plugin asks nothing in this step. Three questions a clone asks have no place here, each for one reason:

- **The tool list.** The plugins serve Claude Code alone.
- **The suites.** A plugin carries no test suite, so none is installed.
- **The project's own engine changes.** The engines are untracked and replaced at every run. A project that changes the engines installs on the copy channel.

## Step 4 in the plugin

Run the preview first, before the installer and before any command that starts a project engine: `bash "${CLAUDE_PLUGIN_ROOT}/setup.sh" --preview`. It writes nothing, and its comparison is the plugin's own `hooks/engine_copies.py`, so no file in the project runs. For each copied engine file on disk that differs from the plugin's checksum list, it prints `setup: would replace <path> (differs from the plugin)`. Such a file is an edited copy, or one an older release installed. Files in `scripts/agent-team/` or `schemas/scratch/` the list does not name are named on one line with their count, bytecode and old suites in `scripts/agent-team/` aside. The install keeps them and stops before it starts the engines. A closing line follows: how to keep an edit, or that nothing would be replaced. Last, `prune: would remove <path> (retired)` names each file of an older release the install deletes. Git does not hold those files, so a deletion is permanent. Relay each such line before the install, so the user can copy an edit aside and move a named file. The install overwrites every copied path, a declared `[harness] extensions` entry included.

Run the installer through the Bash tool, from the project root:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/setup.sh"
```

The script defaults its target to the working directory. The run costs one permission prompt, and § Writes the Sandbox Refuses names the others. It is not an injected auto-run: an injected command aborts the whole invocation on any permission check short of allow. The skill ships no `allowed-tools` pre-approval either: a standing grant from a plugin would bypass the user's own permission review.

It installs, all gitignored:

- `scripts/agent-team/`: the engines (`handoff.py`, `doctor.py`, `grading.py`) and the doctor manifest.
- `schemas/scratch/`: the handoff record schemas.
- `.claude/templates/`: the escalation template.

Its verification compares each copied file with the plugin's checksum and starts every engine once.

Its refresh covers the managed chapters of `AGENTS.md` (Agent Usage, Memory, Writing Standards, Scratch Directory, Documentation Updates) and the `.gitignore` block. It rewrites nothing beyond the procedure's two refreshes. With no `AGENTS.md` yet the chapter refresh is skipped; step 2 has scaffolded one by then.

It also prunes the paths the retired-paths manifest names, and reports each removal. Deletion stays inside `scripts/`, `schemas/scratch/` and `.claude/templates/`; a listed path elsewhere is reported for removal by hand. A path the current engines still produce is never touched, and nothing under `.claude/agents/` is pruned. A declared `[harness] extensions` entry is kept and reported. A path that resolves outside the project is skipped, and an unparseable `layout.toml` prunes nothing. A removal is permanent: retired paths are gitignored and no longer shipped. `scripts/agent-team/` is the harness's as a whole; a script or test of the project's own lives in `scripts/` beside it.

## Step 5 in the plugin

The installer prints no list of leftovers, so build it from three sources:

- **The engine directories.** The files under `scripts/agent-team/`, `schemas/scratch/` and `.claude/templates/`, without `__pycache__`, whose path is not in the second column of `${CLAUDE_PLUGIN_ROOT}/engine.sha256`.
- **`scripts/` itself, after a fresh install.** A release older than the upgrade window kept its engines directly in `scripts/`, and the manifest does not name those retired before v0.2.0. List the files in `scripts/`, outside `scripts/agent-team/`, that carry the name of an engine the plugin ships or that the project's git history does not hold. On any other run a file in `scripts/` is the project's and is not listed.
- **The runtime of another channel.** A project that moved from the copy or the manifest channel can still hold `.agents/skills/`, `.claude/skills/`, `.claude/agents/` and `.claude/hooks/` units the harness installed there. The plugin delivers those from its cache, and the doctor's channel check fails on them. List each unit whose name the plugin also ships under `${CLAUDE_PLUGIN_ROOT}/skills/`, `agents/` or `hooks/`.

A unit of the third source that the plugin ships is a leftover: propose its removal. One the plugin does not ship is the project's own extension. The plugin has no history to consult: for any other file the checksum list does not name, say what it looks like and ask.

## Step 6 in the plugin

A confirmed leftover that git does not track is removed with `rm`, and that removal is permanent. The engine folder is gitignored, so a leftover there is untracked. A leftover that git tracks is removed with `git rm -r --ignore-unmatch <paths>`, the listed paths only, which stages the deletion for the project's next commit.

A file the user keeps from the engine directories is moved out of them, beside `scripts/agent-team/` for a script. A skill or agent of the project's own is kept where it is and declared, after a yes. Add its path to `[harness] extensions` in `scripts/layout.toml`, and one line to `.gitignore` below the runtime block, so git tracks it: `!<path>/` for a folder, `!<path>` for a file. The pruner and the doctor both honour the entry.

## Step 7 in the plugin

The documents the harness installs sit in the plugin: `${CLAUDE_PLUGIN_ROOT}/skills/`, without `skills/doctor/templates/`.

## Step 8 in the plugin

The plugin registers its hooks through its own `hooks/hooks.json`, so no hook entry of the settings template is harness-owned in the project. The template's `hooks` block is never proposed for adoption here: an entry copied from it names a script the project does not hold. A hook entry already in the project's `.claude/settings.json` whose command names such a script is residue of another channel: propose removing it.

The installer runs no settings refresh. The comparison of `.claude/settings.json` covers the agent-teams `env` flag, the `permissions.ask` rule and the marketplace's `ref`.

**The `ref` follows the plugin.** An `extraKnownMarketplaces` entry of this harness can name one release, such as `mp-v1.2.3` or the older form `v1.2.3`. A teammate then installs that release. Propose `mp-v` with the version in `${CLAUDE_PLUGIN_ROOT}/VERSION`: a `v` tag of this version holds no plugins. An entry without a `ref`, or with the `ref` `main`, finds no plugins either: propose the `ref` `marketplace`. An entry that names the branch `marketplace` stays.

The `suites` key of the layout template is not proposed: a plugin installs no test suite.

List a former engine path in the project's own files with `git grep -nE 'scripts/(handoff|grading|changeset|doctor|backlog|accounting)\.py|scripts/(gate\.sh|layout-defaults\.toml)'`, and propose each fix. A `scripts/gate.sh` on Go or Java is the project's own.

## Step 10 in the plugin

A `hook-registration` failure names a leftover hook entry in `.claude/settings.json`. Remove it as step 8 describes; running the installer again changes nothing about it. A hook the project wrote itself stays: list its path in `[harness] extensions` of `scripts/layout.toml`.

The `audit-docs` skill runs the doctor without the plugin's release date, so its `version-skew` row reads skipped. The row of this step's own doctor run is the one that counts.

## Writes the Sandbox Refuses

Claude Code's sandbox refuses a command that writes `.claude/settings.json`, `.claude/skills/` or `.claude/hooks/`. Three steps write there:

- **Step 2**, on a project without the harness: the scaffolder creates `.claude/settings.json`, or completes one that holds the plugin install's entries alone.
- **Step 6**: the removal of another channel's skills and hooks.
- **Step 8**: an accepted change to `.claude/settings.json`. Make it with the file-edit tool, which asks the user and runs outside the sandbox.

Steps 2 and 6 each ask the user to approve one command outside the sandbox. Where the approval is refused or cannot be given, print the exact commands and the settings change for the user to apply by hand, and go on. The doctor of step 10 fails on a leftover until it is removed, and the summary says so.

## After a Plugin Update

A plugin update advances the skills, agents and hooks in the cache. The engines and the managed chapters in the project stay at the old release until this skill runs again. The plugin's session-start notice says so when the project is behind. After every update:

1. Refresh the marketplace, update the plugin, and restart Claude Code.
2. Run this skill.

The doctor's `version-skew` warning names this skill when the step was missed.
