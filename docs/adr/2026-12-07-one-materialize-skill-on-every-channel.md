# One Materialize Skill on Every Channel

**Status:** Accepted

## Context

A project installs or upgrades the harness through one of two entry points, and they share neither a name nor a procedure.

| | From a clone of the reference | From a plugin |
|---|---|---|
| Typed as | `/materialize <project-path>` | `/agent-team:marketplace-setup` |
| Installer | `harness/materialize.py` | `setup.sh` in the plugin |
| Skill text | 250 lines, ten steps | 72 lines |
| Fresh project | calls `/init` itself | the user runs `init` as a second command |
| Files the install did not write | each one classified, each removal after a yes | listed paths pruned; a question only on the fresh-install path |
| Seeded files against their templates | every one compared | the briefs' realization sections |
| Closing | doctor, then a summary | "run the doctor" |

The changelog's upgrade line names both commands in every release. A reader of the plugin README learns a second vocabulary for the outcome the adoption guide calls materialize.

Nothing tells a plugin user that the step exists. A plugin update advances the skills, agents and hooks in the cache; the engines in the project stay at the old release until setup runs again, and the doctor's `version-skew` warning appears only to a user who runs the doctor.

The plugin is the channel a Claude Code user meets first, and it has the thinner procedure. The judgment steps are where an upgrade goes wrong quietly: a leftover engine file, a brief that missed a template change.

The repository already holds one procedure under two front-ends: `prepare-ship` ships as a core skill, and the root skill of the same name states the root's bindings.

## Options Considered

1. **Rename only.** `marketplace-setup` becomes `materialize` and keeps its text. One name, two procedures: the name would promise steps the plugin does not take.
2. **Bring the plugin's text up to the root's, as a second hand-written skill.** Two texts of one procedure drift, as these two did.
3. **One procedure, one binding per channel.** The steps are written once. Each channel states its installer, where the reference files come from, and which steps do not apply.
4. **One installer too.** The plugin would carry `materialize.py` and the `/harness` layers it copies from. The plugin cache already delivers skills, agents and hooks, so the installer would have nothing to copy but the engines. Rejected: it doubles the plugin for no behaviour.

## Decision

**The install and upgrade skill is named `materialize` on every channel, and its procedure is written once.**

- **One procedure.** A file in `/harness` holds ten steps in channel-neutral terms. They detect the stack, scaffold missing project-owned files, and stop outside the upgrade window with the offer of a fresh install. They install and classify what the install did not write. They compare each seeded file with its template, review the rules file, run the doctor and summarize.
- **One binding per channel.** The root skill binds the steps to `harness/materialize.py` and a clone of the reference. The plugin skill binds them to `setup.sh`, the bundled `init.py` and the bundled templates, with the project as the working directory.
- **A step that does not apply is named.** In a plugin the tool list is Claude Code, no suite is installed, and the engines are untracked and replaced. The tools question, the suites question and the engine carry-over are marked not applicable there, each with its reason.
- **The plugin skill is typed `/agent-team:materialize`.** `marketplace-setup` is removed, not kept as an alias. The script keeps the name `setup.sh`: nobody types it, and the installed-plugin tests address it.
- **A fresh project is one command.** The plugin skill hands over to `init`, and the procedure's summary names the brief skills as the next step.
- **A third binding is a table and its own part of each step.** A channel added later binds the same procedure.
- **The plugin says when the step is due.** A session-start hook of the plugin prints one notice in a project that declares the marketplace channel. It does so when the engines are missing, or when the release date in the project's rules file is older than the plugin's or absent. The notice names `/agent-team:materialize` and the dates it compared. The hook reads the project's layout, the head of its rules file and the plugin's release date. It writes nothing, installs nothing, and prints nothing in a project that does not declare the channel.

## Consequences

**Positive**

- One verb in the changelog, the adoption guide and both READMEs.
- A plugin upgrade gets the classification, the template comparison and the rules-file review a clone-based upgrade gets.
- A change to the procedure is made in one file.

**Negative**

- A breaking rename for every plugin user: the old command is gone after the plugin update, and the changelog line is the only notice.
- The root skill's text is restructured around a shared file. Its steps keep their meaning, and no eval measures an install, so the check is the owner's read and one upgrade of each sample kind by hand.
- The procedure file ships in the plugin and is linked from the root, so it sits under the packager's rendering and the root skill's link check at once.
- The plugin skill grows from 72 lines to about 240 with the procedure, and a run on an up-to-date project loads all of it. No short path exists for a project with nothing due. The clone's skill grows from 250 lines to 333 with the procedure.
- The plugin gains four judgment steps on a channel with no harness history to consult. A removal in its gitignored engine directories is permanent; the safeguard is the yes before each one. These steps have not run in a live plugin session.
- The notice compares the date committed in the rules file, not the engines on the machine. A clone with old engines gets no notice once another clone has committed the upgrade; the doctor's `version-skew` check has the same blind spot.
- No battery check holds the two bindings to the procedure's step numbers and binding names. The packager's faithfulness check covers the plugin's copy of the file alone.
- The plugin gains a sixth hook, and a second one whose output reaches the session. Its text is fixed apart from dates it has parsed.
- A project that never ran `init` gets no notice: without a declared channel the hook cannot tell a harness project from any other, and it stays silent.

## Not Decided

- Installing from the hook. A plugin that writes code into a project unasked is what an install review objects to; the hook only says so.
- A generated branch that carries the installer for the copy channel, and its binding.

## Implementation

1. The procedure file, extracted from the root skill step by step, with the root skill reduced to its bindings in the same commit. The battery's root-skill and link checks stay green.
2. The plugin skill from the same procedure with the plugin's bindings; the packager renders it as `skills/materialize/`; `setup-skill.md` goes.
3. Every mention of `marketplace-setup` outside decision records, the timeline and released changelog sections is renamed.
4. The marketplace acceptance script addresses the new skill folder.
5. The notice hook with its tests, registered in the plugin's `hooks.json` alone; the plugin's `SECURITY.md` names it.
6. Two changelog lines: the rename first in the list, the notice last.
