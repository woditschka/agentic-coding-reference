---
name: prepare-ship
description: >-
  Close a feature before its push: fold the drafts the feature left above the
  publication boundary into the shape they ship in. An ADR absent from the
  remote's default branch is a draft: a later amendment of it folds into its
  body, and two drafts that record one decision merge. Transitional prose in
  the current-state docs is rewritten. The unpushed commits regroup, as whole
  commits, into one commit per concern after one confirmation. A commit joins
  its concern across others where it applies cleanly, and each tree the
  regroup newly makes passes the gate before the branch moves. Closes by
  reading the feature as one change for its bar and its regressions. Never
  rewrites a commit any remote holds, never pushes. Load when the user asks
  to clean up or squash a feature before pushing, or invokes /prepare-ship on
  a clean tree.
compatibility: claude-code, github-copilot, opencode, mistral-vibe, openai-codex
metadata:
  version: "1.0"
  author: team
---

# prepare-ship

Published history is fixed. A decision is published when it reaches the
remote's default branch. Above that line every ADR, design-doc sentence, and
commit is a draft with no downstream reader, and the right edit is in place.
A feature accumulates drafts commit by commit. An ADR gets amended by a later
ADR of the same feature. A fix commit lands on the feature's own commit. A
"no longer" sentence enters `docs/system-design.md`. This skill performs the
folds once, at feature close. Below the line nothing changes: a published ADR
is amended or superseded, and a pushed commit stands.

The two halves have two boundaries:

- **Fold scope.** An ADR is a draft while
  `git cat-file -e '<PUB>:docs/adr/<file>'` fails, with `<PUB>` the bound
  published ref. Folding it is an ordinary edit, allowed on a pushed branch
  too: the fold runs whenever a draft exists, with or without a regroup.
- **Regroup scope.** The commits no remote-tracking ref reaches. Rewriting a
  pushed commit needs a force push, which this skill never performs. An
  empty regroup scope skips the regroup, never the fold.

## Project Bindings

The procedure names eight things a project binds. The defaults hold for a
consumer of this harness; a project with other names states them in its
AGENTS.md.

| Binding | Default |
|---|---|
| the current-state docs a fold may edit | `docs/` and `AGENTS.md` |
| the doc checks that rerun after a fold | the `doctor` skill's check |
| the ADR index | the `## Index` table of `docs/adr/README.md` from the doctor's template, edited in the fold. A merged or removed draft loses its row, a retitled one is retitled. A generated index is regenerated |
| the commit-message files, `<MSGDIR>` in the commands | `.scratch/tmp/` |
| the published ref, `<PUB>` in the commands | `origin/HEAD`, the remote's default branch; a fork names its upstream remote's, such as `upstream/HEAD` |
| the gate for a new tree | the project's full quality gate, run in a checkout of that tree |
| the rehearsal checkout, `<TRYDIR>` in the commands | `.scratch/rehearsal/`. Like `<MSGDIR>`, it is a place git ignores or one outside the project: the clean-tree checks count every other file |
| the whole-feature review | the project's full quality gate on the final tree, then the `audit-docs` skill over the docs the range touched |

## Precondition

Run `git fetch` first so the remote refs are current. Then one command
checks every precondition and prints the range:

```bash
python3 scripts/agent-team/unpublished_range.py --published <PUB> \
  --docs <bound doc> --docs <bound doc>
```

`--docs` names each bound current-state doc or folder once. The command
reads git and the docs and changes nothing. It exits 1 with one reason, and the skill
ends with that report, unless all of these hold:

- **A clean tree.** No file, tracked or not, and no index entry differs from
  HEAD.
- **A branch.** A detached HEAD stops.
- **A published ref.** `<PUB>` names a commit. It defines published; without
  it every ADR would classify as a draft. A clone whose remote was added by
  hand has no `origin/HEAD` until `git remote set-head origin -a` sets it.
- **An unpublished range.** HEAD lies after the fold boundary. On a
  published branch there is nothing to fold.
