#!/usr/bin/env python3
"""The engine every agent-dev tool shares: the policy file's reader and the proxy's rules.

It knows no agent tool: the per-tool facts live in agent_dev_profiles and arrive as parameters.
"""

import hashlib
import ipaddress
import re
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import TypeAlias

# The launcher reads the port back from `settings` rather than keeping a copy.
PROXY_PORT = 3128
# The one port the forward listener tunnels to.
SSL_PORT = 443
# The proxy's second listener, --ow only: a reverse proxy with one fixed
# origin, the [open-weight] peer. The session sends it ordinary requests, so
# the proxy reads method and path instead of tunnelling bytes.
OW_PROXY_PORT = 3129
MAX_PORT = 65535
# What `peer` means by default: the host machine, reached through the engine's
# gateway name the launcher passes in.
OW_PEER_HOST = "host"
OW_DEFAULT_PORT = 11434
# The session's request timeout under --ow. One value: a local model answers
# in tens of seconds, and a ceiling nobody reaches costs nothing.
OW_TIMEOUT_MS = 1_800_000
# squid matches the path after percent-decoding; a decoded NUL ends the match
# early while the raw bytes reach the peer. No admitted path carries a
# percent sign, so the whole class is refused.
OW_ESCAPE_REGEX = "%"
# squid's name rules try a reverse lookup for a numeric host that matched no
# name, so an address whose reverse record names a listed domain would pass.
# Every name rule therefore carries the flag that turns the lookup off.
NO_LOOKUP = "-n"
# A CONNECT host that is an address. Every dot-separated part is a decimal,
# octal or hexadecimal number, the forms an address parser accepts, or the
# host carries a colon, which only a bracketed IPv6 literal does. The last
# label of a domain name is never a number.
_NUMBER = "(0[xX][0-9a-fA-F]+|[0-9]+)"
NUMERIC_HOST_REGEXES = (rf"^{_NUMBER}(\.{_NUMBER})*$", ":")

# Destinations refused above the allow-list in both modes: the host, the LAN,
# cloud instance metadata, carrier NAT, and "this network".
PRIVATE_V4 = (
    "0.0.0.0/8",
    "10.0.0.0/8",
    "100.64.0.0/10",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "172.16.0.0/12",
    "192.0.0.0/24",
    "192.88.99.0/24",
    "192.168.0.0/16",
    "198.18.0.0/15",
)
# ::ffff:0:0/96 is absent on purpose: squid stores every IPv4 destination in
# that mapped form, so the range would deny all egress, and it normalizes a
# mapped CONNECT to the v4 form before the ACL runs. 6to4 gets no such
# normalization, so 2002::/16 does the work the mapped range cannot.
PRIVATE_V6 = (
    "::/128",
    "::1/128",
    "64:ff9b::/96",
    "2002::/16",
    "fc00::/7",
    "fe80::/10",
)

MODES = ("allow-list", "open")

# Every table and key the file may carry; anything else is refused by name.
SCHEMA = {
    "mounts": ("rw", "ro"),
    "egress": ("mode", "allow"),
    "telemetry": ("enabled",),
    "open-weight": ("peer", "port", "model", "models"),
}

_TOKEN_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_:"
)
_DOMAIN_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
)
_SUBNET_CHARS = frozenset("0123456789abcdefABCDEF.:/")

# The sort key of the pinned names that share a target on one display line.
NameRank: TypeAlias = Callable[[str], tuple[int, str]]


class ConfigError(Exception):
    """A defect in the config file, phrased for the operator."""


@dataclass(frozen=True, slots=True)
class OpenWeightConfig:
    """The [open-weight] table: one open-weight peer and the model map the session gets."""

    # Pinned model name -> the tag the peer serves.
    models: tuple[tuple[str, str], ...]
    # The root session's model, one of the mapped names. The agents name
    # their pins; the session itself runs whatever its own settings say, and
    # an unmapped name reaches the peer as is.
    model: str
    peer: str = OW_PEER_HOST
    port: int = OW_DEFAULT_PORT


