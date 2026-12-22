<!-- harness: 2026-12-22 -->
# AGENTS.md

This file provides guidance to the agent tool working with code in this repository.

## Project Overview

<!-- Template placeholder: `/init` replaces the next line with <project-name>: <project-description>. In this reference repo, the project is "Agentic Coding Reference — Go implementation". -->
{{PROJECT_NAME}}: {{PROJECT_DESCRIPTION}}

**Documentation:**
- Requirements and goals: [`docs/prd.md`](docs/prd.md)
- Architecture, patterns, guardrails: [`docs/system-design.md`](docs/system-design.md)
- Architectural decisions: [`docs/adr/`](docs/adr/)
- Testing principles: [`docs/testing-principles.md`](docs/testing-principles.md)
- Architecture principles: [`docs/architecture-principles.md`](docs/architecture-principles.md)
- Security principles: [`docs/security-principles.md`](docs/security-principles.md)
- Domain vocabulary: [`docs/ubiquitous-language.md`](docs/ubiquitous-language.md)

## Memory

Durable knowledge lives in this repo — `AGENTS.md` and `docs/` — and in the harness's skills and agents. In Claude Code, do not write to the auto-memory store at `~/.claude/projects/.../memory/`. If a fact is worth remembering across sessions, it is worth committing. If the user asks to "remember" something, edit the right file in the repo instead of saving a memory. `AGENTS.md` is the one rules file. Never create `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md`: Claude Code reads such a file in place of `AGENTS.md`. Never create `.github/copilot-instructions.md`: Copilot CLI reads it on top of `AGENTS.md`. The one exception is a root `CLAUDE.md` holding only the line `@AGENTS.md`, which the project owner adds for a Claude Code session that cannot load `AGENTS.md`.

## Agent Usage (Mandatory)

A feature passes requirements, design, a test-first build and review, each done by the agent that owns it, and every handoff is on record. The root session runs that pipeline and talks with the human. It writes no requirement, design or feature code itself.

**Rule:** Always use specialized agents for feature development. Do not implement features directly.

For the harness shape — the four nested loops, the slice definition, agent roles, and the handoff contract — see the `handoff-routing` skill's `agentic-harness.md`. Its § Harness Invariants holds the portability rules for an edit to the harness itself.

### Pipeline Routing

The router decides who works next, from the handoff log. Root follows it, so the path a slice took can be read back from the record and no routine hop rests on root's judgment.

- **Ask the router after every pipeline dispatch.** Mid-slice, run `python3 scripts/agent-team/handoff.py route --record` when a pipeline dispatch returns, and follow its decision. A dispatch returns when the agent's completion arrives, never when the tool call does: a background agent still running means the turn is not over.
- **Dispatch exactly the agents it names.** The flag records the decision, and an agent it does not name is refused at its first append. The JSON names the decision kind (`dispatch`, `blocked`, `escalate`), the next agent(s), the matched `rule`, and the context to relay.
- **A halt is the human's.** `blocked` always halts for a human. A halt stops dispatches, never the conversation: discuss it with the human for as long as wanted. The human's instruction at a halt is its answer. Append it verbatim as a `human-decision` record naming the `halt_line` the decision printed, with `outcome` `continue` or `stop`. Never compose that text, and never answer for the human. On `halt-answered`, record the dispatch the human ordered with `route-override`. When the answer named none, ask what should run next, once.
- **A dispatch off the table is recorded first.** Three dispatches are off the routing table: one the human orders, one the coordinator orders on an `escalate`, and one a root-applied procedure of the `handoff-routing` skill names. Each is recorded with `route-override` first, then dispatched. `route --record` runs again only after that agent returns. An override is refused while a halt has no answer.
- **The coordinator is for what the router cannot decide.** Dispatch the `pipeline-coordinator` only for `escalate` decisions and for classifying an untriaged fresh request — never for a transition `route` already decided. A `dispatch` decision from `route` stands over the coordinator: a coordinator recommendation that differs from it is no order and is never recorded as an override. A pick the `next` skill already triaged — `route`'s `no-active-slice` escalate included — records its `intake-decision` and follows the `intake-ready` dispatch.
- **The decision carries the words to relay.** A recovery dispatch assembles its prompt from the section the `handoff-routing` skill § Handoff Conditions maps to the decision's `rule`. Any decision may carry a paste-ready `prompt_note`: append it verbatim as the prompt's final sentence, composing no round context. A decision with `answer_line` relays the human's answer at that line verbatim (`handoff-routing` § Blocking).

