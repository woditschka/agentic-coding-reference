<!-- harness: 2026-12-11 -->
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

**Rule:** Always use specialized agents for feature development. Do not implement features directly.

For the harness shape — the four nested loops, the slice definition, agent roles, and the handoff contract — see the `handoff-routing` skill's `agentic-harness.md`. For the portability rules every harness edit must respect (no ADR/REQ references in harness prose; no runtime-specific numbers in harness text), see its § Harness Invariants.

### Pipeline Routing

Mid-slice, run `python3 scripts/agent-team/handoff.py route --record` after each dispatch returns and follow its decision. Dispatch exactly the agents it names: the flag records the decision, and an agent it does not name is refused at its first append. A dispatch returns when the agent's completion arrives, never when the tool call does: a background agent still running means the turn is not over. The JSON names the decision kind (`dispatch`, `blocked`, `escalate`), the next agent(s), the matched `rule`, and the context to relay; `blocked` always halts for a human. A halt stops dispatches, never the conversation: discuss it with the human for as long as wanted. The human's instruction at a halt is its answer. Append it verbatim as a `human-decision` record naming the `halt_line` the decision printed, with `outcome` `continue` or `stop`. Never compose that text, and never answer for the human. A dispatch the human or the coordinator orders off the table is recorded with `route-override` first, then dispatched; `route --record` runs again only after that agent returns. An override is refused while a halt has no answer. On `halt-answered`, record the dispatch the human ordered. When the answer named none, ask what should run next, once. Dispatch the `pipeline-coordinator` only for `escalate` decisions and for classifying an untriaged fresh request — never for a transition `route` already decided. A pick the `next` skill already triaged — `route`'s `no-active-slice` escalate included — records its `intake-decision` and follows the `intake-ready` dispatch. A recovery dispatch assembles its prompt from the section the `handoff-routing` skill § Handoff Conditions maps to the decision's `rule`; any decision may carry a paste-ready `prompt_note` — append it verbatim as the prompt's final sentence, composing no round context. A decision with `answer_line` relays the human's answer at that line verbatim (`handoff-routing` § Blocking). For direct invocation when the target agent is known, use the agent selection table in the `handoff-routing` skill.

**Discussions run in root.** A feature or architecture discussion is a conversation, and subagents cannot converse — root conducts it per `agentic-harness.md` § Conversations Stay in Root (the `handoff-routing` skill). Slice intake runs under the `intake` skill and exits by recording an `intake-decision` — the owner's request and decisions, quoted verbatim. A design discussion loads `design-validation` directly. `route` then dispatches the product expert on the record, even when recorded non-goals make the outcome look foregone. In the discussion root speaks as the owning expert and holds a position. It writes none of the outcome: the requirements and design documents are the dispatched specialist's to write, and in what root records and hands to a specialist it relays and quotes. A specialist can open one mid-dispatch: a `consultation-request` targeting `human` halts the pipeline (`human-consultation`) until root records the human's answer as the `consultation-response`. When the intake recorded the owner absent (`owner_present: false`), `route` resumes the requester on the recorded decisions instead (`owner-absent`), once; root relays the decisions and composes no answer. A scope question never ends the session in prose. When no reply can arrive — or when unsure — record and proceed: fresh intake seeds an `intake-decision` from the request as stated; a mid-slice question dispatches the owning expert with the question as stated. A conflict pauses as its recorded `consultation-request`, never an unrecorded refusal. The shortcut covers questions, never answers: root never authors a `consultation-response`, and `author: "human"` marks a human's actual words. Absent a reply, the recorded pause is the session's correct end. The seed license lapses while a `consultation-request` targeting `human` is pending: that pause resolves only through the human's reply, never through a re-seeded intake. An answer that only restates the request decides nothing — the request is never the override.

**Skip agents for** work that leaves no pipeline artifact to audit: git operations, one-off commands, answering questions about the codebase. A scope decline is never artifact-less: the expert's `consultation-request` is the deliverable, so the conflict dispatches rather than ends the session. **Use review agents for** formal code reviews: "review changes" or "review code" triggers the review agents, never direct implementation.

### Surfacing reviewer and grader output

