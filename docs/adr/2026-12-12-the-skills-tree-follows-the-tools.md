# The Skills Sit in `.agents/skills`, With a Copy for Claude Code

**Status:** Accepted (decided by the owner on 2026-12-12)

## Context

A project's skills are read by five tools from two folders. No folder is read by all five.

| Tool | `.claude/skills` | `.agents/skills` | The same skill in both |
|---|---|---|---|
| Claude Code | reads | not named in its documentation | not applicable |
| Codex CLI 0.177.3 | never | reads | not applicable |
| Mistral Vibe 3.1.5 to 3.2.3 | only through `skill_paths` | reads | listed once, by `name`; the first found wins |
| OpenCode 2.4.5 | reads | reads | listed once, by folder name; `.agents` replaces `.claude` |
| Copilot CLI | reads | reads | listed once, by `name`; the first found wins |

Until this decision the skills sat in `.claude/skills` alone. Vibe reached them through a `skill_paths` entry in its project config. Codex CLI takes no such key. The first build of the Codex target therefore used a symbolic link, `.agents/skills`, leading to `../.claude/skills` ([ADR](2026-12-12-codex-cli-as-a-fifth-tool.md)).

The link was rejected for three reasons. A checkout without link support writes it as a small text file, and Codex would then find no skill; unverified. Three more tools read the link's path, so each reached one tree by two paths. A project without Claude Code still kept its skills under Claude Code's folder.

The owner also plans a ready-to-copy branch from which any tool bootstraps a project. A tree that is copied verbatim cannot vary by tool set.

### Evidence, and Its Strength per Tool

The five tools were read on 2026-12-12, by file and line where the source is open. That record is not kept in the repository; the facts stand here and in the cross-tool guide, each with its release. The observations are headless sessions of the same day in scratch copies of the generic sample, which held 24 harness skills.

| Tool | Basis | What stands on it |
|---|---|---|
| Codex CLI 0.177.3 | source, and two observed sessions | With real files under `.agents/skills` and no `.claude/skills`, it listed 24 of 24 skills, none twice. With `.claude/skills` alone it listed none. It removes duplicates by canonical path only. |
| Mistral Vibe 3.1.5 to 3.2.3 | source, and four observed sessions on 3.2.1 | In four layouts it listed the same 30 distinct names, none twice. One layout held `.agents/skills` alone, without `skill_paths`. The count is the model's own listing, so it is weaker than the source fact it agrees with. |
| OpenCode 2.4.5 | source alone | Identity is the folder name. The later root, `.agents`, replaces `.claude` without a message. No session was run. |
| Copilot CLI | documentation and changelog alone; closed source | `.github/skills`, `.agents/skills`, `.claude/skills` in that order; the first found wins by `name`. No session was run. |
| Claude Code | documentation alone; closed source | It reads `.claude/skills` and does not name `.agents/skills`. |

A Claude Code project that also enables Vibe, OpenCode or Copilot CLI therefore holds each skill in two folders, and each of those tools lists it once. For OpenCode and Copilot CLI that is unobserved.

## Options Considered

1. **Keep the link.** Rejected for the three reasons above.
2. **One fixed home in `.claude/skills`, with a config bridge per tool.** Rejected: Codex CLI has no config key that adds a folder, so no bridge exists for it.
3. **A copy per tool.** Rejected: five copies drift in five places, and four of the tools already share one folder.
4. **A home that moves with the tool list.** `.claude/skills` with Claude Code, `.agents/skills` without, and a copy when Claude Code and Codex CLI are both chosen. Built first, then rejected. It has four layouts. Every shipped path into the skills folder needed a rewrite at install. An installed tree could not be copied verbatim to another tool set.
5. **A fixed home in `.agents/skills`, with a generated copy for Claude Code.** Chosen: one path in every shipped file, two states, and a tree that copies verbatim.

## Decision

**The home is `.agents/skills`, for every tool set.** Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read it themselves. Every shipped reference to a skill file names it: the agent bodies of all five tools, the skills, the schemas, the managed chapters and the handbook copy. Nothing is rewritten at install.

**`.claude/skills` exists exactly when `claude` is among the project's tools.** It is a copy of the home in real files, the project's own skills included. `materialize` rewrites it on every run. Claude Code finds a skill there and reads its `SKILL.md` there. The files a skill or an agent body names are read from the home. A project without a `[harness] tools` list counts as carrying Claude Code, as before, and holds both folders.

**The rule is one function.** `skills_folders` in `scripts/agent-team/project.py` returns the home and the copy for a tool list. The installer, the doctor and the battery read it there.

**No project holds a link.** `materialize` stops before it writes when either folder, a folder above it, or an entry below it is a symbolic link. It stops as well on a file where a skills folder belongs. The doctor fails such a project. The battery fails a link at either folder in a sample. It also fails a `.codex/skills`, `.vibe/skills`, `.github/skills` or `.opencode/skills` directory there.

**The doctor's `skills-tree` check holds the copy to the home.** It fails when the copy is missing or differs. The row names the first differing skill and gives the command that rewrites the copy. A stale copy and a copy that was edited get different rows. The passing row says that the install stops on a file written in `.claude/skills`.

**Vibe needs no `skill_paths` entry.** The skeleton carries none. An older project's entry naming `.claude/skills` is harmless while the copy exists, since Vibe removes duplicates by name. The doctor warns with the step to delete it. The installer never edits the file, which is the project's.

**An older install moves once.** Its skills sit in `.claude/skills` alone. `materialize` then takes four steps and prints each:

