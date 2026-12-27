#!/usr/bin/env python3
"""Read the machines file and the policy file, and derive every file the policy decides.

Both files are data on the Mac. A typo is refused by name, so it never reads as policy.
"""

import hashlib
import ipaddress
import json
import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import agent_dev_config as shared

TOOL = "claude-vm"
LOOPBACK = "127.0.0.1"
LOG_DIR = "/var/log/squid"
MANDATORY_HOST = "api.anthropic.com"
SSH_PORT = 22
MAX_PORT = 65535
PARALLELS = "parallels"
SSH = "ssh"
MACHINE_KEYS = {
    PARALLELS: ("type", "vm", "cpus", "memory_gb", "disk_gb"),
    SSH: ("type", "address", "port"),
}
# The name becomes a file name, an SSH alias and a git ref, so the narrowest
# of the three decides its form.
MACHINE_NAME = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?")
VM_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,60}")
HOST_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?")
MIN_CPUS, MIN_MEMORY_GB, MIN_DISK_GB = 2, 6, 48
# The caches a build writes; everything else in the home stays closed to a
# sandboxed command.
SANDBOX_WRITES = ("~/.gradle", "~/.m2", "~/.npm", "~/go", "~/.cache")
VERSION_PATTERNS = {
    "JAVA_MAJOR": r"\bjava-(\d+)-amazon-corretto-jdk",
    "NODE_MAJOR": r"nodejs\.org/dist/latest-v(\d+)\.x/",
    "GOLANGCI": r"^ARG GOLANGCI_LINT_VERSION=(v[\d.]+)$",
    "RUFF": r"'ruff==([\d.]+)'",
    "MYPY": r"'mypy==([\d.]+)'",
    "BANDIT": r"'bandit==([\d.]+)'",
    "CLAUDE_KEY": r"^ARG CLAUDE_GPG_FPR=([0-9A-F]{40})$",
}


class ConfigError(Exception):
    """A defect in a configuration file, phrased for the operator."""


@dataclass(frozen=True, slots=True)
class Machine:
    """One entry of the machines file. A size of None is computed by create."""

    name: str
    kind: str
    vm: str = ""
    address: str = ""
    port: int = SSH_PORT
    cpus: int | None = None
    memory_gb: int | None = None
    disk_gb: int | None = None


@dataclass(frozen=True, slots=True)
class Machines:
    """The machines file: every machine and the one a bare command means."""

    default: str
    entries: Mapping[str, Machine]

    def pick(self, name: str | None) -> Machine:
        """Return the named machine, or the default one."""
        wanted = name or self.default
        if wanted not in self.entries:
            raise ConfigError(
                f"hosts.toml names no machine {shown(wanted)}. "
                f"It names: {', '.join(sorted(self.entries))}."
            )
        return self.entries[wanted]


@dataclass(frozen=True, slots=True)
class Policy:
    """The policy file: the hosts a session reaches, and whether personal hooks travel."""

    allow: tuple[str, ...]
    copy_hooks: bool = False


def shown(value: object) -> str:
    """Quote a value from a file with every character that could steer a terminal escaped."""
    return ascii(value)


