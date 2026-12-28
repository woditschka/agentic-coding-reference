"""Gate network egress and raw writes in the harness glue against one sanctioned-exception manifest."""

import ast
import functools
import re
import tomllib
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from verify_harness.battery import Battery, shell_scripts
from verify_harness.checks.confinement_ast import (
    GIT_NETWORK_SUBCOMMANDS,
    NETWORK_MODULES,
    NETWORK_TOOL_RE,
    SSH_CLIENTS,
    WRITE_MODULES,
    EgressRules,
    _file_egress_hits,
    _import_bindings,
    _imports_module,
    _write_primitive,
    ssh_option_hits,
)
from verify_harness.text import HERE, ROOT, read_text, rel

SHOWN_HITS = 15
# The scanned tiers: the shipped runtime that runs on a consumer machine,
# and the producer tooling with every user-level tool under tools/. The
# battery's own package is the checker and stays out.
# core and stacks are the shipped tier, scanned on their own; verify_harness
# is the checker itself; init holds project-owned skeletons, not glue.
UNSCANNED_TOP_DIRS = frozenset({"core", "stacks", "verify_harness", "init"})
HTTPS_PREFIX = "https://"
# One shipped module starts git, under the canonical environment. A spawner
# sanction naming git anywhere else in the shipped trees is refused; an
# unsanctioned git call already fails at its line.
GIT_GATEWAY = "harness/core/scripts/agent-team/gitcall.py"
SHIPPED_GIT_TREES = (
    "harness/core/",
    "harness/stacks/",
    "harness/marketplace/",
    # The producer modules a plugin bundles beside its engines.
    "harness/init.py",
    "harness/registry.py",
    "harness/upgrade_floor.py",
    "harness/write_guard.py",
)
# The gateway's module name: its runner is private, and each public
# operation owns its argument list.
GIT_GATEWAY_MODULE = "gitcall"
# The one tree whose files may be sanctioned to start ssh.
SSH_TREE = "tools/"


@dataclass(frozen=True)
class ConfinementPolicy:
    """The sanctioned exceptions to the egress and write gates, immutable all the way down."""

    writers: Mapping[str, str]
    egress: frozenset[tuple[str, str]]
    network: Mapping[str, str]
    spawners: Mapping[str, frozenset[str]]
    shell_egress: Mapping[str, frozenset[str]]
    ssh: Mapping[str, str]


def _sanctioned_egress(data: Any, path: Path) -> frozenset[tuple[str, str]]:  # noqa: ANN401
    """Parse the egress pairs of the loaded manifest, refusing a prefix that is not origin-bounded."""
    pairs = frozenset(
        (str(entry["subcommand"]), str(entry["url_prefix"]))
        for entry in data.get("sanctioned_egress", [])
    )
    for subcommand, prefix in pairs:
        # An empty prefix sanctions every host and a slash-less one admits
        # lookalike domains.
        if (
            not subcommand
            or not prefix.startswith(HTTPS_PREFIX)
            or "/" not in prefix[len(HTTPS_PREFIX) :]
        ):
            raise RuntimeError(
                f"confinement policy malformed ({path}): egress pair "
                f"({subcommand!r}, {prefix!r}) — the prefix must be https:// and "
                "extend past the host (origin-bounded), the subcommand non-empty"
            )
    return pairs


def _sanctioned_shell_egress(data: Any, path: Path) -> Mapping[str, frozenset[str]]:  # noqa: ANN401
    """Parse the per-script git network subcommands, refusing an empty or unknown set."""
    entries = {
        str(entry["path"]): (
            frozenset(str(s) for s in entry["subcommands"]),
            str(entry["why"]),
        )
        for entry in data.get("sanctioned_shell_egress", [])
    }
    for relpath, (subcommands, _why) in entries.items():
        # An empty set sanctions nothing, and a name outside the scanned set
        # is one the gate never reports.
        if not subcommands or not subcommands <= GIT_NETWORK_SUBCOMMANDS:
            raise RuntimeError(
                f"confinement policy malformed ({path}): shell egress for "
                f"{relpath!r} names {sorted(subcommands)} — it must be a "
                f"non-empty subset of {sorted(GIT_NETWORK_SUBCOMMANDS)}"
            )
    return MappingProxyType(
        {relpath: subcommands for relpath, (subcommands, _why) in entries.items()}
    )