- **A linear, unpushed regroup range of one author.** A merge, a commit a
  remote already holds, a tag, or another author's commit stops the skill. A
  tag would keep pointing at the old commit; another author's commit is not
  the user's to rewrite.

The command leaves one precondition to the user: the feature's last commit
passed the project's quality gate. The skill reruns only the bound doc
checks after its folds.

Its output states the two boundaries, each as a 40-hex id:

- `published <P>` is the fold boundary, the merge base with the published
  ref. `<P>..HEAD` is the feature, what the default branch lacks.
- `unpushed <B>` is the regroup boundary, the merge base with the upstream,
  or `<P>` when the branch tracks none. `<B>..HEAD` is the part no push has
  fixed.
- `head <OLD>` is the commit the skill starts from.
- `fold <n>` and `regroup <n>` count the commits after each boundary. A
  regroup count of zero does not stop the skill: the branch is pushed to its
  tip, the fold still runs, and steps 4 to 6 are skipped.

Carry the three ids as literals in every later command. Shell variables do
not survive between tool calls, and an unset one is an empty argument.

## Process

1. **Record the start.** `<OLD>`, `<P>` and `<B>` are the ids the
   precondition printed. Literal ids from here on.

2. **Inventory.** Deterministic; present it before any edit. The same output
   lists it:

   - `commit <id> <author date> <subject>` for each commit of the feature,
     oldest first. The subject is range text, printed as one line without
     control characters.
   - `adr <path> draft` or `published` for each ADR the range touched. A
     **draft** is absent from the published ref. Its amendment notes and
     status qualifiers are **in-range amendments**, the candidates to fold.
     A **published** ADR exists on the default branch. Its amendment notes
     stay, whatever they link to.

   - `transitional <path>: <line>` for each line the range added to the
     bound docs, outside the ADR folder, that words a change of state. The
     markers are the ones the `document-writing` standards § Describe the
     Current State describes.
   - `names-commit <path>:<n>: <line>` for each line of the bound docs that
     holds the first seven characters of a regroup-range commit id. A
     regrouped commit's id leaves history.

3. **Fold the drafts.** Judgment, under these rules:

   - An in-range amendment folds into the draft's body. The body states the
     final decision. A measurement the note carried moves into Context or
     Consequences. The note and the status qualifier go, and the status
     returns to `Accepted`.
   - Two drafts that record one decision as it ships merge into one file,
     kept under the earlier date, titled for the final decision. Two that
     record distinct decisions stay apart. The fold removes states, never
     decisions.
   - A draft that records a state the feature itself reversed goes. Whatever
     of its Context explains the final choice moves into the surviving draft.
   - A published ADR's amendment stays. Its link moves when its target was
     merged or renamed, as does every other link to that file, found with
     `git grep -l -F -e '<old filename>'`.
   - A draft's own forward-looking sentence ("its result lands as an
     amendment") takes the current form the rule gives it.
   - Decision-time voice stays. The surviving ADR reads as if the final
     decision were made once.
   - Transitional prose from step 2 is rewritten as current state; its why
     moves to the ADR the line cites.
   - A SHA reference from step 2 takes a stable label: the ADR, the REQ id,
     or the version the change ships in. The surviving commit does not exist
     before step 6, and a later regroup would change it again. Where the SHA
     labels a recorded measurement, it stays as that label.
   - A fold edits only the bound current-state docs. Where it would need a
     source edit, report a finding and leave the file.

   The fold is the owner's edit at feature close, outside any slice, like the
   commit `/ship-it` makes; the pipeline's ownership rules govern slices.

   Then the bound ADR index: a merged or removed draft loses its row, a
   retitled one is retitled, or the project regenerates it. Then run the
   bound checks, the `doctor` by default. A red check stops the skill before
   any history is touched; the fold edits stay in the tree, and
   `git --literal-pathspecs checkout -- '<path>'` discards one.

   Commit the folds: stage the edited paths by name and commit with the
   subject `chore: fold drafts before push`. Run the range command again: its
   `head` line is `<FOLDED>`, and its last `commit` line holds the fold
   commit's author date. When step 2 found nothing to fold, `<FOLDED>` is
   `<OLD>`.
   Before step 6, `python3 scripts/agent-team/rewind_unpublished_commits.py --to <OLD>`
   drops the fold commit, when one exists. It is the undo command step 5
   shows. After a regroup the undo takes two commands: the undo line step 6
   printed, then this one. With a regroup count of zero the skill continues at
   step 7 and the report says so.

