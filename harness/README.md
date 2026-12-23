# /harness — the single canonical harness source

This tree is the one place the harness is authored. The sample projects (`samples/go/`, `samples/java-spring-boot/`, `samples/generic/`) and any downstream consumer are **materialized instances** of it, not separate sources. Edit the harness here; consumers pick up changes on their next `materialize`. See the decision record at [`../docs/adr/2026-06-12-docs-as-harness-project-api.md`](../docs/adr/2026-06-12-docs-as-harness-project-api.md).

## Layout

The split that matters: **runtime vs. project-owned.**

- `core/` and `stacks/<stack>/` hold the **runtime**: skills, agents, hooks, schemas, the engines under `scripts/agent-team/`. `materialize.py` copies them into a target byte-for-byte (a copy, not a render: agents are pre-expanded per tool surface). Under the manifest channel this runtime is **gitignored** in the consumer. Upgrading is a re-`materialize`, never a merge.
- `init/` holds skeletons for the files the **project owns and commits**: `AGENTS.md`, `.claude/settings.json`, `scripts/layout.toml` (with the channel declaration), `scripts/stack.sh` (what each build check runs), `scripts/backlog.sh` (the `/next` tracker connector), `.vibe/config.toml` and `.vibe/hooks.toml` (only for a project whose tools include `vibe`), `.codex/config.toml` and `.codex/hooks.json` (only for one whose tools include `codex`), and the `docs/` brief roster. The roster is sourced from the doctor templates under `core/.claude/skills/doctor/templates/`; a stack's `<brief>.realization.md` beside them fills that brief's `## Language Realization` section. `init.py` lays these down once and replaces no project file; an `AGENTS.md` the project wrote first gains the harness chapters.

`init/` is deliberately a sibling of `core/`/`stacks/`, not nested under them, so `materialize.py` (which walks `core` then `stacks/<stack>`) never copies the init skeletons into a target's runtime. The annotated tree:

