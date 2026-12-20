# The Rewind Moves by a Checkout That Overwrites Nothing

**Status:** Accepted (the recovery from a failed pick amended by [2026-12-20](2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md))

> Amendment 2026-12-20 ([a regroup is rehearsed before the branch moves](2026-12-20-a-regroup-is-rehearsed-before-the-branch-moves.md)): the skill no longer types the discard after a failed pick. It stops and reports, and the user clears the stopped pick. The rewind and its one backup ref hold as written.

## Context

[The guarded rewind](2026-12-12-prepare-ship-rewinds-through-a-guarded-command.md) decides that `/prepare-ship` moves a branch backwards through one checked command. Its move is `git reset --hard`, behind a check that the tree and the index are clean.

Building it showed that a hard reset cannot carry the rule "a rewind never discards work that is not in a commit". A hard reset replaces any file in its way, whether or not a commit holds it. Eight cases were run against git 2.54, and it lost the file in five:

- an untracked file where the target adds a file;
- an untracked file where the target needs a folder;
- an ignored file in each of those two positions;
- a changed tracked file.

A first build predicted those cases in its own code, ahead of the reset. One review pass found two it missed, both reproduced: the file in a folder's position, and an edit hidden by `git update-index --assume-unchanged`.

`git checkout --no-overwrite-ignore -B <branch> <target>` reaches the same end state. In the same eight cases git refused each of the five before it wrote, and made every move a rewind is for.

## Options Considered

1. **Keep the hard reset and extend the prediction.** Rejected: the harness would restate git's own overwrite rules, and each case it misses loses a file.
2. **Drop the command; the skill types the checkout.** Rejected: nothing then refuses a published commit or an unwritable folder before the move, the two checks git does not make.
3. **Keep the command; move with the checkout.** Chosen.

## Decision

**The rewind moves with `git checkout --no-overwrite-ignore -B <branch> <target>`, and git decides what the move may overwrite.** The earlier record's checks stand, with five changes:

- **The move.** The checkout replaces the hard reset. The git module holds no reset.
- **A branch.** A detached HEAD is refused: the checkout moves a branch, and a commit dropped from a detached HEAD has no name but the backup.
- **Clean.** The command checks the tracked files and the index. An untracked or ignored file stops the move only where git says the target would overwrite it. Every other such file stays as it is.
- **The backup.** It is written once the move has landed: HEAD is the same branch at the target. Until then the branch itself names the starting commit, and an earlier backup keeps its value. Where the write fails, the command reports the move, says the ref is not written, and prints git's own undo line.
- **A move git does not make.** The command says "nothing moved" only for its own checks, which run before git is asked. A checkout that does not land is reported in git's words with the commit checked out. The command does not judge what git changed before it stopped, and moves nothing back. Three builds of such a judgment each reported "nothing moved" for a case where a file had changed.

Replace refs are ignored by every operation of the git module. The rewind and the changed-path read separate revisions from paths, so a tracked file named like a revision stops neither.

When the rewind removes its own command file, the printed undo is the same checkout as a plain git command.

## Consequences

**Positive**

- No file outside a commit is overwritten, by git's rule and not by a prediction.
- The module holds no path logic of its own beyond the writability test. The first build's overwrite prediction, its record type and three tests are gone.
- The scanner finding for a hard reset leaves the plugins.

**Negative**

- A project gains two files under `scripts/agent-team/`, the command and its suite.
- The backup is one ref. A second rewind replaces it, and the first undo line is then refused. Linked worktrees share it.
- The skill's recovery from a failed pick types one discard, `git restore` from HEAD. It drops only the picks of that step, because the rewind left the tracked files clean.
- A history grafted with replace refs is read as its commits record it, by every engine.
- The checks and the move are separate git commands. A file or a commit written between them is not seen.
- The writability test sees file permissions and a sandbox that answers the access call. A file a sandbox denies by name is seen only once it exists.
- After a move git does not make, the reader decides from git's words and `git status` whether to run again. The skill names the one case that is safe to retry.
- A commit a pre-set backup ref names is accepted as a target. Setting it needs a write into `.git`.
- At the root, the picks and commits after the rewind write the same sandbox-denied folders, so all of step 6 runs outside the sandbox for such a range.

## Implementation

- `scripts/agent-team/gitcall.py`: `rewind_unpublished_commits` and its checks; the environment sets `GIT_NO_REPLACE_OBJECTS=1`.
- `scripts/agent-team/rewind_unpublished_commits.py`: the command. It is its own file because the scaffolded Vibe configuration pre-approves the change-set command's prefix, and the read-only reviewers may run that command.
- `harness/core/.claude/skills/prepare-ship/SKILL.md`: step 6 calls the command and names its three outcomes; the skill types no `git reset`.
- `.claude/skills/prepare-ship/SKILL.md`: the root's path to the command, and where step 6 runs.

## References

- [Prepare-ship rewinds through a guarded command](2026-12-12-prepare-ship-rewinds-through-a-guarded-command.md): the decision this record amends.
- [The decision log](2026-06-07-the-decision-log.md): a published record changes through a new record and its status line.
