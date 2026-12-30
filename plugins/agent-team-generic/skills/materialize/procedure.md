# The Materialize Procedure

One procedure installs or upgrades a project's harness on every channel. The `materialize` skill of a channel states the bindings this file names: the installer, the source of the shipped templates, and the steps that do not apply there. The steps and their numbers are the same everywhere.

An install makes three moves. It replaces the harness-owned runtime with the current release. It removes what an older release installed and the current one no longer produces. It keeps what the project added. Harness-owned content inside project-owned files is kept current in two layers: the installer's deterministic refresh in step 4, and the advisory comparison of steps 8 and 9.

## Bindings

A channel's skill gives each of these a value.

| Binding | Meaning |
|---|---|
| `<project>` | The project being installed into |
| the installer | The command that replaces the runtime, with its preview and its fresh-install form |
| the init skill | The scaffolder for the project-owned files |
| `<SRC>` | The directory that holds the shipped skeletons and manifests: `init/`, `rules-file/`, `retired-paths.txt`, `UPGRADE-FLOOR` |
| `<BRIEF-TEMPLATES>` | The directory of the doctor's brief templates and the stack's realization fragments |
| the questions of step 3 | What the channel asks before the install |
| the list of step 5 | How the files the install did not write are found, and which kinds of unit exist |
| the removal of step 6 | How a confirmed leftover is removed and a kept unit recorded |
| the doctor | The doctor command for this channel |

A step a channel marks "does not apply" is skipped with its reason said once to the user.

## Process

1. **Read the project.** Verify it exists and detect its stack from the build marker. Markers of two stacks are a question to the user. No recognized marker is the generic stack, not an error. A channel whose installer serves one stack binds the stack instead.

2. **Scaffold if needed.** Three states mean the project-owned files are missing or predate the `[harness]` table. The project has neither `AGENTS.md` nor a legacy `CLAUDE.md`. Its `scripts/layout.toml` is absent or has no `[harness]` table. It has no `scripts/backlog.sh` or no `scripts/stack.sh`. Run the init skill first; it writes what is missing and overwrites nothing. A fully set-up project skips this step. A project that still carries `CLAUDE.md` gets no second rules file from init; step 4 renames the one it has.

3. **Read the channel, and ask what it asks.** Read `[harness] channel` from `scripts/layout.toml`. The channel is never changed by this procedure. Then put the questions of step 3 to the user, each once, each before the install.

4. **Install.** Run the preview first where the channel has one and the overwrite matters. Then run the installer. It can take several minutes and prints at the end, so the call gets the longest time limit the tool allows. Relay what it prints.

   **The skills sit in `.agents/skills/`.** A project whose tools include `claude` also holds `.claude/skills/`, a copy the installer rewrites on every run. An install whose skills sit in `.claude/skills/` alone moves once: the installer carries the project's own skills into `.agents/skills/`, renames their `extensions` entries, and prints each step on a `skills:` line. A symbolic link at either folder stops the install before it writes; the message names the path.

   **An install older than the upgrade window stops first.** `<SRC>/UPGRADE-FLOOR` names the oldest release an upgrade starts from, and its date. The installer compares it with the release date in the first line of the project's rules file. An older date exits 3 before the first write and prints both dates. So does a rules file with no date beside an installed runtime. On that exit:
   - Show the user the message. Say that a fresh install replaces the runtime, renames a `CLAUDE.md` to `AGENTS.md`, and runs no other cleanup.
   - Ask once whether to install fresh. After a yes, run the fresh install.
   - The retired-paths manifest covers the window alone, so a leftover of an older install arrives in step 5 without a manifest entry. Read each one, say whether it looks like a file an older harness produced, and propose its removal. Nothing is removed without a yes.
   - Steps 8 and 9 compare each brief and `AGENTS.md` with the current templates. On a fresh install expect more findings there, and the doctor in step 10 reports what the project-owned files lack.

   **The rules file.** The installer plans the fold of a legacy rules file before it writes, and stops there on a refusal. It folds during the install and prints one `rules file:` line per change. Claude Code reads `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` in place of `AGENTS.md` whenever one exists, so exactly one authored rules file may remain:
   - **A legacy `CLAUDE.md` or `.claude/CLAUDE.md` and no `AGENTS.md`**: renamed to `AGENTS.md` in one step, content byte-identical. In a git project, stage both paths so git records a rename. A file moved up from `.claude/` has its relative imports re-based; read them and propose the fix.
   - **A symlink between the two names**: removed; the authored file becomes `AGENTS.md`. A symlink to any other file, a broken one, and a `.claude` directory symlinked out of the project are refused. A `.claude/CLAUDE.md` holding only an import is refused too: delete it.
   - **A root `CLAUDE.md` that imports `AGENTS.md`**: kept. A file holding only the line `@AGENTS.md` is the sanctioned stub for a session that cannot load `AGENTS.md`. One with more content after the import is reported. Copilot CLI reads both files, so propose moving that content into `AGENTS.md`.
   - **Two authored files**: the installer exits 1 before any install. Show the user both files, propose the merge into `AGENTS.md`, apply it on approval, delete `CLAUDE.md`, and run the installer again.
   - **A `CLAUDE.local.md`**: reported and left. It is personal and untracked; tell the user it displaces `AGENTS.md` and that its content belongs in `AGENTS.md` or `~/.claude/CLAUDE.md`.

   A `rules file:` line also names a declared workspace member that still carries `CLAUDE.md`, a `CLAUDE.md` above the project, and the title and `docs/` lines that keep the old name. Relay each line and propose each fix; for a `CLAUDE.md` above the project the fix is the root import stub. After a rename, list every other mention with `git grep -n 'CLAUDE\.md'` outside the runtime, and propose each fix; never rewrite one silently.

   **The refresh.** The installer rewrites the harness-managed chapters of `AGENTS.md` from `<SRC>/rules-file/managed-chapters.md`, each found by its heading; every other chapter is untouched. A heading it reports `absent` is left for step 9. It ensures the lines of the project's `.gitignore` from `<SRC>/init/core/gitignore-runtime.txt`, by channel. Every channel gets the sections above the runtime section; an off-copy channel gets the runtime paths too. There one line for `scripts/agent-team/` replaces the lines an older release wrote for each file in it. A channel's skill names any further refresh its installer runs.

   The chapter refresh overwrites the managed chapters and nothing else. Every other refresh adds what is missing: a project's own lines and keys are never rewritten, and the engine lines above are all it removes. A channel's skill names the one rewrite its installer makes beyond that, where it makes one.

   **The verification.** The installer checks what it laid down and prints a `verified:` line. A failure means the installed runtime is broken on this host. Run the installer again; a failure that persists is a harness defect to report upstream, never the project's brief debt.

