# An Upgrade Moves One Minor Line at a Time

**Status:** Accepted (the count of minor lines replaced by a promised time, by [2026-12-17](2026-12-17-the-upgrade-floor-moves-by-decision.md))

## Context

Every release carries aids for projects that upgrade from an earlier one. `setup.sh` warns about a marketplace name retired before v0.2.0, and the doctor repeats the warning. `harness/retired-paths.txt` lists every runtime path the harness once produced: 115 entries, back to the first engine layout. The materialize decision kept that list cumulative on purpose, because "a consumer skipping versions needs the union" ([ADR 2026-06-11](2026-06-11-materialize.md), option 5).

No rule says when an aid may go. Each one is code or data that every later release ships, tests, and explains. The number grows with every rename and every layout change, and v0.6.1 added two more.

The version number is the owner's choice at each cut. v0.6.1 carries a renamed skill and a moved engine directory, where the release skill computed v0.7.0. A rule that ties migrations to the kind of bump would not survive that freedom.

A project records the release date of its installed harness in the first line of its rules file: `AGENTS.md`, or `CLAUDE.md` for an install older than v0.5.0. Both install paths write it after their verification passes. It records no version.

## Options Considered

1. **Keep every aid for every release.** Rejected: the cost has no bound, and the oldest aid serves installs from before v0.2.0, released 2026-08-01.
2. **Remove an aid when it looks old.** Rejected: the removal is a judgment at each release, and a consumer cannot know in advance which upgrades still work.
3. **Support the last N releases.** Rejected: a week with three patch releases would close the window on a project one month behind.
4. **Allow a migration only on a minor bump.** Rejected: it takes the choice of the version number from the owner.
5. **Make an older install step through every line between.** Rejected as the only way: it depends on each old release still installing with current tools. Claude Code 2.1.337 reserved `/ship` and stopped loading a skill that v0.6.0 ships.
6. **Support upgrades from the current and the previous minor line, and offer an older install a fresh one.** Chosen.

## Decision

**A release upgrades a project from any release of its own minor line or of the line before. An older install is not migrated; it is offered a fresh install.**

- **The window counts lines, not content.** A patch release may carry a migration. v0.7.x upgrades any v0.6.x and any v0.7.x install, whatever each of those releases changed.
- **An aid has a removal point.** An aid introduced in line N serves installs up to its own release. It is removed at the first release of line N+2. The fold of a legacy `CLAUDE.md` arrived in v0.5.0 and leaves at v0.7.0. The cleanup of the former engine layout arrived in v0.6.1 and leaves at v0.8.0.
- **A minor bump closes the window.** Staying on a line keeps both lines supported. The bump is the owner's statement that the line before last is no longer carried.
- **Each release ships its floor.** The floor is the date and the name of the first release of the previous line. For the 0.6 line it is v0.5.0, 2026-11-26.
- **The install compares the stamp with the floor.** `harness/materialize.py` and the marketplace `setup.sh` read the date in the project's rules file before the first write. A date before the floor stops the script before that write, with exit code 3. So does a rules file with no readable date beside an installed runtime. The message names the installed date, the floor, and `--fresh`. The preview stops the same way.
- **The skills make the offer.** `/materialize` and `marketplace-setup` show the message, ask once, and run the fresh install after a yes.
- **A project with no rules file, or with no stamp and no runtime, is a first install.** Nothing is asked.
- **A fresh install replaces the runtime and migrates nothing.** `--fresh` treats the project as a first install. The doctor then reports what the project-owned files lack.
- **The agent assists where no aid exists.** Files the skipped lines retired show as unclassified extras. The skill reads each one, says whether it looks like a former harness file, and proposes removals. It compares each brief with its current template and proposes the changes. Nothing is removed or rewritten without a yes.
- **The retired-paths manifest holds the window.** Each section names the release its paths retired after. The release script removes the sections older than the floor at the first release of a line, and the battery fails on one that stays.
- **The battery holds the floor to the tags.** The floor file must name the first tag of the minor line before the current version, with that tag's release date.
- **Stepping stays possible and is not promised.** A project may install the newest tag of each line between, and so receive each line's aids. No release guarantees that an older one still installs.

## Consequences

**Positive**

- The migration code a release carries is bounded by two lines of history.
- A consumer can read from a version number alone whether an upgrade is supported.
- The manifest for the 0.6 line keeps the two sections retired after v0.6.0, 88 entries, and drops the other 27.
- A jump stops before the first write and offers a way forward, where it left unexplained orphans before.
- No release has to keep an older release installable.

**Negative**

- A project older than the window gets no mechanical cleanup. Its leftovers are classified by a model's judgment, which costs tokens and can be wrong; the yes before each removal is the check.
- The stamp is a date. Two releases of different lines cut on one day cannot be told apart, and the install accepts the older one.
- A project that holds a runtime and no rules file passes the check, whatever its age.
- A project that edited its stamp is offered a fresh install it may not need. Accepting it costs one runtime replacement.
- While the owner stays on one line, the aids of that line and the one before accumulate. The bound is two lines, not a count.
- The reasoning of the materialize decision's option 5 no longer holds: the manifest serves the window, not every skipped version.

## Implementation

- `harness/UPGRADE-FLOOR`: the floor's date and release name, written by `harness/release-version.sh` at the first release of a line.
- `harness/upgrade_floor.py`: the comparison, imported by `harness/materialize.py` and bundled in each plugin for `setup.sh`; both gain `--fresh`.
- `.claude/skills/materialize/SKILL.md`, `harness/marketplace/setup-skill.md`: the offer, its one question, and the assisted cleanup.
- `harness/retired_paths.py`, `harness/retired-paths.txt`: the `trim` verb and the sections removed below the floor; the battery's retired-paths step fails on a stale section and on a floor the tags contradict.
- `harness/marketplace/setup.sh`, `harness/core/scripts/agent-team/doctor.py`: the pre-v0.2.0 marketplace advisory and the `legacy-keys` check removed.
- `docs/adoption-guide.md` § The upgrade window: the rule, the message an older install sees, and both ways forward. The README, the plugin readme and the project contract point there. Upgrade notes older than the floor are removed from the guide and the setup skill.
- `CHANGELOG.md`, `harness/changelog.py`: every release with its date and what it asks of a project, so a project maps its stamp to a release. `harness/release-version.sh` refuses a cut without notes and stamps them; the battery holds the newest section to the stamps.
- `.claude/skills/release-version/SKILL.md`: the first release of a line names the aids that leave with it.

## References

- [2026-06-11-materialize](2026-06-11-materialize.md) — the cumulative retired-paths manifest this decision bounds
- [2026-06-14-distribution-channels](2026-06-14-distribution-channels.md) — the lockstep version and the tags a project steps through
- [2026-06-12-docs-as-harness-project-api](2026-06-12-docs-as-harness-project-api.md) — the `AGENTS.md` stamp the install reads
- [2026-07-12-resilience-first-improvement-doctrine](2026-07-12-resilience-first-improvement-doctrine.md) — why the rule is a check in the install and not a paragraph in the guide
