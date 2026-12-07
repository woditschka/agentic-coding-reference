# An Upgrade Carries a Project's Engine Changes Over

**Status:** Accepted

## Context

`/materialize` upgrades by complete replacement: every harness-owned file is overwritten with the new release's ([ADR 2026-06-11](2026-06-11-materialize.md)). A copy-channel project may change the engines and declare it with `suites = "committed"` ([ADR 2026-12-06](2026-12-06-a-copy-channel-project-chooses-whether-to-commit-the-suites.md)).

For that project an upgrade deleted its changes. The owner found them again in `git diff` and re-applied them by hand, against engines that had moved underneath.

## Options Considered

1. **Leave it to `git diff` and the owner.** Rejected: the diff after the install mixes the release's changes with the loss of the project's, and nothing separates them.
2. **A three-way merge by tool.** Rejected: a textual merge of a refactored engine produces conflicts or, worse, a clean merge that is wrong; the harness would ship a merge driver to maintain.
3. **Skip a changed file during the install.** Rejected: the project would keep an old engine beside new ones, and the engines are released as one set.
4. **Read the project's changes before the install, replace, and propose each change again on the new engines.** Chosen.

## Decision

**Under `suites = "committed"`, `/materialize` reads the project's own engine changes before it replaces the runtime, and proposes each one again afterwards.**

- **The baseline is the installed release.** The rules file names it by its date, and the tag of that date holds the files as they were installed. `harness/own_changes.py` lists every engine and hook file that differs from it and writes the installed form of each beside, for a diff.
- **The diff is shown before anything is replaced.** The owner sees what the project changed, file by file.
- **The install is unchanged.** It replaces every file and runs the suites of the new release.
- **Each change returns after its own yes.** The agent reads the new file, says whether the change applies as it was, needs adapting, or is no longer needed, and proposes the edit. A no leaves the release's file.
- **The suites run over the result.** The project's committed suites are the check on the carried changes.
- **An unreadable baseline stops for a question.** A rules file without a date, or a date no tag in the reference carries, is named, and the owner decides before the engines are overwritten.
- **A generic change is pointed at `/harvest`.** The carry-over keeps a project's change in the project; it does not move it upstream.

## Consequences

**Positive**

- An owner's changes survive an upgrade without a manual hunt through `git diff`.
- The project's change and the release's change are separated before they are mixed.
- No merge tool and no marker enters the project.

**Negative**

- Carrying a change over is a model's judgment. The suites and the yes before each change are its checks, and a change no suite covers can be carried over wrongly.
- The comparison needs the tag of the installed release in the reference clone. A shallow clone without tags leaves the changes to `git diff` and the owner.
- Two releases cut on one day share a date; the newer one is taken as the baseline.
- The rules file names a date, not a commit. An install from a commit after a release also lists what the harness changed up to that commit, and the report says so.
- A project that changed the engines and left the suites ignored gets no comparison: the key decides, not a detected edit.
- An upgrade of a project with many changes asks many questions.

## Implementation

- `harness/own_changes.py`: the baseline from the release tag, the list of differing files, and the installed form written for a diff; `harness/tests/test_own_changes.py`.
- `harness/confinement-policy.toml`: the helper's local `git` calls.
- `.claude/skills/materialize/SKILL.md`: the read before the install, and the carry-over with the suite run after it.
- `docs/adoption-guide.md`: the upgrade of a project that changed its engines.

## References

- [2026-06-11-materialize](2026-06-11-materialize.md): the complete replacement this decision keeps
- [2026-12-06-a-copy-channel-project-chooses-whether-to-commit-the-suites](2026-12-06-a-copy-channel-project-chooses-whether-to-commit-the-suites.md): the declaration that turns the carry-over on
- [2026-12-06-an-upgrade-moves-one-minor-line-at-a-time](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md): the window that keeps the baseline one minor line away at most
