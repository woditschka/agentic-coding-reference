# agent-team: Java Spring Boot agent harness for Claude Code

The agent harness of the [Agentic Coding Reference](https://github.com/woditschka/agentic-coding-reference), packaged as a plugin for a Java Spring Boot project. It takes a feature from an open conversation to reviewed code through four loops: test-first inside, review around it, design and requirements around that, slice selection outside.

The marketplace lists this plugin as `agent-team-spring-boot`, the name an install uses. Inside Claude Code it is `agent-team`, the prefix of its commands, shared by every stack's plugin so the commands read the same in any project.

## What the plugin does in every session

The plugin's hooks run in every session where it is enabled, in any project. They are the files a project install registers, under the same names. A hook knows it runs from this plugin by where its file sits, and acts only where this list says. A folder lies in a harness project when `scripts/layout.toml` sits in it or above it, within its git repository.

- **One command runs without a prompt:** `python3 scripts/agent-team/handoff.py <subcommand>`, run from the project root on the default log, schemas and layout. The approval excludes chaining, redirection, substitution and the path options, and an `append` reads its record from a quoted heredoc. One form keeps the ordinary prompt: `append human-decision`, a person's answer to a halt. One hook decides the approval. Run from a folder that holds no regular `scripts/layout.toml`, the command asks: the hook compares only the folder the engine works on. Otherwise the hook compares that folder's engines with the plugin's checksum list, and approves only when nothing differs. Any other answer asks like any other command, with the reason. A project without the harness holds no matching engines, so there it always asks.
- **A hook runs at the end of every turn.** It compares the project's engine folders with the checksum list. While they match and the project holds `.scratch/handoff.jsonl`, it starts the project's copy of the engine as `handoff.py route`. When the engine names agents still to run, it holds the turn once per log position, at most five times per session. In a project without the harness it starts nothing and prints nothing.
- **A hook refuses every `SendMessage` but the word "continue",** when the session's project folder or the call's working folder lies in a harness project. The harness resumes an interrupted agent with that word alone. Where neither does, every message passes.
- **A hook refuses a direct write to `.scratch/handoff.jsonl`,** in any project: an edit, a redirect or a `tee` onto that path. The handoff engine appends to that log.
- **Two hooks may add a line at session start.** The first acts in a project with `scripts/layout.toml` or the harness engines. It names a `CLAUDE.md` that displaces `AGENTS.md`. When the project's or the user's Claude Code settings switch off the built-in reader of `AGENTS.md`, it tells the model to read `AGENTS.md` itself and names the setting. The second names the install step, in a project whose `scripts/layout.toml` declares the marketplace channel.

## What the plugin carries

- **Agents:** the pipeline specialists, from requirements and design triage to implementation and review.
- **Skills:** the pipeline entry points and the briefs the agents read on demand.
- **Hooks:** guards over the handoff ledger, the rules file, and agent messaging, a session-start notice when the project's engines are older or differ, and an approval given only while they match.
- **Engines:** the handoff, grading, change-set, backlog and doctor scripts with their modules, record schemas and one template, bundled under `_engine/`. The skills run them by a path inside the project, so setup copies them there.

## Setup

1. Install the plugin and restart the tool. Plugin skills load at session start.
2. Run the `materialize` skill from the project root. On a new project it scaffolds the project-owned files first, through the `init` skill.
3. Run `materialize` again after every plugin update. A notice at session start says when it is due.

In Claude Code the skill carries the plugin namespace: `/agent-team:materialize`.

One harness plugin is enabled per project; two in one session shadow each other's skills.

## What the install writes into the project

The `materialize` skill runs the bundled `setup.sh` through the shell, behind one permission prompt. A first install and the removal of another channel's files ask once more each, for a write under `.claude/`. The script writes inside the project only, and stops before the first write when a path it writes leads out of the project:

- `scripts/agent-team/`, `schemas/scratch/`, and `.claude/templates/`: the engines, copied from `_engine/`. A link at a copied path is replaced by the file.
- The files earlier releases installed and this one no longer ships, as `retired-paths.txt` lists them: deleted inside `scripts/`, `schemas/scratch/` and `.claude/templates/`, and named for removal by hand elsewhere. A path the project declares as its own extension is kept.
- `scripts/agent-team/tests/` and every `test_*.py` and bytecode folder under `scripts/agent-team/`: deleted. An earlier release installed suites there; the plugin carries none.
- `.gitignore`: one managed block that keeps the engines untracked, with the agent tools' local files, Python bytecode and operating-system metadata.
- `CLAUDE.md` or `.claude/CLAUDE.md`: renamed to `AGENTS.md` when it is the project's only rules file. A link between the two names is removed. A root `CLAUDE.md` that only imports `AGENTS.md` stays.
- `AGENTS.md`: the harness-managed chapters, refreshed in place by heading. The other chapters stay untouched.

Beyond the script, the skill proposes changes and applies each one only after a yes. It removes files an older release left behind, and it edits `.claude/settings.json`, `scripts/layout.toml`, `AGENTS.md` and the briefs where they differ from the shipped templates. On a new project it runs the `init` skill first.

The plugin carries no test suite; the suites run at the source before each release. Setup compares each copied file with the checksum in `engine.sha256` and starts every engine once. It overwrites every copied path, an edited one included; `setup.sh --preview` names each existing copy that differs and writes nothing; it leaves out a missing copy, which setup installs. The handoff engine's commands get the ordinary permission prompt instead of the plugin's approval while a copy differs. The same holds while `scripts/agent-team/` or `schemas/scratch/` holds a file the plugin does not list, or leads out of the project. Setup removes bytecode folders and earlier suites from `scripts/agent-team/`. It names any other such file, stops before starting the engines, and leaves the file for the project to move. A project that changes an engine installs from a clone of the reference instead, where the project commits the engines it owns.

The scripts are Python and need `python3` 3.11 or later, first on the `PATH`. They use the standard library only. `setup.sh` and every script name an older `python3` in one line: the version found, its path, and the version needed.

## For a security review

This plugin is a working harness, not a single prompt. Its hooks guard the handoff log, its scripts run git on the project and start one another, and one skill regroups unpushed commits on request. A scanner that matches patterns rates such a plugin "do not install". Under the baseline the plugin ships, a static NVIDIA SkillSpector scan leaves no finding open and rates it "caution". It withholds "safe" because it inspects seven files only in part (eight in the Go plugin).

[`SECURITY.md`](SECURITY.md) gives the figures of one scan, the reason for each group of findings, those files and why the rating stays at caution, and what a reviewer can check.

Three facts hold for the plugin's scripts:

- **No network.** No shipped script opens a connection itself. The engines run git with lazy fetch off, so a partial clone fetches no missing object; git older than 2.45 ignores that setting and fetches through the clone's remote. The checks the source repository runs before each release fail on a network import, a network tool in a child process, or one in a shell script. Two skills direct git commands that reach a remote, on request: `prepare-ship` fetches and `ship-it` pushes. The tracker connector the engine sources is the project's own file.
- **Guarded child processes and writes.** [`confinement-policy.toml`](https://github.com/woditschka/agentic-coding-reference/blob/main/harness/confinement-policy.toml) lists each Python script that starts a program and each that writes files directly, with the reason. Every other Python script writes through one guarded writer, and those checks fail on a script outside the list. Every engine starts git through one module, `gitcall.py`, by named operations. The policy names the files by their source paths. `setup.sh` is a shell script outside that list; the section above states what it writes.
- **Standard library only.** The scripts import nothing from a package index, and the plugin carries no dependency manifest.

## Upgrading

A release upgrades a project from its own minor line or the line before: v0.6.x upgrades an install of v0.5.0 or later. The install reads the release date in the first line of `AGENTS.md`. An older install stops before anything is written, and the `materialize` skill offers a fresh install. A fresh install replaces the engines and keeps every project-owned file. The [adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md#the-upgrade-window) lists both ways forward, and the [changelog](https://github.com/woditschka/agentic-coding-reference/blob/main/CHANGELOG.md) says what each release asks of a project.

## Documentation

- [Adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md): channels, upgrades, and the project contract.
- [The harness handbook](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/agentic-harness.md): the loop model and the handoff contract.

## License

MIT. The full text is in `LICENSE` beside this file.
