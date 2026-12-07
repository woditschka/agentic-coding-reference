---
name: doctor
description: >-
  Deterministic, blocking validation of the project's docs/ brief against the
  harness-project API: roster existence, required sections, data slots, naming
  conventions, channel invariants, the reviewer roster, and the single rules
  file. Load when onboarding
  a project, after a harness upgrade, or before starting pipeline work.
  Model-free, CI-runnable.
compatibility: claude-code, github-copilot, opencode, mistral-vibe
metadata:
  version: "1.0"
  author: team
---

## What the doctor is

The harness reads the project's `docs/` folder as its brief. The doctor is the blocking validator of that contract: a deterministic stdlib script, no model involved, same verdict in CI as in a session. It checks the machine-checkable subset of the harness-project API. Judgment checks (rationale quality, contradictions, enforceability) belong to the `audit-docs` skill, not here.

## Layout

The doctor's engine, manifest, and tests live in the project-side `scripts/agent-team/` directory, beside `handoff.py` and `grading.py`; this skill holds the instructions and the brief templates. Keeping the engine there means it resolves at a project-relative path under every channel. That includes marketplace, where the skill itself ships in the plugin cache.

| File | Role |
|------|------|
| `scripts/agent-team/doctor.py` | The engine. Stdlib only, Python 3.11+. Project-side, like every harness engine. |
| `scripts/agent-team/doctor-expectations.toml` | The manifest: roster, required sections, slots, patterns. Harness-owned; consumers never edit it. |
| `scripts/agent-team/tests/test_doctor.py` | The suite: one class per check subject, and an anchor test proving a freshly materialized project passes. |
| `templates/` | One template per roster file (in this skill). Defaults are complete house-style documents; stubs are structure-only. A stack's `<brief>.realization.md` beside them is the body init writes into that brief's `## Language Realization` section; a stack without one leaves the section to the owner. |

## Running

```bash
python3 scripts/agent-team/doctor.py check
python3 scripts/agent-team/doctor.py check --project-root /path/to/project --json
```

On the marketplace channel, add `--plugin-version-date <plugin-root>/VERSION-DATE` — Claude Code expands the plugin root as `${CLAUDE_PLUGIN_ROOT}`. The doctor compares the plugin's bundled release date to the AGENTS.md harness stamp. A mismatch reports an advisory `WARN version-skew` naming the stale side — typically a plugin update without the marketplace-setup re-run. WARN never changes the exit code.

Exit 0: all checks pass. Exit 1: at least one failure, each printed as `FAIL <check>: <detail>`. Exit 2: doctor misconfiguration (bad manifest path, unparseable manifest).

## What it checks

