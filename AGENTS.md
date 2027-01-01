# AGENTS.md

This file provides guidance to the agent tool working in this monorepo.

## Project Overview

Agentic Coding Reference: a living reference for agentic coding principles, demonstrated through production-ready agent configurations in Go and Java Spring Boot.

This is a **documentation and reference** project, not an application. The primary output is guidance, patterns, and working agent configurations that others can learn from and adapt.

## Guiding Principle

The harness is the funnel good teams have always used, staffed with agents. It starts wide, with an open conversation between the human and the experts, and narrows through loops at every scale: test-first inside, review around it, design and requirements around that. Each loop catches what the one inside it cannot, which is how non-deterministic workers, human or model, arrive at a result that holds. It runs frugally in time and in money: work in parallel where it is independent, do only what earns its place, and give each job the expert and the model it needs.

A change to the harness holds this, or names what it trades. The four tests are in [`docs/agentic-harness.md` § How the Harness Behaves](docs/agentic-harness.md#how-the-harness-behaves): wide at the top, narrowed by loops, non-determinism as the input, frugal on both axes.

### How the Harness Is Improved

These five hold for every session that changes the harness. They are read before the first edit, and `/audit-harness` reads the change against them.

- **Quality and autonomy only go up.** No change weakens a result, or hands the human a decision the harness can settle, to save cost. Cost and speed count once both hold, because a project pays longest for what is hard to change.
- **Teach judgment.** The text describes good work and why it is good, so an agent can handle a case nobody foresaw. One or two examples in neutral words show it. Exact rules stay in two places. The pipeline's coordination depends on some: records, routing, write scopes and the harness invariants ([`docs/agentic-harness.md` § Principles Over Rigid Rules](docs/agentic-harness.md#principles-over-rigid-rules)). Others guard what neither a later loop nor git can repair: uncommitted work, what leaves the repository, and the product's security.
- **Improve in general.** A change answers a pattern seen in different projects, never one run or one eval task. A text that works only in one wording is not ready.
- **Small steps.** What works is improved, and a rewrite needs strong evidence. The first question is what can be removed or replaced.
- **One text for every model.** Claude is the main target, and a smaller model must still manage with the same text.

## Repository Structure

The lines below name each tree and the rule it carries. A doc's opening states what it covers.

- `docs/` holds the cross-cutting principles; [`docs/agentic-harness.md`](docs/agentic-harness.md) is the handbook, and [`docs/glossary.md`](docs/glossary.md) links each term's canonical home.
- Docs by question: the install steps every channel runs, [`harness/materialize-procedure.md`](harness/materialize-procedure.md); how `/next` reads a tracker, [`docs/backlog-connector.md`](docs/backlog-connector.md). Onboarding and channels, [`docs/adoption-guide.md`](docs/adoption-guide.md); what a project owns, [`docs/harness-project-api.md`](docs/harness-project-api.md); the tool comparison and each tool's known gaps, [`docs/cross-tool-strategy.md`](docs/cross-tool-strategy.md).
- `docs/adr/` is the decision log. Its index table is generated; never hand-edit it.
- `docs/images/` holds the figure sources; the `update-diagrams` skill owns them.
- `harness/` is the single canonical harness source: `core/` for every stack, `stacks/<stack>/` per stack, `init/` for the skeletons of project-owned files. Maintainer scripts: `harness/README.md`.
- `samples/` holds materialized instances of the harness. Their runtime is generated; never hand-edit it.
- `.scratch/` holds what the maintainer scripts write for one checkout: the built plugins, the exported branch trees, the push gate's record, step times and tool caches. Git ignores it, and deleting it is safe.
- `tools/` holds repo-level tooling: `harness-stats/`, `agent-dev/` and `agent-vm/` install at user level; `deck/` is the deck generator.
- `scripts/` holds the repo-level maintainer commands; every push goes through `scripts/push.sh`.
- `evals/` holds the eval bench; methodology in `evals/README.md`.
- `CHANGELOG.md` collects notes under Unreleased; `harness/release-version.sh` stamps them.

## Self-Contained Implementations

The `samples/go/`, `samples/java-spring-boot/`, and `samples/generic/` directories are **self-contained projects** — each with its own committed `AGENTS.md`, `docs/` briefs, `scripts/layout.toml`, and `scripts/stack.sh`, which binds the build checks. Go and Java carry a full build toolchain; the generic sample's bindings are stubs. Their runtime (agents, skills, hooks, schemas, engines) is materialized from `/harness` on the copy channel and committed. When working inside any of them:

- Follow that project's `AGENTS.md` — it is the authoritative source for build commands, conventions, and agent workflow.
- Do not apply Go conventions to Java or vice versa.
- The per-tool runtime (`.claude/agents/`, `.agents/skills/` with its copy `.claude/skills/`, `.github/agents/`, `.opencode/agents/`, `.vibe/agents/`, `.codex/agents/`) and the engine directory `scripts/agent-team/` are materialized from `/harness` and committed on the copy channel. Edit the source in `/harness` and re-materialize; never hand-edit a sample's runtime copy.

`samples/product-workspace/` is the bookstore, the product-workspace ADR's worked example: an umbrella and three sibling Spring Boot members over gRPC. The umbrella is a generic-stack consumer on the copy channel, materialized with the stack samples; its `scripts/layout.toml` declares the members and its `.claude/settings.json` carries the directory grants. The members carry no runtime and are ordinary Gradle projects. In this tree the four directories are one repository's subdirectories, so a harness run needs `materialize-workspace.sh`, which places them beside one another as four repositories in a scratch location. `bookstore/bookstore.sh` builds and runs the members from either place.

## What to Do at the Root Level

At the monorepo root, work is limited to:

- **Editing `docs/`** — Cross-cutting principles, the specialist agent workflow guide, and any new documentation.
- **Editing `docs/adr/`** — The reference's decision log: why the harness evolved. Record harness-level architecture decisions here, not in the samples (samples ship no ADRs; a consumer's decision log is its own). Pair each milestone with a timeline entry in `docs/project-history.md`. The index README's table is generated by `harness/render-adr-index.py`; never hand-edit it.
- **Editing `harness/`** — The canonical harness source (`core/`, `stacks/<stack>/`, `init/`) the samples materialize from. Harness changes go here, then `harness/materialize-samples.sh` re-materializes all three samples; never hand-edit a sample's committed runtime. Keep `core/` stack-agnostic (no language-specific fact) and the shipped runtime stdlib-only (no third-party import, no dependency manifest).
- **Building the plugins** — `harness/package-marketplace.py` builds them from `/harness` into `.scratch/marketplace/`, and `harness/propagate-harness.sh` runs it. They are published on the branch `marketplace` alone, which `harness/release-branch.sh` builds from the release tag ([ADR](docs/adr/2026-12-17-the-plugins-leave-main.md)).
- **Running evals** — `evals/run_eval.py` measures harness versions against the spring-petclinic SUT (fixed coordinates, epoch-resolved base); `/run-eval` runs a sweep and reports it through `evals/progress.py`; committed run folders and `TREND.md` land under `evals/results/`. `evals/compare_tools.py` runs one tagged version on every tool and builds `evals/results/TOOLS.md`. `evals/run_eval.py --trial agent-generalist` runs one generalist with one reviewer in the team's place, shown on a page of its own ([ADR](docs/adr/2026-12-30-a-trial-measures-one-generalist-against-the-team.md)). `evals/run_vibe.py` runs one task on Mistral Vibe and `evals/run_codex.py` one on Codex CLI, both outside the trend. With `--version <tag>` the run is recorded as a run folder and shown in `evals/results/TOOLS.md`. With `--trial` as well, it is shown on the trial's page instead. Methodology, tiers, and epoch rules: `evals/README.md`.
- **Editing `scripts/` and `.githooks/`** — The repo-level maintainer commands: the push command and the hook that reads its record. The battery lints both and scans them for network use.
- **Editing `README.md`** — The project overview and navigation.
- **Editing `CHANGELOG.md`** — A change a project notices gets one line under `## [Unreleased]`, in the commit that makes it. Style: [§ Changelog Entries](#changelog-entries).
- **Editing this file** — Monorepo-level instructions.
- **Cross-project consistency** — Ensuring patterns described in `docs/` are reflected in the sample implementations.

The root carries the canonical harness *source* (`harness/`) but never *runs* the harness — no live pipeline, no handoff ledger in `.scratch/`, no agent-teams continue-hook; those run in the samples that demonstrate it. The root authors and maintains the harness; the samples execute it. Eval sweeps are no exception: their pipelines run inside throwaway SUT clones under the gitignored `evals/.runs/`, never in the root tree itself.

## Root-Level Skills

Each skill's `SKILL.md` states when it runs and its limits.

| Skill | Purpose |
|-------|---------|
| `audit-harness` | Gate a change: the battery, the consistency audit, an adversarial review of the diff; `full` covers the samples |
| `review-harness` | Find where the bar could move: five read-only research agents, one prioritized report; never edits |
| `release-version` | Cut one lockstep version: bump, changelog notes, commit, tags, one commit on each of the branches `marketplace` and `agent-team`; stops before push |
| `scan-plugins` | Scan the packaged plugins and both generated branch trees, and hold the result against the recorded scan |
| `prepare-ship` | Fold the unpushed range before its push: one ADR per decision, one commit per concern; never pushes |
| `run-eval` | Run an eval sweep and report each cell beside the recorded range; asks first |
| `update-research` | Check upstream tool docs for drift in the version-stamped surfaces |
| `update-history` | Add executive-level milestones to `docs/project-history.md` |
| `update-diagrams` | Regenerate the figures in one house style; owns `docs/images/*.drawio` |
| `ideas` | Keep the owner's private ideas list; never copies an entry into anything public |
| `upgrade-deps` | Check pinned tool, plugin, dependency and model versions against upstream; bump and verify |
| `install-harness-statusline` | Install or update the statusline and cache-report tooling in `~/.claude/` |
| `install-dev` | Install or update all four dev commands and rebuild their images, in one run |
| `install-claude-dev` | Install or update the claude-dev tooling |
| `install-opencode-dev` | Install or update the opencode-dev tooling |
| `install-vibe-dev` | Install or update the vibe-dev tooling |
| `install-codex-dev` | Install or update the codex-dev tooling |
| `install-claude-vm` | Install or update the claude-vm tooling |
| `init` | Scaffold the project-owned files a consumer commits; never installs the runtime |
| `materialize` | Install or upgrade a consumer by replacing its harness-owned runtime |

**Maintainer loop** — the canonical statement of the order; other docs reference it, never restate it:

**Long work drifts.** Before each step, and again after the conversation was summarized, the agent rereads the section of the root brief that governs it. Before a harness edit, it also rereads [§ How the Harness Is Improved](#how-the-harness-is-improved). Where a step fits only if the brief is bent, the agent stops and asks.

1. Edit the source: `/harness`, root `docs/`, or a root skill. (`update-research` finds upstream drift worth an edit.) A doctor template or stack realization fragment is harness content that lands in every consumer's briefs. A change to one is measured by a dev sweep before it ships, and the eval fixture takes template changes one version at a time, never a backlog in one commit.
2. Tier 0, after every edit: `harness/verify-harness.py`. After a `/harness` edit, `harness/propagate-harness.sh` instead — it renders the agent mirrors, re-materializes the samples, builds the plugins, then runs the same battery. An edit to docs, root skills, `tools/`, or `evals/` touches none of `/harness`, `scripts/`, `.githooks/`, and the samples. For it, `harness/verify-harness.py --quick` runs the static checks and the version-pin sync. The `tools/` and `evals/` suites run whenever either tree carries a pending change and skip jointly, with a loud SKIP, when both are clean. It refuses while any derived tree is dirty, so it can never skip an affected check.
3. Before a `refactor` commit, the contract nets against a git worktree at the last commit: `harness/contract-nets.py --baseline <worktree>`. It runs the ledger replay and the two fuzz nets at the same time and reports them as one. A behavior-preserving change prints no difference. Tier 1, before committing a substantive change: `/audit-harness` (judgment scoped to the diff). Tier 2, before a release or periodically: `/audit-harness full`. A mechanical edit (typo, version pin) commits on tier 0. A rename, retirement, or default change that fans out across many surfaces warrants tier 2 even between releases.
4. Commit. At feature close, before the push, `/prepare-ship` folds the unpushed range: ADR drafts and their amendments into one ADR per decision, the commits into one per concern. It closes with the feature verdict, `/audit-harness` over the range. History is rewritable until published (ADR 2026-10-24, now in 2026-06-07-the-decision-log).
5. To ship: `/scan-plugins` holds the packaged plugins and both branch trees against the recorded scan, and a difference is closed before the cut. `/release-version` cuts the tagged lockstep version; then push. Every push goes through `scripts/push.sh`. It lists the commits and release tags the remote lacks, with the `marketplace` and `agent-team` branches and their tags, asks once, runs the battery with no connection open, then pushes. The pre-push hook, installed per clone with `git config core.hooksPath .githooks`, refuses a bare `git push` of a tree with no recorded pass ([ADR](docs/adr/2026-12-05-a-push-runs-the-battery-before-it-connects.md)). A `--version dev` eval sweep (`evals/README.md`) compares the candidate in the local, never-committed `evals/results/TREND-dev.md` before the cut. It is optional, except when an ADR since the last tag declares an acceptance arm: then the cut waits for its result.

## Pipeline Shape

The pipeline runs as four concentric loops — inner (TDD cycle), middle (PRD + design triage and review-until-approved for the slice), outer (slice selection), and architectural (structural review — planned for application code; runs today over the reference itself). The inner loop routes to the middle loop via consultation-request records when it discovers a question the triage didn't anticipate; the router returns control to the requester after the matching consultation-response. See [`docs/agentic-harness.md`](docs/agentic-harness.md) for the loop model and the definition of a slice. Each sample carries a trimmed agent-facing copy at `.agents/skills/handoff-routing/agentic-harness.md`; the intentional divergence is pinned in `harness/handbook-delta.expected`.

## Cross-Tool Compatibility

The root project is maintained with **Claude Code only**. The sample projects under `samples/` support five AI coding tools, and the compatibility rules from [`docs/cross-tool-strategy.md`](docs/cross-tool-strategy.md) apply there. The Mistral Vibe target is built from Vibe 3.1.5's source and documentation and passes the battery. Its known gaps are listed in [`docs/cross-tool-strategy.md` § Mistral Vibe Known Gaps](docs/cross-tool-strategy.md#mistral-vibe-known-gaps). The OpenCode target is built for OpenCode 2, from the documentation and source of 2.4.5. The Codex CLI target is built from the source and help text of Codex CLI 0.177.3 and undated documentation fetched 2026-12-12, and passes the battery. Its known gaps are listed in [`docs/cross-tool-strategy.md` § Codex CLI Known Gaps](docs/cross-tool-strategy.md#codex-cli-known-gaps). The recorded eval runs of each tool are in [`evals/results/TOOLS.md`](evals/results/TOOLS.md).

1. **`AGENTS.md` is the single rules file.** Do not create `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` beside it, here or in the samples: Claude Code then reads that file and skips `AGENTS.md`. Codex CLI does the same with an `AGENTS.override.md`. The battery's layout step fails on one at the root, in a sample, or in a workspace member.
2. **Skills live in `.agents/skills/`.** Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read that folder themselves. Claude Code reads `.claude/skills/` alone, so a project whose tools include `claude` holds a copy there. `materialize` rewrites the copy on every run: edit a skill in `/harness`, never in a sample. No sample holds a symbolic link at either folder, and none holds `.codex/skills/`, `.vibe/skills/`, `.github/skills/` or `.opencode/skills/`; the battery fails each. The root's own skills in `.claude/skills/` are the maintainer's Claude Code skills and stay there ([ADR](docs/adr/2026-12-12-the-skills-tree-follows-the-tools.md)).
3. **Agent definitions are tool-specific.** Claude Code uses `.claude/agents/`, Copilot uses `.github/agents/`, OpenCode uses `.opencode/agents/`, Mistral Vibe uses `.vibe/agents/`, Codex CLI uses `.codex/agents/`. Bodies stay identical across tools; only frontmatter differs. A Vibe or Codex mirror is TOML: a hand-owned head of top-level keys, then the rendered body as one string, `instructions` on Vibe and `developer_instructions` on Codex. In `/harness`, edit only the `.claude` copy — `harness/render-agent-mirrors.py` renders the mirror bodies and prunes mirrors whose base is gone; the battery gates a forgotten render. One exception: a `.claude` base carrying `variant-of:` has its own body rendered from its target — edit the target, never the variant's body.

## Writing Standards

All documentation must follow the [`document-writing` skill](harness/core/.claude/skills/document-writing/documentation-standards.md) — document ownership boundaries, cross-reference rules, prohibited patterns, and the validation checklist. Two rules govern every root edit:

- Maximum 30 words per sentence. No filler.
- Replace adjectives with data. No prohibited words without supporting measurements.

The root `README.md` invokes the pitch exception from Voice and Register: its reader address is deliberate — never rewrite it to third person. ADRs keep their decision-time voice as written.

### Changelog Entries

`CHANGELOG.md` is written for a person whose project uses the harness. A release is one flat list: one line per change a project notices, in the project's terms, the most disruptive first. One `**To upgrade:**` line closes it. A change to the deck, the eval bench, the battery or the maintainer tooling gets no line; it stays in the milestone timeline. The line is written in the commit that makes the change; the release headings are stamped by `harness/release-version.sh`. The full style and its example are in the [`release-version` skill § Changelog style](.claude/skills/release-version/SKILL.md#changelog-style), and the battery fails a section that breaks it.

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

A commit message and a pull request body carry no `Claude-Session:` line. The repository is public, and the line links a private session. A `Co-Authored-By` line stays.
