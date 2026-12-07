---
name: marketplace-setup
description: Set up or upgrade this harness plugin's project-side half. Installs the engine sliver (scripts, schemas, templates) into your project and gitignores it, and refreshes the managed AGENTS.md chapters. Run after installing the plugin and again after every plugin update.
---

# Marketplace setup

This plugin ships the harness **surfaces** — skills, agents, and hooks — into Claude Code's read-only plugin cache. Its skills invoke deterministic **engines** by project-relative paths: `scripts/agent-team/handoff.py`, `scripts/agent-team/doctor.py`, `schemas/scratch/…`. Those engines must live in *your project*, not the cache. This step installs them and keeps them untracked — the marketplace channel keeps the harness runtime out of git.

Plugin skills load at session start, so **restart Claude Code after installing** before you invoke this. It carries the shared skill namespace: `/{{PLUGIN_NAMESPACE}}:marketplace-setup`.

## Run it (Claude Code)

Run the bundled installer through the Bash tool now, from the project root:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/setup.sh"
```

Claude Code expands `${CLAUDE_PLUGIN_ROOT}` when the skill loads; the script defaults its target to the working directory. The run costs one permission prompt. Not an injected auto-run on purpose: an injected command aborts the whole invocation on any permission check short of allow. The skill also ships no `allowed-tools` pre-approval: a plugin-shipped standing grant would bypass the user's own permission review.

## Run it

From your project root, run the bundled installer with the plugin's install directory:

    bash <plugin-install-dir>/setup.sh

`<plugin-install-dir>` is the plugin's folder in Claude Code's plugin cache, exposed as `$CLAUDE_PLUGIN_ROOT`. Cache directories are keyed by the **marketplace entry name** (e.g. `{{PLUGIN_NAMESPACE}}/agent-team-go/<version>`), never by the shared skill namespace. The script self-locates, copies its bundled `_engine/` into your project, and appends the gitignore block.

## What it installs

- `scripts/agent-team/` — the engines (`handoff.py`, `doctor.py`, `grading.py`) and the doctor manifest. The plugin carries no test suite: setup compares each copied file with the plugin's checksum and starts every engine once.
- `schemas/scratch/` — the handoff record schemas.
- `.claude/templates/` — the escalation template.

All gitignored, so they stay untracked like every harness runtime file.

It also **refreshes the harness-managed chapters** of your `AGENTS.md` (Agent Usage, Memory, Writing Standards, Scratch Directory, Documentation Updates) from the bundled source, in place by heading — the marketplace equivalent of the copy channel's automatic refresh. Only those chapters are written; the rest of `AGENTS.md` is yours. If you have no `AGENTS.md` yet, this step skips it; scaffold it first (next section), then re-run setup.

Setup also **folds a legacy `CLAUDE.md` into `AGENTS.md`**. Claude Code reads `CLAUDE.md` in place of `AGENTS.md` whenever both exist, so one authored rules file may remain. A `CLAUDE.md` with no `AGENTS.md` beside it is renamed, content unchanged, and reported on a `rules file:` line. A root `CLAUDE.md` holding only the line `@AGENTS.md` is kept. Two authored files stop setup before anything is installed: show the user both, propose the merge into `AGENTS.md`, apply it on approval, delete `CLAUDE.md`, and re-run setup. A symlink between the two names is removed; a broken symlink, or one that leaves the project, on a path setup writes is refused. A `CLAUDE.local.md` is reported and left: tell the user it displaces `AGENTS.md`. A rules file under `.claude/` is moved to the root, and a relative import inside it then resolves from there. Setup prints a `rules file:` line for each of these: a workspace member that still carries `CLAUDE.md`, the title and `docs/` lines that keep the old name, and a `CLAUDE.md` above the project. Relay each line to the user. After a rename, search for any other mention of `CLAUDE.md` in the project's own files and propose each fix.

## After setup

The plugin's skills now resolve their engine calls against your project. The remaining **project-owned** files — `scripts/layout.toml`, `scripts/backlog.sh`, and the `docs/` briefs, plus `AGENTS.md` if you have not created it — are yours to provide. Scaffold them with the plugin's own init skill, `/{{PLUGIN_NAMESPACE}}:init` — it runs from this plugin's bundled skeletons, fills the managed chapters, and declares `channel = "marketplace"` by construction. Re-run this setup afterward — it verifies the declaration and brings the engines and chapters current. Close with the plugin's `audit-docs` skill on the briefs, on the strongest model the project has configured, and show its findings to the owner. It proposes and the owner decides; nothing is rewritten unasked. Then the pipeline is ready.

Scaffolding from a reference clone (`/init <your-project-path> marketplace`) remains equivalent. There, never omit the `marketplace` argument: a bare `/init` infers `manifest` from the gitignored runtime, and a later `/materialize` would then install the full runtime beside the plugin.

## Upgrading

A plugin update advances only the cached surfaces; your project's engine sliver and managed chapters stay at the old version until this setup re-runs. After every plugin update:

1. Update the plugin from the marketplace: refresh the marketplace, then update the plugin, and restart the tool.
2. Re-run this skill (or `setup.sh` by hand, § Run it).
3. Compare each brief's `## Language Realization` section with the fragment the plugin bundles for it, `skills/doctor/templates/<brief>.realization.md`, where one exists. Adopt what the fragment gained, or keep the project's own text as a deliberate divergence. This channel has no `/materialize`, so the comparison is this step.
4. Run the plugin's `audit-docs` skill on the briefs, on the strongest model the project has configured, and show its findings to the owner. It proposes and the owner decides; nothing is rewritten unasked.

**The upgrade window.** A release upgrades a project from its own minor line or the line before. Setup reads the release date in the first line of `AGENTS.md` and compares it with the floor the plugin bundles (`UPGRADE-FLOOR`). An install older than the floor stops before the first write, with exit code 3 and both dates. So does a rules file with no date beside installed engines. When setup stops this way:

1. Show the user the message, and say that a fresh install replaces the engines and runs no cleanup for the skipped releases.
2. Ask once whether to install fresh. After a yes, run setup again with `--fresh` appended.
3. List the files under `scripts/`, `schemas/scratch/` and `.claude/templates/` that the fresh install did not write. For each, say whether it looks like a file an older harness left, and propose its removal. Remove nothing without a yes.
4. Run the doctor and report what the project-owned files lack.

The doctor surfaces a missed re-run: on this channel run it as `python3 scripts/agent-team/doctor.py check --plugin-version-date <plugin-root>/VERSION-DATE` (`${CLAUDE_PLUGIN_ROOT}`). A stamp/plugin mismatch reports an advisory `WARN version-skew` naming this skill.

Re-runs also **prune retired files**: the plugin bundles the harness's retired-paths manifest, and setup removes listed paths — reporting each removal. Deletion stays inside the engine-sliver namespaces (`scripts/`, `schemas/scratch/`, `.claude/templates/`); a listed path elsewhere is reported for hand removal, never deleted. The guards on the rest:

- a path the current engine still produces is never touched (reintroduction wins);
- a declared `[harness] extensions` entry is kept and reported;
- nothing under `.claude/agents/` is pruned;
- a path resolving outside the project (a symlink) is skipped;
- an unparseable `layout.toml` prunes nothing. A removal is permanent: retired paths are gitignored and no longer shipped. A skill or agent of the project's own is declared in `[harness] extensions` before setup re-runs. `scripts/agent-team/` is the harness's as a whole; a script or test of the project's own lives in `scripts/` beside it.
