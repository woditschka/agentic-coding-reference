---
name: materialize
description: >-
  Install or upgrade a project's harness by completely replacing its
  harness-owned runtime with the current /harness. Front-end for the shared
  procedure (harness/materialize-procedure.md), bound to a clone of the
  reference or of its branch agent-team. Detects the stack from the build
  marker, scaffolds project-owned files via /init when they are missing, stops an install older than the
  upgrade window and offers a fresh one, asks once about the copy channel's
  suites, carries a project's own engine changes over, replaces the runtime,
  removes stale orphans, preserves project extensions (asking when unsure),
  folds a legacy CLAUDE.md into AGENTS.md, respects the declared channel,
  verifies the installed suites, and validates with the doctor. Load when the
  user invokes `/materialize <project-path>`.
metadata:
  version: "1.0"
  author: team
---

# Materialize

Bring a project's harness to the current `/harness` by **completely replacing its harness-owned runtime**. This is the "out" leg of the steady-state loop: *materialize out → evolve in the project → harvest back*. Runs from the top folder of the clone; `/harness` is the source.

The steps are the shared procedure's, [`harness/materialize-procedure.md`](../../../harness/materialize-procedure.md): read it first, then follow its ten steps with the bindings and the root's part of each step below. A plugin's `materialize` skill binds the same procedure to the plugin.