5. **Classify each file the install did not write.** Take the list of step 5. `scripts/agent-team/` is the harness's as a whole. A file beside it in `scripts/` is the project's and reaches this step only where the channel's skill lists it. For each listed file or unit, the first rule that fits decides:
   - **A declared extension** (the path is under a `[harness] extensions` entry): keep, no further check.
   - **A path the retired-paths manifest names** (`<SRC>/retired-paths.txt`): a stale orphan, removed without a question. One case asks first: a listed `scripts/gate.sh` on a stack other than generic. The harness never shipped that file there, so it is the project's own.
   - **A rule the channel's skill adds** takes this place, ahead of the rules below.
   - **A file in `scripts/agent-team/` the manifest does not name**: a file the harness never placed there. Ask the user: move it beside the directory, where the project's own scripts live, or remove it.
   - **A unit the harness once owned and the manifest predates**: a stale orphan. Confirm it with the channel's history check where one exists; otherwise name the successor this install added, and ask when unclear.
   - **A self-contained unit the harness never owned**: the project's extension. Keep it and record it in step 6.
   - **Ambiguous**: ask the user keep or remove. Default to keeping.

6. **Record what is kept, then remove what is not.** Use the removal of step 6. Only confirmed orphan paths are touched, a declared extension never. Before a removal in a git-tracked runtime, warn on local modifications to the path, so a hand edit is not lost unseen.

7. **Propose removing handbook documents an older harness copied in.** A project that came from an older harness can carry handbook documents in `docs/` that the harness ships itself, as installed skills or as reference documents. The copies are stale, and they are why a migrated project's doctor reports `handbook-refs` failures. Detect them and propose their removal; `docs/` is the project's, so nothing is deleted unasked:
   - A `docs/*.md` outside the brief roster whose name is on the doctor's handbook denylist (`scripts/agent-team/doctor-expectations.toml`, `[handbook] denylist`).
   - A `docs/*.md` outside the roster whose content matches a document the harness installs, by name or by a high-similarity diff. The channel's skill says where those documents sit.

   The roster briefs are never proposed: `prd.md`, `system-design.md`, `ubiquitous-language.md`, `testing-principles.md`, `architecture-principles.md`, `security-principles.md` and `adr/`. They match their own templates by design.

   List each candidate with its home in the harness and ask. After a yes, delete the files and propose a fix for each reference the doctor's `handbook-refs` check then flags. That prose is the project's: confirm each edit, or hand it to the `audit-docs` skill.

