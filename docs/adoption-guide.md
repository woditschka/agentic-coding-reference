# Adoption Guide

How to run **agent-team**, the specialist team this reference ships, in a real project: onboarding, upgrading, the ownership contract, the distribution channels, and the optional tooling around the pipeline. The [README](../README.md) carries the concepts and the pitch; this guide carries the procedures. Every command runs from a clone of this reference unless noted.

## Adopt in a Project

One command adopts a project; the same command upgrades it later. The harness adopts a project; it never scaffolds one. The target must already hold its build. The project keeps everything it owns: `AGENTS.md`, `scripts/layout.toml`, `scripts/stack.sh`, `scripts/backlog.sh`, and the seven `docs/` briefs. The runtime (skills, agents, hooks, schemas, scripts) installs beside them and is completely replaced on every upgrade. The one decision up front is delivery. **Copy**, the default, installs from a clone of this reference: runtime committed with the project, diffable in review (**manifest** is its gitignored variant). **Marketplace** installs as a plugin, no clone needed ([plugin-shipped init](adr/2026-06-14-distribution-channels.md)). Semantics and switching: [Distribution channels](#distribution-channels).

```bash
# Default path — from a clone of this reference:
$ git fetch --tags && git checkout $(git describe --tags --abbrev=0 origin/main)   # latest release, not main
$ claude
> /materialize ../my-service      # onboard — and later upgrade: the same command
```

```bash
# Installer alone — from the branch agent-team, in any of the five tools:
$ git clone --branch agent-team --single-branch https://github.com/woditschka/agentic-coding-reference.git agent-team
$ cd agent-team && claude --add-dir ../my-service      # the other tools: the branch's README
> /materialize ../my-service      # the same command; git pull brings the next release
```

```bash
# Plugin path — in the target project's session, no clone needed:
> /plugin marketplace add woditschka/agentic-coding-reference#marketplace
> /plugin install agent-team-go@agent-team   # or agent-team-spring-boot / agent-team-generic
# restart the tool — plugin skills load at session start
> /agent-team:materialize   # scaffold a new project, install the engine sliver; run again per plugin update
```

Each path ends the same way: open the project in the chosen tool, describe a feature, and the pipeline takes it from there. The install validates itself. `/materialize` lays the harness test suites down, runs them, and runs the blocking doctor. On the copy channel `[harness] suites` in `scripts/layout.toml` says whether the project commits those suites: `ignored`, the default, keeps them out of git, and `committed` tracks them for a project that changes the engines. Under `committed` an upgrade first shows what the project changed in the engines since its installed release, replaces the runtime, and proposes each change again on the new engines, one yes at a time. The plugin's install compares the copied engines with the plugin's checksums and starts each one; a plugin carries no test suite. Each install or upgrade, on either path, ends with `/audit-docs` over the briefs, and the owner decides on its findings; it also runs on demand. A project with existing code drafts its briefs from the source first with `/derive-briefs` ([Brownfield](#brownfield-fill-the-briefs-from-the-code)). The clone path's full procedure: [Onboard or upgrade: the steps](#onboard-or-upgrade-the-steps).

The monorepo root ships skills that form a bidirectional loop between this reference and real projects. They run from the root in Claude Code, `/materialize` also from the [installer branch](#installer-branch) in any of the five tools, and detect the stack from the target's build marker. The marker table lives in the [`init` skill](../.claude/skills/init/SKILL.md), its code home in `harness/registry.py`. `/materialize` runs reference → project; `/harvest` runs the opposite direction, pulling generalizable improvements from the project back into `/harness`: language-agnostic findings land in `core/`, stack-specific ones in `stacks/<stack>/`.

Complete replacement of the harness-owned runtime makes onboarding and upgrading the same operation; the command table below names the entry points. Both run the ten steps of [`harness/materialize-procedure.md`](../harness/materialize-procedure.md); each skill binds them to its installer. Project-owned files (briefs, `layout.toml`, `stack.sh`, `backlog.sh`, `AGENTS.md`) are never rewritten; two exceptions hold. The harness-managed chapters inside `AGENTS.md` are refreshed in place on every upgrade. A project that still carries its rules as `CLAUDE.md` has the file renamed to `AGENTS.md`, content unchanged. Two authored rules files stop the upgrade for a merge. Claude Code 2.1.281 is the lowest supported version ([cross-tool-strategy.md § Rules Files](cross-tool-strategy.md#rules-files)).

| Command | Direction | What it does |
|---------|-----------|--------------|
| `/materialize <project-path>` | Reference → project | Detect the stack; scaffold project-owned files via `/init` if missing; **completely replace** the runtime from `/harness`; remove stale orphans; keep project extensions (ask when unsure); fold a legacy `CLAUDE.md` into `AGENTS.md`; respect the project's declared channel; verify the installed suites; validate with the doctor. |
| `/agent-team:materialize` | Plugin → project | The same ten steps from the installed plugin, in the project's own session: scaffold via the plugin's `init` if missing, install the engine sliver with `setup.sh`, classify what an older release left, compare the seeded files with their templates, run the doctor. |
| `/harvest <project-path>` | Project → reference | Diff a real project against the materialized harness. Classify each change as **harvest** (generic improvement), **skip** (domain-specific), or **ask** (ambiguous). Auto-generalize domain patterns on the way back (`REQ-DL-*` → `REQ-XX-*`, `internal/render/render.go` → `internal/example/handler.go`); route language-agnostic improvements to `core/`, stack-specific ones to `stacks/<stack>/`, and a brief's Language Realization rules to the stack's fragment. |

<a id="installer-branch"></a>**The installer alone.** Each release after v0.6.5 also publishes the installer on the branch `agent-team`, without the samples, the evals and the documentation ([ADR](adr/2026-12-16-the-agent-team-ships-as-files-on-a-branch.md)). Its `/materialize` is the command above, and each of the five tools finds it there. A clone of the branch follows each release through `git pull`. The tag `cp-v<version>` names one release. The branch serves the copy and the manifest channel and refuses a marketplace project. Its README holds the start command per tool. `/harvest` runs from the main branch alone.

### What the machine needs

| Need | Why |
|---|---|
| `python3` 3.11 or later, first on the `PATH` | The harness scripts and hooks run on it. They use the standard library only. |
| `git` and `bash` | The change set is read from git; the gate and the setup script are shell. |
| The project's own build | The harness adopts a project that already builds. |

Python 3.11 is the floor: the oldest Python that still receives upstream security fixes. The floor moves when that Python reaches the end of upstream support, October 2027 for 3.11. CI runs the engine suites on the floor and on the newest release, 3.11 and 3.15.

An older `python3` is refused in one line, by the plugin's install before it writes and by every script and hook at start:

```
handoff.py: needs Python 3.11 or later, found 3.9.6 at /usr/bin/python3. Install Python 3.11 or later and put it first on the PATH.
```

The stock `python3` of macOS is 3.9. `python3 --version` shows what a session runs.

The harness is developed and tested on macOS, and CI runs its engine suites on Linux. It is not tested on Windows; WSL 2 gives it a Linux to run on.

### Onboard or upgrade: the steps

Step 1 runs in the shell; every later step is a skill, run inside Claude Code from the monorepo root via `/skill-name <args>`. On the installer branch, the start command per tool is in its README. The same command onboards a new project and upgrades an existing one.

1. **Check out the latest release.** In a clone of this reference: `git fetch --tags && git checkout $(git describe --tags --abbrev=0 origin/main)`. `main` may carry unreleased work stamped with the previous release date. A clone of the installer branch is a release already, and `git pull` brings the next.
2. **Provide a build skeleton.** The target must already hold a recognized build marker (the [`init` skill](../.claude/skills/init/SKILL.md)'s marker table); `/materialize` detects the stack from it and never generates build files. Create one with `go mod init`, `gradle init`, or Spring Initializr, or copy a `samples/` implementation as a starting template. A target with no recognized marker falls back to the **generic** stack: run `/materialize`, then bind the build in `scripts/stack.sh`.
3. **Run `/materialize <project-path>`** from the reference root. On a new target it answers two prompts, project name and description, and asks which tool surfaces to install. The channel is **not** prompted: it is detected, defaulting a greenfield target to **copy** (see [Distribution channels](#distribution-channels)).
4. **It scaffolds, installs, and validates.** A new target gets its project-owned files first (via `/init`): `AGENTS.md`, `.claude/settings.json`, `scripts/layout.toml`, `scripts/backlog.sh` (the `/next` tracker connector, unbound until a team binds it), `scripts/stack.sh` (what each build check runs), the seven `docs/` briefs, and the `.gitignore` block. A project whose tools include `vibe` also gets `.vibe/config.toml` and `.vibe/hooks.toml`. One whose tools include `codex` gets `.codex/config.toml` and `.codex/hooks.json`. The runtime install then runs per the command table above, ending with the doctor. The run closes with `/audit-docs` over the briefs on the strongest model the project has configured; its findings go to the owner, and nothing is rewritten unasked. On an upgrade, a `layout-gate-verbs` failure means the project's `[gate].verbs` predates a verb the gate now requires; `/materialize` proposes the one-line insertion.
5. **Commit.** Under the copy channel the runtime is committed with the project; under manifest it stays gitignored.

```bash
$ cd agentic-coding-reference
$ git fetch --tags && git checkout $(git describe --tags --abbrev=0 origin/main)
$ claude

# Onboard a new project — scaffolds project files, then installs the runtime.
> /materialize ../my-service

# Upgrade an existing project — same command. Reinstalls the runtime, prunes
# orphans, keeps project skills/agents, runs the doctor and the docs audit.
> /materialize ../my-existing-service

# Harvest — pull improvements from the project back into the reference.
> /harvest ../my-existing-service
```

An upgrade works from v0.2.0 or later; an older install is offered a fresh one ([§ The upgrade window](#the-upgrade-window)).

A slice in progress during an upgrade carries no recorded starting commit. Its next review takes the full reviewer roster over everything not yet on the default branch.

Two record rules refuse what earlier versions accepted. A `build-pass` without a coverage trace is refused for any slice with a `prd-entry`, so a slice in progress records the trace on its next build. A `prd-entry` with more than twelve acceptance criteria is refused at append. Ledgers written before the upgrade stay valid.

### Brownfield: fill the briefs from the code

Onboarding scaffolds four `docs/` briefs as structure-only stubs and three with house defaults. A greenfield project fills the stubs as it goes. A project adopted with a history already answers them, in its source rather than in prose. **`/derive-briefs`** reads that answer out, and runs inside the target project rather than from the reference root.

It marks every statement with how it is known: *derived* from code, *confirmed* by a human with the date, or *not recoverable*. The rule it enforces is that observed behavior is not an intended requirement. Code records that a decision was made, never why. A survey presenting an observation as a settled intention invents institutional memory a later reader cannot tell from the record.

Worked example: the upstream project [`spring-petclinic`](https://github.com/spring-projects/spring-petclinic) at commit `88e37c1`, onboarded on the plugin path ([§ Adopt](#adopt-in-a-project)). The project commits only its own files (`AGENTS.md`, `scripts/layout.toml`, the briefs); the runtime arrives as a plugin plus a gitignored engine sliver. Then, in the project session:

```bash
$ cd spring-petclinic && claude
> /agent-team:derive-briefs            # survey the codebase, draft the briefs
> /agent-team:audit-docs               # doctor (structure) + judgment review
```

The survey produced 16 requirements from the boundary surface and 25 contracts, 19 of them linked to a requirement and six recorded as serving none. It added seven domain terms and seven ADRs whose Context and Options Considered it recorded as not recoverable: the reasoning predates the repository, and no interview can recover it. The owner then withdrew one requirement as an implementation artifact.

It also recorded five known defects rather than writing them up as intent. One is a duplicate pet name surfacing as an error page under MySQL ([ADR 2026-07-31](adr/2026-06-13-documentation-standards.md)). It was visible only because deriving the requirement exposed a divergence no test in the default suite observes.

The briefs it writes are a first draft. Open questions go to the project's owner, and each answer that lands becomes a confirmed statement with its date; the rest stay open and stay marked. `/derive-briefs` writes `docs/` and nothing else. A defect it records becomes a slice the pipeline runs later, against the requirement the survey wrote.

### Project-controlled options

Seven knobs live in the target's `scripts/layout.toml` `[harness]` table. `/init` writes the first five at onboarding; to change one later, edit the table and re-run `/materialize`.

| Option | Values | Effect |
|---|---|---|
| `channel` | `copy` *(default)* · `manifest` · `marketplace` | Whether the runtime is committed, gitignored, or shipped as a plugin. Detected on onboarding (marketplace is declaration-only); switching is manual ([Distribution channels](#distribution-channels)). |
| `tools` | any of `claude`, `copilot`, `opencode`, `vibe`, `codex`; `/init` takes the list as named | Which AI-tool agent surfaces are installed. No optional tool is pre-selected: `/init` asks, and an omitted tools argument to `init.py` scaffolds `claude` alone. A layout whose `[harness]` table lacks the key is read as the surfaces on disk. `/materialize` installs only these and never adds one on upgrade. With `vibe`, `/init` also scaffolds the project-owned `.vibe/config.toml` and `.vibe/hooks.toml` ([Mistral Vibe](#mistral-vibe-one-time-setup)). With `codex`, it scaffolds `.codex/config.toml` and `.codex/hooks.json` ([Codex CLI](#codex-cli-one-time-setup)). |
| `extensions` | runtime-relative paths | Skills or agents the project added under the runtime tree. A file in `scripts/` beside `agent-team/` is the project's and needs no entry. `/materialize` keeps them, never prunes them, and the doctor leaves them tracked. |
| `extra_reviewers` | reviewer names (`*-reviewer`) | Reviewers added to the parallel review gate, on top of the mandatory four-reviewer floor. Naming, body, and extension constraints: [the API spec](harness-project-api.md#briefs-feed-agents-data-files-feed-engines). |
| `auto_grade` | `true` *(default)* · `false` | Whether the pipeline auto-dispatches the terminal, advisory change-grader after the roster approves. Semantics and the fail-open rule: [the API spec](harness-project-api.md#briefs-feed-agents-data-files-feed-engines). |
| `prd_max_words` · `system_design_max_words` | word counts | Raise the doctor's doc word ceilings; absent means the defaults. `/init` does not write them. Defaults and semantics: [the API spec](harness-project-api.md#briefs-feed-agents-data-files-feed-engines). |

Three more surfaces sit in the same file. The `[gate]` table binds the build verbs per stack. The gate is run in full each time, and the harness never skips part of it. Build-tool caching is the project's way to a faster gate, and the doctor warns on a gate command that forces a full rebuild. The optional `[review]` table sizes review dispatch to the change's risk; anything unclassifiable fails closed to the full roster. The optional `[conventions]` table overrides the conventions map's syntax. The `[review]` and `[conventions]` tables read the stack's shipped defaults from `scripts/agent-team/layout-defaults.toml`, a harness-owned file the runtime replaces on upgrade, so a project's layout never restates stack syntax. Key semantics: [the API spec](harness-project-api.md#briefs-feed-agents-data-files-feed-engines); mechanics and rationale: [Risk-Proportional Review Dispatch](adr/2026-06-18-the-reviewer-roster.md).

### Customize after onboarding

The scaffolded files are the project's to fill; `/materialize` never rewrites them ([§ Adopt](#adopt-in-a-project) carries the one managed-chapter exception, [Brownfield](#brownfield-fill-the-briefs-from-the-code) the from-source draft). Run **`/audit-docs`** to check the content: it runs the structural doctor first, then the advisory judgment review, and reports both. See [The Harness–Project Contract](#the-harnessproject-contract) for the ownership split.

1. **Fill the four structure-only briefs** — `docs/prd.md`, `docs/system-design.md`, `docs/ubiquitous-language.md`, and `docs/adr/` carry the project's requirements, architecture, vocabulary, and decisions.
2. **Tune the three house-default briefs if the project's rules differ** — `docs/testing-principles.md`, `docs/architecture-principles.md`, and `docs/security-principles.md` arrive filled with the harness's default policy and work as-is. They are the extension points for testing, architecture, and security principles: change them here when the project's rules differ from the defaults. The team agrees the norms; a session on the opus-tier pin writes the brief from that discussion, so the text carries each principle with its reason rather than a hand-written rule list ([Principles Over Rigid Rules](agentic-harness.md#principles-over-rigid-rules)).
3. **Fill the Security Context** in `docs/system-design.md` — the security-reviewer reads the project's security profile from the brief.
4. **Seed § Scale and Load** in `docs/system-design.md` where a figure is already known — the design owner adds a row per scaling path at triage, so an empty section costs nothing; a figure nobody knows is written as "unrecorded, treated as bounded".
5. **Adjust `scripts/layout.toml`** — set the module-derivation rules and `prod_roots` to the project's package layout. Classify generated sources deliberately: exclude code generated from external API models (OpenAPI, protobuf) from `prod_roots`, or give it its own module rule. An unclassified path flows to the grader's cautious default.
6. **Run `/audit-docs`** once the briefs have content. It runs the doctor (structure) then the judgment review, auditing each doc on its own and against the others.
7. **Start the first slice.** Open the project in the chosen tool, `cd <project>` then `claude` (or `copilot`, `opencode`, `vibe`, `codex`), and describe the feature. To run on an open-weight provider instead of the pinned Anthropic models, map the pins first ([open-weight models](open-weight-models.md#the-mapping)). The pipeline takes it from there; `/next` recommends the next requirement from PRD coverage.

Improvements discovered while shipping real features flow back into the template via `/harvest`. Template improvements flow out to every downstream project via `/materialize`. Neither direction overwrites domain work.

## The Harness–Project Contract

The dependency runs both ways. Agents enforce a project's briefs as their own convictions, so a vague or self-contradicting brief degrades every dispatch that reads it. The project, in turn, accumulates truth no upgrade may clobber: requirements, decisions, policies. The boundary that protects both is a versioned API at spec 0.2.0 ([`harness-project-api.md`](harness-project-api.md)), not a convention. Why an API rather than shared documents: [the docs-as-API ADR](adr/2026-06-12-docs-as-harness-project-api.md).

The API is an **open–closed boundary**. The opinionated core is closed: a project never edits it, and an upgrade replaces it wholesale. The project extends from outside instead. It rewrites the three house-default briefs to its own testing, design, and security philosophy, adds its own skills and agents, and selects its tool surfaces. Each extension is a declaration the project owns, so an upgrade refreshes the core without ever colliding with it. That keeps the harness maintainable across consumers: one source evolves, and no project forks it to specialize.

A project owns seven briefs under `docs/`. Four arrive as structure only (`prd.md`, `system-design.md`, `adr/`, `ubiquitous-language.md`); their content is the project's from the first line. Three arrive as filled defaults carrying the harness's house policy (`testing-principles.md`, `architecture-principles.md`, `security-principles.md`): the **adaptation points** a project rewrites to its own philosophy. The full roster and owning agents are specified in [`harness-project-api.md` § File Roster](harness-project-api.md#file-roster); each brief's required sections follow it there.

A rewritten default is policy, not drift. The three defaults open by naming what the project may rewrite and what is kernel-fixed. The harness materializes a missing brief from its template and never writes an existing one.

Upgrades replace only the runtime: skills, agents, hooks, schemas, scripts. The rules-file rename below is the exception. A project that needs its own skill or agent declares it in `[harness] extensions`. The harness keeps it beside its own runtime and never prunes it on upgrade: the runtime-side counterpart of a rewritten brief.

That runtime executes on the host: the engines under `scripts/agent-team/` and the hook scripts under `.claude/hooks/` that fire on the session's start, its tool calls, and its end. What it carries, and what checks it, is part of the contract.

It carries **no third-party dependencies**. Every import resolves to the Python standard library or a module in the same directory, and it ships no dependency manifest. A battery step enforces both, so the claim cannot go quietly stale. A CI workflow runs that battery on every push to `main` and every pull request. At install, `/materialize` runs the vendored suites it just copied and fails loudly when one breaks.

Each check bounds what it guards: [materialize-time verification](adr/2026-06-11-materialize.md) states its own limits. None of it replaces the operator's own evaluation; the [Disclaimer](../README.md#disclaimer) and the [MIT License](../LICENSE) govern use.

Underneath the briefs, four disciplines are kernel: TDD-first, strategic DDD, spec-driven delivery, and the form contract. They are fixed because the machinery breaks without them. The pipeline procedure, its gates, its records, and the reviewers' checks are kernel too. A brief sets what a check holds the work to, never whether it runs; the procedure changes only through the `scripts/layout.toml` settings. What each fixes, what stays project-owned, and the admission test are specified in [`harness-project-api.md` § The Kernel](harness-project-api.md#the-kernel--what-no-brief-can-vary).

### The architecture default

`architecture-principles.md` ships an opinionated default: the domain core is the fixed point, infrastructure a swappable boundary around it, and a request crosses the four layers in one direction. The layer walk, the persistence spectrum, and the default catalog live in the shipped brief itself, the template every project receives. The five closed protections are owned by [`ddd-principles.md` § Properties Are Kernel](ddd-principles.md#properties-are-kernel-patterns-are-brief-variable). Everything outside them (mapping mechanism, ACL implementation, persistence ideology, annotation policy) is adapted by editing that one brief. Rationale and the open–closed decision: [`ddd-principles.md`](ddd-principles.md) and [its ADR](adr/2026-06-26-ddd-open-closed.md).

Enforcement follows the same ownership split. The `doctor` skill is deterministic and blocking: stdlib Python, CI-runnable. It checks all seven briefs present, required sections and numeric slots filled, the reviewer-roster floor intact, and no harness-owned handbook docs left in `docs/`. It verifies structure, never the project's choices. The `audit-docs` skill is the human-facing entry point: it runs the doctor first, then adds the judgment and advisory pass. That pass asks whether the project's principles are enforceable, contradiction-free, and carry their rationale, each on its own and against the others. It can question a policy; it cannot override one. It is also how harness evolution reaches a project-owned file. A new expectation arrives as a finding with an offered draft, applied only with operator consent, never as a write.

Facts enforced by judgment live in briefs. Facts consumed by deterministic engines live in `scripts/layout.toml`: test file globs, the test-name regex, and the `[harness]` table's channel, tool surfaces, and declared extensions. Stack syntax ships in the harness-owned `scripts/agent-team/layout-defaults.toml`, which `layout.toml` overrides key by key. Each skill declares the briefs it reads in frontmatter; the `audit-agents` skill audits those declarations against the expectations manifest (a judgment check, not a doctor gate).

### Distribution channels

The contract holds on every distribution channel; only the delivery of the runtime differs, and the project-owned files stay committed on all of them. The section serves four situations: choosing a channel (the table), installing from the marketplace, switching channels, and upgrading a marketplace install.

<p align="center">
  <img src="images/harness-lifecycle.drawio.png" width="720" alt="One /harness source fans into three channels — copy, manifest, and one marketplace plugin per stack — feeding a consumer project, with a harvest return path back to the source.">
</p>

| Channel | Runtime delivery | Git state | When |
|---|---|---|---|
| **Copy** *(default)* | committed into the project | runtime tracked; the doctor fails a runtime file git ignores | The default. Self-contained, version-controlled, diffable in code review — the mode all three samples use. |
| **Manifest** | materialized from the `/harness` source into the project's native tool locations | runtime gitignored, doctor-enforced untracked | Opt in to keep the repo lean and pin the runtime to a single source. |
| **Marketplace** | tool surfaces (skills, agents, hooks) ship as a plugin; the plugin bundles the engine sliver (scripts, schemas, templates) and its `materialize` skill installs it project-side | runtime gitignored, doctor-enforced untracked | `harness/package-marketplace.py` renders the runtime into one plugin per stack under one `.claude-plugin/marketplace.json`. Read by Claude Code. |

`/init` **resolves the channel; it does not prompt.** It uses an explicit invocation argument (`/init <path> marketplace`) or an existing `[harness] channel` declaration; marketplace arrives only those two ways. Failing both, it infers from git state (committed runtime → copy, gitignored → manifest), and a greenfield target defaults to **copy**. `/materialize` then respects whatever is declared and never flips it.

**Switching is manual** and rare:

- **copy → manifest:** set `[harness] channel = "manifest"`, append the runtime block from `harness/init/core/gitignore-runtime.txt` to `.gitignore`, then untrack the now-ignored runtime: `git rm -r --cached --ignore-unmatch <runtime paths> ':!<extension>'`, with one exclusion per path in `[harness] extensions`. Then run `python3 harness/materialize.py record-extension <project> <extension>` from the clone for each, which writes its re-include line.
- **manifest → copy:** set `[harness] channel = "copy"`, remove the runtime section of that block from `.gitignore` (keep `.scratch/` and the local-file sections above it), then `git add` the runtime and commit.
- **copy → marketplace:** set `[harness] channel = "marketplace"`. Delete the plugin-delivered surfaces from tree and index: `git rm -r .claude/agents .claude/skills .agents/skills .claude/hooks`. Untrack the engine sliver (`git rm -r --cached` on the remaining runtime paths: the list is `RUNTIME_PATHS` in `scripts/agent-team/doctor.py`; a declared extension is excluded and re-included as above; project-owned `settings.json` and `scripts/layout.toml` stay tracked). Remove the `.claude/hooks/` matchers from `.claude/settings.json`: the plugin's own `hooks.json` registers the hooks from its cache, and the doctor's hook-registration check fails a leftover matcher. Then install the plugin (below); its `materialize` skill refreshes `.gitignore` and re-installs the sliver. `/materialize` handles the sliver too: it installs only the sliver on this channel.
- **marketplace → copy:** set `[harness] channel = "copy"` and run `/materialize` from a clone of the reference or of its branch `agent-team`. It installs the files, and proposes to remove the runtime section from `.gitignore` and the plugin's entries from `.claude/settings.json`. Commit the result. Each machine then uninstalls the plugin: `/plugin uninstall <plugin>@agent-team`, with the plugin's name from the list below.

**Installing from the marketplace.** The branch `marketplace` is the marketplace: one root `.claude-plugin/marketplace.json` listing one plugin per stack: `agent-team-go`, `agent-team-spring-boot`, `agent-team-generic`. The plugins serve Claude Code alone. A project on Copilot CLI, OpenCode, Mistral Vibe or Codex CLI takes the copy or manifest channel, and the doctor warns when a marketplace project declares one of them ([ADR](adr/2026-12-06-the-marketplace-serves-claude-code-alone.md)). The install commands are the plugin-path block in [§ Adopt](#adopt-in-a-project) (`claude plugin marketplace add …` from a shell works equally). Both skills carry the shared namespace and run in the project session. Marketplace onboarding needs no clone of the reference.

**The plugins alone.** From v0.6.3 each release publishes the plugins on the branch `marketplace`, without the source, samples and documentation ([ADR](adr/2026-12-07-the-plugins-ship-alone-on-a-branch.md)). The ref `#marketplace` follows each release, and `#mp-v<version>` stays at one. After v0.6.6 neither the default branch nor a `v<version>` tag holds a plugin. A marketplace added without a ref, or at `main`, is removed and added again with `#marketplace`; a settings entry gets that `ref`. An entry at `v<version>` gets `mp-v<version>` ([ADR](adr/2026-12-17-the-plugins-leave-main.md)). In the settings form below, the same branch or tag name is the value of `ref`.

The restart is load-bearing: plugin *skills* register at session start. `/reload-plugins` refreshes an already-installed plugin mid-session, but its "skills" count covers only a plugin's `commands/` directory, so `0 skills` after a reload is not evidence the skills are missing.

**Project-scoped install (team onboarding, version pinning).** A project can declare the marketplace and plugin in its committed `.claude/settings.json`, so every collaborator gets the same harness version. How those collaborators then split the work: [`human-teams.md`](human-teams.md).

```json
{
  "extraKnownMarketplaces": {
    "agent-team": {
      "source": { "source": "github", "repo": "woditschka/agentic-coding-reference", "ref": "mp-v0.7.3" }
    }
  },
  "enabledPlugins": { "agent-team-spring-boot@agent-team": true }
}
```

The version-stamped install caveats live in [cross-tool-strategy.md § The Gotchas](cross-tool-strategy.md#the-gotchas), the surface `update-research` refreshes. They cover the first-trust install offer, the per-machine plugin install, container-reachable marketplace sources, and one registration route per name. Switching harness versions for a test is a `ref` edit (or `claude plugin marketplace add <https-url>.git#<tag>`), a marketplace update, and a run of the plugin's `materialize` skill.

Plugin skills carry the **shared `agent-team` namespace**: a consumer types `/agent-team:…`, not `/…`. The marketplace *entry* name (`agent-team-go`) keys installs, the plugin cache, and `enabledPlugins`; the plugin name (`agent-team`) is the skill prefix ([namespace ADR](adr/2026-06-14-distribution-channels.md)). Enable one harness plugin per project. Two enabled in one session shadow each other's skills. Only user-typed entry points carry the prefix; the pipeline's own agent-to-agent skill use is by intent, so the namespace stays internal. The plugin's `materialize` skill installs the engine sliver project-side and gitignores it. Project-owned files come from the plugin's own `/agent-team:init`: bundled skeletons, marketplace channel declared by construction. A reference clone's `/init <path> marketplace` stays equivalent.

**Upgrade note — the Junie retirement.** A layout that declares `junie` in `tools`, as v0.2.0 to v0.3.10 scaffolded it by default, is rejected with the valid list; drop the name and run the upgrade again. The former `.junie/` files are retired paths: `/materialize` removes them, and the plugin's setup names them for removal by hand ([ADR](adr/2026-06-14-distribution-channels.md)).

**Upgrade note — the backlog connector.** A project onboarded before v0.4.1 has no `scripts/backlog.sh`. `/materialize` scaffolds the missing file through `init`, and the doctor warns until it exists.

**Upgrade note — the engine directory.** The harness's engines sit in `scripts/agent-team/` ([ADR](adr/2026-12-04-harness-engines-sit-in-one-directory.md)). The hook scripts Claude Code runs stay in `.claude/hooks/`, which Claude Code protects from a write by a sandboxed command. `/materialize` rewrites the former engine paths in `.vibe/config.toml`, `.vibe/hooks.toml` and a generic stack's gate command. It lists the former engine files as retired on the install that creates the directory, for the skill to remove. It adds `Edit(/scripts/agent-team/**)` to `permissions.ask`, so Claude Code asks before an edit of that directory. The rule covers the edit tools: a command a session runs writes the directory without a prompt, where `.claude/` is protected from a sandboxed command. A former path in the project's own `AGENTS.md` or briefs is edited by hand.

**Upgrade note — the `ship-it` rename.** Claude Code reserves `/ship`, so the commit-and-push skill is `/ship-it` ([ADR](adr/2026-12-05-the-commit-and-push-skill-is-ship-it.md)). A project installed before the rename holds a `ship` skill that Claude Code does not load; `/materialize` lists it for removal.

### Leaving a Copilot plugin

v0.6.1 is the last release with the `agent-team-<stack>-copilot` plugins. A project that installed one moves to the copy channel in three steps:

1. Set `[harness] channel = "copy"` in `scripts/layout.toml`, and list `copilot` in `tools`, adding it when absent.
2. Run `/materialize <project-path>` from a clone of this reference. It installs the skills, the Copilot agents under `.github/agents/`, and the engines.
3. Remove the plugin in Copilot CLI, and remove the harness runtime block from `.gitignore`, so the runtime is committed.

### The upgrade window

A release upgrades a project from v0.2.0 or later, at least until 2027-06-30 ([ADR](adr/2026-12-17-the-upgrade-floor-moves-by-decision.md)). The version number of the release plays no part.

| Installed | Upgrading to the current release |
|---|---|
| v0.2.0 (2026-08-01) or later | upgraded |
| older | fresh install offered |

After that date the oldest supported release moves only by decision, and every release is upgraded for at least six months after it came out. The changelog announces a move in an earlier release.

**Which release a project holds.** The first line of `AGENTS.md` carries the release date of the installed harness: `<!-- harness: 2026-12-05 -->`. An install older than v0.5.0 carries it in `CLAUDE.md`. The [changelog](../CHANGELOG.md) names the release of each date and what each release asks of a project.

**What an older install sees.** The install compares that date with the oldest release it upgrades, before it writes anything. An older project gets this, from `/materialize` and from `/agent-team:materialize` alike, with exit code 3:

```
CLAUDE.md records a harness of 2026-07-14.
This release upgrades an install of v0.2.0 (2026-08-01) or later.
Nothing was written.
A fresh install replaces the harness runtime, keeps every project-owned file, renames a CLAUDE.md to AGENTS.md, and runs no other cleanup: run again with --fresh.
```

A rules file with no date beside an installed runtime gets the same stop. A project with no rules file, or with no runtime, is a first install and is asked nothing.

**Two ways forward.**

| | Fresh install | Step through the lines |
|---|---|---|
| How | Answer yes when the skill offers it; by hand, `harness/materialize.py <stack> <target> --fresh` or `setup.sh --fresh` | Install the newest tag of each minor line in between, oldest first |
| Runtime | Replaced with the current one | Replaced at each step |
| Project-owned files | Kept: `AGENTS.md`, the briefs, `scripts/layout.toml`, `.claude/settings.json`, the project's own skills and agents | Kept |
| Files an older harness left | The skill lists each one and proposes its removal; nothing goes without a yes | Removed by each line's own cleanup |
| Guarantee | Supported by every release | None: an older release may no longer install with current tools |

After a fresh install the doctor reports what the project-owned files lack against the current contract, and `/audit-docs` proposes the brief changes.

**What leaves with the window.** An upgrade aid stays as long as a release it serves is supported. The fold of a legacy `CLAUDE.md` serves installs older than v0.5.0. The upgrade notes under [Distribution channels](#distribution-channels) cover the window and leave with it.

### Upgrading across the rules-file rename

A project whose rules file is `CLAUDE.md` is moved to `AGENTS.md` by the upgrade, the one file every supported tool reads ([ADR](adr/2026-11-24-agents-md-as-the-rules-file.md)). The upgrade is the command of the project's channel: `/materialize` on the copy and manifest channels, the plugin update followed by `/agent-team:materialize` on the marketplace channel.

Before the upgrade, `claude --version` reports 2.1.281 or later on every machine that opens the project. Nothing checks it, and an older Claude Code starts without the project rules and reports nothing.

What the upgrade does unaided:

- Renames `CLAUDE.md` to `AGENTS.md`, content unchanged, and reports it on a `rules file:` line. `git add` of both paths records a rename.
- Refreshes the managed chapters in the renamed file, keeping its line endings, and registers the session-start hook.
- Removes a symlink between the two names.

Where a person acts, with the message that asks for it:

| Situation | Message | Action |
|---|---|---|
| Both files carry content | `CLAUDE.md and AGENTS.md both carry content` | Merge the first into `AGENTS.md`, delete it, re-run. Nothing was installed |
| A personal `CLAUDE.local.md` | `CLAUDE.local.md exists, and Claude Code reads it as a rules file` | Move its content into `AGENTS.md` or `~/.claude/CLAUDE.md`, delete it |
| A workspace member with its own `CLAUDE.md` | `the workspace member <key> … holds its rules in CLAUDE.md`, from the upgrade and the doctor | Rename it in that repository; the upgrade visits the umbrella only |
| The file's title or a `docs/` brief names the old file | `the old name is still written in the title of AGENTS.md, docs/…` | Edit each mention; `git grep 'CLAUDE\.md'` finds any other |
| A `CLAUDE.md` in a directory above the project, as in a monorepo | `… is in a folder above the project`, from the upgrade and the doctor | Add a root `CLAUDE.md` holding the one line `@AGENTS.md`, and the parent file stays; or move the parent file out of the folders above |
| A project settings entry disables `cc-plugin-agents-md@builtin` | doctor `rules-file-shadow` failure, and the session-start notice | Remove the entry, or add a root `CLAUDE.md` holding `@AGENTS.md` |
| A user-level settings entry disables it | the session-start notice only; the doctor reads project settings | Remove the entry |
| A branch that edits `CLAUDE.md` merges after the rename | a modify/delete conflict, or doctor `rules-file-shadow` failure | Apply the branch's edit to `AGENTS.md`, delete `CLAUDE.md` |
| An organization pins Claude Code below 2.1.281, or restricts instruction files to `CLAUDE.md` in managed settings | none; no guard reads managed settings | Add a root `CLAUDE.md` holding the one line `@AGENTS.md` |

The doctor confirms the result: `rules-file-shadow` passes when `AGENTS.md` is the only rules file. A project whose `[gate] verbs` list lacks a verb the doctor names also sees `layout-gate-verbs` fail until the list gains it; that step is unrelated to the rename. The cases the table leaves out, a rules file under `.claude/` and each refusal, are listed in the [`materialize` skill](../.claude/skills/materialize/SKILL.md).

**Clones and plugins upgrade with the project.** A reference clone or plugin from a version that names the rules file `CLAUDE.md` scaffolds a second rules file beside `AGENTS.md`, and its doctor passes. A team therefore upgrades its reference clones and plugins in the same step as the project. The current doctor and the session-start hook report the stray file.

**Upgrading a marketplace install.** A plugin update advances only the cached surfaces; the project-side engine sliver and the managed `AGENTS.md` chapters advance only when the plugin's `materialize` skill runs. The same run renames a legacy `CLAUDE.md`. After every plugin update (Claude Code: refresh the marketplace, then update the plugin; other tools: their equivalent), restart and run `/agent-team:materialize`. A missed run surfaces four ways. The plugin prints a notice at session start that names the skill and both release dates. New skills hard-fail against old engines. The doctor, run with `--plugin-version-date <plugin-root>/VERSION-DATE` on this channel, reports an advisory `WARN version-skew` and a failing `engine-copies` check. The handoff engine's commands get the ordinary permission prompt while the copies differ from the plugin's checksum list `engine.sha256`. The plugin's approval hook approves only at the project's top folder, after its own comparison finds no difference. An edited or removed copy differs too: the notice counts such files, and the check and the prompt cover them. So does a file in `scripts/agent-team/` or `schemas/scratch/` the checksum list does not name, bytecode included. The install removes bytecode folders there, names any other such file, and stops until it is moved. The install overwrites every copied path, a declared extension included, so a project that changes an engine takes the copy channel. The skill runs `setup.sh --preview` first, before any project engine starts, and relays each copy it would replace. Each run also prunes: the plugin's bundled retired-paths manifest names each removal, bounded to the engine-sliver namespaces. A currently-produced file or a declared `[harness] extensions` entry is never touched; listed paths elsewhere are reported for hand removal.

All three samples are consumers of their own harness on the copy channel and pass their own doctor.

## What a Security Scanner Reports

A team that scans what it installs sees a pattern scanner rate the harness poorly. This section states why, gives the figures of one scan, and names where the reason for each finding is written.

The harness is a working pipeline, not a single prompt. Its hooks guard the handoff log, its scripts run git on the project and start one another, and one skill regroups unpushed commits on request. A scanner built to sort small third-party skills counts each of those as a risk.

NVIDIA SkillSpector 2.13.9 scanned each plugin directory statically (`--no-llm`). The findings sum to the top score, so each report's headline reads severity "critical" and "do not install":

| Plugin | Findings | Critical | High | Score | With the shipped baseline |
|---|---|---|---|---|---|
| `agent-team-generic` | 44 | 0 | 15 | 100 | none open, score 0, caution |
| `agent-team-go` | 47 | 0 | 15 | 100 | none open, score 0, caution |
| `agent-team-spring-boot` | 47 | 0 | 15 | 100 | none open, score 0, caution |

The rating is a sound cue to read before installing. Three files in each plugin serve that reading:

- **`SECURITY.md`.** Why such a scan rates a working harness this way, and one table row per group of findings: where it sits, what the scanner sees, why it is there, and what a reviewer can check.
- **`README.md` § For a security review.** What holds for the plugin's scripts: no network, guarded child processes and writes, the standard library only.
- **`.skillspector-baseline.yaml`.** The same reasons in the form the scanner reads. Each entry names a rule, a file or folder, and a pattern for the matched text. The hook file has one entry for all its hooks. The scanner applies the file only under `--use-shipped-baseline`; `--show-suppressed` prints each finding beside its reason.

With the baseline applied no finding stays open, and the rating is "caution", not "safe". The scanner gives "safe" only to a plugin it inspected in full, and it reads six files only in part (seven in the Go plugin). The causes it names are spans where its parser cannot tell where a quoted command ends, text its deterministic layer cannot evaluate, and the hook registration file. Each plugin's `SECURITY.md` names the files. The harness does not reshape working code to fit a scanner's parser, so "caution" is the result a reviewer sees.

The figures are those of `harness/marketplace/scan-record.json`. `/scan-plugins` reruns the scan before a release and holds the result against that record.

Each plugin's baseline holds only the entries whose file and text exist in that plugin, and packaging fails on an entry no plugin holds. No battery step runs the scanner. The battery holds the table, the scanner version and the count of files read in part to the recorded scan. A later scanner release may report other figures.

The reference fixes a finding that names a defect and explains one that names a capability. It does not reword the harness to avoid a scanner's keyword ([ADR](adr/2026-12-07-a-scanner-finding-is-fixed-or-explained.md)).

The plugin directory is one unit to scan, and each generated branch is another. The branch `marketplace` carries the three plugins' reasons in one `.skillspector-baseline.yaml` at its root, each path under its plugin's folder. The branch `agent-team` carries one for the installer, the files it copies and their test suites; an entry for a suite folder covers every file of that suite. `/scan-plugins` scans both branch trees with the plugins, and `scan-record.json` holds all five results. A scan of the `main` branch also reads the eval fixtures and the samples, which no project runs. A project the copy channel installed carries no baseline.

## Handoff Append Pre-Approval (One-Time, Per Tool)

`scripts/agent-team/handoff.py` holds the pipeline's only sanctioned writes, all append-only, schema-validated and scoped to the log: `append` for agents and root, `route --record` and `route-override` for root. Each tool's permission layer must pre-approve the command so routine calls do not prompt; the agent's tool grant alone does not.

- **Claude Code** — pre-approved by a committed `PreToolUse` hook (`.claude/hooks/handoff-allow.py`, registered in `.claude/settings.json`). It auto-allows `python3 scripts/agent-team/handoff.py` invocations on the default ledger, schemas and layout, and defers everything else. `append human-decision` defers too: it records a person's answer to a halt, and under the default permission mode it asks. A halt waits for that person, so the question interrupts no unattended run. A prefix allow-rule cannot cover the heredoc form, so the hook is required. The plugin registers the same hook file from its own `hooks/` folder. Run from there, the hook approves only after the project's engine folders match the plugin's checksum list, and asks otherwise. A companion guard (`.claude/hooks/handoff-log-guard.py`) denies raw writes to the log: `Write`/`Edit` tool calls on it and shell redirection onto it.
- **OpenCode** — OpenCode 2 allows the `shell` action by default, for the agents and the root session, so the command runs without a prompt. A project whose `opencode.json` asks on `shell` adds an allow rule for `python3 scripts/agent-team/handoff.py*` after it.
- **Copilot CLI** — launch with `--allow-tool 'shell(python3:*)'`, or add a `preToolUse` hook to its user `config.json`.
- **Mistral Vibe** — the project's `.vibe/config.toml` lists `python3 scripts/agent-team/handoff.py` in its `[tools.bash] allowlist`, which covers `route`, `validate` and the other plain commands. A heredoc never passes on the list. Under the scaffolded `smart-approve` policy the classifier judges each `append`; under `ask` or `accept-edits` each one asks. A headless run without a classifier's approval or `--approval-policy auto-approve` denies it.
- **Codex CLI** — no entry is shipped. Under `--sandbox workspace-write`, `handoff.py --help` and a quoted heredoc append exited 0 in one headless session (0.177.3, 2026-12-12). The documentation names it the interactive default and read-only for `codex exec`; no interactive session has run.

Claude Code supports a committed deny on raw writes, and a Codex CLI project registers the same guard, with no denial observed there. The other tools shape the path by pre-approving the sanctioned form alone. The cross-tool backstop is deterministic detection: the quality gate runs `python3 scripts/agent-team/handoff.py validate`, so a raw write that corrupts the log fails the gate before review on every tool.

## Mistral Vibe (One-Time Setup)

[`mistral-vibe.md`](mistral-vibe.md) states what differs on this target and why; this section is the setup.

A project may select the Mistral Vibe target. It is built from Vibe 3.1.5's source and documentation and passes the battery. The recorded eval runs and the known gaps are listed in [`cross-tool-strategy.md` § Mistral Vibe Known Gaps](cross-tool-strategy.md#mistral-vibe-known-gaps). A team adopting it verifies the steps below on its own machine first.

1. **Trust the folder.** Vibe reads the project's `AGENTS.md`, `.vibe/agents/` and `.vibe/config.toml` from a trusted folder only. An interactive `vibe` asks on first start in the project. A headless `vibe -p` never asks and takes `--trust` for that run. Nothing in the harness depends on a file under `~/.vibe`.
2. **Keep `.vibe/config.toml`.** `/init` scaffolds it for a project whose tools include `vibe` and never overwrites it. It carries no `skill_paths` entry: Vibe reads the skills from `.agents/skills/` itself. An older file's entry naming `.claude/skills` draws a doctor warning with the step to delete it. Its bash allow-list restates Vibe's defaults and adds the three harness engines: `handoff.py`, `grading.py` and `changeset.py`. No build or test command is on it. The doctor's `vibe-config` check requires the handoff engine alone. It warns when `.vibe/hooks.toml` lacks either `strict` `pre_tool` guard: `sendmessage-continue-only.py` on `agents_send_message`, or `.vibe/hooks/vibe_spawn_guard.py` on `agents_spawn`. The second holds a root to starting each agent from its definition. `/init` never overwrites that file, so an older project copies the missing entries from `harness/init/core/.vibe/hooks.toml`, the `session_start` roster notice among them.
3. **Know the approval policy.** The file sets `default_approval_policy = "smart-approve"`. The intent is a regular session that asks no more often than Claude Code in auto mode; one headless host session appended a ledger record under it without a prompt. A classifier model judges each call, runs what it rates safe and asks for the rest. It is a judgment, not a sandbox. Read from Vibe's source: the classifier exists only in the Unified Harness runtime, which Vibe 3.1.5 requires; on the legacy backend the policy would ask for every call. The line outranks the same key in the user's `~/.vibe/config.toml`; an organization's exclusion of the policy still wins, and Vibe then starts on `accept-edits`. Set `ask` or `accept-edits` in the file to change it, or pass `--approval-policy NAME` for one session. An unattended run uses `--approval-policy auto-approve` inside `vibe-dev`, where the container is the confinement.
4. **Start at the project root.** Vibe reads `.agents/skills/` and the agents directory at the working directory alone.
5. **Check that the session resolves the pinned alias.** Every agent file pins `mistral-5-flash`, a public preview that Vibe 3.2.5 does not build in. Vibe rejects an agent file whose alias the session does not define. The `.vibe/config.toml` that `/init` scaffolds defines the alias in a `[[models]]` entry. A project scaffolded earlier takes the entry from `harness/init/core/.vibe/config.toml`: `/materialize` proposes it, and the doctor names the alias while it is missing.

A heredoc `append` cannot pass on the allow-list, so the classifier judges it; one observed session let it run. The limits Vibe's source shows are in [`cross-tool-strategy.md` § What Holds on Each Tool](cross-tool-strategy.md#what-holds-on-each-tool) and its gotchas 7, 8 and 11. No marketplace plugin serves Vibe; it runs on the copy and manifest channels.

## Codex CLI (One-Time Setup)

[`codex-cli.md`](codex-cli.md) states what differs on this target and why; this section is the setup.

A project may select the Codex CLI target. It is built from the source and help text of Codex CLI 0.177.3 and undated documentation fetched 2026-12-12, and passes the battery. The recorded eval runs and the known gaps are listed in [`cross-tool-strategy.md` § Codex CLI Known Gaps](cross-tool-strategy.md#codex-cli-known-gaps).

1. **Trust the project.** Codex reads `.codex/agents/`, `.codex/config.toml` and `.codex/hooks.json` in a trusted project only. An interactive `codex` asks on first start. A headless `codex exec` takes `--trust`, which records the trust in the user's Codex config.
2. **Review the hooks.** With `--trust` alone no project hook ran (0.177.3, 2026-12-12), so a session without the review runs with no guard. The documentation says a changed hook is skipped until reviewed again. Read from documentation, unobserved. If the hash covers the registration alone, an upgrade asks nothing and the review does not cover the script. Whether Codex reports a skipped hook was not recorded. The doctor cannot see hook trust and passes with every guard skipped.
3. **Edit skills in `.agents/skills/`.** Codex reads them there, as real files. A project that also carries Claude Code holds a copy in `.claude/skills/`, which `/materialize` rewrites on every run. The install stops on a file written in the copy and names it. The doctor's `skills-tree` check fails a copy that differs.
4. **Keep `.codex/config.toml`.** It raises the cap on open agents from six to 32 and sets nothing else. A sandbox or approval value belongs in the user's own Codex config.
5. **Start at the repository's top folder.** The hook commands find their scripts from `git rev-parse --show-toplevel`. The doctor warns for a project below that folder.
6. **Keep `AGENTS.md` under 32 KiB and add no `AGENTS.override.md`.** Codex cuts a longer rules file and reads the override in place of `AGENTS.md`. The doctor warns on the first and fails on the second.
7. **Commit as the operator.** A headless run under `workspace-write` failed to write `.git`. Whether an interactive session asks is unobserved; the commit is the operator's.

No marketplace plugin serves Codex; it runs on the copy and manifest channels. `codex-dev` is the confined launcher ([ADR](adr/2026-12-12-codex-dev-confines-codex-cli.md)); the recorded eval runs ran in it.

An existing project adds `codex` to `[harness] tools`, then runs `/init` for the two project files, then `/materialize` for the agents and the hook script.

## Pipeline Maintenance

One pattern keeps the pipeline healthy between features. `doc-sync` detects and fixes drift between the three living docs and the codebase after features merge; the skill owns the process and when to run it. The change-grader's maintenance-loop reading is [§5 of the workflow doc](specialist-agent-workflow.md#5-pipeline-maintenance-patterns).

## JetBrains Semantic Oracle

Optional tooling that connects a JetBrains IDE's MCP server to the agent as a **read-only semantic oracle**: IntelliJ IDEA for the Java sample, GoLand for the Go sample. The motivation is grounding. An agent reasons over text, so it answers semantic questions from its priors: plausible guesses that need not match this codebase. *What does this name resolve to? Where is it really used? Does this wire up?* The oracle replaces the guess with the IDE's computed answer. It does not answer *does the edit compile*. The project build does, and that is deliberate (see below).

The gains, ordered by how firmly each holds: grounded information, determinism, and fewer detours. Grounded information means answers from the IDE's resolved model of *this* project: inferred types, semantic usages, framework-aware inspections, the dependency graph, none readable off disk. Determinism means a lookup, not a probabilistic judgment. Fewer detours means one resolved answer spares a multi-file reconstruction.

The server is read-only by policy, in two senses: no exposed tool writes a file, and none executes code. The agent stays the sole writer and the project build stays the only compiler. So the oracle adds a grounding signal without a new failure mode, and never joins the execution path. A tool that only duplicates what the build already reports earns no slot. That is why the IDE's own build tool is excluded rather than exposed.

The policy is a configuration, not a guarantee: an IDE upgrade can add and enable a tool unasked, and Settings Sync propagates the set across machines. Verify rather than trust: [`tools/agent-dev/ide_preflight.py`](../tools/agent-dev/ide_preflight.py) enumerates the live set and fails on anything outside policy. The incident that taught this: [ADR 2026-07-16](adr/2026-07-16-confined-agent-tools.md).

It is optional and degrades cleanly. When the IDE is absent or its index is stale, every workflow falls back to native tools plus the project build, the canonical gate. The grounding is only as fresh as the IDE's index, so a one-command health check (`intellij-idea-doctor` for Java, `goland-doctor` for Go) guards against trusting a stale model.

The Go and Java samples demonstrate it: IntelliJ IDEA in the Java Spring Boot sample, GoLand in the Go sample. Per-client wiring status is version-stamped in the integration docs, the single home for it; a client without wiring runs the native baseline. See [`samples/java-spring-boot/.agents/skills/intellij-idea/intellij-mcp-integration.md`](../samples/java-spring-boot/.agents/skills/intellij-idea/intellij-mcp-integration.md) and [`samples/go/.agents/skills/goland/goland-mcp-integration.md`](../samples/go/.agents/skills/goland/goland-mcp-integration.md) for the exposed tool set, the exposure policy, setup, and per-client status.

**Consider it if** the agents work in an IDE-backed language and the loop lacks a grounded, deterministic check. The pattern transfers to any editor exposing an MCP server; the Go and Java samples are instances.

## Harness Stats

Running a constellation of specialists has a cost the chat UI does not surface. What is the token flow? Is the prompt cache amortizing the repeated specialist fires? Which subagent is about to hit its tool ceiling and truncate? Harness Stats makes it visible: a live statusline on every turn and an on-demand per-agent report. This is the feedback loop turned on the harness itself: the in-session instrument for the cost-effectiveness question the README raises up front.

The statusline shows model and context fill, session token totals and list-price cost, cache hit rate and its spend effect, MCP usage, and parallel fan-out. It also shows the last-finished or at-risk agent with its tool count against the SDK ceiling. The on-demand `cache-report` breaks the same figures down per agent (runs, warm-start %, net savings %). It exposes which specialists pay for their cache writes and which fire too sporadically to amortize.

| Skill | Purpose |
|-------|---------|
| `install-harness-statusline` | Install or update the tooling. Detects drift between this repo and `~/.claude/`, applies on approval, merges the `statusLine` block into `~/.claude/settings.json` without clobbering other keys. |
| `cache-report` | Run the per-agent report on demand (installed by the setup skill). |

See [`tools/harness-stats/README.md`](../tools/harness-stats/README.md) for a live example line, the full cell reference, metric formulas, and platform support.

## Claude Dev

Long autonomous runs want few or no permission prompts; the trade is an agent acting without a human gate. Claude Dev defaults to auto mode, where a classifier approves routine actions and prompts on the flagged ones; a passed-through `--dangerously-skip-permissions` drops every prompt. Either way it confines the session in a disposable Linux container whose only path to the internet is a logged, allow-listed proxy it cannot reconfigure. The mount policy, the egress rules, the credential handling, and the image toolchains are owned by [`tools/agent-dev/README.md`](../tools/agent-dev/README.md).

```bash
tools/agent-dev/install.sh claude   # command -> ~/.local/bin/claude-dev
claude-dev                    # from a project directory: builds the image once, then runs confined
```

`opencode-dev` confines OpenCode the same way, with its own installer arm, data directory and image. `--ow` on `claude-dev`, `opencode-dev` or `vibe-dev` runs the session on an open-weight model server. [Confined Runs](open-weight-models.md#confined-runs---ow) covers the shipped default, the prerequisites and how to change the map.

```bash
tools/agent-dev/install.sh opencode # command -> ~/.local/bin/opencode-dev
opencode-dev                  # OpenCode confined; /connect once per project
```

`vibe-dev` confines Mistral Vibe the same way. Its sessions stay inside the container: Vibe keeps one session store for every project, so the launcher shares none of it.

```bash
tools/agent-dev/install.sh vibe     # command -> ~/.local/bin/vibe-dev
vibe-dev key                  # store a Mistral API key for every project, once; names the page a key is created on
vibe-dev                      # Vibe confined, its own approval policy
```

`codex-dev` confines OpenAI's Codex CLI the same way. One login serves every project and never touches the host's Codex login, and it offers no `--ow`. Its image builds, one device login completed (2026-12-12), and five headless eval sessions ran in it (2026-12-13); [`tools/agent-dev/README.md` § codex-dev](../tools/agent-dev/README.md#codex-dev) lists the checks still open.

```bash
tools/agent-dev/install.sh codex    # command -> ~/.local/bin/codex-dev
codex-dev login --device-auth # once: a device login for every project, kept in ~/.config/codex-dev/auth
codex-dev                     # Codex confined: its own sandbox off, approvals on request
```

| Skill | Purpose |
|-------|---------|
| `install-dev` | Install or update all four commands and rebuild their images in one run. Asks about differences in the policy files, and about unread changes in `tools/agent-dev`. |
| `install-claude-dev` | Install or update the tooling. Runs the installer's check mode, shows drift, applies on approval; never overwrites an existing `claude-dev.toml`. |
| `install-opencode-dev` | The same for `opencode-dev`: its own check, apply and policy file, and no change to `claude-dev`. |
| `install-vibe-dev` | The same for `vibe-dev`: its own check, apply and policy file, and no change to the other commands. |
| `install-codex-dev` | The same for `codex-dev`: its own check, apply and policy file, and no change to the other commands. |

**Consider it if** the pipeline should run with few or no permission prompts, without handing an autonomous agent the host. See [`tools/agent-dev/README.md`](../tools/agent-dev/README.md) for the security model, the egress policy, mount flags, and platform support. For trusted repos on macOS without a container engine, [`docs/native-sandbox.md`](native-sandbox.md) configures Claude Code's built-in sandbox, the container-free counterpart, and compares the two boundaries.
