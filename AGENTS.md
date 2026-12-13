# AGENTS.md

This file provides guidance to the agent tool working in this monorepo.

## Project Overview

Agentic Coding Reference: a living reference for agentic coding principles, demonstrated through production-ready agent configurations in Go and Java Spring Boot.

This is a **documentation and reference** project, not an application. The primary output is guidance, patterns, and working agent configurations that others can learn from and adapt.

## Guiding Principle

The harness is the funnel good teams have always used, staffed with agents. It starts wide, with an open conversation between the human and the experts, and narrows through loops at every scale: test-first inside, review around it, design and requirements around that. Each loop catches what the one inside it cannot, which is how non-deterministic workers, human or model, arrive at a result that holds. It runs frugally in time and in money: work in parallel where it is independent, do only what earns its place, and give each job the expert and the model it needs.

A change to the harness holds this, or names what it trades. The four tests are in [`docs/agentic-harness.md` § How the Harness Behaves](docs/agentic-harness.md#how-the-harness-behaves): wide at the top, narrowed by loops, non-determinism as the input, frugal on both axes.

## Repository Structure

```
.
├── docs/                          # Cross-cutting principles and architecture
│   ├── agentic-coding-primer.md   # The vocabulary under the harness: agent tool, model, context window, token, rules file, skill, agent, hook, MCP, plugin, the disciplines
│   ├── agentic-harness.md         # The loop model and handoff contract (the handbook)
│   ├── force-multiplier.md        # How the work divides between engineer and agent; the three flight levels
│   ├── project-history.md         # The pre-launch narrative and the dated milestone timeline (update-history maintains the list)
│   ├── feature-walkthrough.md     # One recorded eval run narrated record by record
│   ├── specialist-agent-workflow.md   # Architecture, capability progression, migration
│   ├── cross-tool-strategy.md     # Version-stamped tool comparison (update-research's surface)
│   ├── adoption-guide.md          # Consumer-facing onboarding, channels, contract
│   ├── glossary.md                # The harness vocabulary; each entry links its canonical home
│   ├── references.md              # The external sources the harness draws on, by theme, and the ones that argue against it
│   ├── harness-system-design.md   # The harness's Python as software: packages, contracts, threat model, state machine
│   ├── harness-code-standards.md  # The shipped code bar realized for the harness's own Python
│   ├── harness-testing-principles.md  # The shipped testing brief applied to the harness's own suites
│   ├── harness-project-api.md
│   ├── human-teams.md             # More than one person on one codebase: each person's checkout, slice and tracker
│   ├── backlog-connector.md       # How /next reads the tracker: the candidate set and the scripts/backlog.sh connector
│   ├── product-workspace.md       # One product across repositories: umbrella, members, tiers, layout (design; the change set and review plan fan out, the rest is pending)
│   ├── native-sandbox.md          # Claude Code sandbox config (version-stamped; update-research refreshes)
│   ├── mistral-vibe.md            # The harness on Mistral Vibe: what is shared, what the tool does differently, the handling that exists there alone
│   ├── codex-cli.md               # The harness on Codex CLI, an experimental target: what is shared, what the tool does differently, the handling that exists there alone
│   ├── open-weight-models.md      # Pinned-model mapping to open-weight providers (version-stamped; update-research refreshes)
│   ├── ddd-principles.md
│   ├── deck/                      # Conference slides (talk + lightning talk) and landing page, served by GitHub Pages from /docs
│   ├── index.html                 # Pages site root; redirects to deck/
│   ├── images/                    # Figure sources (.drawio) and exports; update-diagrams owns them
│   └── adr/                       # Decision log: why the harness evolved
├── harness/                       # Single canonical harness source — samples materialize from here
│   ├── core/                      # Runtime shared by every stack
│   ├── stacks/<stack>/            # Stack-specific runtime (go, java-spring-boot, generic)
│   ├── init/                      # Skeletons for project-owned files (not runtime)
│   ├── marketplace/               # Producer-side assets for the marketplace channel (setup.sh, install check, session notice, skill texts, branch files)
│   ├── rules-file/                # Managed-chapter source for consumer AGENTS.md files; the legacy CLAUDE.md migration
│   ├── tests/                     # Producer-side test suites + shared _loader.py and the parallel_safe mark
│   ├── verify_harness/            # The battery's check modules, under the verify-harness.py launcher
│   ├── materialize-procedure.md   # The install steps every channel's materialize skill binds
│   └── *.py, *.sh                 # Maintainer scripts — see harness/README.md
├── tools/                         # Repo-level tooling shared across samples
│   ├── harness-stats/             # Statusline + cache-report scripts (user-level install)
│   ├── agent-dev/                 # Container-confined agent tools for reduced-approval runs; installs the claude-dev, opencode-dev, vibe-dev and codex-dev commands (user-level install)
│   └── deck/                      # Deck generator: ledger-replay casts and the casts bundle
├── scripts/                       # Repo-level maintainer commands; push.sh lists what the remote lacks, asks, runs the push gate, then pushes
├── evals/                         # Harness eval bench: frozen tasks vs. the spring-petclinic SUT, per version (evals/README.md)
├── samples/                       # Materialized instances of the harness (copy channel)
│   ├── go/                        # Materialized Go instance
│   │   ├── AGENTS.md              # Go-specific agent instructions (authoritative)
│   │   └── ...                    # docs/ + scripts/layout.toml + runtime all committed
│   ├── java-spring-boot/          # Materialized Spring Boot instance
│   │   ├── AGENTS.md              # Spring Boot-specific agent instructions (authoritative)
│   │   └── ...
│   ├── generic/                   # Materialized generic-stack instance (no build toolchain; binds via scripts/stack.sh)
│   └── product-workspace/         # Bookstore: a materialized generic umbrella + three sibling Spring members over gRPC; the product-workspace ADR's worked example
├── CHANGELOG.md                   # What each release means for a project, newest first; notes collect under Unreleased, release-version.sh stamps them
├── .claude-plugin/                # Generated: marketplace.json (the reference IS a marketplace)
├── plugins/                       # Generated: one plugin per stack, rendered by package-marketplace.py
└── README.md
```

## Self-Contained Implementations

The `samples/go/`, `samples/java-spring-boot/`, and `samples/generic/` directories are **self-contained projects** — each with its own committed `AGENTS.md`, `docs/` briefs, and `scripts/layout.toml`. Go and Java carry a full build toolchain; the generic sample binds its build through the `scripts/stack.sh` verb stubs. Their runtime (agents, skills, hooks, schemas, engines) is materialized from `/harness` on the copy channel and committed. When working inside any of them:

- Follow that project's `AGENTS.md` — it is the authoritative source for build commands, conventions, and agent workflow.
- Do not apply Go conventions to Java or vice versa.
- The per-tool runtime (`.claude/agents/`, `.agents/skills/` with its copy `.claude/skills/`, `.github/agents/`, `.opencode/agents/`, `.vibe/agents/`, `.codex/agents/`) and the engine directory `scripts/agent-team/` are materialized from `/harness` and committed on the copy channel. Edit the source in `/harness` and re-materialize; never hand-edit a sample's runtime copy.

`samples/product-workspace/` is the bookstore, the product-workspace ADR's worked example: an umbrella and three sibling Spring Boot members over gRPC. The umbrella is a generic-stack consumer on the copy channel, materialized with the stack samples; its `scripts/layout.toml` declares the members and its `.claude/settings.json` carries the directory grants. The members carry no runtime and are ordinary Gradle projects. In this tree the four directories are one repository's subdirectories, so a harness run needs `materialize-workspace.sh`, which places them beside one another as four repositories in a scratch location. `bookstore/bookstore.sh` builds and runs the members from either place.

## What to Do at the Root Level

At the monorepo root, work is limited to:

- **Editing `docs/`** — Cross-cutting principles, the specialist agent workflow guide, and any new documentation.
- **Editing `docs/adr/`** — The reference's decision log: why the harness evolved. Record harness-level architecture decisions here, not in the samples (samples ship no ADRs; a consumer's decision log is its own). Pair each milestone with a timeline entry in `docs/project-history.md`. The index README's table is generated by `harness/render-adr-index.py`; never hand-edit it.
- **Editing `harness/`** — The canonical harness source (`core/`, `stacks/<stack>/`, `init/`) the samples materialize from. Harness changes go here, then `harness/materialize-samples.sh` re-materializes all three samples; never hand-edit a sample's committed runtime. Keep `core/` stack-agnostic (no language-specific fact) and the shipped runtime stdlib-only (no third-party import, no dependency manifest).
- **Regenerating the marketplace** — `.claude-plugin/` and `plugins/` are *generated* by `harness/package-marketplace.py` from `/harness`. After a harness change, re-run it; never hand-edit the generated plugins (same rule as the samples). `verify-harness.py` fails if the committed marketplace drifts from source.
- **Running evals** — `evals/run_eval.py` measures harness versions against the spring-petclinic SUT (fixed coordinates, epoch-resolved base); `/run-eval` runs a sweep and reports it through `evals/progress.py`; committed run folders and `TREND.md` land under `evals/results/`. `evals/run_vibe.py` runs one task on Mistral Vibe and `evals/run_codex.py` one on Codex CLI, both local and outside the trend. Methodology, tiers, and epoch rules: `evals/README.md`.
- **Editing `scripts/` and `.githooks/`** — The repo-level maintainer commands: the push command and the hook that reads its record. The battery lints both and scans them for network use.
- **Editing `README.md`** — The project overview and navigation.
- **Editing `CHANGELOG.md`** — A change a project notices gets one line under `## [Unreleased]`, in the commit that makes it. Style: [§ Changelog Entries](#changelog-entries).
- **Editing this file** — Monorepo-level instructions.
- **Cross-project consistency** — Ensuring patterns described in `docs/` are reflected in the sample implementations.

The root carries the canonical harness *source* (`harness/`) but never *runs* the harness — no live pipeline, no `.scratch/` handoff ledger, no agent-teams continue-hook; those run in the samples that demonstrate it. The root authors and maintains the harness; the samples execute it. Eval sweeps are no exception: their pipelines run inside throwaway SUT clones under the gitignored `evals/.runs/`, never in the root tree itself.

## Root-Level Skills

| Skill | Purpose |
|-------|---------|
| `audit-harness` | Hold the reference to a high bar: the deterministic battery (`verify-harness.py`), then the six-check consistency audit (`/audit-agents` depth, cross-tool parity, routing semantics, triage verdicts, root-doc alignment, samples-reflect-handbook), then an adversarial review of the diff. Default run scopes judgment to the diff, or to a commit range when given; `full` runs all six checks across the samples. One verdict |
| `review-harness` | Find where the bar could move: five parallel read-only research agents (tooling, docs, runtime cost, duplication, consumer surface), each carrying the challenge charter. Synthesis is judged by the resilience-first doctrine (ADR 2026-07-12); settled decisions are rebuttable, a skeptic pass vets structural findings, structural dispositions land as ADRs. The `challenge` arg drops the ADR anchoring for a zero-based outside look. One prioritized report; never edits |
| `release-version` | Cut one lockstep version: evaluate the semver bump from commits since the last `v*` tag, confirm with the user, write the release's `CHANGELOG.md` notes with them, then run `harness/release-version.sh`. The script stamps `harness/VERSION` (restamps all plugins) and the changelog notes, runs propagate-harness, and creates the `chore(release)` commit plus annotated `v<VERSION>` tag. It then builds the release's commit on the `marketplace` branch, the plugins alone, with the tag `mp-v<VERSION>`. An ADR since the last tag with a pending acceptance arm stops the cut. The script refuses a plugin that changed after its recorded scan. Stops before push |
| `scan-plugins` | Scan the packaged plugins with NVIDIA SkillSpector as an installing party would, and hold the result against the recorded scan (`harness/marketplace/scan-record.json`, compared by `harness/scan-record.py`). The static stage is recorded with a digest of each plugin's files, which the release script checks. The model stage runs through the `claude` CLI after a yes and is read, never counted. A finding is fixed or explained in the shipped baseline; no baseline entry, stated figure or changed record is written without a yes |
| `prepare-ship` | Close a feature before its push: fold the unpushed range (`origin/main..HEAD`) into the shape it ships in. Front-end for the core `prepare-ship` skill, bound to the root's tools. ADR drafts fold to one ADR per decision; the commits regroup, whole commits in contiguous runs, into one per concern after one confirmation; `/audit-harness` over the range closes with the feature verdict. Never rewrites a pushed commit, never pushes |
| `run-eval` | Run an eval sweep and report it while it runs: size it from the recorded trend and ask first, run the cells one at a time, keep a watch armed, report each cell beside the recorded range through `evals/progress.py`, and read each ledger. Running and reporting only; a dev arm stays local |
| `update-research` | Check upstream tool docs for drift in the version-stamped surfaces: `docs/cross-tool-strategy.md`, `docs/native-sandbox.md`, `docs/open-weight-models.md`, and the workflow doc's stamped sections |
| `update-history` | Update the milestone timeline in `docs/project-history.md` with executive-level milestones since the last entry |
| `update-diagrams` | Regenerate the reference's figures (pipeline flow, lifecycle, spec flow, eval trend, claude-dev egress, human teams, the deck slide figures) when the harness changes or a sweep changes the eval story, holding one house style; owns the `docs/images/*.drawio` sources, the draw.io export, and the embeddings |
| `ideas` | Keep the owner's private ideas list, `ideas.md` at the root, ignored by git. Add an idea in one step, rank the list against what is decided and measured, and take one entry up through the maintainer loop. Never copies an entry into anything public |
| `upgrade-deps` | Check pinned tool/plugin/dependency versions against upstream, bump and verify. Covers the Go and Java samples, the bookstore workspace members, the init skeletons restating them, and the CI workflow's SHA-pinned actions. Also covers the agent model pins, the `[open-weight.models]` keys in `tools/agent-dev/*.toml` that restate them, the Vibe, OpenCode, Codex and linter pins of the dev image, and the harness-stats pricing override |
| `install-harness-statusline` | Install or update the user-level statusline and cache-report tooling into `~/.claude/` (front-end for `tools/harness-stats/install.sh`) |
| `install-claude-dev` | Install or update the user-level claude-dev tooling into `~/.local/bin` and `~/.config/claude-dev` (front-end for `tools/agent-dev/install.sh`) |
| `install-opencode-dev` | Install or update the user-level opencode-dev tooling into `~/.local/bin` and `~/.config/opencode-dev` (front-end for `tools/agent-dev/install.sh`); never touches claude-dev, vibe-dev or codex-dev |
| `install-vibe-dev` | Install or update the user-level vibe-dev tooling into `~/.local/bin` and `~/.config/vibe-dev` (front-end for `tools/agent-dev/install.sh`); never touches claude-dev, opencode-dev or codex-dev |
| `install-codex-dev` | Install or update the user-level codex-dev tooling into `~/.local/bin` and `~/.config/codex-dev` (front-end for `tools/agent-dev/install.sh`); never touches claude-dev, opencode-dev or vibe-dev |
| `init` | Scaffold the project-owned files a consumer commits from `/harness`: AGENTS.md, settings.json, layout.toml, backlog.sh, docs/ briefs, the .gitignore block, `.vibe/config.toml` with `.vibe/hooks.toml` when Vibe is chosen, and `.codex/config.toml` with `.codex/hooks.json` when Codex is chosen. Detects the stack from the target's build marker; asks which optional tools to install, with none pre-selected; never installs the runtime |
| `materialize` | Install or upgrade a consumer by completely replacing its harness-owned runtime. Front-end for the shared procedure (`harness/materialize-procedure.md`), which a plugin's `materialize` skill binds too. Detect stack, scaffold via `init` when missing, replace the runtime, and write a missing `[harness] tools` list from the surfaces on disk after a yes. Remove stale orphans, preserve project extensions (ask when unsure), fold a legacy `CLAUDE.md` into `AGENTS.md`, and respect the declared channel. Move an older install's skills to `.agents/skills/` once, and rewrite Claude Code's copy. Verify the installed suites, validate with the doctor, close with the docs audit on the briefs |
| `harvest` | Pull generalizable improvements from a downstream project back into the `/harness` source; routes language-agnostic changes to `core/`, stack-specific ones to `stacks/<stack>/`, and a brief's realization rules to the stack's fragment |

**Maintainer loop** — the canonical statement of the order; other docs reference it, never restate it:

1. Edit the source: `/harness`, root `docs/`, or a root skill. (`update-research` finds upstream drift worth an edit.) A doctor template or stack realization fragment is harness content that lands in every consumer's briefs. A change to one is measured by a dev sweep before it ships, and the eval fixture takes template changes one version at a time, never a backlog in one commit.
2. Tier 0, after every edit: `harness/verify-harness.py`. After a `/harness` edit, `harness/propagate-harness.sh` instead — it renders the agent mirrors, propagates to the samples and the marketplace, then runs the same battery. An edit to docs, root skills, `tools/`, or `evals/` touches none of `/harness`, `scripts/`, `.githooks/`, the samples, and the marketplace. For it, `harness/verify-harness.py --quick` runs the static checks and the version-pin sync. The `tools/` and `evals/` suites run whenever either tree carries a pending change and skip jointly, with a loud SKIP, when both are clean. It refuses while any derived tree is dirty, so it can never skip an affected check.
3. Before a `refactor` commit, the contract nets against a git worktree at the last commit: `harness/contract-nets.py --baseline <worktree>`. It runs the ledger replay and the two fuzz nets at the same time and reports them as one. A behavior-preserving change prints no difference. Tier 1, before committing a substantive change: `/audit-harness` (judgment scoped to the diff). Tier 2, before a release or periodically: `/audit-harness full`. A mechanical edit (typo, version pin) commits on tier 0. A rename, retirement, or default change that fans out across many surfaces warrants tier 2 even between releases.
4. Commit. At feature close, before the push, `/prepare-ship` folds the unpushed range: ADR drafts and their amendments into one ADR per decision, the commits into one per concern. It closes with the feature verdict, `/audit-harness` over the range. History is rewritable until published (ADR 2026-10-24, now in 2026-06-07-the-decision-log).
5. To ship: `/scan-plugins` holds the packaged plugins against the recorded scan, and a difference is closed before the cut. `/release-version` cuts the tagged lockstep version; then push. Every push goes through `scripts/push.sh`. It lists the commits and release tags the remote lacks, with the `marketplace` branch and its tags, asks once, runs the battery with no connection open, then pushes. The pre-push hook, installed per clone with `git config core.hooksPath .githooks`, refuses a bare `git push` of a tree with no recorded pass ([ADR](docs/adr/2026-12-05-a-push-runs-the-battery-before-it-connects.md)). A `--version dev` eval sweep (`evals/README.md`) compares the candidate in the local, never-committed `evals/results/TREND-dev.md` before the cut. It is optional, except when an ADR since the last tag declares an acceptance arm: then the cut waits for its result.

## Pipeline Shape

The pipeline runs as four concentric loops — inner (TDD cycle), middle (PRD + design triage and review-until-approved for the slice), outer (slice selection), and architectural (structural review — planned for application code; runs today over the reference itself). The inner loop routes to the middle loop via consultation-request records when it discovers a question the triage didn't anticipate; the router returns control to the requester after the matching consultation-response. See [`docs/agentic-harness.md`](docs/agentic-harness.md) for the loop model and the definition of a slice. Each sample carries a trimmed agent-facing copy at `.agents/skills/handoff-routing/agentic-harness.md`; the intentional divergence is pinned in `harness/handbook-delta.expected`.

## Cross-Tool Compatibility

The root project is maintained with **Claude Code only**. The sample projects under `samples/` support five AI coding tools, and the compatibility rules from [`docs/cross-tool-strategy.md`](docs/cross-tool-strategy.md) apply there. The Mistral Vibe target is built from Vibe 3.1.5's source and documentation and passes the battery. One slice has run end to end on Vibe, in a headless session with the skills in `.claude/skills/`. One eval task passed its held-out test in three of three local runs outside the trend. Its known gaps are listed in [`docs/cross-tool-strategy.md` § Mistral Vibe Known Gaps](docs/cross-tool-strategy.md#mistral-vibe-known-gaps). The OpenCode target is built for OpenCode 2, from the documentation and source of 2.4.5. The Codex CLI target is experimental. It is built from the source and help text of Codex CLI 0.177.3 and undated documentation fetched 2026-12-12, and passes the battery. The five eval tasks have each run once on it, in headless `codex-dev` sessions on 2026-12-13, outside the trend. The four with a held-out test passed. Its known gaps are listed in [`docs/cross-tool-strategy.md` § Codex CLI Known Gaps](docs/cross-tool-strategy.md#codex-cli-known-gaps).

1. **`AGENTS.md` is the single rules file.** Do not create `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` beside it, here or in the samples: Claude Code then reads that file and skips `AGENTS.md`. Codex CLI does the same with an `AGENTS.override.md`. The battery's layout step fails on one at the root, in a sample, or in a workspace member.
2. **Skills live in `.agents/skills/`.** Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read that folder themselves. Claude Code reads `.claude/skills/` alone, so a project whose tools include `claude` holds a copy there. `materialize` rewrites the copy on every run: edit a skill in `/harness`, never in a sample. No sample holds a symbolic link at either folder, and none holds `.codex/skills/`, `.vibe/skills/`, `.github/skills/` or `.opencode/skills/`; the battery fails each. The root's own skills in `.claude/skills/` are the maintainer's Claude Code skills and stay there ([ADR](docs/adr/2026-12-12-the-skills-tree-follows-the-tools.md)).
3. **Agent definitions are tool-specific.** Claude Code uses `.claude/agents/`, Copilot uses `.github/agents/`, OpenCode uses `.opencode/agents/`, Mistral Vibe uses `.vibe/agents/`, Codex CLI uses `.codex/agents/`. Bodies stay identical across tools; only frontmatter differs. A Vibe or Codex mirror is TOML: a hand-owned head of top-level keys, then the rendered body as one string, `instructions` on Vibe and `developer_instructions` on Codex. In `/harness`, edit only the `.claude` copy — `harness/render-agent-mirrors.py` renders the mirror bodies and prunes mirrors whose base is gone; the battery gates a forgotten render. One exception: a `.claude` base carrying `variant-of:` has its own body rendered from its target — edit the target, never the variant's body.

## Writing Standards

All documentation must follow the [`document-writing` skill](harness/core/.claude/skills/document-writing/documentation-standards.md) — document ownership boundaries, cross-reference rules, prohibited patterns, and the validation checklist. Two rules govern every root edit:

- Maximum 30 words per sentence. No filler.
- Replace adjectives with data. No prohibited words without supporting measurements.

The root `README.md` invokes the pitch exception from Voice and Register: its reader address is deliberate — never rewrite it to third person. ADRs keep their decision-time voice as written.

### Changelog Entries

`CHANGELOG.md` is written for a person whose project uses the harness, not for a maintainer. This section is the one statement of its style; the `release-version` skill and the battery follow it.

- **One flat list per release.** One line per change, the most disruptive first. No category headings: a rename or a refusal is a change and sits in the list.
- **Only what a project notices.** A command, a file in the project, a refusal, a rename, a supported tool. The deck, the eval bench, the battery and the maintainer tooling stay in the milestone timeline.
- **The project's terms.** A line says what the reader sees or does. The mechanism behind it belongs in the docs, behind a link when steps exist.
- **One closing `**To upgrade:**` line.** The command, then anything the upgrade asks beyond it. Every release from 0.5.0 on has one, also when the command is all. The sections before 0.5.0 were written from the commit history and carry the list alone.
- **Short.** One or two sentences per line. A release with two lines is complete.
- **Written when the change is made.** The line goes under `## [Unreleased]` in the commit that makes the change. The release headings are stamped by `harness/release-version.sh`, never by hand.

```markdown
## [0.6.1] - 2026-12-05

- `/ship` is now `/ship-it`. Claude Code reserves the name `/ship` and no longer loads the old skill.
- `/new-feature` and `/next` ask before they drop a slice in progress.

**To upgrade:** run `/materialize`, or `marketplace-setup` after the plugin update. It lists the old `ship` skill for removal.
```

The battery fails a release section with a sub-heading, with prose above the upgrade line, or without that line.

## Python Code Standards

Every Python tree in the repository, the shipped runtime, the producer tooling, the battery, the eval bench, and the tools, is held to the bar the harness ships to its consumers, realized for Python in [`docs/harness-code-standards.md`](docs/harness-code-standards.md). The design it must keep true is [`docs/harness-system-design.md`](docs/harness-system-design.md); its suites follow [`docs/harness-testing-principles.md`](docs/harness-testing-principles.md). The mechanical subset is the battery's lint, format, mypy, and import-boundary steps; the per-file-ignores table in `pyproject.toml` holds only the two blanket test exemptions; a new file never joins.

## Commit Convention

Format: `<type>(<scope>): <subject>`

| Type | Use When |
|------|----------|
| `feat` | New content or capability |
| `fix` | Correction to existing content |
| `docs` | Documentation changes (most commits here) |
| `refactor` | Restructuring without changing meaning |
| `build` | Dependency or toolchain version bumps (the `upgrade-deps` skill's commits) |
| `chore` | Maintenance, tooling, repo config |

Scopes: `go`, `java`, `docs`, `root`. Omit for cross-cutting changes.

Subject line: imperative mood, lowercase, no period, max 50 characters. The subject names the capability or outcome a reader would search the log for, never the mechanism: `feat: add product workspaces to the harness engine`, not `feat: fan the change set out over members`. The body opens with one sentence on what changed and for whom, then one bullet per touched area, then how it was verified.
