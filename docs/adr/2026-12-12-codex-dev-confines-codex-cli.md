# codex-dev Confines the Codex CLI

**Status:** Accepted (the install floats on the newest release by the 2026-12-18 amendment)

> Amendment 2026-12-18: the image installs the newest `@openai/codex` release by default, in place of the minor line `0.177`, by the owner's decision. Six days after the read, upstream stood at 0.179.0, two minor lines on. The build's version run now passes the three flags the launcher adds to every session, and Codex refuses an option or a value it does not know, so a release that drops one never becomes an image. A settings key and a flag that changes its meaning are not caught; `--strict-config` names a refused key at a launch. `CODEX_DEV_CODEX_VERSION` still holds one release or one minor line. The launcher's facts were re-read on the 0.179.0 source: the flag definitions and the system config loader are unchanged from 0.177.3. This overrides § Install and version and the consequence that names a bump per Codex minor.

## Context

[ADR 2026-07-16](2026-07-16-confined-agent-tools.md) holds the confinement in one engine and states that a further tool is a profile. Three commands run on it: `claude-dev`, `opencode-dev` and `vibe-dev`. OpenAI's Codex CLI is the fourth agent tool an operator of this reference runs on a host with reduced approvals.

Codex was read at release 0.177.3 on 2026-12-12: its source at the tag, its help text and its documentation. Five host sessions of that release were observed the same day. Nothing about Codex inside a container has been observed, and nobody has built an image that carries it.

Six facts from that read shape the launcher:

- **One home holds everything.** `~/.codex` carries the login (`auth.json`), the user config with each project's trust answer, hooks, rules, skills, plugins and one session store for every project. Codex replaces `auth.json` and `config.toml` by a rename.
- **No inline settings channel.** Codex reads no settings variable, and its `-c` override flag is deprecated. A system config layer exists at `/etc/codex/config.toml`, below the user file.
- **The sandbox needs a user namespace.** On Linux it is bubblewrap with a seccomp filter. The session container's flags refused that to bubblewrap in the 2026-07-29 measurement, which did not use Codex. Codex's documentation names full access as the configuration when a container is the boundary.
- **Login is interactive.** The browser flow calls back to a loopback port. A device flow exists as a beta an account or workspace enables. An API key in the environment authenticates `codex exec` and not the terminal client.
- **A shared background server.** The terminal client starts or joins one server per user, which can update itself.
- **The Responses API alone.** Codex 0.177.3 does not speak `/v1/chat/completions`, the path the reverse port admits for two tools.

Codex is a 0.x tool. Four stable releases carry the date 2026-12-11.

## Options Considered

1. **No launcher: run Codex on the host with its own sandbox.** Rejected: the host sandbox is the vendor's, per command, with no egress allow-list and no log outside the session.
2. **A confinement tool and a harness target in one change.** Rejected: the target is its own decision with its own record. The launcher must not wait for it or depend on it.
3. **Mount or copy the host's `auth.json`.** Declined: a read-only mount fails on Codex's rename, and a refresh inside may rotate the token the host holds. That is a write to host state by side effect.
4. **A launcher-held API key, passed in the environment.** Not taken now. The engine's key store exists, but an environment key covers `codex exec` alone. API billing is not the operator's plan. Recorded as the next credential step.
5. **A key-holding forwarder beside the proxy.** Not taken now: the session would never hold the key. It needs TLS origination and a measured list of every path Codex calls. Recorded as the design that removes the key from the session.
6. **Settings through a profile file and `-p`.** Rejected: it needs no engine change, but it collides with an operator's own `-p` and outranks the user file.
7. **Enforce settings through `/etc/codex/requirements.toml`.** Not taken now: defaults through the system layer match the Vibe precedent, and the allow-list backs every key the launcher writes.
8. **Follow `latest`, or the standalone installer.** Rejected: several releases a day and a 0.x number make `latest` an unread build. The installer is a script fetched and run in one step, which the battery's tripwire refuses.
9. **Ship `--ow` with a `/v1/responses` shape now.** Rejected: what Codex sends to a keyless peer is unobserved. An untested shape on the reverse port is a guess in a security rule.
10. **A profile on the existing engine, with a login inside the launcher's data, the sandbox off, approvals on request and no `--ow`.** Chosen.

## Decision

**`codex-dev` is a fourth command on the agent-dev engine. It confines the Codex CLI and makes no claim about Codex as a harness target.**

Each line but the credential follows the recommendation of the 2026-12-12 research.

