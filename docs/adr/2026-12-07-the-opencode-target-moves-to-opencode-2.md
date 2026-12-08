# The OpenCode Target Moves to OpenCode 2

**Status:** Accepted

## Context

Every OpenCode fact in the harness was read on the 1.x line of the npm package `opencode-ai`. The one dated measurement is 1.18.34 on 2026-10-06, and the `opencode-dev` image pins major line 1.

OpenCode 2 is a different package, `@opencode/cli`, first published on 2026-09-11. `opencode-ai` ends at 1.19.6 of 2026-11-17, whose notes offer the move to 2.0, and the `opencode-dev` image does not build on it. A project that installs OpenCode today gets 2.x. By 2026-12-04 the 2.x line had 55 releases, five of them with breaking changes.

Read from the 2.4.5 documentation and source, without a run:

- 2.x reads a 1.x agent file and a 1.x `opencode.json` through a translation it calls deprecated. The `.opencode/agents/` location, the `steps` cap, the model ids and the skill paths are unchanged.
- A file is read as one form. A file with `permissions` is native, and every key outside the native set is ignored with a warning in the log at each load. The native set has no place for a project's own key.
- `temperature` in an agent file has no effect. 2.x sets it on a model variant.
- The permission keys have new names (`shell`, `subagent`, `edit`) in an ordered list where the last match wins. An agent file's rules are applied after the project's and after the launcher's top-level rules.
- A path outside the project is allowed by default. 1.x asked.
- A subagent always runs in the background. The call returns at once with a session id, and the parent receives a message when the child goes idle. The parent may end its turn without waiting.
- One background server per user account serves every session. The documentation is not of one mind on whether it takes the environment of the process that starts it. A switch turns the shared service off.
- A 1.x plugin does not run. The 2.x plugin interface can deny a tool call before it runs. A hook that holds a session open, and a hook at session start, were not found.

## Options Considered

1. **Stay on 1.x and say so.** No work. The target cannot be installed fresh, and its dev image builds only on a pinned older release.
2. **Move to 2.x on the translated form.** Change the package and the keys 2.x ignores, and leave the rest in the 1.x form. The smallest change. The target then rests on a layer 2.x has already marked for removal, and carries keys nobody reads.
3. **Move to 2.x in its native form.** Every mirror head and the launcher's settings are rewritten in the 2.x names, and what 2.x does not use is removed.
4. **Retire the OpenCode target.** The copy and manifest channels would serve Copilot CLI and Mistral Vibe alone.

## Decision

Option 3. The target is written for OpenCode 2 alone; nothing of the 1.x form stays.

- **The package.** The `opencode-dev` image installs `@opencode/cli` on major line 2.
- **A server of its own.** The launcher switches the shared background service off before OpenCode starts. Each command then runs its own server.
- **The agent files are native.** Each mirror head carries `description`, `mode`, `model`, `steps` and an ordered `permissions` list in the 2.x action names: `shell`, `subagent`, `edit`. A mirror states its denials alone, and the battery fails an allow rule. Every agent starts from a policy that allows each action, and an agent file's rules apply last. An allow rule there would add nothing and would override a project's own denial. Skills, MCP tools and outside paths have no rule and rest on the 2.x default.
- **`temperature` leaves the mirrors.** 2.x reads it on a model variant alone, and no measurement rests on the two values in use.
- **`toolCallBudget` leaves the OpenCode mirrors.** The key is the harness's own, and a native file reports it at each load. A session without needless warnings outweighs the number an agent held its dispatch length against. The Vibe mirrors already go without it. The `steps` cap stays.
- **Paths outside the project follow the 2.x default.** A mirror states no rule for them: an agent file's rule would override the grants a product workspace writes for its members. A project that wants the question back adds one rule to its own config, which the guide shows.
- **The launcher's settings are native.** `providers` with `settings`, `modelID` per model, `update`, `share` and the title agent's model. `share` stays disabled: the 2.x config schema still carries the key.
- **The plugin seed goes.** It existed for a package 1.x fetched at start. 2.x makes one registry request at start, and the shipped allow-list carries the registry for the toolchains.
- **The wording.** The guide, the root rules file and the tool's README describe the target as built for OpenCode 2 from its documentation.
- **Selection stays with the terminal.** The launcher declares the terminal client's mouse capture off, as it does for Mistral Vibe.

## Consequences

**Positive**

- The target can be installed and built on the current OpenCode.
- The mirrors carry only keys OpenCode reads, in the form its documentation shows.
- The ledger write guard becomes buildable for OpenCode, on the 2.x pre-tool hook.

**Negative**

- A project on OpenCode 1 is not served from this release on. The native files load on 2.x alone.
- On OpenCode an agent reads and edits outside the project without a question, where 1.x asked. The dev container confines it; a session on the host is confined by the project's own rule or not at all.
- An action without a denial is allowed. Every connected MCP tool, code execution and image generation are open to each OpenCode agent, where its Claude Code file grants a named few. The browser is denied with the web tools. A rule that denies everything first would also override a product workspace's grants.
- No tool-call budget reaches an OpenCode agent, so its length check has no number to hold an estimate against. The turn cap is the one limit left, and the tool enforces it.
- 2.x changes fast: 55 releases in 12 weeks. A fact read at 2.4.5 can be wrong at the next release, and nothing but `update-research` notices.
- The stop guard stays unavailable on OpenCode: no documented hook holds a session open.
- The pipeline dispatches an agent, waits for its record, then routes. On OpenCode 2 the root may end its turn while the child still works. Nothing in the harness holds it, and only a run shows whether a slice completes.
- The inline `update` switch has no effect: 2.x reads it from the global config alone. The check runs at each start and the proxy refuses it.
- Two behaviours are unknown until a session shows them: whether the idle event can hold the root, and how the headless `--auto` flag meets a denied question.

## Not Decided

- A ledger write guard and a stop guard for OpenCode. Each needs the run's answers first.
- A model variant per tier, the 2.x home of sampling settings.

## Implementation

1. `tools/agent-dev/Dockerfile` and `agent_dev_profiles.py`: the package, the major line, the service switch, the native settings, no seed; their tests.
2. The 23 agent mirror heads, core and stacks; the battery's OpenCode vocabulary and required denials in the 2.x names.
3. `docs/cross-tool-strategy.md`: the rows the 2.x reading changed, with the version stamp; `docs/product-workspace.md`, `docs/open-weight-models.md` and the tool's README; the MCP skill text.
4. The `upgrade-deps` skill's pin table and the `install-opencode-dev` skill's report step.
5. A pipeline run on OpenCode 2, by hand.
