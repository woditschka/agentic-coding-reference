# Harness System Design

This document describes the harness's Python as software. It covers the runtime a consumer receives, the producer tooling that renders and installs it, the battery that gates both, the eval bench, and the user-level tools. It names each module once, states the contract it holds, and points at the source. The loop model lives in [`agentic-harness.md`](agentic-harness.md), the consumer-facing contract in [`harness-project-api.md`](harness-project-api.md), and every rationale in [`docs/adr/`](adr/README.md); this document links to them and restates none of them.

Every imperative line below carries the decision it comes from. A rule without a back-link is a description of current state, not a guardrail. The code standard the modules are held to is [`harness-code-standards.md`](harness-code-standards.md); the suites that pin these contracts are described in [`harness-testing-principles.md`](harness-testing-principles.md).

Sections follow the transported system-design shape: package structure, contracts, constants, dependency policy, security context and threat model, and the routing state machine.

## Package Structure

The Python lives in five trees with one direction of flow. The shipped runtime under `harness/core/scripts/agent-team/` is what a consumer runs. The producer tooling under `harness/` renders that runtime into the samples and the marketplace and never ships. The battery under `harness/verify_harness/` reads both. The eval bench under `evals/` and the tools under `tools/` sit beside them, and one tools module is vendored into the runtime.

### Shipped Runtime

| Module | Kind | Purpose |
|---|---|---|
| `handoff.py` | composition root | Deterministic access to the ledger: append, validate, route, route-override, show, view, tier, audit, latest, next-retry |
| `handoff/__init__.py` | surface | The declared package surface: every seam a suite or the root reaches, so a module split or merge changes one re-export and no test |
| `handoff/schema.py` | leaf | Byte contract of the ledger: strict JSON, the schema-subset validator, canonical serialization, sanitization, the log parser |
| `handoff/records.py` | leaf | One frozen record type per ledger record, the record union, the never-raising lift, the pipeline vocabulary constants |
| `handoff/ledger.py` | leaf | The typed ledger line, the latest-of query, and the review-cycle arithmetic the router and the board share, the standing halts with their answers |
| `handoff/findings.py` | leaf | Review findings: artifact owners, the gate's shape errors, the dissent they carry |
| `handoff/tiers.py` | leaf | The tier ladder: the implementer tier the next dispatch runs, the tier each window ran |
| `handoff/roster.py` | leaf | The reviewer roster from the layout and the pass roster from the active review plan |
| `handoff/ladder.py` | leaf | The reviewer ladder, the dissent ceilings, and outstanding dissent of one review pass |
| `handoff/scope_lock.py` | leaf | Gate 1's scope lock over the Non-Goals delta and the overrides' cited sources |
| `handoff/slice_start.py` | leaf | The commits a slice starts from, decided over the ledger and the heads the entry read |
| `handoff/repository.py` | gateway | The repository reads the gates and the audit make, behind one protocol: HEAD state, the PRD at HEAD, in the index and in the tree, the dirty design docs, the docs baseline, the folders of the declared members |
| `handoff/non_goals.py` | leaf | The PRD's Non-Goals table and the rows changed against HEAD |
| `handoff/grading_engine.py` | gateway | The one start of the grading engine as a child: its command, its timeout, and the isolated interpreter flags |
| `handoff/autofix.py` | leaf | The autofix audit: the allowlist bounds, the content checks, supersession, and the design-doc coverage over an injected repository |
| `handoff/gates.py` | leaf | The append-time gates: the review anchor, the design sync, the responding-to pointers, the design-block coverage, the named start, the answered halt, the criteria bound, the owed coverage trace |
| `handoff/routing.py` | middle | The routing core: the decision record and its constructors, the rows, the gates, and the phases composed from the routing leaves |
| `handoff/text.py` | leaf | Display text over `str`: gists, plurals, clipped locations |
| `handoff/timestamps.py` | leaf | Ledger timestamps: ISO-8601 to seconds, elapsed time, the clock face |
| `handoff/cost.py` | middle | The cost overlay: the one seam over the vendored `accounting` module, degrading to no figures |
| `handoff/board.py` | middle | The board model: one typed slice with its rounds, sessions, and timeline, built once for both views, free of presentation |
| `handoff/view.py` | middle | The two views over the board model, terminal and Markdown; every color and glyph lives here |
| `grading.py` | composition root | Feature extraction and review planning: extract, contracts sync, coverage map, coverage check, conventions map, review plan |
| `grading/config.py` | anti-corruption layer | The grading sections of `scripts/layout.toml` plus the stack defaults, as one `Layout` record; the `[review]` and `[conventions]` tables validate on use |
| `grading/features.py` | model | Structural feature rows over a diff through the git gateway; no verdict logic |
| `grading/handoff_facts.py` | gateway | The grading context's read of the ledger; degrades to null facts |
| `grading/planner.py` | pure policy | The risk ladder: plan context, surface roster, first-pass and fix-cycle derivation, git reads injected |
| `grading/contracts.py` | leaf | The design-doc sync check for one requirement id |
| `grading/conventions.py`, `grading/coverage.py` | leaf | Write-time maps over the diff and the test tree; the conventions map runs inside the gate and the coverage map never does; neither carries a verdict on its rows. `coverage.py` also names the gaps of a `build-pass` coverage trace, the check the append gate runs |
| `changeset.py` | composition root | The change set under review, one definition shared by reviewers and grader |
| `changeset/config.py` | anti-corruption layer | The exclude-glob section of the layout, only |
| `changeset/workspace.py` | anti-corruption layer | The `[workspace]` section of the layout: the members, their sibling paths, stacks, contract globs, and dependencies; empty for a single repository |
| `changeset/git_facts.py` | gateway | The change set's git reads through the named operations of `gitcall.py`, with the object-name shape check; the `ChangeSet` record and its resolution |
| `changeset/baseline.py` | gateway | The commit a slice's review compares against: the start its first routing decision records, or the merge base with the default branch and the reason |
| `changeset/emit.py` | verb | The base-ref rule, the tree override a fix-delta review reads, the unfiltered layout check, and the emit verb |
| `backlog.py` | application | The outer loop's candidate set through the project-owned connector |
| `bounded_check.py` | application | One check of the project, run in its turn: the lock on the project directory that is the turn, the relay of the check's output, the limits of the `[checks]` table, and the stop of a check's process group. `build-tool.sh` starts it, and it calls `build-tool.sh` again |
| `doctor.py` | application | The blocking validator of a project's briefs against the expectations manifest |
| `accounting.py` | vendored module | Transcript usage to tokens and list-price cost; the byte-identical copy of the tools module |
| `project.py` | leaf | The project an engine works on: the nearest directory holding `scripts/layout.toml`, from the working directory up to the top of its git repository. Outside a repository, the working directory alone |
| `gitcall.py` | leaf | The one place an engine starts git: a catalogue of named operations, each owning its argument list, never a shell. Each runs under the canonical environment without the variables that redirect a diff or name another repository, index, object store or configuration. An empty or dash-led revision is refused before git starts. The reading operations change nothing. Four operations write. `tree_of_working_copy` stages into a scratch index and writes blob and tree objects into the repository's object store. `rehearsed_commits` builds the commits a regroup would make and writes their blob, tree and commit objects. No ref, index or working file changes, and it starts no merge driver and no filter. `add_gate_checkout` and `remove_gate_checkout` check a rehearsed commit out into a new folder and remove that folder; no hook runs. The removal takes only a detached worktree at a commit that carries the rehearsal's identity and that no ref reaches. `rewind_unpublished_commits` moves the current branch, the index and the working tree back to an earlier commit. Its docstring lists the checks that precede the move. The runner beneath them is private |
| `rehearse_regroup.py` | composition root | The command that rehearses a regroup: it builds the planned commits through `rehearsed_commits`, holds them to the regroup check, and prints each group's tree as kept or new. Nothing a ref names changes ([ADR](adr/2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md)) |
| `unpublished_range.py` | composition root | The read-only command for a feature's range: the fold and regroup boundaries, each commit, each ADR touched as draft or published, and with `--docs` the two searches of the current-state docs. It refuses a dirty tree, a detached HEAD, a published branch, and a regroup range with a merge, a pushed commit, a tag or another author's commit |
| `gate_checkout.py` | composition root | The command over the gate checkout: `add` at a commit no ref reaches, `remove` of that folder alone |
| `check_regroup.py` | composition root | The read-only check of a regroup: one line of commits from the base, every range commit picked once, the last tree equal to the folded tip's. With `--gated-by` it holds the rewritten commits to the trees the rehearsal built, tree by tree, and fails on a lost requirement id or a file that differs from HEAD |
| `rewind_unpublished_commits.py` | composition root | The command over the rewind operation: it prints the commit left, the commit reached and the undo. No settings file and no hook approves it ([ADR](adr/2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing.md)) |
| `.claude/hooks/*.py` | hooks | Five Claude Code backstops: the sanctioned append form, the ledger write guard, the stop guard, the continue-only resume, the rules-file guard. The stop guard holds the main session while `route` names a dispatch, and also answers Mistral Vibe's `post_agent` hook and Codex CLI's `Stop` hook. The continue-only guard also answers Vibe's `pre_tool` hook on `agents.send_message`, unchanged. `.scratch/stop-guard.json` holds, per session id, its nudge count and the ledger position of its last nudge, keeping the newest 20 sessions. The ledger write guard denies `tee` with any options and operands before the log path. On Codex CLI it also reads the file headers of an `apply_patch` call, in the patch tool and in a shell command, with a relative target read from the payload's `cwd`. It matches the path without regard to case, repeated slashes or `.` segments. The append hook gives a glob spelling of a path option the normal prompt. A plugin registers the same files under the same names. A hook in `hooks/` at a plugin's root, not in a `.claude/hooks/` or `.vibe/hooks/` folder, runs in a plugin. There the approval hook and the stop guard compare the engine folders first. The continue-only guard acts when the session's project folder or the payload's working folder lies in a harness project |
| `.claude/hooks/engine_copies.py` | module beside the hooks | Compare the engines a project holds with a plugin's checksum list `engine.sha256`, never following a link. Under `scripts/agent-team/` and `schemas/scratch/`, every entry the list does not name differs too, and so does a copy whose folder resolves outside the project. Ships with the hooks on every channel and is registered by no settings file; the battery and the doctor accept it by name. In a plugin, the approval hook, the stop guard, the notice, the install check, the install preview and the doctor load the plugin's copy from `hooks/` |
| `.vibe/hooks/vibe_spawn_guard.py` | hooks | One Mistral Vibe guard behind two `.vibe/hooks.toml` entries. As a `session_start` hook it prints the spawn rule and the roster of `.vibe/agents/` as context. As a strict `pre_tool` hook on the spawn call it denies a spawn that names no configuration. |
| `.codex/hooks/codex_agent_guard.py` | hooks | One Codex CLI script behind three `.codex/hooks.json` entries, each naming its mode as the argument. `session` prints the spawn rule and the roster of `.codex/agents/` as context. `patch` denies `apply_patch` inside a reviewer or an agent the manifest lists under `[agents] no_edit`, reads no shell command, and passes a payload it cannot read. `spawn` denies a spawn whose `agent_type` is not the `name` key of a definition file under `.codex/agents/`, and fails closed. Its registration refuses the spawn with a message when the repository, the script or `python3` is missing; the other registrations pass then. |