def _sanctioned_ssh(data: Any, path: Path) -> Mapping[str, str]:  # noqa: ANN401
    """Parse the files that may start ssh, refusing one outside the user-level tools."""
    entries = {
        str(entry["path"]): str(entry["why"])
        for entry in data.get("sanctioned_ssh", [])
    }
    for relpath in entries:
        # The shipped runtime and the producer tooling reach no other machine.
        if not relpath.startswith(SSH_TREE) or ".." in Path(relpath).parts:
            raise RuntimeError(
                f"confinement policy malformed ({path}): sanctioned_ssh names "
                f"{relpath!r} — only a file under {SSH_TREE} may start ssh"
            )
    return MappingProxyType(entries)


def _load_confinement_policy(path: Path | None = None) -> ConfinementPolicy:
    """Parse the confinement manifest into a policy, raising on any malformed entry."""
    path = path or HERE / "confinement-policy.toml"
    try:
        data = tomllib.loads(read_text(path))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise RuntimeError(f"confinement policy unreadable ({path}): {exc}") from exc
    try:
        return ConfinementPolicy(
            writers=MappingProxyType(
                {
                    str(entry["path"]): str(entry["why"])
                    for entry in data.get("sanctioned_writer", [])
                }
            ),
            network=MappingProxyType(
                {
                    str(entry["path"]): str(entry["why"])
                    for entry in data.get("sanctioned_network", [])
                }
            ),
            egress=_sanctioned_egress(data, path),
            shell_egress=_sanctioned_shell_egress(data, path),
            ssh=_sanctioned_ssh(data, path),
            spawners=MappingProxyType(
                {
                    str(entry["path"]): frozenset(str(s) for s in entry["spawns"])
                    for entry in data.get("sanctioned_spawner", [])
                }
            ),
        )
    except (KeyError, TypeError) as exc:
        raise RuntimeError(
            f"confinement policy malformed ({path}): missing field {exc}"
        ) from exc


@functools.cache
def _policy() -> ConfinementPolicy:
    """Return the loaded manifest, parsed once and lazily."""
    # Lazy, so a broken manifest surfaces as a step failure inside the two
    # gate steps rather than an import-time crash before any step runs.
    return _load_confinement_policy()


def _is_test_file(path: Path) -> bool:
    """Tell whether a file is test scaffolding, which spawns and writes freely."""
    return "tests" in path.parts or path.name.startswith("test_")


def _python_under(root: Path) -> Iterator[Path]:
    """Yield the non-test Python files under root."""
    for path in root.rglob("*.py"):
        if "__pycache__" not in path.parts and not _is_test_file(path):
            yield path


def _tool_dirs() -> list[Path]:
    """List every directory under tools/, so a new tool cannot land unscanned."""
    tools = ROOT / "tools"
    if not tools.is_dir():
        return []
    return sorted(path for path in tools.iterdir() if path.is_dir())


def _gate_targets() -> tuple[list[Path], list[Path]]:
    """Return the (shipped, producer) file lists the gate scans."""
    shipped = [
        path
        for root in (HERE / "core", HERE / "stacks")
        if root.exists()
        for path in _python_under(root)
    ]
    producer = [
        path
        for path in _python_under(HERE)
        if path.relative_to(HERE).parts[0] not in UNSCANNED_TOP_DIRS
    ]
    producer.extend(path for tool in _tool_dirs() for path in _python_under(tool))
    producer.extend(_python_under(ROOT / "scripts"))
    return sorted(set(shipped)), sorted(set(producer))


# One git command in a bash pipeline segment, and the network subcommand
# words inside it. A word is judged wherever it stands in the command, so an
# option argument spelled like a sanctioned subcommand cannot hide a second
# one; quotes are stripped before the search.
GIT_COMMAND_RE = re.compile(r"(?<![\w-])git\b[^|;&]*")
# A dot on either side marks a config key (`remote.pushDefault`), not a word.
GIT_NETWORK_WORD_RE = re.compile(
    r"(?<![\w.-])(" + "|".join(sorted(GIT_NETWORK_SUBCOMMANDS)) + r")(?![\w.-])"
)
# Options that make git run a command or read configuration from its argv. A
# sanction names subcommands; none of these rides along with one.
GIT_COMMAND_OPTION_RE = re.compile(
    r"(?<![\w-])(--upload-pack|--receive-pack|--exec|--config-env|-c)(?![\w-])"
)
# Escape-aware for double quotes; bash single quotes admit no escapes.
_QUOTED_RE = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')
# Both command-substitution forms execute even inside double quotes.
_SUBSHELL_RE = re.compile(r"\$\(([^)]*)\)")
_BACKTICK_RE = re.compile(r"`([^`]*)`")