8. **Compare every template-seeded file with its shipped template (advisory).** Step 4's refresh made the harness-owned additions current. This step catches what an additive pass cannot decide, and covers the files step 4 does not touch. For each file in the table, diff the shipped template against the project's file, classify every difference, and propose each change. Apply one only after the user's yes.

   **Classify each difference by intent, and protect both sides.** The comparison reads no marker and no recorded version: the shipped template is the reference, and judgment stands in for a baseline.
   - **A deliberate project change**: a customized value, a section removed on purpose, a rule of its own. The project's version is coherent and specific to it. Protect it. Do not propose reverting it.
   - **A harness migration**: the template gained a section, a better default or a key, and the project predates it. Propose adopting it.
   - **A collision**: the project customized what the harness also changed. Show both versions and let the user decide. Never resolve one alone.

   The rule runs both ways: never silently revert a deliberate project change, and never silently drop a harness migration. Without a baseline the classification cannot be proven, so the approval is the safeguard.

   | Project file | Shipped template | Harness-owned in it |
   |---|---|---|
   | `.gitignore` | `<SRC>/init/core/gitignore-runtime.txt` | The runtime-path lines, the `.scratch/` ledger, and the local files of the agent tools, Python bytecode and operating-system metadata. The project's own ignores and the `!<extension>/` re-includes are its own |
   | `.claude/settings.json` | `<SRC>/init/core/.claude/settings.json` | The agent-teams `env` flag, the `permissions.ask` rule on `scripts/agent-team/`, and the hook entries the channel's skill names. Every other key and hook is the project's |
   | `.vibe/config.toml`, in a project whose tools include `vibe` | `<SRC>/init/core/.vibe/config.toml` | The `[[models]]` entry for the alias the Vibe agent files pin. Every other key is the project's |
   | `scripts/layout.toml` | `<SRC>/init/stacks/<stack>/scripts/layout.toml` | The `[harness]` table structure, any key the template gained, and the guiding comments. The classification data, the globs, the module rules and `extensions`, are the project's |
   | `scripts/stack.sh` | `<SRC>/init/stacks/<stack>/scripts/stack.sh` | The contract in its header, and a verb the template gained. What each verb runs is the project's |
   | `scripts/backlog.sh` | `<SRC>/init/core/scripts/backlog.sh` | The contract in its header. What the functions do is the project's |
   | `docs/*.md` roster briefs | `<BRIEF-TEMPLATES>/<brief>.md`, with the stack's `<brief>.realization.md` where one ships, as the `## Language Realization` section. `docs/adr/README.md` compares with `adr-README.md` | The skeleton: required headings, new sections, and the stack's realization. The prose is the project's |

   - **`.gitignore`**: a path the template dropped that still lingers is proposed for removal. So is a runtime path ignored on the copy channel, where the runtime is committed.
   - **`.claude/settings.json`**: a hook entry whose script the harness renamed or dropped is inert and proposed for removal. A harness key the project overrode with another value is shown. On the copy and the manifest channel an `enabledPlugins` entry of the harness, with its `extraKnownMarketplaces` entry, is proposed for removal: the plugin would run beside the installed files.
   - **`.vibe/config.toml`**: Mistral Vibe starts no agent whose pinned alias the session does not define. Where the project's file has no `[[models]]` entry for the alias the template's entry defines, propose the template's entry whole, with its comment. An entry the project wrote for that alias is its own.
   - **`scripts/layout.toml`**: a verb the doctor's manifest requires in `[gate].verbs` and the project lacks is proposed, with the check it lets the ledger record. So is a `[harness]` key the template carries and the project lacks. The project's rule data is never rewritten.
   - **`scripts/stack.sh`**: agents run `scripts/agent-team/build-tool.sh verify`, and this file says what that runs. The file is a template: confirm that each task it names exists in this build, and propose the build's own name where it does not. A `[gate] command` that is any other command is the gate the project had. Hold each of its steps against the verbs bound here, following a `make` or Gradle target to what it runs. Show the user every step no verb covers, and propose the verb to add it to. Then propose the new command and each verb of the template's `[gate].verbs` the project lacks; a verb the project added stays. Propose the new command wherever a project chapter of `AGENTS.md` names the former one. No step is dropped without the user's word. Two more facts are read from the build and settled the same way. One is whether it formats its source before it compiles, which needs the exclusion the file's header names. The other is whether it has subprojects, whose dependencies `check-dependencies` must name. A Maven build has no shipped binding: propose its commands for every verb. A project that builds with both keeps the build its former gate ran; without one, ask.
   - **`docs/` briefs**: a section the template gained and the brief lacks is proposed as an empty section for the owner to fill. A paragraph the template gained inside a section the brief already carries is proposed beside the section's prose, quoted from the template. A stack fragment is proposed as the filled `## Language Realization` section; a brief without the heading gets the section as new, and one that carries it under an older heading gets a rename and a content difference, classified like any other. A section the template shortened is proposed as a replacement, shown beside the project's text, so the brief does not grow with each upgrade. Authored prose is never overwritten without the owner's word. Deeper brief work stays with the `audit-docs` skill: point the user there after a brief proposal lands.

   A declined proposal is not stored. It returns at the next run, and a run with no template change and no divergence proposes nothing. Where the doctor requires what was declined, such as a brief's required section, it fails in step 10.

