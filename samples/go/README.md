# Go Reference Implementation

Agentic coding patterns applied to Go. 11 specialist agents, 26 skills (24 shared across stacks, two for the GoLand oracle), and a Makefile-based toolchain, configured for Claude Code, Codex CLI, GitHub Copilot CLI, Mistral Vibe, and OpenCode. The Mistral Vibe target is built from Vibe's source and documentation and passes the battery; one slice has run end to end on Vibe.

## Build and Test

```bash
make test        # Run all tests
make lint        # Run golangci-lint
make ci          # Full pipeline: tidy-check, fmt-check, vet, lint, deps-check, test, build
```

## Toolchain

| Tool | Version |
|------|---------|
| Go | 1.27 |
| golangci-lint | v2.16.0 |

Both are prerequisites. `make lint` stops with the version it needs and upstream's install page when the linter is missing or is another version.

## Use with an Agent

Open this directory in an agent tool. Configuration loads automatically.

```bash
claude          # Claude Code
copilot         # Copilot CLI
opencode        # OpenCode
vibe            # Mistral Vibe; trust the folder on first start
codex           # Codex CLI
```

Start a feature: *"Add a health check HTTP endpoint."* The pipeline coordinator reads `.scratch/` state and routes to the correct specialist.

## Agent Pipeline

```
coordinator → requirements-expert → design-expert → implementer → review-planner (gray zone only) → reviewer roster (parallel) → change-grader (advisory)
```

| Agent | Model | Role |
|-------|-------|------|
| pipeline-coordinator | Sonnet | Classify requests, route to specialists |
| product-requirements-expert | Opus | Write PRD, define scope |
| system-design-expert | Opus | Validate architectural fit |
| feature-implementer | Opus | TDD implementation |
| review-planner | Sonnet | Size the review roster for gray-zone changes |
| code-quality-reviewer | Sonnet | Google Go Style Guide compliance, design placement, scope and vocabulary |
| test-reviewer | Sonnet | Test pyramid and placement, coverage, edge cases |
| security-reviewer | Opus | OWASP, supply chain, Go-specific |
| doc-reviewer | Sonnet | Documentation coherence |
| change-grader | Opus | Advisory grade: how much human attention the passing change deserves |

Agents are thin wrappers. Workflow logic lives in portable skills under `.agents/skills/`. Handoff conditions live in the `handoff-routing` skill; the scratch directory lifecycle in the `handoff-append` skill's [`scratch-contract.md`](.claude/skills/handoff-append/scratch-contract.md).

## Template Skills

This implementation doubles as a project template. Materializing runs from the monorepo root, which auto-detects the target's stack. See the [Adoption Guide](../../docs/adoption-guide.md).

| Skill | Purpose |
|---------|---------|
| `/materialize <path>` (root) | Push agent pipeline into a new project (init) or raise the bar on an existing one (upgrade) |

## Customization After Materializing

1. Fill `docs/prd.md` with requirements
2. Fill `docs/system-design.md` with architecture
3. State the security profile in `docs/system-design.md` (Security Context and Threat Model); the `security-reviewer` agent reads it there
4. Run the `doctor` skill (blocking) and `/audit-agents` to validate

## Structure

```
.
├── AGENTS.md                       # Project rules (all five tools read this)
├── Makefile                        # Build, test, lint, ci targets
├── main.go                         # Entry point
├── internal/                       # Application packages
├── scripts/                        # Harness tooling (handoff log access, change-grader extractor)
├── .claude/
│   ├── agents/                     # 11 Claude Code agents
│   ├── hooks/                      # Five Claude Code hook guards
│   ├── skills/                     # Claude Code's generated copy of .agents/skills
│   └── templates/                  # Scratch file templates
├── .agents/skills/                 # Portable skills (incl. doctor, audit-agents)
├── .github/agents/                 # 11 Copilot agents
├── .opencode/agents/               # 11 OpenCode agents
├── .vibe/                          # 11 Mistral Vibe agents, and the project config
├── .codex/                         # 11 Codex CLI agents, hooks, and the project config
├── docs/                           # Project-owned briefs: PRD, system design, ADRs, vocabulary, testing + architecture principles
├── deploy/                         # Dockerfile
└── .scratch/                       # Agent workspace (git-ignored)
```

## More Information

- **Agent harness overview (loops, agents, handoff contract):** [`.agents/skills/handoff-routing/agentic-harness.md`](.agents/skills/handoff-routing/agentic-harness.md)
- **Full agent reference:** [`.claude/agents/README.md`](.claude/agents/README.md)
- **Project instructions:** [`AGENTS.md`](AGENTS.md)