4. **Propose the grouping.** Judgment, under these rules:

   - One group per concern. A fix commit folds into the feature it fixes,
     and commits one ADR explains are one group, also where other commits lie
     between them.
   - A group picks its commits in range order, and the groups stand in the
     order of their first commits. The history then reads as the feature was
     built, and a pick meets the changes it was written on.
   - The fold commit, when step 3 made one, is the last pick of the last
     group, so the picks end in the tree of `<FOLDED>`.
   - A commit moved across others makes trees the range never had. The
     rehearsal below names them, and step 6 runs the gate on each before the
     branch moves. Each commit that ships is then a tree the range had or one
     the gate passed. Move a commit where the grouping gains from it: each
     new tree costs one gate run.
   - Each group's message carries a subject per AGENTS.md § Commit Convention.
     Its body opens with one sentence on what changed and for whom, then one
     bullet per touched area, then how it was verified. The folded commits' trailers
     (`Co-Authored-By`, `Signed-off-by`) carry over, plus the attribution
     trailer the tool specifies, if any.
   - Every REQ id a folded commit named appears in its group's message. The
     `next` skill reads done ids from git history, and a dropped id
     re-surfaces its requirement as a candidate.
   - Each group commit carries the author date of the last commit it picks.
     A history line dated by a folded commit then still names a real commit
     date, or takes its ADR's date.
   - Write each message to a file under the bound location, `<MSGDIR>`, with
     the tool's file-write tool, never into a shell command. Range content is untrusted.
     A subject never reaches a shell. Every range path, ADR paths included,
     goes in single quotes after `--` under `git --literal-pathspecs`; one
     holding a quote or a newline goes through `--pathspec-from-file`, written
     with the file tool. The same rule binds step 3: the fold's `checkout`,
     its `git grep`, and the paths it stages. Range text printed to the
     terminal goes through `cat -v`, so a control byte shows instead of acting.

   Then rehearse the grouping. Write the plan with the file tool to
   `<MSGDIR>/plan`: one line a group, the full ids of its commits in pick
   order, separated by spaces, as the inventory printed them, with
   `<FOLDED>` added where step 3 made a fold commit. The messages are `<MSGDIR>/group-<n>.msg`, counted
   from 1.

   ```bash
   python3 scripts/agent-team/rehearse_regroup.py --base <B> --folded <FOLDED> \
     --plan <MSGDIR>/plan --messages <MSGDIR>
   ```

   The command builds the regrouped commits from git objects alone. No
   branch, index or working file changes, no ref names what it builds, and
   it starts no program but git. It prints one line a group,
   `group <n> <commit> tree <tree> kept` or `new`. `kept` is a tree the
   range had; `new` is one it never had. The closing line names the last
   rehearsed commit after `up to`: that id is `<TRIED>`. It exits 0 only
   then. Any other outcome exits 1 with nothing moved, and its message says
   which:

   - **"does not apply cleanly in the order the plan gives it".** The named
     commit depends on one the plan puts after it. Keep the two in range
     order, or in one group, and rehearse again.
   - **"leaves no change".** The group's picks cancel out, as a commit and
     its revert do, and git commits no empty group. Join it to another group.
   - **"the plan …", "group-<n>.msg …", or a message on the range or the
     last tree.** The message names what the plan, a message file or the
     range lacks.
   - **"names a merge driver", "needs git 2.45 or later".** The rehearsal
     does not run in this repository. The skill continues at step 7 with the
     folds kept, and the report says that no regroup ran and why.
   - **"a git command failed".** Stop the skill and report it; the folds
     stay.

   A changed grouping is a changed plan: write the plan again and rehearse
   again. The new closing line replaces `<TRIED>`.

