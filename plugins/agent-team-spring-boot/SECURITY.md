# Security review of this plugin

This plugin is a working harness, not a single prompt. Its hooks guard the handoff log, its scripts run git on the project and start one another, and one skill regroups unpushed commits on request.

A scanner that matches patterns counts each of those as a risk. A static scan with NVIDIA SkillSpector 2.13.9 (`--no-llm`) reports 43 to 46 findings, depending on the stack: 16 high, one low, the rest medium, none critical. Their sum reaches the top score of 100, so the report's headline reads severity "critical" and "do not install". Three properties of such a scan explain the rating:

- **It measures what a plugin can do.** A hook, a child process and a git command each score, however narrowly the plugin uses them.
- **It matches words.** A sentence that forbids an action scores like one that directs it.
- **The score only adds.** A precondition, a confirmation or a checksum subtracts nothing.

The rating is a sound cue to read before installing, and this file is written for that reading. It names each group of findings, where it sits, why it is there, and what a reviewer can check.

The plugin also carries the reasons in the form the scanner reads, [`.skillspector-baseline.yaml`](.skillspector-baseline.yaml). Each entry names a rule, a file or folder, and a pattern for the matched text. An entry is as narrow as that text allows: a second hard reset in the same skill would match its entry too. The hook file has one entry for all its hooks, since the scanner reports them as one finding. A baseline shipped with a plugin is its author's word, so the scanner applies it only on request:

```bash
skillspector scan <this directory> --no-llm                                           # every finding
skillspector scan <this directory> --no-llm --use-shipped-baseline --show-suppressed  # the findings beside their reasons
```

With the baseline applied no finding stays open and the score is 0. The plugin still rates "caution", not "safe": § Why the rating stays at caution.

| Rule | Where | What the scanner sees | Why it is there | What to check |
|---|---|---|---|---|
| P2, hidden text | [`skills/doctor/templates/`](skills/doctor/templates/): `prd.md`, `system-design.md`, `ubiquitous-language.md` | An HTML comment that holds a keyword of the rule | The comments are writing guidance for each section of a project document: prose over bullets, how a requirement is tagged. The keyword is an ordinary noun and the name of the design document | Each comment is plain text in the file. None says more than how to fill its section |
| TM1, destructive command | the [`prepare-ship`](skills/prepare-ship/) skill | A hard reset, six mentions | The skill folds a feature's unpushed commits into one per concern. One mention is the rewrite; the others are its recovery and its undo | The preconditions: a clean tree, one author, no commit a remote holds. One confirmation precedes the rewrite and a tree comparison follows it. The skill never pushes |
| RA1, self-modification | the [`review-workflow`](skills/review-workflow/) skill | A phrase about a guard being taken out | The sentence explains why a fix is reviewed again: a fix can undo what the first review approved | The clause gives a reason for a second review and directs nothing |
| AS1 and AS3, agent settings | the [`audit-agents`](skills/audit-agents/) skill, [`retired-paths.txt`](retired-paths.txt) | Paths under the tool's settings directory | The audit skill checks the project's own agent and skill files for stale references. `retired-paths.txt` lists files earlier releases installed and an upgrade removes | Every path is relative to the project |
| EA3, scope | the [`audit-agents`](skills/audit-agents/) skill | A phrase that leaves a list open | The sentence lists the path shapes the reference check covers and says more shapes count | Every shape named is a path inside the project |
| EA2, acting unprompted | the [`change-grading`](skills/change-grading/) skill, the IDE skill, two engine comments | Words such as "approve" beside a negation | Each sentence says the opposite of what the rule looks for. The grading is advisory and approves nothing, and the IDE's unattended mode stays off | The sentences around each match |
| AST4, child process | the scripts under [`_engine/scripts/agent-team/`](_engine/scripts/agent-team/), `init.py`, `verify-install.py`. The scanner does not flag the stop guard under [`hooks/`](hooks/), which starts a program too | A call that starts a program | The engines run git on the project, start one another, and source the project's own tracker connector. The stop guard starts the project's copy of the handoff engine to read what the session owes | Arguments travel as a list and none is spliced into a command string. The confinement policy linked from [`README.md`](README.md) names each caller, the stop guard among them |
| AST3, import by path | [`init.py`](init.py) | A module loaded from a file path | It loads [`migrate-rules-file.py`](rules-file/migrate-rules-file.py), a file of this plugin whose name cannot be imported by name | The path is fixed and relative to `init.py` |
| BH1, hooks | [`hooks/hooks.json`](hooks/hooks.json) | Hooks that run without being called | Six hooks. Three run before a tool call: two protect the handoff log and the resume message, one approves the engine's own command. Two run at session start. One names a displaced rules file. The other reads the project's `scripts/layout.toml`, the head of its `AGENTS.md` and the plugin's release date. It prints one line when the project's engines are missing, or when the release date in `AGENTS.md` is older than the plugin's or absent. One runs when the session stops and holds a session that still owes a dispatch | A tool-call guard reads the pending call and allows, defers, or denies it. The stop guard keeps a counter in `.scratch/stop-guard.json`; no hook writes elsewhere. The engines notice is fixed text and dates it has parsed: no project text reaches the session through it. The baseline's one entry covers all six, so this row is where a seventh would show |
| E3, directory listing | `grading/coverage.py` under the engine directory | A walk over a directory | The coverage check looks for the tests a slice names, in the project's test tree | The walk stays inside the project and skips tool and build directories |
| TM3, unsafe default | the `security-checks` skill, in the generic plugin | A setting that turns off certificate checks | The line is a search pattern: the skill lists what a security review looks for in project code | The table row names the pattern as a defect to find |
| RA2, persistence | [`managed-chapters.md`](rules-file/managed-chapters.md) | The path of the tool's memory store | The sentence forbids writing there: durable knowledge goes into the repository | The sentence reads "do not" |

The first command reproduces each finding with its file and line.

## Why the rating stays at caution

Every finding has its reason in the baseline, and the scanner still withholds "safe". That rating needs two things: no open finding, and every file inspected in full. The static scan inspects nine of this plugin's files only in part and says so in its report, under three causes:

| Cause the scanner names | Files |
|---|---|
| A span where its bounded parser could not determine where a command or an expansion ends. The spans hold error messages that quote a command with a value filled in at run time | `backlog.py`, `doctor.py`, `handoff.py`, `handoff/gates.py` and `handoff/records.py` under [`_engine/scripts/agent-team/`](_engine/scripts/agent-team/), and [`rules-file/refresh-chapters.py`](rules-file/refresh-chapters.py) |
| "Obfuscated instruction text could not be fully evaluated by the deterministic layer". The report names no line | `doctor.py` in the engine directory, [`prune-retired.py`](prune-retired.py), [`rules-file/migrate-rules-file.py`](rules-file/migrate-rules-file.py) |
| "Artifact contents could not be fully interpreted" | [`hooks/hooks.json`](hooks/hooks.json) |

A baseline explains findings; it cannot complete an inspection. The files are plain Python and JSON, and a reviewer reads them in full where the scanner does not. The harness does not reshape working code to fit a scanner's parser, so the rating under the baseline is "caution" with no open finding.

The plugin's [`README.md`](README.md) states what holds for its scripts: no network, guarded child processes and writes, the standard library only.