@dataclass(frozen=True)
class Config:
    """One parsed policy file with its paths already $HOME-expanded."""

    rw: tuple[str, ...] = ()
    ro: tuple[str, ...] = ()
    mode: str = "allow-list"
    allow: tuple[str, ...] = ()
    # Telemetry off is a declaration inside the session, not an egress rule:
    # the intake hosts still have to clear the allow-list.
    telemetry: bool = False
    # None: no [open-weight] table, and --ow refuses to launch.
    open_weight: OpenWeightConfig | None = None


@dataclass(frozen=True, slots=True)
class OpenWeightPolicy:
    """The reverse port's inputs: the peer already resolved to a name or address."""

    gateway: str
    port: int
    # The one request shape the reverse port admits, as a squid urlpath_regex.
    # It comes from the profile and is never a setting: the client chooses the
    # path, no peer needs another, and a wider shape would be the
    # model-management API the port exists to refuse.
    path_regex: str


@dataclass(frozen=True, slots=True)
class ProxyPolicy:
    """The inputs of one launch's proxy configuration."""

    # The session network's subnets: one per address family the engine enables.
    subnets: tuple[str, ...]
    mode: str
    allow: tuple[str, ...]
    # The tool's command name: it names the proxy's files and its host name.
    tool: str
    # The session's name: the proxy's config comment carries it.
    label: str
    # The one host the session cannot work without; an empty allow-list names it.
    mandatory_host: str
    ide_gateway: str | None = None
    ide_port: int | None = None
    open_weight: OpenWeightPolicy | None = None
    # The address the forward listener binds; None listens on every address,
    # which a container of its own needs.
    listen: str | None = None
    # The folder of the log files; None writes to the container's own output.
    log_dir: str | None = None


def project_shadow_key(path: str) -> str:
    """Name a per-project shadow: a readable slug of the last path part plus a hash of the whole path."""
    # Two projects must never share a shadow. A key built by replacing
    # characters collides (`/a/b-c` and `/a/b/c`), so the whole physical path
    # is hashed and the slug only helps a human read the directory listing.
    digest = hashlib.sha256(path.encode("utf-8", "surrogateescape")).hexdigest()[:16]
    slug = re.sub(r"[^A-Za-z0-9]+", "-", PurePosixPath(path).name).strip("-")
    return f"{slug[:32]}-{digest}" if slug else digest


def expand_home(entry: str, home: str) -> str:
    """Expand a leading $HOME, the one expansion a config path gets."""
    if entry == "$HOME" or entry.startswith("$HOME/"):
        return home + entry.removeprefix("$HOME")
    return entry


def _table(data: dict[str, object], name: str) -> dict[str, object]:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"[{name}] must be a table")
    return value


def _printable(name: str) -> str:
    """Reduce a name the file chose to printable ASCII."""
    # A quoted TOML key may carry an escape sequence, and the refusal that
    # names it is printed to the operator's terminal.
    return "".join(c if " " <= c <= "~" else "?" for c in name)


def _check_schema(data: dict[str, object], where: str, tables: list[str]) -> None:
    """Refuse anything the file may not carry, naming it and the tables this tool reads."""
    for table, keys in sorted(data.items()):
        if table not in tables:
            # A scalar at file scope is the forgotten-header typo, not an
            # unknown table; naming it a table would misdirect the operator.
            shown = _printable(table)
            kind = f"table [{shown}]" if isinstance(keys, dict) else f"key {shown!r}"
            raise ConfigError(
                f"unknown {kind} at the top level of {where}. This version reads "
                f"{', '.join('[' + t + ']' for t in tables)}. Remove that entry or "
                "correct its name."
            )
        if not isinstance(keys, dict):
            continue
        for key in sorted(keys):
            if key not in SCHEMA[table]:
                raise ConfigError(
                    f"unknown key {table}.{_printable(key)} in {where}. [{table}] takes "
                    f"{', '.join(SCHEMA[table])}. Remove that key or correct its name."
                )


def _str(table: dict[str, object], key: str, default: str, where: str) -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"{where}.{key} must be a string")
    return value


def _bool(table: dict[str, object], key: str, where: str, *, default: bool) -> bool:
    # A quoted "true" would read as a truthy string and silently mean the
    # opposite of the file's plain sense.
    value = table.get(key, default)
    if not isinstance(value, bool):
        raise ConfigError(f"{where}.{key} must be true or false (unquoted)")
    return value