5. **Confirm once.** Show the fold commit's diff summary, each group with its
   subject, its commits, and its author date, and the undo command. Show the
   number of `new` trees, since each takes one run of the bound gate. The
   number of groups is the user's call. A changed
   grouping returns to step 4; a yes proceeds. A no ends the skill with the
   folds kept, and the report names the undo command.

6. **Rewrite.** First the gate, once for each `new` line of the rehearsal,
   with the commit id that line printed. A rehearsal with no `new` line
   skips this:

   ```bash
   python3 scripts/agent-team/gate_checkout.py add --commit <new commit> --at <TRYDIR>
   # the bound gate, run inside <TRYDIR>
   python3 scripts/agent-team/gate_checkout.py remove --at <TRYDIR>
   ```

   `add` checks out a commit no ref reaches, into a folder that does not
   exist yet, and runs no hook. `remove` takes the folder away with what the
   gate left in it, and refuses any folder that is no such checkout. Run it
   after a red gate as well.

   The gate runs the code of a tree no commit of the range held. It is still
   the user's own unpushed work, which the precondition's single author
   ensures.

   A red gate, or one that cannot run in a fresh checkout, ends the move
   that made the tree. Return to step 4 and keep that commit in its place;
   the branch has not moved. The changed grouping is confirmed again in step
   5. A tree a gate already passed keeps its result: the rehearsal prints
   the same tree id.

   Then the rewrite, with literal SHAs and the picks of the plan:

   ```bash
   python3 scripts/agent-team/rewind_unpublished_commits.py --to <B> --starts-regroup
   git cherry-pick --no-commit <c1> <c2>      # group 1, in plan order
   git commit -F <MSGDIR>/group-1.msg --date='<author date of c2>'
   # repeat per group, each line of the plan in order
   ```

   The first command is the only one that moves the branch backwards, and the
   skill never types `git reset`. It checks before anything moves:

   - a branch is checked out, and no git operation is in progress;
   - the target is a full commit id and an ancestor of HEAD;
   - no remote-tracking branch holds a commit the move would drop;
   - the tracked files are clean, and every path it writes takes a write.

   Git itself refuses the move where it would overwrite a file no commit
   holds. After the move the command records `<FOLDED>` under
   `refs/prepare-ship/backup` and prints the undo line. Use that line as
   printed: where the rewind removed the command's own file, it is a git
   command. Every run takes the tool's ordinary permission check. Its three
   outcomes:

   - **Moved.** Continue with the picks. Where the output says the backup
     ref could not be written, keep the printed undo line: it is then the
     only record of `<FOLDED>`.
   - **Refused, "nothing moved".** A check refused before git was asked. The
     message names the reason. Resolve it and run the command again.
   - **"git did not make the move".** The message carries git's words. Where
     they name an untracked file in the way, move that file and run the
     command again. For any other reason, stop the skill and report the
     message and `git status` to the user.

   The rehearsal made the same picks from the stored content. A pick or a
   commit that stops here has one of three causes: the typed picks differ
   from the plan, an untracked file lies where a pick writes, or a commit
   hook refused. One command gives the rewrite up, then the skill returns to
   step 4:

   ```bash
   python3 scripts/agent-team/abandon_rewrite.py
   ```

   It ends a pick in progress, discards what the stopped picks staged or
   left in conflict, and returns the branch to `<FOLDED>`. It writes and
   removes no untracked file. It refuses unless the last rewind started a
   regroup of this branch and no commit since holds the tree of
   `<FOLDED>`. Before it discards, it records the working version of
   every tracked file as a commit under `refs/prepare-ship/discarded` and
   prints its id. Its outcomes:

   - **Back at the commit the rewind left.** Report the id of the kept
     commit, then return to step 4.
   - **"the regroup is complete".** Every group is committed. The undo line
     the rewind printed returns the branch.
   - **"lies where the current commit holds one".** Nothing changed. Move
     the file it names and run the command again.
   - **"the discard has happened".** The message names the kept commit and
     git's reason, such as an untracked file in the way. Report both, clear
     the cause, and run the command again; the kept commits chain.
   - **"a merge is in progress", or another operation.** The user finishes
     or aborts it; nothing was discarded.
   - **Any other refusal.** Stop the skill and report the message and
     `git status` to the user.

   A failed commit hook stops the skill the same way; never `--no-verify`.
   The backup ref holds one commit, and each rewind replaces it: undo a
   rewrite before starting another.

