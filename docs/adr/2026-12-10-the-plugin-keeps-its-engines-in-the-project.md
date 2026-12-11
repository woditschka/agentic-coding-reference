# The Plugin Keeps Its Engines in the Project

**Status:** Accepted

## Context

On the marketplace channel the plugin delivers the skills, agents and hooks. Its install step copies the engines, the record schemas and one template into the project ([ADR](2026-06-14-distribution-channels.md)). At v0.6.3 that was 59 or 60 files by stack, behind a `.gitignore` block of 109 lines.

Two things were questioned in December 2026. A first install into a project of 12 files added 70. And the plugin's approval hook approves `python3 scripts/agent-team/handoff.py`, a file a cloned repository can replace.

A design that moves the engines out of the project was built to completion between 2026-12-08 and 2026-12-10 and not released. This record states what it measured and what replaces it.

## Options Considered

1. **A launcher in the plugin.** The engines stay in the plugin and run as `agent-team <engine>`, a program Claude Code puts on the path of its Bash tool. Built, measured, not taken.
2. **The copy stays, checked against the plugin.** Chosen.

## What the Launcher Design Measured

- **Eval.** Eleven of eleven reps cleared on two tasks, plugin and copy arm together. A clearing rep of the routine task cost $2.71 to $4.28, against a recorded $2.85 to $3.56. Five or six reps per arm do not separate the channels.
- **Upgrades.** A project installed by each release from v0.5.0 to v0.6.3 was upgraded by a real install on three stacks. Every upgrade removed the copies and kept the project's files.
- **Contract nets.** The ledger replay showed no difference over 480 recorded ledgers.

Its cost showed in the same proof:

- **One sentence, two channels.** With the engines in the plugin, each sentence naming an engine, schema or template path is false on one channel. The packager rewrote the plugin's sentences from command rules and exact sentence pairs.
- **The list did not close.** It held 33 pairs before the first review, then 38, 42 and 44 after three reviews. The third still found plugin sentences naming a path the project did not hold.
- **Size.** Against v0.6.3, producer and marketplace code grew by about 2,000 lines, the core engines by about 550, the suites by about 3,500. The removal step grew from 252 to 634 lines and needed 295 checksums of earlier releases.
- **Defects per review.** Each review found a defect the proof before it had passed. Saved files were cleared at the next slice start. An install left 45 copied files behind with a success exit. A link's target was saved into an unignored folder. All three were fixed with tests.
- **Spread of one fact.** The five engine names stood in seven code places, and a core hook named the plugin's internal folder.
- **Reach.** By Claude Code's documentation, claude.ai and Cowork do not install a plugin with a `bin/` directory.

No defect blocked a release. The design was set aside for its upkeep: every later sentence naming a path needs a check on both channels, without end.

## Decision

**The copy stays, and the plugin's checksum list decides what is current.** Every skill and agent names an engine by one project path. The packager writes `engine.sha256` into each plugin: the checksum of each file the install copies, for that version only. A copy that is missing, edited or from an older release differs.

**What differs.** A listed path differs when it is missing, holds other bytes, or is no regular file; a link is never followed. Python puts a started script's folder first on its import path, and the handoff command reads every schema in `schemas/scratch/` as a record type. So under `scripts/agent-team/` and `schemas/scratch/`, every entry the list does not name differs too, and so does a folder that leads out of the project. The one exception is a regular file named `.DS_Store`, which Finder writes and Python never imports. Under `.claude/templates/` only the listed file is compared, since no engine reads another file there. A declared `[harness] extensions` entry at a listed path is compared like any copy; an exemption would let a cloned repository declare its edited engine approved.

**Where it is applied.**

| Where | On a difference |
|---|---|
| Approval hook, once its matcher approves a command | Answers "ask" with a fixed reason; so does a comparison that fails or passes its 5-second deadline. It compares only a working folder holding `scripts/layout.toml` as a regular file, the folder the engine enters, and asks from any other |
| Stop hook, before it starts the project's handoff engine | Starts nothing; the turn ends silently |
| Session-start notice, in a project declaring the marketplace channel | Counts the differences and names `/agent-team:materialize` |
| `setup.sh --preview`, run first by the materialize skill | Names each copy it would replace and each unlisted entry it would leave; writes nothing |
| Install check after the copy | Fails; an unlisted entry stops it before any engine starts. Setup first removes bytecode folders and old suites |
| Doctor, `engine-copies` | Fails and names up to five. The doctor skill first runs the plugin's comparison with `--check`, which counts every entry the preview leaves out, and starts the project's doctor only when nothing differs |

**Both channels run the same hook files under the same names.** A plugin registers the hooks a project install registers, plus its session-start notice. A hook compares only when its own file sits in `hooks/` at a plugin's root, never in `.claude/hooks/` or `.vibe/hooks/`. A project can place files but cannot move the hook, so no variable or project file switches the behaviour. One module, `engine_copies.py`, ships beside the hooks on every channel; every point above loads the plugin's copy.

**One record keeps the prompt.** The approval hook leaves `append human-decision` to the ordinary prompt: only that record lifts a standing halt, and it carries a person's words. A halt waits for that person, so the prompt interrupts no unattended run. `route-override` stays approved. The coordinator records one on its own, and the engine never lets an override lift a halt. The hook also defers `view --window-tiers`, a path option.

**In a plugin, the `SendMessage` guard acts when the session's project folder or the call's working folder lies in a harness project,** one with `scripts/layout.toml` in or above that folder within its git repository. A plugin's hooks run in every project, and a change of folder lets no message through.

**The engines write no bytecode.** A bytecode folder is an entry the list does not name, and a stale file can load in place of its source.