def _str_list(table: dict[str, object], key: str, where: str) -> tuple[str, ...]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ConfigError(f"{where}.{key} must be an array of strings")
    return tuple(str(v) for v in value)


def _mount_paths(
    table: dict[str, object], key: str, home: str, where: str
) -> tuple[str, ...]:
    """Read one [mounts] list with $HOME expanded, refusing a control character."""
    # A path reaches the terminal and a KEY=VALUE line the launcher reads
    # record by record: an escape sequence repaints the screen and a line
    # break starts another record.
    entries = _str_list(table, key, "mounts")
    for entry in entries:
        if any(c < " " or "\x7f" <= c <= "\x9f" for c in entry):
            raise ConfigError(
                f"invalid mounts.{key} entry in {where}: {entry!r}. A path "
                "holds no control character; correct the entry."
            )
    paths = tuple(expand_home(entry, home) for entry in entries)
    for entry, path in zip(entries, paths, strict=True):
        # A relative path would be read inside the project, where a session
        # can leave a link to another host file.
        if not path.startswith("/"):
            raise ConfigError(
                f"invalid mounts.{key} entry in {where}: {entry!r}. A mount "
                "path starts with / or with $HOME; correct the entry."
            )
    return paths


def validate_token(value: str, what: str) -> str:
    """Refuse a value interpolated raw into squid.conf unless it is a plain token."""
    # A newline in an interpolated value forges a directive line above the
    # denies, so the invariant belongs to the emitter, not its caller.
    if not value or any(c not in _TOKEN_CHARS for c in value):
        raise ConfigError(
            f"invalid {what}: {value!r}. It takes letters, digits, dot, hyphen, "
            "underscore and colon only."
        )
    return value


def validate_domain(entry: str, where: str) -> str:
    """Refuse an allow-list entry that is not a host or a dot-prefixed domain."""
    # A malformed entry squid silently ignores would read as allowed.
    body = entry.removeprefix(".")
    if not body or body != body.strip():
        raise ConfigError(f"empty allow-list entry in {where}")
    if any(c not in _DOMAIN_CHARS for c in body):
        raise ConfigError(
            f"invalid allow-list entry in {where}: {entry!r}. An entry takes letters, "
            "digits, dots and hyphens only: it is a domain, not a URL, port or CIDR."
        )
    if ".." in body or body.startswith((".", "-")) or body.endswith((".", "-")):
        raise ConfigError(f"invalid allow-list entry in {where}: {entry!r}")
    # A numeric host is refused above the allow rule and the rule compares
    # names only, so an address entry would look allowed and behave denied.
    # The proxy's own pattern decides: it also reads a short, hexadecimal or
    # integer form as an address.
    if re.search(NUMERIC_HOST_REGEXES[0], body):
        raise ConfigError(
            f"invalid allow-list entry in {where}: {entry!r}. An address never "
            "matches a domain rule; name the host instead."
        )
    # The proxy compares names without regard to case.
    return entry.lower()


def _int(table: dict[str, object], key: str, default: int, where: str) -> int:
    # bool is an int subclass; `port = true` must not read as 1.
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{where}.{key} must be an integer")
    return value


def _names_loopback(host: str) -> bool:
    """Say whether a host is localhost or an address of the machine that resolves it."""
    # A trailing dot ends a full name, and every name below localhost is loopback.
    name = host.lower().rstrip(".")
    if name == "localhost" or name.endswith(".localhost"):
        return True
    return _first_octet(name) in (0, 127)


_MOST_ADDRESS_PARTS = 4


def _number(part: str) -> int:
    """Read one part of an address as C does: 0x for hexadecimal, a leading 0 for octal."""
    if part.lower().startswith("0x"):
        return int(part, 16)
    return int(part, 8 if part.startswith("0") and len(part) > 1 else 10)


def _first_octet(name: str) -> int | None:
    """Return the first octet of an IPv4 address in any form a resolver reads, None for a name."""
    # A resolver takes one to four parts, each decimal, octal or hexadecimal,
    # and a single part is the whole 32-bit address.
    parts = name.split(".")
    try:
        first, *rest = (_number(part) for part in parts)
    except ValueError:
        return None
    if len(parts) > _MOST_ADDRESS_PARTS or min(first, *rest, 0) < 0:
        return None
    return first >> 24 if not rest else first