9. **Review `AGENTS.md` after the refresh (advisory).** The refresh overwrites each managed chapter from its heading to the next `## `. That is right for the chapter and blind to the rest of the file. In a git project, read `git diff -- AGENTS.md`, and read the whole file once. An empty diff of a file git tracks means nothing to review. A file git does not track yet has no diff: read it against the stack's skeleton. Otherwise check the following and propose every fix; `AGENTS.md` is the project's:
   - **Loss.** A removed line that was the project's own content inside a managed chapter. Propose moving it to a chapter of the project's own.
   - **A kept chapter.** A heading ending in `(project)`, or in `(project 2)` and up, holds what the project wrote under a managed heading before its first install. The refresh report names each in a `kept:` line. A chapter of a legacy `CLAUDE.md` folded in this run is kept the same way. After a fresh install over an earlier install whose rules file carried no stamp, a kept chapter may hold the harness text of that release: propose deleting it. Propose merging what still applies into a chapter of the project's own, and deleting the rest.
   - **Repetition.** A managed chapter's doctrine appearing a second time outside its chapter. Propose removing the duplicate.
   - **Contradiction.** A project chapter that states a managed rule differently. Propose reconciling it.
   - **Structure.** Headings well-formed, and chapters in the skeleton's relative order: Memory and Agent Usage near the top; Writing Standards, Scratch Directory and Documentation Updates beside their related project chapters. No fragment left by an old edit.
   - **Missing improvements.** A chapter outside the managed set that the current skeleton, `<SRC>/init/stacks/<stack>/AGENTS.md`, gained and the project lacks. Propose adding it.

   **A heading reported `absent`.** The chapter had a renamed or missing heading, so the refresh had no target. Find the equivalent section, propose inserting the chapter from `<SRC>/rules-file/managed-chapters.md` under its canonical heading, placed in skeleton order, and remove the old copy. Text the project rewrote stays as a chapter of its own. A stack-specific skill, such as an IDE oracle, belongs in `## Stack-specific skills`, not inside a managed chapter.

   A declined proposal returns at the next run, and the `audit-docs` skill runs the same checks outside an upgrade. The review does not gate the doctor, with one exception: the doctor's `required-chapter` check fails while a managed chapter is missing or empty. An `absent` heading left alone therefore fails step 10.

10. **Validate and summarize.** Run the doctor. Then run `scripts/agent-team/build-tool.sh verify` once in the project, with the longest time limit the tool allows. A check that fails because its task does not exist goes back to step 8. On the generic stack a verb nobody has bound yet fails, and the summary names it. Then print one summary, and say that the project commits the result:
    - **installed**: what the installer reported, with its verification line.
    - **kept**: the project's units kept, or "none".
    - **removed**: the leftovers removed, or "none".
    - **proposals**: each change of steps 7 to 9 with the user's answer.
    - **docs audit**: after every install or upgrade, run the `audit-docs` skill on the briefs and show its findings to the owner. It proposes and the owner decides.
    - **checks**: the result of each build check.
    - **doctor**: the pass or fail line. A roster failure is the project's own brief debt: point the user at the `audit-docs` skill, and at the `derive-briefs` skill for a codebase whose briefs nobody has written. The channel's skill says what a `hook-registration` failure means there. A passing row that states a limit, such as the hooks Codex CLI skips until they are trusted, is told to the user. So is every warning row, with its step: a `vibe-config` warning about a model alias means no Vibe agent starts.

## What the Procedure Never Does

- **Rewrite authored content unasked.** Brief prose, `layout.toml` rule data, a project's own settings keys, ignores and `AGENTS.md` chapters change only through a proposal the user accepted. Two exceptions hold. The refresh of step 4 touches harness-owned content alone. The rules-file fold renames a legacy file or removes a symlink between the two names, and changes no content.
- **Write a marker into a project file.** Harness-owned content is found by comparing with the shipped template. The release date in the first line of `AGENTS.md`, kept by the refresh of step 4, records the release and marks no ownership.
- **Delete what the project added.** A unit the harness never owned is kept, and at most shown for a decision.
- **Change the declared channel.**
- **Touch build files.** The project brings its own; they are how the stack is detected.
