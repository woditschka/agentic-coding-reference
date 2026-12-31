# Changelog

What each release means for a project that uses the harness, newest first. Each section lists what changed and closes with what the upgrade asks of the project. A project finds its installed release by the date in the first line of its `AGENTS.md`: `<!-- harness: <date> -->`.

A release upgrades a project from v0.2.0 or later; an older install is offered a fresh one. The rule and both ways forward: [adoption guide § The upgrade window](docs/adoption-guide.md#the-upgrade-window).

<!-- Entry style: .claude/skills/release-version/SKILL.md § Changelog style. -->

## [Unreleased]

- Text in a `claude-vm` session can be selected with the mouse and copied with Cmd+C. Clicks inside Claude do nothing in return; the wheel still scrolls. `/install-claude-vm`, then `claude-vm update`, brings the change.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. From a clone of the reference, `/install-claude-vm` updates `claude-vm`.

## [0.8.2] - 2026-12-31

- Nothing changes for a project: agents, skills, hooks and engines are those of 0.8.1. The release gives the reference's trial of one generalist agent against the team a tagged version to measure. The trial is part of no install.

**To upgrade:** a project on 0.8.1 gains nothing from it. An older one runs `/materialize`, or `/agent-team:materialize` after the plugin update.

## [0.8.1] - 2026-12-30

- A tracker connector in `scripts/backlog.sh` runs under `pipefail`: a command that fails ahead of a pipe fails `/next`, where the board came back empty. A filter that may match nothing, such as `grep`, ends in `|| true`, and `awk 'NR<=50'` takes the place of `head -50`.
- `build-tool.sh verify` fails a check whose verb in `scripts/stack.sh` stops under the file's own `set -e`. Such a verb was reported as `OK`.
- `/materialize` and the plugin's setup stop before the first write when the release ships a file at a path `[harness] extensions` lists. The message names each path; the project renames its file or removes the entry.
- The plugin's setup stops on a `scripts/layout.toml` that is not valid TOML and names the parse error. It reads the channel in every TOML spelling of the table, such as `[ harness ]`.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` refuse `localhost` or a loopback address as the `[open-weight]` peer, and the message names `"host"` for a server on this machine. They refuse an allow-list entry in a short, hexadecimal or integer address form, and `access` refuses an empty allow-list. `/install-dev` brings the change.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` refuse a writable mount that the host's `PATH` leads through, such as `--rw ~/go` with `~/go/bin` on the `PATH`. The message names the folder; it leaves the `PATH` for that command, or the mount becomes read-only.
- A Gate 1 bounce behind an answer to the product expert's own question names that answer. The expert was sent back without it and asked again.
- A new non-goal ADR passes the design-doc audit when the ADR index changes with it. The audit named `docs/adr/README.md` as uncovered.
- A project's own Codex CLI agent can be started when its name holds an underscore or a capital, or differs from its file's name. The spawn guard reads the `name` key of each definition, as Codex CLI does.
- The Copilot CLI agents' tool grants name `execute`, `edit` and `web`, the names GitHub's reference lists. It ignores the former names `runTerminalCommand`, `editFiles` and `fetch`.
- `/new-feature` and `/next` start new work without asking once the last feature is finished and committed. They still ask while another requirement is in flight, the feature ran without its owner, a question to the owner is unanswered, or the working tree has changes. Content in `.scratch/escalations.md` makes them ask too.
- Where a PRD's capability groups share one heading, a requirement named above its own group's edge-case list is checked against that list. The build-pass gate checked it against the first group's list before.
- A change to a Non-Goals row with no recorded owner decision is refused even when the product expert answers a consultation in the same turn. The route sends the entry back with the row's id.
- An upgrade from v0.6.0 or earlier that stopped partway lists the former engines in `scripts/` as retired on the next `/materialize`. A file there with a former engine's name stays the project's unless the former `scripts/handoff.py` is beside it.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` start with a network when an allow-list names a host beside a domain entry that covers it, such as `--allow .github.com`. An engine older than Moby 26 is warned about on every launch, and `--rw`, `--ro` or `--allow` without a value is refused by name. `/install-dev` brings the fix.
- The same four commands ignore a `PATH` folder inside the project, such as an activated virtual environment, when they look for `python3` and `docker` on the host. They start as `/bin/bash`. `/install-dev` brings both changes.
- A relative `[mounts]` entry in a dev command's policy file, such as `~/.gitconfig`, is refused by name, where it was looked up inside the project. An entry starts with `/` or with `$HOME`; `/install-dev` brings the change.
- Claude Code's pre-approval hook approves a `handoff.py` command only when it is sent from the project's top folder. From any other folder the command takes the ordinary permission prompt.
- The Non-Goals scope lock stops on a repository git refuses to read, which it took for a folder outside any repository. It also stops on a PRD stored under two spellings.
- The scope lock and the design-doc audit read a PRD, `docs/system-design.md` or `docs/adr/` committed under another letter case, such as `docs/PRD.md`. Both see an edit that is staged while the working file reads as committed.
- A review's change set holds a tracked file that an ignore rule matches, such as a committed `gradle-wrapper.jar` under `*.jar`. Such a file read as deleted, and an edit to it reached no reviewer. A moved submodule shows under a git setting that ignores submodules.
- On the marketplace channel the doctor passes a hook of the project's own that `.claude/settings.json` registers, once `[harness] extensions` lists it. It failed such a hook whether registered or not.
- The doctor passes a project's own file whatever its name or place: a registered hook in a subfolder, a brief that links `api-glossary.md`, a declined requirement id on a Non-Goals row, a `.DS_Store` in a runtime folder, a plugin named by a relative path.
- The doctor names a project file that is not UTF-8 in one failing row, where it ended in a traceback. It fails a symbolic link below a skills folder under the link's own path, also in a project without Claude Code.
- A fix round whose change touches the harness runtime tree takes the whole roster again, also for a file the slice touched before. A fix to production code brings the security reviewer back where the project declares no `security_surface` probe.
- After a reviewer stops at its checkpoint, the plan of the next round has the reviewers read the whole change. The fix delta shows none of the part left unread.
- A product-authored `prd-entry` that fails its schema or slice checks bounces also under a later `design-block` or consultation answer. Either one carried it past the gate.
- A `prd-entry` that Gate 1 bounced, or whose slice index skips one, opens no review cycle. A bounced entry naming a later slice made that slice inherit the review rounds of the one before.
- A reviewer started again after its verdict owes the pass a new one; the earlier approval does not stand. A start that ended in a consultation request counts toward no stall.
- The `pass-churn` halt applies only while the reviewer's latest verdict in the pass still dissents. An approval after three dissents ends it.
- With two consultation requests open, `route` returns an answer to its own requester first, then dispatches the earlier request of the other author, which it dropped. A request whose target is spelled `Human` resumes its requester on the human's reply.
- In an owner-absent run the one resume per slice holds across a specialist request between two questions to the human. A question put while the owner was present spends none.
- `grading.py conventions-map` takes `--feature <req_id>`, which names the requirement to list when the ledger holds more than one open requirement.
- `grading.py coverage-map` counts a test file git does not ignore in a folder named `vendor` or `bin`.
- Claude Code's log guard denies a write to the handoff log whose target follows a backslash and a line break, or a heredoc marker inside an open quote. Both reached the log unchecked.
- The handoff log drops the direction mark U+061C from a record's text and folds the line breaks U+0085, U+2028 and U+2029 to a space. A timestamp whose clock is not two digits, a colon and two digits shows no time on the board.
- A `scripts/layout.toml` that is not UTF-8, or whose `[harness]` is no table, is reported as a layout fault by name. The engines ended in a traceback.
- The engines read a repository the same under a user's git settings: `color.diff = always`, `diff.interHunkContext`, `status.showUntrackedFiles = no` and `core.fileMode = false`. A commit message outside UTF-8 is read with the byte replaced.
- `/next` warns in a depth-limited clone that a requirement delivered before the cut is listed as open, and names `git fetch --unshallow`. A tracker row outside UTF-8 is read with the byte replaced.
- The board keeps a halt, an override and a human decision beside the implement session they fall in, and gives a routine dispatch decision no row. Its Markdown form names the ladder round, and a finding's location keeps a folder's name and a second path.
- The board and the statusline price a model id whose major version is followed by a date by its family. The date's first digit read as a minor version.
- On a Python older than 3.11, Mistral Vibe's spawn guard denies the spawn and says which version it found and which it needs.
- The detection patterns of `security-checks` are a list in the Grep tool's dialect. As table cells, a pattern with alternatives matched none of them, and two Java patterns did not parse.
- The Go test reviewer expects `*_integration_test.go` without a build tag, so the gate's `go test ./...` compiles and runs it. On Java, the security reviewer reads the resolved dependencies from `./gradlew dependencies`, and test data is expected in `src/test/resources/`.
- The design expert keeps `README.md`, and in a product workspace each member's README, module design and decision records. A stale line there is fixed in the review round, with no question to the human. Where the fix copies a recorded fact, the main session applies it and no owner is dispatched for it. The implementer leaves `README.md` to the design expert.
- The gate's audit of a document fix the main session applied measures the change from its text, against the five-line and 200-character limits. It accepts a file in a folder beside the project only for a member `scripts/layout.toml` declares.
- `handoff.py audit-autofix` judges a root-applied fix on the whole lines it sits in, so a fragment of a heading, a table row, an id or a link target fails. Beside an open PRD fix, a changed Non-Goals row fails without a scope override.
- The design-doc audit accepts a new non-goal ADR under the product expert's `prd-entry`. It failed the gate for a newly added Non-Goals row, which needs no scope override.
- The testing brief `/init` writes describes what a good suite looks like, and shows with two short examples when a repeated test goes and when it stays. Removing a test that catches nothing of its own counts as much as adding a missing one, for the implementer and the test reviewer.
- A requirement lists an edge case only where no "Done when" line states the case, so a limit or a refusal is stated once. Existing edge-case numbers stay. Behavior a request wants kept is one criterion.
- An `AGENTS.md` with no harness stamp keeps a chapter the project wrote under a managed heading as `## <title> (project)`, on every install and upgrade. Only a first install or a folded `CLAUDE.md` kept it.
- An install keeps Windows line endings in `scripts/layout.toml` and `.gitignore`, and a byte-order mark in `.claude/settings.json`. A `.gitignore` that is not UTF-8 is named and left unchanged.
- In `.gitignore`, a missing line for a runtime folder is placed above the project's first re-include of a path in that folder. Appended below it, the line made git ignore the path again.
- `/init` names up to five tracked files in the runtime folders and both ways out: untrack the harness's, or list the project's own under `[harness] extensions`. It prints the `git rm -r --cached` command only where git tracks an engine.
- On the marketplace channel `/materialize` installs no test suite and says that none ran. The plugin's setup keeps a `test_*.py` in a folder of the project's own under `scripts/agent-team/`.
- The plugin's setup removes the engines an earlier release left in `scripts/` before it copies. A copy that stops halfway leaves none for a later run to pass over.
- The extras report of `/materialize` marks a retired skill under `.agents/skills/` as retired and lists it once, not again for Claude Code's copy. A `.DS_Store`, `Thumbs.db` or `desktop.ini` in a runtime folder is ignored.
- On the Java stack, `build-tool.sh test aTest` runs a test by its bare method name. `/init` writes the verb; an existing `scripts/stack.sh` stays as the project has it.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` refuse a host outside the allow-list before looking its name up. A refused name no longer leaves as a DNS query. `/install-dev` brings the fix.
- After `codex-dev logout`, a second session of the project that closes later keeps a login made since. It read the missing link as a sign-out of its own and removed that login.
- `install.sh <tool> reset-config` keeps an earlier `.bak` of other content and stores the old policy as `.bak.<date>` beside it. A second reset leaves the backup of the edited policy in place.
- The open-weight preflight gives up at its deadline also while the peer's response headers still arrive. It matches a tag the peer lists as written, without Ollama's default suffix. `/install-dev` brings the three changes.
- `claude-vm` is new: Claude Code and the builds run in a virtual machine under Parallels Desktop on the Mac, and the project travels there and back through git. `/install-claude-vm` installs it ([README](tools/agent-vm/README.md)).
- The cache report counts one turn per API call, and so does the statusline without `accounting.py`. Claude Code writes one record per content block, so tokens and turns were counted several times.
- The cache report shows input as `▲` and output as `▼`, as the statusline does; the two were swapped. It reports a long session, whose data outgrew one command-line argument, and prices a one-hour cache write once.
- The statusline keeps its cells while Claude Code is still writing the last line of the transcript. The cache report keeps its percentages under a comma-radix `LC_ALL` such as `de_DE.UTF-8`.
- The statusline, the cache report and their installer use the folder `CLAUDE_CONFIG_DIR` names in place of `~/.claude`. The installer writes through a linked `settings.json` and quotes a path that holds a space. `/install-harness-statusline` brings the four changes.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. It proposes the new paragraphs of § The Cost of a Test beside the text `docs/testing-principles.md` has. The owner accepts or declines them, and removes the two older paragraphs on accepting. A tracker connector in `scripts/backlog.sh` whose filter may match nothing, such as `grep`, ends in `|| true`.

## [0.8.0] - 2026-12-24

- `/harvest` is gone. An improvement a project made to its harness goes into `/harness` of a clone by hand, and `/materialize` carries it to every project.
- The testing brief `/init` writes states each rule once, and its decision checklist is gone. It gains rules for independent tests, for keeping decisions apart from I/O, for sharing test code without base classes and for naming what a test varies. It also gains a table of test smells and a Language Realization section. Go and Java Spring Boot projects get that section filled, with a worked example; a generic project writes its own.
- The TDD cycle follows established practice more closely ([sources](docs/references.md#principles-and-practice)). The implementer first reads the tests a project already has, then adds its own one at a time to the last one, each before its code.
- In the TDD cycle, a test that is hard to write is a reason to improve the design. A new test that passes before its code exists is shown to catch a defect, or it goes.
- The refactor step of the TDD cycle cleans up the tests as well as the code. Repeated cases become one table.
- The testing brief, the test reviewer's checklist and `AGENTS.md` agree on each rule. The design decides how an error is handled, a test passes in the clock and any randomness, and edge cases stand in one list.
- The test reviewer and the implementer take the testing rules from `docs/testing-principles.md` alone. The reviewer raises a finding when the brief has no Language Realization section.
- The Java testing brief ends every test class name in `Test`, as in `WhenYouReturnALoanLateTest`. Maven's default settings skip the former names, `WhenYou{Action}` and `{Feature}IT`.
- `/derive-briefs` records a gap as a pattern, with the search that finds it where one exists, so the entry stays true when a change fixes one place.
- The security brief `/init` writes for a Go or Java Spring Boot project carries the stack's security defaults in its Language Realization section: untrusted input, injection, secrets, transport and resource limits.
- `/install-dev` updates `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` and rebuilds their images in one run, on a fresh Debian and current toolchains. `tools/agent-dev/install.sh all update` does the same from a terminal.
- `codex-dev` changes and deletes no file of the operator when it clears a directory a session left in place of its login, even while a second session is running. `/install-dev` brings the fix.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` change, delete and mount no file of the operator that a running session links into its private data. The next launch of `claude-dev` moves its plugin data out of the session's reach.
- `codex-dev` starts again after a session left a deeply nested JSON file in place of its login. The launcher refuses the file and removes it, where every later launch ended with an error.
- The installed test suites pass on a machine whose git configuration has its own hooks, signing key or ignore file. Git before 2.32 still reads them.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. It proposes the new and the shortened sections for `docs/testing-principles.md` and `docs/security-principles.md`, and the owner accepts or declines each. A project that declines the Language Realization section keeps its test idioms in `AGENTS.md`. From a clone of the reference, `/install-dev` updates the dev commands.

## [0.7.3] - 2026-12-22

- Claude Opus 5.6 requires 30-day data retention unless the organization is eligible for zero data retention. Without it the judgment agents fail on Claude Code, which has no fallback. OpenCode names no fallback either, and its behaviour there is unverified.
- The judgment agents pin `claude-opus-5-6`: the two experts, the implementer, the security reviewer and the change grader.
- The checklist agents pin `claude-sonnet-5-6`: the coordinator, the review planner, the routine implementer and the code-quality, test and doc reviewers.
- On Copilot CLI each agent lists the 5.6 model first and the 5.5 model as its fallback. Where an organization has not enabled Opus 5.6, the judgment agents run 5.5.
- On OpenCode the agents name `openrouter/anthropic/claude-opus-5.6` and `openrouter/anthropic/claude-sonnet-5.6`.
- The statusline and the handoff board price Opus 5.6 at $4/$20 and Sonnet 5.6 at $2/$10 per million tokens, with cache reads at 0.05× input.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. A project that maps the pins to another provider renames the keys to `claude-opus-5-6` and `claude-sonnet-5-6`, dotted on OpenCode. That covers `modelOverrides`, the `opencode.json` model entries and `[open-weight.models]` in an installed `claude-dev.toml` or `opencode-dev.toml`, which the install skills keep. The `[open-weight] model` line there names one of those keys and is renamed with them. `/install-harness-statusline` updates the cost report.

## [0.7.2] - 2026-12-21

- `/init`, `/materialize` and the plugin's setup keep a chapter a project wrote under a harness-managed heading before its first install, in an `AGENTS.md` or a legacy `CLAUDE.md`. It stands directly after the harness chapter as `## <title> (project)`, or `(project 2)` where that heading is taken, and the run names it.
- The branches `marketplace` and `agent-team` each carry a `.skillspector-baseline.yaml` at their root: the reason for every finding a static SkillSpector scan of the checkout reports. `skillspector scan . --no-llm --use-shipped-baseline` leaves no finding open on either.
- A project in a folder below its repository's top is reviewed like one at the top. Paths are spelled from the project folder, and exclude globs apply there.
- Such a project gets a full review when the change also touches files outside its folder. `changeset`, `extract` and `review-plan` say how many paths were left out.
- A later slice of a split requirement gets a first-pass review plan with the full reviewer roster. Before, it was planned as a fix pass over the earlier slice's review.
- The dev launchers refuse a mount at the tool's own state folder or at the project folder, and a path given twice. The refusal names the path, as for `claude-dev --ro ~/.claude`.
- The dev launchers pass a `--` that follows a tool argument on to the tool. A tool flag that shares a launcher flag's name is passed by putting `--` first.
- `/prepare-ship` groups commits of one concern that other commits lie between. It rehearses the regroup before the branch moves, and runs the gate on each tree the regroup newly makes. The regroup needs git 2.45 or later and a repository with no merge driver configured; elsewhere the folds are kept and no regroup runs. A pick that stops after the branch moved now stops the skill, which reports the way back and discards nothing.
- A code block left open, or fenced with `~~~`, inside a harness-managed chapter of `AGENTS.md` no longer makes an upgrade drop the chapters below it. An open block or an open HTML comment stops the refresh and names the chapter.
- A `## ` line inside an HTML comment of `AGENTS.md` no longer bounds a chapter.
- An upgrade picks the installed release by the engines when two releases share a date, as v0.7.0 and v0.7.1 do, and names both. Before, untouched engines of the earlier one were listed as the project's own changes. A project that differs alike from both is told so.
- A changed line that holds a form feed, a carriage return or a Unicode line separator no longer hides the lines after it from the security-surface probe.
- A file with CRLF line endings keeps its carriage returns in the `changeset` diff.
- A changed file whose name holds a double quote or a backslash is read whole, and `changeset --name-only` prints the name as stored. Before, the grader treated the change as unreadable.
- The handoff-log guard refuses a write of `handoff.jsonl` by its bare name from inside `.scratch/`, and one that reaches the log through a symbolic link.
- `record-extension` changes only the `[harness]` table of `scripts/layout.toml`. It keeps single-quoted entries and Windows line endings, and reads a path already declared in an array over several lines as recorded.
- The settings refresh no longer stops an upgrade on an unusual hook entry or a `settings.json` that is not UTF-8, and it keeps non-ASCII text as written.
- A design doc with a non-ASCII file name can be covered by a design-block record.
- `handoff.py route` blocks at the first gate on a committed PRD that is not UTF-8. Before, it printed a traceback.
- `grading.py extract` ends without an error when the change cannot be read whole.
- The board's Markdown view shows link and image syntax in record text as plain text, and code inside backticks exactly as recorded.
- The route-rule lookup lists `dirty-log` and `layout-unreadable`.
- `/init` reports a folder linked out of the project in one line.
- The dev launchers start on a network with both an IPv4 and an IPv6 subnet.
- A dev launcher run whose output is redirected at a terminal keeps plain line endings, holds no error text and does not wait on input.
- `AGENT_DEV_EGRESS_FILE` names a file that receives one dev launcher session's access records at exit.
- A dev launcher message prints a control character in a path as `?`, and `claude-dev` names a project's state folder the same under every locale.
- The cost report and the statusline tooling find a project's transcripts when its path is longer than 200 characters or holds a character outside the basic plane.
- The implementer is told that a consultation request ends its dispatch. On Mistral Vibe one waited 15 minutes for an answer that cannot arrive while it runs.
- Codex CLI is no longer marked experimental. All 30 recorded eval runs on v0.6.5 and v0.7.1 passed, in headless sessions; no interactive session has run. Known gaps: [cross-tool strategy](docs/cross-tool-strategy.md#codex-cli-known-gaps).

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. `/install-claude-dev`, `/install-opencode-dev`, `/install-vibe-dev` and `/install-codex-dev` update the dev commands, and `/install-harness-statusline` the cost report.

## [0.7.1] - 2026-12-18

- The Mistral Vibe agents run on `mistral-5-flash`, Mistral 5 Flash in public preview, in place of `mistral-large-4-0`. Vibe 3.2.5 does not build the alias in, so `.vibe/config.toml` defines it in a `[[models]]` entry. A new project gets the entry from `/init`. An existing project lacks it, and until it is added Vibe starts no agent: `/materialize` proposes the entry and the doctor names the alias. An operator whose `vibe-dev.toml` maps the pinned alias renames that key.
- `codex-dev` installs the newest Codex CLI release at each `codex-dev update`, in place of the 0.177 line. The image build passes the launcher's flags to the installed release and fails when one is refused. `CODEX_DEV_CODEX_VERSION` holds one release or one minor line.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. A project on Mistral Vibe accepts the `[[models]]` entry `/materialize` proposes for `.vibe/config.toml`. `/install-vibe-dev` and `/install-codex-dev` update the two commands.

## [0.7.0] - 2026-12-18

- The plugins are published on the branch `marketplace` alone. A marketplace added without a ref, or at `main`, gets no further update. A tag `v<version>` after v0.6.6 holds no plugins.
- On the manifest and marketplace channels, `.gitignore` names `scripts/agent-team/` in one line, and the upgrade replaces the lines that named each file. A project's own file in that folder is now ignored too: move it out, or declare it in `[harness] extensions`. For a file in a subfolder, `record-extension` names the two lines to add.
- A project from v0.2.0 or later upgrades again, and its `CLAUDE.md` becomes `AGENTS.md`. The last releases offered an install older than v0.5.0 a fresh one. The promise holds at least until 2027-06-30. A `tools` list that still names `junie` drops it first.
- A known-cause bug fix goes straight to the implementer only under the id of a requirement that the PRD and the design doc record. The build gate already failed any other id.
- `/agent-team:init` completes a `.claude/settings.json` that a project-scope plugin install wrote, with the agent-teams flag and the rule that asks before an engine edit.
- The messages of the doctor, the installer and the plugin name the upgrade as `/materialize` or `/agent-team:materialize`.
- `/materialize` no longer reports a failed engine test on some Linux systems, such as GitHub's Ubuntu image. The install was complete there; one test assumed how much output a pipe holds.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. A marketplace added without a ref, or at `main`, is added again first: `/plugin marketplace remove agent-team`, then `/plugin marketplace add woditschka/agentic-coding-reference#marketplace`, then the plugin's install. An entry in `.claude/settings.json` gets the `ref` `marketplace` instead, and one at `v<version>` gets `mp-v<version>`. The refs `marketplace` and `mp-v<version>` need no change.

## [0.6.6] - 2026-12-17

- Agents run the checks of every stack through one script, `scripts/agent-team/build-tool.sh`. A Go or Java project gets a file to own, `scripts/stack.sh`, that says what each check runs. It is filled for Go and for Gradle; a Maven project binds its own commands there. `make` and `./gradlew` stay as they are. On the generic stack the script was `gate.sh`, which still works.
- `build-tool.sh` runs one check at a time. A second one waits up to 60 seconds and is then not started (exit 75). A check is stopped after 15 minutes (exit 124), and a whole `verify` counts as one check: a project with a longer gate raises the limit. A check no longer writes to the terminal itself, so a tool may drop its colours. A `[checks]` table in `scripts/layout.toml` changes the limits.
- The build checks have the same names on every stack: `check-dependencies`, `check-format`, `lint`, `test` and `build`. Records with the former names stay valid, and so do `deps` and `format` in a generic project. New verbs a project can bind are `apply-fixes`, `scan-vulnerabilities` and `clean`.
- `build-tool.sh verify --feature <id>` runs the whole gate in one call: the build checks, the handoff log, the autofix audit and the design-doc sync. `build-tool.sh test <name>` runs one test.
- The install command names the branch that holds the plugins alone: `/plugin marketplace add woditschka/agentic-coding-reference#marketplace`. A marketplace added without `#marketplace` keeps working.
- The plugin upgrade proposes to move the release a project's `.claude/settings.json` pins for the marketplace. Its preview names each old engine file it deletes, and no empty folder stays behind. Moving from the plugin to installed files has [steps of its own](docs/adoption-guide.md#distribution-channels).
- On the manifest and marketplace channels, recording an extension with `/materialize` no longer starts the file-system monitor program the project's git configuration names.
- The branch `agent-team` holds the installer alone, for Claude Code, Codex CLI, GitHub Copilot CLI, Mistral Vibe and OpenCode. Clone it and run `/materialize <project-path>` there (`$materialize` in Codex CLI); the [adoption guide](docs/adoption-guide.md#adopt-in-a-project) has the steps. The tag `cp-v<version>` names one release.
- The `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` images carry golangci-lint v2.16.0 after a reinstall and a rebuild. A new Java project's `AGENTS.md` names Spring Boot 4.2.0 and Gradle 9.9.4, a new Go project's golangci-lint v2.16.0.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. It writes `scripts/stack.sh` where it is missing, which the doctor now requires, and shows each step of a changed gate command that the file does not cover.

## [0.6.5] - 2026-12-14

- The skills now sit in `.agents/skills/` for every tool; edit a skill there. `.claude/skills/` is a copy that `/materialize` rewrites where the tools include `claude`; it stops and names a file that was written in the copy. An edit in `.agents/skills/` reaches Claude Code at the next `/materialize`.
- `/materialize` renames a declared extension from `.claude/skills/` to `.agents/skills/`, in `scripts/layout.toml` and in `.gitignore`. It does so too when the files were moved by hand.
- `/materialize` stops before it writes when `.agents/skills` or `.claude/skills` is a symbolic link, and names the path.
- `route-override` refuses a `--next` name that is no agent of the project. An agent is one the harness ships, a reviewer the layout adds, or one with a definition file in a tool's agents folder.
- Codex CLI arrives as a fifth tool, marked experimental: the five eval tasks have each run four times on it, and the four with a held-out test passed. Setup and known gaps: [adoption guide](docs/adoption-guide.md#codex-cli-one-time-setup).
- The rules chapter the harness keeps in `AGENTS.md` is rewritten: each section opens with what it is for, and the rules follow as short points. The main session never records a coordinator's recommendation as an override of the router's dispatch, and never sends new work to an existing agent.
- On Codex CLI a reviewer, the coordinator, the review planner and the grader are refused the patch tool. The doctor warns for a `.codex/hooks.json` entry that runs the guard without its mode.
- `codex-dev` runs OpenAI's Codex CLI in the container confinement of `claude-dev`; `/install-codex-dev` installs it, and `codex-dev login --device-auth` logs in once for every project. One device login and five headless eval sessions have run in it; `--ow` is not offered.
- A project can carry any of the five tools without Claude Code: `/init` takes the tool list as named.
- `.vibe/config.toml` needs no `skill_paths` line. The doctor warns for an older one and names the line to delete.
- `/prepare-ship` moves the branch back with `python3 scripts/agent-team/rewind_unpublished_commits.py --to <commit>` and types no `git reset`. The command refuses, with nothing moved, to drop a pushed commit or to overwrite a file no commit holds, and it prints the undo.
- The `access` listing of `claude-dev`, `opencode-dev` and `vibe-dev` no longer stops with "printf: write error: Interrupted system call" when a busy Mac reads it through a pipe. The plugin's setup, the statusline and the cache report are closed against the same error.
- The doctor's failing and warning rows state what was found, then the step to take as a sentence of its own. The refusals of an install or an upgrade follow the same form, as do the lines about a legacy `CLAUDE.md` and about a file the plugin's setup could not remove.
- `claude-dev`, `opencode-dev` and `vibe-dev` state what happened and what was left undone, then the step to take as a sentence of its own. Where a file of the install is missing, the line gives the full install command.
- The halt after three bounces at one gate no longer counts a record that the recorded routing decisions show passed its gate. A loop kept alive by a typed override after a passed gate is not capped.
- `/init` and `/materialize` print a project's folder and the values of its layout file as plain text on one line, at most 200 characters, or 1,024 for a path.
- The dev image of `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` carries Node 26 in place of Node 24. The command's `update` rebuilds it.
- `claude-dev`, `opencode-dev`, `vibe-dev` and `codex-dev` say so on exit when the session container was not removed and may still write to the project. A script that starts one reads the outcome from the file it names in `AGENT_DEV_EXIT_FILE`.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. The dev commands update with `/install-claude-dev`, `/install-opencode-dev`, `/install-vibe-dev` and `/install-codex-dev`, the statusline and the cache report with `/install-harness-statusline`. A project that holds a symbolic link at `.agents/skills` or `.claude/skills` replaces it with the real folder first. The first run moves the project's own skills from `.claude/skills/` into `.agents/skills/` and prints each step; on the copy channel, commit both folders. A Vibe project deletes the `skill_paths` line from `.vibe/config.toml`. To add Codex CLI to an existing project, add `codex` to `[harness] tools`, run `/init` for its project files, then `/materialize`.

## [0.6.4] - 2026-12-11

- On a plugin project, `handoff.py` commands ask for permission while the engine files differ from the plugin's, and when run from a folder other than the project's top. The difference covers a copy edited, missing or from an older install, and a file in `scripts/agent-team/` or `schemas/scratch/` the plugin does not list. The session-start notice counts them, and the end-of-turn hook leaves the engine unstarted until they match.
- On the copy channel the doctor fails when git ignores a harness runtime file. Bytecode, hidden files, editor leftovers and suites under `suites = "ignored"` stay exempt.
- `/agent-team:materialize` overwrites every copied engine file, and first lists each copy it would replace so an edit can be copied aside. It removes bytecode folders from `scripts/agent-team/`, and stops at any other unlisted file until it is moved. A project that changes an engine uses the copy channel.
- On Claude Code, `append human-decision`, the record that lifts a halt, now takes the ordinary permission check. The default permission mode asks for it; auto or bypass mode may pass it unasked. `view --window-tiers` asks too, since its option names a path.
- The engines run from any folder inside the project: they find the nearest `scripts/layout.toml` within the git repository. With none, they stop with "no harness project found" and name `/materialize`.
- The doctor's new `engine-copies` check fails a plugin project whose engine files differ from the plugin's, and names up to five of them.
- `handoff.py` refuses its default log, `.scratch/handoff.jsonl`, when it or its folder links out of the project or the file has a second hard link. It refuses a record type that names a path.
- With the plugin enabled, a `SendMessage` other than "continue" is refused when the session's project or the current folder is a harness project. Sessions elsewhere send messages as without the plugin.
- `/materialize` adds `.gitignore` lines on every channel for Claude Code's worktrees and local settings, Copilot CLI's and OpenCode's local files, Python bytecode, `.DS_Store` and `Thumbs.db`. A line the project already holds is not added twice.
- The hooks' refusals open with the hook's file name and say what was left unchanged, for example "handoff-log-guard.py: a direct write to .scratch/handoff.jsonl was refused".

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. A copy-channel project removes each ignore rule that hides a harness runtime file; the doctor names the rule and where it comes from. A plugin project moves its own files out of `scripts/agent-team/` and `schemas/scratch/`, since setup stops until they are gone.

## [0.6.3] - 2026-12-08

- The OpenCode agent files are written for OpenCode 2. A project on OpenCode 1 upgrades the tool first: remove the `opencode-ai` package, then `npm i -g @opencode/cli`.
- On OpenCode 2 an agent reads and edits outside the project without asking. One rule in the project's `opencode.json` brings the question back: the [cross-tool guide](docs/cross-tool-strategy.md#the-gotchas), item 3.
- An OpenCode agent file states its denials alone, so a denial in the project's `opencode.json` holds for the harness agents. Connected MCP tools stay open to every agent unless the project denies them.
- `opencode-dev` installs OpenCode 2 and leaves the mouse to the terminal, so text is selected and copied as in any terminal. Rebuild the image with `opencode-dev update`.
- The plugins are also published alone: `/plugin marketplace add woditschka/agentic-coding-reference#marketplace` fetches the three plugins without the rest of the reference and follows each release. `#mp-v<version>` names one release; the [adoption guide](docs/adoption-guide.md#distribution-channels) has the details.
- `/next` loads on its command or a request in those words. A "what's next" about the task in hand no longer starts it.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update. A project on OpenCode upgrades the tool to OpenCode 2 first, and `opencode-dev update` rebuilds the dev image.

## [0.6.2] - 2026-12-07

- The plugin's `marketplace-setup` skill is replaced by `/agent-team:materialize`, which runs the steps `/materialize` runs from a clone. It scaffolds a new project, installs, proposes the removal of what an older release left, compares the briefs with their templates, and runs the doctor.
- The three Copilot plugins, `agent-team-<stack>-copilot`, are gone. Copilot CLI stays supported on the copy and manifest channels; the [adoption guide](docs/adoption-guide.md#leaving-a-copilot-plugin) has the three steps for a project that installed one.
- A project installed from v0.5.0 or later upgrades as before. An older project stops before anything is written and is offered a fresh install, which replaces the harness runtime and keeps every project-owned file.
- A `python3` older than 3.11 is refused in one line: the version found, its path, and the version needed. The harness scripts, the hooks and the plugin's install all answer this way; before, they ended in a traceback.
- The plugin's install stops before it writes when `scripts/layout.toml` declares another channel than `marketplace`; before, it warned and failed later.
- The upgrade no longer cleans up files that releases before v0.5.0 left behind. After a fresh install the skill lists them and proposes each removal.
- A hook registered only outside the project, such as `~/.claude/hooks/handoff-log-guard.py`, no longer counts as the project's own. A registration counts when it names `.claude/hooks/<name>` behind `${CLAUDE_PROJECT_DIR}/`, behind `./`, or as the bare relative path. A hook registered by absolute path is registered a second time: remove the old entry. The doctor reports any other as unregistered, and `/materialize` registers the harness's hooks.
- The doctor's `legacy-keys` warning is gone, with the plugin install's warning about the marketplace name used before v0.2.0.
- A copy-channel project chooses whether it commits the harness test suites: `/materialize` asks once and writes `suites = "ignored"` or `"committed"` to `scripts/layout.toml`. Under `ignored` the suites leave git and still run at every install; the doctor warns when git and the key disagree.
- A project that changed the engines keeps its changes across an upgrade. Under `suites = "committed"`, `/materialize` shows the project's own changes before it replaces the runtime and proposes each one again afterwards.
- The plugins carry no test suites. The plugin's install checks its copy by checksum and starts every engine once, and removes test files an earlier release left under `scripts/agent-team/`.
- On the marketplace channel the tool is Claude Code: the plugin's `init` no longer asks for others, and the doctor warns when `[harness] tools` names one.
- A new Go project's `AGENTS.md` names golangci-lint as a prerequisite and links upstream's install page. It carries no download command.
- The `claude-dev`, `opencode-dev` and `vibe-dev` images carry golangci-lint v2.15.0.
- `/new-feature` loads on its command or on a request in those words. A feature mentioned in passing no longer matches its description.
- `/init` answers a refused write in one line; before, it ended in a traceback.
- `/ship-it` refuses `--force-with-lease` as it refuses `--force`, unless the user asks for it.
- Each plugin has a `SECURITY.md`: why a pattern scanner rates the harness poorly, and the reason for each finding of a SkillSpector scan. Each plugin carries the same reasons as `.skillspector-baseline.yaml`, which the scanner applies only on request. Under that baseline no finding stays open, and `SECURITY.md` says why the rating stays at "caution".
- This changelog is new.
- A plugin says at session start when the project's engines are missing or the project is behind the plugin, and names the command. It writes nothing.

**To upgrade:** run `/materialize`, or `/agent-team:materialize` after the plugin update, with a `python3` of 3.11 or later. On the copy channel `/materialize` asks once about the suites. An install older than v0.5.0 takes the fresh install it is offered, and a project on a Copilot plugin follows the [three steps](docs/adoption-guide.md#leaving-a-copilot-plugin). For the linter in a dev image, run the command's `/install-<command>` skill, then `<command> update`.

## [0.6.1] - 2026-12-05

- `/ship` is now `/ship-it`. Claude Code reserves the name `/ship` and no longer loads the old skill.
- The harness's scripts moved from `scripts/` to `scripts/agent-team/`. Every file left beside that directory is the project's.
- `/new-feature` and `/next` ask before they drop a slice in progress.
- Mistral Vibe is a supported tool.

**To upgrade:** run `/materialize`, or `marketplace-setup` after the plugin update. It lists the old scripts and the old `ship` skill for removal ([details](docs/adoption-guide.md#distribution-channels)).

## [0.6.0] - 2026-11-30

- A build must record a coverage trace; one without it is refused.
- A requirement with more than twelve acceptance criteria is refused. Split it into slices.
- The gate always runs in full.
- A review covers everything since the slice started, including work committed mid-slice.
- The main session waits while a dispatched agent still owes a result.
- Mistral Vibe arrives as a fourth tool, marked experimental.

**To upgrade:** run `/materialize` or `marketplace-setup`. A slice in progress records its coverage trace on the next build.

## [0.5.1] - 2026-11-28

- A halt that asks for a human decision holds until someone answers.
- A review counts only for the inputs it read; changed inputs are reviewed again.

**To upgrade:** run `/materialize` or `marketplace-setup`.

## [0.5.0] - 2026-11-26

- `AGENTS.md` is the one rules file. `CLAUDE.md` is retired.

**To upgrade:** run `/materialize` or `marketplace-setup`; it renames a `CLAUDE.md` for the project. Claude Code 2.1.281 or later is needed on every machine that opens the project. Two authored rules files stop the upgrade, so merge them first ([details](docs/adoption-guide.md#upgrading-across-the-rules-file-rename)).

<!-- Sections before 0.5.0 were written on 2026-12-06 from the commit history. -->

## [0.4.13] - 2026-11-04

- An unattended run no longer stops for the owner. When the intake records the owner as absent, a question for the human resumes the requester once; a second one halts the run.
- With the owner absent, the run records its open points. The pauses before a push and a destructive git command still hold.
- A split requirement records its position in `slice_of` on the `prd-entry`. When one slice closes, the pipeline dispatches the product expert for the next.
- A requirement that owes more than twelve test names is too big. The product expert splits it, and the implementer aborts on the same measure.

## [0.4.12] - 2026-10-30

- The doctor fails its `layout-gate-verbs` check when `[gate].verbs` in `scripts/layout.toml` lacks a required verb: `handoff-log`, `autofix-audit`, `contracts-sync` or `conventions-map`. The remedy is adding the named verb.
- `/materialize` proposes the insertion, and the marketplace setup prints a warning naming the missing verbs.

## [0.4.11] - 2026-10-30

- `conventions-map` is a required check of the final quality gate and joins `[gate].verbs` in `scripts/layout.toml`.
- A reviewer's clearance carries its evidence, and the change grader reads a missing entry as a hedge.
- Every OpenCode agent denies questions to the user, so a dispatched agent asks only through the handoff log.
- The statusline, the cache report and the handoff board price Sonnet 5.5 cache reads at the listed rate.

## [0.4.10] - 2026-10-25

- The implementer keeps no plan file. `.claude/templates/implementation-plan.md` is retired; the first test comes from the requirement's test list, and progress is the working tree.
- `/prepare-ship` is a new skill. It folds a feature's draft ADRs into one per decision and regroups the unpushed commits into one per concern after one confirmation.
- On a slice of two or more cycles the implementer runs the full quality gate at its planned checkpoint.
- The implementer opens each file before its first edit and checks the callers after a rename.
- A project that moves its roots or test globs in `scripts/layout.toml` keeps a passing install-time verification.

## [0.4.9] - 2026-10-08

- `opencode-dev` is a new command: OpenCode in the same container and proxy confinement as `claude-dev`.
- `claude-dev --ow` runs the confined session on a local or LAN model server declared under `[open-weight]` in `claude-dev.toml`. No Anthropic credential is mounted in that mode.
- `claude-dev` keeps its `~/.claude` shadow per project. The earlier shared state directory is no longer read.
- On the marketplace channel every agent reaches the skills it cites by a stated path.
- A reviewer fix that adds a business rule is never an autofix. The design expert decides where the rule lives.

## [0.4.8] - 2026-09-30

- Implementation the design expert rates routine runs on `feature-implementer-routine`, pinned to `claude-sonnet-5-5`. A mixed review round or a build failure returns the work to the Opus implementer.
- Several agents' effort pins move to medium.

## [0.4.7] - 2026-09-29

- The judgment agents pin `claude-opus-5-5`: the two experts, the implementer, the security reviewer and the change grader.
- The checklist agents pin `claude-sonnet-5-5`: the coordinator, the review planner and the code-quality, test and doc reviewers.
- The Copilot agents list the 5.5 model first with its predecessor as fallback.

## [0.4.6] - 2026-09-21

- The architecture and security brief templates carry a `## Language Realization` section. `/init` fills it from the stack's fragment, and `/materialize` proposes the fragment to an existing project.
- The Spring Boot default changes to orchestration-only beans in role-named sub-packages.
- The marketplace upgrade procedure compares each brief's `## Language Realization` section with the fragment the plugin bundles.

## [0.4.5] - 2026-09-19

- A product split across repositories is supported: an umbrella declares its members under `[workspace.members]` in `scripts/layout.toml`. The change set, the grading and the review plan cover every member that is checked out.
- A member's files are listed by their real relative path, `../<member>/...`. A single repository behaves as before.
- `/ship` drafts a commit subject that names the capability, never the mechanism.
- `samples/product-workspace` holds a worked example: an umbrella and three Spring Boot members over gRPC.

## [0.4.4] - 2026-09-17

- The system-design template gains a `## Scale and Load` section. The design expert writes one row per scaling path at triage.
- The implementer chooses data structures and algorithms against that row, and the code-quality reviewer judges them.

## [0.4.3] - 2026-09-17

- A malformed `scripts/layout.toml` is refused at load with one error line.
- A source file in an encoding other than UTF-8 no longer crashes the change-set and review-plan commands.
- The security reviewers and the product expert lose their web grants.

## [0.4.2] - 2026-09-13

- `scripts/changeset.sh` is removed; agents and skills call `python3 scripts/changeset.py`. `/materialize` and the marketplace setup delete the old file.
- A fix round that touches a file the security probe hit sends the change back to the security reviewer.
- The change grader reads the same change set as the reviewers, untracked files included.

## [0.4.1] - 2026-09-12

- `/next` reads the team's tracker through the project-owned `scripts/backlog.sh`. `backlog_items` lists the open items in rank order, and `backlog_claim` marks the pick in progress.
- Without those functions `/next` ranks from git alone. A failed tracker read blocks `/next`; a failed claim warns and the pick stands.
- A `build-pass` is refused while a PRD change made in consultation has not reached the design doc.
- A reviewer fix that changes behavior on a route the slice does not name is never an autofix.

## [0.4.0] - 2026-09-11

- Junie CLI is no longer a supported tool; Claude Code, Copilot CLI and OpenCode remain. `.junie/` is a retired path: `/materialize` removes it, and the marketplace setup reports it for removal by hand.
- Each stack ships `scripts/layout-defaults.toml` with its security-surface probe and conventions-map shapes. A key declared in the project's `scripts/layout.toml` wins.
- The review planner leaves the security reviewer off a change the probe does not hit. A secret or dependency change keeps the reviewer on.
- Consistency with neighboring code never passes an unsecured path: extending a neighbor's weakness is a finding.

## [0.3.10] - 2026-09-08

- The change grader's verdict words are `skim` and `scrutinize`, replacing `clear` and `concern`. The verdict names the reading depth a human owes the change before merging.
- The security reviewer no longer runs on every high-risk review. It runs on a sensitive or unclassifiable path, a prior critical finding, or a hit of the `security_surface` probe under `[review]` in `scripts/layout.toml`.
- The implementer reads the testing and architecture briefs in full before its first edit. Where a brief speaks, it binds over the host file's idiom.
- `grading.py conventions-map` lists added comment blocks, raw constructions and literal-bearing test lines per changed file, driven by a `[conventions]` table in `scripts/layout.toml`.

## [0.3.9] - 2026-09-04

- The design triage rates each slice's implementation work as `routine` or `involved`. A fix round of autofixes on a routine slice runs the `feature-implementer-routine` agent.
- A critical finding confined to docs, tests or config is re-read by its raiser and that surface's reviewers, not the full roster. Production code and security criticals keep the full read.
- `grading.py coverage-map --feature <req_id>` lists the requirement's Done-when bullets, declared test names and edge cases. It gates nothing.
- The code-quality reviewer checks design placement, scope and vocabulary. The test reviewer checks test placement against the design doc.
- A new requirement id reuses its capability area's prefix.

## [0.3.8] - 2026-08-21

- Recording a `build-pass` runs the review plan itself. The separate `grading.py review-plan` step after a green gate is no longer required.

## [0.3.7] - 2026-08-21

- The harness ships `retired-paths.txt`, a list of runtime paths it once produced and no longer does. The marketplace `setup.sh` removes those files from the project on each run.
- On the copy channel, `/materialize` marks such leftovers as retired and removes them.

## [0.3.6] - 2026-08-18

- `/agent-team:marketplace-setup` runs `setup.sh` through one Bash permission prompt. The earlier auto-run block aborted every invocation.
- `setup.sh` takes the working directory as its target when no argument is given. The skill ships no pre-approved tool grant.

## [0.3.5] - 2026-08-17

- The main session never writes an answer in a human's name. Without a reply from the human, the recorded pause is the end of the run.
- A question addressed to the human holds the pipeline until the reply is recorded. A new request id does not release it.

## [0.3.4] - 2026-08-16

- Install-time verification runs the harness's own test modules by name. A project-authored `test_*.py` under `scripts/` is never run as a harness suite.
- The handoff-routing skill ships `route-rules.md`, a generated list of every rule `route` can print.
- Each ledger append reports its exact line, also under concurrent writers.

## [0.3.3] - 2026-08-15

- The gate gains the `contracts-sync` check: it fails when the slice's requirement id is absent from `docs/prd.md` or `docs/system-design.md`. The layout skeletons' `[gate] verbs` list carries the new verb.
- A `contracts-sync` failure routes to the system-design-expert. The implementer never edits `docs/`.
- `claude-dev` mounts a writable `plugins/data` directory. Before this, plugin hooks did not run in a `claude-dev` marketplace session.

## [0.3.2] - 2026-08-15

- A Stop hook, `.claude/hooks/intake-stop-guard.py`, blocks a session from ending once while an intake still waits to be routed.
- A scope conflict in an unattended run ends as a recorded conflict, never as a decline in the final message only.
- A change that is over the size threshold through test lines alone goes to the review planner instead of drawing the full reviewer roster.

## [0.3.1] - 2026-08-14

- A request enters through the new `intake` skill and is recorded as an `intake-decision` on the ledger, in the human's words.
- A question for the human goes to the expert that owns the document in question, as a discussion in the session.
- `claude-dev cleanup` removes dead session containers and networks and superseded `claude-dev` images.

## [0.3.0] - 2026-08-11

- The `security-review` skill is now `security-checks`. Claude Code's bundled skill of the same name replaced the harness skill on the marketplace channel.
- A review cycle holds at most 3 fix rounds. From round 3 a reviewer's dissent needs a critical finding, and a cycle past the limit halts for the human.

## [0.2.4] - 2026-08-10

- On Gradle and Maven layouts a production file and its test count as one module. A small change reaches a narrowed reviewer roster; before, every such pair drew all reviewers.
- The implementer's self-review walks seven classes of test finding. The three stacks' test-review checklists name the same classes.

## [0.2.3] - 2026-08-10

- The OpenCode agents use OpenCode's documented frontmatter keys. The earlier keys lay outside its schema, so the agents' grants had no effect.
- The Go layout skeleton lists a top-level `main.go` under `prod_roots`, so a root entry point counts as production code.
- `claude-dev` builds its image with BuildKit.

## [0.2.2] - 2026-08-08

- A Non-Goals row in `docs/prd.md` changes only under the owner's quoted decision, recorded in the `prd-entry` as `scope_overrides`. The request itself never counts as the decision.
- An unattended run that meets a scope conflict records a consultation request and halts as a resumable pause.
- `/next` and `/new-feature` run `route` before they reset `.scratch/`. A pending pause surfaces to the user instead of being wiped.

## [0.2.1] - 2026-08-07

- The gate's command and verbs are declared once, in a `[gate]` table in `scripts/layout.toml`. A recorded gate verb outside that list fails validation.
- Each plugin ships `/agent-team:init`, so a marketplace project scaffolds its own files without a clone of the reference.
- The doctor fails on runtime files that sit in the project beside an installed plugin.
- A design record written mid-slice no longer restarts the review with all reviewers; only a superseding design block does.

## [0.2.0] - 2026-08-01

- Plugin skills are typed `/agent-team:…` on every stack and tool. The earlier per-plugin prefixes, such as `/go-claude:…`, no longer resolve.
- Marketplace entries are renamed to `agent-team-<stack>` for Claude Code and `agent-team-<stack>-copilot` for Copilot. The marketplace registers as `agent-team`, formerly `agentic-harness`.
- An installed project migrates once: remove the old marketplace registration, add it again, install the new entry, and move committed `enabledPlugins` and `extraKnownMarketplaces` keys.
- The copy channel is unaffected; its skills carry no prefix.

## [0.1.30] - 2026-07-31

- `/derive-briefs` is new: it surveys an existing codebase and drafts the project's `docs/` briefs. Every statement carries a mark: derived, confirmed, or not recoverable.
- `/derive-briefs` writes `docs/` only and never rewrites authored content. A defect it finds becomes a Known Defects entry in the PRD, not a code edit.
- The editing and review stages keep the marks. Code that contradicts a confirmed statement is recorded as a defect, never synced into the brief.

## [0.1.29] - 2026-07-31

- `claude-pod` is now `claude-dev`, installed by `/install-claude-dev` into `~/.config/claude-dev`. Its policy file is `claude-dev.toml`.
- `claude-dev` sessions start in auto permission mode.
- The `claude-dev` container reaches the internet only through an allow-listing proxy. `claude-dev access` prints the mounts and the egress rules without starting a container.
- The agents are pinned to `claude-opus-5` and `claude-sonnet-5` on every tool. Each Copilot agent pins a fallback model of the same tier.
- The `document-writing` standards ban second-person address in all prose, code comments included.

## [0.1.28] - 2026-07-19

- Harness scripts in `scripts/` are renamed: `score-change.py` is `grading.py`, `brief_doctor.py` is `doctor.py`, `cc_accounting.py` is `accounting.py`, and `brief-expectations.toml` is `doctor-expectations.toml`. Their tests move to `scripts/tests/`.
- The user-level install skills are now `/install-harness-statusline` and `/install-claude-pod`. The statusline script in `~/.claude/` is `harness-statusline.sh`.
- A reviewer's doc-only fix to `docs/prd.md` is applied in the current review round and logged as a `prd-autofix` record. The slice no longer goes back through design triage.
- `scripts/layout.toml` module rules accept `regex:<pattern>` and the named layouts `maven` and `gradle`. A broken `test_name_pattern` reports a diagnostic instead of a traceback.
- `materialize.py --dry-run` prints the files to create and overwrite and the extras kept, then writes nothing.
- `claude-pod` forwards `--resume` and `--continue` to Claude Code.

## [0.1.27] - 2026-07-17

- On the marketplace channel, setup is re-run after every plugin update. `setup.sh` warns when the declared channel is not `marketplace`.
- The doctor accepts `--plugin-version-date` and warns when the project's `CLAUDE.md` stamp trails the plugin.
- `init` and `materialize` reject unknown tool names and invalid channel values.
- `claude-pod` denies traffic to the host by default. `claude-pod --ide` opens one port to a running JetBrains IDE.
- The IDE skills no longer use `build_project`; agents call `get_file_problems` first.

## [0.1.26] - 2026-07-15

- `handoff.py view --markdown` renders the board as Markdown. The `handoff-board` skill relays it verbatim, so the user sees the whole board.
- A board step's cost covers its whole dispatch.

## [0.1.25] - 2026-07-14

- A fix round is reviewed by the size and risk of the fix, not of the whole slice.
- Reviewers search the whole review surface for every class of finding before they record, so one round reports all instances.
- `scripts/layout.toml` accepts `[review.surface_reviewers]` to choose reviewers per change surface; production code is not overridable.
- `handoff.py audit-autofix` audits every autofix the main session applied.

## [0.1.24] - 2026-07-13

- Project builds no longer run the harness's own test suites. `materialize` and the marketplace `setup.sh` run them once at install and fail loudly.
- `handoff.py append` stamps each record's `ts` from the system clock and overwrites any supplied value.
- The handoff board shows implement sessions, step durations and per-step cost, with a whole-slice total. Cost appears on Claude Code only.
- `materialize` and `init` reject an unknown stack name instead of installing the core layer alone.

## [0.1.23] - 2026-07-12

- On the marketplace channel the doctor checks declared extra reviewers: a missing body, a missing `extensions` entry or an undeclared reviewer body fails.
- An empty or all-unknown `[harness] tools` list fails the doctor on every channel.
- Every `claude-pod` run drops all Linux capabilities.

## [0.1.22] - 2026-07-11

- Requirements and architecture conversations run in the main session. The specialist is dispatched once, with the decisions, to write the document.
- A specialist that needs a human answer records a `consultation-request` addressed to the human. The pipeline halts, the main session asks, and the logged answer resumes the specialist.
- A confirmed `/next` pick dispatches the product-requirements-expert directly, without the coordinator hop.
- Each dispatch loads less fixed context: lookup tables move to a reference file, and the IDE skills load only when needed.

## [0.1.21] - 2026-07-10

- Review is sized to the change. A docs-only change draws only the doc-reviewer; a sensitive, multi-module or oversize change draws all four reviewers.
- A new `review-planner` agent decides the roster for a small, clean production change. A fix round re-dispatches only the dissenting and implicated reviewers.
- The handoff board renders every slice by default and shows fix dispatches; `--req-id` narrows to one slice.
- `/materialize` keeps a reviewer agent declared in `[harness] extra_reviewers` instead of removing it as an orphan.
- `claude-pod` is new: a container-confined Claude Code runner, installed at user level.

## [0.1.20] - 2026-07-07

- The `handoff-view` skill is now `handoff-board`. The command stays `handoff.py view`.
- The route spec moves to `handoff-routing/route-spec.md`, which no agent preloads, and the installed handbook is shorter. The release estimated 8,000 to 9,000 fewer tokens per pipeline run.

## [0.1.19] - 2026-07-06

- `scripts/layout.toml` accepts `[harness] auto_grade`. Set to `false`, an approved slice ends without the automatic change-grader run; the grader stays runnable by hand.
- `handoff.py view --color` forces colored output when the board runs through a pipe.

## [0.1.18] - 2026-07-06

- The three hooks in `.claude/hooks/` are Python files, replacing the `.sh` versions: `handoff-allow.py`, `handoff-log-guard.py` and `sendmessage-continue-only.py`.
- `handoff.py route` decides the next step of a slice: dispatch, blocked or escalate. The main session follows it; the `pipeline-coordinator` handles only escalations and fresh intake.
- A blocked decision always halts for the human, and a failed gate sends the errors back to the upstream agent.
- `handoff.py view` and the `handoff-view` skill are new: a terminal board for one slice, with a reviewers-by-rounds matrix and the records in order.
- `materialize` fails on an unparseable `scripts/layout.toml` instead of installing the full runtime.

## [0.1.17] - 2026-07-05

- The `pipeline-handoff` skill is split into `handoff-append` for agents that write records and `handoff-routing` for routing. `review-checklist` is now `review-workflow`.
- A new hook, `.claude/hooks/handoff-log-guard.sh`, denies direct writes onto `.scratch/handoff.jsonl`. Records enter through `scripts/handoff.py` only.
- The quality gate requires `python3 scripts/handoff.py validate` to pass, so a corrupted log fails the gate on every tool.
- The doctor flags requirement ids that nearly match the `REQ` pattern, before the first pipeline append fails on them.

## [0.1.16] - 2026-07-03

- The reference gains an adoption guide, a glossary and a cross-tool strategy document. The marketplace setup skill states how to scaffold a project and declare `[harness] channel = "marketplace"`.

## [0.1.15] - 2026-07-03

- The Java review skills no longer hardcode a test-naming school or a no-mocks policy; both follow the project's briefs.
- `cache-report.sh` finds the sessions of a project whose path contains a dot or an underscore. It reported "No sessions found" for such a path before.

## [0.1.14] - 2026-07-02

- The pipeline coordinator no longer writes files. The feature-implementer records an escalate finding in `.scratch/escalations.md`; the root session records aborts and reviewer stalls.
- A reviewer that stops at its checkpoint tags the partial record `truncation`. The pipeline no longer halts on it, and the reviewer is re-invoked for the unreviewed surface.
- A reviewer declared in `extra_reviewers` can append its `dispatch-start` record; the schema rejected it before.
- The doctor reports a missing or unparseable `scripts/layout.toml` as a failure instead of crashing.
- The statusline has an installer, `tools/harness-stats/install.sh`, which keeps existing `statusLine` settings.

## [0.1.13] - 2026-07-01

- An upgrade updates two project files that `/init` wrote once. Missing harness runtime paths are added to `.gitignore`, and each delivered hook is registered in `.claude/settings.json`.
- Both updates only add: project ignore rules and other settings stay as they are. On the marketplace channel only the `.gitignore` update runs.
- On the copy and manifest channels `/materialize` compares the other template-seeded files with their templates and proposes changes. A deliberate project change is kept.
- On the manifest and marketplace channels the generic stack's `scripts/gate.sh` counts as harness runtime: it is ignored by git, and the doctor fails a tracked copy.

## [0.1.12] - 2026-06-30

- `docs/architecture-principles.md` is the only place a project states its tactical DDD and architecture rules. The review skills check the change against the brief as written.
- The fixed "one aggregate per module" rule is gone from `design-validation`.

## [0.1.11] - 2026-06-27

- `CLAUDE.md` carries the harness release date on line 1, as `<!-- harness: YYYY-MM-DD -->`. Every materialize and marketplace setup refreshes it.
- The doctor's `harness-stamp` check fails a `CLAUDE.md` with no stamp, a malformed stamp, or more than one.
- Each brief's first line carries the same date stamp.

## [0.1.10] - 2026-06-26

- The `docs/architecture-principles.md` template ships a default DDD style: a domain core, an application service that owns the transaction, and a choice of persistence mappings.
- A project adapts the style by editing that brief. The `design-validation` skills hold a fixed set of core checks and otherwise enforce the brief as written.

## [0.1.9] - 2026-06-24

- Five chapters of `CLAUDE.md` belong to the harness: Agent Usage, Memory, Writing Standards, Scratch Directory, and Documentation Updates. Every init, materialize and marketplace setup rewrites them in place, so project edits inside them are lost.
- The doctor's `required-chapter` check fails a `CLAUDE.md` in which a managed chapter is missing or empty.
- The orchestrator relays a pass or a routing hop in one line. A reviewer's findings and the change-grade report still reach the human in full.

## [0.1.8] - 2026-06-22

- The PRD format changes to narrative prose with inline `[REQ-XX-NNN]` tags and one "Done when" bullet per requirement. The per-requirement `Status` field is retired.
- The doctor fails a PRD over 18,000 words or a system design over 12,000. `prd_max_words` and `system_design_max_words` under `[harness]` in `scripts/layout.toml` override the ceilings.
- The doctor also fails a requirement id with no "Done when" bullet.
- The Go stack gains the `goland` and `goland-doctor` skills: GoLand serves the agents as a read-only code oracle, as IntelliJ IDEA does for Java.

## [0.1.7] - 2026-06-21

- Reviewers no longer read the implementer's plan. They judge the change set against the durable `docs/`.
- The new `scripts/changeset.sh` defines the change set once: the uncommitted tree against `HEAD`, untracked files included. The four reviewers and the change-grader read the same set.

## [0.1.6] - 2026-06-21

- Internal and documentation work; nothing a project notices.

## [0.1.5] - 2026-06-20

- Claude Code no longer prompts for the handoff log append. The new hook `.claude/hooks/handoff-allow.sh` allows a command that is solely a `scripts/handoff.py` call.
- The hook must be registered in the project's `.claude/settings.json`. The doctor fails a delivered hook that is not registered, and `/materialize` proposes the entry.
- The product-requirements-expert acts as a discussion partner: it pushes back once on a requirement it doubts, then records what the human decides.

## [0.1.4] - 2026-06-18

- A project can add reviewers to the four mandatory ones through `extra_reviewers` under `[harness]` in `scripts/layout.toml`.
- An extra reviewer is named `*-reviewer` and is listed in `extensions`, so `/materialize` keeps it across upgrades.
- The doctor fails a project in which one of the four mandatory reviewers is missing.

## [0.1.3] - 2026-06-17

- A generic stack serves a project that is neither Go nor Java Spring Boot. Init and materialize fall back to it when they recognize no build marker.
- The project binds its toolchain in `scripts/stack.sh`, which holds five verbs: deps, format, lint, test, build. The harness-owned `scripts/gate.sh` runs them and fails while a verb is unbound.

## [0.1.2] - 2026-06-16

- Security becomes the ninth clause of the quality bar, `secure-by-design`.
- A new project-owned brief, `docs/security-principles.md`, holds the project's trust-boundary map and its stack defaults. The `security-review` skill reads it.

## [0.1.1] - 2026-06-14

- The first tagged release ships the harness for two stacks, Go and Java Spring Boot, and four tools: Claude Code, Copilot CLI, OpenCode and Junie CLI. One `CLAUDE.md` is the rules file for all four.
- Nine specialist agents build one slice at a time: a coordinator, a product-requirements-expert, a system-design-expert, a feature-implementer, four reviewers and a change-grader. Each appends a schema-validated record to `.scratch/handoff.jsonl`.
- The pipeline's skills are `/new-feature`, `/next` and `/ship`. `/doctor` checks the project's `docs/` briefs and `scripts/layout.toml`.
- A project installs through one of three channels, declared as `channel` in `scripts/layout.toml`: copy (runtime committed), manifest (runtime ignored by git), or marketplace (plugins).
- `/init` scaffolds the project-owned files and `/materialize` installs or upgrades the runtime by complete replacement. Both run from the reference repository.