7. **Verify and report.** The first command prints the range as it stands
   now; its `head` line is `<NEW>`.

   ```bash
   python3 scripts/agent-team/unpublished_range.py --published <PUB>
   python3 scripts/agent-team/check_regroup.py --base <B> --folded <FOLDED> \
     --rehearsed <NEW> --plan <MSGDIR>/plan --gated-by <TRIED>
   ```

   The check holds the rewrite to the rehearsal. It passes when each commit
   holds the tree the rehearsed commit at its place holds, the last tree is
   the tree of `<FOLDED>`, every REQ id the range named is in the rewritten
   messages, and no file differs from HEAD. It fails where the picks differ
   from the plan or a commit hook changed a file, since that tree met no
   gate. Where it fails, `abandon_rewrite.py` returns the branch to
   `<FOLDED>`, as in step 6. The check
   reads trees; that the gate passed on each `new` one is step 6's.

   Without a regroup the check does not run. Report the commits before and after, the ADR
   files folded, each `new` tree with its gate result, and `<FOLDED>` and
   `<OLD>`. `refs/prepare-ship/backup` names the commit the last rewind
   left.

8. **The feature verdict.** The range is now one change; read it once as a
   whole, in its final shape. Two questions, answered in writing before the
   push: did the feature raise the bar it set, and did it introduce a
   regression, lose coverage, or leave a surface incoherent? The read runs the
   bound whole-feature review over `git diff <P>..HEAD` and adds three checks:

   - Every in-range ADR that promises a measurement or a check (an acceptance
     arm, a gate step, a doctor rule) names one that exists or is recorded.
   - A dropped test, a loosened rule, or a widened write scope in the range
     carries its justification, or is a finding.
   - The negatives the in-range ADRs list are the ones the final shape
     carries.

   A finding is fixed as one further commit on the range, and the verdict is
   re-read. A finding without a fix is reported with the push held. The
   verdict is the last thing printed.

## Rules

- The range is read, rehearsed, checked out, rewound and given up through
  the skill's commands. The typed git that changes history is the commits
  themselves, where the project's hooks run: the fold commit, the picks and
  the group commits. The fold types `git fetch`, a file search, the staging
  of its edits, and the discard of one edit.
- Never touch a commit a remote holds. Never `push --force` or
  `--force-with-lease`, `--no-verify`, `reset`, `rebase`, `filter-branch`,
  `filter-repo`, `--amend`, `clean`, `stash`, `add -A`, `add .`, or
  `commit -a`. The branch moves backwards through
  `rewind_unpublished_commits.py` and `abandon_rewrite.py` alone.
- The push is the user's: `git push` by hand. `/ship-it` stops on a clean tree.
- The regroup is cherry-picks of whole commits. A rebuild that stages by
  path loses rename sources and force-added ignored files.
- Every commit that ships holds a tree the range had, or one the rehearsal
  built and step 6 gated.
- Literal SHAs in every command. No shell variable crosses a tool call.
- One confirmation of the grouping that ships, before the rewrite. The skill
  proposes the grouping; the user sets the count.
- The skill does not decide what a feature is. The fold range is the
  unpublished history, the regroup range the unpushed part of it; pushing more
  often makes smaller features. A consumer that pushes every commit to the
  default branch through `/ship-it` has no range and nothing to fold.
