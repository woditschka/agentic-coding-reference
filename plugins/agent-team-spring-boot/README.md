# agent-team: Java Spring Boot agent harness for Claude Code

The agent harness of the [Agentic Coding Reference](https://github.com/woditschka/agentic-coding-reference), packaged as a plugin for a Java Spring Boot project. It takes a feature from an open conversation to reviewed code through four loops: test-first inside, review around it, design and requirements around that, slice selection outside.

## What the plugin carries

- **Agents:** the pipeline specialists, from requirements and design triage to implementation and review.
- **Skills:** the pipeline entry points and the briefs the agents read on demand.
- **Hooks:** guards over the handoff ledger, the rules file, and agent messaging, and a session-start notice when the project's engines are older than the plugin.
- **Engine sliver:** the handoff, grading, and doctor scripts with their schemas, bundled under `_engine/`.

## Setup

1. Install the plugin and restart the tool. Plugin skills load at session start.
2. Run the `materialize` skill from the project root. On a new project it scaffolds the project-owned files first, through the `init` skill.
3. Run `materialize` again after every plugin update. A notice at session start says when it is due.

In Claude Code the skill carries the plugin namespace: `/agent-team:materialize`.

One harness plugin is enabled per project; two in one session shadow each other's skills.

## What the install writes into the project

The `materialize` skill runs the bundled `setup.sh` through the shell, behind one permission prompt. A first install and the removal of another channel's files ask once more each, for a write under `.claude/`. The script writes inside the project only:

- `scripts/agent-team/`, `schemas/scratch/`, and `.claude/templates/`: the engine sliver, copied from `_engine/`.
- `.gitignore`: one managed block that keeps the sliver untracked.
- `AGENTS.md`: the harness-managed chapters, refreshed in place by heading. The other chapters stay untouched.

Beyond the script, the skill proposes changes and applies each one only after a yes. It removes files an older release left behind, and it edits `.claude/settings.json`, `scripts/layout.toml`, `AGENTS.md` and the briefs where they differ from the shipped templates. On a new project it runs the `init` skill first.

The plugin carries no test suite; the suites run at the source before each release. Setup compares each copied file with the checksum in `engine.sha256` and starts every engine once.

The scripts are Python and need `python3` 3.11 or later, first on the `PATH`. They use the standard library only. `setup.sh` and every script name an older `python3` in one line: the version found, its path, and the version needed.

## For a security review

This plugin is a working harness, not a single prompt. Its hooks guard the handoff log, its scripts run git on the project and start one another, and one skill regroups unpushed commits on request. A scanner that matches patterns rates such a plugin "do not install". Under the baseline the plugin ships, a static NVIDIA SkillSpector scan leaves no finding open and rates it "caution". It withholds "safe" because it inspects nine files only in part.

[`SECURITY.md`](SECURITY.md) gives the figures of one scan, the reason for each group of findings, the nine files and why the rating stays at caution, and what a reviewer can check.

Three facts hold for the plugin's scripts:

- **No network.** No shipped script opens a connection. The source repository's test battery fails on a network import, a network tool in a child process, or one in a shell script. Two skills direct git commands that reach a remote, on request: `prepare-ship` fetches and `ship-it` pushes. The tracker connector the engine sources is the project's own file.
- **Guarded child processes and writes.** [`confinement-policy.toml`](https://github.com/woditschka/agentic-coding-reference/blob/main/harness/confinement-policy.toml) lists each Python script that starts a program and each that writes files directly, with the reason. Every other Python script writes through one guarded writer, and the battery fails on a script outside the list. The policy names the files by their source paths. `setup.sh` is a shell script outside that list; the section above states what it writes.
- **Standard library only.** The scripts import nothing from a package index, and the plugin carries no dependency manifest.

## Upgrading

A release upgrades a project from its own minor line or the line before: v0.6.x upgrades an install of v0.5.0 or later. The install reads the release date in the first line of `AGENTS.md`. An older install stops before anything is written, and the `materialize` skill offers a fresh install. A fresh install replaces the engine sliver and keeps every project-owned file. The [adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md#the-upgrade-window) lists both ways forward, and the [changelog](https://github.com/woditschka/agentic-coding-reference/blob/main/CHANGELOG.md) says what each release asks of a project.

## Documentation

- [Adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md): channels, upgrades, and the project contract.
- [The harness handbook](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/agentic-harness.md): the loop model and the handoff contract.

## License

MIT. The full text is in `LICENSE` beside this file.
