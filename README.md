<a href="https://github.com/woditschka/agentic-coding-reference/actions/workflows/checks.yml?query=branch%3Amain+event%3Apush"><img align="right" src="https://github.com/woditschka/agentic-coding-reference/actions/workflows/checks.yml/badge.svg?branch=main&amp;event=push" alt="checks"></a>

# agent-team

*An engineering team behind one conversation.*

Describe a feature. Specialist agents carry it through requirements, design, TDD implementation, review, and grading, working from durable specs that remember what agents forget. You make the merge decision. This repository, the **Agentic Coding Reference**, builds, proves, and ships that team.

**The idea:** this is the funnel good teams have always used, staffed with agents. It starts wide, with an open conversation between you and the experts, and narrows through loops at every scale: test-first inside, review around it, design and requirements around that. Each loop catches what the one inside it cannot, which is how non-deterministic workers, human or model, arrive at a result that holds. It runs frugally in time and in money: work in parallel where it is independent, do only what earns its place, and give each job the expert and the model it needs.

**Seen, not claimed:** [a real recorded run](docs/feature-walkthrough.md) takes a bug report to a reviewed, graded, merge-ready change in 10 minutes for $3.90, catching a paging regression the green test suite missed.

> **TL;DR** — Coding agents forget and drift. Better prompts do not fix that; engineering discipline does. This reference turns TDD, DDD, ADRs, ubiquitous language, and durable specs into the memory and feedback substrate an agentic coding workflow runs on. Decisions survive across sessions. Nested feedback loops catch drift before it compounds. The pipeline is not the point; the disciplines are. Adopt it with `/materialize` or the `agent-team` marketplace plugins, and run it with Claude Code, Copilot CLI, or OpenCode.

## My Journey So Far

The tools change constantly; what holds underneath changes slowly, and that is what I set out to learn. This is my research journey from a chat box to a measured team, a force multiplier a team can own rather than rent.

- **Prompting.** Good answers, no memory. Every session started over.
- **A rules file, then skills.** Conventions and procedures stick. But a skill is a better prompt: it remembers how.
- **A team of experts.** My experiment: give agents the memory and disciplines that have kept human teams coherent for decades. This repository launched here.
- **Automatic routing.** The handoffs route themselves; I stopped being the router and started talking to the experts.
- **Logic into code.** Whatever a rule can decide, a script decides; the model spends its tokens on judgment.
- **Your taste, not mine.** Installed from a marketplace, the way of working is fixed; what to test, how to layer, where the security bar sits are yours.
- **About $5 a feature.** Requirements to a reviewed, graded change, measured version by version on the [public series](evals/results/TREND.md).

## Quick Start

