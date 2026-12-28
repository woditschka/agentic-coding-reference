---
name: upgrade-deps
description: >-
  Check pinned tool, plugin, and dependency versions across the Go and
  Java Spring Boot samples and the bookstore workspace members — including the init skeletons
  that restate them — plus the SHA-pinned GitHub Actions in the root CI
  workflow, the agent model pins with the [open-weight.models] keys in
  tools/agent-dev/*.toml that restate them, the Vibe, OpenCode, Codex and linter pins
  of the dev image, and the dated pricing override in
  the harness-stats accounting, against upstream stable releases. Reports drift as a table, applies
  approved bumps to build files, version tables, and workflow pins, and
  verifies each change.
compatibility: claude-code
metadata:
  version: "1.0"
  author: team
---

# upgrade-deps

## Scope

| Scope | What It Checks |
|-------|---------------|
| *(all)* | Go and Java samples, the root CI workflow actions, the battery's Python tools, the agent model pins, and the dated pricing overrides |
| `go` | `samples/go/go.mod`, `samples/go/Makefile`, `samples/go/README.md`, `samples/go/AGENTS.md`, `harness/init/stacks/go/AGENTS.md` |
| `java` | `samples/java-spring-boot/build.gradle`, `samples/java-spring-boot/gradle/wrapper/gradle-wrapper.properties`, `samples/java-spring-boot/README.md`, `samples/java-spring-boot/AGENTS.md`, `samples/java-spring-boot/docs/system-design.md`, `harness/init/stacks/java-spring-boot/AGENTS.md`, and the bookstore members under `samples/product-workspace/` (three `build.gradle`, three wrapper properties, the workspace `README.md`) |
| `actions` | `.github/workflows/*.yml` (SHA-pinned GitHub Actions) |

## Pinned Versions (source of truth)

### Go sample

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| Go release line | `samples/go/go.mod` (`go` directive), `samples/go/README.md`, `samples/go/AGENTS.md`, `harness/init/stacks/go/AGENTS.md` | https://go.dev/doc/devel/release |
| golangci-lint | `samples/go/Makefile` (`GOLANGCI_LINT_VERSION`), `samples/go/README.md`, `samples/go/AGENTS.md`, `harness/init/stacks/go/AGENTS.md`, `tools/agent-dev/Dockerfile` (`ARG GOLANGCI_LINT_VERSION`; the dev images need a rebuild after the bump), `.github/workflows/checks.yml` (`GOLANGCI_LINT_VERSION`, with `GOLANGCI_LINT_SHA256` of the asset `golangci-lint-<version>-linux-amd64.tar.gz`) | https://github.com/golangci/golangci-lint/releases |
| Direct Go modules | `samples/go/go.mod` (require block) | `go list -m -u all` |
| Container base images | `samples/go/deploy/Dockerfile` (`FROM ...`) | Image registry (Docker Hub / gcr.io) |

Note: Dockerfile tags like `golang:1.27` and `distroless/static-debian13:nonroot` are deliberate floats — they track the latest patch within a pinned minor/distro line. Bump the minor/distro suffix only when the Go directive in `go.mod` moves or when distroless upstream changes its default distro.

### Java Spring Boot sample and the bookstore members

The bookstore members (`samples/product-workspace/bookstore-api`, `-backend`, `-web`) restate every Java pin below in their own `build.gradle` and wrapper properties, and the workspace `README.md` and `bookstore/AGENTS.md` restate toolchain lines; `deps-report.py` holds them to the Java sample's value. A Java bump edits all of them together.

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| Java toolchain | `build.gradle` (`languageVersion`), `README.md`, `AGENTS.md`, `harness/init/stacks/java-spring-boot/AGENTS.md`, `.github/workflows/checks.yml` (`java-version`) | *(none — held at current LTS; see Java rule in Step 2)* |
| Gradle wrapper | `gradle/wrapper/gradle-wrapper.properties` (`distributionUrl`), `README.md`, `AGENTS.md`, `docs/system-design.md`, `harness/init/stacks/java-spring-boot/AGENTS.md` | https://gradle.org/releases/ |
| Spring Boot plugin | `build.gradle` (`org.springframework.boot`), `README.md`, `AGENTS.md`, `harness/init/stacks/java-spring-boot/AGENTS.md` | https://github.com/spring-projects/spring-boot/releases |
| Spring Dependency Management plugin | `build.gradle` (`io.spring.dependency-management`) | https://github.com/spring-gradle-plugins/dependency-management-plugin/releases |
| Spotless plugin | `build.gradle` (`com.diffplug.spotless`) | https://github.com/diffplug/spotless/releases |
| google-java-format | `build.gradle` (`googleJavaFormat(...)`) | https://github.com/google/google-java-format/releases |
| Spring Modulith BOM | `build.gradle` (`mavenBom 'org.springframework.modulith:spring-modulith-bom:X'`) | https://github.com/spring-projects/spring-modulith/releases |
| Starter/BOM-managed deps | `build.gradle` dependencies | Spring Boot / Modulith BOM (no explicit version) |
| protobuf Gradle plugin | `bookstore-api/build.gradle` (`com.google.protobuf`) | https://plugins.gradle.org/plugin/com.google.protobuf |
| grpc-java | `bookstore-api/build.gradle` (`grpcVersion`) | Spring Boot's managed `io.grpc` version for the pinned Boot release (dependency-versions appendix); moves with the Boot bump, never ahead of it |
| protobuf-java | `bookstore-api/build.gradle` (`protobufVersion`) | Spring Boot's managed `com.google.protobuf` version, same rule |

### Root CI workflow

The CI workflow pins each GitHub Action to a full commit SHA with a `# vX.Y.Z` comment — supply-chain hardening (ADR [2026-07-02-tiered-maintainer-workflow](../../../docs/adr/2026-07-02-tiered-maintainer-workflow.md)). The SHA and the comment must always name the same release; bump them together.

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| actions/checkout | `.github/workflows/checks.yml` (`uses: actions/checkout@<sha> # vX.Y.Z`) | https://github.com/actions/checkout/releases |
| actions/setup-python | `.github/workflows/checks.yml` (`uses: actions/setup-python@<sha> # vX.Y.Z`, twice in the `python-floor` job) | https://github.com/actions/setup-python/releases |
| actions/setup-java | `.github/workflows/checks.yml` (`uses: actions/setup-java@<sha> # vX.Y.Z`) | https://github.com/actions/setup-java/releases |
| actions/setup-go | `.github/workflows/checks.yml` (`uses: actions/setup-go@<sha> # vX.Y.Z`) | https://github.com/actions/setup-go/releases |
| hadolint | `.github/workflows/checks.yml` (`HADOLINT_VERSION`, `HADOLINT_SHA256`) | https://github.com/hadolint/hadolint/releases (asset `hadolint-linux-x86_64`) |
| actionlint | `.github/workflows/checks.yml` (`ACTIONLINT_VERSION`, `ACTIONLINT_SHA256`) | https://github.com/rhysd/actionlint/releases (asset `actionlint_<version>_linux_amd64.tar.gz`) |

Note: track the pinned major line (v5 → latest v5.x) by default; a new major (v5 → v6) needs confirmation, like Spring Boot.

The two linters run in CI alone, outside the battery. A bump moves the version and the digest together. Read the digest from the release's asset list (`digest` in the GitHub releases API), never from a downloaded file. When both are installed on the host, run `hadolint tools/agent-dev/Dockerfile` and `actionlint` after a bump and report new findings; when not, say so and continue.

### The battery's Python tools

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| ruff, mypy, bandit | `tools/agent-dev/Dockerfile` (`'ruff==…' 'mypy==…' 'bandit==…'`), `.github/workflows/checks.yml` (three `pipx install` lines), and for ruff `pyproject.toml` (`required-version`) | https://pypi.org/project/ruff/, https://pypi.org/project/mypy/, https://pypi.org/project/bandit/ |

The battery's toolchain-pins step fails when the sites disagree, so a bump moves all of them in one commit. The dev images need a rebuild after it, and the host's own installs are the user's to update. A newer ruff may format differently. The battery only checks the format, so update the host's ruff first, run `ruff format`, and commit the result with the bump.

### claude-vm's Ubuntu image

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| Ubuntu Server image (claude-vm) | `tools/agent-vm/agent_vm_parallels.py` (`IMAGE`, `IMAGE_URL`, `IMAGE_SHA256`). The release line is also checked in `tools/agent-vm/guest/provision.sh` (`VERSION_ID`) | https://cdimage.ubuntu.com/releases/26.04/release/ (`SHA256SUMS`) |

A new point release takes the older image off the server, and `claude-vm create` then fails at the download. Move the name and the digest together, then build a VM once. A new release line needs confirmation and the whole of `claude-vm check-protections --all`.

### Agent model pins

The two model tiers are pinned per tool in the harness agent frontmatter ([ADR 2026-06-11](../../../docs/adr/2026-06-11-model-tiering.md)). A same-tier release is drift this skill reports. A move is a deliberate edit with an in-file ADR amendment, never a local pin change.

| Item | Pinned In | Upstream source |
|------|-----------|-----------------|
| Opus and Sonnet tier pins | `harness/core` and `harness/stacks/*` agent frontmatter (`.claude/agents`, `.github/agents`, `.opencode/agents`), the `audit-agents` skill's mapping table, `docs/cross-tool-strategy.md` § Agents / Subagents, and `docs/open-weight-models.md`. The `[open-weight.models]` keys in `tools/agent-dev/claude-dev.toml` and `opencode-dev.toml` restate them, and a tools test holds them equal to the frontmatter pins. No check covers six further restatements: the run and judge pins in `evals/config.toml`, the `/scan-plugins` model default, the frontmatter example in `docs/specialist-agent-workflow.md`, both install skills and `tools/agent-dev/README.md` | https://platform.claude.com/docs/en/models/overview (Claude Code id); https://docs.github.com/en/copilot/reference/ai-models/supported-models (Copilot names); https://openrouter.ai/anthropic (OpenCode slug) |
| Vibe model alias | The one `active_model` alias in the `.vibe/agents` heads under `harness/core` and `harness/stacks/*`, restated as `VIBE_MODEL_PIN` in `harness/verify_harness/checks/sync.py`. The `[open-weight] model` and `[open-weight.models]` keys in `tools/agent-dev/vibe-dev.toml` restate it; a renamed alias leaves the key inert. An alias Vibe does not build in is defined by the `[[models]]` entry in `harness/init/core/.vibe/config.toml`, which names the release Mistral's API serves, its prices and the `thinking` level, and the samples' configs copy it. `VIBE_BUILT_IN_ALIASES` in `harness/core/scripts/agent-team/doctor.py` restates the aliases Vibe builds in | https://github.com/mistralai/mistral-vibe (`DEFAULT_MODELS` in `vibe/core/config/vibe_schema.py`, the built-in aliases); https://docs.mistral.ai/getting-started/models/models_overview/ (a model Vibe does not build in) |
| Mistral Vibe major line (vibe-dev image) | `tools/agent-dev/Dockerfile` (`ARG VIBE_VERSION`) and `VIBE_MAJOR` in `tools/agent-dev/agent_dev_profiles.py`, a bare major the stage installs as the pip range `==<major>.*`; a tools test holds the two equal. A new release on the line means re-reading the `VIBE_*` variable names, the telemetry switch and the config layer order in its source, and restamping the release named in the profile's comment and the `tools/agent-dev/README.md`. A bump to the next major needs confirmation | https://pypi.org/project/mistral-vibe/ |
| OpenCode major line (opencode-dev image) | `tools/agent-dev/Dockerfile` (`ARG OPENCODE_VERSION`) and `OPENCODE_MAJOR` in `tools/agent-dev/agent_dev_profiles.py`, a bare major that npm resolves to the newest release of that line; a tools test holds the two equal. A bump to the next major means re-reading four things on that line: the settings variable (`OPENCODE_CONFIG_CONTENT`) and its keys, the service switch, the state directories and the proxy variables. The `tools/agent-dev/README.md` § opencode-dev facts are then updated. A new major may also be a new package, as 2.x was | https://www.npmjs.com/package/@opencode/cli |
| Codex CLI release (codex-dev image) | `tools/agent-dev/Dockerfile` (`ARG CODEX_VERSION`) and `CODEX_DEFAULT_VERSION` in `tools/agent-dev/agent_dev_profiles.py`, both `latest`: the image installs the newest release at each build, so there is no pin to bump; a tools test holds the two equal. The build's version run fails a release that drops a flag the launcher passes. It does not catch five things. Each is re-read on a run when upstream has moved a minor line. They are the system config layer at `/etc/codex/config.toml` and the keys the launcher writes, the meaning of the sandbox and approval flags, the home layout, the hosts in `codex-dev.toml`, and the proxy variables. The release named as last read in the profile's comment and `tools/agent-dev/README.md` § codex-dev is then updated | https://www.npmjs.com/package/@openai/codex |

A launcher fact re-read on a newer release also moves `facts_version` in that tool's profile in `tools/agent-dev/agent_dev_profiles.py`, for all four commands. Each image build prints it beside the release it installed.

### Dated pricing overrides

| Item | Pinned In | Action |
|------|-----------|--------|
| Sonnet 5 / 5.5 / 5.6 pricing override | `tools/harness-stats/accounting.py` (`PRICE_OVERRIDE`, and `CACHE_READ_MULT_OVERRIDE` 0.05× for Sonnet 5.5 and 5.6; vendored copy gated by battery 2d) | **No action** — the $2/$10 introductory rate became the standard Sonnet 5 price on 2026-08-22 (the code comment cites the announcement), so the override is permanent. Sonnet 5.5 (released 2026-09-28) and Sonnet 5.6 (released 2026-12-21) list at the same $2/$10, matched by the same `sonnet-5` needles, and read cache at $0.10/MTok where Sonnet 5 reads at $0.20. On each run, confirm against platform.claude.com pricing that both rates still hold for the three releases; only a real price change reopens this row. |
| Opus 5.5 / 5.6 pricing override | `tools/harness-stats/accounting.py` (`PRICE_OVERRIDE` $4/$20 and `CACHE_READ_MULT_OVERRIDE` 0.05×, one entry per release; vendored copy gated by battery 2d) | **No action** — Opus 5.5 and Opus 5.6 (released 2026-12-21) list below the Opus family ($5/$25, 0.10× reads) on a durable basis. On each run, confirm against platform.claude.com pricing that both rates still hold for both releases; only a real price change reopens this row. |
| Mistral Vibe price table | `evals/run_vibe.py` (`PRICES`, per-million input, cached-input and output prices by model alias, with the release and date they were read on) | On each run, compare against the model catalog bundled with the newest `mistral-vibe` release on the pinned major line. For a model that catalog lacks, compare against Mistral's own model page or announcement. Update the figures and the dated comment together, and the same prices in the `[[models]]` entry of `harness/init/core/.vibe/config.toml`. A model alias the table lacks yields tokens and no cost, never a wrong figure |
| Codex model price table | `evals/run_codex.py` (`PRICES`, per-million fresh-input, cached-input, cache-write and output prices by model, short and long context, with the date they were read on, and `SHORT_CONTEXT_TOKENS`) | On each run, compare against OpenAI's API pricing page, standard tier, for the two models the Codex agent heads pin. A changed price, a changed context bound or a changed pin updates the table and its date. The table prices a local run's estimate and enters no trend. |
| Haiku 5.5 pricing override | `tools/harness-stats/accounting.py` (`PRICE_OVERRIDE` $0.10/$0.50, vendored copy gated by battery 2d) | **No action** — Haiku 5.5 lists at a tenth of the Haiku family ($1/$5). The override carries the band up to 100K input tokens; the long band ($0.50/$2.50) is unpriced, and no harness agent pins Haiku. On each run, confirm against platform.claude.com pricing that the band rates still hold; a Haiku pin or a price change reopens this row. |
| Fable 5.2 pricing override | `tools/harness-stats/accounting.py` (`PRICE_OVERRIDE` $8/$40 and `CACHE_READ_MULT_OVERRIDE` 0.025×, vendored copy gated by battery 2d) | **No action** — Fable 5.2 lists below the Fable family ($10/$50) and reads cache at $0.20/MTok. Mythos 5.2 carries the same read multiplier. On each run, confirm against platform.claude.com pricing that both rates still hold; only a real price change reopens this row. |

## Process

### 1. Collect Current Pins

```bash
python3 harness/deps-report.py
```

The script owns the collection for every version-table and build-file pin above, including the init skeletons — a bump that skips them scaffolds every new consumer with a stale pin. It prints one row per item and exits non-zero when an item's locations disagree, and when a workflow `uses:` line is not a full-SHA pin with a `# vX.Y.Z` comment. A non-zero exit is an existing drift to fix before any bump. The script's `ITEMS` table is the executable copy of the Pinned-In columns; a new pinned item is added to both. Two rows of those tables stay outside the script. Step 2's `go list -m -u all` covers the direct Go modules. Container base images float on purpose: check the Dockerfile by hand when a minor line moves. The script also collects none of the later tables: the CI linters, the battery's Python tools, the Ubuntu image, the model pins and the pricing overrides. Read those pins from the files their rows name.

### 2. Fetch Upstream Latest Stable

Fetch the upstream source listed for each item. Rules:

- Prefer the project's releases/changelog page over third-party aggregators.
- Use only stable releases — ignore `-M`, `-RC`, `-alpha`, `-beta`, snapshot tags.
- For Spring Boot, match the pinned major.minor line unless the user explicitly opts into a new major (4.0.x → 4.0.latest by default; 4.0 → 4.1 needs confirmation).
- **For Java, do not fetch upstream.** The pinned version is held at the current LTS by policy. The LTS cadence is every 4 years (JDK 21 → 25 → 29). If today's date is past the next LTS GA window, note "new LTS may be available — confirm before bump" in the report; otherwise list Java as up to date without a network call.
- **For GitHub Actions**, resolve the latest stable release on the pinned major line. Then fetch the commit SHA its tag points to: `git ls-remote https://github.com/<owner>/<action>.git 'refs/tags/<tag>*'` — the peeled `^{}` line is the commit. The full SHA is the pin; the tag is the comment.

### 3. Produce a Drift Report

Present findings before editing anything:

```
## Dependency Drift Report: [date]

### Scope: [all | go | java]

### Drift
| Item | Pinned | Latest | Released | Notes |
|------|--------|--------|----------|-------|
| Spring Boot | 4.0.5 | 4.0.6 | 2026-04-15 | patch — safe |
| Spotless    | 8.4.0 | 8.5.1 | 2026-04-10 | minor — review changelog |

### Up to Date
- Gradle wrapper 9.4.1
- Go 1.26
- golangci-lint v2.11.4

### Major/Risky Bumps (needs explicit opt-in)
- Java 25 → 26 (new release line)
- Spring Boot 4.0.x → 4.1.x (minor line bump)
```

### 4. Get Approval

Do NOT edit without explicit user approval. Call out risky bumps separately. A bundled "upgrade everything" response is approval for patch/minor bumps only — major-line moves always need a second confirmation.

### 5. Apply Edits

For each approved item:

1. Update the authoritative pin (build file or wrapper).
2. Update every `README.md` / `AGENTS.md` table that mirrors the version.
3. If a Spring Boot major/minor moves, check for dependency rename announcements (e.g., `spring-boot-starter-web` → `spring-boot-starter-webmvc` in 4.0) and adjust `build.gradle` accordingly.

For a GitHub Action, replace both the `@<sha>` and the trailing `# vX.Y.Z` comment in one edit — they must always name the same release.

Never edit `go.sum` by hand — let `go mod tidy` regenerate it.

### 6. Verify (mandatory — blocks Step 7)

After every edit in Step 5, run the affected project's full build+test gate. This step is **not optional**: a bump is not considered applied until its project builds clean.

| Project edited | Command | Run from | Covers |
|----------------|---------|----------|--------|
| Go (`samples/go/**`) | `make ci` | `samples/go/` | tidy, fmt, vet, lint, deps-check, test, build |
| Java (`samples/java-spring-boot/**`) | `./gradlew clean build` | `samples/java-spring-boot/` | compile, spotlessCheck, test, bootJar |
| Bookstore (`samples/product-workspace/**`) | `bookstore/bookstore.sh build` | `samples/product-workspace/` | contract publish, then both Spring members: format, compile, test, bootJar |
| Root CI actions (`.github/workflows/*.yml`) | see rule 8 | repo root | pin ↔ release match, YAML valid |

Rules:

1. **Always run the verify command, even for "trivial" patch bumps.** A Spotless point release has broken formatting rules before; a Spring Boot patch has shifted a transitive BOM version before. Build verification is the only check that catches these.
2. **If both projects were edited, run both verify commands** — never assume one result covers the other.
3. **Use `clean` on Gradle** to force plugin and BOM resolution against the new versions; Gradle's configuration cache can otherwise reuse stale metadata.
4. **For `golangci-lint` bumps**, the linter is a prerequisite the Makefile never installs. After the pin moves, `make lint` fails until the linter it finds is the new version: the binary under `$(go env GOPATH)/bin`, or else the one on the `PATH`. Ask the user to install the new version on the host and to rebuild the dev images, then run `make ci`.
5. **For Gradle wrapper bumps**, use `./gradlew wrapper --gradle-version <new-version>` (run twice — once to update `gradle-wrapper.properties`, again to regenerate `gradle-wrapper.jar`). Then run the full verify. Commit both the properties file and the jar.
6. **On failure, do not "fix forward" silently.** Report the failure with the exact output, identify which bump caused it (bisect if multiple), and either revert that single bump or propose a follow-up code change (e.g., a starter rename). Do not ship a half-working update.
7. **Do not skip hooks or checks** (`--no-verify`, `-x test`, `-x spotlessCheck`) to make a bump appear to succeed.
8. **For a GitHub Action bump**, there is no local build. Verify the pin before committing. `python3 harness/deps-report.py --resolve-shas` re-fetches each tag's commit SHA (`git ls-remote`; no GitHub CLI needed). It fails when the `# vX.Y.Z` comment lies about what the SHA runs. Run `actionlint` when it is installed; when not, say so and continue. The CI run on push is the runtime check.

A bump is only "done" when its verify command exits 0 with all checks green.

### 7. Report

Summarize what changed, what stayed, and the **build result from Step 6** (quote the exit status and the last line of build output per project). Include exact file/line references for each edit. If any verify run failed, the report must say so — do not claim success without a clean build.

## What This Skill Does NOT Do

- **CVE scanning** — that is the job of each sample's `security-checks` skill. This skill does not check advisories before recommending upgrades; it assumes patch/minor bumps are safe and flags major moves for review.
- **Adding new dependencies** — this skill only bumps what is already pinned.
- **Dependency policy enforcement** — see `samples/go/docs/system-design.md#dependency-policy` for the approved-sources list.
- **Renovate/Dependabot replacement** — this is a one-shot manual workflow, not continuous automation.

## Handling Ambiguity

- If upstream releases a new major while the sample is still on an older line, report it as "Major available" but do not propose it unless asked.
- If a plugin changes its coordinates (group:artifact), treat it like a code change: propose the rename, explain the upstream rationale, and require explicit approval.
- If a BOM-managed transitive version is pinned explicitly, flag it — the BOM may have moved but the explicit pin overrides it.

## Commit Convention

Use `build:` for dependency/tool changes, scoped to `go` or `java`:

```
build(java): bump spring boot 4.0.5 → 4.0.6 and spotless 8.4.0 → 8.5.1
build(go): bump golangci-lint v2.7.2 → v2.11.4
```

A workflow-action bump is cross-cutting; commit it unscoped:

```
build: bump actions/checkout v5.0.1 → v5.1.0 (SHA-pinned)
```

Bundle related bumps in one commit when they were validated by the same build run; split when a bump required a code change (starter rename, BOM migration).