**Two clones carry this skill.** A clone of the reference holds everything this file names. A clone of the branch `agent-team` holds the installer, its sources and the `init` skill. There, a document under `docs/`, the samples, their installer and `/harvest` are found in the [main branch](https://github.com/woditschka/agentic-coding-reference). The installer on that branch serves the copy and the manifest channel. It refuses a marketplace project before it writes: relay its message and stop. "The root" below is the top folder of either clone. The branch's history starts with its first release. So where the history check of step 5 finds no commit there, ask the user. Step 3 finds an older release after `git fetch --tags`, which downloads the reference's history as well: say so before running it.

**Usage:** `/materialize <project-path>` (e.g., `/materialize ../widget`).

When invoked with **no argument**, print this block and stop:

```
/materialize <project-path> — install or upgrade a project's harness by
completely replacing its harness-owned runtime with the current /harness.

  <project-path>   path to the target project (required). The stack is
                   detected from the target's build marker — the init
                   skill's marker table; code home harness/registry.py.

What it does:
  • detects the stack from the build marker
  • scaffolds project-owned files via /init when missing (greenfield)
  • stops an install older than the upgrade window, and offers a fresh one
  • replaces the runtime, removes stale orphans, keeps project extensions
    (asks when unsure)
  • folds a legacy CLAUDE.md into AGENTS.md (one rename, content unchanged;
    two authored files stop the run for a merge)
  • refreshes the harness-managed chapters in AGENTS.md from the single
    source — found by heading, no prompt
  • runs the installed test suites once (a failure means the runtime is
    broken on this host), then runs the doctor

Options live in the target's scripts/layout.toml [harness] table; /init resolves
them on a new project, and /materialize respects them on an upgrade:
  • channel = "copy"        (runtime committed into the repo — the default)
             | "manifest"    (runtime materialized + gitignored, not committed)
             | "marketplace" (tool surfaces ship as a plugin; only the engine
                              sliver materializes project-side, gitignored)
    Resolved by /init (detected, not asked); /materialize never flips it.
    Marketplace is declaration-only — never inferred (its tree mirrors manifest).
  • tools = ["claude", ...]   surfaces installed: any of claude, copilot,
            opencode, vibe, codex — never added on upgrade. The skills sit
            in .agents/skills; with claude, .claude/skills is their copy
  • extensions = [paths]      project-owned skills/agents/scripts kept, never pruned
  • suites = "ignored"        copy channel: the installed test suites stay out of git
           | "committed"      tracked; for a project that changes the engines

Preview only: add --dry-run (or --show-plan) to print the plan — files to
create or overwrite, surfaces excluded, extras kept — and write nothing.

Examples:
  /materialize ../my-service      onboard or upgrade a project
```

## Root Bindings

| Binding in the procedure | At the root |
|---|---|
| `<project>` | `<target>`, the path in `$ARGUMENTS` |
| the installer | `harness/materialize.py <stack> <target>`; preview `--dry-run`; fresh install `--fresh` |
| the init skill | `/init <target>`, the skill beside this one |
| `<SRC>` | `harness/` |
| `<BRIEF-TEMPLATES>` | `harness/core/.claude/skills/doctor/templates/`, with `harness/stacks/<stack>/.claude/skills/doctor/templates/` for a realization fragment |
| the questions of step 3 | the tools line, the suites key, the project's own engine changes: § Step 3 at the root |
| the list of step 5 | the installer's `--- extras ---` block: § Step 5 at the root |
| the removal of step 6 | `record-extension`, then `rm` or a scoped `git rm` by channel: § Step 6 at the root |
| the doctor | `( cd <target> && python3 scripts/agent-team/doctor.py check )` |

No step of the procedure is skipped at the root.

## Step 1 at the root

**If no path is given, print the Usage block above verbatim and stop**: never guess a target or operate on the current directory. The marker table, with the ask-on-two-stacks and generic-fallback rows, lives in `/init`'s "Precondition" section; the code home is `detect_stack` in `harness/registry.py`. The ask-on-two-stacks rule is this skill's judgment layer: `detect_stack` itself resolves by order and never asks. Every stack binds its build in `scripts/stack.sh`.

## Step 2 at the root

`/init` scaffolds the committed files and asks which **tool surfaces** to install (claude unless the user asks for a project without it; copilot, opencode, vibe, codex optional). Of 15 recorded eval runs on v0.6.5, 13 cleared the bar on Mistral Vibe, on Mistral Large 4, and all 15 on Codex CLI, whose target is experimental. Their known gaps: [Mistral Vibe](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/cross-tool-strategy.md#mistral-vibe-known-gaps), [Codex CLI](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/cross-tool-strategy.md#codex-cli-known-gaps). The installer puts the skills into `.agents/skills/` for every tool set and rewrites `.claude/skills/` as their copy when the tools include `claude`. On a project whose skills sit in `.claude/skills/` alone, it first carries the project's own skills into `.agents/skills/` and prints each step on a `skills:` line. Relay those lines. It stops before writing when either folder is a symbolic link. No optional tool is pre-selected: on a project with no harness yet the question is asked and answered before anything is scaffolded, and the chosen set is passed explicitly. It also **resolves the channel** without prompting: detected from the project's git state, defaulting a greenfield target to **copy** (runtime committed). Both are written to the `[harness]` table.

## Step 3 at the root

`channel` (`copy`, `manifest`, or `marketplace`) governs orphan removal (step 6); marketplace behaves like manifest (runtime gitignored, not committed). `tools` is the surface set; on an upgrade `materialize.py` installs only these (or auto-detects the present surfaces when the key is absent) and **never adds a tool the project lacks**. To add or drop a tool, edit `[harness] tools` and re-run. An added Codex CLI or Mistral Vibe also needs its settings files in `.codex/` or `.vibe/`: the init skill writes the missing ones, so it runs before the install.

**A `[harness]` table without `tools` gets the list written, after a yes.** Show the line first:
```bash
harness/materialize.py record-tools <target> --show
```
It prints the line it would add: the surfaces present on disk, `claude` first. The list is detected from the agent directories present, so a `.github/agents/` another tool created reads as the Copilot surface. Show the line to the user, say how it was detected, and ask; the user corrects it by editing the line after the write, or by answering no and adding the right one by hand. On a yes, run the same command without `--show`. The line lands inside the `[harness]` table; comments, order and every other line stay as the project wrote them. On a no, continue: the install and the doctor both fall back to the surfaces on disk. A declared list is never rewritten, and a layout with no `[harness]` table is step 2's.

**A copy-channel `[harness]` table without `suites` gets the key written, after one question.** Every install lays the harness test suites down and runs them; the key says whether the project commits them. Ask once:
- `ignored` (the default): the suites stay on the installing machine and out of git. A fresh clone holds none, and the next `/materialize` lays them down again.
- `committed`: the suites are tracked. It is the choice of a project that changes the engines and keeps them as its own.

On an answer, run `harness/materialize.py record-suites <target> <ignored|committed>`; `--show` prints the line first. A project that holds committed suites and answers `ignored` has them removed from git's index under the same yes, after the install of step 4 has written the ignore lines:
```bash
git -C <target> rm -r -q --cached --ignore-unmatch -- scripts/agent-team/tests '.claude/hooks/test_*.py' '.vibe/hooks/test_*.py' '.codex/hooks/test_*.py'
```
The files stay on disk, and the removal is committed with the upgrade. On no answer, continue: the install prints `suites: undeclared` and changes nothing about them. A declared key is never rewritten, and the manifest and marketplace channels are not asked.

**Under `suites = "committed"`, read the project's own engine changes before they are replaced.** The declaration says the project changes the engines and keeps them as its own, and step 4 overwrites them:
```bash
harness/own_changes.py <stack> <target> --into <new-scratch-dir>
```
It names the release the project was installed from, by the date in its rules file, and lists each engine and hook file that differs from that release. The installed form of each changed file lands under the scratch directory. For each listed file, show the user `diff -u <scratch-dir>/<path> <target>/<path>`: that diff is the project's change. Keep the diffs for the step after the install. A `missing` file is one the project deleted; name it and ask whether it stays deleted. The report's `note:` line applies to a project installed from a commit between two releases: the list then also holds what the harness changed up to that commit. Say so, and let the user name the changes that are the project's.

When the command exits 1, it says why: no release date in the rules file, or no tag of that date in this clone (`git fetch --tags`). Tell the user that the project's changes could not be read, and ask before step 4 overwrites the engines. Under `ignored`, or with no file listed, skip this and the carry-over.

## Step 4 at the root

`harness/materialize.py <stack> <target> --dry-run` prints the plan (files to create or overwrite, surfaces excluded, extras kept, the rules-file migration, the managed-chapter refresh) and writes nothing. On a gitignored-runtime channel it is the only preview of the overwrite, since no `git diff` exists. The preview stops outside the upgrade window as the install does. Then run the install:
```bash
harness/materialize.py <stack> <target>
```
It copies `core ∪ stacks/<stack>` for the resolved tools (overwriting harness-owned files is the "replace") and prints `tools=…`.

The rules-file fold is `harness/rules-file/migrate-rules-file.py`. For a product workspace the script renames in the umbrella only: propose the rename in each member a `rules file:` line names.

Beside the two refreshes the procedure names, the script runs two more, each reporting its own line:
- **`.vibe/config.toml`, `.vibe/hooks.toml` and the `[gate] command` in `scripts/layout.toml`**: a harness script named at its former path is rewritten to `scripts/agent-team/`, once the script is installed there. Every other project file keeps what it says: `AGENTS.md`, the briefs, and the comments in `scripts/`. List a former path there with `git grep -nE 'scripts/(handoff|grading|changeset|doctor|backlog|accounting)\.py|scripts/(gate\.sh|layout-defaults\.toml)'` and propose each fix. A hit in an installed file is the harness's, and a `scripts/gate.sh` on Go or Java is the project's own. Nothing else in a file changes.
- **`.claude/settings.json`**: the agent-teams `env` flag, the `permissions.ask` rule on `scripts/agent-team/`, and one hook entry per delivered hook, under the event the template registers it on.

The first of the two is the one rewrite beyond an additive refresh: it changes a former path and nothing else. The script also restamps the declared `spec_version` in `scripts/layout.toml` to the installed manifest's value, which the doctor checks.

The verification runs the test suites the install just copied and prints `verified: N vendored suite(s) pass on this host`. A failure prints its cause plus the error tail and exits 1: `verify: scripts/agent-team/tests suite run FAILED` for the engine suites, `verify: <suite> FAILED` per hook suite. The suite list is the install's own file set, so a project-authored `test_*.py` is never run as a suite. (`--no-verify` skips the run; it exists for harness-internal callers only.)

**Carry the project's own engine changes over.** When step 3 listed changed files, the install has replaced them with the new release's. For each kept diff, in turn:
1. Read the new file and say whether the change still applies: as it was, adapted to code that moved, or no longer needed because the release now does it.
2. Show the edit proposed for the new file and ask. Apply it only after a yes. A no leaves the release's file.
3. A change that touches a test goes the same way: the project's suites are its own under `committed`.

Then run the suites over the result, since the install's verification ran before the changes returned:
```bash
(cd <target>/scripts/agent-team && python3 -B -m unittest discover -s tests -t .)
```
A failure is reported with the change that caused it, and the user decides: adapt the change, or drop it. Never re-run `materialize.py` to verify: it would replace the files again. A change that is not specific to the project is a candidate for `/harvest`; say so once.

## Step 5 at the root

The install prints an **extras** block: files under the harness-owned runtime directories, the engine directory `scripts/agent-team/` among them, that this install did **not** produce. Each path prints on its own line between `--- extras: N … ---` and `--- end extras ---`; a path the retired-paths manifest covers carries the `[retired — harness/retired-paths.txt]` annotation. The script never deletes an extra.

One install is the exception to "a file beside the engine directory is the project's". The install that creates the engine directory lists each file beside it that the manifest names, an engine the older install left at its former place. Remove those on that run: every later run takes a file of that name for the project's own and does not list it.

The runtime at the root holds skills and agents, so two rules take the place the procedure keeps for a channel's own, in this order, and a history check serves the rule after them:
- **A declared extra reviewer body** (an agent whose name is in `[harness] extra_reviewers`) → **keep, and record it** (step 6). The additive roster lets a project add `*-reviewer` agents beside the floor; their bodies live in the harness-owned agent directories but are the project's own. This rule mirrors the doctor's `reviewer-roster` check, so the two agree.
- **Stray file inside a harness-owned skill** (a file in a skill directory the current harness still owns, that this install did not produce) → **orphan → remove**. This applies to skill directories only: one skill is a single multi-file unit, so an unproduced file inside it is debris. An agent file is its own single-file unit, never a "stray file".
- **The history check** for a unit the manifest predates: for a skill, `git -C <harness-root> log --oneline -- '*/.claude/skills/<name>/*' 'harness/*/<name>/*'`; for an agent, `git -C <harness-root> log --oneline -- '*/agents/<name>.md' '*/agents/<name>.agent.md'`. Commits returned mean the name *was* a harness unit. A whole skill directory or a single agent whose name appears nowhere in the manifest or the history is the project's extension; an extra `*-reviewer` is exactly this case.

The manifest records every path the harness produced inside the upgrade window and no longer does. `release-version.sh` appends each cycle's retirements by set arithmetic, and the battery's retired-paths step gates the coverage, so a listed path needs no history check and no judgment. The current harness unit set is `harness/core ∪ harness/stacks/<stack>`; the *former* set is that plus the manifest, plus what harness history shows was renamed or removed before the manifest existed. A name in the former-but-not-current set is an orphan, not an extension.

## Step 6 at the root

- **Record new extensions.** For each kept unit not yet listed, run `python3 <harness-root>/harness/materialize.py record-extension <target> <runtime-path>`. The script adds the path to `[harness] extensions` in `scripts/layout.toml` and, on a gitignored-runtime channel, appends the correctly-formed `.gitignore` re-include (the directory-vs-file slash rule lives in the script). Idempotent. This makes the keep durable: the doctor excludes declared extensions from the untracked check, and the next materialize keeps them without re-asking.
- **Remove orphans**, channel-aware:
  - **manifest** (runtime gitignored): remove confirmed orphans directly (`rm`). They are recoverable by re-materialize.
  - **copy** (runtime committed): the orphan files are tracked. Remove them from the working tree *and* the index with a scoped `git rm` (the orphan paths only, never the whole runtime):
    ```bash
    git -C <target> rm -r --ignore-unmatch <orphan paths>
    ```
    This stages the deletion for the project's next commit.

## Steps 7 to 9 at the root

The handbook denylist of step 7 names `agentic-harness.md`, `specialist-agent-workflow.md`, `cross-tool-strategy.md`, `adoption-guide.md`, `glossary.md`, `tdd-principles.md`, `ddd-principles.md`, `documentation-standards.md` and `harness-project-api.md`. An installed runtime document is found by name under `.agents/skills/`, excluding `.agents/skills/doctor/templates/`. Example: `docs/intellij-mcp-integration.md` against the `intellij-idea` skill's copy.

In step 8, the hook entries of `.claude/settings.json` that are harness-owned are those, under any event, whose command is a hook script under `.claude/hooks/` this install delivered; a legacy `*.sh` matcher is residue to propose for removal. The doctor's `hook-registration` check still flags any hook left unregistered. The testing template's boundary paragraph under Test Pyramid is the recorded case of a paragraph gained inside an existing section. If a returning proposal ever proves irritating, a `declined_reconciliations` skip-list in `[harness]` is the pre-authorized next step (ADR [generalized-template-reconciliation](https://github.com/woditschka/agentic-coding-reference/blob/main/docs/adr/2026-06-12-docs-as-harness-project-api.md)), deferred until the friction is real.

Step 9 is also the forward edge of `/harvest`. Harvest pulls a generic improvement up from one project into the source. The managed chapters push it back down to every project once the headings are in place; steps 8 and 9 propose the rest.

## Step 10 at the root

The `audit-docs` skill sits in the project, not in this clone. Read it at `<target>/.claude/skills/audit-docs/SKILL.md` or `<target>/.agents/skills/audit-docs/SKILL.md` and follow it for the project, or ask the user to run it there.

The summary's **installed** line carries the surface set from the `tools=…` line, the count of runtime files, and the `verified: N vendored suite(s)` line.

A `hook-registration` failure should not appear after an install: step 4's settings refresh registers every delivered hook. When it does, the refresh was skipped, by an unparseable `settings.json` or a missing `python3`. Fix that and run the installer again; this is not an `/audit-docs` case.

A **channel-invariant** doctor failure on manifest or marketplace (a runtime path tracked by git) usually means the path joined `RUNTIME_PATHS` after the project last upgraded, so an older gitignore never covered it. Run `git rm --cached <path>`: the file stays on disk, and the gitignore refresh keeps it untracked from then on.

## What materialize does NOT do

The procedure's own list holds here. The root adds:

- **Add a tool surface on upgrade.** It installs only the project's declared (or already-present) tools; opting into a new tool is an explicit `[harness] tools` edit, then a re-run.
- **Pre-select an optional tool.** A project with no harness yet answers the tool question before scaffolding, and a bare target gets `claude` alone.
- **Rewrite a declared `tools` list, or write a missing one unasked.** `record-tools` adds the line only to a `[harness]` table that lacks it, and only after the user's yes. The line names the surfaces already on disk.
- **Rewrite a declared `suites` key, or untrack a suite unasked.** `record-suites` adds the key only where it is missing. The index removal runs only when the user answered `ignored`.
- **Re-apply a project's engine change unasked.** Each change returns to the new engines only after its own yes, and the suites run over the result.
- **Switch the channel.** Switching copy↔manifest is a manual, documented step (see `/init`'s "Channel: detect, never prompt"). On the copy channel it stages orphan deletions with a scoped `git rm`, leaving the commit to the user; it never untracks the whole runtime.

## Relationship to other skills

- **`/init`** scaffolds the project-owned committed files; materialize calls it when they are missing. Init out, materialize out, **`/harvest`** back. A greenfield target is just `/materialize` on an unscaffolded project (step 2 runs `/init`, step 4 installs).
- **`/derive-briefs`** is the brownfield follow-up, run inside the target once the runtime is installed. It drafts the unwritten briefs from the project's own source, marking every statement derived, confirmed, or not recoverable. Materialize never writes brief content itself.
- **`harness/materialize-samples.sh`** is the dumb multi-target installer (detect stack → `materialize.py`); it has no extras classification. Use it for a fast re-install of the monorepo samples; use `/materialize` for the smart, complete-replacement experience on a real project.
