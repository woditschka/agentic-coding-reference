#!/usr/bin/env python3
"""The per-tool facts of the agent-dev engine: one Profile for each supported agent tool.

A profile is shipped code, never operator policy: the engine knows none of it, and the launcher reads it through the `profile` verb.
"""

import json
import re
import string
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol

from agent_dev_config import OW_PROXY_PORT, OW_TIMEOUT_MS, Config, ConfigError


class SessionSettings(Protocol):
    """Render the settings document a session receives, for or without --ow."""

    def __call__(self, config: Config, *, open_weight: bool) -> str:
        """Return the document as one string."""


@dataclass(frozen=True, slots=True)
class Overlay:
    """A private writable directory beneath a read-only share."""

    under: str
    sub: str
    # The shadow directory that backs it, beside the root's other shadow paths.
    shadow: str
    # How `access` describes it.
    note: str


# How long a root's private shadow lives. "project" is one per project path,
# and a separate one under --ow. "run" is created fresh for the launch and
# discarded on exit. No shadow outlives its project: a tool loads code or
# config from its roots, and one shared across projects would carry one
# hostile project's plant into every later session.
Lifetime = Literal["project", "run"]


@dataclass(frozen=True, slots=True)
class StateRoot:
    """One home-relative directory the session sees as a private shadow plus named shares."""

    path: str
    # The shadow's name under the data dir's state/ directory.
    shadow: str
    lifetime: Lifetime
    share_rw_dirs: tuple[str, ...] = ()
    share_rw_files: tuple[str, ...] = ()
    share_ro: tuple[str, ...] = ()
    # A directory under the root holding one subdirectory per project, keyed by
    # the workdir. Shared read-write for this project's key only.
    project_dir: str = ""
    # How the tool names that subdirectory for a project path; set with project_dir.
    project_key: Callable[[str], str] | None = None
    overlays: tuple[Overlay, ...] = ()


@dataclass(frozen=True, slots=True)
class PermissionDefault:
    """One injected permission choice and the passed options that replace it."""

    flags: tuple[str, ...]
    # Shell globs, matched against the options ahead of the first `--`.
    overrides: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Profile:
    """Everything the engine needs to know about one agent tool."""

    name: str
    command: str
    binary: str
    # The Dockerfile stage this tool's image is built from.
    image_target: str
    # The build argument that pins the tool's version, the one that busts the
    # tool layer's cache on update, and the env var that sets the version.
    build_arg: str
    cache_bust_arg: str
    version_env: str
    # The version a build installs when that env var is unset: "latest", or a
    # release number for a tool whose facts here were read from one release.
    default_version: str
    # The newest release a fact in this profile was read or observed on; other
    # facts may rest on an older one. A build prints it beside the release it
    # installed, so a gap is visible.
    facts_version: str
    roots: tuple[StateRoot, ...]
    # Home-relative paths that decide how the tool runs on the host. Every
    # tool's session refuses each of them as a writable mount, as a path
    # containing one, and as the project directory; read-only they are shareable.
    protected: tuple[str, ...]
    # The tool's own config file in the home directory, replicated per launch
    # and scrubbed to the project; empty when the tool keeps none.
    replica: str
    replica_scrubber: str
    # The env var that relocates the credential store, and the unmounted path
    # that stands in for it under --ow. Empty when the tool keeps its
    # credential inside one of its own state roots.
    credential_env: str
    credential_ow_path: str
    credential_file: str
    # For a tool with no variable that relocates its store: the path, below
    # the home directory, of the one file that is the login. The launcher
    # keeps that file in its own credential directory, for every project, and
    # makes this path in the project's shadow a symlink to it. Empty for none.
    credential_link: str
    # What a first run prints. With a relocated store, "first" means the store
    # holds no credential file; otherwise it means a project-lifetime shadow
    # is still empty.
    login_hint: str
    # The env declaration that turns the tool's telemetry off; empty when the
    # tool has none to declare.
    telemetry_off: str
    # True when the settings document carries the telemetry declaration, for a
    # tool whose switch is a config key and not a variable. The policy's
    # [telemetry] table is then read with no env declaration to lift.
    telemetry_in_settings: bool
    # The proxy env variables the session receives, each set to the proxy URL.
    # A tool that reads HTTP_PROXY would route its plain-HTTP model call to the
    # forward port, which refuses plaintext, so such a tool names HTTPS only.
    proxy_env: tuple[str, ...]
    # A shell snippet run inside the session before the tool starts, with the
    # tool's argv as "$@": it ends by exec-ing "$@" itself. Empty for none.
    prepare: str
    # The permission flags the launcher injects, one entry per choice the
    # tool lets an operator make. Each entry is dropped on its own when a
    # passed option matches one of its patterns; empty means the tool has no
    # posture to inject.
    permission_default: tuple[PermissionDefault, ...]
    # How the settings document reaches the session, one of three: an argv
    # flag, an env var, or a file mounted read-only at this absolute path
    # inside the session, for a tool that reads its settings from a fixed place.
    settings_flag: str
    settings_env: str
    settings_mount: str
    # The one host the session cannot work without when it reaches the vendor
    # API; empty when the provider is the operator's choice.
    mandatory_host: str
    # The one request shape the --ow reverse port admits, and how to name it.
    # All three empty: no shape is admitted for this tool, and --ow is refused.
    inference_path_regex: str
    inference_allow: str
    inference_short: str
    credential_vendor: str
    # The env var the tool reads its API key from, the name the launcher stores
    # one key for every project under, the home-relative file a project's own
    # key sits in, and the vendor page a key is created on. All empty when the
    # tool keeps its own login.
    key_env: str
    key_account: str
    key_project_file: str
    key_url: str
    # Whether the JetBrains IDE bridge is offered.
    ide: bool
    session_settings: SessionSettings