def validate_peer(value: str, where: str) -> str:
    """Refuse a peer that is not a host name or an IPv4 address."""
    # The peer lands in squid.conf raw and in a command line: a URL or a
    # host:port would read as another directive shape, `port` has its own key,
    # and a leading dash would read as an option. A colon also rules out an
    # IPv6 literal; the squid directives would need bracket forms for it.
    if value == OW_PEER_HOST:
        return value
    if _names_loopback(value):
        raise ConfigError(
            f"invalid {where}.peer: {value!r}. The proxy would look for the model "
            f'server inside its own container. For a server on this machine write "{OW_PEER_HOST}".'
        )
    if (
        not value
        or value != value.strip()
        or value.startswith("-")
        or ":" in value
        or "/" in value
        or any(c not in _TOKEN_CHARS for c in value)
    ):
        raise ConfigError(
            f'invalid {where}.peer: {value!r}. It takes "{OW_PEER_HOST}" (the host '
            "machine), a host name or an IPv4 address; the port is a separate key."
        )
    return value


def validate_model_token(value: object, what: str) -> str:
    """Refuse a model name or tag that is not one printable, option-safe token."""
    # Both sides reach the session as JSON, the launcher's output and a
    # command line: printable ASCII keeps a control byte off the terminal, no
    # whitespace keeps it one token, no leading dash keeps it an argument.
    # The launcher splits each line it reads at an equals sign and drops a
    # trailing one, so a token carries none.
    if (
        not isinstance(value, str)
        or not value
        or value.startswith("-")
        or "=" in value
        or any(c.isspace() or not (" " < c <= "~") for c in value)
    ):
        raise ConfigError(
            f"invalid {what}: {value!r}. It takes one token of printable ASCII, with "
            "no whitespace, no equals sign and no leading dash."
        )
    return value


def _open_weight(data: dict[str, object], where: str) -> OpenWeightConfig | None:
    """Read the [open-weight] table; absent means the reverse port does not exist."""
    # Read on every launch, flag or not: a table that will not validate is
    # refused by name rather than left looking like policy.
    if "open-weight" not in data:
        return None
    table = _table(data, "open-weight")
    peer = validate_peer(
        _str(table, "peer", OW_PEER_HOST, "open-weight"), "open-weight"
    )
    port = _int(table, "port", OW_DEFAULT_PORT, "open-weight")
    if not 0 < port <= MAX_PORT:
        raise ConfigError(f"open-weight.port out of range: {port}")
    if port == SSL_PORT:
        # The forward port tunnels CONNECT to 443 for any allowed public name,
        # so a peer there would also be reachable with its whole API.
        raise ConfigError(
            "open-weight.port 443 is also the forward port's tunnel port. Serve the "
            "peer on another port."
        )
    raw_models = table.get("models", {})
    if not isinstance(raw_models, dict):
        raise ConfigError(
            "[open-weight.models] must be a table of pinned name = served tag"
        )
    models: list[tuple[str, str]] = []
    # File order: the first mapping is the root session's default model.
    for name, tag in raw_models.items():
        validate_model_token(name, "pinned model name in [open-weight.models]")
        models.append((name, validate_model_token(tag, f"open-weight.models.{name}")))
    if not models:
        # Without the map every dispatch names a pinned model the peer does
        # not serve, and fails one request at a time.
        raise ConfigError(
            f"[open-weight.models] in {where} is empty. Map each pinned model name to "
            "the tag the peer serves."
        )
    model = _str(table, "model", models[0][0], "open-weight")
    if model not in dict(models):
        raise ConfigError(
            f"open-weight.model {model!r} is not a key of [open-weight.models]. The root "
            "session's model must be a mapped name."
        )
    return OpenWeightConfig(models=tuple(models), model=model, peer=peer, port=port)