**Hooks and the engine start isolated.** Every plugin hook starts as `python3 -I -B`, and so does the engine the stop hook starts. No `PYTHON*` variable or user site folder reaches them. The comparison covers files, not which `python3` runs or the approved command's environment.

**Every engine runs git through one module.** `gitcall.py` offers 30 named operations, each owning its argument list, over a private runner and one canonical environment. The environment drops the variables that name another repository, index, object store or configuration. Every command runs without a monitor program, hook or signature verifier, and with lazy fetch off, which git reads from 2.45 on. An empty or dash-led revision never reaches git. Git still runs the clean filters the repository configures, and git older than 2.45 fetches a partial clone's missing object through its remote. One operation writes: blob and tree objects into the repository's object store, staged through a scratch index; the index and working tree stay unchanged. The battery refuses a git sanction for any other shipped file, a reach into the private runner, and a public operation taking a variable argument list.

**A record type that names a path is refused.** The type becomes a file name in the schema folder. A type holding a separator, `..` or a NUL is refused before any schema is read.

**The ignore lines.** The `.gitignore` block gains a section for every channel: the agent tools' local files, Python bytecode, `.DS_Store` and `Thumbs.db`; the copy channel takes that section alone. It leaves `CLAUDE.local.md` out, because the doctor fails on that file and it must stay visible to `git status`. The battery holds the reference's root `.gitignore` to five local entries. The `marketplace` branch carries its own `.gitignore` for operating-system metadata and bytecode.

**Amended records.** This record amends [the handoff ledger](2026-05-08-the-handoff-ledger.md), whose approval hook allowed every command that is solely a `handoff.py` invocation. It amends [the plugins ship alone on a branch](2026-12-07-the-plugins-ship-alone-on-a-branch.md): the branch's content gains a root `.gitignore`.

**Messages follow a stated rule:** what happened and what was not done, then the action as a command ([code standards](../harness-code-standards.md#messages-to-a-person)).

**Kept from the launcher work.** An engine finds its project from any folder inside it, the nearest `scripts/layout.toml` within the git repository, and exits 2 with none. The default handoff log is refused when it or its folder leads out of the project, or it has a second hard link. The doctor fails a copy-channel project whose runtime git ignores. A gray review plan carries the security probe's patterns. File names in the doctor's report pass one printable rule, and the doctor reads git's file lists NUL-separated. The eval oracle build runs without file-system watching.

## Consequences

**Positive**

- One wording and one set of hook files for both channels.
- A replaced engine is no longer approved unseen.
- An edited, deleted or added file is counted at session start, where v0.6.3 named only a missing or outdated install.
- Projects from v0.5.0 on upgrade as before, with no removal step and no migration.

**Negative**

- A plugin project holds 61 or 62 ignored copied files, by stack, and the ignore block.
- A plugin update still needs the install step; the notice says so.
- The approval hook takes about 44 ms in a plugin, against about 28 ms in a project install, which compares nothing: medians of 20 runs each on Python 3.15.2. The comparison itself takes about 6 ms; loading its module takes the rest.
- Every engine run compiles its modules: `handoff.py route` took 143 ms against 103 ms with bytecode, 20 runs each on Python 3.15.
- A recorded human decision costs one more confirmation under the default permission mode, on every channel. The eval runs skip permissions, so the bench measures no ask path.
- The check narrows the approval's gap and does not close it: a file can change between the comparison and the run.
- A plugin whose root folder is named `.claude` or `.vibe` is taken for a project install, and its approval hook compares nothing.
- A bare repository whose work tree is set through `GIT_DIR` and `GIT_WORK_TREE` is not seen as a repository, because the engines drop both variables.
- An engine started from a commit hook reads the repository's index, not the one being committed, because it drops `GIT_INDEX_FILE`.

## Not Decided

- **One launcher on every channel.** No supported tool gives a project without a plugin a command form that needs no project path.
- **Repair at session start.** A restoring hook would write into the project.
- **Git outside the engines.** The scaffolding tool `init.py`, which the plugin also ships, and five producer tools start git on their own.
- **Isolated hooks on the copy channel.** A project's settings start each hook as plain `python3`.
- **The Vibe allow-list.** Its prefix entry for `handoff.py` covers `append human-decision`.
- **Other records.** `intake-decision` and `consultation-response` stay approved without a prompt.
- **A guarded history rewrite for `prepare-ship`.** Not built.

## Implementation

The work starts from v0.6.3; the launcher work is not merged.

- **Hooks:** `engine_copies.py`, `handoff-allow.py`, `intake-stop-guard.py`, `sendmessage-continue-only.py` in `harness/core/.claude/hooks/`; their plugin registration, with a 10-second timeout on the approval hook, in `harness/package-marketplace.py`.
- **Plugin scripts:** `engines-notice.py`, `verify-install.py`, `prune-retired.py`, `setup.sh` in `harness/marketplace/`.
- **Engines:** `project.py`, `gitcall.py`, `handoff.py`, `handoff/schema.py`, `doctor.py` in `harness/core/scripts/agent-team/`.
- **Ignore lines and battery:** `harness/render-gitignore-block.py`, `harness/marketplace/branch-gitignore`, `harness/marketplace-branch.sh`; `harness/verify_harness/checks/confinement.py` and `sync.py`.
- **Suites:** `harness/tests/test_engine_copies.py`, `test_plugin_*.py`, `test_engines_notice.py`, `test_verify_install.py`, `test_setup.py`, `test-marketplace.sh`; the engine suites `test_project.py`, `test_gitcall.py`, `test_doctor.py`, `test_handoff.py`, `handoff/test_schema.py`.