# The capability tiers of the Claude family, top first. The harness agents pin
# names of this family, so the tiers order the names that share a target and
# pick the small model. A name outside the family sorts after all four tiers.
PIN_FAMILY_RANK = ("fable", "opus", "sonnet", "haiku")
# The query string an admitted request may carry: plain key=value characters.
# squid's urlpath_regex sees the query, and Claude Code posts to
# /v1/messages?beta=true. A slash, a dot or a percent sign would let the query
# spell a second path past the anchors, whether or not squid decodes first.
PLAIN_QUERY = r"(\?[A-Za-z0-9_=&-]*)?"


_PROJECT_KEY_CHARS = frozenset(string.ascii_letters + string.digits)
# The last code point one UTF-16 unit holds.
BASIC_PLANE_MAX = 0xFFFF
# Claude Code cuts a longer key to this length and appends a dash and a hash
# of the whole path, in base 36. Observed on Claude Code 2.1.353.
PROJECT_KEY_MAX = 200
# A byte of the path that is no UTF-8 reaches the interpreter as a lone
# surrogate, one per byte.
_UNDECODED_BYTE = re.compile("[\udc80-\udcff]")


def claude_project_key(path: str) -> str:
    """Name a project as Claude Code does: a dash for each UTF-16 unit that is no ASCII letter or digit, and a long key cut."""
    # The session and the host share one directory under this key. A character
    # outside the basic plane takes two UTF-16 units, hence two dashes.
    # tools/harness-stats/accounting.py states the same rule: the two trees
    # install apart and import nothing from each other.
    key = "".join(
        ch
        if ch in _PROJECT_KEY_CHARS
        else "-" * (2 if ord(ch) > BASIC_PLANE_MAX else 1)
        for ch in path
    )
    if len(key) <= PROJECT_KEY_MAX:
        return key
    return f"{key[:PROJECT_KEY_MAX]}-{_base36(abs(_utf16_hash(path)))}"


def _utf16_hash(text: str) -> int:
    # The 32-bit signed hash h = 31 * h + unit over the UTF-16 units. Claude
    # Code reads a byte that is no UTF-8 as U+FFFD. A sequence cut short is
    # one U+FFFD there and one per byte here, so such a path hashes apart.
    units = _UNDECODED_BYTE.sub("\ufffd", text).encode("utf-16-le", "surrogatepass")
    value = 0
    for offset in range(0, len(units), 2):
        unit = int.from_bytes(units[offset : offset + 2], "little")
        value = (value * 31 + unit) & 0xFFFFFFFF
    return value - (1 << 32) if value & 0x80000000 else value


def _base36(number: int) -> str:
    digits = string.digits + string.ascii_lowercase
    out = ""
    while number:
        number, digit = divmod(number, len(digits))
        out = digits[digit] + out
    return out or "0"


def name_rank(name: str) -> tuple[int, str]:
    """Rank a pinned name by its Claude family tier, top first; other names sort after."""
    lowered = name.lower()
    for rank, family in enumerate(PIN_FAMILY_RANK):
        if family in lowered:
            return rank, lowered
    return len(PIN_FAMILY_RANK), lowered


# Claude's in-process sandbox stays off: under Docker's default seccomp profile
# bubblewrap cannot create a user namespace, and turning it on would mean
# seccomp=unconfined for the whole container.
SANDBOX_OFF = {"sandbox": {"enabled": False, "failIfUnavailable": False}}
# The session's bearer token under --ow. A placeholder: the peer ignores it
# and the real credential is never mounted, so nothing inside can leak it.
CLAUDE_PLACEHOLDER_TOKEN = "claude-dev"
# The Messages endpoint and its token-count sibling.
CLAUDE_INFERENCE_PATH = rf"^/v1/messages(/count_tokens)?{PLAIN_QUERY}$"


def claude_session_settings(config: Config, *, open_weight: bool) -> str:
    """Render the JSON the launcher passes as `--settings`, one document."""
    settings: dict[str, object] = dict(SANDBOX_OFF)
    if open_weight:
        if config.open_weight is None:
            raise ConfigError("--ow needs an [open-weight] table in the config")
        # The endpoint rides in the settings `env` block, not in the container
        # environment. A settings-file env block overrides the process
        # environment, and --settings sits above every project file. So a
        # project's own base URL cannot redirect the session past the proxy.
        settings["env"] = {
            "ANTHROPIC_BASE_URL": f"http://proxy:{OW_PROXY_PORT}",
            "ANTHROPIC_AUTH_TOKEN": CLAUDE_PLACEHOLDER_TOKEN,
            "API_TIMEOUT_MS": str(OW_TIMEOUT_MS),
        }
        # The map is a settings key, not an environment variable: the pinned
        # names in every agent's frontmatter are rewritten on the way out.
        settings["modelOverrides"] = dict(config.open_weight.models)
        # The root session follows the `model` key; without it the session
        # names a model the map does not cover.
        settings["model"] = config.open_weight.model
    return json.dumps(settings, separators=(",", ":"))