A subagent's final message returns as a tool result; the user sees only what the orchestrator relays. Report each reviewer's verdict — `approved`, `changes_requested`, or `blocked` — and relay the findings behind anything short of approval. Relay the change-grade report (verdict, rationale, per-facet notes) verbatim: it is the human's merge-decision signal, and nothing downstream acts on it. Summaries suffice for the pipeline's other internal hops. The `change-grader` runs as the terminal advisory hop unless `auto_grade = false` disables it.

### Orchestrator economy

Orchestrator prose is cache-written once, then cache-read on every later turn — keep root turns thin.

- **Relay, don't restate.** A relayed verdict or report needs no preceding paraphrase.
- **One line per routine hop.** Name the dispatch and its reason, take it, report the result.
- **Drop the filler.** Cut preambles ("Now let me…") and recaps of state already visible in the transcript.

Trimming covers connective prose, never content a hop exists to deliver. The human-facing surface stays in full: a discussion with the human, every non-`approved` verdict with its findings, the verbatim change-grade relay, decision rationale, and questions put to the human.

### Confirmation Discipline

AGENTS.md is the legitimate channel for pre-authorizing routine activity, and pipeline work is routine. Authorization granted for a slice covers every routine hop inside that slice until the user scope-limits. Do not re-ask the user to second-guess a clean `route` or `pipeline-coordinator` decision.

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

### Tool-call budget

The Claude Code SDK caps assistant messages at a fixed number of tool calls per dispatch. A dispatch that reaches the cap **truncates and stops**. A cap-hit is a length signal, not a scope verdict: recovery continues the same slice, cheapest first:

- A bare `continue` resume of the stopped subagent (§ Agent teams and the continue hook) — context intact; the fast-path when the runtime offers it.
- A fresh re-dispatch from a red checkpoint's partial-artifact record.
- A fresh re-dispatch with no checkpoint — the dispatch re-derives progress from the working tree and the inbound records.

Do not narrate "Truncated at N tool calls. Continuing." — recovery runs through these mechanisms, not prose. Re-split is reserved for a slice that spans more than one behavior; non-convergent continuation escalates to re-triage.

**Rule:** When a task plausibly needs many tool calls in one turn, dispatch a subagent up front. Prefer the most specific persona that fits: `Explore` for code search beyond a couple of targeted lookups, or a specialist from the `handoff-routing` table. `general-purpose` is dispatched only when **both** hold:

