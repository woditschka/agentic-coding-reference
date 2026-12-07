---
name: scan-plugins
description: >-
  Scan the packaged plugins with NVIDIA SkillSpector, as a party that installs
  one would, and hold the result against the recorded scan. Runs the static
  stage on each plugin, plain and under the plugin's shipped baseline, and
  compares the sum with harness/marketplace/scan-record.json through
  harness/scan-record.py. Asks before the model stage, which runs through the
  claude CLI and spends model usage. Reports each new, gone and open finding,
  proposes a fix or a baseline reason per the scanner decision record, and
  updates the record and the plugins' SECURITY.md figures only after a yes.
  Use when the user asks to scan the plugins, before a release, and when
  /audit-harness full covers a range that changes what a plugin ships.
  Root-only (Claude Code).
compatibility: claude-code
metadata:
  version: "1.0"
  author: team
---

# scan-plugins

A team that installs a plugin may scan it first. This skill runs that scan before they do, so a release never ships a finding nobody has read. The rule for a finding is the decision record's ([a scanner finding is fixed or explained](../../../docs/adr/2026-12-07-a-scanner-finding-is-fixed-or-explained.md)): a defect is fixed, a capability is explained in the shipped baseline, and no harness text changes to satisfy a pattern.

**Usage:** `/scan-plugins` runs the static stage and asks about the model stage. `/scan-plugins static` skips the question. `/scan-plugins model [<model>]` runs both stages; the model defaults to `claude-opus-5-5`.

## Two stages

| | Static stage | Model stage |
|---|---|---|
| Scanner flag | `--no-llm` | none |
| Runs on | this machine, no network | the `claude` CLI and its login; the scanner starts it with no tools and no settings |
| Cost | under one minute per scan, no model usage | model usage for every file of three plugins |
| Two runs | the same result | can differ |
| Recorded | `harness/marketplace/scan-record.json` | never; reported for a decision |
| Gates a release | yes | no |

## Precondition

- `skillspector --version` answers. A missing scanner stops the skill: name the tool and ask. Never install it unasked.
- The plugins match the source: `harness/verify-harness.py --quick` is green, or the tree is clean after a propagate. A scan of stale plugins measures the wrong files.
- The model stage also needs `claude --version` and a logged-in CLI. Ask before it starts, and name the model.

## Process

1. **Make a scratch folder** in the session's temporary directory, `<OUT>`. Reports never land in the repository.

2. **Run the static stage**, two scans per plugin directory under `plugins/`:

   ```bash
   skillspector scan plugins/<plugin> --no-llm --format json --output <OUT>/<plugin>.json
   skillspector scan plugins/<plugin> --no-llm --use-shipped-baseline --format json --output <OUT>/<plugin>-baseline.json
   ```

   The scanner exits non-zero on a plugin it rates poorly. The report file is the result; the exit code is not a failure of the run.

3. **Compare with the record:**

   ```bash
   harness/scan-record.py <OUT>
   ```

   It prints one summary line per plugin, then one line per difference: a new finding, a gone one, a changed count, score or advice, a new open finding under the baseline, a changed scanner version. Exit 0 means no difference. Exit 1 means differences, or no record yet.

4. **Read every difference.** For each new finding, open the report entry and the file it names, and classify it:

   - **A defect** in the shipped text or code: propose the fix at the source under `/harness`.
   - **A capability** the harness needs: propose a `[[rules]]` entry for `harness/marketplace/skillspector-baseline.toml`, with the rule id, the file or folder, a pattern for the matched text, and one sentence of reason.
   - **A scanner change**: a new version reports what the old one did not. Say so; the classification above still applies to each finding.

   A gone finding is checked the other way: a baseline entry no plugin holds fails the packager, so name the entry to remove. No finding is expected to stay open under the baseline: every one carries its reason, the hook file's among them. The advice under the baseline is still "caution", since the scanner inspects some files only in part; a change in that count is a difference to read like any other.

   Show the proposals to the owner. Apply each only after a yes. A baseline or source edit is a `/harness` edit: `harness/propagate-harness.sh` follows, then steps 2 and 3 again.

5. **Record the scan**, after the owner has read the differences and said yes:

   ```bash
   harness/scan-record.py <OUT> --write
   ```

   Then compare the figures in `harness/marketplace/plugin-security.md` with the summary lines: the scanner version, the finding counts per stack, the severities, the score and advice, the open count and score under the baseline, and the files inspected in part. Propose the edit where a figure differs, and apply it after a yes. The adoption guide's § What a Security Scanner Reports and the scanner decision record's context state the same figures; the guide follows the edit, the record keeps its decision-time figures.

6. **The model stage**, after a yes that names the model:

   ```bash
   SKILLSPECTOR_PROVIDER=claude_cli SKILLSPECTOR_MODEL=<model> \
     skillspector scan plugins/<plugin> --format json --output <OUT>/model/<plugin>.json
   SKILLSPECTOR_PROVIDER=claude_cli SKILLSPECTOR_MODEL=<model> \
     skillspector scan plugins/<plugin> --use-shipped-baseline --format json --output <OUT>/model/<plugin>-baseline.json
   harness/scan-record.py <OUT>/model
   ```

   The comparison is against the static record, so every line it prints is what the model stage adds, drops or rates differently. Read each added finding as in step 4. `--write` refuses these reports. Report the model, the scanner version and the date with the findings: a model-stage figure without them cannot be compared with the next run.

   A scan the CLI could not complete (no login, a refused model name, a timeout) is reported with the scanner's message, never retried with another provider.

7. **Report.**

## Verdict format

```
## scan-plugins: <date>

Scanner:      SkillSpector <version>
Static stage: <plugin>: <N> findings, score <S> <advice>; under the baseline <N> open, score <S> <advice>   (one line per plugin)
Against the record: no difference | <N> differences
Model stage:  not run | <model>: <N> findings beyond the static stage
Record:       unchanged | written | not written (<why>)

Differences:
- <plugin>: <line from scan-record.py> → fixed at <path> | explained in the baseline | left (<why>)
```

## What it does NOT do

- **Does not install the scanner or log the CLI in.** Both are the owner's.
- **Does not start the model stage unasked.** It spends model usage.
- **Does not change harness text to quiet a finding.** A capability is explained; only a defect is fixed.
- **Does not write the record, the baseline or `SECURITY.md` without a yes.**
- **Does not gate on the model stage.** Two runs differ; its findings are read, not counted.
- **Does not commit or push.**