# The OpenCode agents pin models as openrouter/anthropic/<name>, so the --ow
# map overrides that one provider and keeps the pins unchanged. The endpoint is
# OpenAI-compatible, the one chat path the reverse port admits.
OPENCODE_PROVIDER = "openrouter"
OPENCODE_MODEL_PREFIX = "anthropic/"
OPENCODE_INFERENCE_PATH = rf"^/v1/chat/completions{PLAIN_QUERY}$"
# The @opencode/cli major line every OpenCode fact in this module was read on:
# the settings variable and its keys, the service switch, the state
# directories and the proxy variables. npm reads a bare major as a range and
# installs its newest release, so a build follows the line and never crosses
# to the next major.
OPENCODE_MAJOR = "2"
# The runtime package of an OpenAI-compatible endpoint, as the provider page
# of OpenCode 2 names it.
OPENCODE_COMPATIBLE_PACKAGE = "@opencode/ai/providers/openai-compatible"
# The provider's apiKey under --ow: a placeholder the peer ignores.
OPENCODE_PLACEHOLDER_KEY = "opencode-dev"
# Runs inside the session before opencode starts. OpenCode 2 hands a session
# to one background server per account, and its documentation is not of one
# mind on whether that server takes the environment of the process that
# starts it. With the service switched off every command runs a server of its
# own. The config shadow is created fresh for each launch, so the switch is
# set every time.
#
# The same step declares the terminal client's mouse capture off, through the
# client's inline settings variable. With capture on, OpenCode takes every
# drag for its own selection, and the terminal's selection and copy do not
# work. Off, they do, and the wheel scrolls the terminal.
OPENCODE_CLIENT_SETTINGS = '{"mouse":false}'
OPENCODE_PREPARE = (
    f"export OPENCODE_CLI_CONFIG_CONTENT='{OPENCODE_CLIENT_SETTINGS}'; "
    'opencode service set disabled true >/dev/null && exec "$@"'
)


def opencode_session_settings(config: Config, *, open_weight: bool) -> str:
    """Render the JSON the launcher passes as OPENCODE_CONFIG_CONTENT, one document."""
    # The inline config loads after the project's files, so a project's own
    # provider entry cannot redirect the session past the proxy. `update`
    # states the intent: OpenCode reads it from the global config alone, so
    # the check still runs and the proxy refuses it. `share` is disabled
    # because the config schema carries the key, and a project's own
    # file could otherwise set it to `auto`.
    settings: dict[str, object] = {
        "$schema": "https://opencode.ai/config.json",
        "update": "disable",
        "share": "disabled",
    }
    if open_weight:
        if config.open_weight is None:
            raise ConfigError("--ow needs an [open-weight] table in the config")
        names = [name for name, _ in config.open_weight.models]
        # Title generation runs as the title agent; unpinned it names a model
        # the map does not cover and the request reaches the peer unmapped.
        # The lowest tier among the mapped names serves it.
        ranked = [n for n in names if name_rank(n)[0] < len(PIN_FAMILY_RANK)]
        small = max(ranked, key=name_rank) if ranked else config.open_weight.model
        settings["providers"] = {
            OPENCODE_PROVIDER: {
                "package": OPENCODE_COMPATIBLE_PACKAGE,
                "settings": {
                    "baseURL": f"http://proxy:{OW_PROXY_PORT}/v1",
                    "apiKey": OPENCODE_PLACEHOLDER_KEY,
                    "timeout": OW_TIMEOUT_MS,
                },
                "models": {
                    f"{OPENCODE_MODEL_PREFIX}{name}": {"modelID": tag}
                    for name, tag in config.open_weight.models
                },
            }
        }
        prefix = f"{OPENCODE_PROVIDER}/{OPENCODE_MODEL_PREFIX}"
        settings["model"] = f"{prefix}{config.open_weight.model}"
        settings["agents"] = {"title": {"model": f"{prefix}{small}"}}
    return json.dumps(settings, separators=(",", ":"))


# Vibe reads every VIBE_* variable as one config layer above the project's
# .vibe/config.toml, so the settings document is a list of such variables. The
# prepare step exports them, since the engine delivers one variable.
VIBE_SETTINGS_ENV = "VIBE_DEV_ENV"
# The provider entry the --ow map points at. Vibe merges providers by name, so
# a name of its own leaves the built-in Mistral entry unchanged.
VIBE_OW_PROVIDER = "open-weight"
# Vibe counts its request timeout in seconds.
VIBE_OW_TIMEOUT_S = OW_TIMEOUT_MS // 1000
# The mistral-vibe major line the facts in this module were read on, last from
# the 3.2.7 source: the variable names, the telemetry switch, the config layer
# order and the key's precedence. The image stage reads a bare major as a pip
# range and installs its newest release, so a build follows the line and never
# crosses to the next major. Vibe ignores a variable it does not know, so a
# release on the line could still drop one unnoticed.
VIBE_MAJOR = "3"
# The page a Mistral API key for Vibe is created on. It is opened on the host:
# the session cannot reach it, and the launcher only names it.
VIBE_KEY_URL = "https://chat.mistral.ai/code/extensions?focus=key"
# Runs inside the session before vibe starts, as one line: the profile record
# carries no newline. It exports each line of the settings document. The lines
# are split on newlines with globbing off and exported as literal text: nothing
# is evaluated. It writes no trust file: Vibe's own trust prompt decides
# whether the project's .vibe/ content loads.
VIBE_PREPARE = (
    "nl=$(printf '\\nx'); nl=${nl%x}; set -f; IFS=$nl; "
    f'for line in ${VIBE_SETTINGS_ENV}; do export "$line"; done; '
    f"unset IFS; set +f; unset {VIBE_SETTINGS_ENV} line nl; "
    'exec "$@"'
)


