# A Regroup Is Rehearsed Before the Branch Moves

**Status:** Accepted

## Context

`/prepare-ship` regroups the unpushed commits into one commit per concern ([the decision log](2026-06-07-the-decision-log.md), the draft fold). A group was a contiguous run of commits in range order. The rule kept every intermediate tree one the range already had.

The rule leaves commits of one concern apart. A fix that lands two commits after its feature ships as a commit of its own, because another commit lies between them.

Lifting the rule raises two questions. A commit moved across others makes trees the range never had, so no gate has run on them. And a pick that does not apply stops the rewrite after the branch has moved, which the undo then has to repair.

The rewrite's writes also have a reader outside the project. A plugin ships the engines, and a scanner and a reviewer judge what they can do. `gitcall.py` documents two writing operations. The skill types the git commands that read the range, and the picks and commits of the rewrite, with the project's commit hooks on.

## Options Considered

1. **Keep contiguous groups.** Rejected: a concern split by an unrelated commit ships as two commits.
2. **Allow a move where the commits touch no common path.** Rejected: one changelog file is common to every commit that carries a changelog line. Disjoint paths also do not show that the new tree builds.
3. **Allow any move, and gate the final tree alone.** Rejected: every commit ships, and bisect lands on the ones no gate ran on.
4. **Run the whole rewrite through `gitcall.py`, the picks and commits included.** Rejected: the module turns git hooks off, so the commits that ship would skip the project's commit hooks.
5. **Add a command that gives a stopped rewrite up.** It would end the pick, discard what it staged and return the branch. Rejected: five review rounds each found a state in which it lost a file no commit held. A discard is safe only where someone knows what else lies in the tree, and [the guarded rewind](2026-12-12-prepare-ship-rewinds-through-a-guarded-command.md) rejected a wider command for that reason.
6. **Rehearse from git objects, gate each new tree, then rewrite as before.** Chosen.

## Decision

**A commit may join its concern's group across other commits. The regroup is first built from git objects with nothing moved, each tree it newly makes passes the gate, and the rewrite is then held to that rehearsal.**

- **One operation builds the rehearsal.** `gitcall.rehearsed_commits` picks each planned commit as a three-way merge against its own parent, through `git merge-tree`, and records each pick and each group through `git commit-tree`. It writes blob, tree and commit objects. No ref, index or working file changes, and no ref names what it writes.
- **The rehearsal starts no program.** A repository whose configuration names a merge driver is refused before an object is written. Content is merged as stored, with `merge.renormalize` off, so no filter runs. Attributes are read from the tree a pick lands on, never from a working file.
- **The plan is checked before an object is written.** It picks every range commit once and nothing else, and each group has a message file with text in it. Git is not given the message files.
- **A plan that cannot be committed ends the rehearsal.** A pick that does not apply cleanly is refused, and so is a group whose picks leave no change. The plan is changed and rehearsed again. The branch has not moved.
- **The rehearsal names each group's tree as kept or new.** A kept tree is one the range had. A new one takes one run of the project's gate, in a checkout of the rehearsed commit, before the branch moves. A red gate ends that move.
- **The gate runs in a checkout the module makes and removes.** `gitcall.add_gate_checkout` checks a rehearsed commit out into a new folder with no hook run. It accepts only a commit that carries the rehearsal's identity and that no ref reaches. `remove_gate_checkout` removes only a folder git lists as a detached worktree at such a commit.
- **The precondition and the inventory are one read-only command.** `unpublished_range.py` prints the two boundaries, each commit and each ADR touched, or the one reason the range cannot be regrouped. The typed git that changes history is the commits alone, where the project's hooks run.
- **A stopped rewrite stops the skill.** The skill discards nothing. It reports the stopped command, `git status`, and the undo line of the rewind, and the user clears the stopped pick.
- **The confirmation states the cost.** It shows the number of new trees, each one gate run.
- **The rewrite stays typed git.** The rewind command moves the branch back, and the picks and commits follow the plan with the project's hooks on, as before.
- **A check holds the rewrite to the rehearsal.** `check_regroup.py` passes when each rewritten commit holds the tree of the rehearsed commit at its place, every range commit is picked once, and the last tree equals the folded tip's. Every requirement id the range's messages named is in the rewritten ones. A commit hook that changes a file fails it, and so do picks that differ from the plan.
- **A group picks in range order, and the groups stand in the order of their first commits.** The history then reads as the feature was built.

