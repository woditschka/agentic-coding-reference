# vibe-dev Holds One Key for Every Project

**Status:** Accepted

## Context

[ADR 2026-11-28](2026-11-28-mistral-vibe-as-a-fourth-tool.md) made `vibe-dev` the third container launcher and kept its API key per project. The key sat in `~/.vibe/.env` inside each project's private shadow, entered once per project with `vibe-dev --setup`. The record listed the key file under "never shared".

The reason given was a hostile project. A trusted project's hooks and MCP servers run at startup and can read the key of the session they run in.

Three facts weigh against the per-project key:

- **One operator has one key.** An operator who sets up every project types the same key into each. A hostile project among them reads that key under either design.
- **The cost is a login per project.** A scratch copy for one run needs its own setup, and the key is tied to the project's path.
- **The host tool shares more.** The host `vibe` keeps one key for every project and runs with no container. `claude-dev` shares one login directory read-write across projects ([ADR 2026-07-16](2026-07-16-confined-agent-tools.md)).

What the per-project shadow does protect is integrity. Vibe reads proxy settings from the same `.env` file. A shared, writable `~/.vibe` would let one project replace the key or plant a setting for every other project.

Two facts about Vibe, read from its 3.2.0 source, shape the answer. Vibe reads its key from `MISTRAL_API_KEY`. A value in the process environment wins over the `.env` file.

## Options Considered

1. **Keep one key per project.** Rejected: it costs a login per project and protects no secret when the key is the same everywhere.
2. **Share `~/.vibe/.env` across projects, read-write.** Rejected: one project could replace the key or plant proxy settings for all.
3. **Mount one key file read-only into each shadow.** Rejected: the file sits beside settings Vibe writes, and a mount is one more path into the container.
4. **Read the host `vibe` tool's own Keychain item.** Rejected: it ties the launcher to Vibe's internal item name, and it rules out a dedicated key for confined sessions.
5. **Have the proxy hold the key and add the header.** Not taken now: the session would never see the key. It needs TLS origination in the proxy and a check of every path Vibe calls.
6. **The launcher holds one key on the host and passes it to the tool at each launch.** Chosen.

## Decision

**`vibe-dev` holds one Mistral API key for every project and passes it to the tool in its environment.**

- **`vibe-dev key` stores it.** The verb names the page a key is created on, <https://chat.mistral.ai/code/extensions?focus=key>. The key is typed at a hidden prompt. Where the macOS `security` tool exists it goes to the Keychain as service `vibe-dev`, account `mistral-api-key`. Elsewhere it goes to the owner-only file `~/.config/vibe-dev/auth/mistral-api-key`. `vibe-dev key --forget` removes both.
- **Each launch passes it by name.** The one `docker exec` that starts Vibe carries `-e MISTRAL_API_KEY`, and the value sits in that command's environment. It appears in no argument, no mount and no container configuration. A Docker daemon run with debug logging may record the request that carries it.
- **The host's own login is never the source.** A host `MISTRAL_API_KEY` is not forwarded, the host's `~/.vibe/.env` is not mounted, and the Keychain item is the launcher's own.
- **A project's own key wins.** `vibe-dev --setup` still stores a key in a project's shadow. The launcher passes its held key only when that shadow's `.env` names none.
- **A project key that keeps the held key out is named.** A replaced or revoked project key fails in that project while the held key works elsewhere. After storing, `vibe-dev key` lists each project that holds its own key and removes those keys on a yes. Without a terminal it removes nothing. `vibe-dev key --forget-project` removes the current project's key and keeps the file's other lines. A launch with both keys present says the project's own is in use.
- **A session on a peer gets no key.** `--ow` is unchanged.
- **The shadow of `~/.vibe` stays per project.** Nothing shared is writable, so no session can replace the key or plant a setting for another project.
- **`vibe-dev access` names the key's source** and never reads the key. A launch with no key stored says how to store one.
- **The profile carries the four facts.** `key_env`, `key_account`, `key_project_file` and `key_url` are empty for the two tools that keep their own login.

This replaces one line of ADR 2026-11-28: the key file is no longer per project by default. The rest of that record's sharing rules stand.

## Consequences

**Positive**

- One key entry serves every project, a scratch copy included.
- On macOS the key is encrypted at rest and stays out of backups of the home directory.
- The integrity the per-project shadow gave is kept in full.

**Negative**

- Every project's session runs with the same key, trusted folder or not. The key is in the tool's environment, so every command the session runs can read it: a build, a test suite, a hook. A hostile project can use it or send it to any allow-listed host. A dedicated key with a spending limit bounds the cost, and revoking it ends the exposure.
- The consent step is gone. A fresh clone held no key until the operator ran the setup there. Now the first session in any directory runs with the key.
- A Keychain item is no fence against the operator's own processes: any of them can ask the `security` tool for it.
- A locked Keychain, as in a remote shell, yields no key. The session then starts without one, with a warning.
- The engine finds `security` on the path, as it finds `docker`. A program of that name in a path directory a project can write would run on the host and be handed the key.
- The file store keeps the key in plain text, owner-only. A file whose mode grants anyone else is refused and named, never used.
- The launcher reads the shadow's `.env` with one pattern, narrower than Vibe's own parser. A key line the pattern misses leaves the held key in the environment, where it wins over the project's own with no message. A file that names the key twice, the second time empty, starts the session with none.
- Whether Vibe copies a key from its environment into the shadow's `.env` is untraced. If it does, that project keeps the copy after the held key is replaced. The next `vibe-dev key` names that project.
- A project that holds its own key on purpose gets the launch line at every start while a held key exists.
- The removal edits a file the session can write. The launcher moves the file out of the shadow, writes the kept lines in a directory only the host reaches, and renames them back. A link planted there is never read or written through, and a link at the key file names no key.
- A typed key in the file store was exercised through a pseudo-terminal in the suite, and a real Keychain through a stand-in tool. The first launch on a real Keychain is by hand.

## Implementation

- `tools/agent-dev/agent-dev` — the `key` verb, the store lookup, the source rule and the `docker exec` environment.
- `tools/agent-dev/agent_dev_profiles.py` — the four `key_*` fields and the Vibe hint.
- `tools/agent-dev/vibe-dev`, `README.md`, `vibe-dev.toml` — the usage text and the sharing rules.
- `tools/agent-dev/tests/test_vibe_launcher.py` — the plan, the verb and the launch cases.
- `docs/adoption-guide.md`, `.claude/skills/install-vibe-dev/SKILL.md` — the setup step.
