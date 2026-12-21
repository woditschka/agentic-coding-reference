# agent-team {{VERSION}}

This branch installs the agent team of the [Agentic Coding Reference](https://github.com/woditschka/agentic-coding-reference) into a project, as files, for Claude Code, Codex CLI, GitHub Copilot CLI, Mistral Vibe or OpenCode. It holds release {{VERSION}} of the installer and the files it copies. It is generated at each release and never edited by hand.

## Install

`python3` 3.11 or later, `git` and `bash` are required. Clone the branch beside the project:

```bash
git clone --branch agent-team --single-branch https://github.com/woditschka/agentic-coding-reference.git agent-team
cd agent-team
```

Start the tool there, with access to the project, and run the command:

| Tool | Start | Command |
|---|---|---|
| Claude Code | `claude --add-dir ../my-service` | `/materialize ../my-service` |
| Codex CLI | `codex --add-dir ../my-service` | `$materialize ../my-service` |
| GitHub Copilot CLI | `copilot`, then `/add-dir ../my-service` | `/materialize ../my-service` |
| Mistral Vibe | `vibe --add-dir ../my-service` | `/materialize ../my-service` |
| OpenCode | `opencode` | `/materialize ../my-service` |

A tool may ask once whether to trust the folder. The skill reads the project, asks what it needs to know, installs, and checks the result. Then work from the project itself.

Claude Code and Codex CLI have each completed an install from this branch. Copilot CLI, Mistral Vibe and OpenCode have not been tried.

**Codex CLI** keeps `.git`, `.agents` and `.codex` read-only inside its sandbox, [by its documentation](https://learn.chatgpt.com/docs/agent-approvals-security), and the installer writes there. Approve the installer's command when Codex asks to run it outside the sandbox. Where it does not ask and the command fails, run the printed command in a terminal from this folder, then let the skill go on.

## Upgrade

```bash
git pull
```

Then run the same command again. What each release asks of a project is in the [changelog](https://github.com/woditschka/agentic-coding-reference/blob/main/CHANGELOG.md).

A checkout of the tag `cp-v{{VERSION}}` stays at this release, and `git pull` does not move it. To move it to another release:

```bash
git fetch origin tag cp-v<version> && git checkout cp-v<version>
```

## What a project gets

| Path in the project | Content | Edited by |
|---|---|---|
| `AGENTS.md` | The rules every tool reads. Five chapters are the harness's, the rest is the project's | the project |
| `scripts/stack.sh` | What each build check runs | the project |
| `scripts/layout.toml`, `scripts/backlog.sh`, `docs/` | Where things are, the link to a tracker, the project's own documents | the project |
| `.agents/skills/`, and a folder per tool such as `.claude/` or `.codex/` | Skills, agents and hooks | the harness; settings files are the project's |
| `scripts/agent-team/`, `schemas/` | The scripts the agents call, and the record formats | the harness |

An upgrade replaces the harness's files and keeps the project's. It removes files that only an earlier release installed. The skill asks about any other file it does not know. A project keeps the harness's files in git (`copy`, the default) or out of it (`manifest`).

The command is the main project's `/materialize`. A project that uses the Claude Code plugin is refused: its command is `/agent-team:materialize`. To leave the plugin for installed files, set `channel = "copy"` in the `[harness]` table of `scripts/layout.toml`, then run the command. It proposes to remove the plugin's entries from `.claude/settings.json`.

## Before running it

The installer is Python and needs no package. It changes files in the project alone, runs `git` there, and opens no network connection. It ends by running the installed test suites once. This prints what an install would do, and writes nothing:

```bash
python3 harness/materialize.py <stack> ../my-service --dry-run
```

`<stack>` is `go`, `java-spring-boot` or `generic`. On a new project the preview lists the harness's files for Claude Code. The project's own files come first in a real run. One that exists keeps its content; the install refreshes the harness's chapters in `AGENTS.md` and adds missing lines to `.gitignore` and `.claude/settings.json`.

Some installed hooks run on their own during a session. They guard the record of the agents' work, and their source is in `harness/core/.claude/hooks/`.

A security scanner that matches patterns reports a finding where a script starts a process, loads a file by path or reads the environment. The installer, the engines and their test suites do all three. Each finding of the static stage of NVIDIA SkillSpector has its reason in [`.skillspector-baseline.yaml`](.skillspector-baseline.yaml). The scanner applies the file only on request:

```bash
skillspector scan . --no-llm                                           # every finding
skillspector scan . --no-llm --use-shipped-baseline --show-suppressed  # the findings beside their reasons
```

With the file applied no finding stays open. The rating is then "caution", not "safe", since the scanner inspects some files only in part. An entry for a suite folder covers every file of that suite. Each release is scanned this way before it is cut.

## What is on this branch

| Path | Content |
|---|---|
| `.agents/skills/`, `.claude/skills/` | The two commands, `materialize` and `init`, once per folder the tools read |
| `harness/` | The installer and the files it copies |
| `.skillspector-baseline.yaml` | The reason for each finding a SkillSpector scan of this branch reports |
| `LICENSE` | The license of the reference, which covers these files |

## Where the rest is

The documentation, the source history and the issues are on the [`main` branch](https://github.com/woditschka/agentic-coding-reference). The [adoption guide](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adoption-guide.md) covers install, upgrade and team setup. A change made on this branch is replaced by the next release.