def load(path: Path, home: str, *, reads_telemetry: bool = True) -> Config:
    """Parse and validate one config file, naming the file in every defect."""
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc.strerror}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path} is not valid TOML: {exc}") from exc
    if "telemetry" in data and not reads_telemetry:
        # A key that does nothing would read as policy: refuse it by name.
        raise ConfigError(
            f"{path} has a [telemetry] table, which this tool has no setting "
            "for. Remove it."
        )
    tables = sorted(t for t in SCHEMA if reads_telemetry or t != "telemetry")
    _check_schema(data, str(path), tables)
    mounts = _table(data, "mounts")
    egress = _table(data, "egress")
    telemetry = _table(data, "telemetry")
    mode = _str(egress, "mode", "allow-list", "egress")
    if mode not in MODES:
        raise ConfigError(
            f"egress.mode must be one of {', '.join(MODES)} (got {mode!r})"
        )
    allow = tuple(
        validate_domain(entry, str(path))
        for entry in _str_list(egress, "allow", "egress")
    )
    return Config(
        rw=_mount_paths(mounts, "rw", home, str(path)),
        ro=_mount_paths(mounts, "ro", home, str(path)),
        mode=mode,
        allow=allow,
        telemetry=_bool(telemetry, "enabled", "telemetry", default=False),
        open_weight=_open_weight(data, str(path)),
    )


def shell_settings(config: Config, rank: NameRank) -> str:
    """Render the launcher's view: one KEY=VALUE per line, list values repeated."""
    # The launcher reads these in a loop and never evals; newlines are the
    # record separator, so a value may not contain one.
    lines = [
        f"EGRESS={config.mode}",
        f"PROXY_PORT={PROXY_PORT}",
        f"TELEMETRY={'1' if config.telemetry else '0'}",
        *(f"RW={path}" for path in config.rw),
        *(f"RO={path}" for path in config.ro),
    ]
    # The token and the timeout reach the session through the profile's
    # settings alone; the launcher only displays the peer and the map.
    if config.open_weight is not None:
        lines += [
            f"OW_PEER={config.open_weight.peer}",
            f"OW_PORT={config.open_weight.port}",
            f"OW_PROXY_PORT={OW_PROXY_PORT}",
            *(f"OW_TAG={tag}" for tag in served_tags(config.open_weight)),
            *(f"OW_TARGET={line}" for line in target_lines(config.open_weight, rank)),
        ]
    for line in lines:
        if "\n" in line:
            raise ConfigError(f"config value contains a newline: {line!r}")
    return "\n".join(lines) + "\n"


def served_tags(open_weight: OpenWeightConfig) -> list[str]:
    """Name each distinct target once, in first-appearance order."""
    return list(dict.fromkeys(tag for _, tag in open_weight.models))


def target_lines(open_weight: OpenWeightConfig, rank: NameRank) -> list[str]:
    """Render one line per target: the names that map to it, ranked, session marked."""
    lines = []
    for tag in served_tags(open_weight):
        names = sorted((n for n, t in open_weight.models if t == tag), key=rank)
        shown = [f"{n} (session)" if n == open_weight.model else n for n in names]
        lines.append(f"{tag} <- {', '.join(shown)}")
    return lines


def _ide_pinhole(gateway: str, port: int) -> list[str]:
    """Render the rules that admit the one preflighted IDE port."""
    if not 0 < port <= MAX_PORT:
        raise ConfigError(f"IDE port out of range: {port}")
    # The name rule compares names only, so an address gateway takes a dst
    # rule; getting this wrong closes the pinhole while looking bridged.
    try:
        ipaddress.ip_address(gateway)
    except ValueError:
        host_rule = f"acl ide_host dstdomain {NO_LOOKUP} {gateway}"
    else:
        host_rule = f"acl ide_host dst {gateway}"
    return [
        host_rule,
        f"acl ide_port port {port}",
        "http_access allow session ide_host ide_port",
    ]


def _ow_listener(open_weight: OpenWeightPolicy) -> list[str]:
    """Render the reverse port: one fixed origin, reached only through the peer."""
    # The listener is named so its rules match on the port, not on the
    # destination: the session chooses nothing about where this port leads.
    # no-vhost: the request's Host header (proxy:3129) is ignored and the URL
    # is rebuilt from defaultsite, so the path is the only session-chosen part.
    return [
        f"http_port {OW_PROXY_PORT} accel defaultsite={open_weight.gateway} no-vhost name=ow",
        f"cache_peer {open_weight.gateway} parent {open_weight.port} 0 no-query originserver "
        "no-digest name=ow",
    ]