**New to agentic coding?** The [primer](docs/agentic-coding-primer.md) defines the terms this page uses: agent, skill, subagent, hook, MCP, context window, TDD, DDD, ADR. **The idea in 40 minutes:** [the conference deck](https://woditschka.github.io/agentic-coding-reference/deck/) runs in the browser, with a lightning version and recorded eval runs (or [offline from a clone](docs/deck/)). **The idea in one run:** the [feature walkthrough](docs/feature-walkthrough.md) narrates a committed run record by record.

### Install as a plugin

A path into your own project with no clone: run in the project's Claude Code session. This repository is the plugin marketplace.

```bash
> /plugin marketplace add woditschka/agentic-coding-reference
> /plugin install agent-team-spring-boot@agent-team   # or agent-team-go / agent-team-generic
# restart the tool — plugin skills load at session start
> /agent-team:materialize   # scaffold a new project, install the engines; run again after every plugin update
```

The project needs its build in place and `python3` 3.11 or later. The plugins serve Claude Code; a project on Copilot CLI, OpenCode, Mistral Vibe or Codex CLI installs through `/materialize`. Channels and upgrades: the [adoption guide](docs/adoption-guide.md#adopt-in-a-project).

### Try a reference implementation

Needed once: one agent tool installed and a clone of this repository. The tools are [Claude Code](https://code.claude.com/docs/en/overview), [Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli), [OpenCode](https://opencode.ai/docs/), [Mistral Vibe](https://docs.mistral.ai/vibe/code/cli) and [Codex CLI](https://github.com/openai/codex). Mistral Vibe is a target on which 13 of 15 recorded eval runs on v0.6.5 cleared the bench's bar. Codex CLI is an experimental target on which all 15 recorded runs cleared it. Two self-contained samples follow, explicit Go versus convention-driven Spring Boot; each sample's `AGENTS.md` is its authoritative guide.

```bash
git clone https://github.com/woditschka/agentic-coding-reference.git
cd agentic-coding-reference

# Go — samples/go/AGENTS.md
cd samples/go/
make ci                      # the full quality gate; needs Go and golangci-lint (AGENTS.md, Toolchain)

# Java Spring Boot — samples/java-spring-boot/AGENTS.md
cd samples/java-spring-boot/
./gradlew build              # compile, format check, test, package
```

Two more samples: [`samples/generic/`](samples/generic/) carries no build toolchain, and [`samples/product-workspace/`](samples/product-workspace/) runs one product across four repositories (partly built).

### Use with an agent tool

Open any sample directory. Configuration loads automatically, except on Codex CLI, where you trust the project and review its hooks first; one `AGENTS.md` and one `.agents/skills/` tree serve all five tools, with a generated copy in `.claude/skills/` for Claude Code. The Mistral Vibe target is built from Vibe 3.1.5's source and documentation and passes the battery. Of 15 recorded eval runs on v0.6.5, 13 cleared the bench's bar. Its known gaps are listed in the [cross-tool strategy](docs/cross-tool-strategy.md#mistral-vibe-known-gaps). The Codex CLI target is experimental: built from Codex CLI 0.177.3's source and help text, passing the battery, with all 15 recorded eval runs on v0.6.5 clearing the bench's bar in headless sessions. Its known gaps are [listed there too](docs/cross-tool-strategy.md#codex-cli-known-gaps).

```bash
cd samples/go/                     # or samples/java-spring-boot/, samples/generic/
claude                             # or copilot, opencode, vibe, codex
> Let's discuss the feature for rate-limiting the public API
```

The session interviews you, then the specialists take over; every hop is appended to `.scratch/handoff.jsonl`. Watch it from a second terminal with `python3 scripts/agent-team/handoff.py view`.

### Adopt in your own project

One command onboards a new project and upgrades an existing one.

```bash
cd agentic-coding-reference
claude
> /materialize ../my-service       # installs the runtime; project files are kept
```

An upgrade replaces the runtime whole (skills, agents, schemas, `scripts/agent-team/`) and keeps every project-owned file. It works from the current or the previous minor line; an older install is offered a fresh one ([the upgrade window](docs/adoption-guide.md#the-upgrade-window)). What each release asks of your project is in the [changelog](CHANGELOG.md). Those files, and the specialist whose opinion each brief carries:

```text
my-service/
├── AGENTS.md                      # project rules; only the harness-managed chapters inside are replaced; a legacy CLAUDE.md is renamed to it
├── scripts/layout.toml            # stack binding, distribution channel, workspace members
├── scripts/backlog.sh             # the /next tracker connector, unbound until a team binds it
└── docs/
    ├── testing-principles.md      # the test reviewer's opinion: what to test, doubles, naming
    ├── architecture-principles.md # the system-design expert's opinion: layering, DDD tactics, boundaries
    ├── security-principles.md     # the security reviewer's opinion: the security bar
    ├── prd.md                     # stubs the specialists fill as the work proceeds; on existing code,
    ├── system-design.md           #   /derive-briefs fills them from the code first
    ├── ubiquitous-language.md
    └── adr/
```

Then work from the project itself.

```bash
cd ../my-service
claude                             # or copilot, opencode, vibe, codex
> Let's discuss the feature for rate-limiting the public API
```

The steps, the three distribution channels, and the no-clone plugin install are in the [Adoption Guide](docs/adoption-guide.md).

### Make the agent team work your way

**Open-closed.** Closed is the way of working: specialist agents, TDD-first, strategic DDD, XP-style nested loops, and spec-driven delivery through a PRD, a system design, and ADRs. That [kernel](docs/harness-project-api.md#the-kernel--what-no-brief-can-vary) is replaced whole on every upgrade. Open is what the specialists hold as opinion: what to test, how to layer, where the security bar sits. The three house-style briefs ship those as defaults.

**Agreement first.** The human team agrees on what its norms are, then writes that agreement into the briefs. Humans and the agent team then work on the same written basis: every specialist enforces the norms as its own convictions, and every person can read what they are.

**Norms evolve.** The agreement is iterative. When a norm changes, the brief changes with it, and the agent team does the legwork of refactoring the codebase to the new norm at the [whole-codebase level](docs/force-multiplier.md).

**Two habits make the briefs carry.** Write principles with their reasons, not instruction lists: a specialist that knows what a rule protects applies it to the case the list never named ([Principles Over Rigid Rules](docs/agentic-harness.md#principles-over-rigid-rules)). And do not draft them by hand: hold the discussion in the session on the strongest model available and let it write the brief. On existing code, `/derive-briefs` drafts from the source first. [Customize after onboarding](docs/adoption-guide.md#customize-after-onboarding) lists what the project fills, tunes, and declares as its own.

### Go further

- **Choose or configure an agent tool.** [`cross-tool-strategy.md`](docs/cross-tool-strategy.md) holds the rules-file, skill, and agent matrices, the IDE paths, and the tool-choice framework.
- **Run it on Codex CLI.** [`codex-cli.md`](docs/codex-cli.md): an experimental target on OpenAI models, on which all [15 recorded eval runs on v0.6.5](evals/results/TOOLS.md) cleared the bench's bar; what is shared, and the handling that exists there alone.
- **Run it on Mistral Vibe.** [`mistral-vibe.md`](docs/mistral-vibe.md): an additional target on a Mistral model, [measured on the five eval tasks](evals/results/TOOLS.md); what is shared, and the handling that exists there alone.
- **Run it on open-weight models.** [`open-weight-models.md`](docs/open-weight-models.md) maps the two pinned tiers to a provider, per tool.
- **Run it with more than one person.** [`human-teams.md`](docs/human-teams.md): one checkout and one slice per person; claims live in the team's tracker.
- **Run one product across more than one repository.** [`product-workspace.md`](docs/product-workspace.md), partly built: the umbrella and its members, the tiers of truth, the cross-repository change set.

## Why This Exists

To build software that lives for years, and hold it to a high bar on quality and maintainability the whole way. Agents make the building fast. Documentation, tests, and recorded decisions keep a codebase coherent long after any single session, and those are exactly what agent work erodes by default. An agent forgets between one message and the next, the way a human forgets between Friday and Monday. Within days, a project that skips the compensating disciplines drifts: inconsistent terms, re-litigated decisions, this week's architecture contradicting last week's.

The harness answers with the disciplines human teams already built: documentation standards, DDD, TDD, ADRs, ubiquitous language, XP-style nested loops. They become the **memory and feedback substrate** every agent, session, and person reads and writes. **Long-term memory** lives in `docs/`, the durable specs that evolve across features. **Working memory** lives in `.scratch/`, the per-feature handoff log, cleared after merge. A specialist agent team operates it through a file-based pipeline, building one vertical slice at a time. The loop model, the artifact roster, and the handoff contract are in [`agentic-harness.md`](docs/agentic-harness.md).

<p align="center">
  <img src="docs/images/pipeline-flow.drawio.png" width="640" alt="The agentic harness pipeline in three layers: a long-term memory band of durable specs (prd.md, system-design.md, adr/, ubiquitous-language) on top; a vertical specialist flow — product-requirements, system-design, feature-implementer, reviewer roster, change-grader, human — inside four nested loop bands, with requested-flow arrows for consultation, rework, and next-slice; and a short-term memory band of the append-only handoff.jsonl record stream on the bottom. A slim routing layer (route script plus coordinator) sits between the flow and the log it reads.">
</p>

It is for anyone who runs an agentic coding workflow over more than a few sessions. A solo developer driving an agent team past what fits in one conversation. A team where each developer drives their own agent team on a shared codebase. A human-only team that wants the same discipline against the slower drift humans face. The failure modes are the same; only the speed differs.

## Your Part in It

An agent multiplies whatever it is pointed at. Judgment is the scarce input. You supply the design and the standards; the harness supplies the memory, discipline, and execution that amplify them.

- **You decide.** Requirements, design, and standards are yours; the agent does not set them.
- **The agent researches and critiques.** It proves or disproves a direction and surfaces options you had not weighed. It improves the inputs to a decision, not the decision.
- **Design is discovered in the dialogue,** and against real user feedback once a slice ships. What the dialogue produces is captured as memory: **what** to build (`prd.md`), **how** it is structured (`system-design.md`), and **why** it won (`adr/`).

The same collaboration repeats at three flight levels: within a slice, across slices, and over the whole codebase. The whole-codebase level is the review teams skip under deadline; the agent makes it affordable without removing the architect seat. Range is rewarded, not required: a less experienced engineer gets the same scaffolding around their own decisions. The harness amplifies whatever judgment it is given and supplies none that is not there. The levels, the division of work, and the payoff are in [`force-multiplier.md`](docs/force-multiplier.md).

## What It Looks Like in Practice

You type one sentence. The router dispatches each hop: a script for decided transitions, a coordinator for untriaged intake and escalations. Agents read and update long-term memory as they go.

```text
You: "Let's discuss the feature for rate-limiting the public API"

→ root interviews you directly (goals, constraints, non-goals)
  └─ you confirm the exit; your decisions are recorded verbatim (intake-decision)
→ product-requirements-expert judges the quoted intake cold
  └─ writes docs/prd.md + ubiquitous language · appends prd-entry (schema-validated)
→ system-design-expert triages the slice against durable memory
  └─ verdict "new" · writes docs/system-design.md + an ADR · appends design-block
→ feature-implementer runs the TDD inner loop (red → green → refactor)
  ├─ a question the triage missed? consultation-request → answer → control
  │  returns to the implementer, never forward
  └─ appends build-pass (quality gate: build, test, lint, deps-check)
→ reviewer roster in parallel: security · code-quality · tests · docs
→ change-grader (advisory): how much human attention the passing change
  deserves — nothing auto-merges; you make the merge decision
```

The trace above is schematic. The [feature walkthrough](docs/feature-walkthrough.md) narrates a committed run record by record: ledger, review findings, fix routing, escalation, grade, and cost included. Each step either updates a durable spec in `docs/` or appends to the schema-validated log in `.scratch/`. The filesystem is the coordination layer: auditable, interruptible, tool-agnostic.

## The Eval Bench

Claims about agent harnesses are cheap; measurements are not. **The series is public:** [`TREND.md`](evals/results/TREND.md) prices every released harness version against one fixed subject project, reporting cost per pass, waste, and wall, straight down the versions. Every figure is regenerated from the committed run folders, never hand-edited. The [eval bench](evals/README.md) holds the method: frozen prompts, a machine-verified bar, and an advisory blind judge that keeps quality drift visible. The bench caught its first cost regression in this repository; the fix landed as [ADR 2026-08-07](docs/adr/2026-07-18-design-truth-mid-slice.md) with engine tests pinning it.

**The same tasks on three tools:** [`TOOLS.md`](evals/results/TOOLS.md) shows v0.6.5 on Claude Code, Codex CLI and Mistral Vibe. It gives time, cost, what each tool built and how one judge scored it. It describes each tool and ranks none.

<p align="center">
  <img src="docs/images/eval-trend.drawio.png" width="720" alt="Five aligned panels across every measured harness version: cost of a clearing rep with rolling-mean trends per feature task, falling to between $3 and $6 at v0.4.8, and a flat one-dollar refusal line; each task's median delivery wall in the same encoding; burn rate in dollars per minute, its trends between $0.30 and $0.45 across the series; reliability at 100 percent apart from two single-version dips, with the known-defect clear rate dashed beneath it as a rolling mean, below a third through v0.3.9 and climbing to 100 percent by v0.4.1; and blind-judge quality as one line per rubric facet: doc-fit near 5 throughout, design-fit stepping from about 3.4 to 4 at the first model change and reaching about 4.5, test-quality and maintainability rising from about 3.4 to 4; dashed rules mark the two model changes">
</p>

> The figure is a dated snapshot; its subtitle carries the stamp. [`TREND.md`](evals/results/TREND.md) is the live series it summarizes, with per-rep links and the dated operator notes.

## Under the Hood

- **Understand the machinery in depth.** [`agentic-harness.md`](docs/agentic-harness.md): how the harness behaves, the four-loop model, slice definition, agent roster, handoff contract, grading, recovery.
- **Study the architecture or migrate stepwise.** [`specialist-agent-workflow.md`](docs/specialist-agent-workflow.md): design principles, capability progression, canonical layout, migration playbook.
- **Look up a harness term.** The [glossary](docs/glossary.md) holds the working vocabulary, each entry linking its canonical home.
- **Measure a harness version.** [`evals/README.md`](evals/README.md) prices cost per pass against a fixed SUT; the results are in [`TREND.md`](evals/results/TREND.md).
- **Understand why the harness evolved this way.** [`docs/adr/`](docs/adr/) is the decision log; it pairs with the [project history](docs/project-history.md), the pre-launch narrative and the dated milestone timeline.
- **See what the design draws on.** [`references.md`](docs/references.md) lists the external sources by theme, including the ones that argue against it.
- **Maintain this reference.** [`AGENTS.md`](AGENTS.md) holds the maintainer loop and root skills; [`harness/README.md`](harness/README.md) holds the source tree, scripts, and battery.

## Disclaimer

This is a personal learning project. It documents patterns and ideas the author explored while experimenting with AI coding agents.

Use anything here freely under the [MIT License](LICENSE), but at your own risk. Evaluate everything yourself before applying it to your own work.

This project is not affiliated with, endorsed by, or sponsored by Anthropic, GitHub, OpenAI, Mistral AI, the OpenCode project, the Spring project, or any other vendor or project mentioned in this repository. All product names, trademarks, and registered trademarks are the property of their respective owners and are used here solely for identification and descriptive purposes.

## License

[MIT License](LICENSE)

The eval bench runs on a fork of [Spring Petclinic](https://github.com/spring-projects/spring-petclinic), licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0). The recorded diffs under `evals/results/` change that code and quote parts of it, which stay under that license.