1. **No named persona fits.** Walk the built-ins and the project agents (the `handoff-routing` skill's `agentic-harness.md` § Specialist Agents). A recurring `general-purpose` shape signals extracting a dedicated agent, not re-use.
2. **The Scoping Pre-Check is written into the dispatch prompt** — the tool-call estimate and, where the role's contract names one, the checkpoint milestone.

Per-role budgets and the Scoping Pre-Check / Partial-Artifact Contract are owned elsewhere: each agent's `toolCallBudget` front-matter, and the `tdd-workflow` and `review-workflow` skills. Do not restate the numbers or record shapes here.

### Agent teams and the continue hook

The project turns on Claude Code's experimental agent-teams capability (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in `.claude/settings.json`), so a truncated dispatch can resume in place with a bare `continue`. A `PreToolUse` hook (`sendmessage-continue-only.py`) allows only the literal `continue` and denies everything else, failing closed. On the copy and manifest channels it lives in `.claude/hooks/`, registered in the same settings file; on marketplace the plugin ships and registers it from its cache. The invariant: a resume may not carry new instructions — all new work is a fresh, schema-validated dispatch on `.scratch/handoff.jsonl`, so the resume channel can never bypass the auditable handoff log. Use `SendMessage` only for the bare-`continue` resume — never for peer-to-peer coordination (or the agent-teams `TeamCreate`/teammate model) that bypasses the log. With a committed runtime, commit the hook and `settings.json` together. A registered hook whose file is missing makes `python3` exit with status 2, which Claude Code reads as a block on that tool call. The flag is project-scoped (`.claude/settings.json` `env` block), not a user-level default.

### Skills (Portable Workflow Knowledge)

Pipeline logic lives in skills, not in agent definitions. They sit in `.agents/skills/` in the project, where Copilot CLI, OpenCode, Mistral Vibe and Codex CLI read them. Claude Code reads `.claude/skills/`, a copy the installer rewrites from `.agents/skills/` on every run: edit a skill in `.agents/skills/`. On the marketplace channel Claude Code reads them from the plugin cache.

| Skill | Purpose |
|-------|---------|
| `handoff-routing` | Routing table, handoff conditions, gates, recovery, root-applied procedures, state files |
| `handoff-append` | The writer contract for the handoff log: sanctioned append form, append-only discipline, permission setup |
| `handoff-board` | The reader board for the handoff log: render each slice to the terminal (header, review matrix, timeline) |
| `prd-authoring` | PRD format, boundary rules, requirement template |
| `tdd-workflow` | TDD cycle process, design-check decision tree, document ownership |
| `code-quality-gate` | The quality gate: required checks, autofix audit, completion criteria |
| `review-workflow` | Review process, feedback tags, output format, partial-artifact contract; reference tables in its `reference.md` |
| `code-quality-review` | Stack-specific code quality checklist, design placement, scope and vocabulary |
| `test-review` | Test placement and quality checklist, security testing, dynamic analysis |
| `security-checks` | Security checklists, threat model, severity, supply chain verification |
| `design-validation` | Architectural validation checklist for feature approval |
| `new-feature` | Clear scratch directory, start fresh feature context |
| `intake` | Slice intake as a live discussion under the product expert's contract; exits by recording the owner's decisions verbatim (`intake-decision`) |
| `adr-template` | ADR format, naming conventions, when to create |
| `audit-agents` | Audit agent config for consistency, coherence, cross-tool parity |
| `change-grading` | Grade a passing change for how much human attention it deserves before merge (advisory) |
| `document-writing` | Writing standards every author follows; review checklist, validation categories, and prohibited patterns the doc-reviewer enforces |
| `doc-sync` | Synchronize documentation with codebase after implementation |
| `doctor` | Deterministic blocking validation of the project against the harness-project API (brief roster, sections, slots, channel invariants, the rules file) |
| `derive-briefs` | Draft the `docs/` briefs by surveying an existing codebase, marking every statement derived, confirmed, or not recoverable |
| `audit-docs` | Audit `docs/` against the high bar — runs the doctor (structure) then the advisory judgment review, each doc individually and cross-document |
| `ship-it` | Run quality gate, commit, and push in one step |
| `prepare-ship` | Close a feature before it ships. Draft ADRs, those not yet on the default branch, fold into one per decision; unpushed commits regroup into one per concern after one confirmation; the whole-feature review closes it. Never rewrites a commit a remote holds, never pushes |
| `next` | Reset scratch and rank the next requirement from the PRD, git history, and the tracker connector |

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
| golangci-lint | v2.15.0 | Prerequisite. Binary install at this version, per [upstream](https://golangci-lint.run/docs/welcome/install/local/) |

golangci-lint binary lives at `$(go env GOPATH)/bin/golangci-lint`, or on the `PATH`. Do not use `go run` — upstream discourages it (Go version mismatch, untested builds).

## Build Commands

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
- **Coverage**: target and scope defined in [`docs/testing-principles.md`](docs/testing-principles.md#coverage)

## Scratch Directory

Agents collaborate through `.scratch/` (git-ignored). One feature at a time. Never use system `/tmp` — use `.scratch/tmp/`.

See the `handoff-append` skill's `scratch-contract.md` for structure, file lifecycle, templates, and rules.

## Quality Gate

Before code review, run `make ci`. All checks (tidy-check, fmt-check, vet, lint, deps-check, test, build) plus the design-doc sync (`python3 scripts/agent-team/grading.py contracts-sync --feature <req_id>`), the conventions map (`python3 scripts/agent-team/grading.py conventions-map`), the autofix audit (`python3 scripts/agent-team/handoff.py audit-autofix`) and the handoff-log validation (`python3 scripts/agent-team/handoff.py validate`) must pass before invoking reviewers — the `code-quality-gate` skill owns the procedure. If the project uses containers, also run `make podman-build`.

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