def vibe_session_settings(config: Config, *, open_weight: bool) -> str:
    """Render the VIBE_* variables the session exports, one NAME=value per line."""
    # The image's baked version is authoritative, so the update check is off.
    # The experiments host is off the allow-list, so the flag fetch is off too.
    # Telemetry has its own declaration, which the policy's [telemetry] table
    # lifts. Mouse capture is off: with it on, Vibe takes every drag for its
    # own selection and copies through a host clipboard tool the session lacks
    # or through OSC 52, which not every terminal acts on. Off, the terminal's
    # own selection and copy work, and the wheel scrolls the terminal.
    env = {
        "VIBE_ENABLE_UPDATE_CHECKS": "false",
        "VIBE_EXPERIMENTS__ENABLE": "false",
        "VIBE_ENABLE_MOUSE_CAPTURE": "false",
    }
    if open_weight:
        if config.open_weight is None:
            raise ConfigError("--ow needs an [open-weight] table in the config")
        # Defaults for a cooperative session, not guarantees. The environment
        # layer outranks the project's config file, but a project agent
        # profile outranks it, and the session can write its own .env. A
        # project that repoints the provider gains no route: the proxy decides
        # every one. The catalog is off: it lists Mistral's models, and the
        # peer serves the mapped ones only.
        env["VIBE_ENABLE_MODEL_CATALOG"] = "false"
        # No api_key_env_var: Vibe sends no key to a provider that names none.
        env["VIBE_PROVIDERS"] = json.dumps(
            [
                {
                    "name": VIBE_OW_PROVIDER,
                    "api_base": f"http://proxy:{OW_PROXY_PORT}/v1",
                    "api_key_env_var": "",
                    "backend": "generic",
                }
            ],
            separators=(",", ":"),
        )
        # Keyed by alias, the shape of Vibe's own `models` field. Each entry
        # merges over the built-in model of the same alias and replaces its
        # served name and provider.
        env["VIBE_MODELS"] = json.dumps(
            {
                name: {"name": tag, "provider": VIBE_OW_PROVIDER, "alias": name}
                for name, tag in config.open_weight.models
            },
            separators=(",", ":"),
        )
        env["VIBE_ACTIVE_MODEL"] = config.open_weight.model
        env["VIBE_API_TIMEOUT"] = str(VIBE_OW_TIMEOUT_S)
    for name, value in env.items():
        # The prepare step splits the document on newlines.
        if "\n" in value or "\r" in value:
            raise ConfigError(f"session variable {name} contains a line break")
    return "\n".join(f"{name}={value}" for name, value in env.items())


# The @openai/codex release the image installs by default: the newest. Codex
# is a 0.x tool with several releases a day and no major line to hold. The
# image build runs the installed command with the flags this module adds to a
# session, and Codex refuses an option or a value it does not know, so a
# release that drops one never becomes an image. The system config layer and
# its keys, the daemon switch, the home layout and the proxy variables were
# last read on the 0.179.0 source. A release that changes one of those, or
# the meaning of a flag that keeps its name, is not caught by the build.
CODEX_DEFAULT_VERSION = "latest"
# The system layer of Codex's config, below the user's file in the shadow and
# the project's own. Codex 0.177.3 has no inline settings variable, and its
# `-c` override flag is deprecated, so the document is a file at this path.
CODEX_SETTINGS_MOUNT = "/etc/codex/config.toml"
# Runs inside the session before codex starts: it puts --no-daemon ahead of
# every other argument. Codex's terminal client starts or joins one background
# server per user, which can update itself; a per-run container has no place
# for either. The flag is a root option, so it precedes a subcommand too.
CODEX_PREPARE = 'bin=$1; shift; exec "$bin" --no-daemon "$@"'
# The flags that set the sandbox mode and the approval policy together. Read
# from the source of 0.179.0: --approve-for-me conflicts with --sandbox, and
# the bypass flag skips both.
CODEX_BYPASS_FLAGS = (
    "--approve-for-me",
    "--not-so-yolo",
    "--dangerously-bypass-approvals-and-sandbox",
    "--yolo",
)
# The posture the launcher injects, as two choices that are replaced one at a
# time: a passed approval policy keeps the sandbox default, and a passed
# sandbox mode keeps the approval default. Codex's own sandbox is off: it
# needs a user namespace, which the session's flags and Docker's default
# seccomp profile refuse to bubblewrap (measured for Claude Code's sandbox,
# not for Codex's). The container is the boundary. The model asks for approval
# when it judges a command needs one. A short option's glob also takes the
# attached form, `-sread-only`.
CODEX_PERMISSION_DEFAULT = (
    PermissionDefault(
        flags=("--sandbox", "danger-full-access"),
        overrides=("-s*", "--sandbox", "--sandbox=*", *CODEX_BYPASS_FLAGS),
    ),
    PermissionDefault(
        flags=("--ask-for-approval", "on-request"),
        overrides=(
            "-a*",
            "--ask-for-approval",
            "--ask-for-approval=*",
            *CODEX_BYPASS_FLAGS,
        ),
    ),
)


