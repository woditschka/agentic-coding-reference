---
name: scan-plugins
description: >-
  Scan the packaged plugins with NVIDIA SkillSpector, as a party that installs
  one would, and hold the result against the recorded scan. Runs the static
  stage on each plugin and on the tree of each generated branch, marketplace
  and agent-team, plain and under the shipped baseline. Compares the sum
  with harness/marketplace/scan-record.json through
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

A team that installs a plugin, or clones the branch `marketplace` or `agent-team`, may scan it first. This skill runs that scan before they do, so a release never ships a finding nobody has read. The rule for a finding is the decision record's ([a scanner finding is fixed or explained](../../../docs/adr/2026-12-07-a-scanner-finding-is-fixed-or-explained.md)). A defect is fixed. A capability is explained in the shipped baseline. No harness text changes to satisfy a pattern.

**Usage:** `/scan-plugins` runs the static stage and asks about the model stage. `/scan-plugins static` skips the question. `/scan-plugins model [<model>]` runs both stages; the model defaults to `claude-opus-5-6`. A model name holds letters, digits, dots and hyphens only. Check the argument against that before building a command, and stop on any other name.

## Two stages

| | Static stage | Model stage |
|---|---|---|
| Scanner flag | `--no-llm` | none |
| Runs on | this machine, no network | the `claude` CLI and its login; the scanner starts it with no tools and no settings |
| Cost | 20 minutes for the ten scans as measured on 2026-12-21: 73 seconds per plugin scan, 165 per scan of the `agent-team` tree, 217 per scan of the `marketplace` tree. No model usage | model usage for every file of three plugins |
| Two runs | the same result | can differ |
| Recorded | `harness/marketplace/scan-record.json` | never; reported for a decision |
| Gates a release | yes | no |

## Precondition

- `skillspector --version` answers. A missing scanner stops the skill: name the tool and ask. Never install it unasked.
- The tree is clean after a green `harness/propagate-harness.sh` or full battery. The branch trees are exported from the commit, so an uncommitted change is in no branch scan.
- The plugins are built from that tree: `python3 harness/package-marketplace.py` writes them to `.scratch/marketplace/`. Build once, then scan and record with no build in between, since the record refuses a plugin whose files changed after the scan began. The battery builds them too.
- No `__pycache__` folder under `.scratch/marketplace/plugins/`: `find .scratch/marketplace -name __pycache__` prints nothing. A script run from a plugin folder leaves one, git ignores it, and the scanner reports each bytecode file as a high finding. Remove the folders before the scan.
- The model stage also needs `claude --version` and a logged-in CLI. Ask before it starts, and name the model.

## Process

1. **Make a scratch folder** in the session's temporary directory, `<OUT>`. Reports never land in the repository.

2. **Export the two branch trees, keep the digests, then run the static stage.** Five folders are scanned, twice each: the three plugin directories under `.scratch/marketplace/plugins/`, and the tree each generated branch would get from the checked-out commit.

   ```bash
   rm -rf .scratch/branches
   harness/release-branch.sh export marketplace .scratch/branches/marketplace
   harness/release-branch.sh export agent-team .scratch/branches/agent-team
   harness/scan-record.py <OUT> --begin
   skillspector scan .scratch/marketplace/plugins/<plugin> --no-llm --format json --output <OUT>/<plugin>.json
   skillspector scan .scratch/marketplace/plugins/<plugin> --no-llm --use-shipped-baseline --format json --output <OUT>/<plugin>-baseline.json
   skillspector scan .scratch/branches/<branch> --no-llm --format json --output <OUT>/<branch>.json
   skillspector scan .scratch/branches/<branch> --no-llm --use-shipped-baseline --format json --output <OUT>/<branch>-baseline.json
   ```

   The export reads the commit, never the working tree: commit a change before it is scanned. Each branch carries one baseline at its root. The `marketplace` one is the packager's. The `agent-team` one is built with the tree: `release-branch.sh` runs `harness/render-branch-baseline.py` on the branch's files, with the plugin reasons and `harness/agent-team-branch/skillspector-baseline.toml`. Neither file is committed on `main`.

   `--begin` writes `<OUT>/plugins.sha256`, one digest per built plugin and exported branch, before the first report exists. It runs again before every repeat of this step. The record is written only from reports that follow it.

   The scanner exits non-zero on a plugin it rates poorly. The report file is the result; the exit code is not a failure of the run.

3. **Compare with the record:**

   ```bash
   harness/scan-record.py <OUT>
   ```

   It prints one summary line per plugin and per branch, then one line per difference. A difference is a new or gone finding, a changed count, severity, score or advice, or a new open finding under the baseline. A file newly or no longer inspected in part and a changed scanner version are differences too. Exit 0 means no difference. Exit 1 means differences, or no readable record. Exit 2 means the reports cannot be summed or recorded. A report is missing, unreadable, or of another scanner version or stage. A plugin folder or an exported branch tree is missing. Or `--write` met a model-stage scan, reports with no digests kept before them, or a plugin or branch tree whose files changed after the scan began. A comparison prints `files changed after the scan began` for such a plugin or branch and exits 1.