def _folded_lines(text: str) -> list[tuple[int, str]]:
    """Return (first line number, logical line) pairs with backslash continuations folded."""
    folded: list[tuple[int, str]] = []
    buffer, start = "", 1
    for number, line in enumerate(text.splitlines(), 1):
        if not buffer:
            start = number
        continues = line.endswith("\\") and not line.endswith("\\\\")
        # A backslash that ends a comment continues nothing: the shell runs
        # the next line.
        if continues and _uncommented(line)[1] == line:
            buffer += line[:-1] + " "
            continue
        folded.append((start, buffer + line))
        buffer = ""
    if buffer:
        folded.append((start, buffer))
    return folded


def _uncommented(line: str) -> tuple[str, str]:
    """Return (quote-masked line, original line) cut at the first word-opening `#`."""
    # Quotes are masked length-preserving before the comment cut, so a `#`
    # inside a string cannot hide the rest of the line; the cut is judged on
    # the original line, so masking never promotes `""#` into a comment.
    masked = _QUOTED_RE.sub(lambda m: " " * len(m.group()), line)
    for hash_mark in re.finditer("#", masked):
        index = hash_mark.start()
        if index == 0 or line[index - 1] in " \t":
            return masked[:index], line[:index]
    return masked, line


@dataclass
class ShellSanction:
    """The git network subcommands one script may run, and the ones its scan has met."""

    allowed: frozenset[str] = frozenset()
    used: set[str] = field(default_factory=set)


def _git_command_hits(
    script: Path, lineno: int, command: str, sanction: ShellSanction | None
) -> list[str]:
    """List what one git command reaches beyond the script's sanction."""
    hits = []
    sanctioned = False
    for subcommand in GIT_NETWORK_WORD_RE.findall(command):
        if sanction is not None and subcommand in sanction.allowed:
            sanction.used.add(subcommand)
            sanctioned = True
            continue
        hits.append(
            f"{rel(script)}:{lineno}: shell git subcommand {subcommand!r} "
            "reaches the network"
        )
    if sanctioned:
        hits.extend(
            f"{rel(script)}:{lineno}: git option {option!r} on a sanctioned "
            "network command runs a command or sets configuration"
            for option in GIT_COMMAND_OPTION_RE.findall(command)
        )
    return hits


def _bash_line_hits(
    script: Path, lineno: int, line: str, sanction: ShellSanction | None = None
) -> list[str]:
    """List the network CLIs and unsanctioned git network subcommands one bash line executes."""
    # A quoted string is data, but a substitution executes even inside
    # double quotes, so its content is scanned before the quotes go. The
    # ceiling: a quoted command word reaching execution (`"curl" url`, eval,
    # `bash -c`) and a `)` literal truncating a substitution stay invisible.
    # So does the line a string closes on when the string spans lines.
    masked, line = _uncommented(line)
    substitutions = [
        _QUOTED_RE.sub(" ", inner)
        for pattern in (_SUBSHELL_RE, _BACKTICK_RE)
        for inner in pattern.findall(line)
    ]
    hits: list[str] = []
    for segment in [*substitutions, masked]:
        tool = NETWORK_TOOL_RE.search(segment)
        if tool:
            hits.append(f"{rel(script)}:{lineno}: shell network tool {tool.group(1)!r}")
        for command in GIT_COMMAND_RE.findall(segment):
            hits.extend(_git_command_hits(script, lineno, command, sanction))
    return list(dict.fromkeys(hits))


def _dead_sanction_hits(paths: list[str], scanned: set[str], kind: str) -> list[str]:
    """Flag a sanction naming a file that is missing or outside the scan targets."""
    hits = []
    for relpath in paths:
        if not (ROOT / relpath).is_file():
            hits.append(
                f"{relpath}: {kind} in confinement-policy.toml names a missing file"
            )
        elif relpath not in scanned:
            # A sanction the gate never reads is never enforced and never
            # probed stale.
            hits.append(
                f"{relpath}: confinement-policy.toml sanctions a file outside the "
                "gate's scan targets — dead entry"
            )
    return hits


def _parsed(path: Path) -> ast.Module | None:
    """Parse one file, or None when the syntax step owns its failure."""
    try:
        return ast.parse(read_text(path), str(path))
    except (SyntaxError, ValueError, UnicodeDecodeError):
        return None


