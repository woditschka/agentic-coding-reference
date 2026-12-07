# A Release Scans Its Plugins First

**Status:** Accepted

## Context

Each plugin ships an account of one SkillSpector scan: figures in `SECURITY.md` and reasons in `.skillspector-baseline.yaml` ([ADR](2026-12-07-a-scanner-finding-is-fixed-or-explained.md)). Nothing reruns the scan when a plugin's content changes.

The first change after that record showed the gap. A new skill file and a sixth hook raised the generic plugin from 42 to 43 findings. Under the shipped baseline a second finding stayed open, and the score moved from 9 to 32. The shipped figures still stated the old scan. A party that scans before it installs would have met a finding the plugin's own account does not mention.

The scanner has two stages. The static stage runs on the machine, needs no network, and gives the same result twice. The model stage sends each file to a model. It reaches Claude through the `claude` CLI and its login, started with no tools and no settings. It costs model usage, and two runs can differ.

The battery carries no third-party tool and opens no connection, so the scan cannot be one of its steps.

## Options Considered

1. **A lane of `/audit-harness`.** The audit judges a change against the harness's own bar and never edits. A scan measures the packaged plugins against an outside tool, needs that tool installed, and ends in edits to the baseline and the figures.
2. **A battery step.** It would make every push depend on a tool the battery does not ship and on that tool's version.
3. **A root skill of its own, required before a release.** The scan has its own preconditions and its own outputs, and a release is the moment a plugin reaches a party that may scan it.

## Decision

Option 3.

- **`/scan-plugins`** runs the static stage on each plugin, plain and under the shipped baseline, and compares the sum with a recorded scan.
- **The recorded scan** is `harness/marketplace/scan-record.json`: per plugin, each finding as rule and file with its count, the score and advice of both scans, and the files inspected in part. `harness/scan-record.py` sums the reports, prints each difference, and writes the record on request. It never runs the scanner.
- **A difference is closed by the earlier rule.** A defect is fixed at the source. A capability gets a reason in the shipped baseline. The record and the `SECURITY.md` figures are written after the owner's yes.
- **A release waits for it.** `/release-version` requires a static scan with no difference from the record on the tree to be released.
- **The model stage is asked for, read, and never counted.** It runs through the `claude` CLI on a named model, `claude-opus-5-5` unless another is given. Its findings beyond the static stage are reported with the model, the scanner version and the date. They do not enter the record and do not block a release.
- **`/audit-harness full` names the skill** when a range changes what a plugin ships, as the step that follows the audit.

## Consequences

**Positive**

- A release ships figures and reasons that match its content.
- A new finding is read by the owner before an installing party meets it.
- The comparison is deterministic: rule, file and count, without line numbers, so an edit above a finding is no difference.

**Negative**

- A release needs SkillSpector on the releasing machine. A machine without it stops, and the owner decides whether the cut goes on.
- The record is bound to one scanner version. A scanner upgrade shows as differences across every plugin and is read once.
- The gate is the release skill's text, not a script: `release-version.sh` does not check the record.
- The model stage's result is not reproducible, so nothing shipped states it.

## Not Decided

- An account of the model stage in `SECURITY.md`. It waits for a first run and its findings.
