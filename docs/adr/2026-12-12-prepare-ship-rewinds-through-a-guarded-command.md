# Prepare-Ship Rewinds Through a Guarded Command

**Status:** Accepted (the move, the clean check, the detached HEAD, the backup and the failed move amended by [2026-12-12](2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing.md))

> The move is a checkout that overwrites no file outside a commit, where this record names a hard reset. The clean check covers the tracked files and the index, and a detached HEAD is refused. The backup is written once the move has landed. A move git does not make is reported in git's words, and the command moves nothing back. The command, its other checks, the backup ref and the permission rule stand. The amending record holds the Implementation.

## Context

`/prepare-ship` regroups a feature's unpushed commits. Its rewrite step opens with `git reset --hard <B>`, typed by the agent with a literal commit id. Everything that makes the step safe is stated in the skill's prose and checked by the agent that reads it.

One rewrite at the root, on 2026-12-11, stopped halfway. The command sandbox denies writes to `.claude/skills/`, and the reset had to replace a file there. Git removed some files, failed on that one, and left a tree between two commits. No commit was lost, and the owner restored the tree by hand.

The reset is the one command of the procedure that moves the branch backwards. The cherry-picks and commits that follow only add.

The git module, `scripts/agent-team/gitcall.py`, holds every git operation the engines run as a named function. It has one writing operation, and none that moves a branch.

## Options Considered

1. **Keep the typed `git reset --hard`.** Rejected: its checks live in prose, and the failure above passed all of them.
2. **A command that passes its arguments through to git.** Rejected: it adds no check, and it hides the git command from the permission system.
3. **A wider command that rewinds and replays the groups.** Rejected: the cherry-picks and commits are additive, and typed git keeps them visible to the person approving them.
4. **A hook that inspects a typed reset.** Rejected: a hook reads a command line, and the checks need the repository's state.
5. **One named operation that rewinds, with its checks in code.** Chosen.

## Decision

**`rewind-unpublished-commits --to <base>` is the only way `/prepare-ship` moves a branch backwards. It checks before anything moves, writes a backup first, and prints the undo.**

Before the branch moves, the command refuses unless all of these hold:

- **The target is a full commit id.** Forty hexadecimal characters that name a commit. A branch name, a short id or a dash-led value is refused.
- **The target is an ancestor of the current commit.** The command only rewinds. The one exception is the commit its own backup names, which is how the undo works.
- **No remote-tracking branch holds a commit the rewind would drop.** A published commit is never rewritten.
- **The tree and the index are clean.** A rewind never discards work that is not in a commit.
- **No other git operation is in progress.** A pending cherry-pick, merge or rebase is refused.
- **Every path the rewind would write is writable.** The paths that differ between the current commit and the target are listed, and each is tested, with its folder. The failure of 2026-12-11 is refused here, with the path named.

When every check passes:

- **The backup.** The current commit is recorded under `refs/prepare-ship/backup` before the move.
- **The move.** One `git reset --hard` to the target, through the git module's runner: no hook, no monitor program, the canonical environment.
- **The report.** The command prints the old commit, the new commit, and the one command that undoes the move.

The command is never approved automatically. Every run takes the ordinary permission check, on every tool. The cherry-picks and commits of the rewrite stay typed git commands.

## Consequences

**Positive**

- The checks run the same way on every run, whoever reads the skill.
- A rewind that cannot finish is refused before it starts, where it left a half-reset tree before.
- The undo is one printed command and does not depend on the reflog.
- The permission prompt names one purpose-built command where it showed a general one.

**Negative**

- The git module gains a second writing operation, and its first that moves a branch. The module's header states both.
- The writability test is a prediction. A path can become unwritable between the test and the move, and the backup is then the way back.
- A backup ref stays in the repository until the next run replaces it.
- The command covers a rewind to an ancestor. Any other reset stays typed git, outside the skill.
- A remote that was never fetched is not seen. The check reads the remote-tracking branches the clone holds.

## Implementation

Pending. The owner reads the command as code before it is committed.

- `scripts/agent-team/gitcall.py`: the named operation.
- `scripts/agent-team/changeset.py` or a command beside it: the entry point.
- `harness/core/.claude/skills/prepare-ship/SKILL.md`: step 6 calls the command.

## References

- [The decision log](2026-06-07-the-decision-log.md): history is rewritable until published, the rule the third check enforces.
- [The plugin keeps its engines in the project](2026-12-10-the-plugin-keeps-its-engines-in-the-project.md): introduced the git module's named operations.