def _toml_table(name: str, values: dict[str, bool | str]) -> str:
    """Render one TOML table of booleans and plain strings; an empty name is the root table."""
    lines = [f"[{name}]"] if name else []
    for key, value in values.items():
        # json.dumps writes a basic string TOML reads back unchanged.
        text = json.dumps(value) if isinstance(value, str) else str(value).lower()
        lines.append(f"{key} = {text}")
    return "\n".join(lines)


def codex_session_settings(config: Config, *, open_weight: bool) -> str:
    """Render the TOML the launcher mounts as Codex's system config layer."""
    # The engine refuses --ow for a profile with no request shape, and the
    # policy reader refuses the table, so one document serves every launch.
    del open_weight
    # Defaults for a cooperative session, not guarantees: the user config in
    # the project's shadow and a trusted project's .codex/config.toml both
    # outrank the system layer. The proxy decides every route regardless.
    # The image's baked version is authoritative, so the update check is off.
    # A container has no OS keyring, so the login is a file in the shadow.
    # The reviewer answers the approval requests the injected policy raises.
    tables = [
        _toml_table(
            "",
            {
                "check_for_update_on_startup": False,
                "cli_auth_credentials_store": "file",
                "approvals_reviewer": "auto_review",
            },
        ),
        # The shared background server and its updater stay off, beside the
        # --no-daemon flag the prepare step adds.
        _toml_table("features", {"daemon_auto_start": False, "daemon_updates": False}),
    ]
    # Telemetry is two config keys, so the declaration rides here and the
    # policy's [telemetry] table lifts it: Codex then follows its own setting.
    if not config.telemetry:
        tables += [
            _toml_table("analytics", {"enabled": False}),
            _toml_table("feedback", {"enabled": False}),
        ]
    return "\n\n".join(tables)


CLAUDE = Profile(
    name="claude",
    command="claude-dev",
    binary="claude",
    image_target="claude",
    build_arg="CLAUDE_VERSION",
    cache_bust_arg="CLAUDE_CACHE_BUST",
    version_env="CLAUDE_DEV_CLAUDE_VERSION",
    default_version="latest",
    facts_version="2.1.353",
    roots=(
        # Claude Code loads rules, settings and per-project memory from this
        # root, so the shadow is per project and separate under --ow: a file
        # one project writes there never reaches another project's session.
        StateRoot(
            path=".claude",
            shadow="claude-state",
            lifetime="project",
            # Session state shares read-write, behavior config read-only;
            # anything not named stays private, so the failure direction is
            # state loss, never exposure.
            share_rw_dirs=("paste-cache", "plans", "tasks", "todos"),
            share_rw_files=("history.jsonl",),
            share_ro=(
                "CLAUDE.md",
                "agents",
                "commands",
                "hooks",
                "output-styles",
                "plugins",
                "rules",
                "settings.json",
                "settings.local.json",
                "skills",
                "workflows",
            ),
            project_dir="projects",
            project_key=claude_project_key,
            # Claude Code creates plugins/data/<plugin> before executing a
            # plugin hook; under the read-only plugins share that mkdir fails.
            overlays=(
                Overlay(
                    under="plugins",
                    sub="data",
                    shadow="plugins-data",
                    note="private plugin state (persists across runs)",
                ),
            ),
        ),
    ),
    protected=(".claude", ".claude.json"),
    replica=".claude.json",
    replica_scrubber="claude_dev_scrub.py",
    credential_env="CLAUDE_SECURESTORAGE_CONFIG_DIR",
    credential_ow_path=".config/claude-dev-ow-auth",
    credential_file=".credentials.json",
    credential_link="",
    login_hint="type '/login' once inside",
    telemetry_off="DISABLE_TELEMETRY=1",
    telemetry_in_settings=False,
    proxy_env=("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"),
    prepare="",
    permission_default=(
        PermissionDefault(
            flags=("--permission-mode", "auto"),
            overrides=(
                "--permission-mode",
                "--permission-mode=*",
                "--dangerously-skip-permissions",
            ),
        ),
    ),
    settings_flag="--settings",
    settings_env="",
    settings_mount="",
    mandatory_host="api.anthropic.com",
    inference_path_regex=CLAUDE_INFERENCE_PATH,
    inference_allow="POST /v1/messages (and /count_tokens), plain query string only",
    inference_short="POST /v1/messages",
    credential_vendor="Anthropic",
    key_env="",
    key_account="",
    key_project_file="",
    key_url="",
    ide=True,
    session_settings=claude_session_settings,
)

