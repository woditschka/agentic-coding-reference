# agent-dev image — Debian 13 slim + Amazon Corretto 25 + Node 26 + current Go
# + golangci-lint,
# then one stage per agent tool: `claude` is Claude Code, `opencode` is
# OpenCode, `vibe` is Mistral Vibe and `codex` is OpenAI's Codex CLI. Each
# command builds its own stage with --target, so the toolchain layers are
# cached once.
#
# Layer order: the `base` stage (system tools, egress runtime, non-root
# account, dev toolchains), then the tool's stage LAST. `claude-dev update`
# rebuilds only the claude stage (seconds); everything above stays cached.
# The auto-updater is disabled: the baked version is authoritative.
#
# Supply chain (ADR 2026-07-20, now in 2026-07-16-confined-agent-tools): Claude Code installs
# from Anthropic's GPG-signed apt repo, key fingerprint pinned below — no
# piped-to-shell installer, and a battery tripwire fails the idiom returning.
# Debian and Corretto packages are apt-signature-verified. Node and Go ride
# TLS alone, resolved to latest at build time; `claude-dev update --all`
# refreshes them. golangci-lint is pinned and checked against its release's
# checksum file. The base choice and the no-pins trade live in the ADR.
FROM debian:13-slim AS base
ARG DEBIAN_FRONTEND=noninteractive

# ══ base setup ══

# ── base dev tools ──
# `upgrade` first: base-image packages (libc, libssl, apt, …) get Debian's
# security fixes at build time, not only when `update --all` re-pulls the base.
# BASE_STAMP names one rebuild of this stage: a new value rebuilds every step
# from here down, and builds that pass the same value share the result.
ARG BASE_STAMP=0
RUN echo "base stamp: ${BASE_STAMP}" \
 && apt-get update && apt-get upgrade -y \
 && apt-get install -y --no-install-recommends \
      git curl wget ca-certificates gnupg build-essential \
      ripgrep jq less unzip zip xz-utils procps openssh-client ncurses-term \
      shellcheck shfmt \
      python3 python3-pip python3-venv tzdata \
 && rm -rf /var/lib/apt/lists/*

# ── confinement runtime — security controls, NOT dev tools ──
# squid is the session's only path to the internet (ADR 2026-07-29, now in 2026-07-16-confined-agent-tools); socat
# carries the --ide loopback tunnel through squid's CONNECT. The battery's
# toolchain-pins step asserts both stay — never remove in a dev-tool cleanup.
# bubblewrap ships but is NOT used by default: under Docker's default seccomp
# profile it cannot create a user namespace (measured 2026-07-29; README §
# Process has the matrix), so the launcher forces Claude's in-process sandbox
# off. Kept (~50KB) so the other posture needs no rebuild on a permissive engine.
RUN apt-get update && apt-get install -y --no-install-recommends \
      squid socat bubblewrap \
 && rm -rf /var/lib/apt/lists/*

# ── non-root dev home (the wrapper overrides both at runtime: --user <host uid>, -e HOME) ──
# uid 1000: Debian ships no default user, so the conventional first uid is free.
RUN useradd --uid 1000 --user-group --home-dir /home/dev --no-create-home dev \
 && mkdir -p /home/dev && chown dev:dev /home/dev && chmod 755 /home/dev
ENV HOME=/home/dev

# ══ dev toolchains ══

# ── python maintainer toolchain (pinned) ──
# Egress is default-denied at runtime (ADR 2026-07-29, now in 2026-07-16-confined-agent-tools), so the strict
# battery's python tools bake in at build time. ruff must equal pyproject's
# required-version; verify-harness's toolchain-pins step gates all three pins.
RUN python3 -m venv /opt/pytools \
 && /opt/pytools/bin/pip install --no-cache-dir \
      'ruff==0.15.22' 'mypy==2.3.0' 'bandit==1.9.4' \
 && ln -s /opt/pytools/bin/ruff /opt/pytools/bin/mypy /opt/pytools/bin/bandit \
      /usr/local/bin/

# ── Amazon Corretto 25 (JDK) ──
# Scratch GNUPGHOME: gpg would otherwise bake a root-owned .gnupg into
# /home/dev, breaking gpg for direct runs.
RUN set -eux; \
    GNUPGHOME="$(mktemp -d)"; export GNUPGHOME; \
    curl -fsSL -o /tmp/corretto.key https://apt.corretto.aws/corretto.key; \
    gpg --dearmor -o /usr/share/keyrings/corretto-keyring.gpg /tmp/corretto.key; \
    rm -rf /tmp/corretto.key "$GNUPGHOME"; \
    echo "deb [signed-by=/usr/share/keyrings/corretto-keyring.gpg] https://apt.corretto.aws stable main" \
      > /etc/apt/sources.list.d/corretto.list; \
    apt-get update; \
    apt-get install -y java-25-amazon-corretto-jdk; \
    rm -rf /var/lib/apt/lists/*

# ── Node 26 (official nodejs.org distribution) ──
# Each download lands in a file before it is read: `sh` has no pipefail, so a
# transfer that breaks off inside a pipe would pass on the reader's status.
RUN set -eux; \
    narch="$(dpkg --print-architecture)"; case "$narch" in amd64) narch=x64;; esac; \
    name="node-v26\.[0-9]+\.[0-9]+-linux-${narch}\.tar\.xz"; \
    curl -fsSL -o /tmp/node-index https://nodejs.org/dist/latest-v26.x/; \
    file="$(sed -nE "/${name}/{s/.*(${name}).*/\1/p;q;}" /tmp/node-index)"; \
    test -n "$file"; \
    curl -fsSL -o /tmp/node.tar.xz "https://nodejs.org/dist/latest-v26.x/${file}"; \
    tar -C /usr/local --strip-components=1 -xJf /tmp/node.tar.xz; \
    rm -f /tmp/node-index /tmp/node.tar.xz; \
    chown -R root:root /usr/local/bin /usr/local/lib /usr/local/include /usr/local/share  # tarball carries a build uid; PATH dirs stay root-owned

