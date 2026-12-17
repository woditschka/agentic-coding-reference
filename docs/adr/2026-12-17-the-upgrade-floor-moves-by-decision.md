# The Upgrade Floor Moves by Decision

**Status:** Accepted

## Context

The upgrade window counted minor lines: a release upgraded an install of its own line or of the line before ([2026-12-06](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md)). The first release of a line moved the floor and removed the aids below it.

Three facts speak against counting lines.

- **Lines have no steady length.** v0.4.0 shipped on 2026-09-11, v0.5.0 on 2026-11-26 and v0.6.0 on 2026-11-30. A project could leave the window within weeks.
- **The floor of v0.5.0 left out the projects the rename serves.** v0.5.0 brought `AGENTS.md`, so each project that still holds a `CLAUDE.md` is older. It was stopped and offered a fresh install, whose message did not say that it renames the file.
- **The aids cost little.** The rules-file migration is one script of 511 lines. Back to v0.2.0 the retired-paths manifest gains three sections with 14 paths.

## Options Considered

1. **Keep the count of lines.** Rejected: the next minor release would remove the `CLAUDE.md` migration three weeks after it shipped.
2. **Count more lines, such as five.** Rejected: the length of a line varies from four days to eleven weeks, so any count expires at an unplanned time.
3. **Promise a time, and move the floor by decision.** Chosen. Kubernetes promises time as well: about 14 months of support for each minor release.

## Decision

**A release upgrades a project from v0.2.0 or later, at least until 2027-06-30. After that the floor moves only when the owner decides it.**

- **The version number plays no part.** A minor release moves nothing and removes no aid.
- **Every release is upgraded for at least six months after it came out.** A new floor is itself at least six months old.
- **A move is announced.** The changelog of an earlier release names the new floor.
- **A move is a commit of its own.** It edits `harness/UPGRADE-FLOOR`, trims the manifest and removes the aids that serve no supported release.
- **v0.2.0 is the floor because it is where the names of today begin.** An older install may register the plugin under a marketplace name that no longer exists, and the code that warned about it is gone.
- **The fresh install stays the offer below the floor.** Its message says that it renames a `CLAUDE.md`.
- **The battery holds the promise.** It fails on a floor above v0.2.0 up to 2027-06-30, and on a floor younger than six months after that.

## Consequences

**Positive**

- A project upgraded twice a year stays inside the window.
- A project with a `CLAUDE.md` from v0.2.0 or later is renamed by the ordinary upgrade.
- The owner picks a version number for what it says, with no cost to older projects.

**Negative**

- Aids accumulate until the owner moves the floor. Nothing reminds the owner of it.
- A project-owned file from an old release can lack what the doctor asks for, and each finding names its edit. A project from v0.3.0 or v0.4.0 ends with one, on its `[gate]` verbs. A v0.2.0 project on the marketplace channel ends with four.
- A project whose layout declares `junie` drops the name by hand before the upgrade runs.
- The skill `security-review`, shipped up to v0.2.4, is not in the manifest, because a project may have its own skill of that name. An old copy is listed for classification, and its removal is asked.

## Implementation

- `harness/UPGRADE-FLOOR`, `harness/retired-paths.txt`: v0.2.0, and the paths retired since.
- `harness/release-version.sh`: no longer moves the floor or trims the manifest.
- `harness/verify_harness/checks/sync.py`: `floor_problem`, the promise as a check.
- `harness/tests/test_upgrade_from_release.py`: upgrades from v0.2.0, v0.4.13 and v0.5.0 on each stack, and the stop below the floor.
- `docs/adoption-guide.md` § The upgrade window: the promise.

## References

- [2026-12-06-an-upgrade-moves-one-minor-line-at-a-time](2026-12-06-an-upgrade-moves-one-minor-line-at-a-time.md) — the window this decision keeps, and the count of lines it replaces
- [2026-11-24-agents-md-as-the-rules-file](2026-11-24-agents-md-as-the-rules-file.md) — the rename the older installs still need