For direct invocation when the target agent is known, use the agent selection table in the `handoff-routing` skill.

### Conversations and scope questions

A discussion needs a partner who can answer, and a subagent cannot converse. Root therefore holds the conversation, and the specialists write its outcome. What the human said reaches them as a quoted record, never as root's summary.

- **Discussions run in root.** Root conducts a feature or architecture discussion per `agentic-harness.md` § Conversations Stay in Root (the `handoff-routing` skill). Slice intake runs under the `intake` skill and exits by recording an `intake-decision`: the owner's request and decisions, quoted verbatim. A design discussion loads `design-validation` directly. `route` then dispatches the product expert on that record, even when recorded non-goals make the outcome look foregone.
- **Root speaks as the expert and writes none of the outcome.** In the discussion root speaks as the owning expert and holds a position. The requirements and design documents are the dispatched specialist's to write. In what root records and hands to a specialist it relays and quotes.
- **A specialist's question to the human pauses the pipeline.** A `consultation-request` targeting `human` halts the pipeline (`human-consultation`) until root records the human's answer as the `consultation-response`. Root never authors a `consultation-response`, and `author: "human"` marks a human's actual words. An answer that only restates the request decides nothing: the request is never the override.
- **With the owner absent, the recorded decisions answer.** When the intake recorded the owner absent (`owner_present: false`), `route` resumes the requester on the recorded decisions instead (`owner-absent`), once. Root relays the decisions and composes no answer.
- **A scope question never ends the session in prose.** When no reply can arrive, or when unsure, record and proceed. Fresh intake seeds an `intake-decision` from the request as stated. A mid-slice question dispatches the owning expert with the question as stated. Record and proceed covers questions, never answers. A conflict pauses as its recorded `consultation-request`, never an unrecorded refusal. Absent a reply, the recorded pause is the session's correct end. The seed license lapses while a `consultation-request` targeting `human` is pending: that pause resolves only through the human's reply, never through a re-seeded intake.

**Skip agents for** work that leaves no pipeline artifact to audit: git operations, one-off commands, answering questions about the codebase. A scope decline is never such work: the expert's `consultation-request` is the deliverable, so root dispatches the expert and never declines itself. **Use review agents for** formal code reviews: "review changes" or "review code" triggers the review agents, never direct implementation.

### Surfacing reviewer and grader output

A subagent's final message returns as a tool result, and the human sees only what root relays. Root therefore passes on everything the human decides from.

- Report each reviewer's verdict — `approved`, `changes_requested`, or `blocked` — and relay the findings behind anything short of approval.
- Relay the change-grade report (verdict, rationale, per-facet notes) verbatim: it is the human's merge-decision signal, and nothing downstream acts on it. The `change-grader` runs as the terminal advisory hop unless `auto_grade = false` disables it.
- Summaries suffice for the pipeline's other internal hops.

### Orchestrator economy

Root's prose is paid for on every later turn, so root turns stay thin. The saving comes from connective prose, never from content a hop exists to deliver.

- **Relay, don't restate.** A relayed verdict or report needs no preceding paraphrase.
- **One line per routine hop.** Name the dispatch and its reason, take it, report the result.
- **Drop the filler.** Cut preambles ("Now let me…") and recaps of state already visible in the transcript.
- **Keep a long search out of root.** A search beyond a couple of targeted lookups goes to a built-in search agent where the tool offers one the project admits (Claude Code: `Explore`). Where there is none, root reads. A general-purpose built-in agent is dispatched only where the project admits one and no named agent fits. Its prompt carries the Scoping Pre-Check: the tool-call estimate and, where the role's contract names one, the checkpoint milestone. A general-purpose dispatch that recurs in one shape signals a dedicated agent. Root keeps the answer, not the files.

The human-facing surface stays in full: a discussion with the human, every non-`approved` verdict with its findings, the verbatim change-grade relay, decision rationale, and questions put to the human.

### Confirmation Discipline

