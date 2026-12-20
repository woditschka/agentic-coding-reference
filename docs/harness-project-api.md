# Harness–Project API Specification

**Version:** 0.2.0 — pre-release. Breaking changes allowed until 1.0.
**Owner:** the harness. Consumers read this spec; they never edit it. It ships with the harness and versions with it.

## What This Spec Is

The harness is a team; the project's `docs/` folder is the brief it reads. This spec defines that contract: which files the brief contains, what each must hold, and what form all of them take.

A project satisfying this spec can run the harness pipeline. Two validators enforce it:

- **The doctor blocks.** A deterministic script checks the machine-checkable subset, marked `[doctor]` below. CI-runnable, model-free.
- **The `audit-docs` review advises.** An agent judges the rest, marked `[review]` below. It uses the standard feedback tags; style-only findings surface as autofix offers.

## The Kernel — What No Brief Can Vary

A brief specializes its discipline; it never contradicts it. `[review]` The admission test: a discipline enters the kernel only when the machinery breaks without it, never by preference. The kernel closes *properties*; briefs carry *patterns*. The kernel closes process as well as design: the pipeline procedure, its gates, its records, and the reviewers' checks. A brief extends them and never modifies them; where one says otherwise, the kernel holds and the agent names the conflict. A brief sets what a check holds the work to, never whether a check runs or what a record carries. A project changes the procedure only through the `scripts/layout.toml` settings of § Briefs Feed Agents; Data Files Feed Engines. The managed chapters of `AGENTS.md` (§ The AGENTS.md Managed Chapters) are kernel; its other chapters are open surface. The shipped statement is the `document-writing` skill's `documentation-standards.md` § A Brief Never Changes the Procedure. The worked example lives in [`ddd-principles.md` § Properties Are Kernel](ddd-principles.md#properties-are-kernel-patterns-are-brief-variable).

| Discipline | Fixed by the kernel | The brief varies |
|---|---|---|
| TDD-first | Red-green-refactor, test-before-code, the nine-clause quality bar | Pyramid ratios, mocking policy, coverage targets, naming style |
| DDD-strategic | Four properties: ubiquitous language, bounded modules, isolated unit-testable domain core, state-vs-history split | Tactical patterns: repositories, services, anti-corruption layers, naming rules, modulith strictness |
| Spec-driven delivery | PRD before design before code; the append-only handoff ledger; record/tag/verdict vocabularies | All content: requirements, design, decisions |
| Form contract | Principles-over-rules; the writing standards | Natural-language localization of examples, never of principles |

## File Roster

All seven entries must exist. `[doctor]` An absent file is a doctor failure; the remedy is materializing its template, never an invisible fallback.

| File | Kind | Owning agent | Kernel discipline |
|---|---|---|---|
| `prd.md` | stub | product-requirements-expert | spec-driven delivery |
| `system-design.md` | stub | system-design-expert | state-vs-history (state side) |
| `adr/` | stub | system-design-expert; non-goal ADRs: product-requirements-expert | state-vs-history (history side) |
| `ubiquitous-language.md` | stub | product-requirements-expert; system-design-expert for entries its design introduces, and the seed under the `foundational` triage verdict | ubiquitous language |
| `testing-principles.md` | default | test-reviewer | TDD |
| `architecture-principles.md` | default | system-design-expert | DDD-strategic |
| `security-principles.md` | default | security-reviewer | secure-by-design (bar clause) |

**Kinds.** A *default* ships complete house-style content; the consumer may rewrite it within the kernel. A *stub* ships structure only; the consumer supplies all content.

**Ownership.** Every roster file is project-owned. The owning agent is the only harness role that edits it, always as a consented diff.

## Required Sections

The doctor checks exact `##` headings. `[doctor]` Consumers may add sections; they never remove required ones. *Slots* are required data inside a section, checked by pattern. `[doctor]`

### `prd.md`

| Section | Content rule | ID format |
|---|---|---|
| `## Goals` | Outcome language; no implementation terms | — |
| `## Non-Goals` | Declined scope with reason; never silently dropped | `NG-[0-9]+` |
| `## Requirements` | Durable current state, never history; renumbering forbidden | `REQ-[A-Z]+-[0-9]{3}` |

ID formats are definitions, not fill slots: a fresh PRD is legitimately empty. The doctor enforces them where IDs are *cited*: every REQ-ID referenced from `system-design.md` must resolve to `prd.md`. `[doctor]` The `audit-docs` review checks the sections carry IDs once content lands. `[review]`

The PRD states *what*, never *how* or *why*. Litmus: if it changes when the implementation language changes, it belongs in system-design. `[review]`

### `system-design.md`

| Section | Content rule |
|---|---|
| `## Package Structure` | Module map as it exists today |
| `## Dependency Policy` | Approved sources; what a new dependency must satisfy |
| `## Threat Model` | What is trusted, what crosses a boundary |

Current state only. Rationale prose belongs in ADRs; every imperative line carries an ADR back-link. `[review]` Every REQ-ID it references exists in `prd.md`. `[doctor]` Two template sections the doctor does not require are read by reviewers. `## Security Context` is the security reviewer's. `## Scale and Load`, one row per scaling path with "bounded" a complete row, is the code-quality reviewer's.

### `adr/`

`adr/README.md` exists. `[doctor]` Entries match `YYYY-MM-DD-<kebab>.md`; non-goal ADRs match `YYYY-MM-DD-non-goal-<slug>.md`. `[doctor]` ADRs record the path: options, trade-offs, rationale. On a derived ADR, a `Provenance: not recoverable` mark is that record, finished as written (the `derive-briefs` skill). The destination lives in `system-design.md`.

### `ubiquitous-language.md`

| Section | Content rule |
|---|---|
| `## Domain Terms` | One canonical entry per term; project-owned vocabulary |

Terms used in `prd.md` and `system-design.md` match the canonical spellings here. `[review]`

### `testing-principles.md`

| Section | Content rule | Slot |
|---|---|---|
| `## Test Pyramid` | Distribution across test levels, with rationale | Numeric ratios present |
| `## Mocking Policy` | When test doubles are permitted, as an ordered preference | — |
| `## Test Naming` | The naming school, with examples | — |
| `## Coverage` | What is measured and why the target is sufficient | Numeric target present |

### `architecture-principles.md`

Each section states how the project realizes its kernel property. `[review]`

| Section | Realizes |
|---|---|
| `## Module Boundaries` | Bounded modules: how boundaries are drawn and enforced |
| `## Domain Core` | Isolated core: what the core may depend on; where business logic lives |
| `## Pattern Catalog` | The tactical patterns in force (e.g. repositories, thin services, anti-corruption layers) |
| `## Naming` | Naming rules; prohibited forms |
| `## Language Realization` | The construct that realizes each pattern in the project's language and framework, and where each kind of logic is placed. Init fills it from the stack's `<brief>.realization.md` where one ships; otherwise owner-written. Not a doctor gate |

### `security-principles.md`

Specializes the harness-owned security laws for the project; the `secure-by-design` bar clause walks it. The four laws stay harness-owned in `tdd-principles.md` § Secure by Design. The brief carries only the project's *how*. `[review]`

| Section | Content rule | Slot |
|---|---|---|
| `## Trust Boundaries` | Each point where control or data crosses into more trust, and the rule there | — |
| `## Language Realization` | The stack's high-bar defaults: each vulnerability class, the law it protects, the control. The same slot convention as `architecture-principles.md`, fillable from a stack fragment; judgment-checked, not a doctor gate. `[review]` | — |

## Form Requirements

Apply to every roster file and everything the harness writes into one.

1. **Principles, not rules.** Each principle entry states the principle, why it holds, and how to apply it to an unseen case. A bare rule with no rationale is a finding. `[review]`
2. **Enforceable.** A reviewer reading the entry can decide pass or fail. Unmeasurable qualifiers are findings. `[review]`
3. **Writing standards.** The `document-writing` skill's rules apply. Violations are autofix offers. `[review]`
4. **Consistent.** No entry contradicts another entry, in the same file or across the roster. `[review]`
5. **Scoped to the design's assignment.** `system-design.md` assigns where a rule lives; a principle brief constrains within that assignment. A brief rule that reads unconditionally where the design assigns the case is a form defect: the rule must name its scope. Where two briefs meet on one case, the design doc's assignment governs. `[review]`

## Reference Rules

Three rules fix the direction of references across the roster.

1. **Machinery reads via declarations, never links.** Each mechanics skill declares what it reads in frontmatter: `reads:` listing roster paths such as `docs/testing-principles.md`. Declarations are audited against the expectations manifest, not resolved at runtime.
2. **Documents reference downward-to-governing only.** `system-design.md` cites the principles it realizes; principles docs reference nothing back; ADRs may cite principles; the PRD cites nothing. `[review]`
3. **No handbook paths or copies.** Roster files never reference harness-owned documents, and `docs/` never holds a handbook doc itself. Its content ships with the harness, as installed skills or reference-only docs. The brief is self-sufficient. `[doctor]`

## The Channel Rule

Upgrades never write roster files. New expectations arrive as review feedback: a finding, a shipped default, and an offer to draft the consumer's stance. The owning agent edits its file only as a consented diff: form violations surfaced unprompted, content direction changed only on request. Write-backs record generalized principles with rationale, never bare case rulings.

## Briefs Feed Agents; Data Files Feed Engines

Anything enforced by judgment lives in a brief. Anything a deterministic engine consumes lives in data. Project facts live in `layout.toml`: test file globs, the `test_name_pattern` regex, module derivation, the channel declaration. Stack syntax lives in the harness-owned `scripts/agent-team/layout-defaults.toml`, which `layout.toml` overrides key by key. Where both need one fact, the data file carries the operational form and the brief carries the principle; the review checks they agree. `[review]`

A second project-owned script feeds one engine: `scripts/backlog.sh`, the outer loop's connector to the team's tracker. `scripts/agent-team/backlog.py` sources it and calls `backlog_items` (open board items, ranked, with owners) and `backlog_claim` (mark a pick taken). It ships unbound, so solo work never edits it, and an upgrade never overwrites it. The contract is owned by [`backlog-connector.md`](backlog-connector.md).

A third project-owned script binds the build: `scripts/stack.sh`, one function per verb of `scripts/agent-team/build-tool.sh`. Agents call the script with a verb on every stack, and the file says what the verb runs. `init` writes it filled for Go and for Gradle, and unbound on the generic stack. An upgrade writes a missing one and never overwrites it. `[doctor]`

The `[harness]` table in `layout.toml` declares the `channel` and the `spec_version` this project targets. The optional `[gate]` table (spec 0.2.0) declares the quality gate's `command` and `verbs`, the single home for the gate facts. The gate is run in full each time and the harness never skips part of it; build-tool caching is the project's way to a faster gate. The doctor's advisory `layout-gate-command` check warns on a `command` word that forces a full rebuild, from the manifest's `[gate] full_rebuild_tokens`. The build-record schemas read `verbs` via `enumFrom`, and its absence skips the vocabulary check rather than blocking. A present table must carry every verb the manifest's `[gate] required_verbs` names: the engine-provided checks every stack's gate skill runs. A required verb the project never declared cannot be recorded, so the doctor fails on its absence. The required list is manifest-carried and grows without a `spec_version` bump. A marketplace install never restamps the project's `spec_version`, so the manifest is the one surface that reaches every channel. `[doctor]` Three channels deliver the runtime: `copy`, `manifest`, `marketplace`. Their semantics, defaults, and switching procedure are owned by the [Adoption Guide § Distribution channels](adoption-guide.md#distribution-channels). Three invariants are spec-level. On the off-copy channels the runtime is gitignored and doctor-enforced untracked. `[doctor]` On the copy channel git ignores no runtime file, save bytecode, hidden files, editor and merge leftovers, and the suites under `suites = "ignored"`. `[doctor]` The marketplace split keeps engine paths project-relative, so every tool resolves them identically. A Claude-specific plugin-root variable resolves only in Claude.

### Runtime ownership: `tools`, `extensions` and `suites`

Three optional keys let a project own part of the runtime tree. `tools` lists the AI tool surfaces installed, any of claude, copilot, opencode, vibe and codex, and `materialize` installs only these, never adding one on upgrade. No tool is pre-selected and none is required: `init` asks which to install and takes the list as named. An omitted tools argument to `init.py` scaffolds `claude` alone. An absent `tools` key in the layout means the surfaces on disk, to `materialize` and to the doctor alike. An existing install is therefore never held to a tool it does not carry. A malformed value fails the doctor by name. `/materialize` offers to write the missing line into the `[harness]` table (`materialize.py record-tools`): the surfaces on disk, `claude` first, after the user's yes. Nothing else in the layout changes, and a declared list is never rewritten. A project whose tools include `vibe` owns `.vibe/config.toml` and `.vibe/hooks.toml`: `init` scaffolds them and nothing overwrites them. The hooks file registers the stop guard, two strict guards and the agent roster notice. The doctor warns for a missing guard and fails on none. The doctor requires the handoff engine on its bash allow-list, and warns for a `skill_paths` entry that names a skills folder. The skills sit in `.agents/skills/` for every tool list, and `.claude/skills/` is a generated copy that exists exactly when the list holds `claude` ([ADR](adr/2026-12-12-the-skills-tree-follows-the-tools.md)). A project whose tools include `codex` owns `.codex/config.toml`, `.codex/hooks.json` and the symlink `.agents/skills`, which leads to `.claude/skills`. `init` places the three and nothing overwrites them. The doctor fails a project without the link and warns for a guard the hooks file does not register. `suites` says what a copy-channel project does with the test suites every `/materialize` lays down and runs: `ignored` keeps them out of git through three `.gitignore` lines, `committed` tracks them. `init` writes `ignored`. An absent key changes nothing, and `/materialize` offers to write it once (`materialize.py record-suites`). Under `ignored` the doctor warns on a tracked suite file; a value outside the two fails. `[doctor]` `extensions` lists runtime-relative paths the project added that the harness does not own: skills or agents. A file in `scripts/` beside `agent-team/` is the project's and needs no entry. `materialize` keeps them and never prunes them as orphans. The doctor excludes them from the untracked-runtime and the ignored-runtime checks, so they stay tracked by design. `[doctor]`

### Roster and grading: `extra_reviewers` and `auto_grade`

Another optional key, `extra_reviewers`, extends the review roster. The four-reviewer floor (code-quality, test, security, doc) gates every change and cannot be dropped. `extra_reviewers` lists additional reviewer names (each `*-reviewer`) that join the gate. Each must have an agent body in every declared tool surface and be listed in `extensions` so `materialize` preserves it. Each body carries the dispatch-start First Tool Call stanza and the `review-workflow` output protocol. The dispatch-event contract binds every roster reviewer. The doctor enforces the floor's presence and the extras' naming, bodies, extension listing, and dispatch-event tokens (`dispatch-start`, `review-workflow`; without the stanza, truncation detection is blind to that reviewer). On the marketplace channel the floor bodies ship in the plugin, so their check is skipped. Extras are project-owned; their checks and the undeclared-body drift scan still run. `[doctor]`

One more optional key, `auto_grade`, gates the terminal change-grader. It defaults to `true`: after the roster approves, `route` dispatches the advisory `change-grader` as the terminal hop. Setting it `false` makes the approved state terminal without the grader run. The gate is on the automatic dispatch only; the change-grader agent and `change-grading` skill stay runnable by hand, and a hand-run `grader-verdict` routes as an automatic one does. That is feature-complete, or `next-slice` when the entry plans a later slice. The router fails open on a non-boolean value (grading stays on); the doctor flags the type error. `[doctor]`

### Doc ceilings: `prd_max_words` and `system_design_max_words`

Two more optional keys, `prd_max_words` and `system_design_max_words`, raise the doctor's word ceilings on `prd.md` (default 18000) and `system-design.md` (default 12000). Absent means the defaults. `/init` never writes them; a raised ceiling is a deliberate, reviewable edit. `[doctor]`

### The `[checks]` table

A separate optional `[checks]` table sets the limits `scripts/agent-team/build-tool.sh` runs a check under. Every time is in seconds, and `0` means no limit.

| Key | Default | Meaning |
|---|---|---|
| `max_wait_for_other_check_seconds` | 60 | How long a check waits for one already running. It is then not started, and exits with 75 |
| `max_duration_seconds.default` | 900 | How long one call may run. It is then stopped, and exits with 124 |
| `max_duration_seconds.<verb>` | the default | The same for one verb, `verify` included |
| `max_shutdown_seconds` | 10 | How long a stopped check may take to end before it is killed. `0` keeps the default |
| `can_run_beside_others` | none | The verbs that need no turn. Every other verb takes one |

On Windows outside WSL 2 a check runs directly, without a turn and without a limit.

An unusable value is named on stderr and its default holds. With `0` for both the wait and a check's duration, a check that never ends holds up every other one.

### The `[review]` table

A separate optional `[review]` table configures risk-proportional review dispatch. It declares the review-surface globs (`docs`, `config`), the `size_threshold` line ceiling, the `surface_reviewers` surface→reviewer map, and `mode`. `mode` is either `risk` *(default)* or `always-full`, which reproduces the unconditional full battery: the engine plans it and `route` dispatches it whatever a plan record says. A `docs` glob classifies documentation file types only: `.md`, `.markdown`, `.txt`, `.adoc`, `.rst`, and the figure types `.png`, `.jpg`, `.jpeg`, `.gif`, `.svg`, `.drawio`. Any other file under it takes its other classification. A change that edits `scripts/layout.toml` or `scripts/agent-team/layout-defaults.toml` is reviewed by the full roster over the unfiltered change set. The `security_surface` probe, regexes over added and removed production lines, ships with the stack in `scripts/agent-team/layout-defaults.toml`. That file is harness-owned; the engine merges it under this table key by key, and a project declares the key here only to override the stack's list. A hit keeps the security reviewer on a high plan and on a planner-resolved gray plan. An empty list, shipped or declared, keeps it on every high and gray plan. An absent table uses the stack's shipped defaults, then the engine's; any unclassifiable input fails closed to the full roster. A malformed value fails loudly: no plan is appended, so `route` falls closed to the full battery. The table sizes when each reviewer runs, never roster membership. The four-reviewer floor is untouched, and `surface_reviewers` may name only roster members (the floor plus declared extras). See [Risk-Proportional Review Dispatch](adr/2026-06-18-the-reviewer-roster.md).

### The `[conventions]` table

A separate optional `[conventions]` table overrides the syntax `grading.py conventions-map` reads. `comment_markers` lists the line-start prefixes that open a comment. `construction` is a regex matching a raw construction in a test, such as `new X(` or a composite literal. `construction_ignore` lists regexes for framework types the map skips. `constant_declaration` is a regex marking a line that declares a named value, whose literal is the name's definition. The stack's syntax ships in `scripts/agent-team/layout-defaults.toml` and applies key by key; a table here overrides a key. A stack that ships no construction regex (the generic stack) lists comments and literal-bearing test lines and no constructions until the project declares one. The map is a walk aid for the implementer and the reviewers, never a gate. A malformed value fails the map alone.

## The AGENTS.md Managed Chapters

`AGENTS.md` is project-owned, but it carries five harness-owned chapters, each identified by its heading rather than by marker comments: `## Agent Usage (Mandatory)`, `## Memory`, `## Writing Standards`, `## Scratch Directory`, `## Documentation Updates`. They hold stack-agnostic harness doctrine, are byte-identical across every stack, and refresh from one source (`harness/rules-file/managed-chapters.md`) on every upgrade. A non-doctrine chapter stays the project's, interleaved in its own order. On first contact, a chapter the project wrote under a managed heading is kept directly after the harness chapter, as `## <title> (project)`. Where the file already holds that heading, the chapter is kept as `## <title> (project 2)`, or under the next free number. First contact is a rules file with no stamp in one of two cases. `init` or the plugin's setup meets a project with no `scripts/layout.toml`. Or an installer folds a legacy `CLAUDE.md` into `AGENTS.md` in the same run. The doctor's `required-chapter` check fails if any managed heading is missing or its chapter is empty. `[doctor]` The refresh procedure is the `materialize` skill's, not this spec's: the deterministic in-place tier and the advisory template-diff tier over the project-owned residue.

Stack-specific skills (for example an IDE oracle) live in their own project-owned `## Stack-specific skills` chapter: the core/extension split that keeps the managed chapters stack-identical and `## `-bounded. See [The Project's Docs Are the Harness–Project API](adr/2026-06-12-docs-as-harness-project-api.md).

The same refresh also stamps the harness release date as `AGENTS.md`'s first line: `<!-- harness: <YYYY-MM-DD> -->` (the date's source and semantics: § Versioning). The stamp lets every session's transcript attribute itself to the harness version that produced it. The doctor's `harness-stamp` check fails if the stamp is missing, duplicated, or malformed. `[doctor]` Rationale: [The Project's Docs Are the Harness–Project API](adr/2026-06-12-docs-as-harness-project-api.md).

`AGENTS.md` is the one authored rules file. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in its place whenever one sits in the project, and `CLAUDE.md` whenever one sits in a directory above it. The doctor's `rules-file-shadow` check fails on such a file in the project and warns on a `CLAUDE.md` above it. `[doctor]` A root `CLAUDE.md` holding only the import line `@AGENTS.md` displaces nothing and passes. The `rules-file-guard` hook runs at every Claude Code session start and speaks only in a harness consumer, a project carrying `scripts/layout.toml` or `scripts/agent-team/doctor.py`. It names to the session each file that kept `AGENTS.md` from loading, and a rules file still to rename. It is narrower than the doctor and stays silent while the rules load: through a symlink onto `AGENTS.md`, or through a root `CLAUDE.md` that imports it. Both also catch a project settings entry that switches off `cc-plugin-agents-md@builtin`, the plugin Claude Code reads `AGENTS.md` with. Upgrade folds a legacy `CLAUDE.md` into `AGENTS.md` through `harness/rules-file/migrate-rules-file.py`. Rationale: [AGENTS.md Is the Rules File](adr/2026-11-24-agents-md-as-the-rules-file.md).

## Optional Capabilities

A capability (e.g. an IDE semantic oracle) may extend the harness when three properties hold:

1. **Never roster-required.** Its absence fails nothing.
2. **Probed, not declared.** Availability is detected at runtime; nothing about it is committed.
3. **Never load-bearing.** The pipeline functions identically without it; when present, its claims require citations.

## Templates and Materialization

Every roster file has a template shipped with the harness. Materialization writes it into the project with a stamp as its first line:

```text
<!-- harness: <YYYY-MM-DD> -->
```

The stamp is scaffold-time behavior: the doctor enforces it on `AGENTS.md`; a consumer may drop it from a brief it rewrites wholesale. Everything below the stamp line is the consumer's. Re-materializing an existing file is forbidden; that is the channel rule. The date is filled by `init` at scaffold time; its source and semantics are § Versioning's. It records when the file was scaffolded and is independent of `spec_version`.

## Versioning

Two version axes describe a materialized project, decoupled. The **artifact version** (`harness/VERSION`, semver) names the release that produced the runtime. It is carried by the marketplace and each `plugin.json`. Versioning lives where it is acted on, not stamped into the target. A target's files instead record that release as its **date** (`harness/VERSION-DATE`), the orderable, neutral token. Stamped on every brief's first line and on `AGENTS.md` line 1, it lets downstream analysis attribute a session to the harness that produced it. The second axis, **`spec_version`**, names the API contract revision; the expectations manifest (`doctor-expectations.toml`) carries it and the doctor validates that a project's declared `spec_version` matches. The artifact version may advance on every release. `spec_version` advances only when this contract changes, so a marketplace plugin can ship upgrades without forcing an API-compat bump. Until 1.0, minor `spec_version` increments may break. From 1.0, a removed file, a removed section, or a tightened slot is a major version; additions with shipped defaults are minor.

**The upgrade window.** A release upgrades a project from v0.2.0 or later, at least until 2027-06-30. The install compares the date stamped on `AGENTS.md` line 1 with the floor the release ships, and an older install is offered a fresh one. The rule and both ways forward: [adoption guide § The upgrade window](adoption-guide.md#the-upgrade-window).
