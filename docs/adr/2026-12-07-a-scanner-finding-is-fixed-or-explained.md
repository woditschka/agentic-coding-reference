# A Scanner Finding Is Fixed or Explained

**Status:** Accepted (each generated branch carries the reasons at its root as well, by [2026-12-21](2026-12-21-each-generated-branch-carries-its-scan-reasons.md))

> Amendment 2026-12-21 ([each generated branch carries its scan reasons](2026-12-21-each-generated-branch-carries-its-scan-reasons.md)): the branches `marketplace` and `agent-team` each carry one `.skillspector-baseline.yaml` at their root, built from the same reasons. The rule for a finding stands.

## Context

A party that installs a plugin may scan it first. NVIDIA SkillSpector 2.13.9, in a static scan (`--no-llm`), rates each of the three plugins "do not install".

| Plugin | Findings | Critical | High | Score |
|---|---|---|---|---|
| `agent-team-generic` | 42 | 0 | 15 | 100 |
| `agent-team-go` | 45 | 0 | 15 | 100 |
| `agent-team-spring-boot` | 45 | 0 | 15 | 100 |

The scanner's model stage, run once on the Spring Boot plugin with each of two models before the fixes named here, dismissed none of the static findings.

Reading every finding gave three groups.

- **Defects.** A guard let a call through on an unsupported Python. A skill's rule against a forced push named one of the two flags. A Go rules file carried a command that fetched the newest install script and piped it to a shell.
- **Capabilities.** The plugin has hooks, starts git and its own engines as child processes, and one skill regroups unpushed commits on request. Each is what the harness is for.
- **Words.** A sentence that forbids an action matched the rule for the action. A writing hint in an HTML comment matched the rule for hidden text because it holds the noun "system".

The score sums matches and subtracts nothing for a precondition, a confirmation or a checksum. A harness that runs a pipeline reaches the top score by doing its job.

## Options Considered

1. **Reword the harness until the scan passes.** Tried for the word matches and withdrawn. Renaming a term in a document template changes text that lands in every project's briefs, and a doctor template is measured by a dev sweep before it ships. The change would serve the scanner and nobody else.
2. **Do nothing.** A reviewer meets "do not install" with no account of it and has to reconstruct each reason from the code.
3. **Explain in the repository's documentation only.** A person reviewing an installed plugin has the plugin folder, not the repository.
4. **Ship the explanation with the plugin.** A file in the plugin names each group of findings and what a reviewer can check. A second file carries the same reasons in the form the scanner reads.
5. **Ship exact fingerprints of today's findings.** The scanner's strictest form. A fingerprint reopens on every scanner release, so a reader on any other version sees every finding again, and the release procedure would depend on a third-party tool.

## Decision

**A finding that names a defect is fixed. A finding that names a capability or a word is explained. The harness is not reworded to avoid a scanner's keyword.**

- **Each plugin carries `SECURITY.md`.** It states the figures of one scan, why a pattern scanner rates a working harness this way, and one table row per group of findings: where it sits, what the scanner sees, why it is there, what to check.
- **Each plugin carries `.skillspector-baseline.yaml`.** One entry per finding or group, bound to a rule, a file or folder, and a pattern for the matched text. The scanner applies it only under `--use-shipped-baseline`.
- **The hook file has no entry.** The scanner reports the hooks as one finding without text, so an entry could not tell five hooks from six. That finding stays open under the baseline.
- **The packager renders the baseline per plugin.** A plugin gets only the entries whose file and text it holds. Packaging fails on an entry no plugin holds.
- **The plugin README states three facts about the scripts.** No network, guarded child processes and writes, the standard library only. The battery checks each at the source.
- **No scanner runs in the battery or in CI.** The scan is read before a release by hand.

## Consequences

**Positive**

- A reviewer finds the reason for each finding in the folder under review, and can reproduce the scan with and without the reasons.
- An edit that removes a matched text fails packaging, so an entry cannot outlive what it explains.
- The harness text stays written for its readers, people and agents.

**Negative**

- The plugins keep the rating "do not install" in a plain scan. With the baseline the rating is "caution": one finding open, and nine files the scanner reads only in part.
- The figures in `SECURITY.md` and the adoption guide are those of one scan. A scanner release, or a new finding the entries do not cover, goes unnoticed until someone scans again.
- A baseline shipped by a plugin is its author's word. A reviewer who distrusts it reads the table and the code instead; the scanner's default ignores the file for that reason.
- An entry is as narrow as the matched text allows and no narrower: a second hard reset in the same skill would match the existing entry.

## Not Decided

- A step in the release procedure that scans again and compares the figures.
- Whether a second scanner gets the same treatment.

## Amendment 2026-12-07: The Hooks Are Explained Too

The hook file gets a baseline entry. Hooks that run without being called are a capability like every other entry, and the owner's rule is that every finding carries its reason. The limit stated above holds: the scanner reports the hooks as one finding, so the entry cannot tell six hooks from a seventh. Each plugin's `SECURITY.md` describes every hook. The battery fails when the hook counts it states, in total and per event, differ from the hooks a plugin registers. A changed hook that keeps its event is not caught, nor is a registered hook placed under a further matcher.

Under the baseline no finding stays open and the score is 0. The rating stays "caution": the scanner inspects nine files only in part, and the harness does not reshape working code to fit a scanner's parser.

The first item under Not Decided is decided since: [a release scans its plugins first](2026-12-07-a-release-scans-its-plugins-first.md).