# ── current Go (resolved at build time, arch-aware) ──
RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    case "$arch" in amd64) goarch=amd64;; arm64) goarch=arm64;; *) goarch="$arch";; esac; \
    curl -fsSL -o /tmp/go-version 'https://go.dev/VERSION?m=text'; \
    ver="$(head -1 /tmp/go-version)"; \
    curl -fsSL -o /tmp/go.tar.gz "https://go.dev/dl/${ver}.linux-${goarch}.tar.gz"; \
    tar -C /usr/local -xzf /tmp/go.tar.gz; \
    rm -f /tmp/go-version /tmp/go.tar.gz
ENV PATH="/usr/local/go/bin:${PATH}"

# ── golangci-lint (pinned: a Go project's `make lint` asks for one exact version) ──
# The release archive is compared with the release's checksum file before it is
# unpacked. The step stops when the line or the archive layout differs.
ARG GOLANGCI_LINT_VERSION=v2.16.0
RUN set -eux; \
    arch="$(dpkg --print-architecture)"; \
    ver="${GOLANGCI_LINT_VERSION#v}"; \
    file="golangci-lint-${ver}-linux-${arch}.tar.gz"; \
    url="https://github.com/golangci/golangci-lint/releases/download/${GOLANGCI_LINT_VERSION}"; \
    curl -fsSL -o "/tmp/${file}" "${url}/${file}"; \
    curl -fsSL -o /tmp/golangci-checksums "${url}/golangci-lint-${ver}-checksums.txt"; \
    sha256sum "/tmp/${file}" > /tmp/golangci-sum; \
    read -r sum _ < /tmp/golangci-sum; \
    grep -q "^${sum}  ${file}\$" /tmp/golangci-checksums; \
    tar -C /usr/local/bin --strip-components=1 -xzf "/tmp/${file}" "golangci-lint-${ver}-linux-${arch}/golangci-lint"; \
    chown root:root /usr/local/bin/golangci-lint; \
    rm -f "/tmp/${file}" /tmp/golangci-checksums /tmp/golangci-sum; \
    test "v$(golangci-lint version --short)" = "${GOLANGCI_LINT_VERSION}"

