---
name: materialize
description: >-
  Install or upgrade a project's harness by completely replacing its
  harness-owned runtime with the current /harness. Auto-detects the stack (Go,
  Java Spring Boot, or the generic fallback) from the build marker, scaffolds project-owned files via
  /init when they are missing, replaces the runtime, removes stale orphans,
  preserves genuine project extensions (asking when unsure), folds a legacy
  CLAUDE.md into AGENTS.md, respects the
  project's declared distribution channel, verifies the installed suites, and
  validates with the doctor. Load
  when the user invokes `/materialize <project-path>`.
compatibility: claude-code
metadata:
  version: "1.0"
  author: team
---

# Materialize

Bring a project's harness to the current `/harness` by **completely replacing its harness-owned runtime**. This is the "out" leg of the steady-state loop — *materialize out → evolve in the project → harvest back*. Runs from the monorepo root; `/harness` is the source (in future, the installed plugin — same flow, different source).

**Usage:** `/materialize <project-path>` (e.g., `/materialize ../widget`, or `samples/go` for a sample).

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
  • tools = ["claude", ...]   surfaces installed; claude always on, copilot,
            opencode, vibe optional — never added on upgrade
  • extensions = [paths]      project-owned skills/agents/scripts kept, never pruned
  • suites = "ignored"        copy channel: the installed test suites stay out of git
           | "committed"      tracked; for a project that changes the engines

Preview only: add --dry-run (or --show-plan) to print the plan — files to
create or overwrite, surfaces excluded, extras kept — and write nothing.

Examples:
  /materialize ../my-service      onboard or upgrade a project
  /materialize samples/go         re-materialize a sample (idempotent)
```

Complete replacement makes three moves. It installs the current harness runtime. It **removes** orphans — files an older harness installed that the current one no longer produces. It **keeps** extensions — files the project added that the harness never owned. The runtime is the only thing replaced. Beyond the runtime, harness-owned content *inside* project-owned files is kept current in two layers — the deterministic step-4 refresh and the advisory diff-check of steps 8–9. § Project-owned files and version drift holds that contract; this section is a pointer, not a second statement of it.

## Precondition: detect the stack

The stack is detected from the target's build marker — the same detection `/init` and `materialize-samples.sh` use. The marker table (including the ask-on-multiple-markers and generic-fallback rows) lives in `/init`'s "Precondition" section; the code home is `detect_stack` in `harness/registry.py`. The ask-on-multiple rule is this skill's judgment layer — `detect_stack` itself resolves by order and never asks. No recognized marker is not an error: `generic`, the technology-free stack, binds its build in `scripts/stack.sh`.

## Process

1. **Read the target** from `$ARGUMENTS`. **If no path is given, print the Usage block above verbatim and stop** — never guess a target or operate on the current directory. Otherwise verify the path exists and detect the stack (table above).

2. **Scaffold if needed.** Three states mean the project-owned files are missing or predate the `[harness]` table. The target has neither `AGENTS.md` nor a legacy `CLAUDE.md`. Its `scripts/layout.toml` is absent or has no `[harness]` table. It has no `scripts/backlog.sh`. Run **`/init <target>`** first. `/init` scaffolds the committed files and asks which **tool surfaces** to install (claude always on; copilot, opencode, vibe optional). One slice has run end to end on Mistral Vibe, and one eval task passed in three of three local runs; its known gaps are in `docs/cross-tool-strategy.md` § Mistral Vibe Known Gaps. No optional tool is pre-selected: on a project with no harness yet the question is asked and answered before anything is scaffolded, and the chosen set is passed explicitly. It also **resolves the channel** without prompting — detected from the project's git state, defaulting a greenfield target to **copy** (runtime committed). Both are written to the `[harness]` table. A fully set-up project skips this step. A target that still carries `CLAUDE.md` gets no second rules file from `/init`; step 4 renames the one it has.

3. **Read the channel and tools** from `scripts/layout.toml` `[harness]`. `channel` (`copy`, `manifest`, or `marketplace`) governs orphan removal (step 6); marketplace behaves like manifest (runtime gitignored, not committed). `tools` is the surface set; on an upgrade `materialize.py` installs only these (or auto-detects the present surfaces when the key is absent) and **never adds a tool the project lacks**. To add or drop a tool, edit `[harness] tools` and re-run.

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
   git -C <target> rm -r -q --cached --ignore-unmatch -- scripts/agent-team/tests '.claude/hooks/test_*.py' '.vibe/hooks/test_*.py'
   ```
   The files stay on disk, and the removal is committed with the upgrade. On no answer, continue: the install prints `suites: undeclared` and changes nothing about them. A declared key is never rewritten, and the manifest and marketplace channels are not asked.

   **Under `suites = "committed"`, read the project's own engine changes before they are replaced.** The declaration says the project changes the engines and keeps them as its own, and step 4 overwrites them:
   ```bash
   harness/own_changes.py <stack> <target> --into <new-scratch-dir>
   ```
   It names the release the project was installed from, by the date in its rules file, and lists each engine and hook file that differs from that release. The installed form of each changed file lands under the scratch directory. For each listed file, show the user `diff -u <scratch-dir>/<path> <target>/<path>`: that diff is the project's change. Keep the diffs for the step after the install. A `missing` file is one the project deleted; name it and ask whether it stays deleted.

   When the command exits 1, it says why: no release date in the rules file, or no tag of that date in this reference (`git fetch --tags`). Tell the user that the project's changes could not be read, and ask before step 4 overwrites the engines. Under `ignored`, or with no file listed, skip this and the carry-over.