def _starts_ssh(tree: ast.Module) -> bool:
    """Tell whether a call in the file is given a list that opens with an ssh client."""
    return any(
        isinstance(argument, (ast.List, ast.Tuple))
        and argument.elts
        and isinstance(argument.elts[0], ast.Constant)
        and argument.elts[0].value in SSH_CLIENTS
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        for argument in node.args
    )


def _file_network_hits(
    path: Path, tier: str, policy: ConfinementPolicy, used_egress: set[tuple[str, str]]
) -> list[str]:
    """Judge one Python file's imports and spawns, then probe its sanctions for staleness."""
    tree = _parsed(path)
    if tree is None:
        return []
    relpath = path.relative_to(ROOT).as_posix()
    rules = EgressRules(
        tier,
        net_exempt=relpath in policy.network,
        is_spawner=relpath in policy.spawners,
        allowed=policy.spawners.get(relpath, frozenset()),
        egress=policy.egress,
        may_ssh=relpath in policy.ssh,
    )
    hits = _file_egress_hits(path, tree, rules, used_egress)
    if rules.is_spawner and not _imports_module(tree, frozenset({"subprocess"})):
        hits.append(f"{relpath}: stale sanctioned_spawner — no subprocess import")
    if rules.net_exempt and not _imports_module(tree, NETWORK_MODULES):
        hits.append(f"{relpath}: stale sanctioned_network — no network-module import")
    if rules.may_ssh:
        hits.extend(ssh_option_hits(relpath, tree))
    if rules.may_ssh and not _starts_ssh(tree):
        hits.append(f"{relpath}: stale sanctioned_ssh — no call starts ssh")
    return hits


def _git_sanction_hits(policy: ConfinementPolicy) -> list[str]:
    """Flag a sanction letting a shipped file other than the gateway start git."""
    return [
        f"{relpath}: confinement-policy.toml lets a shipped file start git; "
        f"only {GIT_GATEWAY} does"
        for relpath, spawns in sorted(policy.spawners.items())
        if "git" in spawns
        and relpath.startswith(SHIPPED_GIT_TREES)
        and relpath != GIT_GATEWAY
    ]


def _private_gateway_name(name: str) -> bool:
    """Tell whether a gateway attribute is private to the gateway: one leading underscore, not a dunder."""
    return name.startswith("_") and not name.startswith("__")


def _gateway_bypass_hits(relpath: str, tree: ast.Module) -> list[str]:
    """Flag a shipped file reaching git past the gateway's named operations, or a public gateway function taking git arguments."""
    if relpath == GIT_GATEWAY:
        return [
            f"{relpath}:{node.lineno}: public {node.name}() passes the caller's "
            "arguments to git; each operation owns its argument list"
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and not node.name.startswith("_")
            and node.args.vararg is not None
        ]
    reached: list[tuple[int, str]] = []
    module_of, _ = _import_bindings(tree)
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            # The gateway under any name it was imported as.
            and module_of.get(node.value.id, node.value.id) == GIT_GATEWAY_MODULE
        ):
            reached.append((node.lineno, node.attr))
        elif isinstance(node, ast.ImportFrom) and node.module == GIT_GATEWAY_MODULE:
            reached.extend((node.lineno, alias.name) for alias in node.names)
    return [
        f"{relpath}:{lineno}: {GIT_GATEWAY_MODULE}.{name} is private to "
        f"{GIT_GATEWAY}; call a named operation"
        for lineno, name in reached
        if _private_gateway_name(name)
    ]


def _shell_gate_targets() -> list[Path]:
    """List every maintained shell script: harness, tools, the repo-level scripts, the git hooks."""
    targets = []
    for base in [HERE, *_tool_dirs(), ROOT / "scripts", ROOT / ".githooks"]:
        for script in shell_scripts(base):
            # init/ holds project-owned skeletons, not harness glue.
            if base == HERE and "init" in script.relative_to(HERE).parts:
                continue
            targets.append(script)
    return targets


def _bash_network_hits(policy: ConfinementPolicy) -> list[str]:
    """Scan every maintained shell script, then probe the shell sanctions for staleness."""
    hits = []
    used: dict[str, set[str]] = {}
    for script in _shell_gate_targets():
        relpath = script.relative_to(ROOT).as_posix()
        sanction = ShellSanction(policy.shell_egress.get(relpath, frozenset()))
        used[relpath] = sanction.used
        for lineno, line in _folded_lines(read_text(script)):
            hits.extend(_bash_line_hits(script, lineno, line, sanction))
    hits.extend(
        _dead_sanction_hits(
            list(policy.shell_egress), set(used), "sanctioned_shell_egress"
        )
    )
    hits.extend(
        f"{relpath}: stale sanctioned_shell_egress — no git {subcommand!r} left"
        for relpath, subcommands in sorted(policy.shell_egress.items())
        for subcommand in sorted(subcommands - used.get(relpath, subcommands))
    )
    return hits


