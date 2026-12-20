# A Scan Is Held to Digests Kept Before It

**Status:** Accepted

## Context

The scan record is written only for the plugins the scanner read ([2026-12-07](2026-12-07-a-release-scans-its-plugins-first.md)). That decision held the rule by file time: the record was refused when a plugin file was newer than its reports.

A code review on 2026-12-20 showed that the time says nothing. The packager copies each file with `copy2`, which keeps the time of the source. A plugin built again after its scan can hold only files older than the reports.

The sequence that passed: build, edit a source file, scan the stale build, build again, write the record. The record then held the digest of the new build beside the findings of the old one. `release-version.sh` accepted it, since it compares that digest alone.

## Options Considered

1. **Compare with the time of the build.** Rejected: the build leaves no time of its own, and a clock is the kind of evidence that just failed.
2. **Keep the digests at the first sum after the scan.** Rejected: a build between the scan and that sum is still not seen.
3. **Keep the digests before the scan starts, and write the record only from reports that follow them.** Chosen.

## Decision

**`scan-record.py <reports> --begin` keeps one digest per built plugin beside the reports, and `--write` records only reports written after it.**

- **The digest is the record's own.** It covers every file of the plugin but the ones a release writes, so the kept value and the recorded value compare directly.
- **`--write` refuses three cases.** No digests are kept. The digests are newer than a report. A plugin's digest differs from the kept one.
- **A comparison says so earlier.** Without `--write`, a plugin that changed after the scan began prints as a difference and the exit code is 1.
- **`/scan-plugins` runs `--begin` first.** It runs again before every repeat of the scan.
- **One file time is still read.** The kept digests must be no newer than the oldest report. Both files are written by the scan's own steps, minutes apart, and never copied.

## Consequences

**Positive**

- A record can no longer pair one build's digest with another build's findings, wherever the build falls between the steps.
- The rule no longer depends on how the packager copies a file.

**Negative**

- Reports made without `--begin` cannot be recorded; the plugins are scanned again.
- A plugin changed and changed back between `--begin` and `--write` is recorded, since both digests are equal. The scanner may have read the state in between.

## Implementation

- `harness/scan-record.py`: `keep_digests`, `digests_at_scan`, and the refusals in `_write`.
- `harness/tests/test_scan_record.py`: a build between the scan and the first sum, reports without kept digests, digests kept after the reports.
- `.claude/skills/scan-plugins/SKILL.md` step 2: `--begin` before the scans.

## References

- [2026-12-07-a-release-scans-its-plugins-first](2026-12-07-a-release-scans-its-plugins-first.md) — the record, and the file-time rule this decision replaces
- [2026-12-17-the-plugins-leave-main](2026-12-17-the-plugins-leave-main.md) — the build under `.scratch/marketplace/` that the digests are taken from