The stack slices under `harness/stacks/<stack>/scripts/agent-team/` ship no Python: each carries a `layout-defaults.toml` and the stack-default tests ([ADR: vendored suites assert harness-owned facts](adr/2026-07-06-the-python-core.md)). The verb dispatcher `build-tool.sh` ships from the core to every stack; the generic stack adds `gate.sh`, its former name.

Execution model, as it exists:

- An engine works on the project of its working directory, found by `project.py`, and runs from any folder inside it. The ledger, schema, and layout paths default relative to that root. A relative path argument resolves from the directory the command started in.
- The three entries `handoff.py`, `grading.py`, `changeset.py` share their name with a package. An entry imports its package in submodule form, never as a bare module ([ADR: runtime package layout](adr/2026-07-06-the-python-core.md)).
- Each entry places its own directory on `sys.path`, so a load by path from another working directory resolves the packages.
- The Python floor is enforced at import: a missing `tomllib` exits with the usage code.

### Layers

| Layer | Modules | May import |
|---|---|---|
| Leaves | `gitcall.py`, `project.py`, `handoff/schema.py`, `handoff/records.py`, `handoff/text.py`, `handoff/timestamps.py`, `changeset/config.py`, `grading/contracts.py`, `grading/conventions.py`, `grading/coverage.py` | standard library only |
| Layout | `grading/config.py` | the conventions leaf, whose compiled record it validates the `[conventions]` table into |
| Workspace | `changeset/workspace.py` | the exclude-filter leaf, whose glob predicate the contract globs share |
| Ledger | `handoff/ledger.py` | the schema and records leaves |
| Routing leaves | `handoff/findings.py`, `handoff/tiers.py`, `handoff/roster.py`, `handoff/ladder.py`, `handoff/scope_lock.py`, `handoff/slice_start.py` | the ledger and the leaves; the ladder adds findings and the roster, the tiers add findings |
| Repository gateway | `handoff/repository.py`, `handoff/non_goals.py` | the timestamps leaf and `gitcall.py`; the Non-Goals delta reads through the gateway's protocol |
| Grading engine gateway | `handoff/grading_engine.py` | nothing in the package; the entry script alone imports it |
| Append gates and the audit | `handoff/autofix.py`, `handoff/gates.py` | the ledger, the leaves, and the repository gateway; the gates add the audit and the findings leaf |
| Middle | `handoff/routing.py`, `handoff/cost.py`, `handoff/board.py`, `handoff/view.py` | the ledger and the leaves; the routing core adds the routing leaves, the cost overlay adds the vendored `accounting`, the board adds the overlay, the view adds the board and the overlay's figures record |
| Gateways and models | `changeset/git_facts.py`, `changeset/baseline.py`, `changeset/emit.py`, `grading/features.py`, `grading/handoff_facts.py`, `grading/planner.py` | their own package's leaves, `gitcall.py`, the layout layer, and the change-set gateway |
| Composition roots | `handoff.py`, `grading.py`, `changeset.py`, `doctor.py`, `rewind_unpublished_commits.py`, `check_regroup.py`, `rehearse_regroup.py`, `unpublished_range.py`, `gate_checkout.py` | the packages they compose, and the `project.py` and `gitcall.py` leaves; `rehearse_regroup.py` also the regroup check |

Every import edge under `core/scripts` is declared in the battery's allow table ([ADR: runtime package layout](adr/2026-07-06-the-python-core.md)). An undeclared edge, a declared edge with no file, or a bare entry import fails step 1g. One dynamic edge exists outside the static gate: the grading gateway imports `handoff` through `importlib`, both on the read that parses each ledger line and on the plan-record append. Because that edge is dynamic, the grading context re-derives over raw records the one ledger rule it shares with the router: which design-block validly supersedes another. The typed original is `handoff/ledger.py`'s; `grading/planner.py` and `grading/handoff_facts.py` each carry the same rule, and their suites pin it. Sanitization lives in the lowest layer, `handoff/schema.py`, so agent bytes never reach a terminal from any layer above it.

### Producer Tooling