1. **Project data** — `scripts/layout.toml` declares a `[harness]` table with `channel` (`copy`, `manifest`, or `marketplace`) and a `spec_version` matching the manifest.
2. **Roster existence** — all seven brief files exist.
3. **Required sections** — exact `##` headings per the manifest.
4. **Slots** — required data inside sections (the numeric pyramid shares).
5. **ADR conventions** — `docs/adr/README.md` exists; entries match `YYYY-MM-DD-kebab.md`.
6. **Cross-doc** — every REQ-ID cited in `docs/system-design.md` is defined in `docs/prd.md`.
7. **Doc word budgets** — `docs/prd.md` and `docs/system-design.md` stay under a word ceiling (default 18000 / 12000), overridable per project in `scripts/layout.toml` `[harness]` (`prd_max_words`, `system_design_max_words`). Words, not lines: under the no-hard-wrap writing standard a paragraph is one line, so a line count is blind to prose bloat. A project with genuine scale raises the ceiling deliberately — a recorded, reviewable edit, never silent drift. The ceiling is a backstop; the per-contract discipline in `document-writing` is the primary lever.
8. **Field tables** — `docs/system-design.md` carries no field/parameter table headers. Source is authoritative for field lists; a table that mirrors a struct rots when the code changes (the prose form of the same violation is the `doc-reviewer`'s catch, not the doctor's).
9. **Requirement acceptance** — every REQ-ID in `docs/prd.md` appears in at least one Markdown list item. The PRD is narrative prose tagged inline with `[REQ-XX-NNN]`; the bounded, testable contract is the requirement's "Done when" acceptance bullet. A requirement that lives only in prose has no bar for the fresh-eyes reviewer to judge against.
10. **Handbook references** — no roster file references a harness-owned document; the brief stays self-sufficient.
11. **Handbook documents absent** — the project's `docs/` carries no harness-owned handbook document (the manifest denylist); their content ships with the harness, and `/materialize` proposes removing a migrated copy.
12. **Channel invariants** — on the manifest and marketplace channels, no harness runtime files are tracked by git.
13. **Reviewer roster** — the four-reviewer floor (code-quality, test, security, doc) has an agent body in every declared tool surface, and each `extra_reviewers` entry in `[harness]` is named `*-reviewer`, present in every declared surface, listed in `extensions`, and carries the dispatch-event tokens (`dispatch-start`, `review-workflow`) — without the stanza, truncation detection is blind to that reviewer. A `*-reviewer` body present but undeclared fails — it would silently never gate. An absent `[harness] tools` key means the surfaces on disk; a malformed value fails by name. On the marketplace channel the floor check is skipped (those bodies ship in the plugin); extras are project-owned, so their checks and the drift scan still run.
14. **Reviewer fresh-eyes** — no reviewer body in the tree instructs reading the implementer's working memory: the retired `implementation-plan` file (with or without `.md`). A project-owned reviewer written against an older harness may still name it. Runs on every channel — every in-tree reviewer body gets the scan, floor or extra (on marketplace only extras are in-tree; the floor ships in the plugin, rendered from the same gated source). Skipped only when the tree carries no reviewer bodies. Reviewers judge the change set against long-term memory (`docs/`), never the implementer's working memory.
15. **Hook registration** — every hook script in `.claude/hooks/` is referenced in `.claude/settings.json` (or `settings.local.json`). A delivered-but-unregistered hook never runs. This catches the upgrade gap: hook scripts are harness-owned runtime that materialize replaces. Its settings refresh wires each delivered hook under the event the template registers it on, so a freshly materialized project passes. The check still guards a project not yet re-materialized, and a `settings.json` a human de-registered. Skipped when `.claude/hooks/` holds no hook script — as on the marketplace channel, where hooks ship in the plugin.
16. **Layout module rules** — every `[[module]]` entry in `scripts/layout.toml` names a strategy the grading engine accepts (`dir`, `first-segment-after:<prefix>`, `regex:<pattern>` — compiling, with a capture group — or a named layout such as `gradle`/`maven`). Validated with the engine's own loader, so an upgrade surfaces a config problem here, never mid-grading.
17. **Managed chapters** — `AGENTS.md` carries each harness-managed chapter (`## Agent Usage (Mandatory)`, `## Memory`, `## Writing Standards`, `## Scratch Directory`, `## Documentation Updates`), present once and non-empty. These are stack-agnostic doctrine refreshed on every materialize; a missing or empty one is a legacy file the `/materialize` migration has not converted.
18. **Harness stamp** — `AGENTS.md` carries a single, well-formed `<!-- harness: YYYY-MM-DD -->` stamp (the harness release date) on line 1. Present in every session's context, it lets downstream analysis attribute a session to the harness that produced it. Fails if the stamp is missing, duplicated, or malformed.
19. **Gate vocabulary** — `scripts/layout.toml` `[gate].verbs` carries every verb the manifest's `[gate] required_verbs` names: the engine-provided checks every stack's `code-quality-gate` skill runs. The build-pass schema enumerates its verbs from the project's list, so a required check the project never declared cannot be recorded and drops out of the ledger unseen. The project's build verbs stay its own. Skipped when the optional `[gate]` table is absent.
20. **Rules-file shadow** — no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` stands beside `AGENTS.md`. Claude Code reads such a file in place of `AGENTS.md` and gives no error, so the session starts without the project rules. A root `CLAUDE.md` whose only content is the import line `@AGENTS.md` passes; one that adds content after the import warns, because Copilot CLI reads both files. The import is no exemption in `CLAUDE.local.md` or under `.claude/`. A symlink onto `AGENTS.md` fails as a double read. A `CLAUDE.md` in a directory above the project warns, whatever it holds: it displaces `AGENTS.md` for a session started on this machine and sits outside the project's tree. A root import stub in the project clears the warning. A declared workspace member that carries `CLAUDE.md` and no `AGENTS.md` warns by name; nothing writes to a member. A project settings file that sets `cc-plugin-agents-md@builtin` to `false` under `enabledPlugins` fails too: it switches off the plugin Claude Code reads `AGENTS.md` with. `settings.local.json` outranks `settings.json`, so an entry there decides. The id before Claude Code v2.1.285, `agents-md@builtin`, is read too; the current id decides when both are set. A root `CLAUDE.md` holding `@AGENTS.md` excuses it, since the import loads the rules without the plugin.
21. **Vibe config** — a project whose `[harness] tools` include `vibe` carries `.vibe/config.toml` with `.claude/skills` in `skill_paths` and `python3 scripts/agent-team/handoff.py` covered by the `[tools.bash] allowlist`. Mistral Vibe searches `.vibe/skills/` and `.agents/skills/` alone, so without the first entry it finds no harness skill. Without the second, every routing and validation call asks for approval. The check also warns, and never fails, once for each guard that `.vibe/hooks.toml` does not register as a `strict` `pre_tool` hook: `sendmessage-continue-only.py` on `agents_send_message`, and `.vibe/hooks/vibe_spawn_guard.py` on `agents_spawn`. The hooks file is project-owned: `/init` scaffolds it and nothing overwrites it. Skipped on the marketplace channel, where no plugin serves Vibe. No row appears for a project that neither declares `vibe` nor carries `.vibe/agents/`. The Mistral Vibe target is built from Vibe's source and documentation; one slice has run end to end on Vibe.
22. **Gate command** — advisory. `scripts/layout.toml` `[gate] command` carries no word that forces a full rebuild: a clean target, a rerun flag, a cache switch, as the manifest's `[gate] full_rebuild_tokens` lists them. The gate runs in full on every build, and the build tool skips work whose inputs are unchanged. A match reports `WARN layout-gate-command` naming the word: the gate still passes and every round rebuilds everything. Remove the flag, or keep it on purpose. WARN never changes the exit code. Skipped when the `[gate]` table is absent.
23. **Marketplace tools** — advisory. On the marketplace channel the plugins serve Claude Code alone. A project whose `[harness] tools` name another tool gets a `WARN marketplace-tools` naming it: no agents are installed for that tool there, and the copy and manifest channels serve it.
24. **Suites** — on the copy channel, `[harness] suites` in `scripts/layout.toml` says what the project does with the installed test suites: `ignored` or `committed`. Another value fails. Under `ignored` a suite file tracked by git draws a `WARN suites` with the command that untracks it. Under `committed` a suite file git ignores draws the same warning with its fix. A layout without the key has no row.

## Remedies

- **Missing file** — offer to materialize the matching template: fill `{{PROJECT_NAME}}` and `{{HARNESS_DATE}}`, write the stack's `<brief>.realization.md` into the `## Language Realization` section where one exists. Keep the provenance first line. Materializing is the only remedy for absence — never an invisible fallback.
- **Existing file fails** — report the finding and route the fix to the file's owning agent as a consented diff. The doctor never edits a roster file, and re-materializing over an existing file is forbidden (channel rule).
- **`layout-gate-verbs` failure** — the project's `[gate].verbs` predates a verb the manifest now requires. Add the named verb(s) to `scripts/layout.toml`; nothing else changes. Until then the gate skill runs the check and the build-pass append refuses to record it.
- **`rules-file-shadow` failure** — each row names its own remedy. Where it names the harness upgrade, run it: materialize on the copy and manifest channels, the plugin's setup on the marketplace channel. The upgrade renames a legacy file, removes a symlink between the two names, or says what blocks it. A `CLAUDE.md` beside an authored `AGENTS.md` is merged into it by hand and deleted. A `CLAUDE.local.md` is the user's own file, and no upgrade touches it: its content moves into `AGENTS.md` or `~/.claude/CLAUDE.md`, and the file is deleted. The warning for a file above the project is resolved by a root `CLAUDE.md` holding the one line `@AGENTS.md`. The project owner adds that stub; an agent proposes it and never creates it unasked. Moving the file out of the path resolves it on that machine. A member's warning is resolved by renaming the file in that repository. A switched-off reader is resolved by removing the settings entry, or by adding the import stub when the entry must stay.
- **New failures after a harness upgrade** — that is the upgrade surfacing new expectations. Pair each finding with the shipped default and an offer to draft the project's own stance.
- **`doc-budget` / `field-tables` / `req-acceptance` failures on an upgraded project** — the docs predate the narrative format. Run the `doc-sync` skill § Format Migration: it rebuilds `prd.md` and `system-design.md` in the current format from code, tests, and the existing docs, preserving every REQ-ID, then loops until the doctor is green.
