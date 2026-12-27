---
name: install-dev
description: >-
  Install or update all four agent-dev commands — claude-dev, opencode-dev,
  vibe-dev and codex-dev — and rebuild their container images in one run. Thin
  front-end for tools/agent-dev/install.sh all update. Invoking it approves the
  managed files and the image rebuilds; policy-file merges and unread changes
  in tools/agent-dev are asked about. Use when the user asks to install or update all the dev tools or the
  dev containers. For one command alone, use its own install skill. Examples:
  "install-dev", "update all the dev tools", "update the dev containers".
compatibility: claude-code
metadata:
  version: "1.0"
---

# install-dev

The mechanics live in `tools/agent-dev/install.sh`. **The invocation is the approval** for the managed files and the image rebuilds: do not ask again, except where step 1 says so. The policy files (`~/.config/<command>/<command>.toml`) are the user's, and each merge into one needs an explicit OK.

## Process

1. **Check.** Run from the repo root; if not in this repo, stop and say so. Everything installed runs on the host, and `check` already runs this checkout's code. So read the state first, alone:
   ```bash
   git status --short tools/agent-dev
   git log -10 --format='%h %ad %an: %s' --date=short -- tools/agent-dev | cat -v
   ```
   Ask before going on when `tools/agent-dev` carries uncommitted changes, naming the files. Ask too when a listed commit has an author other than the user, or the user says a confined session wrote to this checkout. Then:
   ```bash
   tools/agent-dev/install.sh all check
   ```
   When a managed file differs, show the listed commits with the result and go on. A policy reported as `REFUSED by this version` ends that command's update: show the named line and offer to delete it first.

2. **Update.** Start it in the background, since four builds can outlast a foreground command:
   ```bash
   tools/agent-dev/install.sh all update
   ```
   For each command it installs the managed files, keeps the policy file, smoke-tests `help`, then rebuilds the image at the tool's newest release. The images share one base stage. The first build pulls Debian and rebuilds that stage under a new stamp, which takes minutes; the other three build on it. A failure in one command does not stop the next, and the last line names each that failed.

   When a permission rule blocks the command, do not reach the engine another way. Give the user the line to run: `! tools/agent-dev/install.sh all update`.

3. **Propose the policy merges, once for all commands.** While the builds run, diff each policy file that step 1 reported as `drift` against `tools/agent-dev/<command>.toml`. Skip a difference in comments alone. Sort the rest into two groups:
   - **Shipped changes the installed file lacks**: a new table or key, a renamed model pin, a new default domain. Propose these.
   - **The user's own choices**: added domains, mounts, another peer or model map. Name them in one line and leave them.

   Ask one question that covers every proposed merge, with each added egress domain by name. Edit only what the user approves. Then run `<command> access` for each edited file; it reads the policy, where the smoke test does not.

4. **Report.** One row per command: files changed, image rebuilt or failed, policy merged, kept or refused. Each build ends with an `image ready` line; read two facts from it:
   - **Release.** Show it beside the newest release a launcher fact was read on. A newer one is not a failure: say that no launcher fact was checked on it, and name `/upgrade-deps`.
   - **Base.** All four are equal after a run without a failure. When one differs, its image stands on other toolchains than the rest: say so, and name another `/install-dev` run. `<command> update` repeats its recorded base stamp, and `<command> update --all` takes a new one of its own.

   Quote a build failure verbatim. A running session keeps its old image until it is restarted. For a command installed for the first time, name its login step from its own install skill.

## What this skill does NOT do

- **Reset a policy file** — `install.sh <tool> reset-config` replaces one, on the user's word.
- **Move a pinned line** — the Debian, JDK and Node majors and the linters are pinned in the Dockerfile. A run installs the newest release within each line.
- **Change open-weight models, add optional hosts, or handle a login** — each command's own install skill covers these.
- **Install or update `claude-vm`** — that is `/install-claude-vm`. It carries copies of this folder's policy reader and Dockerfile, so it is due after a change to either.
- **Install the statusline** — that is `/install-harness-statusline`.