| Module | Kind | Purpose |
|---|---|---|
| `registry.py` | library | The rosters: stacks, tools and their agent surfaces, channels, the engine sliver, the stack markers, the one layout reader |
| `write_guard.py` | library | The confined-write choke point: every tree-rewriting write passes through a declared scope |
| `retired_paths.py` | library and CLI | The retired-paths manifest: parse, coverage, the release-time update, and the trim to the upgrade floor |
| `changelog.py` | library and CLI | The changelog's release headings: the check against the stamped release, and the stamp of the unreleased notes at a cut |
| `own_changes.py` | library and CLI | The engine and hook files a project changed since its installed release, read from that release's tag before an upgrade replaces them |
| `upgrade_floor.py` | library and CLI | The upgrade-window check: a project's stamped release date against `UPGRADE-FLOOR`, before an install writes |
| `skills_tree.py` | library | Where an install puts the skills: the source prefix mapped to `.agents/skills`, the one move of an older install, and the rewrite of Claude Code's copy |
| `materialize.py` | application | Copy core then the stack slice into a target, channel- and tool-aware; report extras; delete only a symlink between the two rules-file names and a `.claude/skills` it rewrites or retires |
| `init.py` | application | Scaffold the project-owned files; never overwrite |
| `refresh-settings.py`, `refresh-gitignore.py`, `rules-file/refresh-chapters.py` | applications | Refreshers of the three project-owned files the harness co-owns: each adds what is missing, and the ignore refresh also replaces the lines that named single engine files |
| `rules-file/migrate-rules-file.py` | application | Fold a legacy `CLAUDE.md` into `AGENTS.md`: one rename, refused when two authored files exist |
| `render-agent-mirrors.py` | application | Render the per-tool agent bodies from each `.claude` base; prune orphans |
| `render-route-rules.py`, `render-adr-index.py` | applications | Generate the route-rule inventory and the ADR index from their sources; `--check` detects drift |
| `package-marketplace.py` | application | Render one plugin per stack and the marketplace manifest, deterministic and self-cleaning |
| `deps-report.py` | application | Collect every pinned version the upgrade skill tracks; fail on intra-item drift |
| `differential.py` | library | The differential oracle the contract nets share: one shipped command through two trees, comparing exit code, stdout, and stderr with the stamped timestamps masked. It names the nets' three exit codes: no difference, differences, could not run |
| `task_runner.py` | library | Run tasks, each in order or beside the others, time every one, and report each as it finishes; a task that raises ends the run. The battery's suite runner and the ledger replay hand it their work |
| `contract-nets.py` | application | Run the three contract nets at the same time against one baseline, report them as one, and record each net's seconds |
| `replay-ledgers.py` | contract net | Route every prefix of each recorded eval ledger and render the whole log through both trees, the ledgers beside each other |
| `fuzz-handoff.py` | contract net | Run identical synthetic ledgers through both trees and diff every handoff command, then the append each tree made |
| `fuzz-grading.py` | contract net | Run identical synthetic projects through both trees and diff the change-set verb and every grading command |
| `marketplace/prune-retired.py` | consumer-shipped application | Remove retired engine files from a marketplace consumer, bounded to the engine sliver |
| `marketplace/engines-notice.py` | plugin-shipped hook | Tell a starting session when a marketplace project's engines are missing, or its recorded release date is older than the plugin's or absent. Otherwise count the copied engine files that differ from the plugin's checksum list. Registered in a plugin's `hooks.json` alone |
| `marketplace/verify-install.py` | consumer-shipped application | Compare the copied engines with the plugin's checksums, and stop on an engine-folder entry the list does not name. Then import every engine module and ask each command for its help |
| `render-gitignore-block.py` | renderer | The consumer `.gitignore` block, rendered from the doctor's runtime roster and drift-gated |
| `render-branch-baseline.py` | renderer | The scanner baseline at the root of the branch `agent-team`. Printed for the files of a built branch tree, from the plugin reasons and the branch's own |
| `scan_baseline.py` | library | Reads, matches and renders scanner baseline entries for the packager and the branch renderer |
| `verify-harness.py` and `verify_harness/` | launcher and package | The battery; see [The Battery](#the-battery) |
| `*.sh` | orchestrators | `propagate-harness.sh` sequences render, materialize, package, battery; `materialize-samples.sh`, `release-version.sh`, `marketplace/setup.sh` sequence their one operation each. `registry.sh` is the sourced helper library, roster-free by a producer test. `review-survey.sh` prints the size, churn, and overlap measurements the `/review-harness` agents anchor on |

Guardrails:

- Python holds the logic; bash sequences Python and holds no roster ([ADR: logic in Python, orchestration in bash](adr/2026-07-06-the-python-core.md)).
- A tree-rewriting script writes only through `write_guard` inside a declared scope, and the battery bans raw write primitives elsewhere ([ADR: network and write confinement gate](adr/2026-07-02-tiered-maintainer-workflow.md)).
- The stack layer copies after core and wins on overlap; a materialization replaces the harness-owned runtime whole ([ADR: materialize is a complete replacement](adr/2026-06-11-materialize.md)).
- One layout reader serves init and materialize; a malformed layout raises, never defaults ([ADR: one layout reader](adr/2026-06-11-materialize.md)).
- Generated surfaces are rendered from source and gated for drift, never hand-edited: the agent mirrors ([ADR](adr/2026-07-02-tiered-maintainer-workflow.md)), the route-rule inventory ([ADR](adr/2026-07-02-deterministic-routing-engines.md)), the ADR index, the retired-paths manifest ([ADR](adr/2026-06-11-materialize.md)). The plugins are built from source on demand and committed nowhere on `main`, so they cannot drift ([ADR](adr/2026-12-17-the-plugins-leave-main.md)).

### The Battery

`verify-harness.py` is a launcher whose header carries the authoritative step list and whose body dispatches in order. The steps live in `verify_harness/`: `text.py` holds pure helpers, `battery.py` the aggregator, and `suite_runner.py` the runner of the Python suites. It turns each suite into a task for `task_runner.py` and reads what unittest printed. `checks/` holds the step functions grouped by the evidence they read ([ADR: check-sync decomposition](adr/2026-07-06-the-python-core.md)). The groups are `lint` for the static tools, `sync` for rendered-tree parity and content invariants, `suites` for subprocess suites, and `confinement` with `confinement_ast` for the egress and write gates. The `lint` group also runs `probe_annotations.py`, which imports the shipped runtime and evaluates every annotation, since Python 3.14 defers that evaluation and an older consumer interpreter does not. The doctor is probed in both of its load contexts. Beside the grading package it runs as a script; loaded by path from `materialize.py` or `render-gitignore-block.py`, that package is absent and its engine import falls back.

The aggregator's contract: a step calls `note` with its title, then closes with `report(problems, pass_line)` or with `record_pass`, `skip`, or `fail` directly. The run aggregates and exits once. A step's time runs from its `note` to the next one, and a step of one second or more prints it as it ends. The launcher prints the steps of one second or more above the verdict. It writes the run to a file of its own under `.scratch/battery-times/` at the repository root, named by the run's start time and process. The file records the run and each step's seconds; `run_record` in `battery.py` is its shape. The folder is per checkout and ignored by git, no check reads it, and a failed write leaves the verdict unchanged. It is the one write of the battery's own package, which the write scan of the producer glue does not cover; a link in place of the folder is refused. `contract-nets.py` writes its seconds through the same function, to `.scratch/contract-net-times/`. The test trees of the sample, tools, and eval steps and the harness test scripts run through `suite_runner.py`. It runs a test file or class marked `parallel_safe` beside the others, up to one process per core, and every other one in order ([§ Suites Beside Each Other](#suites-beside-each-other)). The runner times each job. Below the step times the launcher prints, per suite step, the time the step waited beside its jobs' own times added up, then the slowest jobs. Jobs run beside each other compete for the cores, so the sum is no measure of a saving; the step's time across runs is. The run's file holds every job under `suites`. `battery.py` also holds what steps share. `RenderCheck` and `check_render_faithful` are the render-and-compare core behind `check_faithfulness`; `shell_scripts` is the script finder the shellcheck step and the confinement gate both walk.

The confinement gate scans two tiers, the shipped runtime and the producer tooling with every tool under `tools/`. Four trees under `harness/` stay off the producer list: `core/` and `stacks/` scan as the shipped tier, `verify_harness/` is the checker itself, and `init/` holds project-owned skeletons. `evals/` belongs to neither tier and is out of scope. The repo-level `scripts/` scans on the producer tier, and the bash scan also reads `.githooks/`. A shell script runs a git network subcommand only under a `sanctioned_shell_egress` entry; `scripts/push.sh` holds the one entry. A Python file starts `ssh` only under a `sanctioned_ssh` entry, which admits files under `tools/` alone; `tools/agent-vm/agent_vm_ssh.py` holds the one entry. The gate's bash scanner reads statically: a quoted command word reaching execution through `eval` or `bash -c` is invisible. The network CLIs it searches for are a named denylist.

`--quick` refuses while any derived tree is dirty and otherwise skips the re-render and sub-suite steps whose inputs the guard proves untouched. `--strict` turns a missing external tool from a skip into a failure; both push gates run strict ([ADR: the battery gates every push](adr/2026-07-02-tiered-maintainer-workflow.md)). The same import-boundary check that gates the runtime gates the battery's own package: launcher, checks, aggregator, helpers, one direction.

### Suites Beside Each Other

The battery runs its Python test trees and the harness test scripts through one runner, `harness/verify_harness/suite_runner.py`. The hook suites of the sample step run one after the other, outside it. A test runs after the one before it unless it carries the `parallel_safe` mark its test tree defines:

```python
from tests.marks import parallel_safe

suite_mark = parallel_safe        # every class of the file


@parallel_safe                    # one class of an unmarked file
class ProtectedPaths(unittest.TestCase): ...


@parallel_safe(False)             # one class of a marked file that runs in order
class UsesAFixedPort(unittest.TestCase): ...
```

The mark is a claim about each test it covers: the test writes only under its own temporary directory and reads nothing another test changes. The rules of [Fixtures and Cleanup](harness-testing-principles.md#fixtures-and-cleanup) are what make the claim true.

- A class's own mark decides, then its file's `suite_mark`; with neither the class runs in order.
- In a discovery tree, each marked class runs as a process of its own, beside the others. All other classes run in one process, sorted by name.
- A suite script, as under `harness/tests/`, is one process and imports the mark as `from marks import parallel_safe`. It runs beside the others when its file is marked and no class in it opts out. The runner reads a script's source and does not import it. A form it is unsure of keeps the script in order: the mark under another name, a second assignment to `suite_mark`, the mark called with any argument.
- The decorator lives in the test tree, `tests/marks.py` under `tools/agent-dev/`, `tools/agent-vm/` and `harness/`; a tree gets its own with its first marked test, and the copies are one text. The runner imports none of them. In a discovery tree it reads what the mark left on the class and the file, so the mark counts under any import name.
- The runner starts as many processes at once as the machine has cores. `VERIFY_HARNESS_WORKERS=1` runs them one after the other, which tells a test that fails only in company from one that fails alone.
- Steps run one after the other; the runner works inside a step.
- A discovery tree's run is held to its count: the tests that ran equal the tests discovery lists, or the step fails. A tree whose classes cannot be listed runs by plain discovery, in order; the step says so and fails on a run of no test. A suite script is held to its exit code.

A test is marked after repeated runs beside the others pass. A test that fails only in company is fixed at the test; the mark is never removed to hide it ([ADR: marked suites run beside each other](adr/2026-12-12-the-battery-runs-marked-suites-beside-each-other.md)).

### Eval Bench and Tools

| Module | Purpose |
|---|---|
| `evals/run_eval.py` | Run version × task × repetition cells against the fixed system under test; persist one run folder per cell |
| `evals/summarize.py` | Regenerate every derived view from the run folders and the operator notes; `--check` fails on drift |
| `evals/records/bench_paths.py`, `evals/records/json_values.py`, `evals/pages/page_text.py` | The bottom layer of the views: where the bench keeps its files, typed reads out of decoded JSON, and the text pieces the pages share, each inert in a terminal |
| `evals/records/ledger_facts.py`, `evals/records/run_scope.py`, `evals/records/run_records.py`, `evals/records/operator_notes.py`, `evals/records/development_costs.py` | The records layer: a ledger's facts, what a change touched beside its triage, the run folders loaded, refused and held to their bar, the dated notes, and the development costs kept by hand. No page is imported here |
| `evals/pages/trend_page.py`, `evals/records/escalations.py`, `evals/records/spend_noise.py` | Render the trend page and its data, with the moves more reps would settle and the spread chance alone gives |
| `evals/pages/run_page.py`, `evals/pages/tools_page.py`, `evals/pages/trial_page.py` | Render one run's page, the comparison of the tools, and a trial beside the team with a full report per version |
| `evals/pages/tools_views.py`, `evals/pages/tools_figure.py` | Assemble the tools page and a full report per version; draw every tool on each task, the criteria, and the defects behind the quality |
| `evals/pages/costs_page.py`, `evals/pages/costs_figure.py` | Add up what every tagged run and its grading used at list price, per month, root model and version, and what developing the harness used, as tables and figures |
| `evals/pages/version_trend.py` | Set the versions beside each other, for the tools page and a trial's: the averages over the tasks every version has run, as a table and a figure |
| `evals/pages/trial_overview.py`, `evals/pages/trial_figure.py` | Read each model and shape of a trial against the stated rule, and draw every setup overall, each shape's quality, cost and time per task, the criteria and the defects behind the quality, and every measure from simple to complex tasks |
| `evals/records/judge_verdict.py` | Turn the blind judge's defect ratings into a score per facet, and refuse an incomplete answer |
| `evals/records/java_patch.py` | Read a recorded Java patch by pattern: files, methods, request mappings, added tests and the counts of the fixture's testing rules |
| `evals/progress.py` | Report a sweep while it runs: each cell on the bench's bar beside a recorded version, and what its ledger shows; writes nothing |
| `evals/compare_tools.py` | Run one tagged version on every tool through the runners, only the cells still missing, then the judge and the pages; commits nothing |
| `evals/overview_facts.py` | Print the counts behind the tools page's overview texts, and refuse a recorded text with a figure that occurs nowhere in them |
| `evals/trials/trial.py`, `evals/trials/trial_registry.py` | Hold what a trial, another shape of the harness, tells the bench about itself, and list the trials; the runner and the pages name none |
| `evals/trials/generalist_trial.py`, `evals/trials/generalist_review.py` | The `agent-generalist` trial: turn a built plugin, or a project that holds the harness as files, into the trial's, and read from a run's sessions whether its review was independent |
| `evals/trials/agent-generalist/review_route.py` | Run in the workspace of a trial run: name who is next in the review, and write the reviewer's prompt |
| `evals/render_figure.py`, `evals/refresh_trend.py` | Redraw the dated trend figure from the trend data; the two-step refresh |
| `tools/harness-stats/accounting.py` | The canonical usage-accounting module and pricing table |
| `tools/agent-dev/agent_dev.py`, `agent_dev_config.py`, `agent_dev_profiles.py`, `claude_dev_scrub.py`, `ide_preflight.py`, `open_weight_preflight.py` | Proxy policy from configuration, one profile per agent tool and the session's settings document it names, the container-private settings replica, the IDE tool-set check, the open-weight model-map check; the engine launcher is bash |
| `tools/agent-vm/agent_vm.py`, `agent_vm_config.py`, `agent_vm_state.py`, `agent_vm_parallels.py`, `agent_vm_ssh.py`, `agent_vm_show.py`, `connect.py` | `claude-vm`: the commands, the policy and the files derived from it, the keys and records on the Mac, the VM in Parallels, the one module that opens SSH, the progress output, the relay to a VM found by name |
| `tools/agent-vm/project_state.py`, `project_sync.py` | `claude-vm`: a project's state as one git commit, and the sync that treats the VM's answers as hostile |
| `tools/agent-vm/guest/` | Runs in the VM: the setup and the boot test in bash, the checked downloads, the protection checks and the VM's side of the sync in Python |

Run folders are ground truth and every view is derived; a development version's folders and trend page are never committed ([ADR: cost per pass against a fixed SUT](adr/2026-07-15-the-eval-bench.md)). The accounting module has one canonical home in `tools/` and one vendored copy in the runtime ([ADR: single pricing source as a gated vendored copy](adr/2026-07-06-the-python-core.md)). Battery step 2d compares the two byte for byte. Methodology, tiers, and the run-folder layout are in [`evals/README.md`](../evals/README.md).

## Contracts

| Contract | Purpose | Source | Decision |
|---|---|---|---|
| The ledger | Append-only JSONL, one canonical record per newline-terminated line; ordering is file position, timestamps are stamped at append and never a routing input | `handoff.py`, `handoff/schema.py` | [ADR](adr/2026-05-08-the-handoff-ledger.md) |
| Lock-free append | One positional `os.write` on an append-only descriptor; the receipt line number is exact; a glued tail warns on append and blocks on validate and route | `handoff.py` | [ADR](adr/2026-05-08-the-handoff-ledger.md) |
| Record union | One frozen dataclass per record type; the lift is total and never raises; the schema alone owns requiredness; field parity between schema and dataclass is a tested gate | `handoff/records.py` | [ADR](adr/2026-07-06-the-python-core.md) |
| Schema subset | A closed keyword vocabulary; an unknown keyword is an error; patterns and enums may resolve from the layout | `handoff/schema.py`, `schemas/scratch/` | [ADR](adr/2026-06-14-layout-declares-the-project.md) |
| Decision payload | Three kinds, dispatch, blocked, escalate, each naming its rule and reason; a bounce dispatches the producing agent; route exits zero with any decision and never repairs the log | `handoff/routing.py`, `handoff.py` | [ADR](adr/2026-07-02-deterministic-routing-engines.md) |
| Route-rule inventory | Generated from the four decision constructors; drift fails battery step 3j; one rule lives outside the inventory: `override`, which `route-override` records | `render-route-rules.py`, `route-rules.md` | [ADR](adr/2026-07-02-deterministic-routing-engines.md) |
| Cost attribution | A subagent transcript is one dispatch. A step's window selects the transcripts it overlaps and sums each whole, exact while no two dispatches of one agent type overlap. The slice roll-up windows messages instead. A tier variant joins its base type; a transcript with no agent type or no placeable stamp is dropped; the mtime bound prunes on the last write | `accounting.py`, `handoff/cost.py` | [ADR](adr/2026-07-15-the-eval-bench.md), [ADR](adr/2026-07-06-the-python-core.md) |
| Layout table | Each package reads only its own sections through its own reader; the schema resolves named keys; the routing core reads the extra reviewers and the grading switch | `scripts/layout.toml`, the three config modules | [ADR](adr/2026-06-12-docs-as-harness-project-api.md), [ADR](adr/2026-07-17-module-derivation.md) |
| Stack defaults | Two tables only, merged key by key under the project's layout; a foreign key fails the load | `scripts/agent-team/layout-defaults.toml`, `grading/config.py` | [ADR](adr/2026-06-18-the-reviewer-roster.md) |
| Review plan | An engine-authored record per build pass naming risk, scope, basis, and roster; a gray plan defers to the planner; absent or invalid plans fail closed to the full roster | `grading.py`, `grading/planner.py` | [ADR](adr/2026-06-18-the-reviewer-roster.md), [ADR](adr/2026-06-11-model-tiering.md) |
| Change set | One definition of the diff under review, shared by every reviewer and the grader; the snapshot never touches the real index. A product workspace yields one set per present member beside the project's, every path spelled from the project | `changeset/emit.py`, `changeset/git_facts.py` | [ADR](adr/2026-06-21-fresh-eyes-review-changeset.md) |
| Grading facts | Six facts read from the ledger, every one null on an absent or unreadable log | `grading/handoff_facts.py` | [ADR](adr/2026-06-05-the-change-grader.md) |
| Conventions and coverage maps | Lists for the implementer's walk and the reviewers' checklists; neither carries a verdict on its rows. The conventions map is a gate check whose exit code reports only resolution; the gate skill records it in `gate_checks_run` | `grading/conventions.py`, `grading/coverage.py` | [ADR](adr/2026-09-03-test-conventions-at-write-time.md) |
| Coverage trace | A `build-pass` names the tests for each acceptance criterion and edge case its slice owes. `handoff.py append` runs `grading.py coverage-check` as a child against the ledger the append names, and refuses on any gap or on a check that cannot run. The files come from git's listing through `changeset/git_facts.py`, with a pruned walk outside a repository; a workspace member's files are spelled with its declared path. The child is the one handoff-to-grading edge, the same one the review-plan engine uses, so the import table gains no edge. The check is a presence check on test-file text, never proof that a test runs or proves its criterion | `handoff.py`, `handoff/gates.py`, `grading/coverage.py` | [ADR](adr/2026-11-29-the-requirement-states-intention.md) |
| Contracts sync | A requirement id present in the PRD and the design doc, or a named failure | `grading/contracts.py` | [ADR](adr/2026-07-18-design-truth-mid-slice.md) |
| Backlog connector | Candidates are PRD ids minus delivered, non-goal, and superseded; the team's board enters through a project-owned shell connector with a fixed row format | `backlog.py`, `scripts/backlog.sh` | [ADR](adr/2026-09-12-backlog-connector.md) |
| Doctor manifest | The blocking checks of a project's briefs, driven by one expectations file; `handoff.py` reads its agent definition paths for `route-override` | `doctor.py`, `doctor-expectations.toml` | [ADR](adr/2026-06-12-docs-as-harness-project-api.md), [ADR](adr/2026-06-14-the-doctor.md) |
| Hooks | Five backstops with declared fail directions; the deterministic control is `handoff.py validate` in the quality gate | `.claude/hooks/` | [ADR](adr/2026-05-08-the-handoff-ledger.md), [ADR](adr/2026-06-04-dispatch-lifecycle.md) |
| Registry rosters | One definition of stacks, tools, channels, and the engine sliver, imported by every producer script and bundled into every plugin | `registry.py` | [ADR](adr/2026-06-14-distribution-channels.md) |
| Write guard | A context-scoped allowlist of roots; a write outside it fails closed; delete verbs never follow symlinks | `write_guard.py` | [ADR](adr/2026-07-02-tiered-maintainer-workflow.md) |
| Confinement policy | One manifest of sanctioned writers, spawners, egress, and network; a stale sanction fails | `confinement-policy.toml`, `verify_harness/checks/confinement.py` | same ADR |
| Retired-paths manifest | Holds the upgrade window; the release script appends the set difference between the last tag and the working tree, and a move of the floor removes the sections below it | `retired-paths.txt`, `retired_paths.py` | [ADR](adr/2026-12-17-the-upgrade-floor-moves-by-decision.md) |
| Managed chapters | The harness-owned chapters of a consumer's rules file, replaced heading to heading; the stamp line is the reserved token | `rules-file/refresh-chapters.py` | [ADR](adr/2026-06-12-docs-as-harness-project-api.md) |
| Handbook delta | The pinned line-set difference between the root handbook and the shipped copy | `handbook-delta.expected` | [ADR](adr/2026-07-02-tiered-maintainer-workflow.md) |
| Sample brief delta | The judged lines by which the samples' architecture, security and testing briefs differ from what an install writes; any other line fails, line order aside | `sample-brief-delta.expected` | [ADR](adr/2026-12-22-a-test-is-judged-by-the-defects-it-catches.md) |
| Enforcer tactic pin | The judged set of stack-enforcer checklist lines naming a building block or annotation without citing the brief; a new line fails until judged | `enforcer-tactics.expected` | [ADR](adr/2026-06-13-documentation-standards.md) |
| Install verification | The exact installed module list is run, never discovery; the battery's own steps use discovery | `materialize.py`, `marketplace/setup.sh` | [ADR](adr/2026-06-11-materialize.md) |
| Run folder | One folder per cell with manifest, result, ledger, costs, patch, egress log; derived pages regenerate from it | `evals/run_eval.py`, `evals/summarize.py` | [ADR](adr/2026-07-15-the-eval-bench.md) |
| Pricing table | One family table, dated overrides, cache multipliers; the single edit point for cost | `tools/harness-stats/accounting.py` | [ADR](adr/2026-07-06-the-python-core.md) |

## Constants

Values live in source; this table names the constants with cross-module meaning and where each is defined.

| Constant | Meaning | Source |
|---|---|---|
| `ROSTER_FLOOR` | The four mandatory reviewers; extras extend, nothing removes | `handoff/records.py`; restated as `REVIEWERS` in `grading/config.py` and pinned by the doctor manifest |
| `SUBSTANTIVE` | The record types that close a dispatch | `handoff/records.py` |
| `RETRY_CAP` | Build retries and truncation continuations before re-triage | `handoff/records.py`; the build-failure schema pins the same bound |
| `REVIEW_ROUND_CAP` | Fix rounds a review cycle buys; from the cap on, the bar is critical-only | `handoff/records.py` |
| `DISPATCH_BUDGET`, `BOUNCE_CAP`, `RETRIAGE_CAP`, `CONSULTATION_CAP`, `SILENT_REPEATS` | The ceilings on what the recovery ladders compose into: dispatches a slice, gate bounces, re-triages, consultations, repeats of one dispatch | `handoff/routing.py` |
| `STANDING_HALTS`, `STANDING_RULE` | The halts only a human answer lifts, and the decision returned while one has none | `handoff/ledger.py` |
| Role names | `IMPLEMENTER`, `ROUTINE_IMPLEMENTER`, `DESIGNER`, `PRODUCT`, `PLANNER`, `PLAN_ENGINE`, `GRADER`, `COORDINATOR`, `HUMAN`; `SHIPPED_AGENTS` is the set an override may name without a definition file | `handoff/records.py` |
| `SURFACE_REVIEWERS`, `STACK_DEFAULT_KEYS`, the size threshold | The surface-to-reviewer map, the two defaultable layout tables, the oversize trigger | `grading/config.py` |
| `git_environment`, the tree-sha pattern, the diff operations | The git environment, which drops the variables that redirect a diff or name another repository, index, object store or configuration. The only accepted tree name shape, and every diff with no external driver, no text conversion, and fixed header prefixes | `gitcall.py`, `changeset/git_facts.py` |
| Engine timeout, route re-read delay, route hook timeout | Child-process bounds around the plan engine and the stop hook | `handoff.py`, `intake-stop-guard.py` |
| `STACKS`, `TOOLS`, `CHANNELS`, `ENGINE_SLIVER`, `PLUGIN_NAMESPACE` | The producer rosters | `registry.py` |
| `RUFF_TARGETS`, `ENTRY_MODULES`, the suite floors | The lint scope, the solo mypy entries, the minimum suite counts | `verify_harness/checks/lint.py`, `suites.py`, `sync.py` |
| `PRICE`, `PRICE_OVERRIDE`, cache multipliers | List pricing | `tools/harness-stats/accounting.py` |

Exit codes are an interface:

| Application | Exit codes |
|---|---|
| `handoff.py` | 0 success; 1 validation, parse, or I/O failure; 2 usage, no project, or a refused default ledger; 3 no matching record. `route` exits 0 with its decision |
| `grading.py`, `changeset.py` | 0 success; 1 broken layout, unresolved base, git failure, or append failure; 2 no project |
| `backlog.py` | 0 success; 2 connector or id failure, or no project; the connector's own 3 and 4 are probe sentinels |
| `bounded_check.py` | the check's own code; 75 not started, another check runs; 124 stopped at its limit; 128 plus the signal when ended from outside; 2 a wrong call |
| `doctor.py` | 0 no failing check; 1 any failing check; 2 manifest error or no project |
| Hooks | allow and log-guard always exit 0, with a decision or nothing. Stop-guard and continue-only exit 0 to allow and 2 to block. Under Vibe the stop guard always exits 0 and prints a `deny` response to block. The continue-only guard's exit 2 denies there because its registration is `strict`. The Vibe spawn guard always exits 0 and prints a `deny` response to deny; its registration is `strict`, so a failing run denies as well. Under Codex CLI the stop guard exits 0 and prints a `block` decision to continue the session; it takes the project from its own location. The Codex agent guard exits 0 and prints a `deny` decision; on its own failure in `spawn` mode it denies. On Python older than 3.11 it exits 2 in every mode: the spawn registration refuses, and the other two turn the exit into a pass. The rules-file guard always exits 0, its stdout a plain-text notice added to the session context. Claude Code treats 2 as the blocking exit whose stderr reaches the model; any other non-zero exit is a non-blocking error |
| `verify-harness.py` | 0 pass; 1 any failure or a refused `--quick`; 2 usage |
| `materialize.py`, `init.py` | 0 success; 1 target, layout, or verification failure; 2 usage; `materialize.py` alone, 3 an install older than the upgrade window |

## Scale and Load

Every input the harness's Python reads is bounded, and no path is hot: the cost that matters is model tokens, never CPU. Each row below is the recorded basis for the structures the code chooses.

| Data set or path | Realistic size | Growth | Access pattern | Form |
|---|---|---|---|---|
| One slice's handoff ledger (`.scratch/handoff.jsonl`) | Tens of records; the largest recorded eval ledger holds 108 lines | Per dispatch, bounded by the slice's retry and review caps | One appending process at a time; every reader loads the whole file | Read whole into a list of records; routing scans it once per call |
| The recorded eval corpus (`evals/results/runs/`) | 587 committed ledgers, 15,371 lines in total | Per committed run | Read-only by the replay and summarize scripts | Loaded folder by folder; never indexed |
| A fuzz run (`fuzz-handoff.py`, `fuzz-grading.py`) | 250 ledgers of up to 14 lines, and 25 projects of up to 10 records, by default | Per invocation, by flag | Generated and discarded in one process | Plain lists; the differential comparison is a per-ledger equality |
| A change set (`scripts/agent-team/changeset.py`) | The working tree's diff against the slice's starting commit: tens of files | Per slice | One reader | Read once through the git gateway; classified by a single pass over the paths |

- **Hot paths:** none. Every script runs once per hook or dispatch over the bounded inputs above.
- **Limits:** none imposed by the deployment beyond the sandbox's file allow-list. A hand-written structure appears nowhere in the tree; every collection is a standard-library type.

## Dependency Policy

- The shipped runtime imports the standard library or a sibling module in its own scripts tree, ships no dependency manifest, and targets Python 3.11 ([ADR: logic in Python, orchestration in bash](adr/2026-07-06-the-python-core.md)). Battery step 1c enforces this across every tree that reaches a consumer. The invariant is stated once in [`harness/README.md`](../harness/README.md#the-stdlib-only-invariant).
- The producer tooling, the battery, the eval bench, and the tools follow the same rule by convention. The one manifest in the repository is the root `pyproject.toml`, which configures ruff and mypy and ships nowhere.
- External developer tools, ruff, mypy, bandit, shellcheck, are optional on a maintainer host and required under `--strict` ([ADR: typed Python core](adr/2026-07-06-the-python-core.md)). A missing tool is a loud skip, never a silent pass. Their versions are pinned in three places, the root `pyproject.toml`, the container image, and the CI workflow, and battery step 6bb holds the three equal.
- A new runtime dependency is not added. A new producer-side tool joins only through the skip-if-missing contract with its pin in all three places.

## Security Context

| Code | Runs where | Data leaving the machine | Inputs it does not trust |
|---|---|---|---|
| Shipped runtime | The consumer's project root, under whichever agent tool dispatched it | None | The ledger, the layout, the diff, the PRD, the test tree, transcripts, the connector's output, the project's docs |
| Producer tooling and battery | The maintainer's host | One sanctioned `git ls-remote` in the deps report | The working tree it renders from; nothing it writes lands outside a declared scope |
| Eval bench | The agent turn inside the claude-dev container by default, measurement on the host | Proxy-allowed HTTPS to the model API and the build dependency chain, every request logged per run | Everything the agent leaves behind: ledger, patch, build scripts; the patch text shown to the judge |
| claude-dev | Host launcher, container workload, proxy container | Proxy allow-list, plus one filtered plain-HTTP path to the `[open-weight]` peer under `--ow`. The shipped map's cloud tags leave through that peer to the tag's vendor, outside the proxy's log. Telemetry off by default | The project directory, the settings replica, the per-project `~/.claude` shadow, the IDE's exposed tool set |
| opencode-dev | The same three components, run by the same engine | Its own allow-list under the same rule order, and the reverse port admitting `POST /v1/chat/completions`, with the same cloud-tag leg under the shipped map; `HTTPS_PROXY` only | The project directory, the host's `opencode.json`, the per-project data shadow |
| vibe-dev | The same three components, run by the same engine | Its own allow-list under the same rule order, with `api.mistral.ai` as the one vendor host. The reverse port admits `POST /v1/chat/completions`, with the same cloud-tag leg under the shipped map; `HTTPS_PROXY` only. Telemetry off by default | The project directory, which Vibe asks once to trust before it loads the project config; the host's shared `hooks.toml`, agents, skills and plugins; the per-project `~/.vibe` shadow |
| codex-dev | The same three components, run by the same engine. One device login and five headless eval sessions observed (read at Codex 0.177.3, 2026-12-12) | Its own allow-list under the same rule order, with `chatgpt.com` and `auth.openai.com` as the two vendor hosts. No reverse port: `--ow` is refused. `HTTPS_PROXY` only. Analytics and feedback declared off by default, in a settings file the session can outrank | The project directory, which Codex asks once to trust before it loads the project config; the host's shared `hooks.json` and the skills under `~/.agents`; the per-project `~/.codex` shadow; the one login file every session can read and write |
| claude-vm | A command on the Mac, root's setup scripts in the VM, the session account in the VM | From the session account: an allow-list of names through a proxy in the VM. From root's setup there: direct downloads of Ubuntu packages and build tools. From the Mac: the download of the Ubuntu image | Every answer and pack from the VM, its terminal output in the tool's own lines, the project folder with its git settings |
| harness-stats | The host, reading `~/.claude` | None | Transcript JSON; a malformed line is skipped |

## Threat Model

Boundaries validate; internal code trusts its contracts. Every input in the table above is agent-written or operator-edited, and each has one reader that owns its defense.

| Input | Boundary reader | Defense |
|---|---|---|
| Ledger | `handoff/schema.py`, `handoff/records.py` | A record type holding a path separator, `..` or a NUL is refused before a schema is read. Strict JSON rejects duplicate keys and non-finite numbers; the lift never raises; schema gates run per record before any typed read; raw reads are sanctioned at three sites only |
| Ledger, grading side | `grading/handoff_facts.py` | A malformed line is skipped; an unreadable log nulls every fact |
| Layout | the three config readers, `handoff/roster.py` | Malformed reviewer extras block the route; a bad layout-sourced pattern is reported, not raised; the grading and change-set readers raise on a broken install |
| Diff, PRD, test tree, coverage trace | `grading/conventions.py`, `grading/coverage.py` | Control bytes are stripped before rendering; read problems land in notes, never in an exit code. A malformed trace item decodes to an item that covers nothing, and the coverage check names it as a gap |
| Repository reads | `handoff/repository.py` | Every read answers None on failure; the autofix audit fails closed on it, and the scope lock does while the entry is the latest record; the PRD read is size-capped |
| Tree names and refs | `changeset/git_facts.py` | Bare hexadecimal tree names only; a dash-prefixed or symbolic reference is refused; the planner receives only these hardening readers |
| Requirement ids and scope-override sources | `handoff.py`, `handoff/scope_lock.py` | Full-match patterns before a child argv or an integer parse |
| Routing decisions and halt answers | `handoff.py`, `handoff/gates.py`, `handoff/ledger.py` | The append path refuses a `route-decision`; an override is refused for a name that is no agent, an unknown slice, or an unanswered halt; a `human-decision` must name an unanswered halt of its slice; an override naming the grader counts only after the reviews of the build reported. The record's author field is self-declared. Nothing proves a human wrote an answer or that root ran an override. Claude Code's approval hook leaves the `human-decision` append to the ordinary prompt and approves `route-override`; no other tool prompts for either |
| Transcripts | `accounting.py`, `handoff/cost.py` | Any failure drops the cost overlay; the board never gates |
| Connector output and arguments | `backlog.py` | The id is pattern-checked before any shell; path and id pass as positional arguments, never interpolated; stderr is scrubbed |
| Project rules files | `rules-file/migrate-rules-file.py`, `doctor.py`, `rules-file-guard.py` | The import test reads 64 KiB; the settings, layout, and old-name reads stop at 1 MiB, and none opens a pipe or a device; an import inside a code fence is no import; a path leaves no non-printable character in a row or a notice; a rename or unlink that would leave the project is refused |
| Project files the installers write | `materialize.py`, `marketplace/setup.sh`, the three refreshers, `prune-retired.py` | Every destination is resolved before the first write. A broken symlink, or one that leaves the project, stops the install with nothing written. `write_guard` creates its temp file exclusively, under an unpredictable name |
| Hook stdin | the five hooks, `marketplace/engines-notice.py` | The allow and log-guard hooks defer on malformed input. In a project install the allow hook also defers unless the payload's working directory is the project's top folder. Elsewhere the relative engine path names another file. The stop guard and the rules-file guard fail open; the continue-only guard fails closed. The plugin's engines notice fails open, reads its project files to a cap, and prints fixed text with parsed dates and a count. In a plugin, once the matcher approves a command, the approval hook asks on any failure of its comparison. The continue-only guard fails closed on a payload without a working directory |
| Copied engines on the marketplace channel | `handoff-allow.py`, `intake-stop-guard.py`, `engine_copies.py` | A copy that differs from the plugin's checksum list differs. So does any entry in `scripts/agent-team/` or `schemas/scratch/` the list does not name: a file, a link, a bytecode folder. A folder that resolves outside the project differs. The engines write no bytecode. A hook runs in a plugin when its file sits in `hooks/` at the plugin's root, never by a variable or a project file: a project's hooks sit in `.claude/hooks/`. In a plugin, the approval hook allows only from a working folder holding `scripts/layout.toml` as a regular file, the folder the engine enters. It allows only after its own comparison of that folder found no difference. It answers "ask" with fixed text on a difference, and on a comparison that fails or passes its deadline. Every plugin hook starts as `python3 -I -B`. The stop hook starts the project's engine only when the comparison finds no difference. A file can still change between the comparison and the run |
| The default ledger path | `handoff.py` | The default `.scratch/handoff.jsonl` is refused with exit 2 when it or its folder resolves outside the project, or when it has a second hard link. A swap between the check and the open is not covered. An explicit `--file` is not checked |
| Terminal output | `handoff/schema.py`, `grading/conventions.py`, `grading/coverage.py` | One sanitizer drops control and direction characters from every string the handoff engine prints; route output is ASCII-escaped JSON; the two grading maps drop control bytes from every line they list |
| Router output in the session | `intake-stop-guard.py` | Only agent and rule names of the form `[a-z0-9][a-z0-9-]{0,63}` reach the nudge; any other value is replaced by a fixed word. A `.scratch` folder or ledger that resolves outside the project stands the guard down before it writes |
| Child processes | `handoff.py`, `gitcall.py` | The engine child is a constant sibling path with list argv, an isolated interpreter, and a timeout; the battery's confinement steps gate every spawn and every write in the glue. Every engine starts git through `gitcall.py` alone: its reading operations, its four writing operations, and a private runner beneath them. The scaffolder `init.py`, which a plugin bundles, loads the module by path and reads git through its `tracked_files` operation. `materialize.py` loads it the same way and asks through `is_ignored`. Each command runs with `core.fsmonitor=false`, `core.hooksPath=/dev/null` and `log.showSignature=false`, so git starts no monitor program, no hook and no signature verifier. The environment sets `GIT_NO_LAZY_FETCH=1`, so a partial clone fetches no missing object; git older than 2.45 ignores the variable and fetches. The environment sets `GIT_NO_REPLACE_OBJECTS=1`, so a replace ref never stands in for a named object. Git still runs the clean or process filter the repository configures, when `add` stages a path or `diff` compares it with the working tree. The rewind's checkout runs the smudge or process filter for each path it writes. Dropping `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE` means a work tree set only through those variables is not seen, and an engine started from a commit hook reads the repository's index. The first writing operation puts blob and tree objects into the repository's object store and leaves the index and working tree unchanged. The rehearsal writes objects no ref names. It refuses a repository whose configuration names a merge driver, turns `merge.renormalize` off, and reads attributes from the tree it picks onto. It runs on the `rehearse_regroup.py` command alone. The gate checkout makes one folder at a commit the rehearsal built, with hooks off. It removes only a folder git lists as a detached worktree at such a commit; git keeps that folder's own HEAD among its worktree records. The smudge or process filter runs for each path it writes. It runs on the `gate_checkout.py` command alone. The rewind moves a branch only to an ancestor of the current commit, or to the commit its own backup ref names. It drops no commit a remote-tracking branch reaches, and records the commit it left under `refs/prepare-ship/backup` once the move has landed. The move is a checkout that git refuses when an untracked or ignored file sits where the target holds a path. Three limits stand. The checks and the move are separate git commands, so a file or a commit written between them is not seen. The writability test asks the system, and a file a sandbox denies by name is seen only once it exists. A `core.worktree` set in the repository's configuration names the tree every check and the move act on. The module refuses an empty or dash-led revision before git starts. The confinement gate refuses a git sanction on any other shipped file, a reference to the private runner outside `gitcall.py`, and a public operation taking a variable argument list. One producer script outside the plugins starts git itself: `own_changes.py`, under the module's environment. Its git commands read the reference's own clone alone, and as operations they would ship to every project |

One boundary the installers do not hold. The engines run from the project's `scripts/agent-team/` directory and the hooks from `.claude/hooks/`, `.vibe/hooks/` and `.codex/hooks/`, at install-time verification and in every session, so Python resolves imports there first. A file the repository plants in one of them under a standard-library name runs with the developer's privileges. Installing the harness into a repository therefore trusts that tree, as running its build does. An untrusted repository belongs in `claude-dev` ([tools/agent-dev](../tools/agent-dev/README.md)).

One folder is the harness's as a whole. `scripts/agent-team/` holds the engines and nothing of the project's: the installers replace its files and remove the listed retired ones without asking, a test file under a harness suite's name included. The materialize skill asks about any other file it finds there. On the marketplace channel, setup names such a file and keeps it, and the handoff command asks before it runs until the file is gone. The same holds for `schemas/scratch/`, whose schemas the handoff command reads. A project's own script or test lives in `scripts/` beside it. The hook folders are shared, and there the name `test_*.py` is the harness's.

Guardrails with their decisions:

- The route never repairs and never guesses; a dirty log blocks and an ambiguous state escalates ([ADR: single deterministic tool](adr/2026-05-08-the-handoff-ledger.md)). Its one write is its own decision, appended under `--record` ([ADR: the routing decision is a record](adr/2026-11-26-the-routing-decision-is-a-record.md)).
- The hooks are backstops per tool; `handoff.py validate` in the quality gate is the deterministic control on every tool ([ADR: pre-approved append via hook](adr/2026-05-08-the-handoff-ledger.md)).
- The board reads and never gates; a bad roster, a dirty log, or a missing overlay degrade the view and never block the pipeline ([ADR: deterministic mid-slice routing](adr/2026-07-02-deterministic-routing-engines.md)).
- The producer glue makes no network call and writes only to declared roots, both proven by AST scan ([ADR: network and write confinement gate](adr/2026-07-02-tiered-maintainer-workflow.md)).
- Appends are atomic in placement on a local POSIX filesystem; materialization refuses a filesystem that fails the shipped stress test ([ADR: lock-free ledger appends](adr/2026-05-08-the-handoff-ledger.md)).

## State Machine

The routing core is a state machine over the ledger, deterministic from file position alone. The generated [`route-rules.md`](../harness/core/.claude/skills/handoff-routing/route-rules.md) is the complete rule inventory; this table names the phases and the transitions between them. A row's event names the rule the decision carries.

| # | From | Event | To |
|---|---|---|---|
| 1 | (start) | Empty log: `no-active-slice` | escalated |
| 2 | Any, per requirement | A recorded halt with no answer: `halt-standing`; one answered while the state is unchanged: `halt-answered` | blocked until a `human-decision`; blocked until root's override |
| 2a | Any | Past a ceiling: `dispatch-budget`, `bounce-non-convergence`, `retriage-non-convergence`, `abort-repeat`, `consultation-non-convergence`; one dispatch decided a fourth time with no record between: `dispatch-silent` | blocked |
| 2b | Any | Unanswered human consultation under a present owner: `human-consultation`. Under an absent owner the requester resumes (`owner-absent`); a second request blocks (`owner-absent-repeat`) | blocked until the human responds, or the requester's phase |
| 3 | Any | A consultation request no response names and its author has not moved past: `consultation-dispatch` | Consultation |
| 4 | Consultation | Response recorded: `consultation-return` with resume | the requester's prior phase |
| 5 | Intake | Intake decision passes its gate: `intake-ready` | PRD gate |
| 6 | PRD gate | Entry passes schema and scope lock: `prd-approved` | Design gate |
| 7 | PRD gate | Gate failure: `prd-gate-failed` | PRD gate, bounced to the product expert |
| 8 | Design gate | Block passes with an implementable verdict: `design-approved` | Implement |
| 9 | Design gate | Gate failure: `design-gate-failed` | Design gate, bounced to the designer |
| 10 | Design gate | Conflicting verdict: `design-conflict`; refactor-first verdict: `refactor-first` | blocked; escalated |
| 11 | Implement | Silent dispatch-start below the cap: `truncation-continue` | Implement |
| 11a | PRD gate, Design gate | An expert's silent dispatch-start: `expert-stall-retry`; a second: `expert-stalled` | the same gate; blocked |
| 12 | Implement | Cap reached: `truncation-non-convergence`; failures at the cap: `build-non-convergence` | Design gate |
| 13 | Implement | Build failure below the cap: `build-retry` | Implement |
| 14 | Implement | Abort reasons: `abort-wrong-shape`, `abort-prd-mismatch`, `abort-design-mismatch`, `abort-prerequisite`, `abort-unknown` | PRD gate, PRD gate, Design gate, blocked, escalated |
| 15 | Implement | Build pass recorded | Review |
| 16 | Review | Engine plan is gray: `plan-gray`; planner silent once: `planner-stall-retry`; twice: `planner-stalled` | Review; Review; blocked |
| 17 | Review | Roster resolved, reviewers undispatched: `reviews-needed`; one silent start: `reviewer-stall-retry`; two: `reviewer-stalled` | Review; Review; blocked |
| 18 | Review | Feedback fails its gate: `review-record-invalid`; dissent without findings: `reviewer-empty-findings` | Review, bounced to that reviewer |
| 19 | Review | Dissent with owners: `process-findings` | Fix round at the most upstream owner: PRD gate, else Design gate, else Implement; Gates 1 and 2 carry it downstream |
| 20 | Review | Escalate finding, before any owner, reviewer retry or grading: `escalate-finding-halt`, `escalate-on-approved`; autofix-only round: `autofix-only-round` | blocked; blocked; escalated |
| 20a | Review | The build does not answer the latest entry, design block or failure | the row that record takes as the latest one |
| 21 | Review | A non-convergence ceiling: `review-non-convergence` with its cause | blocked |
| 22 | Review | Dissent outside the pass roster: `outstanding-dissent` | Review |
| 23 | Review | All approved, grading on: `grade`; grading off or already graded: `feature-complete`, or `next-slice` when the entry plans a later slice | Grade; terminal or PRD gate |
| 24 | Grade | Features without verdict: `grade-continue`, a fourth time `grader-stalled`; a grader record the review did not earn decides nothing; verdict: `feature-complete`, `next-slice`, or `refactor-resume` | Grade; terminal, PRD gate, or Design gate |
| 25 | Any | No substantive record, unknown state, or truncation of an author with no recovery row: `no-substantive-record`, `unroutable-state`, `truncation-undefined` | escalated |

Invariants the machine holds:

- Feedback older than its reviewer's latest dispatch-start is stale; one silent dispatch-start earns the single retry, a second blocks ([ADR: deterministic truncation detection](adr/2026-06-04-dispatch-lifecycle.md)).
- The round counts passes with substantive dissent; from the cap on the bar is critical-only, past it dissent blocks; truncation-only dissent never advances the round ([ADR: bounded review convergence](adr/2026-07-14-review-convergence.md)).
- The review cycle starts at the latest superseding design block whose pointer resolves, or at the entry opening a later slice; a forged pointer is ignored ([ADR: the review cycle survives mid-slice design records](adr/2026-07-18-design-truth-mid-slice.md)).
- An approved verdict carries no fix-routable finding ([ADR](adr/2026-07-14-review-convergence.md)).
- A changed non-goal needs a scope override quoting a human line; the request itself is never the override ([ADR: scope-lock](adr/2026-07-14-review-convergence.md)).
- A `routine`-rated initial and an all-autofix fix round run the routine implementer; one miss retires it for the slice; recovery paths run the base pin ([ADR: evidence-gated dynamic tiering](adr/2026-06-11-model-tiering.md)).
- A build pass is refused while a PRD-changing consultation has no design response ([ADR: design-sync gate](adr/2026-07-18-design-truth-mid-slice.md)).
- A recorded halt of a standing rule holds until a `human-decision` with outcome `continue` names its line; no agent record, later decision or override lifts it, and the append refuses an answer that names none ([ADR: a halt stands](adr/2026-11-26-a-halt-stands-until-a-human-answers.md)).
- A slice's first `route-decision` records the commits it starts from, before any `dispatch-start`. The review plan and the change set compare against them; a slice without a usable start reviews with the full roster.
- The append command refuses the engine's own records: a `route-decision`, a `grader-features`, and a `review-plan` authored `review-plan-engine`.
- Once a slice holds a `route-decision`, a `dispatch-start` whose author the latest one does not name is refused at append ([ADR: the routing decision is a record](adr/2026-11-26-the-routing-decision-is-a-record.md)).
- A review, a grading and a completion count only for a build newer than the latest entry, design block and failure; a grader record decides only an earned or an ordered grading ([ADR: current inputs](adr/2026-11-26-review-reads-current-inputs.md)).
- Fix owners run one at a time, the most upstream first; an escalate finding halts before any of them ([ADR: upstream first](adr/2026-11-26-fix-owners-run-upstream-first.md)).
- Every ceiling counts from the human's latest answer to it, so an answered ceiling lets the run go on ([ADR: a halt stands](adr/2026-11-26-a-halt-stands-until-a-human-answers.md)).
- Route totality over every record type is checker-enforced through `assert_never` ([ADR: typed Python core](adr/2026-07-06-the-python-core.md)).
