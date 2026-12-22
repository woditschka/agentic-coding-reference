# A Release Scans Its Plugins First

**Status:** Accepted (the record is held to digests kept before the scan, not to file times, by [2026-12-20](2026-12-20-a-scan-is-held-to-digests-kept-before-it.md); the scan also reads both generated branch trees, by [2026-12-21](2026-12-21-each-generated-branch-carries-its-scan-reasons.md))

> Amendment 2026-12-20 ([a scan is held to digests kept before it](2026-12-20-a-scan-is-held-to-digests-kept-before-it.md)): the record is no longer refused by file time. `--begin` keeps each plugin's digest before the scan. `--write` refuses reports with no digests kept before them, and a plugin whose digest differs. The record, the comparison and the release gate stand.

> Amendment 2026-12-21 ([each generated branch carries its scan reasons](2026-12-21-each-generated-branch-carries-its-scan-reasons.md)): the scan reads five folders, the three plugins and the trees of the branches `marketplace` and `agent-team`. The record holds a result for each, and the release gate compares all five.

## Context

Each plugin ships an account of one SkillSpector scan: figures in `SECURITY.md` and reasons in `.skillspector-baseline.yaml` ([ADR](2026-12-07-a-scanner-finding-is-fixed-or-explained.md)). Nothing reruns the scan when a plugin's content changes.

The first change after that record showed the gap. A new skill file raised the generic plugin from 42 to 43 findings. Under the shipped baseline a second finding stayed open, and the score moved from 9 to 32. The shipped figures still stated the old scan. A party that scans before it installs would have met a finding the plugin's own account does not mention.

The scanner has two stages. The static stage runs on the machine, needs no network, and gives the same result twice. The model stage sends each file to a model. It reaches Claude through the `claude` CLI and its login, started with no tools and no settings. It costs model usage, and two runs can differ.

The battery carries no third-party tool and opens no connection, so the scan cannot be one of its steps.

## Options Considered

1. **A lane of `/audit-harness`.** The audit judges a change against the harness's own bar and never edits. A scan measures the packaged plugins against an outside tool, needs that tool installed, and ends in edits to the baseline and the figures.
2. **A battery step.** It would make every push depend on a tool the battery does not ship and on that tool's version.
3. **A CI job.** The scanner needs its own Python line with a native build and changes almost daily. The model stage cannot run there without a provider key.
4. **A root skill of its own, required before a release.** The scan has its own preconditions and its own outputs, and a release is the moment a plugin reaches a party that may scan it.

## Decision

Option 4.

- **The scan runs locally and its result is committed.** No CI job runs the scanner. The release script and the battery check the committed record.

- **`/scan-plugins`** runs the static stage on each plugin, plain and under the shipped baseline, and compares the sum with a recorded scan.
- **The recorded scan** is `harness/marketplace/scan-record.json`: per plugin, each finding as rule and file with its count, the count per severity, the score and advice of both scans, and the path of each file inspected in part. `harness/scan-record.py` sums the reports, prints each difference, and writes the record on request. It never runs the scanner.
- **A difference is closed by the earlier rule.** A defect is fixed at the source. A capability gets a reason in the shipped baseline. The record and the `SECURITY.md` figures are written after the owner's yes.
- **The battery holds the account to the record.** A suite reads the record and fails when a stated figure differs: the finding counts, the severities, the scanner version, the result under the baseline, the files inspected in part, and the adoption guide's table. It also fails when the hook counts in `SECURITY.md` differ from the registered hooks. It needs no scanner. The top score of 100 in the prose is not checked.
- **A release waits for it.** The record holds one digest per plugin, over every file but the five a release writes: the version, its date, the plugin manifest, the retired-paths list and the upgrade floor. A symlink counts by its target and is never followed. The record is refused when a plugin file is newer than its reports. `release-version.sh` refuses a cut when a plugin on disk differs from its digest. `/release-version` runs the scan first where the session has not.
- **The model stage is asked for, read, and never counted.** It runs through the `claude` CLI on a named model, `claude-opus-5-5` unless another is given. Its findings beyond the static stage are reported with the model, the scanner version and the date. They do not enter the record and do not block a release.
- **`/audit-harness full` names the skill** when a range changes what a plugin ships, as the step that follows the audit.

## Consequences

**Positive**

- A release ships figures and reasons that match its content.
- A new finding is read by the owner before an installing party meets it.
- The comparison is deterministic: rule, file and count, without line numbers, so an edit above a finding is no difference.

**Negative**

- A release needs SkillSpector on the releasing machine. The script refuses a cut whose plugins differ from the record, a new record needs a scan, and no override exists. Nearly every harness change alters a plugin.
- The record is bound to one scanner version. A scanner upgrade shows as differences across every plugin and is read once.
- The script proves that the record was written for these plugin files. It cannot prove that the differences were read before the record was written: that rests on the owner's yes.
- A plugin change that alters no finding still needs a scan and a record commit before the cut.
- The cut itself appends to `retired-paths.txt` and may move `UPGRADE-FLOOR`, both plugin files, after the check. The digest leaves them out, so a finding such a write adds shows at the next scan. A line added to `retired-paths.txt` by hand after the scan passes too; the pruner deletes inside the engine directories alone. The plugin manifest counts without its `version` key.
- A corrected figure in `SECURITY.md` changes the plugin, so it takes a second scan and record.
- The digest reads the plugin folders on disk, not git. It leaves out `.DS_Store` and `__pycache__`; another stray file fails the check without being named.
- The comparison keys a finding on rule, file and count. A sentence replaced by another that matches the same rule in the same file is no difference.
- The model stage's result is not reproducible, so nothing shipped states it.

## Not Decided

- An account of the model stage in `SECURITY.md`. It waits for a first run and its findings.

## Amendment 2026-12-21: The Model Stage Defaults to Claude Opus 5.6

The model stage runs on `claude-opus-5-6` unless another model is given. Claude Opus 5.6 released on 2026-12-21 at the Opus 5.5 rate. The stage's findings are read and never counted, so the scan record does not depend on the model.