1. It carries every file there that this install does not write into `.agents/skills`. A declared extension and an undeclared file are both carried; none is dropped.
2. It renames each declared extension under `.claude/skills` in `scripts/layout.toml`, and its re-include line in `.gitignore`. A line in a form other than the scaffold's is left as written, and the rename is printed for a person.
3. It installs the harness skills into `.agents/skills`.
4. It rewrites `.claude/skills` as the copy, or removes it where `claude` is not chosen.

A file the retired-paths manifest names is the harness's own leftover and is not carried. A carried file that is no declared extension appears in the extras report, where the existing rules apply: the skill asks before it removes anything.

**The install overwrites no file written in the copy.** Each install leaves a record in the copy, `.claude/skills/.copy-of-agents-skills`: the SHA-256 of every file it wrote. The next run compares by content. A file that differs from the home and still has its recorded digest is stale, since the home changed: it is rewritten, with one summary line. A file with another digest, or with no record, was written in the copy: the install stops before its first write and names it. The preview stops the same way, and the doctor's row tells the two cases apart. The record guards against an accident, not against a project that means harm: whoever can write the copy can write the record.

**Removing `claude` from the tool list removes the copy,** under the same rule. Adding `claude` writes the copy. Nothing else moves.

**A run stopped at any write can be run again.** The carried files are collected in `.agents/.skills-incoming`, which becomes the home in one rename. The copy is built with its record in `.claude/.skills-incoming` and swapped in by rename. A copy without a record is an older install's, or a stopped move: there a harness file is rewritten, a project file the home lacks is carried, and only a project file that differs in both folders stops the install. A folder that cannot be removed fails the run and is named.

**A tool list is taken as named.** `init` no longer forces `claude` into it, so a project can carry Codex CLI or Mistral Vibe alone. An omitted list still means Claude Code alone.

**The source stays where it is.** The harness keeps its skills under `harness/core/.claude/skills` and `harness/stacks/<stack>/.claude/skills`. `materialize` maps that prefix to the home. Moving the source would rename several hundred files and every battery path for no change in what a project receives. The rule that an agent is edited in its `.claude` base is unchanged.

**The marketplace channel is unchanged in what it delivers.** The plugin serves Claude Code alone and holds the skills in its own `skills/` folder. The packager rewrites the backticked project path in an agent body to the plugin-root variable; that pattern now matches `.agents/skills/`. A marketplace project holds neither skills folder, and its `skills-tree` row is skipped.

## Consequences

**Positive**

- One path names a skill in every shipped file. The count of changed references is in the implementation list.
- Two states exist: the home alone, or the home with Claude Code's copy.
- Codex CLI, Mistral Vibe, OpenCode and Copilot CLI need no bridge, no link and no config entry.
- A project without Claude Code holds no skills folder under `.claude`.
- An install without Claude Code now receives the shared hook scripts. Vibe and Codex register two of them, and the scaffolded `.claude/settings.json` registers them for every tool set.

**Negative**

- **A Claude Code project carries the skills twice.** The generic sample holds 24 skills in each folder.
- **The copy can drift.** An edit made in `.claude/skills` is read by Claude Code and by no other tool. No tool warns. The doctor fails the project, and the next install stops on a file it would lose.
- **An edit in the home reaches Claude Code at the next install.** Until then Claude Code reads the older `SKILL.md` from its copy beside the newer files in the home. The doctor fails the copy as behind. No command rewrites the copy alone.
- **A project on Claude Code alone gains nothing it reads.** It holds a second folder, moves once, and can fail the doctor on a drifted copy.
- **Every existing project moves once.** Its next `materialize` creates `.agents/skills` and rewrites `.claude/skills`. A project on the copy channel commits both.
- **OpenCode and Copilot CLI rest on source and documentation alone.** That each lists a skill once with both folders present is unobserved for both.
- **Vibe reads the home only in a trusted folder.** The same trust already governs its project config.
- In a copy without a record, a project file that differs in both folders stops the install, whichever side changed. A harness skill edited there is rewritten without a stop.

**Open**

- **The other runtime under `.claude/` stays.** `.claude/hooks/`, `.claude/templates/` and `.claude/settings.json` are installed for every tool set, also for a project without Claude Code. A project on Copilot CLI or OpenCode alone therefore holds hook scripts that no tool of it runs.
- **A ready-to-copy branch needs a tool-neutral tree.** The skills are tool-neutral with this decision. The hooks, the templates and the per-tool agent folders are not.

### A Check the Owner Can Run

One session settles the OpenCode row. In a scratch copy of the generic sample with all five tools, start `opencode-dev` and ask it to list its skills. The count is compared with the folders in `.agents/skills`, and no name appears twice. An edit to one skill in `.claude/skills` alone then shows which copy OpenCode reads: the source says `.agents/skills`.

## Implementation

- `harness/core/scripts/agent-team/project.py` — `skills_folders`, the one statement of the rule, with `SKILLS_FOLDERS`.
- `harness/skills_tree.py` — the mapping of the source prefix to the home, the one move of an older install, the renamed extensions, and the rewrite of the copy.
- `harness/materialize.py` — the install steps, the plan lines, and the shared hook folder for every tool set.
- `harness/core/scripts/agent-team/doctor.py` — the `skills-tree` check, and the `skill_paths` advisory in `vibe-config`.
- `harness/verify_harness/checks/sync.py` — the sample rule: both folders, equal, real files, no link.
- `harness/init.py`, `harness/init/core/.vibe/config.toml` — the tool list as named; no `skill_paths` entry; no link.
- `harness/package-marketplace.py` — the rewritten pattern.
- 57 references in 32 authored files name `.agents/skills/`: 38 in the agent bases, 14 in the skills, 2 in a schema and 3 in the managed chapters. The 92 rendered mirrors carry 120 more, from their bases.
- `harness/tests/test_skills_tree.py` — one install per tool set, the tool-list change in both directions, the move of an older install, and the links.