```
harness/
├── core/            Runtime files identical across every stack (the de-stackify target).
├── stacks/<stack>/  Runtime files specific to one stack (agent bodies, lint rules, schemas, scripts/agent-team/layout-defaults.toml).
├── init/            Skeletons for the files a CONSUMER owns and commits (NOT runtime).
│   ├── core/        Project-owned files identical across stacks (settings.json, .vibe/config.toml, .vibe/hooks.toml, .codex/config.toml, .codex/hooks.json, scripts/backlog.sh, gitignore block).
│   └── stacks/<stack>/  Project-owned files per stack (AGENTS.md, scripts/layout.toml, scripts/stack.sh).
├── rules-file/      Managed AGENTS.md chapters and their refresher; the legacy CLAUDE.md migration.
├── marketplace/     Producer-side marketplace assets (setup.sh, materialize skill, engines notice, install check, the scan account: SECURITY.md source, baseline source, scan-record.json); hooks.json renders from the settings skeleton plus the notice. The plugin runs core's hooks under their own names, and core/.claude/hooks/engine_copies.py compares the engines.
├── scan-record.py   Sum a set of SkillSpector reports and compare the sum with
│                    marketplace/scan-record.json; the scan-plugins skill runs the scanner.
│                    --scanned checks the plugins and the exported branch trees
│                    against the record's digests.
├── scan_baseline.py  Read, match and render scanner baseline entries; the packager
│                    and render-branch-baseline.py share it.
├── render-branch-baseline.py  Print the scanner baseline for the root of the branch
│                    agent-team, from the plugin reasons and the branch's own, for
│                    the branch files in a folder. release-branch.sh runs it on the
│                    tree it builds; the file is in no commit of the main branch.
├── registry.py      Source of the stack rosters, the TOOLS registry (every
│                    tool→directory mapping derives from it), and shared helpers
│                    (detect_stack, read_stamp) for the Python tooling.
├── registry.sh      Shell helpers (note, read_stamp, empty_chapter) for the bash
│                    orchestrators — no roster: shell callers read registry.py, and a
│                    battery-step-6 test keeps this file roster-free. Both producer-side
│                    only, never shipped.
├── materialize-procedure.md  The ten install steps every channel's materialize skill binds.
├── materialize.py   Install the runtime: overlay core then stacks/<stack> into a target,
│                    then verify with the installed suites; flags in the script header.
├── refresh-gitignore.py, refresh-settings.py   Keep a consumer's .gitignore block
│                    and settings.json harness keys current (run by materialize).
├── init.py          Scaffold the project-owned files into a target. Replaces no project file;
│                    an AGENTS.md the project wrote first gains the harness chapters.
├── materialize-samples.sh   Stack-agnostic: detect each target's stack, then materialize;
│                    the default targets are the three stack samples and the bookstore umbrella.
├── render-agent-mirrors.py  Render the per-tool agent mirror bodies from each .claude
│                    base and prune orphaned mirrors (propagate-harness step 1).
├── render-route-rules.py  Render the route-rule inventory (route-rules.md) from the
│                    routing sources; the battery gates the rendered copy against them.
├── render-adr-index.py  Render the ADR index table in docs/adr/README.md from each
│                    ADR's filename, H1, and status line; battery step 3l gates it.
├── render-gitignore-block.py  Render init/core/gitignore-runtime.txt from the doctor's
│                    RUNTIME_PATHS (propagate-harness step 2); battery step 3m gates it.
├── replay-ledgers.py, fuzz-handoff.py, fuzz-grading.py, differential.py   The contract
│                    nets. Each runs a shipped command through a baseline checkout and
│                    this tree and diffs what both print: the recorded eval ledgers, the
│                    handoff commands over synthetic ledgers, and the change-set and
│                    grading commands over synthetic projects. A behavior-preserving
│                    change prints no difference. Exit 0 for no difference, 1 for
│                    differences, 2 for a net that could not run.
├── contract-nets.py  Runs the three contract nets at the same time against one
│                    baseline and reports them as one: each net's output, its count,
│                    verdict and seconds, then the set's verdict. Run before a refactor
│                    commit. Writes the seconds to .scratch/contract-net-times/, one file per
│                    run.
├── mutation-check.py  Plants one defect at a time in an engine module and lists the ones
│                    its tests miss; with --against REF, the ones the tests at that commit
│                    still caught. Run before tests are removed or moved. Plants for two minutes.
├── pyramid-limits.toml  The most tests of each suite that may start a process; the
│                    battery counts them as it runs the suites and fails one more.
├── task_runner.py   Runs tasks, each in order or beside the others, times every one
│                    and reports each as it finishes. The battery's suite runner and
│                    the ledger replay hand it their work; VERIFY_HARNESS_WORKERS
│                    sets how many run at once.
├── package-marketplace.py  Build one plugin per stack from /harness, into
│                    .scratch/marketplace/, which git ignores.
├── propagate-harness.sh  Propagate + verify: render agent mirrors and the gitignore
│                    block, materialize the samples, package-marketplace, then the battery.
├── release-version.sh  Cut a version: guard, record retirements, stamp VERSION and
│                    the changelog,
│                    propagate-harness, create commit + tag.
│                    Then builds the two generated branches for the release.
├── release-branch.sh  The two generated branches: marketplace holds a release's
│                    plugins, agent-team its installer. Build one commit and the tag
│                    mp-v<version> or cp-v<version> from a release tag, check the
│                    local branch (battery), verify a pushed ref (pre-push hook).
│                    export writes the tree a branch would get from the checked-out
│                    commit into a folder, for the release scan.
├── agent-team-branch/  What the agent-team branch carries: the list of paths, the
│                    README template, the channels its installer serves, and the
│                    source of the scanner reasons only this branch needs.
├── own_changes.py   What a project changed in its engines since the release it was
│                    installed from: the list, and the installed form for a diff.
├── retired_paths.py  The retired-paths manifest module: parse/coverage helpers and
│                    the `update` subcommand release-version.sh runs to append each
│                    cycle's retirements (runtime the last tag produced minus now),
│                    and the `trim` subcommand that removes the sections older
│                    than the upgrade floor.
├── retired-paths.txt  The manifest itself — consumer-relative paths the harness
│                    produced inside the upgrade window and no longer does. Battery
│                    step 3k gates it (no section below the floor; deletions
│                    covered; no entry produced again); materialize annotates
│                    listed extras, setup.sh prunes them.
├── changelog.py     The root CHANGELOG.md's release headings: the battery's check
│                    (newest section equals VERSION and VERSION-DATE) and the
│                    `release` subcommand release-version.sh runs to stamp the
│                    notes written under Unreleased. A cut without notes stops.
├── upgrade_floor.py  The upgrade-window check: compares the release date in a
│                    project's rules file with UPGRADE-FLOOR. materialize.py
│                    imports it and setup.sh runs it before the first write;
│                    an older install exits 3, and --fresh installs over it.
├── UPGRADE-FLOOR    The date and name of the oldest release an upgrade starts
│                    from. Moved by the owner's decision alone; battery step
│                    3k holds it to the promise and to its tag.
├── deps-report.py   Collect every pinned tool/plugin version the upgrade-deps skill
│                    tracks (init skeletons included); fail on intra-item drift.
│                    Flags and battery wiring in the script header.
├── review-survey.sh  The deterministic measurements the /review-harness research
│                    agents anchor on (doc sizes, churn, cross-stack overlap).
├── VERSION, VERSION-DATE   The lockstep harness version and its release date — stamped
│                    by release-version.sh, read by the materialize and packaging scripts.
├── write_guard.py   Confined-write choke-point for the producer tree-rewriters
│                    (materialize, init, package-marketplace, render-agent-mirrors):
│                    each declares its write roots via write_scope(); battery step 1i
│                    bans raw writes everywhere else (ADR 2026-07-19, now in 2026-07-02-tiered-maintainer-workflow).
├── skills_tree.py   Where an install puts the skills: the source prefix mapped to
│                    .agents/skills, the one move of an older install, and the
│                    rewrite of Claude Code's copy (ADR 2026-12-12).
├── confinement-policy.toml  The one explicit manifest of every sanctioned exception
│                    to the confinement gates (steps 1h/1i): writers, spawners,
│                    egress, shell egress, network files — each entry with its why.
├── handbook-delta.expected  The pinned, reviewed delta between docs/agentic-harness.md
│                    and the installed copy; verify-harness step 3e fails on any other delta.
├── sample-brief-delta.expected  The judged lines by which a sample's principle briefs
│                    differ from what an install writes; step 3c fails on any other line.
├── enforcer-tactics.expected  The judged set of stack-enforcer checklist lines naming a
│                    building block or annotation without citing the brief; step 3p fails
│                    on any other line (ADR 2026-09-21, now in 2026-06-13-documentation-standards).
├── tests/           The producer-side suites, mirroring this toolbox tree
│   │                (ADR 2026-07-18, now in 2026-07-06-the-python-core).
│   ├── _loader.py   Shared path-loader: resolves the toolbox root and loads a
│   │                source script by path (the hyphenated names stay).
│   ├── marks.py     The parallel_safe mark for a suite script that may run
│   │                beside the others.
│   ├── test_*.py    Unit suites for every Python tool here (materialize, init,
│   │                the refresh writers, the renderer, the battery's own
│   │                helpers) plus the skeleton-layout classification pin
│   │                (test_stack_layouts.py) — battery steps 2c and 6.
│   ├── test_upgrade_from_release.py  Consumers built by two past releases,
│   │                upgraded on each stack and channel; needs the release tags.
│   ├── rules-file/test_refresh_chapters.py  The chapter writer's suite.
│   ├── rules-file/test_migrate_rules_file.py  The rules-file migration, and the
│   │                import test's parity across the migration, the doctor, and the guard hook.
│   └── test-marketplace.sh, test-plugin-install.sh, test-generic-stack.sh,
│                    test-sample-builds.sh
│                    Battery sub-suites: marketplace acceptance, real install,
│                    generic stack, the real gate of the Go, Java and
│                    bookstore samples.
├── verify_harness/      The battery's domain package (ADR 2026-07-18, now in 2026-07-06-the-python-core):
│                    text.py (pure helpers), battery.py (aggregator + run harness),
│                    suite_runner.py (runs the Python suites as tasks of
│                    task_runner.py, the marked ones beside each other), and checks/
│                    (the step functions grouped by the evidence they read — lint,
│                    sync, suites). Import graph launcher → checks → battery → text,
│                    with suite_runner under checks/suites alone, checker-enforced by
│                    battery step 1g.
└── verify-harness.py    Local deterministic gate — every mechanical check, lint to the real
                     plugin install; the step list lives in the script header. Tier 0
                     of the maintainer loop and the mechanical layer of /audit-harness;
                     tier scoping and --quick semantics live in the root AGENTS.md
                     maintainer loop, never restated here. Enforced at push:
                     scripts/push.sh at the repo root runs it before the push,
                     .githooks/pre-push refuses a tree with no recorded pass, and
                     the .github/workflows/checks.yml CI workflow runs it again.
```

