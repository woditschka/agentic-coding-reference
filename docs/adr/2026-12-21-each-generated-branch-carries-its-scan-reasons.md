# Each Generated Branch Carries Its Scan Reasons

**Status:** Accepted

## Context

Each plugin ships the reason for every scanner finding in a `.skillspector-baseline.yaml` ([2026-12-07](2026-12-07-a-scanner-finding-is-fixed-or-explained.md)). A team installs from one of two generated branches, `marketplace` or `agent-team` ([2026-12-17](2026-12-17-the-plugins-leave-main.md)), and may scan the checkout it got.

SkillSpector 2.13.9 reads a baseline only at the root of the folder it scans. Two scans on 2026-12-21 showed what that leaves open:

| Scanned folder | Findings | Open under `--use-shipped-baseline` |
|---|---|---|
| The `marketplace` branch, three plugin baselines, none at the root | 135 | 135 |
| The `agent-team` branch, no baseline | 219 | 219 |

The `agent-team` branch holds the same engines, hooks and skills as a plugin, under other paths. It also holds the installer and the test suites, which no plugin ships. The release scan read neither branch.

## Options Considered

1. **Document that a plugin folder is the unit to scan.** Rejected: a team that clones `agent-team` has no plugin folder, and a scan of the checkout is the obvious first step.
2. **Write the branch reasons by hand, a second list.** Rejected: 42 entries would restate a plugin reason word for word, and two lists drift.
3. **Render each branch's baseline from the plugin reasons, add the reasons for what the branch alone holds, and scan the branch trees at each release.** Chosen.

## Decision

**Each generated branch carries one `.skillspector-baseline.yaml` at its root, and the release scan reads both branch trees beside the three plugins.**

- **`marketplace`.** The packager writes the root file: each plugin's entries, with the path under `plugins/<plugin>/`. `release-branch.sh` adds it to the branch.
- **`agent-team`.** `release-branch.sh` runs the release's `render-branch-baseline.py` on the files of the tree it builds, and adds the output at the root. A plugin reason is reused for each branch file that ends in the entry's path and holds its text. No reason is hand-written in two sources.
- **Branch-only reasons.** `harness/agent-team-branch/skillspector-baseline.toml` holds the entries for the installer, the suites, and the hooks of the other tools. The render fails on an entry no branch file holds.
- **No built baseline is committed on `main`.** `main` holds the two reason files and the scan record. Each branch file is written when its tree is built, for a release and for an export alike.
- **The scan reads what a release would ship.** `release-branch.sh export <branch> <folder>` writes the tree the branch would get from the checked-out commit, and moves no ref. `/scan-plugins` scans both exports, plain and under the baseline.
- **The record holds five results.** `scan-record.json` gains a `branches` section in the shape of `plugins`. `release-version.sh` exports both branches and refuses a cut when one differs from its recorded digest.
- **A branch's digest leaves the release's stamps out.** The version files, `retired-paths.txt` and `UPGRADE-FLOOR` are not counted. The version reads as one fixed word in the branch README and the manifests. A release that changes no carried file needs no new scan.
- **The cut compares twice.** Once at the commit it starts from, and once on the staged tree after its own propagation. A file rendered during the cut that the scan never read reverts the cut.

## Consequences

**Positive**

- A scan of either checkout under `--use-shipped-baseline` leaves no finding open: 135 of 135 and 219 of 219 carry a reason.
- A new finding in the installer or a suite stops the next release scan, where before no scan read those files.
- A reason edited for a plugin reaches the branch at the next build of its tree.

**Negative**

- **An entry for a suite folder covers every file of the suite.** A new process call in a test changes a finding's count, which the comparison reports, and takes the folder's reason unread. The suites run in temporary folders, and an install runs them only on the copy channel. Per-file entries would number 60 over 29 suite files, most with one repeated sentence.
- **A changed reason shows on `main` as a source edit only.** The built file is read in an exported tree and by the scan, not in a commit's diff. A stale branch-only entry fails the next build of the tree: in the branch suite, in an export, and at the cut.
- **The scan reads the tree before the release stamps it.** The version files, `retired-paths.txt` and the version in the branch README differ in the shipped commit. A finding a release adds through the retirement list shows first in the next scan.
- **A scan now takes five folders.** On 2026-12-21 one static scan took 73 seconds per plugin, 165 for the `agent-team` tree and 217 for the `marketplace` tree. The ten scans of a release took 20 minutes, where the six plugin scans took seven.
- **Reasons the branch shares with a plugin are worded for both.** They no longer say "this plugin".
- **A reused plugin path states a dot as `?`.** The scanner reports the path of a skill file or a tool's folder in the baseline itself; the wildcard keeps a plain scan free of findings there.

## Implementation

- `harness/scan_baseline.py`: reading, matching and rendering entries, shared by the packager and the renderer.
- `harness/package-marketplace.py`: `_render_branch_scan_baseline`.
- `harness/render-branch-baseline.py` and `harness/agent-team-branch/skillspector-baseline.toml`.
- `harness/release-branch.sh`: `export`, the root baseline in `add_built_plugins`, and `add_rendered_baseline`.
- `harness/scan-record.py`: `branch_digest`, the `branches` section, and `--scanned` over both kinds.
- `harness/release-version.sh`: `as_scanned`, at the starting commit and on the staged tree.
- `.claude/skills/scan-plugins/SKILL.md`: the export step and the five scans.

## References

- [2026-12-07-a-scanner-finding-is-fixed-or-explained](2026-12-07-a-scanner-finding-is-fixed-or-explained.md) — the rule each entry follows
- [2026-12-07-a-release-scans-its-plugins-first](2026-12-07-a-release-scans-its-plugins-first.md) — the record this decision extends
- [2026-12-17-the-plugins-leave-main](2026-12-17-the-plugins-leave-main.md) — the two generated branches
- [2026-12-20-a-scan-is-held-to-digests-kept-before-it](2026-12-20-a-scan-is-held-to-digests-kept-before-it.md) — the kept digests, which now cover the exports
