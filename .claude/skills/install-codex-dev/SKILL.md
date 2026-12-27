---
name: install-codex-dev
description: >-
  Install or update the codex-dev tooling — the codex-dev command, the shared
  agent-dev engine and its modules, the container Dockerfile, the open-weight
  preflight, and the default policy file with its egress allow-list — from this
  repo's tools/agent-dev/ into ~/.local/bin and ~/.config/codex-dev. Thin
  front-end for tools/agent-dev/install.sh codex: run its check mode to show
  drift, apply only on the user's approval. Use when the user asks to install
  codex-dev or to set up a confined Codex CLI. Examples: "install codex-dev",
  "set up the codex container", "update the codex launcher".
compatibility: claude-code
metadata:
  version: "1.0"
---

# install-codex-dev

The mechanics live in `tools/agent-dev/install.sh` (source of truth: this repo's `tools/agent-dev/`). The skill adds the approval gate: **never apply without the user's explicit OK.** It installs the `codex-dev` command only. `/install-claude-dev` installs `claude-dev`, `/install-opencode-dev` installs `opencode-dev` and `/install-vibe-dev` installs `vibe-dev`. No install touches another command's files, data directory or image.

## Process

1. **Detect drift.** Run from the repo root (the script reads sources relative to itself; if not in this repo, stop and say so):
   ```bash
   tools/agent-dev/install.sh codex check
   ```
   It prints one status per target: `identical`, `drift (N lines)`, or `missing`. The targets are the command (`~/.local/bin/codex-dev`), the managed files, and the one policy file the user owns (`codex-dev.toml`). The managed files are `agent-dev`, `host_path.sh`, `agent_dev.py`, `agent_dev_config.py`, `agent_dev_profiles.py`, `Dockerfile` and `open_weight_preflight.py`. The installer carries no migration path: it installs the current tool and nothing else.

2. **Show the table and get approval.** Present the drift; for drifted rows, offer the unified diff on request. Do NOT edit without explicit approval ("apply", "go ahead", "install"). If everything is `identical`, report that and stop.

3. **Apply:**
   ```bash
   tools/agent-dev/install.sh codex apply
   ```
   It installs the command and the managed files, keeps an existing `codex-dev.toml` untouched, and smoke-tests `codex-dev help`. The smoke test proves that the installed command runs and prints its help. It reads no policy: `help` answers before any config is read. A smoke-test failure exits non-zero: do not declare success; report the exact output.

4. **Handle policy drift.** `apply` never overwrites `codex-dev.toml`, so a drifted config stays drifted. Show the diff and offer to merge the additions into the installed file; edit it only with the user's approval. `install.sh codex reset-config` replaces it with the shipped version and keeps the old one as `.bak`. Offer it only when the user wants to discard their policy, never as the fix for a small merge.

   A config carrying a table or key this version does not read is refused by name at launch, not ignored. That includes an `[open-weight]` table, which this tool has no setting for. `check` reads the installed policy and reports that case as `REFUSED by this version`. Raise it BEFORE applying: a refused policy smoke-tests green, so `apply` reports success over it. After an apply, `codex-dev access` is the check that reads the policy. The fix is to delete the named line, never to widen the reader.

5. **Add an optional OpenAI host, only when asked.** The shipped allow-list carries `chatgpt.com` and `auth.openai.com`, the two hosts a session with a ChatGPT login cannot work without. Four more entries sit in the file as commented lines, each with its reason: `api.openai.com` for an API-key login, the two intake hosts for analytics and feedback, and the suffix `.oaiusercontent.com`. The owner's sessions of 2026-12-12 were refused at that suffix and carried on; what they asked for there is unknown. Uncomment one only when the user names the feature that needs it. Never add a host unasked. The list is read from the Codex 0.177.3 source. Sessions on 2026-12-12 and one headless eval session on 2026-12-13 worked with the two shipped hosts; the commented entries are unconfirmed. After the user's first session, `codex-dev access` shows what was refused; propose a host from that record by name and with its reason, and write it only on approval. `[telemetry] enabled` lifts the analytics and feedback declarations; change that key only on the user's word.

6. **Report.** State what changed and the smoke-test result. Name the next steps that are NOT this skill's job: `codex-dev build` for the image build, `codex-dev update` after a Dockerfile change, and `codex-dev login --device-auth` once, for every project. The device login is a beta that the ChatGPT account or workspace must enable, and the browser login cannot complete inside the container. The login is one file, `~/.config/codex-dev/auth/auth.json`: a ChatGPT account login with an OAuth access and refresh token. Every command of every codex-dev session, in any project, can read it. Relay that before the user starts a session in an unfamiliar repository. A project that holds a login from before hands it over at its next launch, and the launcher says so. `codex-dev logout` removes the login file of every project; Codex attempts the revocation, and a session still open in another project may write the login back. Neither cleanup form removes the login. The host's own Codex login is never mounted, read or written. The launcher starts Codex with its own sandbox off and approvals on request; `--yolo` passes through and replaces that. `codex-dev --ow` refuses to launch: no request shape is admitted for Codex. `codex-dev exec` waits on a stdin that is not a terminal, so a scripted run adds `< /dev/null`. The image stage installs the newest `@openai/codex` release from the npm registry as the unprivileged account, with package scripts off; `CODEX_DEV_CODEX_VERSION` names one release or a minor line. The build fails when the installed release refuses a flag the launcher passes. Report a build failure verbatim. Say plainly what is observed. The owner built the image and completed one device login on 2026-12-12. Five headless eval sessions ran in new projects on that login on 2026-12-13. Nothing else is observed. Every Codex fact in the tooling is read from Codex 0.177.3 (2026-12-12). Relay the checks from `tools/agent-dev/README.md` § The first confined session, in their order.

## What this skill does NOT do

- **Build or update the image** — that is `codex-dev build` / `codex-dev update`; builds take minutes and the user runs them when ready.
- **Run the container** — the user runs `codex-dev` from a project directory.
- **Handle a login or an API key** — the user runs `codex-dev login --device-auth` once. The skill never asks for, reads or writes a credential, and the host's own Codex home is never read.
- **Edit the allow-list unasked** — `[egress] allow` in `codex-dev.toml` is the user's egress policy.
- **Enable an open-weight peer** — `codex-dev` offers none, and the reader refuses an `[open-weight]` table.
- **Make Codex a harness target** — `codex-dev` confines the Codex CLI and nothing more.
- **Touch claude-dev, opencode-dev or vibe-dev** — those are `/install-claude-dev`, `/install-opencode-dev` and `/install-vibe-dev`.
- **Uninstall** — the user deletes `~/.local/bin/codex-dev` and `~/.config/codex-dev/` manually.
- **Pull from upstream** — the source of truth is this repo.
- **Survive across machines** — the install targets are per-machine; run once per machine.