def _report_hits(b: Battery, header: str, hits: list[str]) -> None:
    """Fail once with the first hits listed and the overflow counted."""
    shown = [f"    {hit}" for hit in hits[:SHOWN_HITS]]
    if len(hits) > SHOWN_HITS:
        shown.append(f"    … and {len(hits) - SHOWN_HITS} more")
    b.fail(header + "\n" + "\n".join(shown))


def check_no_network(b: Battery) -> None:
    """Refuse network egress from the shipped runtime and the producer tooling."""
    b.note("no network egress (imports, subprocess, shell tools)")
    try:
        policy = _policy()
    except RuntimeError as exc:
        b.fail(str(exc))
        return
    shipped, producer = _gate_targets()
    scanned = {path.relative_to(ROOT).as_posix() for path in [*shipped, *producer]}
    hits = _dead_sanction_hits(
        [*policy.network, *policy.spawners, *policy.ssh], scanned, "sanctioned entry"
    )
    hits.extend(_git_sanction_hits(policy))
    for path in shipped:
        tree = _parsed(path)
        if tree is not None:
            hits.extend(_gateway_bypass_hits(path.relative_to(ROOT).as_posix(), tree))
    used_egress: set[tuple[str, str]] = set()
    tiers = [
        *((path, "shipped") for path in shipped),
        *((path, "producer") for path in producer),
    ]
    for path, tier in tiers:
        hits.extend(_file_network_hits(path, tier, policy, used_egress))
    hits.extend(
        f"confinement-policy.toml: stale sanctioned_egress "
        f"({subcommand!r}, {prefix!r}) — no call exercises it"
        for subcommand, prefix in sorted(policy.egress - used_egress)
    )
    hits.extend(_bash_network_hits(policy))
    if hits:
        _report_hits(b, "network egress is not permitted from the harness glue:", hits)
    else:
        b.record_pass(
            f"no network egress ({len(shipped)} shipped + {len(producer)} producer)"
        )


def _file_write_hits(path: Path, policy: ConfinementPolicy) -> list[str]:
    """Judge one Python file's raw writes, or probe its writer sanction for staleness."""
    tree = _parsed(path)
    if tree is None:
        return []
    relpath = path.relative_to(ROOT).as_posix()
    bindings = _import_bindings(tree)
    raw = [
        (node.lineno, hit)
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and (hit := _write_primitive(node, bindings))
    ]
    # A WRITE_MODULES import is itself the write capability, so it keeps a
    # sanction exercised even with no labelable call.
    if relpath in policy.writers:
        if not raw and not _imports_module(tree, WRITE_MODULES):
            return [f"{relpath}: stale sanctioned_writer — no raw write left"]
        return []
    hits = []
    if _imports_module(tree, WRITE_MODULES):
        hits.append(
            f"{relpath}: imports a file-creating module "
            f"({'/'.join(sorted(WRITE_MODULES))}) — route through "
            "write_guard or sanction the file"
        )
    hits.extend(
        f"{rel(path)}:{lineno}: raw write {hit} — route through write_guard"
        for lineno, hit in raw
    )
    return hits


def check_confined_writes(b: Battery) -> None:
    """Confine raw filesystem writes to the sanctioned writer files."""
    b.note("confined writes (raw writes only in sanctioned files)")
    try:
        policy = _policy()
    except RuntimeError as exc:
        b.fail(str(exc))
        return
    shipped, producer = _gate_targets()
    scanned = sorted(set(shipped) | set(producer))
    scanned_rel = {path.relative_to(ROOT).as_posix() for path in scanned}
    hits = _dead_sanction_hits(list(policy.writers), scanned_rel, "sanctioned_writer")
    for path in scanned:
        hits.extend(_file_write_hits(path, policy))
    if hits:
        _report_hits(
            b,
            "raw filesystem writes must route through write_guard "
            "(or the file be sanctioned in confinement-policy.toml):",
            hits,
        )
    else:
        b.record_pass(
            f"writes confined ({len(policy.writers)} sanctioned, all others via write_guard)"
        )