OPENCODE = Profile(
    name="opencode",
    command="opencode-dev",
    binary="opencode",
    image_target="opencode",
    build_arg="OPENCODE_VERSION",
    cache_bust_arg="OPENCODE_CACHE_BUST",
    version_env="OPENCODE_DEV_OPENCODE_VERSION",
    default_version=OPENCODE_MAJOR,
    facts_version="2.4.5",
    roots=(
        # OpenCode loads plugins, agents, commands and MCP servers from its
        # config directory and runs provider SDKs from its cache. Those roots
        # are per-run, so a plant in one launch cannot reach another. Host
        # config the session may read shares read-only.
        StateRoot(
            path=".config/opencode",
            shadow="opencode-config",
            lifetime="run",
            share_ro=(
                "AGENTS.md",
                "agents",
                "commands",
                "opencode.json",
                "opencode.jsonc",
                "plugins",
                "skills",
            ),
        ),
        # Sessions, the database and the stored credential persist per project,
        # and separately under --ow, so a session on a peer starts apart from
        # the project's stored login and one project's state never reaches
        # another's.
        StateRoot(
            path=".local/share/opencode",
            shadow="opencode-data",
            lifetime="project",
        ),
        StateRoot(
            path=".local/state/opencode", shadow="opencode-state", lifetime="run"
        ),
        StateRoot(path=".cache/opencode", shadow="opencode-cache", lifetime="run"),
        # opencode falls back to Claude Code's user-level rules file and skills,
        # so the same two paths are shared read-only and nothing else of
        # ~/.claude. The project's own rules file arrives with the project mount.
        StateRoot(
            path=".claude",
            shadow="opencode-claude",
            lifetime="run",
            share_ro=("CLAUDE.md", "skills"),
        ),
    ),
    # The host's opencode runs provider packages from its cache and keeps
    # state beside its data, so all four of its directories are fenced.
    protected=(
        ".config/opencode",
        ".local/share/opencode",
        ".local/state/opencode",
        ".cache/opencode",
        ".claude",
    ),
    replica="",
    replica_scrubber="",
    credential_env="",
    credential_ow_path="",
    credential_file="",
    credential_link="",
    login_hint=(
        "run /connect once inside (each project keeps its own login); the "
        "provider's hosts must be on the [egress] allow-list"
    ),
    telemetry_off="",
    telemetry_in_settings=False,
    proxy_env=("HTTPS_PROXY", "https_proxy"),
    prepare=OPENCODE_PREPARE,
    permission_default=(),
    settings_flag="",
    settings_env="OPENCODE_CONFIG_CONTENT",
    settings_mount="",
    mandatory_host="",
    inference_path_regex=OPENCODE_INFERENCE_PATH,
    inference_allow="POST /v1/chat/completions, plain query string only",
    inference_short="POST /v1/chat/completions",
    credential_vendor="provider",
    key_env="",
    key_account="",
    key_project_file="",
    key_url="",
    ide=False,
    session_settings=opencode_session_settings,
)

VIBE = Profile(
    name="vibe",
    command="vibe-dev",
    binary="vibe",
    image_target="vibe",
    build_arg="VIBE_VERSION",
    cache_bust_arg="VIBE_CACHE_BUST",
    version_env="VIBE_DEV_VIBE_VERSION",
    default_version=VIBE_MAJOR,
    facts_version="3.2.7",
    roots=(
        # Vibe keeps everything per user under ~/.vibe: config, hooks, agents,
        # skills, plugins, the API key, the trust file and one session store
        # for every project. The trust file stays private, so the answer to
        # Vibe's trust prompt persists for this project and never reaches the
        # host. The shadow is per project and separate under --ow.
        # Behavior config shares read-only. Nothing shares read-write: the
        # session store is global, so sharing it would expose every project's
        # sessions.
        # config.toml stays private. Vibe migrates it at every start and saves
        # with a rename onto the file; over a single-file mount the rename
        # fails and the session does not start.
        StateRoot(
            path=".vibe",
            shadow="vibe-state",
            lifetime="project",
            share_ro=(
                "AGENTS.md",
                "agents",
                # The scripts a shared hooks.toml names, by Vibe's own
                # convention of ~/.vibe/hooks/<script>.
                "hooks",
                "hooks.toml",
                "plugins",
                "prompts",
                "skills",
                "skills.toml",
            ),
        ),
        # Vibe also loads the user's Agent Skills directory. Only that one
        # path of ~/.agents is shared, read-only.
        StateRoot(
            path=".agents",
            shadow="vibe-agents",
            lifetime="run",
            share_ro=("skills",),
        ),
    ),
    # The host's vibe loads skills from ~/.agents, so a writable mount of it
    # would let a session plant one there.
    protected=(".vibe", ".agents"),
    replica="",
    replica_scrubber="",
    # No relocated store: the launcher holds one key for every project (the
    # key_* fields below). A key in ~/.vibe/.env, inside the project shadow,
    # is that project's own, and the separate shadow --ow uses holds none.
    credential_env="",
    credential_ow_path="",
    credential_file="",
    credential_link="",
    login_hint=(
        f"create a Mistral API key at {VIBE_KEY_URL} and run 'vibe-dev key' "
        "once to enter it; it serves every project. 'vibe-dev --setup' in a "
        "project stores a key for that project alone"
    ),
    telemetry_off="VIBE_ENABLE_TELEMETRY=false",
    telemetry_in_settings=False,
    # Vibe's HTTP client reads HTTP_PROXY for a plain-HTTP request, and the
    # --ow endpoint is plain HTTP, so only the HTTPS names are set.
    proxy_env=("HTTPS_PROXY", "https_proxy"),
    prepare=VIBE_PREPARE,
    # Vibe's own default (accept-edits) applies; --approval-policy and
    # --auto-approve pass through.
    permission_default=(),
    settings_flag="",
    settings_env=VIBE_SETTINGS_ENV,
    settings_mount="",
    mandatory_host="api.mistral.ai",
    # The same OpenAI-style chat path OpenCode sends.
    inference_path_regex=OPENCODE_INFERENCE_PATH,
    inference_allow="POST /v1/chat/completions, plain query string only",
    inference_short="POST /v1/chat/completions",
    credential_vendor="Mistral",
    # Vibe reads MISTRAL_API_KEY, and a value in the process environment wins
    # over ~/.vibe/.env (read from the 3.2.7 source). The launcher therefore
    # passes its held key only when the project's own .env names none.
    key_env="MISTRAL_API_KEY",
    key_account="mistral-api-key",
    key_project_file=".vibe/.env",
    key_url=VIBE_KEY_URL,
    ide=False,
    session_settings=vibe_session_settings,
)