def _ow_rules(path_regex: str) -> list[str]:
    """Render the rules that admit exactly the one request shape."""
    return [
        "acl ow_port myportname ow",
        f"acl ow_paths urlpath_regex {path_regex}",
        f"acl ow_escaped urlpath_regex {OW_ESCAPE_REGEX}",
        "acl POST method POST",
        # squid resolves an ACL at the line that names it, so the peer routing
        # follows the definitions. The reverse port goes to the peer and
        # nowhere else; the peer serves the reverse port alone.
        "never_direct allow ow_port",
        "cache_peer_access ow allow ow_port",
        "cache_peer_access ow deny all",
        "http_access deny ow_port ow_escaped",
        "http_access allow session ow_port POST ow_paths",
        # Everything else on the reverse port: model management (/api/pull,
        # /api/delete, /api/push), listings, other methods.
        "http_access deny ow_port",
    ]


def _validate_subnet(subnet: str) -> None:
    """Refuse a subnet that is not an address and a prefix length."""
    # ipaddress accepts an IPv6 zone after a percent sign, and a zone may
    # carry any character, a line break included; squid.conf takes the value
    # raw, above every deny.
    if any(c not in _SUBNET_CHARS for c in subnet):
        raise ConfigError(
            f"invalid subnet: {subnet!r}. It takes an address and a prefix length: "
            "hex digits, dots, colons and a slash only."
        )
    ipaddress.ip_network(subnet, strict=False)


def _validate_placement(policy: ProxyPolicy) -> None:
    """Refuse a listening address or a log folder squid.conf cannot carry raw."""
    if policy.listen is not None:
        ipaddress.IPv4Address(policy.listen)
    if policy.log_dir is not None:
        for part in policy.log_dir.removeprefix("/").split("/"):
            validate_token(part, "proxy log folder")


def covers(entry: str, host: str) -> bool:
    """Say whether an allow-list entry admits the host."""
    # A dot-prefixed entry admits its domain and every name below it.
    return entry == host or (
        entry.startswith(".") and f".{host.removeprefix('.')}".endswith(entry)
    )


def squid_hosts(allow: tuple[str, ...]) -> tuple[str, ...]:
    """Drop each host a listed domain already covers, because squid refuses the pair."""
    return tuple(
        host
        for host in allow
        if not any(entry != host and covers(entry, host) for entry in allow)
    )


def require_allow_list(allow: tuple[str, ...], mandatory_host: str) -> None:
    """Refuse an allow-list that names no host."""
    if not allow:
        needed = mandatory_host or "the hosts the session needs"
        raise ConfigError(
            f"the allow-list is empty, so the session could reach nothing. Add at "
            f"least {needed}, or launch with --open-egress."
        )


def _validate_policy(policy: ProxyPolicy) -> None:
    """Refuse a policy squid would misread."""
    if policy.mode not in MODES:
        raise ConfigError(f"unknown egress mode: {policy.mode!r}")
    if not policy.subnets:
        raise ConfigError(
            "the session's network names no subnet, so the proxy would have "
            "no client to admit"
        )
    for subnet in policy.subnets:
        _validate_subnet(subnet)
    if policy.mode == "allow-list":
        require_allow_list(policy.allow, policy.mandatory_host)
    if (policy.ide_gateway is None) != (policy.ide_port is None):
        raise ConfigError("the IDE bridge needs both a gateway and a port")
    validate_token(policy.label, "proxy config label")
    validate_token(policy.tool, "proxy config tool")
    _validate_placement(policy)
    if policy.ide_gateway is not None:
        validate_token(policy.ide_gateway, "IDE gateway")
    if policy.open_weight is not None:
        validate_token(policy.open_weight.gateway, "open-weight peer")
        if policy.open_weight.gateway == OW_PEER_HOST:
            raise ConfigError("the open-weight peer must be resolved to a gateway name")
        if not 0 < policy.open_weight.port <= MAX_PORT:
            raise ConfigError(
                f"open-weight port out of range: {policy.open_weight.port}"
            )