## Consequences

**Positive**

- A fix ships inside the commit it fixes, whatever lies between them.
- Every commit that ships holds a tree the range had, or one the rehearsal built, which the check proves. Each new tree takes a gate run before the branch moves.
- A plan that cannot be picked or committed is found before the branch moves.
- The module gains two writing operations. The rehearsal writes objects no ref names and starts no program. The gate checkout makes one folder and removes only a worktree at a rehearsed commit.
- The skill no longer types the git commands of its precondition and inventory, which one command replaces, and it types no discard after a stopped pick. Each refusal of the new commands is a tested rule.

**Negative**

- The module holds four writing operations where it held two, and a reviewer of the plugin reads each. A project with unusual git habits meets a refusal in code where a typed command could be adapted.
- Each new tree costs one gate run. At the root that is about 10 minutes a tree.
- The rehearsal needs git 2.45 or later: `merge-tree` takes a merge base from 2.40, and lazy fetch is off from 2.45. It also refuses a repository with a merge driver configured. In both cases the fold ships and no regroup runs, the contiguous one included.
- The typed rewrite can still stop after the branch has moved: an untracked file lies where a pick writes, or a commit hook refuses. The skill stops there, and the user clears the stopped pick before the undo returns to the folded commit.
- The rehearsal merges content as stored. A project that sets `merge.renormalize`, or keeps attributes outside the tree, can see a typed pick differ from it. The check finds that after the branch has moved.
- A gate that commits inside its checkout leaves a folder the removal refuses. The user removes it.
- The gate runs in a fresh checkout. A gate that needs a file git ignores cannot judge a new tree, and that move is not made.
- The gate runs the code of a tree no commit of the range held. The range has one author, the user, which the skill's precondition checks.
- The checkout for the gate runs no hook, so a project whose gate relies on a `post-checkout` hook sees a tree without its effect. The project's filters run.
- The rehearsed objects stay in the object store until git prunes unreachable objects.
- A kept tree was gated when its commit was made, by the project's own discipline. The skill checks the gate at the last commit alone.
- The check reads trees from git. That the gate passed on each new tree is the skill's step, shown in its report, and no command verifies it.

## Implementation

- `harness/core/scripts/agent-team/gitcall.py`: `rehearsed_commits`, `add_gate_checkout`, `remove_gate_checkout`, and the range readers.
- `harness/core/scripts/agent-team/unpublished_range.py`, `rehearse_regroup.py`, `gate_checkout.py`, `check_regroup.py`: the four commands, each with its suite under `tests/`.
- `harness/core/.claude/skills/prepare-ship/SKILL.md`: the precondition, steps 1, 2 and 4 to 7, two bindings, the rule on the trees that ship.
- `.claude/skills/prepare-ship/SKILL.md`: the root's gate for a new tree and its rehearsal checkout.
- `harness/marketplace/plugin-security.md`, `docs/harness-system-design.md`: the two new writing operations.

## References

- [2026-06-07-the-decision-log](2026-06-07-the-decision-log.md) — the draft fold, whose contiguous groups this decision replaces
- [2026-12-12-prepare-ship-rewinds-through-a-guarded-command](2026-12-12-prepare-ship-rewinds-through-a-guarded-command.md) — the rewind the rewrite still starts with, and why the picks stay typed
- [2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing](2026-12-12-the-rewind-moves-by-a-checkout-that-overwrites-nothing.md) — the module's contract for an operation that writes, and the recovery this decision amends