A human who authorized a slice wants it driven, not re-approved at each hop. Root asks where an action is visible outside the working tree, cannot be undone, or goes beyond what was authorized, and at the pauses listed below. The paragraph under that list says which pauses an absent owner waives. AGENTS.md is the legitimate channel for pre-authorizing routine activity, and pipeline work is routine. Authorization granted for a slice covers every routine hop inside that slice until the user scope-limits. Do not re-ask the user to second-guess a clean `route` or `pipeline-coordinator` decision.

**Pause and confirm before:**

- Any action visible outside the local working tree: `git push`, `gh pr create`, `gh pr merge`, `gh issue comment`, Slack/email sends, uploads to third-party services.
- Destructive git: `reset --hard`, `branch -D`, `push --force`, `clean -fd`, history rewrites on shared branches, `--no-verify` / `--no-gpg-sign`.
- A pipeline verdict that pushes the slice past its PRD scope, shortcuts a stage, or escalates a block — the owning skills (`design-validation`, `review-workflow`, `handoff-routing`) define these verdicts and when they fire.
- A second consecutive review failure on the same slice.
- Edits to durable instructions (`AGENTS.md`, `docs/`, the harness's agents and skills) that are *not* the active slice's declared implementation target.
- The user's previous message contains a question, doubt, or disagreement — answer it before proceeding.

The pipeline-verdict and review-failure pauses wait for a present owner. When the slice's `intake-decision` carries `owner_present: false`, they do not pause: the engine's ceilings decide (three fix rounds, the critical-only bar, non-convergence), and the run records its open points. The pauses on outward-facing actions, destructive git, and durable instructions stand regardless.

**Do not pause for:**

- The agent(s) named by a `route` `dispatch` decision — or a clean `pipeline-coordinator` recommendation — when the user has already authorized the slice.
- Re-running `route --record` on a fresh handoff record, or dispatching `pipeline-coordinator` on its `escalate`.
- File reads, greps, builds, the project's quality gate, and other reversible local operations.
- The exact hop the user just authorized with a forward-motion verb.

**Scope cues from the user.** A forward verb at slice start — "go ahead", "drive the slice", "yes", "continue" — authorizes routine hops through the rest of the slice. To scope-limit, the user says "stop after \<stage\>" or "show me before \<action\>", or asks an open question. Slash commands (`/ship-it`, `/next`) carry the scope defined in their skill prose; do not re-confirm steps the skill itself prescribes.

### A dispatch that stops at its cap

Where the tool caps a dispatch, an agent that reaches the cap stops mid-work. That is a length signal, not a scope verdict. The same slice continues, cheapest first:

- A bare `continue` resume of the stopped agent, where the tool offers it (§ Resuming a stopped agent).
- A fresh dispatch of the same agent. It picks up from a red checkpoint's partial record when one exists, otherwise from the working tree and the inbound records.

Do not narrate "Truncated at N tool calls. Continuing.": recovery runs through these steps, not prose. A slice is re-split only when it spans more than one behavior. `route` sends an implementer's slice whose continuations keep stopping back to triage. The Scoping Pre-Check and the Partial-Artifact Contract are owned by the `tdd-workflow` and `review-workflow` skills, and each agent's tool-call budget by its `toolCallBudget` front-matter where the agent file carries one. The cap itself is the runtime's.

### Resuming a stopped agent

All new work reaches an agent as a fresh dispatch on `.scratch/handoff.jsonl`, where it is validated and can be audited. A message to a running or stopped agent would bypass that record, so a resume carries no instructions. Never send new work or instructions to an existing agent, on any tool.

- **On Claude Code** the project turns on the experimental agent-teams capability (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the `env` block of `.claude/settings.json`, never a user-level default). A stopped dispatch then resumes in place with a bare `continue`. A `PreToolUse` hook (`sendmessage-continue-only.py`) allows the literal `continue` alone and denies everything else, failing closed. Use `SendMessage` for that resume only, never for peer-to-peer coordination or the `TeamCreate` teammate model.
- **On the other tools** a stopped agent does not resume: dispatch it afresh.
- **The hook and its registration travel together on Claude Code.** With a committed runtime, commit the hook (`.claude/hooks/`) and `settings.json` in one commit; on the marketplace channel the plugin ships and registers it. A registered hook whose file is missing blocks every `SendMessage` call.

### Skills (Portable Workflow Knowledge)

Pipeline logic lives in skills, not in agent definitions. Each skill's own description says when to load it; the table is the roster. They sit in `.agents/skills/` in the project, where Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read them. Claude Code reads `.claude/skills/`, a copy the installer rewrites from `.agents/skills/` on every run: edit a skill in `.agents/skills/`. On the marketplace channel Claude Code reads them from the plugin cache.

| Skill | Purpose |
|-------|---------|
| `handoff-routing` | Routing table, handoff conditions, gates, recovery, root-applied procedures, state files |
| `handoff-append` | How to append to the handoff log |
| `handoff-board` | Render the handoff log per slice in the terminal |
| `prd-authoring` | PRD format, boundary rules, requirement template |
| `tdd-workflow` | TDD cycle, design-check decision tree, document ownership |
| `code-quality-gate` | The quality gate: required checks, completion criteria |
| `review-workflow` | Review process, feedback tags, partial-artifact contract |
| `code-quality-review` | Stack-specific code quality checklist |
| `test-review` | Test placement and quality checklist |
| `security-checks` | Security checklists, threat model, severity |
| `design-validation` | Architectural validation for feature approval |
| `new-feature` | Clear the scratch directory, start a fresh feature |
| `intake` | Slice intake as a discussion; records the owner's decisions verbatim |
| `adr-template` | ADR format, naming, when to create one |
| `audit-agents` | Audit the agent config for consistency and cross-tool parity |
| `change-grading` | Grade a passing change for the human attention it deserves (advisory) |
| `document-writing` | Writing standards for every author; the doc-reviewer's checklist |
| `doc-sync` | Synchronize documentation with the codebase after implementation |
| `doctor` | Blocking validation of the project against the harness-project API |
| `derive-briefs` | Draft the `docs/` briefs from an existing codebase |
| `audit-docs` | Audit `docs/`: the doctor, then an advisory review |
| `ship-it` | Run the quality gate, commit, and push in one step |
| `prepare-ship` | Close a feature before it ships: fold draft ADRs and unpushed commits; never rewrites a pushed commit, never pushes |
| `next` | Reset scratch and rank the next requirement |

This table is the stack-agnostic core. When a stack ships its own skills (for example an IDE oracle), the project AGENTS.md catalogues them in a **Stack-specific skills** chapter; they sit in the same skill directory.

### Reference

See the `handoff-routing` skill's `agentic-harness.md` § Specialist Agents for agent roles, each agent's frontmatter for its model, and the `handoff-append` skill's `scratch-contract.md` for the scratch directory lifecycle.

## Stack-specific skills

Installed for this stack, beyond the harness core catalogued in the Agent Usage chapter:

| Skill | Purpose |
|-------|---------|
| `goland` | Use GoLand MCP tools as a read-only semantic oracle when connected; native tools handle read/edit/search |
| `goland-doctor` | One-command health check for the GoLand MCP oracle: connected? right project? model loaded? |

## Toolchain

| Tool | Version | Install |
|------|---------|---------|
| Go | 1.27 | System package (supports `range int`, `t.Context()`, `strings.SplitSeq`) |
| golangci-lint | v2.16.0 | Prerequisite. Binary install at this version, per [upstream](https://golangci-lint.run/docs/welcome/install/local/) |

golangci-lint binary lives at `$(go env GOPATH)/bin/golangci-lint`, or on the `PATH`. Do not use `go run` — upstream discourages it (Go version mismatch, untested builds).

## Build Commands

Agents run the build through one script, and [`scripts/stack.sh`](scripts/stack.sh) says what each verb runs:

```bash
scripts/agent-team/build-tool.sh verify                 # the build checks: check-dependencies, check-format, lint, test, build
scripts/agent-team/build-tool.sh verify --feature <id>  # the full gate: the build checks and the harness's own
scripts/agent-team/build-tool.sh test <name>            # one test; without a name, all of them
scripts/agent-team/build-tool.sh apply-fixes            # write formatting and safe lint fixes
scripts/agent-team/build-tool.sh list                   # print every verb
```

People use the Go commands as before:

```bash
go build -o bin/reference             # Build binary
go test ./...                         # Run all tests
go test -race ./...                   # Run tests with race detector (requires CGO)
go fmt ./...                          # Format code
```

Or use Make targets:

```bash
make test        # Run all tests
make test-race   # Run tests with race detector (requires gcc)
make lint        # Run golangci-lint
make lint-fix    # Run golangci-lint with auto-fix
make deps-check  # Verify no prohibited dependencies
make ci          # Full CI pipeline: tidy-check, fmt-check, vet, lint, deps-check, test, build
```

## Lint Troubleshooting

`make lint-fix` auto-fixes: modernize (range int, any, t.Context), perfsprint, errorlint, godot.

| Lint Rule | Fix |
|-----------|-----|
| revive `unused-parameter` | Use `_` for required-by-interface params (HTTP handlers, etc.) |
| revive `unused-receiver` | Use `*TypeName` (drop receiver name) for methods not using receiver |
| revive `redefines-builtin-id` | Rename `min`/`max` params to `lo`/`hi` (Go 1.21+ builtins) |

## Architecture

See [`docs/system-design.md`](docs/system-design.md) for package structure, patterns, guardrails, and dependency policy.

Errors flow through `run()` to `main()`. Wrap errors with context: `fmt.Errorf("context: %w", err)`.

**Dependencies:** Prefer the standard library. New external dependencies require justification. See [`docs/system-design.md#dependency-policy`](docs/system-design.md#dependency-policy) for the approved sources list and prohibited libraries.

## Writing Standards

All documentation, comments, and PRDs must follow the writing standards of the `document-writing` skill (`documentation-standards.md`).

## Testing Strategy

Follow [Google Go Testing Best Practices](https://google.github.io/styleguide/go/best-practices#test-structure).

- **Table-driven tests**: Use explicit field names and `t.Run()` for subtests
- **Useful failure messages**: `t.Errorf("Func(%v) = %v, want %v", input, got, want)`
- **Struct comparison**: Use `github.com/google/go-cmp/cmp` for diff output
- **Test helpers**: Mark with `t.Helper()`, use `t.Cleanup()` for teardown
- **No assertion libraries**: Use standard comparisons, not testify/assert
- **Mocking policy**: Real implementations > stubs > mocks; mock only at system boundaries
- **Coverage**: measured by behavior, as defined in [`docs/testing-principles.md`](docs/testing-principles.md#coverage)

## Scratch Directory

Agents collaborate through `.scratch/` (git-ignored). One feature at a time. Never use system `/tmp` — use `.scratch/tmp/`.

See the `handoff-append` skill's `scratch-contract.md` for structure, file lifecycle, templates, and rules.

## Quality Gate

Before code review, run `scripts/agent-team/build-tool.sh verify --feature <req_id>`. It runs the build checks, the handoff-log validation, the autofix audit and the design-doc sync. Run the conventions map beside it (`python3 scripts/agent-team/grading.py conventions-map`). Every check must pass before invoking reviewers — the `code-quality-gate` skill owns the procedure. If the project uses containers, also run `make podman-build`.

## Documentation Updates

When changing the codebase, follow the Maintenance Rules in the `doc-sync` skill and the Prohibited Patterns in the `document-writing` skill.

## Commit Convention

Format: `<type>(<scope>): <subject>`

### Types

| Type | Use When |
|------|----------|
| `feat` | New feature or capability |
| `fix` | Bug fix |
| `docs` | Documentation only (PRD, system-design, ADRs, README) |
| `style` | Formatting, whitespace, no code change |
| `refactor` | Code change that neither fixes bug nor adds feature |
| `perf` | Performance improvement |
| `test` | Adding or updating tests |
| `build` | Build system, dependencies (go.mod) |
| `ci` | CI/CD configuration |
| `chore` | Maintenance tasks, tooling |

### Scopes

Use the package or component name. Examples:

| Scope | Area |
|-------|------|
| `config` | Configuration loading |
| `server` | HTTP server, endpoints |
| `cli` | Command-line flags |

Omit scope for cross-cutting changes: `refactor: rename FooType to BarType`

### Subject Line Rules

- Imperative mood: "add feature" not "added feature" or "adds feature"
- Lowercase first letter
- No period at end
- Maximum 50 characters
- Complete the sentence: "This commit will ___"
- Name the capability or outcome a reader would search the log for, never the mechanism: `feat: add product workspaces`, not `feat: fan the change set out over members`

### Examples

```
feat(server): add health check endpoint
docs: add ADR for database selection
build: add go-cmp dependency for test comparisons
```

### Breaking Changes

Add `!` after type: `feat(config)!: change poll_interval from seconds to duration string`. Explain the migration in a `BREAKING CHANGE:` footer in the body.