def _allow_list_rules(tool: str) -> list[str]:
    """Render the rules that refuse every host the allow-list does not name."""
    return [
        f"acl numeric_host dstdom_regex {NO_LOOKUP} {' '.join(NUMERIC_HOST_REGEXES)}",
        "http_access deny numeric_host",
        f'acl allowed dstdomain {NO_LOOKUP} "/etc/{tool}/allowlist.txt"',
        "http_access deny !allowed",
    ]


def _log_targets(log_dir: str | None) -> list[str]:
    """Name the files squid logs to."""
    if log_dir is None:
        return ["access_log stdio:/dev/stdout squid", "cache_log stdio:/dev/stderr"]
    return [
        f"access_log stdio:{log_dir}/access.log squid",
        f"cache_log {log_dir}/cache.log",
    ]


def emit_squid_conf(policy: ProxyPolicy) -> str:
    """Render the proxy's whole policy for one launch."""
    # http_access is first-match-wins, so the order is the policy. Only the
    # session's subnet may ask. The reverse port admits its one request shape
    # and then nothing else, so no later rule can see that port. CONNECT only.
    # The one IDE port sits above the private-range deny, since the host is at
    # a private address. Port 443 only. Under the allow-list a numeric host and
    # then every unlisted name are refused before any rule that resolves the
    # destination, so a refused name never leaves as a DNS query. Every other
    # private destination is refused, so a listed name resolving or rebinding
    # into the host or LAN does not connect. What is left is allowed. Deny all.
    _validate_policy(policy)
    lines = [
        f"# generated by {policy.tool} for {policy.label} — regenerated every launch",
        f"http_port {f'{policy.listen}:' if policy.listen else ''}{PROXY_PORT}",
        *(_ow_listener(policy.open_weight) if policy.open_weight is not None else []),
        # squid aborts at startup when it cannot derive an FQDN.
        f"visible_hostname {policy.tool}-proxy",
        "pid_filename none",
        "coredump_dir /tmp",
        # The pinger opens raw ICMP sockets, which cap-drop=ALL denies; it
        # only ranks cache peers against each other, and at most one exists.
        "pinger_enable off",
        "cache deny all",
        "cache_mem 8 MB",
        *_log_targets(policy.log_dir),
        "cache_store_log none",
        "logfile_rotate 0",
        "httpd_suppress_version_string on",
        "via off",
        "forwarded_for delete",
        "shutdown_lifetime 1 second",
        "",
        f"acl session src {' '.join(policy.subnets)}",
        "acl CONNECT method CONNECT",
        f"acl SSL_ports port {SSL_PORT}",
        "http_access deny !session",
    ]
    if policy.open_weight is not None:
        lines.extend(_ow_rules(policy.open_weight.path_regex))
    lines.append("http_access deny !CONNECT")
    if policy.ide_gateway is not None and policy.ide_port is not None:
        lines.extend(_ide_pinhole(policy.ide_gateway, policy.ide_port))
    lines.append("http_access deny CONNECT !SSL_ports")
    listed = policy.mode == "allow-list"
    if listed:
        lines.extend(_allow_list_rules(policy.tool))
    lines.extend(
        [
            f"acl to_private dst {' '.join(PRIVATE_V4)}",
            f"acl to_private6 dst {' '.join(PRIVATE_V6)}",
            "http_access deny to_private",
            "http_access deny to_private6",
            f"http_access allow session{' allowed' if listed else ''}",
            "http_access deny all",
        ]
    )
    return "\n".join(lines) + "\n"


def open_weight_policy(
    config: Config, host_gateway: str | None, path_regex: str
) -> OpenWeightPolicy:
    """Resolve the [open-weight] table into the reverse port's inputs."""
    if config.open_weight is None:
        raise ConfigError("--ow needs an [open-weight] table in the config")
    gateway = config.open_weight.peer
    if gateway == OW_PEER_HOST:
        if not host_gateway:
            raise ConfigError(
                'an [open-weight] peer of "host" needs the engine\'s host gateway'
            )
        gateway = host_gateway
    return OpenWeightPolicy(
        gateway=gateway, port=config.open_weight.port, path_regex=path_regex
    )