4. **Read every difference.** For each new finding, open the report entry and the file it names, and classify it:

   - **A defect** in the shipped text or code: propose the fix at the source under `/harness`.
   - **A capability** the harness needs: propose a `[[rules]]` entry. It names the rule id, the file or folder, a pattern for the matched text, and one sentence of reason. An entry for a file a plugin ships goes to `harness/marketplace/skillspector-baseline.toml`, and reaches both branches from there. An entry for a file the `agent-team` branch alone holds, such as the installer or a suite, goes to `harness/agent-team-branch/skillspector-baseline.toml`.
   - **A scanner change**: a new version reports what the old one did not. Say so; the classification above still applies to each finding.

   A gone finding is checked the other way: a baseline entry no plugin holds fails the packager, and a branch-only entry no branch file holds fails the export. Name the entry to remove. No finding is expected to stay open under the baseline: every one carries its reason, the hook file's among them. The advice under the baseline is still "caution", since the scanner inspects some files only in part; a change in that count is a difference to read like any other.

   A line `files changed since the recorded scan` means the plugin or branch tree was edited after the record was written. When it is the only difference of a plugin or branch, no figure changes and `--write` refreshes the digest without a question. `harness/release-version.sh` exports both branches and refuses a cut while a plugin or a branch tree differs from its recorded digest. A commit that changes a file a branch carries, one `branch-paths.txt` lists or a plugin's source, asks for a new scan. A digest leaves out what a release stamps, so a release alone asks for none.

   The hook file's one baseline entry covers every hook, so a new or changed hook shows in no scan. `SECURITY.md` describes each hook, and the battery fails when its hook counts differ from the registered hooks.

   Show the proposals to the owner, with the changed figures of step 5. One yes covers the proposals, the record and the figures. Apply nothing before it. A baseline or source edit is a `/harness` edit: `harness/propagate-harness.sh` follows, then a commit, then steps 2 and 3 again. The export reads the commit.

5. **Record the scan and its figures**, under that yes:

   ```bash
   harness/scan-record.py <OUT> --write
   ```

   Five texts state the record's figures. The two branch README templates, `harness/marketplace/branch-readme.md` and `harness/agent-team-branch/branch-readme.md`, state that no finding stays open under the root baseline, and the rating. `harness/marketplace/plugin-security.md` carries the scanner version, the finding counts, the result under the baseline, and the table of files inspected in part. `harness/marketplace/plugin-readme.md` carries the count of those files, and the adoption guide's § What a Security Scanner Reports carries the table per plugin. Edit each where a figure differs. The battery suite `harness/tests/test_scan_account.py` holds most of them to the record: the finding counts, the severities, the scanner version, the result under the baseline, the files inspected in part, and the guide's table. The top score in the prose is read by hand. `harness/propagate-harness.sh` follows and builds the plugins again. Commit the edits, then scan and record once more: the export reads the commit, and the record refuses a plugin or branch whose files changed after the scan began. Commit the record. The scanner decision record keeps its decision-time figures.

6. **The model stage**, after a yes that names the model. It reads the three plugins. The `agent-team` branch adds the installer's two skills, which the model stage does not read:

   ```bash
   SKILLSPECTOR_PROVIDER=claude_cli SKILLSPECTOR_MODEL=<model> \
     skillspector scan .scratch/marketplace/plugins/<plugin> --format json --output <OUT>/model/<plugin>.json
   SKILLSPECTOR_PROVIDER=claude_cli SKILLSPECTOR_MODEL=<model> \
     skillspector scan .scratch/marketplace/plugins/<plugin> --use-shipped-baseline --format json --output <OUT>/model/<plugin>-baseline.json
   harness/scan-record.py <OUT>/model
   ```

   The comparison is against the static record, so each line on a plugin is what the model stage adds, drops or rates differently. The model stage scans the plugins alone. The lines `agent-team: recorded, not scanned` and `marketplace: recorded, not scanned` are therefore expected and are no finding. Read each added finding as in step 4. `--write` refuses these reports. Report the model, the scanner version and the date with the findings: a model-stage figure without them cannot be compared with the next run.

   A scan the CLI could not complete (no login, a refused model name, a timeout) is reported with the scanner's message, never retried with another provider.

7. **Report.**

## Verdict format

```
## scan-plugins: <date>

Scanner:      SkillSpector <version>
Static stage: <plugin>: <N> findings, score <S> <advice>; under the baseline <N> open, score <S> <advice>   (one line per plugin and per branch)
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
- **Does not write the baseline, the stated figures, or a record with a changed figure without a yes.**
- **Does not gate on the model stage.** Two runs differ; its findings are read, not counted.
- **Does not commit or push.**
