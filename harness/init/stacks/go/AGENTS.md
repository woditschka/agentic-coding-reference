# AGENTS.md

This file provides guidance to the agent tool working with code in this repository.

## Project Overview

<!-- Template placeholder: `init` replaces the next line with <project-name>: <project-description>. -->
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

## Agent Usage (Mandatory)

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

## Quality Gate

Before code review, run `scripts/agent-team/build-tool.sh verify --feature <req_id>`. It runs the build checks, the handoff-log validation, the autofix audit and the design-doc sync. Run the conventions map beside it (`python3 scripts/agent-team/grading.py conventions-map`). Every check must pass before invoking reviewers — the `code-quality-gate` skill owns the procedure. If the project uses containers, also run `make podman-build`.

## Documentation Updates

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
