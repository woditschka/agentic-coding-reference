# The Commit-and-Push Skill Is `ship-it`

**Status:** Accepted

## Context

The harness ships a skill that runs the quality gate, commits, and pushes in one step. Its name was `ship`.

Claude Code 2.1.337 carries a built-in `/ship` command. A project skill of the same name is not loaded: the session opens with the notice `Not loaded: your /ship`. Every project on the harness lost the skill on that Claude Code version, the samples included. No agent or skill invokes it, so the pipeline was unaffected.

The notice offers two switches. `CLAUDE_CODE_DISABLE_SHIP=1` turns off the built-in `/ship` and `/steward`. A `skillOverrides` entry turns off the built-in `/ship` alone.

## Options Considered

1. **Turn the built-in off in the settings skeleton.** Rejected: every project on the harness would lose a Claude Code command its owner may use, and the switch is Claude Code's alone. The three other tools gain nothing from it.
2. **A prefixed name, such as `team-ship-it`.** Rejected: the prefix buys safety against a personal skill of the same name and costs the readability of every mention.
3. **`ship-change`, `gate-ship`, `commit-push`, `land`.** Rejected by the owner in favour of the next.
4. **Rename the skill to `ship-it`.** Chosen.

## Decision

**The skill is `ship-it`. Its behaviour is unchanged.**

- **The name stays in the family.** `/prepare-ship` folds the range, `/ship-it` ships a change.
- **The former skill is a retired path.** `.claude/skills/ship/SKILL.md` is in the retired-paths manifest, so `/materialize` lists it for removal.
- **The marketplace channel is unaffected by the collision.** A plugin skill is namespaced, and the skill ships there as `agent-team:ship-it`.

**A harness skill takes no name a supported tool reserves.** Nothing checks this: a tool publishes no list of its built-in names, and a later release can claim any of them. The check is the notice at session start, read after a tool upgrade.

## Consequences

**Positive**

- The skill loads again on Claude Code 2.1.337 and later.
- The built-in `/ship` and `/steward` stay available in a project on the harness.

**Negative**

- A person who typed `/ship` for the harness skill now reaches Claude Code's command, which does more: it opens a pull request and watches it.
- Five or more community skills are published as `ship-it`. One installed at user level shares the name with the project's skill. Which of the two a session loads was not tested.
- A later tool release can reserve `ship-it` as this one reserved `ship`.

## Implementation

- `harness/core/.claude/skills/ship-it/SKILL.md`: the renamed skill.
- `harness/rules-file/managed-chapters.md`, the three stack agent READMEs: the skills table rows.
- `harness/retired-paths.txt`: the former path.