## The two operations

A greenfield setup runs both. The `/init` and `/materialize` skills are the interactive front-ends; `/materialize` runs `/init` first when the project-owned files are missing, so it covers a greenfield target in one step. An improvement found in a project is made in this tree by hand and reaches every project with the next `/materialize`.

| Command | Delivers | Tracked in consumer? |
|---|---|---|
| `init.py <stack> <target> <name> <description> [harness-version] [tools-csv] [channel]` | project-owned files; an omitted tools-csv means `claude` alone | yes (committed) |
| `materialize.py record-tools <target> [--show]` | the missing `tools` line of a `[harness]` table, from the surfaces on disk | yes (committed) |
| `materialize.py record-suites <target> <ignored\|committed> [--show]` | the missing `suites` key of a `[harness]` table; `--show` prints the line only | the project's `scripts/layout.toml` |
| `materialize.py <stack> <target> [--fresh] [--no-verify] [--dry-run \| --show-plan]` | the runtime, verified by its installed suites | yes under the copy channel (default); no under manifest (gitignored) |

## Adding a stack or a tool

A stack starts in `registry.py`: its `STACKS` entry and its `STACK_MARKERS` row, without which detection falls back to generic. It then needs its `stacks/<stack>/` tree, its `init/stacks/<stack>/` skeletons, a `BUILD_BINDINGS` row in `verify_harness/checks/suites.py`, its `STACK_LABELS` and `PLUGIN_STACK_TOKENS` rows in `package-marketplace.py`, and an entry in the install simulation of `tests/test-marketplace.sh`. Two edits are conditional. `PH_ALLOW` in `verify_harness/checks/sync.py` gains a row when the stack keeps template tokens in a committed file. The stack's build tokens join that module's `CORE_STACK_TOKENS` and the leak regex of `tests/test-generic-stack.sh`, so the stack-agnostic guards see them.

