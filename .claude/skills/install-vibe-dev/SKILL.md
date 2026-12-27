---
name: install-vibe-dev
description: >-
  Install or update the vibe-dev tooling — the vibe-dev command, the shared
  agent-dev engine and its modules, the container Dockerfile, the open-weight
  preflight, and the default policy file with its egress allow-list — from this
  repo's tools/agent-dev/ into ~/.local/bin and ~/.config/vibe-dev. Thin
  front-end for tools/agent-dev/install.sh vibe: run its check mode to show
  drift, apply only on the user's approval. Use when the user asks to install
  vibe-dev or to set up a confined Mistral Vibe. Examples: "install vibe-dev",
  "set up the vibe container", "update the vibe launcher".
compatibility: claude-code
metadata:
  version: "1.0"
---

# install-vibe-dev

The mechanics live in `tools/agent-dev/install.sh` (source of truth: this repo's `tools/agent-dev/`). The skill adds the approval gate: **never apply without the user's explicit OK.** It installs the `vibe-dev` command only. `/install-claude-dev` installs `claude-dev`, `/install-opencode-dev` installs `opencode-dev` and `/install-codex-dev` installs `codex-dev`. No install touches another command's files, data directory or image.

## Process

1. **Detect drift.** Run from the repo root (the script reads sources relative to itself; if not in this repo, stop and say so):
   ```bash
   tools/agent-dev/install.sh vibe check
   ```
   It prints one status per target: `identical`, `drift (N lines)`, or `missing`. The targets are the command (`~/.local/bin/vibe-dev`), the managed files, and the one policy file the user owns (`vibe-dev.toml`). The managed files are `agent-dev`, `host_path.sh`, `agent_dev.py`, `agent_dev_config.py`, `agent_dev_profiles.py`, `Dockerfile` and `open_weight_preflight.py`. The installer carries no migration path: it installs the current tool and nothing else.

2. **Show the table and get approval.** Present the drift; for drifted rows, offer the unified diff on request. Do NOT edit without explicit approval ("apply", "go ahead", "install"). If everything is `identical`, report that and stop.

3. **Apply:**
   ```bash
   tools/agent-dev/install.sh vibe apply
   ```
   It installs the command and the managed files, keeps an existing `vibe-dev.toml` untouched, and smoke-tests `vibe-dev help`. The smoke test proves that the installed command runs and prints its help. It reads no policy: `help` answers before any config is read. A smoke-test failure exits non-zero: do not declare success; report the exact output.

4. **Handle policy drift.** `apply` never overwrites `vibe-dev.toml`, so a drifted config stays drifted. Show the diff and offer to merge the additions into the installed file; edit it only with the user's approval. `install.sh vibe reset-config` replaces it with the shipped version and keeps the old one as `.bak`. Offer it only when the user wants to discard their policy, never as the fix for a small merge.

   A config carrying a table or key this version does not read is refused by name at launch, not ignored. `check` reads the installed policy and reports that case as `REFUSED by this version`. Raise it BEFORE applying: a refused policy smoke-tests green, so `apply` reports success over it. After an apply, `vibe-dev access` is the check that reads the policy. The fix is to delete the named line, never to widen the reader.

5. **Add an optional Mistral host, only when asked.** The shipped allow-list carries `api.mistral.ai`, the one host a session cannot work without. Three more Mistral hosts sit in the file as commented lines, each with its reason. Uncomment one only when the user names the feature that needs it. Never add a host unasked, and never paste in a list of names a session was observed requesting. Vibe's usage telemetry posts to `api.mistral.ai` itself, so `[telemetry] enabled` is its only switch. Change that key only on the user's word.

6. **Change the open-weight models, only when asked.** The shipped `vibe-dev.toml` enables `[open-weight]` for the Ollama daemon on this machine. It maps the one alias the harness's Vibe agents pin, `mistral-5-flash`, to a GLM cloud tag, so `--ow` works once the daemon is signed in (`ollama signin`). Before the user's first `--ow` run, relay the cloud-tag limit from `tools/agent-dev/README.md` § The reverse port. `apply` keeps an installed policy that has no `[open-weight]` table, so offer to merge the table in. `[open-weight.models]` is a Vibe model alias → the tag the peer serves. The shipped `vibe-dev.toml` documents the table. When the user asks for other models, read what the daemon has:
   ```bash
   ollama list
   ```
   Propose a map from that listing, one tag per alias. A cloud tag (`:cloud`) is served on demand and need not be listed, so take one from the user on their word. The peer need not be Ollama: any server that answers `POST /v1/chat/completions` in plain HTTP with no key works. Read from the 3.1.5 source, not observed: Vibe expects token usage in streamed replies. The root session runs as the first mapping unless `[open-weight] model` names another key. Edit the table only on approval. Then `vibe-dev access --ow` prints the plan, and the launch's own preflight re-checks the map against the peer.

7. **Report.** State what changed and the smoke-test result. Name the next steps that are NOT this skill's job: `vibe-dev build` for the image build, `vibe-dev update` after a Dockerfile change, and `vibe-dev key` once, for every project. `vibe-dev key` lists each project that holds its own key and asks before removing those keys; `vibe-dev key --forget-project` removes the current project's. The launcher trusts no folder: Vibe asks once per project before it loads `.vibe/` content, and a headless `-p` run needs `--trust`. Every command a session runs can read the key it runs with, the one key held for every project. Relay that before the user starts a session in an unfamiliar repository. A launch with no key stored says so. The session history lives in that project's private `~/.vibe` shadow, and a `--ow` launch uses a separate one and gets no key. The image stage installs the newest `mistral-vibe` 3.x release from PyPI as the unprivileged account; `VIBE_DEV_VIBE_VERSION` names one release, a major line or `latest`. The build fails when the installed release no longer defines a setting the launcher declares. Report a build failure verbatim. Say that one slice has run end to end on Mistral Vibe and one eval task passed in three of three local runs, and name its known gaps in `docs/cross-tool-strategy.md` § Mistral Vibe Known Gaps. Relay the by-hand checks from `tools/agent-dev/README.md` § vibe-dev. Of those checks, the local-model session, `cleanup --all` and the terminal copy have not been run, and the `/config` check is not recorded.

## What this skill does NOT do

- **Build or update the image** — that is `vibe-dev build` / `vibe-dev update`; builds take minutes and the user runs them when ready.
- **Run the container** — the user runs `vibe-dev` from a project directory.
- **Handle an API key** — the user types the key into `vibe-dev key` at a hidden prompt. The skill never asks for, reads or writes one, and the host's own Vibe login is never read.
- **Edit the allow-list unasked** — `[egress] allow` in `vibe-dev.toml` is the user's egress policy.
- **Choose an open-weight peer** — `[open-weight] peer` in `vibe-dev.toml` names the model server `vibe-dev --ow` runs on; the shipped file sets it to this machine's Ollama daemon. Step 6 proposes another model map on request; changing the peer is the user's policy and is never written unasked.
- **Touch claude-dev, opencode-dev or codex-dev** — those are `/install-claude-dev`, `/install-opencode-dev` and `/install-codex-dev`.
- **Uninstall** — the user deletes `~/.local/bin/vibe-dev` and `~/.config/vibe-dev/` manually.
- **Pull from upstream** — the source of truth is this repo.
- **Survive across machines** — the install targets are per-machine; run once per machine.