CODEX = Profile(
    name="codex",
    command="codex-dev",
    binary="codex",
    image_target="codex",
    build_arg="CODEX_VERSION",
    cache_bust_arg="CODEX_CACHE_BUST",
    version_env="CODEX_DEV_CODEX_VERSION",
    default_version=CODEX_DEFAULT_VERSION,
    facts_version="0.179.0",
    roots=(
        # Codex keeps everything per user under ~/.codex: the login, the user
        # config with each project's trust answer, hooks, rules, skills,
        # plugins and one session store for every project. The shadow is per
        # project and separate under --ow. Behavior config shares read-only.
        # Nothing shares read-write: the session store is global, so sharing
        # it would expose every project's sessions.
        # config.toml and auth.json stay private. Codex replaces each by a
        # rename onto the file, which a single-file mount refuses, and the
        # host's login is never the session's. Three directories stay private
        # because Codex writes inside them (read from the source of 0.177.3):
        # a staging directory in plugins, its bundled skills into
        # skills/.system at startup, and rules/default.rules on an "always
        # allow" answer. The host's skills reach a session through ~/.agents.
        StateRoot(
            path=".codex",
            shadow="codex-state",
            lifetime="project",
            share_ro=("AGENTS.md", "hooks.json", "themes"),
        ),
        # Codex also loads the user's Agent Skills directory. Only that one
        # path of ~/.agents is shared, read-only.
        StateRoot(
            path=".agents",
            shadow="codex-agents",
            lifetime="run",
            share_ro=("skills",),
        ),
    ),
    # The host's codex loads skills from ~/.agents, so a writable mount of it
    # would let a session plant one there.
    protected=(".codex", ".agents"),
    replica="",
    replica_scrubber="",
    # One login for every project. Codex has no variable that relocates
    # auth.json alone, so the file sits in the launcher's credential directory
    # and each project's shadow reaches it through a symlink. Read from the
    # source of 0.177.3: Codex resolves a symlinked auth.json, replaces the
    # target by a rename beside it, and takes its commit lock beside the
    # target, so two sessions share the file and the lock.
    credential_env="",
    credential_ow_path="",
    credential_file="auth.json",
    credential_link=".codex/auth.json",
    login_hint=(
        "run 'codex-dev login --device-auth' once (every project uses that "
        "login); chatgpt.com and auth.openai.com must be on the [egress] "
        "allow-list"
    ),
    # Codex has no telemetry variable: the switch is two keys of the settings
    # document.
    telemetry_off="",
    telemetry_in_settings=True,
    # Codex's HTTP client keeps reqwest's proxy handling, which reads
    # HTTP_PROXY for a plain-HTTP request. A keyless peer would be plain
    # HTTP, so only the HTTPS names are set.
    proxy_env=("HTTPS_PROXY", "https_proxy"),
    prepare=CODEX_PREPARE,
    permission_default=CODEX_PERMISSION_DEFAULT,
    settings_flag="",
    settings_env="",
    settings_mount=CODEX_SETTINGS_MOUNT,
    # Inference for a ChatGPT login, the model catalog and usage. The shipped
    # policy lists auth.openai.com beside it, for the login and its refresh.
    mandatory_host="chatgpt.com",
    # No shape is admitted: Codex speaks the Responses API alone, and what it
    # sends to a keyless peer is unobserved.
    inference_path_regex="",
    inference_allow="",
    inference_short="",
    credential_vendor="OpenAI",
    key_env="",
    key_account="",
    key_project_file="",
    key_url="",
    ide=False,
    session_settings=codex_session_settings,
)

PROFILES: dict[str, Profile] = {
    CLAUDE.name: CLAUDE,
    OPENCODE.name: OPENCODE,
    VIBE.name: VIBE,
    CODEX.name: CODEX,
}


def project_key_rule(profile: Profile) -> Callable[[str], str] | None:
    """Return how the tool names a project's directory, or None when it keeps none per project."""
    for root in profile.roots:
        if root.project_dir and root.project_key is not None:
            return root.project_key
    return None


def profile_for(name: str) -> Profile:
    """Return the named profile, or refuse naming the ones that exist."""
    try:
        return PROFILES[name]
    except KeyError:
        known = ", ".join(sorted(PROFILES))
        raise ConfigError(f"unknown tool {name!r} (known: {known})") from None


def _others(profile: Profile) -> list[Profile]:
    """List every profile except the given one, in registry order."""
    return [o for o in PROFILES.values() if o.name != profile.name]


def protected_paths(profile: Profile) -> list[tuple[str, str]]:
    """Pair every tool's protected path with the binary it configures, this tool's first."""
    # A fence that knew only its own tool would let one tool's session rewrite
    # the files that decide how another runs on the host.
    owners: dict[str, str] = {}
    for owner in (profile, *_others(profile)):
        for path in owner.protected:
            owners.setdefault(path, owner.binary)
    return list(owners.items())