def _read(path: Path) -> dict[str, object]:
    try:
        return tomllib.loads(path.read_text("utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"{path} is missing. Install it with: install.sh") from exc
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"{path} cannot be read: {exc}") from exc


def _only(table: Mapping[str, object], keys: tuple[str, ...], where: str) -> None:
    unknown = sorted(set(table) - set(keys))
    if unknown:
        raise ConfigError(
            f"{where} has an unknown entry {shown(unknown[0])}. "
            f"It takes: {', '.join(keys)}."
        )


def _text(value: object, form: re.Pattern[str], where: str) -> str:
    if not isinstance(value, str) or form.fullmatch(value) is None:
        raise ConfigError(f"{where} is not valid: {shown(value)}.")
    return value


def _number(table: Mapping[str, object], key: str, low: int, where: str) -> int | None:
    value = table.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise ConfigError(f"{where}.{key} must be a whole number of at least {low}.")
    return value


def _machine(name: str, table: object) -> Machine:
    where = f"machines.{name}"
    if not isinstance(table, dict):
        raise ConfigError(f"{where} must be a table.")
    kind = table.get("type")
    if not isinstance(kind, str) or kind not in MACHINE_KEYS:
        raise ConfigError(f'{where}.type must be "{PARALLELS}" or "{SSH}".')
    _only(table, MACHINE_KEYS[kind], where)
    if kind == PARALLELS:
        return Machine(
            name,
            kind,
            vm=_text(table.get("vm", name), VM_NAME, f"{where}.vm"),
            cpus=_number(table, "cpus", MIN_CPUS, where),
            memory_gb=_number(table, "memory_gb", MIN_MEMORY_GB, where),
            disk_gb=_number(table, "disk_gb", MIN_DISK_GB, where),
        )
    port = _number(table, "port", 1, where) or SSH_PORT
    if port > MAX_PORT:
        raise ConfigError(f"{where}.port must be at most {MAX_PORT}.")
    return Machine(name, kind, address=_address(table.get("address"), where), port=port)


def _address(value: object, where: str) -> str:
    try:
        return str(ipaddress.ip_address(str(value)))
    except ValueError:
        return _text(value, HOST_NAME, f"{where}.address")


def load_machines(path: Path) -> Machines:
    """Read the machines file."""
    data = _read(path)
    _only(data, ("default", "machines"), path.name)
    tables = data.get("machines")
    if not isinstance(tables, dict) or not tables:
        raise ConfigError(f"{path.name} names no machine.")
    entries = {}
    for name, table in tables.items():
        _text(name, MACHINE_NAME, "a machine's name")
        if name.endswith("-admin"):
            raise ConfigError("a machine's name cannot end in -admin.")
        entries[name] = _machine(name, table)
    default = data.get("default", next(iter(entries)))
    if not isinstance(default, str) or default not in entries:
        raise ConfigError(f"default names no machine of {path.name}.")
    return Machines(str(default), entries)


def load_policy(path: Path) -> Policy:
    """Read the policy file."""
    return parse_policy(_read(path), path.name)


def parse_policy(data: Mapping[str, object], where: str) -> Policy:
    """Check a policy's tables."""
    _only(data, ("egress", "claude"), where)
    egress, claude = data.get("egress"), data.get("claude", {})
    if not isinstance(egress, dict) or not isinstance(claude, dict):
        raise ConfigError(f"{where} needs [egress], and [claude] must be a table.")
    _only(egress, ("allow",), "[egress]")
    _only(claude, ("copy_hooks",), "[claude]")
    allow, hooks = egress.get("allow"), claude.get("copy_hooks", False)
    if not isinstance(allow, list) or not isinstance(hooks, bool):
        raise ConfigError(
            "egress.allow must be a list and claude.copy_hooks true or false."
        )
    try:
        hosts = tuple(
            shared.validate_domain(h if isinstance(h, str) else "", where).lower()
            for h in allow
        )
    except shared.ConfigError as exc:
        raise ConfigError(str(exc)) from exc
    # A single label covers a whole top-level domain or a local name.
    broad = [h for h in hosts if "." not in h.removeprefix(".")]
    if broad:
        raise ConfigError(f"{shown(broad[0])} is too broad: name a host or a domain.")
    if MANDATORY_HOST not in hosts:
        raise ConfigError(f"egress.allow needs {MANDATORY_HOST}: Claude Code uses it.")
    return Policy(tuple(dict.fromkeys(hosts)), hooks)


def squid_hosts(allow: tuple[str, ...]) -> tuple[str, ...]:
    """Drop each host a listed domain already covers, because squid refuses the pair."""
    domains = [h for h in allow if h.startswith(".")]
    return tuple(
        host
        for host in allow
        if not any(
            host != domain and f".{host.removeprefix('.')}".endswith(domain)
            for domain in domains
        )
    )


def managed_settings(policy: Policy) -> str:
    """Render the settings Claude Code reads above every other file."""
    hosts: list[str] = []
    for host in policy.allow:
        # A leading dot covers the domain itself as well, a star does not.
        hosts += [host[1:], f"*{host}"] if host.startswith(".") else [host]
    settings = {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {"allowWrite": list(SANDBOX_WRITES)},
            "network": {
                "allowManagedDomainsOnly": True,
                "allowedDomains": list(dict.fromkeys(hosts)),
            },
        }
    }
    return json.dumps(settings, indent=2) + "\n"


def tool_versions(dockerfile: str) -> dict[str, str]:
    """Read claude-dev's tool versions, refusing one that is missing or ambiguous."""
    versions = {}
    for name, pattern in VERSION_PATTERNS.items():
        found = set(re.findall(pattern, dockerfile, re.MULTILINE))
        if len(found) != 1:
            raise ConfigError(
                f"the Dockerfile names {len(found)} versions for {name}, not one."
            )
        versions[name] = found.pop()
    return versions


def policy_files(policy: Policy, policy_text: str, dockerfile: str) -> dict[str, str]:
    """Render every file the VM derives from the policy and the versions."""
    hosts = squid_hosts(policy.allow)
    proxy = shared.ProxyPolicy(
        subnets=(f"{LOOPBACK}/32",),
        mode="allow-list",
        allow=hosts,
        tool=TOOL,
        label=TOOL,
        mandatory_host=MANDATORY_HOST,
        listen=LOOPBACK,
        log_dir=LOG_DIR,
    )
    versions = tool_versions(dockerfile)
    return {
        "claude-vm.toml": policy_text,
        "allowlist.txt": "".join(f"{host}\n" for host in hosts),
        "squid.conf": shared.emit_squid_conf(proxy),
        "managed-settings.json": managed_settings(policy),
        "versions.env": "".join(f"{k}={v}\n" for k, v in versions.items()),
    }


def digest(content: bytes) -> str:
    """Return the checksum that tells a file in the VM from the one on the Mac."""
    return hashlib.sha256(content).hexdigest()