A tool is one `TOOLS` row in `registry.py`: every producer-side mapping from tool to directory derives from it. Four authored steps follow. The per-agent mirror frontmatters come first; a row whose suffix is `.toml` takes a head of top-level keys instead, closed by the line that opens the row's `body_key`: `instructions` on Vibe, `developer_instructions` on Codex. The frontmatter vocabulary pin in `verify_harness/checks/sync.py` is the second. The shipped doctor rosters are the third: `RUNTIME_PATHS` and `MARKETPLACE_PLUGIN_PATHS` in the doctor, `[reviewers.tool_dirs]` in its manifest, the grading planner's `RUNTIME_PREFIXES`, and the rendered `.gitignore` skeleton. The skeleton layouts under `init/stacks/*/scripts/layout.toml` are the fourth. `tests/test_materialize.py` gates the registry against the rosters. A tool that needs a project-owned config file ships its skeleton under `init/core/` and names it in `TOOL_SKELETONS` in `init.py`, as `.vibe/config.toml` does. Where a project's skills sit is one function, `skills_folders` in `core/scripts/agent-team/project.py`; `skills_tree.py` holds what an install does with it.

## The stack-agnostic invariant

`core/` carries no stack-specific fact. Anything that varies by language lives in `stacks/<stack>/`, in a brief, or in `scripts/layout.toml` (engine-read), never branched in core runtime code. The same rule applies to `init/`: `init/core/` holds only files byte-identical across stacks. Keeping this line lets the core converge toward one universal runtime (phase 3 in the ADR).

## The stdlib-only invariant

The shipped runtime imports only the standard library, or a module in the importing file's own directory, and ships no dependency manifest. It runs on a consumer's machine, so a dependency here is one they never chose. The contract is [logic-in-python](../docs/adr/2026-07-06-the-python-core.md) (standard library only, Python 3.11+, no dependency manifest in any shipped tree). The battery's stdlib-only step enforces it across every tree that reaches a consumer on any channel. `docs/adoption-guide.md` states it to consumers.