- **Scope.** A confinement tool only. The harness target is a separate change, and this launcher does not depend on it.
- **Credential.** One login serves every project: `codex-dev login --device-auth` passes through, once. The file is `auth/auth.json` in the launcher's data, and each project's `~/.codex` shadow reaches it through a symlink. The host's Codex home is never mounted, read or written. A launcher-held key and a key-holding forwarder are later options; the host's `auth.json` is declined.
  - *Why one login:* a login per project, in each shadow, asks again in every new project. The owner found that cumbersome and decided on one shared login.
  - *Why a symlink and not a copy at start and back at exit:* the facts are read from the source of 0.177.3. Codex resolves a symlinked `auth.json`, renames the replacement beside the target, and locks beside the target. Two open sessions then read one file. Two copies would each refresh on their own, and a rotated refresh token would end the other session's login.
  - *What it costs:* every session of any project can read, replace or delete the one login. A login per project did not keep the account from a session either, since each copy was the same account.
  - *Untrusted files:* the launcher follows no link in the shadow or the shared directory. It takes a regular file of at most 1 MiB that parses as a JSON object, and prints nothing it read. A directory a session planted at either path is removed whatever modes it holds.
  - *A killed launcher:* its exit step does not run. At the next start a project's login that is newer than the shared one replaces it. A sign-out is not carried over and is repeated.
  - *One use of the credential directory:* a profile that holds a key for every project cannot also link a login; the profile module refuses it.
- **Install and version.** `@openai/codex` from the npm registry, held to one minor line, `0.177`. That is a range and not a pin: a later 0.177.x installs at the next build. The stage installs as the unprivileged account with package scripts off, takes the line as a build argument, and runs `codex --version`.
- **Inner sandbox.** Off: `--sandbox danger-full-access`. The container is the boundary. This is unmeasured for Codex.
- **Posture.** The default is `--sandbox danger-full-access --ask-for-approval on-request`, with `approvals_reviewer = "auto_review"` in the settings. A passed sandbox mode or approval policy replaces its own half, and `--yolo` replaces both. Whether the reviewer sees any request under full access is unobserved.
- **Settings delivery.** A rendered TOML file mounted read-only at `/etc/codex/config.toml`. This is the one engine change: a profile names a mount path, a third delivery beside the argv flag and the environment variable. No `requirements.toml`.
- **Settings content.** The update check off, the file credential store, analytics and feedback off, the daemon's auto-start and updater off, and the reviewer. `--no-daemon` rides in argv.
- **Telemetry.** The policy file's `[telemetry]` switch lifts the analytics and feedback keys. A profile can read that table without an environment declaration.
- **Open-weight.** No `[open-weight]` table ships, `--ow` refuses to launch, and the reader refuses the table for this tool.
- **Hosts.** `chatgpt.com` and `auth.openai.com` are mandatory. Four more sit in the policy as commented lines, and four are named as left off. One of the commented entries is `.oaiusercontent.com`: the owner's sessions of 2026-12-12 were refused there with 403 and carried on. It stays off the list, since what was asked for is unknown and the suffix serves uploaded content.
- **State.** `~/.codex` is a per-project shadow with three read-only shares: `AGENTS.md`, `hooks.json` and `themes`. `~/.agents` is a per-run shadow that shares `skills`. Nothing shares read-write. Both paths are fenced.
- **Terminal.** No declaration. `--no-alt-screen` is a documented pass-through.

Eleven further choices were made while building, with no recommendation behind them.

- **`--ow` refusal is a profile fact.** A profile with no request shape refuses the flag in the engine, with its own message, before the policy table is looked at.
- **The table is refused by name.** An `[open-weight]` table in `codex-dev.toml` stops the launch, since a table that does nothing would read as policy.
- **`--no-daemon` rides in the profile's prepare step.** It stays in front of the arguments when a passed flag replaces the permission default.
- **`/etc/codex` is root-owned in the image.** A session cannot add a file beside the mounted document.
- **The settings file is mode 0600** in the run directory only the operator reads.
- **The engine warns for one mandatory host.** `chatgpt.com` is the profile's mandatory host; `auth.openai.com` is mandatory in the policy file's wording alone.
- **A lifted telemetry switch omits both tables.** Codex then follows its own settings; the launcher never writes `enabled = true`.
- **The two posture defaults are replaced one at a time.** A passed `-a` keeps the sandbox default, and a passed `-s` keeps the approval default. `--approve-for-me` and the bypass flag replace both. The engine's records carry the index of their choice, for every tool.
- **Override detection stops at the first `--` among the tool's arguments.** A command or a prompt after it drops no default. The rule is the engine's, so it holds for `claude-dev` too, which had the same flaw.
- **`skills` and `rules` under `~/.codex` are not shared.** Read from the source of 0.177.3, Codex installs its bundled skills into `skills/.system` at startup and appends to `rules/default.rules` on an "always allow" answer. A read-only mount fails both writes. The startup failure is logged and survived by that source, but nothing has observed it. Keeping both directories in the shadow is the option that cannot break a launch. Its cost: host skills reach a session through `~/.agents/skills` only, and host rules do not cross.
- **`codex-dev queue` fails.** Codex refuses `queue` under `--no-daemon`, which every launch adds.