def _credential_link(profile: Profile) -> str:
    """Return the profile's login link, refusing one the launcher could not place."""
    link = profile.credential_link
    if not link:
        return ""
    # The launcher writes the link into a project shadow it created itself,
    # one level down, and names the shared file after it.
    root, _, name = link.rpartition("/")
    lifetimes = {r.path: r.lifetime for r in profile.roots}
    if lifetimes.get(root) != "project" or name != profile.credential_file:
        raise ConfigError(
            f"login link {link!r} is not the credential file, directly below "
            "a project-lifetime state root"
        )
    if profile.credential_env:
        raise ConfigError("a profile relocates its login or links it, not both")
    if profile.key_env:
        # The held key sits in the directory the link mounts read-write.
        raise ConfigError("a profile holds a key or links its login, not both")
    return link


def _permission_records(profile: Profile) -> list[str]:
    """Render the injected permission choices, each record led by the index of its choice."""
    # The index lets the launcher drop one choice and keep the others.
    records = []
    for index, choice in enumerate(profile.permission_default):
        for value in (*choice.flags, *choice.overrides):
            if "|" in value:
                raise ConfigError(f"permission record contains '|': {value!r}")
        records += [f"PERM_DEFAULT={index}|{flag}" for flag in choice.flags]
        records += [f"PERM_OVERRIDE={index}|{glob}" for glob in choice.overrides]
    return records


def shell_profile(profile: Profile) -> str:
    """Render the launcher's view of a profile: one KEY=VALUE per line, lists repeated."""
    # Read in a loop and never evaluated. Newlines separate records, and a
    # record's own fields are separated by '|', so neither may appear in a value.
    lines = [
        f"NAME={profile.name}",
        f"COMMAND={profile.command}",
        f"BINARY={profile.binary}",
        f"IMAGE_TARGET={profile.image_target}",
        f"BUILD_ARG={profile.build_arg}",
        f"CACHE_BUST_ARG={profile.cache_bust_arg}",
        f"VERSION_ENV={profile.version_env}",
        f"DEFAULT_VERSION={profile.default_version}",
        f"FACTS_VERSION={profile.facts_version}",
        f"REPLICA={profile.replica}",
        f"REPLICA_SCRUBBER={profile.replica_scrubber}",
        f"CREDENTIAL_ENV={profile.credential_env}",
        f"CREDENTIAL_OW_PATH={profile.credential_ow_path}",
        f"CREDENTIAL_FILE={profile.credential_file}",
        f"CREDENTIAL_LINK={_credential_link(profile)}",
        f"LOGIN_HINT={profile.login_hint}",
        f"TELEMETRY_OFF={profile.telemetry_off}",
        f"PREPARE={profile.prepare}",
        f"SETTINGS_FLAG={profile.settings_flag}",
        f"SETTINGS_ENV={profile.settings_env}",
        f"SETTINGS_MOUNT={profile.settings_mount}",
        f"MANDATORY_HOST={profile.mandatory_host}",
        f"INFERENCE_ALLOW={profile.inference_allow}",
        f"INFERENCE_SHORT={profile.inference_short}",
        f"CREDENTIAL_VENDOR={profile.credential_vendor}",
        f"KEY_ENV={profile.key_env}",
        f"KEY_ACCOUNT={profile.key_account}",
        f"KEY_PROJECT_FILE={profile.key_project_file}",
        f"KEY_URL={profile.key_url}",
        f"IDE={'1' if profile.ide else '0'}",
        *_permission_records(profile),
        *(f"PROXY_ENV={name}" for name in profile.proxy_env),
        *(f"PROTECTED={path}|{binary}" for path, binary in protected_paths(profile)),
        # Every other tool's command: its data directory holds host-run code
        # and credentials, so no session may mount it.
        *(f"OTHER_COMMAND={o.command}" for o in _others(profile)),
    ]
    for path, binary in protected_paths(profile):
        if "|" in path or "|" in binary:
            raise ConfigError(f"protected path record contains '|': {path!r}")
    # The engine writes the path into a mount spec, where ':' separates the
    # fields and a relative target is read as a volume name.
    mount = profile.settings_mount
    if mount and (not mount.startswith("/") or ":" in mount):
        raise ConfigError(
            f"settings mount path must be absolute and hold no ':': {mount!r}"
        )
    for root in profile.roots:
        fields = [
            root.path,
            root.shadow,
            root.project_dir,
            *root.share_rw_dirs,
            *root.share_rw_files,
            *root.share_ro,
            *(f for o in root.overlays for f in (o.under, o.sub, o.shadow, o.note)),
        ]
        for field in fields:
            if "|" in field:
                raise ConfigError(f"profile record field contains '|': {field!r}")
        lines.append(
            f"ROOT={root.path}|{root.shadow}|{root.project_dir}|{root.lifetime}"
        )
        lines += [f"RW_DIR={root.path}|{name}" for name in root.share_rw_dirs]
        lines += [f"RW_FILE={root.path}|{name}" for name in root.share_rw_files]
        lines += [f"RO={root.path}|{name}" for name in root.share_ro]
        lines += [
            f"OVERLAY={root.path}|{o.under}|{o.sub}|{o.shadow}|{o.note}"
            for o in root.overlays
        ]
    for line in lines:
        if "\n" in line:
            raise ConfigError(f"profile value contains a newline: {line!r}")
    return "\n".join(lines) + "\n"
