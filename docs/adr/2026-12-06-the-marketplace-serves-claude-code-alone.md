# The Marketplace Serves Claude Code Alone

**Status:** Accepted

## Context

The marketplace publishes six plugins: one per stack for Claude Code and one per stack for Copilot CLI ([distribution channels](2026-06-14-distribution-channels.md)). The two sets are not held to the same proof.

The battery installs a Claude Code plugin with the real CLI and runs its setup. No step installs a Copilot plugin in Copilot CLI: its three plugins are checked for form alone. The eval bench measures Claude Code only.

A Copilot plugin is also the smaller product. It carries no hooks, so the handoff-log guard and the intake stop guard are absent there. Its agents and skills are the ones the copy channel installs.

The three Copilot plugins are 561 of the 1,155 files under `plugins/` and 7.6 of 15.5 MB. Every release restamps them, every faithfulness check compares them, and every scan of the published surface reads them.

## Options Considered

1. **Keep both sets and add a real Copilot install to the battery.** Rejected for now: it makes Copilot CLI a second tool the maintainer host and CI must carry, for an install path with no known user.
2. **Keep the Copilot plugins as they are.** Rejected: half of what the marketplace publishes stays unproven, and a consumer cannot tell the proven half from the other.
3. **Retire the Copilot plugins; Copilot CLI stays a supported tool on copy and manifest.** Chosen.

## Decision

**The marketplace publishes one plugin per stack, for Claude Code. Copilot CLI, OpenCode and Mistral Vibe are served by the copy and manifest channels.**

- **The registry row decides.** `harness/registry.py` marks Copilot as no plugin target. The packager renders three plugins, and its Copilot rewrite of the skill-path rule is removed.
- **A marketplace project is told.** The doctor warns, as `marketplace-tools`, when a marketplace project's `[harness] tools` name any tool other than Claude Code. No agents are installed for that tool there.
- **The way out is three steps.** The adoption guide states them for a project that installed a Copilot plugin: declare the copy channel, run `/materialize`, remove the plugin.
- **The door stays open.** A tool becomes a plugin target again by its registry row, once a real install of its plugin runs in the battery.

## Consequences

**Positive**

- One plugin, the Go one, is installed for real with the Claude Code CLI on a maintainer's machine before a release; the acceptance script installs the other two from its own copy.
- The published surface halves, to 594 files and 7.9 MB.
- One install form per tool: a plugin for Claude Code, `/materialize` for the others.

**Negative**

- A Copilot CLI project loses the install that needs no clone of the reference.
- A project with a Copilot plugin installed gets no further plugin update. Nothing tells it inside Copilot CLI; the changelog and the adoption guide do.
- The doctor warning reaches such a project only after it runs a doctor from a release that carries the check.

## Implementation

- `harness/registry.py`: the Copilot row's `plugin` flag.
- `harness/package-marketplace.py`: the Copilot skill-path rewrite removed; `plugins/` and `.claude-plugin/marketplace.json` regenerated with three entries.
- `harness/verify_harness/checks/sync.py`: the Copilot arm of the skill-reach check removed.
- `harness/core/scripts/agent-team/doctor.py`, the `doctor` skill: the `marketplace-tools` warning.
- `docs/adoption-guide.md` § Leaving a Copilot plugin; the README, the marketplace README and the setup skill name Claude Code alone.
- `CHANGELOG.md`: the removal and the warning.

## References

- [2026-06-14-distribution-channels](2026-06-14-distribution-channels.md) — the three channels and the plugin targets this decision narrows
- [2026-11-28-mistral-vibe-as-a-fourth-tool](2026-11-28-mistral-vibe-as-a-fourth-tool.md) — the earlier tool added without a plugin