4. **Replace the runtime.** Preview first when the overwrite matters: `harness/materialize.py <stack> <target> --dry-run` prints the plan — files to create or overwrite, surfaces excluded, extras kept, the rules-file migration, the managed-chapter refresh — and writes nothing. On a gitignored-runtime channel it is the only preview of the overwrite, since no `git diff` exists. Then run the install:
   ```bash
   harness/materialize.py <stack> <target>
   ```
   It copies `core ∪ stacks/<stack>` for the resolved tools (overwriting harness-owned files = the "replace") and prints `tools=…`. It then prints an **extras** block: files under the harness-owned runtime directories, the engine directory `scripts/agent-team/` among them, that this install did **not** produce. A file beside the engine directory is the project's and is never listed. One install is the exception: the one that creates the engine directory lists each file there that the retired-paths manifest names, an engine the older install left at its former place. Remove those on that run: every later run takes a file of that name for the project's own and does not list it. Each path prints on its own line between `--- extras: N … ---` and `--- end extras ---`; a path the cumulative retired-paths manifest (`harness/retired-paths.txt`) covers carries the `[retired — harness/retired-paths.txt]` annotation. The script never deletes an extra; classification is yours.

   **An install older than the upgrade window stops first.** A release upgrades a project from its own minor line or the line before; `harness/UPGRADE-FLOOR` names the oldest release and its date. The script compares it with the release date in the first line of the target's rules file. An older date exits 3 before the first write and prints both dates; so does a rules file with no date beside an installed runtime. The preview stops the same way. On that exit:
   - Show the user the message. Say that a fresh install replaces the runtime and runs none of the cleanup written for the releases in between.
   - Ask once whether to install fresh. After a yes, run `harness/materialize.py <stack> <target> --fresh`.
   - The retired-paths manifest covers the window alone, so most leftovers of an older install arrive unannotated in the extras block. Step 5's history fallback classifies them: read each one, say whether it looks like a file an older harness produced, and propose its removal. Nothing is removed without a yes.
   - Steps 8 and 9 compare each brief and `AGENTS.md` with the current templates; on a fresh install expect more findings there, and the doctor in step 10 reports what the project-owned files lack.

   Before the refreshes the script runs the **rules-file migration** (`harness/rules-file/migrate-rules-file.py`) and prints one `rules file:` line per change. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in place of `AGENTS.md` whenever one exists, so exactly one authored rules file may remain:
   - **A legacy `CLAUDE.md` or `.claude/CLAUDE.md` and no `AGENTS.md`** — renamed to `AGENTS.md` in one step, content byte-identical. Stage both paths so git records a rename. A file moved up from `.claude/` has its relative imports re-based; read them and propose the fix.
   - **A symlink between the two names** — removed; the authored file becomes `AGENTS.md`. A symlink to any other file, a broken one, and a `.claude` directory symlinked out of the project are refused. A `.claude/CLAUDE.md` holding only an import is refused too: delete it.
   - **A root `CLAUDE.md` that imports `AGENTS.md`** — kept. A file holding only the line `@AGENTS.md` is the sanctioned stub for a session that cannot load `AGENTS.md`. One with more content after the import is reported: Copilot CLI reads both files, so propose moving that content into `AGENTS.md`.
   - **Two authored files** — the script exits 1 before any install. Show the user both files, propose the merge into `AGENTS.md`, apply it on approval, delete `CLAUDE.md`, and re-run.
   - **A `CLAUDE.local.md`** — reported and left. It is personal and untracked; tell the user it displaces `AGENTS.md` and that its content belongs in `AGENTS.md` or `~/.claude/CLAUDE.md`.

   For a product workspace, the `rules file:` lines name each declared member that still carries `CLAUDE.md`; the script renames in the umbrella only. Propose the rename in each named member. A `rules file:` line also names a `CLAUDE.md` above the project: propose the root import stub.

   After a rename, the `rules file:` lines name the title and each `docs/` line that still carries the old name. List any other with `git grep -n 'CLAUDE\.md'`, outside the runtime, and propose each fix; never rewrite them silently.

   The script also runs **four deterministic, marker-free refreshes** of harness-owned content inside project-owned files, each reporting its own line (watch `materialize.py`'s output):
   - **`AGENTS.md` managed chapters** — the doctrine chapters from `harness/rules-file/managed-chapters.md`, each found by heading and rewritten in place; every other chapter untouched. An `absent` heading is left for step 9 to convert once.
   - **`.gitignore`** — the runtime paths from `harness/init/core/gitignore-runtime.txt`, channel-aware.
   - **`.vibe/config.toml`, `.vibe/hooks.toml` and the `[gate] command` in `scripts/layout.toml`** — a harness script named at its former path is rewritten to `scripts/agent-team/`, once the script is installed there. The project's `AGENTS.md` and briefs are prose: list a former path there with `git grep -nE 'scripts/(handoff|grading|changeset|doctor|backlog|accounting)\.py|scripts/gate\.sh'` and propose each fix. Nothing else in a file changes.
   - **`.claude/settings.json`** — the agent-teams `env` flag, the `permissions.ask` rule on `scripts/agent-team/`, and one hook entry per delivered hook, under the event the template registers it on.

   The install ends with **verification**: it runs the test suites it just copied and prints `verified: N vendored suite(s) pass on this host`. A failure prints its cause plus the error tail and exits 1 — `verify: scripts/agent-team/tests suite run FAILED` for the engine suites, `verify: <suite> FAILED` per hook suite. The installed runtime is broken on this host (broken copy, python incompatibility). Re-run the materialize; a persistent failure is a harness defect to report upstream, never the project's brief debt. The suite list is the install's own file set, so a project-authored `test_*.py` is never run as a suite. (`--no-verify` skips the run; it exists for harness-internal callers only.)

   The first three refreshes are **ensure-present and additive**; the fourth rewrites a former path and nothing else. Harness-owned lines and keys are matched against the shipped template — no markers, no baseline. A project's own ignores, keys, hooks, and chapters are never rewritten, and nothing is removed. Removals and deeper divergence are what step 8's diff-check exists to catch — the residual an additive pass cannot safely decide.

   **Carry the project's own engine changes over.** When step 3 listed changed files, the install has replaced them with the new release's. For each kept diff, in turn:
   1. Read the new file and say whether the change still applies: as it was, adapted to code that moved, or no longer needed because the release now does it.
   2. Show the edit proposed for the new file and ask. Apply it only after a yes. A no leaves the release's file.
   3. A change that touches a test goes the same way: the project's suites are its own under `committed`.

   Then run the suites over the result, since the install's verification ran before the changes returned:
   ```bash
   (cd <target>/scripts/agent-team && python3 -B -m unittest discover -s tests -t .)
   ```
   A failure is reported with the change that caused it, and the user decides: adapt the change, or drop it. Never re-run `materialize.py` to verify: it would replace the files again. A change that is not specific to the project is a candidate for `/harvest`; say so once.

5. **Classify each extra.** Check the declared extensions first, then the retired-paths manifest; harness *history* is the fallback for whatever the manifest predates:
   - **Already a declared extension** (the path is under a `[harness] extensions` entry) → **keep**, no further checks. These are the project's own, recorded.
   - **A declared extra reviewer body** (an agent whose name is in `[harness] extra_reviewers`) → **keep, and record it** (step 6). The additive roster lets a project add `*-reviewer` agents beside the floor; their bodies live in the harness-owned agent directories but are the project's own. This rule mirrors the doctor's `reviewer-roster` check, so the two agree.
   - **Annotated `[retired — harness/retired-paths.txt]`** → **stale orphan → remove**, mechanically. One case asks first: an annotated `scripts/gate.sh` on a stack other than generic. The harness never shipped that file there, so it is the project's own. The cumulative manifest records every path the harness once produced and no longer does. `release-version.sh` appends each cycle's retirements by set arithmetic, and the battery's retired-paths step gates the coverage — a listed path needs no history check and no judgment.
   - **Stray file inside a harness-owned skill** (a file in a skill directory the current harness still owns, that this install did not produce) → **orphan → remove**. This applies to skill directories only — one skill is a single multi-file unit, so an unproduced file inside it is debris. An agent file is its own single-file unit, never a "stray file"; classify each agent by the per-unit rules below (renamed-away ⇒ orphan; never-owned ⇒ extension).
   - **An unannotated file in `scripts/agent-team/`** → a file the harness never placed there. The directory is the harness's alone, so ask the user: move it beside the directory, where the project's own scripts live, or remove it. A file in `scripts/` itself is the project's and never reaches this step.
   - **An unannotated unit the harness once owned but no longer does** — a whole skill directory renamed away or dropped, or a single agent body — the same pre-manifest case → **stale orphan → remove**. Confirm with the harness source history: for a skill, `git -C <harness-root> log --oneline -- '*/.claude/skills/<name>/*' 'harness/*/<name>/*'`; for an agent, `git -C <harness-root> log --oneline -- '*/agents/<name>.md' '*/agents/<name>.agent.md'`. Commits returned ⇒ the name *was* a harness unit. (When the source is a plugin with no history, fall back to the obvious rename successor this install just added, and ask if unclear.)
   - **A self-contained unit the harness never owned** → **new project extension → keep, and record it** (step 6). This is a whole skill directory whose name appears nowhere in the manifest or harness history, or a single-file agent with no harness counterpart and no harness past — an extra `*-reviewer` is exactly this case.
   - **Ambiguous** — when the manifest is silent and history is unclear → **ask** the user keep-or-remove. Default to keeping over deleting.

   The current harness unit set is `harness/core ∪ harness/stacks/<stack>`; the *former* set is that plus the retired-paths manifest, plus what harness history shows was renamed or removed before the manifest existed. A name in the former-but-not-current set is an orphan, not an extension.

6. **Record extensions, then apply removals.**
   - **Record new extensions.** For each kept unit not yet listed, run `python3 <harness-root>/harness/materialize.py record-extension <target> <runtime-path>`. The script adds the path to `[harness] extensions` in `scripts/layout.toml` and, on a gitignored-runtime channel, appends the correctly-formed `.gitignore` re-include (the directory-vs-file slash rule lives in the script). Idempotent. This makes the keep durable: the doctor excludes declared extensions from the untracked check, and the next materialize keeps them without re-asking.
   - **Remove orphans** — channel-aware, but the channel is **never changed** (switching is a manual, documented step — see `/init`'s "Channel: detect, never prompt"). Only the confirmed orphan paths are touched:
     - **manifest** (runtime gitignored): remove confirmed orphans directly (`rm`). They are recoverable by re-materialize, so this is safe.
     - **copy** (runtime committed): the orphan files are tracked. Remove them from the working tree *and* the index with a scoped `git rm` (the orphan paths only — never the whole runtime):
       ```bash
       git -C <target> rm -r --ignore-unmatch <orphan paths>
       ```
       This stages the deletion for the project's next commit; declared extensions are not in the orphan set, so they are untouched. Warn on any local runtime modifications (`git status` on the orphan paths) before deleting, so the user does not lose hand-edits unknowingly.

7. **Propose removing harness-originated docs (migration).** A project migrating from an older harness often carries handbook docs an earlier harness copied into `docs/`. That content now ships *with the harness* — as installed skills, or as reference-only docs. The `docs/` copies are stale duplicates, and they are why a freshly migrated project's doctor reports `handbook-refs` failures. Detect and **propose** their removal (never auto-delete — `docs/` is project-owned):
   - A non-roster `docs/*.md` whose basename is in the doctor's handbook denylist (`harness/core/scripts/agent-team/doctor-expectations.toml` `[handbook] denylist` — `agentic-harness.md`, `specialist-agent-workflow.md`, `cross-tool-strategy.md`, `adoption-guide.md`, `glossary.md`, `tdd-principles.md`, `ddd-principles.md`, `documentation-standards.md`, `harness-project-api.md`) → **moved to the harness**.
   - A non-roster `docs/*.md` whose content matches an installed runtime doc — by name under `.claude/skills/` (excluding `.claude/skills/doctor/templates/`) or a high-similarity diff → **heavily overlaps the harness**. Example: `docs/intellij-mcp-integration.md` vs the `intellij-idea` skill copy. The template exclusion matters: the roster briefs legitimately match their own doctor templates — that is their source, not overlap.

   List each candidate with its new harness home and ask the user to remove them. The roster briefs (`prd.md`, `system-design.md`, `ubiquitous-language.md`, `testing-principles.md`, `architecture-principles.md`, `security-principles.md`, `adr/`) are never proposed. When the user agrees, delete the files and clean the now-dangling references the doctor's `handbook-refs` check flags. Remove or reword them in the citing briefs and ADRs — that prose is project-owned, so confirm the edits or hand them to `/audit-docs`.

8. **Diff-check every template-seeded file against its shipped template (advisory).** Step 4's deterministic refreshes already made the harness-owned *additions* current — the `.gitignore` runtime paths and the `.claude/settings.json` keys. This step is the **completeness backstop over the same diffs**: it catches what an additive pass cannot safely decide, and covers the files step 4 does not touch at all. For each template-seeded file, diff the **shipped harness template** against the project's file, classify every delta, and **propose** each change — applying it only on the user's OK. What the diff-check surfaces beyond step 4:
   - a harness line the template **dropped** that still lingers in the project (`.gitignore` path, `settings.json` matcher for a renamed hook) → propose removing it;
   - a harness key the project **overrode** with a divergent value → surface it;
   - the fully-advisory files step 4 leaves to judgment — `scripts/layout.toml` data and the `docs/` briefs. One exception is deterministic: step 4 restamps the declared `spec_version` to the installed manifest's value (harness-owned, doctor-gated); everything else in `layout.toml` stays advisory.

   **Classify each delta by intent, and protect both sides.** No markers are written and no version is stamped — the shipped template on disk is the reference, and model judgment stands in for a baseline. For every difference between the template and the project's file, decide which of three it is:
   - **A deliberate project change** — the project intentionally diverged: a customized value, a section removed on purpose, a rule of its own. The project's version is coherent and specific to this project; the template carries the generic default. → **Protect it. Do not propose reverting it to the template.**
   - **A harness migration** — the template evolved as the harness improved (a new section, a better default, a new key), and this project simply predates it. The template's version is a general improvement, not project-specific; the project's is the older default or absent. → **Propose adopting it.**
   - **A collision** — the project customized something the harness also evolved. → **Protect both: show both versions, let the human decide, never auto-resolve.**

   The rule runs both ways: never silently revert a deliberate project change, and never silently drop a harness migration. Without a baseline the classification cannot be *proven* — a project's coherent customization and a stale generic default can look alike. So the approval step, not an algorithm, is the safeguard, and a genuine collision always goes to the human. This is the same generic-vs-project call step 5 makes for orphan-vs-extension.

   | Project file | Shipped template to diff against | Harness-owned in it |
   |---|---|---|
   | `.gitignore` | `harness/init/core/gitignore-runtime.txt` | the runtime-path lines (`.claude/skills/*`, `.claude/hooks/*`, …) and the `.scratch/` ledger; the project's own ignores and the `!<extension>/` re-includes are theirs |
   | `.claude/settings.json` | `harness/init/core/.claude/settings.json` | the `env.CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` flag and the hook entries, under any event, whose command is a hook script under `.claude/hooks/` this install delivered (a legacy `*.sh` matcher is harness-era residue this diff-check proposes to prune); every other key and hook is the project's |
   | `scripts/layout.toml` | `harness/init/stacks/<stack>/scripts/layout.toml` | the `[harness]` table structure, any new keys, and the guiding comments (`spec_version` is a harness contract value the doctor checks); the classification *data* — globs, module rules, `extensions` — is the project's |
   | `docs/*.md` roster briefs | `harness/core/.claude/skills/doctor/templates/<brief>.md`, with the stack's `<brief>.realization.md` (when it ships one) as the `## Language Realization` section | the skeleton structure — required headings, new sections, and the stack's realization of the section; the filled-in prose is the project's |

   - **`.gitignore`** — step 4 already ensured the current harness paths are present, so the diff-check focuses on the *residual*. A path the template **dropped** that still lingers → propose removing it. A runtime path present on the **copy** channel, where the committed runtime should not be ignored → propose removing it. Read the channel from `[harness] channel`; never change it.
   - **`.claude/settings.json`** — step 4 already ensured the `env` flag and a matcher for every delivered hook (this **subsumes the old hook-registration proposal**, now automatic). The diff-check catches the residual. A matcher whose hook script the harness renamed or dropped, now inert → propose removing it. A harness key the project overrode with a divergent value → surface it. The doctor's `hook-registration` check (step 10) still flags any hook left unregistered.
   - **`scripts/layout.toml`** — step 4 touches only the `spec_version` value (deterministic restamp to the installed manifest); the diff-check owns the rest. A verb the manifest's `[gate] required_verbs` names but the project's `[gate].verbs` lacks → propose inserting it, naming the check it lets the ledger record (the doctor fails on its absence). A new `[harness]` key the template carries but the project lacks → propose it (contract drift the doctor also flags); improved guiding comments → propose them. The project's rule *data* is never rewritten.
   - **`docs/` briefs** — a required or new section the template skeleton gained but the brief lacks → propose inserting the empty section for the owner to fill. A paragraph the template gained inside a section the brief already carries is a proposal too. The testing template's boundary paragraph under Test Pyramid is the recorded case. Propose it beside the section's prose, quoted from the template, for the owner to accept or adapt. A stack fragment (`<brief>.realization.md`) is proposed as the filled `## Language Realization` section. A brief without the heading gets the section as new. A brief carrying it under an older heading such as `## Java Realization` is a rename plus a content delta, classified like any other divergence. Never overwrite authored prose. Deeper brief-quality work stays with `/audit-docs`; point the user there after any brief proposal lands.

   **Declines are not persisted.** A proposal the user turns down is simply left alone. It re-surfaces on the next `/materialize` — acceptable for an occasionally-run upgrade, and it re-offers a change the user may since have reconsidered. An idempotent re-materialize (no template change, no divergence) finds no delta and proposes nothing, so the only thing that re-appears is a genuine, still-open divergence. If that repetition ever proves irritating, a `declined_reconciliations` skip-list in `[harness]` is the pre-authorized next step (ADR [generalized-template-reconciliation](../../../docs/adr/2026-06-12-docs-as-harness-project-api.md)) — deferred until the friction is real rather than assumed.

9. **Review the materialized AGENTS.md (advisory).** Step 4's refresh is deterministic: it overwrites each managed chapter from its heading to the next `## `. That is correct for the chapter's *doctrine*, but a heading-bounded overwrite cannot see what else the edit did to the file. Review the result before moving on. On a tracked `AGENTS.md`, `git diff -- AGENTS.md` is the precise signal — read it, and read the whole file once. If the diff is empty (an idempotent re-materialize), there is nothing to review; skip. Otherwise check five things and **propose** every fix — `AGENTS.md` is project-owned, so confirm before editing, the same contract as steps 7–8:
   - **Accidental loss.** In the diff's removed (`-`) lines, flag any that are *project-authored* content, not harness doctrine — they lived inside a managed chapter and the refresh overwrote them. Propose moving them to a project-owned chapter rather than losing them. This is the one failure the deterministic replace cannot prevent: a managed chapter is harness-owned, so anything a project puts *inside* it is overwritten by design.
   - **Repetition.** Any managed chapter's doctrine appearing a second time outside its chapter — a stray `### Confirmation Discipline`, a duplicated memory or writing-standards note. Usually a legacy artifact. Propose removing the duplicate so the managed chapter is the single copy.
   - **Contradiction.** A project chapter that fights a managed one — a Build/Quality-Gate chapter that re-states confirmation rules differently, a local writing rule against the managed Writing Standards. Propose reconciling it.
   - **Structure.** Headings well-formed. Chapters in a sensible order — match the skeleton's relative layout: Memory and Agent Usage near the top; Writing Standards, Scratch Directory, Documentation Updates beside their related project chapters. No orphaned fragment left by an old edit.
   - **Missing improvements.** A *non-doctrine* chapter the current skeleton (`harness/init/stacks/<stack>/AGENTS.md`) gained — new build, quality-gate, or convention guidance — that the project's `AGENTS.md` lacks → propose adding it. The call is the same generic-vs-project judgment step 8 makes. This is the `AGENTS.md` facet of step 8's template reconciliation; the doctrine chapters are already current from step 4, so only the project-authored chapters are compared here.

   **Absent headings (legacy migration).** A chapter step 4 reported `absent` had a renamed or missing heading, so the deterministic replace had no target. Locate the equivalent section, **propose** inserting the matching chapter from `harness/rules-file/managed-chapters.md` under its canonical heading (placed to match skeleton order), and remove the old copy. Preserve genuine divergence: project-rewritten text stays as its own chapter; stack-specific skills (an IDE oracle) belong in `## Stack-specific skills`, not inside a managed one.

   This review is advisory and never gates the doctor. A proposal the user declines is not persisted — it re-surfaces next upgrade (step 8's "Declines are not persisted"). Ongoing — outside an upgrade — `/audit-docs` can run the same checks. It is also the forward edge of `/harvest`. Harvest pulls a generic improvement up from one project into the source. The managed chapters push it back down to every project automatically once the headings are in place; steps 8–9 propose the rest.

10. **Validate and summarize.** Run the doctor from the target:
   ```bash
   ( cd <target> && python3 scripts/agent-team/doctor.py check )
   ```
   Then print a **tools / changed / preserved / removed** summary:
   - **tools** — the surface set installed (from `materialize.py`'s `tools=…` line).
   - **changed** — N runtime files installed (the materialize count).
   - **verified** — the `verified: N vendored suite(s)` line from step 4.
   - **preserved** — project extensions kept (list them, or "none").
   - **removed** — orphans deleted (list them, or "none").
   - **docs audit** — after every install or upgrade, run `/audit-docs` on the briefs, on the strongest model the project has configured, and show its findings to the owner. It proposes and the owner decides; nothing is rewritten unasked.
   - **doctor** — the pass/fail line. A roster failure here is the project's own brief debt; point the user at `/audit-docs`, since materialize never rewrites project-authored content. On an adopted codebase whose briefs nobody has written, `/derive-briefs` drafts them from the source first. A `hook-registration` failure should not appear on a freshly materialized project — step 4's deterministic settings refresh registers every delivered hook. If it does appear, the settings refresh was skipped (unparseable `settings.json`, or `python3` unavailable). Fix that and re-run; this is not an `/audit-docs` case. A **channel-invariant** failure on manifest/marketplace (a runtime path tracked by git) usually means the path joined `RUNTIME_PATHS` after the project last upgraded, so an older gitignore never covered it. Run `git rm --cached <path>` — the file stays on disk, and the step-4 gitignore refresh keeps it untracked from then on.

## Project-owned files and version drift

Beyond wholesale **replacement** of the **runtime**, materialize keeps harness-owned content inside project-owned files current in two layers. **Deterministic refresh** (step 4) makes the harness-owned lines of three project-owned files current in place, marker-free: the `AGENTS.md` doctrine chapters, the `.gitignore` runtime paths, and the `.claude/settings.json` harness keys. It is ensure-present and additive, so it reliably delivers a new path or hook but never removes or rewrites. The rules-file migration in the same step is the one move: it renames a legacy `CLAUDE.md` and removes a symlink between the two names, and changes no content. **Advisory diff-check** (steps 8–9) is the completeness backstop: it diffs every template-seeded file against its shipped template and proposes each remaining delta, applying each only on approval. The deltas are the removals the additive pass left, plus `scripts/layout.toml` data, the `docs/` briefs, and the non-doctrine `AGENTS.md` chapters. A declined proposal is not persisted; it re-surfaces on the next upgrade (a `declined_reconciliations` skip-list is the pre-authorized escape hatch if that ever chafes). There is no version stamp and no stored baseline; the shipped template is the reference, and model judgment separates a missing improvement from a deliberate divergence. *Contract* drift — a brief-required section, or a new `[harness]` key — still surfaces in the **doctor** too, so a skipped proposal is caught again at the gate. The doctor's `required-chapter` check fails if any managed chapter is missing or empty.

## What materialize does NOT do

- **Silently rewrite project-owned *authored* content.** The content a project author writes — brief prose, `layout.toml` rule data, its own `settings.json` keys and `.gitignore` ignores, the project-owned chapters of `AGENTS.md` — is never rewritten on materialize's own initiative. Scaffolding gaps are `/init`'s job (step 2); authored content is the owner's. Three bounded exceptions hold. The deterministic step-4 refreshes and the consented migrations of steps 7–9 touch harness-owned content only, per § Project-owned files and version drift. The step-4 rules-file migration renames a legacy `CLAUDE.md` and removes a symlink between the two names, and changes no content.
- **Inject markers into project files.** The reconciliation of steps 8–9 is marker-free: no `BEGIN/END` sentinels are written into `.gitignore`, `settings.json`, or any other file. Harness-owned content is identified by diffing against the shipped template, not by fenced regions — the files stay clean.
- **Delete extensions.** A skill or agent the project added and the harness never owned is preserved (and recorded in `[harness] extensions`); at most it is surfaced for a decision.
- **Add a tool surface on upgrade.** It installs only the project's declared (or already-present) tools; opting into a new tool is an explicit `[harness] tools` edit, then a re-run.
- **Pre-select an optional tool.** A project with no harness yet answers the tool question before scaffolding, and a bare target gets `claude` alone.
- **Rewrite a declared `tools` list, or write a missing one unasked.** `record-tools` adds the line only to a `[harness]` table that lacks it, and only after the user's yes. The line names the surfaces already on disk.
- **Rewrite a declared `suites` key, or untrack a suite unasked.** `record-suites` adds the key only where it is missing. The index removal runs only when the user answered `ignored`.
- **Re-apply a project's engine change unasked.** Each change returns to the new engines only after its own yes, and the suites run over the result.
- **Build files.** `go.mod`, `Makefile`, `build.gradle`, `pom.xml`, wrappers — the target brings its own (they are how the stack is detected).
- **Change the distribution channel.** It respects whatever `[harness] channel` declares and never flips it. Switching copy↔manifest is a manual, documented step (see `/init`'s "Channel: detect, never prompt"). On the copy channel it stages orphan deletions with a scoped `git rm` (orphan paths only), leaving the commit to the user; it never untracks the whole runtime.

## Relationship to other skills

- **`/init`** scaffolds the project-owned committed files; materialize calls it when they are missing. Init out, materialize out, **`/harvest`** back. A greenfield target is just `/materialize` on an unscaffolded project (step 2 runs `/init`, step 4 installs).
- **`/derive-briefs`** is the brownfield follow-up, run inside the target once the runtime is installed. It drafts the unwritten briefs from the project's own source, marking every statement derived, confirmed, or not recoverable. Materialize never writes brief content itself.
- **`harness/materialize-samples.sh`** is the dumb multi-target installer (detect stack → `materialize.py`); it has no extras classification. Use it for a fast re-install of the monorepo samples; use `/materialize` for the smart, complete-replacement experience on a real project.
