# The Agent Team Ships as Files on a Branch

**Status:** Accepted

## Context

A project that keeps the agent team as files installs it from a clone of this repository: `/materialize <project-path>`, started in the clone. Two facts stand in the way of a user who wants only that.

- **The clone carries the whole reference.** It tracks 6,493 files. The recorded eval runs are 79 MB of them, and the harness source an install reads is about 4 MB.
- **The command exists for one tool.** The `materialize` and `init` skills sit in `.claude/skills/`. Mistral Vibe and Codex CLI do not read that folder, so a user of either finds no command in the clone.

The branch `marketplace` solves the first for the plugins ([ADR](2026-12-07-the-plugins-ship-alone-on-a-branch.md)). The plugins serve Claude Code alone.

A trial on 2026-12-16 copied the installer, its sources and the two skills into an empty folder: 354 files, 5 MB. A Go project for Codex CLI and Mistral Vibe, installed from it on the copy channel, equals the one installed from the full clone in all 210 files.

## Options Considered

1. **Ready-made trees, one per stack and tool set.** The user copies files and runs nothing. A tree serves a first install alone: an upgrade, a project's own extensions and a second tool each need the installer.
2. **A smaller installer with fewer questions.** Two behaviours to document and test, and a project that outgrows the smaller one moves.
3. **The same installer on a generated branch.**

## Decision

Option 3. After a checkout of the branch `agent-team`, `/materialize <project-path>` behaves as it does in the main project.

- **Content.** The installer, the harness sources it reads, the shared procedure, the two skills, the `LICENSE`, a rendered `README.md` and a `.gitignore`. The skills are the main project's own files, placed in `.agents/skills/` and `.claude/skills/`, the two folders the five supported tools read.
- **One commit and one tag per release.** The tag is `cp-v<version>`, for the copy of the files, beside `mp-v<version>` for the plugins.
- **Built, pushed and held like the plugin branch.** One script builds both branches from the release tag. The release, the push command, the pre-push hook and the battery treat them alike.
- **Copy and manifest.** Both channels install the same files; manifest keeps them out of git. A marketplace project is refused before anything is written, with a pointer to the plugin's own command. The installer holds this, not the skill's text.
- **A project's own engine changes** are compared with the release the project was installed from. On the branch that release is read from its `cp-v` tag.

The main README and the adoption guide name the branch beside the plugin. The install from the main project stays as it is.

## Consequences

**Positive**

- The two commands sit where each supported tool looks for a skill, in a clone that holds the installer and no more.
- An update is `git pull` and the same command.
- The two routes cannot drift apart: they share the installer, the sources and the skill text.

**Negative**

- Each release builds, checks and pushes a third ref pair.
- The branch holds no release older than its first. For a project installed from an earlier one, with engine changes of its own, `git fetch --tags` brings that release, and the reference's history with it.
- Codex CLI's documentation lists `.git`, `.agents` and `.codex` as read-only inside its sandbox, where the installer writes. The branch README names the way around it. The one recorded session ran in a container with that sandbox off, so none has shown it.
- A checkout at a tag does not move on `git pull`. The branch README says so.
- The skill text serves two places, so it names what only the main project has.
- The skills were written for Claude Code. Codex CLI 0.177.4 followed them in one headless session on 2026-12-17: it moved a PetClinic copy from the v0.6.0 plugin to installed files, with every build check and the doctor passing. No session has shown Copilot CLI, Mistral Vibe or OpenCode.

## Not Decided

- A notice in the project when a newer release exists.

## Implementation

1. `harness/release-branch.sh`, the former `marketplace-branch.sh`, builds, checks and verifies both branches.
2. `harness/agent-team-branch/` holds the list of paths, the README template and the served channels. The list is read from the release tag, so each release is held to its own list.
3. `harness/registry.py` refuses a channel the tree does not serve, for every command that reads a project's layout; `harness/init.py` refuses it as an argument.
4. `harness/own_changes.py` reads a release from a `cp-v` tag where the clone holds no `v` tag of its date.
5. `harness/release-version.sh`, `scripts/push.sh`, `.githooks/pre-push` and the battery's marketplace step cover both branches.
6. `harness/tests/test_agent_team_branch.py` clones the branch and compares its installs with the reference's, for each stack on both channels.