# ══ stage claude: Claude Code — LAST layer ══
FROM base AS claude
ARG DEBIAN_FRONTEND=noninteractive

# Anthropic's signed apt repo, auto-updater off (use `claude-dev update`).
# Before apt trusts the downloaded key, the layer asserts it holds exactly one
# key whose fingerprint equals the pin below — the value documented at
# code.claude.com/docs/en/setup. A bare x.y.z CLAUDE_VERSION maps to deb
# revision x.y.z-1; the repo serves a rolling window (~80 releases, 2026-07-20).
# GPG_FPR, not KEY_FPR: a *KEY* name trips BuildKit's SecretsUsedInArgOrEnv
# lint, and a file-wide skip would blind it to a real secret landing later.
# The fingerprint itself is public data.
ENV DISABLE_AUTOUPDATER=1
ARG CLAUDE_GPG_FPR=31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE
ARG CLAUDE_VERSION=latest
ARG CLAUDE_CACHE_BUST=0
# The one pipe ends in `grep -q`, the fingerprint test itself, over a local file.
# hadolint ignore=DL4006
RUN set -eux; \
    echo "claude cache-bust: ${CLAUDE_CACHE_BUST}"; \
    GNUPGHOME="$(mktemp -d)"; export GNUPGHOME; \
    curl -fsSL https://downloads.claude.ai/keys/claude-code.asc -o /tmp/claude-code.asc; \
    gpg --show-keys --with-colons /tmp/claude-code.asc > /tmp/keyinfo; \
    [ "$(grep -c '^pub:' /tmp/keyinfo)" = 1 ]; \
    awk -F: '$1=="fpr"{print $10; exit}' /tmp/keyinfo | grep -qix "${CLAUDE_GPG_FPR}"; \
    gpg --dearmor -o /usr/share/keyrings/claude-code.gpg /tmp/claude-code.asc; \
    rm -rf /tmp/claude-code.asc /tmp/keyinfo "$GNUPGHOME"; \
    echo "deb [signed-by=/usr/share/keyrings/claude-code.gpg] https://downloads.claude.ai/claude-code/apt/latest latest main" \
      > /etc/apt/sources.list.d/claude-code.list; \
    apt-get update; \
    if [ "${CLAUDE_VERSION}" = latest ]; then \
      apt-get install -y --no-install-recommends claude-code; \
    else \
      v="${CLAUDE_VERSION}"; case "$v" in *-*) ;; *) v="${v}-1";; esac; \
      apt-get install -y --no-install-recommends "claude-code=${v}"; \
    fi; \
    rm -rf /var/lib/apt/lists/*; \
    smoke="$(mktemp -d)"; HOME="$smoke" claude --version; rm -rf "$smoke"

# Non-root by default: a direct `docker run` of this image never lands on
# root. The wrapper still passes an explicit --user on every run, which
# overrides this.
USER dev

# Attribution labels, LAST: `claude-dev cleanup` and the launcher's post-build
# prune retire superseded images by the per-tool label, scoped to this tool's
# images instead of an unscoped dangling-image prune. `cleanup --all` spares
# every image carrying the shared agent-dev.image label: Docker spares an
# object only when it carries every label a label!= filter names, so one shared
# label does what one label per tool cannot. Placed after every build layer so
# adding it never invalidates the layer cache.
LABEL agent-dev.image=1 claude-dev.image=1

# ══ stage opencode: OpenCode — LAST layer ══
FROM base AS opencode

# @opencode/cli from the npm registry, TLS alone like Node and Go: resolved to
# the newest release of one major line at build time, refreshed by
# `opencode-dev update`. The line is the one the launcher's OpenCode settings
# were read on; npm reads the bare major as a version range. Another release:
# OPENCODE_DEV_OPENCODE_VERSION=<x.y.z> opencode-dev update (or `latest`). The
# platform binary arrives as an optional dependency of the same package.
#
# The install is the documented global one, npm's `-g`, with the prefix
# set to a directory the dev account owns: packages land in its lib/, the
# command in its bin/.
#
# The package's install script runs that binary and hides its output, so a
# binary that cannot start fails the install without a reason. The build
# therefore runs the binary itself first, where its error is printed, and the
# install script after it.
#
# npm runs package lifecycle scripts, and the proxy container starts from this
# same image. So the install runs as the unprivileged dev account, into a
# directory only that account owns: a compromised package cannot replace
# squid or any other root-owned file. The directory joins PATH last, so nothing
# in it can shadow a system command either.
RUN install -d -o dev -g dev /opt/opencode
ENV PATH="${PATH}:/opt/opencode/bin"
USER dev
ARG OPENCODE_VERSION=2
ARG OPENCODE_CACHE_BUST=0
# The install is pinned through OPENCODE_VERSION; the linter reads no variable.
# hadolint ignore=DL3016
RUN set -eux; \
    echo "opencode cache-bust: ${OPENCODE_CACHE_BUST}"; \
    cache="$(mktemp -d)"; \
    smoke="$(mktemp -d)"; \
    npm install -g --ignore-scripts --prefix /opt/opencode --cache "$cache" --no-fund --no-audit "@opencode/cli@${OPENCODE_VERSION}"; \
    bin="$(find /opt/opencode/lib/node_modules/@opencode -path '*/cli-linux-*/bin/*' -type f -print -quit)"; \
    test -n "$bin"; \
    ldd "$bin" || true; \
    HOME="$smoke" "$bin" --version; \
    HOME="$smoke" npm rebuild -g --prefix /opt/opencode --cache "$cache" --foreground-scripts; \
    rm -rf "$cache"; \
    chmod -R a+rX /opt/opencode; \
    HOME="$smoke" opencode --version; rm -rf "$smoke"

# The stage already runs as dev: a direct `docker run` of this image never
# lands on root, as in the claude stage.

# Attribution labels, LAST, as in the claude stage: the per-tool label scopes
# `opencode-dev cleanup`, and the shared label is what `cleanup --all` spares.
LABEL agent-dev.image=1 opencode-dev.image=1

# ══ stage vibe: Mistral Vibe — LAST layer ══
FROM base AS vibe

# mistral-vibe from PyPI, TLS alone like Node and Go: resolved to the newest
# release of one major line at build time, refreshed by `vibe-dev update`. The
# line is the one the launcher's settings for Vibe were read on, and Vibe
# ignores a setting it does not know. A bare major becomes the pip range
# `==<major>.*`. Another release: VIBE_DEV_VIBE_VERSION=<x.y.z> vibe-dev update
# (or `latest`).
# Vibe ignores a setting it does not know, and its telemetry has no allow-list
# backstop. So the build reads the installed release's config schema and fails
# when it no longer defines the top-level table of a setting the launcher
# declares: a release that renames one never becomes an image. A renamed key
# inside a table is not caught. The names are the launcher's own, held
# equal to the profile by its suite.
# Read from the 3.1.5 source, not from a build: the package pins every one of
# its dependencies, its wheel carries the client binary, and it needs Python
# 3.12 or later. Debian 13 ships 3.13.
#
# pip may run a dependency's build script, and the proxy container starts from
# this same image. So the install runs as the unprivileged dev account, into a
# venv only that account owns: a compromised package cannot replace squid or
# any other root-owned file. The venv's bin directory joins PATH last, so
# nothing in it can shadow a system command either. Read from the same source:
# `vibe` starts `vibe-app-server` from its own directory, and both scripts sit
# in that one.
RUN install -d -o dev -g dev /opt/vibe
ENV PATH="${PATH}:/opt/vibe/bin"
USER dev
ARG VIBE_VERSION=3
ARG VIBE_CACHE_BUST=0
# The one pipe strips the digits from a build argument; nothing is downloaded in it.
# hadolint ignore=DL4006
RUN set -eux; \
    echo "vibe cache-bust: ${VIBE_CACHE_BUST}"; \
    python3 -m venv /opt/vibe; \
    if [ "${VIBE_VERSION}" = latest ]; then spec="mistral-vibe"; elif [ -z "$(printf %s "${VIBE_VERSION}" | tr -d 0-9)" ]; then spec="mistral-vibe==${VIBE_VERSION}.*"; else spec="mistral-vibe==${VIBE_VERSION}"; fi; \
    /opt/vibe/bin/pip install --no-cache-dir "$spec"; \
    chmod -R a+rX /opt/vibe; \
    /opt/vibe/bin/python -c 'import sys; from vibe.core.config.vibe_schema import VibeConfigSchema as S; gone = [n for n in sys.argv[1:] if n not in S.model_fields]; sys.exit("mistral-vibe no longer defines the settings: " + ", ".join(gone) if gone else 0)' \
      enable_telemetry enable_update_checks experiments enable_mouse_capture \
      enable_model_catalog providers models active_model api_timeout; \
    smoke="$(mktemp -d)"; HOME="$smoke" vibe --version; rm -rf "$smoke"

# The stage already runs as dev: a direct `docker run` of this image never
# lands on root, as in the claude stage.

# Attribution labels, LAST, as in the claude stage: the per-tool label scopes
# `vibe-dev cleanup`, and the shared label is what `cleanup --all` spares.
LABEL agent-dev.image=1 vibe-dev.image=1

# ══ stage codex: Codex CLI — LAST layer ══
FROM base AS codex

# @openai/codex from the npm registry, TLS alone like Node and Go. The install
# floats: the newest release installs at each build or `codex-dev update`.
# Codex is a 0.x tool with several releases a day and no major line to hold.
# The version run below passes the flags the launcher adds to every session,
# and Codex refuses an option or a value it does not know: a release that
# drops one never becomes an image. The flags are the launcher's own, held
# equal to the profile by its suite. A flag that keeps its name and changes
# its meaning is not caught, and neither is a settings key: `codex-dev
# --strict-config` names a key the installed release refuses.
# One release or one minor line: CODEX_DEV_CODEX_VERSION=<x.y.z> codex-dev
# update; npm reads a bare minor as a range.
#
# Read from the 0.177.3 source, not from a build: the package is a Node
# launcher, and the static musl binary it starts arrives as an optional
# dependency of the same package. The install runs no package script. A
# package that needs one to place its binary fails the version run below, so
# it never becomes an image.
#
# The vendor's standalone installer is not used: it is a script fetched and
# run in one step, the idiom the battery's tripwire refuses.
#
# The proxy container starts from this same image. So the install runs as the
# unprivileged dev account, into a directory only that account owns: a
# compromised package cannot replace squid or any other root-owned file. The
# directory joins PATH last, so nothing in it can shadow a system command
# either.
#
# /etc/codex is where the launcher mounts its settings document, read-only,
# as Codex's system config layer. Root owns the directory, so a session, which
# runs as the operator's uid, can add no file beside the mount.
RUN install -d -o dev -g dev /opt/codex \
 && install -d -m 0755 /etc/codex
ENV PATH="${PATH}:/opt/codex/bin"
USER dev
ARG CODEX_VERSION=latest
ARG CODEX_CACHE_BUST=0
# CODEX_VERSION names the release to install; the linter reads no variable.
# hadolint ignore=DL3016
RUN set -eux; \
    echo "codex cache-bust: ${CODEX_CACHE_BUST}"; \
    cache="$(mktemp -d)"; \
    smoke="$(mktemp -d)"; \
    npm install -g --ignore-scripts --prefix /opt/codex --cache "$cache" --no-fund --no-audit "@openai/codex@${CODEX_VERSION}"; \
    rm -rf "$cache"; \
    chmod -R a+rX /opt/codex; \
    HOME="$smoke" codex --no-daemon --sandbox danger-full-access --ask-for-approval on-request --version; \
    if HOME="$smoke" codex --agent-dev-no-such-option --version; then \
        echo "codex accepts an option it does not know, so the version run checks no flag" >&2; exit 1; \
    fi; \
    rm -rf "$smoke"

# The stage already runs as dev: a direct `docker run` of this image never
# lands on root, as in the claude stage.

# Attribution labels, LAST, as in the claude stage: the per-tool label scopes
# `codex-dev cleanup`, and the shared label is what `cleanup --all` spares.
LABEL agent-dev.image=1 codex-dev.image=1