## Consequences

**Positive**

- An operator runs Codex behind the same proxy, allow-list, log and fences as the other three tools.
- The host's Codex login and config never cross, in either direction.
- A further tool with a fixed settings path needs no engine change.

**Negative**

- Two things are observed by the owner on 2026-12-12: the image builds, and a device login completes through the proxy. On 2026-12-13 five headless `exec` sessions in new projects ran on that one login. The mounted settings, the allow-list and two sessions at once are read from source.
- The device login must be enabled on the account. `codex-dev logout` in one project removes the login file of every project. Codex attempts the revocation, and a session still open elsewhere may write the login back.
- Every command of every session, in any project, can read the one login of every project. `chatgpt.com` is a broad upload origin for a signed-in account.
- The settings are defaults. The user file in the session-writable shadow outranks them, so a session can turn analytics back on. The allow-list is the backstop.
- If the reviewer is never asked under full access, the default posture is unattended in effect.
- Skills and rules kept under the host's `~/.codex` alone are not visible inside.
- A bump per Codex minor: the `upgrade-deps` skill re-reads six facts on each new line.
- `--ow` is absent for this tool.
- The first-run hint prints only while the shadow is empty, and a shared host name fills it on the first command.

## What the First Confined Session Must Settle

- **X6, the inner sandbox.** A container with `cap-drop=ALL`, `no-new-privileges` and the default seccomp profile runs `codex sandbox -- /bin/echo sandbox-ok`, then again with `seccomp=unconfined`. A sandbox that starts under the shipped flags re-opens the sandbox decision, because Codex's sandbox also blocks command network access.
- **X7, the reviewer.** A session under the default posture is asked to run `curl https://example.com` and to delete a file. A reviewer that is never consulted makes the default unattended, and its name in the documentation changes to say so.
- **The allow-list.** Partly observed on 2026-12-12: the two mandatory hosts answered. `codex-dev access` after a working session lists every refused host. Each one a session needs joins the policy by name, with its reason.
- **The shared login.** A second project starts without a login of its own, and two sessions open at once both keep working across a token refresh. The device login itself completed for the owner on 2026-12-12. Headless sessions in new projects ran on it on 2026-12-13; two sessions at once remain unobserved.
- **The writes into the shadow.** The first session shows that the startup install of `skills/.system` succeeds in the shadow and that an "always allow" rule persists there.
- **X8 and X9, before `--ow`.** A host run against Ollama shows whether an open-weight model completes a tool call. A listener on a local port shows the request line and headers a keyless provider receives.

The checks, as commands and in order, are in `tools/agent-dev/README.md` § The first confined session.

## Implementation

- `tools/agent-dev/agent_dev_profiles.py`: the `CODEX` profile, its settings renderer, two profile fields, `settings_mount` and `telemetry_in_settings`, and the permission default as a list of choices.
- `tools/agent-dev/agent-dev`: the mounted settings delivery, its row in `access`, and the refusal of `--ow` for a profile with no request shape. The posture is injected per choice, from the options ahead of the first `--`.
- `tools/agent-dev/agent_dev.py`: the telemetry read, the refusal of an `[open-weight]` table for such a profile, and the `login-link` verb that keeps one login file.
- `tools/agent-dev/codex-dev`, `codex-dev.toml`, `Dockerfile`, `install.sh`: the command, the policy, the `codex` stage and the installer arm.
- `tools/agent-dev/tests/test_codex_launcher.py` and rows in the profile, verb, installer and hardening suites.
- `tools/agent-dev/README.md` § codex-dev, `.claude/skills/install-codex-dev/SKILL.md`, and the `upgrade-deps` row.
