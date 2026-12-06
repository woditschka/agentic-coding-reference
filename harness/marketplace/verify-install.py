#!/usr/bin/env python3
"""Check the engines a marketplace setup copied: the bytes, then that they start.

    python3 verify-install.py <plugin-root> <target-dir>

The plugin bundles engine.sha256, one checksum per engine file. Each copied
file must match it, so a partial or damaged copy fails here and not in the
middle of a slice. The smoke check then imports every engine module and asks
each engine command for its help, on this machine's python3. Exit 0 healthy,
1 a mismatch or a failed start, 2 usage. Runs from the read-only plugin
cache and writes nothing; stdlib only.
"""

import hashlib
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import NamedTuple

USAGE = "usage: verify-install.py <plugin-root> <target-dir>"
ARGS = 3
USAGE_EXIT = 2
FAILURE_EXIT = 1
MANIFEST = "engine.sha256"
ENGINE_DIR = "scripts/agent-team"
SHOWN_PROBLEMS = 5
START_TIMEOUT_S = 60
# Runs in the engine directory, so the modules resolve as the engines import
# them. One line per module that fails, then a non-zero exit.
IMPORT_ALL = (
    "import importlib, sys\n"
    "failed = 0\n"
    "for name in sys.argv[1:]:\n"
    "    try:\n"
    "        importlib.import_module(name)\n"
    "    except Exception as exc:\n"
    "        failed = 1\n"
    "        print(f'{name}: {type(exc).__name__}: {exc}', file=sys.stderr)\n"
    "raise SystemExit(failed)\n"
)


class VerifyError(Exception):
    """A manifest this check cannot read."""


class Entry(NamedTuple):
    """One engine file of the manifest: its checksum and its project-relative path."""

    digest: str
    rel: str


def read_manifest(path: Path) -> list[Entry]:
    """Return the manifest's entries, refusing a line that is no checksum of a path inside the project."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise VerifyError(f"{path} unreadable: {exc}") from exc
    entries = []
    for line in lines:
        digest, _, rel = line.partition("  ")
        parts = PurePosixPath(rel).parts
        if not digest or not rel or ".." in parts or PurePosixPath(rel).is_absolute():
            raise VerifyError(f"{path}: malformed line {line!r}")
        entries.append(Entry(digest, rel))
    if not entries:
        raise VerifyError(f"{path} lists no engine file")
    return entries


def digest_of(path: Path) -> str:
    """Return the SHA-256 of a file's bytes."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def copy_problems(entries: list[Entry], target: Path) -> list[str]:
    """List every engine file that is missing from the target or differs from the plugin's."""
    problems = []
    for entry in entries:
        path = target / entry.rel
        if not path.is_file():
            problems.append(f"{entry.rel}: missing")
        elif digest_of(path) != entry.digest:
            problems.append(f"{entry.rel}: differs from the plugin's copy")
    return problems


def engine_modules(entries: list[Entry]) -> list[str]:
    """Return the dotted name of every Python module the manifest places in the engine directory."""
    names = set()
    for entry in entries:
        path = PurePosixPath(entry.rel)
        if path.suffix != ".py" or not path.is_relative_to(ENGINE_DIR):
            continue
        parts = path.relative_to(ENGINE_DIR).with_suffix("").parts
        names.add(".".join(parts[:-1] if parts[-1] == "__init__" else parts))
    return sorted(names)


def engine_commands(entries: list[Entry]) -> list[str]:
    """Return every Python file directly in the engine directory: the commands an agent runs."""
    return sorted(
        PurePosixPath(entry.rel).name
        for entry in entries
        if PurePosixPath(entry.rel).parent == PurePosixPath(ENGINE_DIR)
        and entry.rel.endswith(".py")
    )


def _start(argv: list[str], cwd: Path) -> str:
    """Run one child under this interpreter and return its failure text, empty when it exits 0."""
    # -E keeps the caller's PYTHON* variables off the child's path; -B keeps
    # bytecode out of the project.
    try:
        result = subprocess.run(
            [sys.executable, "-E", "-B", *argv],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=START_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"{type(exc).__name__}: {exc}"
    if result.returncode == 0:
        return ""
    return result.stderr.strip() or f"exit {result.returncode}"


def start_problems(entries: list[Entry], target: Path) -> list[str]:
    """List every engine module that does not import and every engine command that does not answer --help."""
    engines = target / ENGINE_DIR
    problems: list[str] = []
    failed = _start(["-c", IMPORT_ALL, *engine_modules(entries)], engines)
    if failed:
        problems.extend(f"import {line}" for line in failed.splitlines())
    for command in engine_commands(entries):
        failed = _start([command, "--help"], engines)
        if failed:
            last = failed.splitlines()[-1]
            problems.append(f"{command} --help: {last}")
    return problems


def _printable(text: str) -> str:
    return "".join(ch if ch.isprintable() else "?" for ch in text)


def _report(heading: str, problems: list[str]) -> None:
    print(f"verify: {heading}", file=sys.stderr)
    for problem in problems[:SHOWN_PROBLEMS]:
        print(f"  {_printable(problem)}", file=sys.stderr)
    if len(problems) > SHOWN_PROBLEMS:
        print(f"  and {len(problems) - SHOWN_PROBLEMS} more", file=sys.stderr)


def main(argv: list[str]) -> int:
    """Check the copy and the start from the command line and return the exit code."""
    if len(argv) != ARGS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    plugin, target = Path(argv[1]), Path(argv[2])
    try:
        entries = read_manifest(plugin / MANIFEST)
    except VerifyError as exc:
        print(f"verify: {exc}", file=sys.stderr)
        return FAILURE_EXIT
    problems = copy_problems(entries, target)
    if problems:
        _report("the copied engines do not match the plugin", problems)
        return FAILURE_EXIT
    problems = start_problems(entries, target)
    if problems:
        _report("the copied engines do not start on this machine", problems)
        return FAILURE_EXIT
    print(
        f"verified: {len(entries)} engine file(s) match the plugin; "
        f"{len(engine_modules(entries))} module(s) import and "
        f"{len(engine_commands(entries))} command(s) answer --help"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
