#!/usr/bin/env python3
"""Check the engines a marketplace setup copied: the bytes, then that they start.

    python3 verify-install.py <plugin-root> <target-dir>

The plugin bundles engine.sha256, one checksum per engine file. Each copied
file must match it, so a partial or damaged copy fails here and not in the
middle of a slice. An entry in the engine folder the list does not name stops
the check before any engine starts: Python would load it in place of a module.
The smoke check then imports every engine module and asks each engine command
for its help, on this machine's python3. Exit 0 healthy,
1 a mismatch or a failed start, 2 usage. Runs from the read-only plugin
cache and writes nothing; stdlib only.
"""

import os
import subprocess
import sys
from pathlib import Path, PurePosixPath

# The shared comparison sits in the plugin's hooks folder, beside the hooks
# that load it; this script runs isolated (-I), so the folder joins the path.
sys.path.insert(0, str(Path(__file__).resolve().parent / "hooks"))
from engine_copies import (
    MANIFEST,
    Entry,
    ManifestError,
    changed,
    read_manifest,
    unlisted,
    unlisted_notice,
)

USAGE = "usage: verify-install.py <plugin-root> <target-dir>"
ARGS = 3
USAGE_EXIT = 2
FAILURE_EXIT = 1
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
    "        print(f'{name}: {exc}', file=sys.stderr)\n"
    "raise SystemExit(failed)\n"
)


def copy_problems(entries: list[Entry], target: Path) -> list[str]:
    """List every engine file that is missing from the target or differs from the plugin's."""
    return [
        f"{rel}: differs from the plugin's copy"
        if os.path.lexists(target / rel)
        else f"{rel}: missing"
        for rel in changed(entries, target)
    ]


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
    # The child needs the engine folder first on its import path, so it runs
    # without -I: the caller checks that folder for unlisted entries first.
    # -E keeps the caller's PYTHON* variables off the path; -B keeps bytecode
    # out of the project.
    try:
        result = subprocess.run(
            [sys.executable, "-E", "-B", *argv],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=START_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return f"gave no answer within {START_TIMEOUT_S} seconds"
    except OSError as exc:
        return f"did not start ({exc.strerror or exc})"
    if result.returncode == 0:
        return ""
    return result.stderr.strip() or f"exited with code {result.returncode}"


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
        problems = copy_problems(entries, target)
        extra = unlisted(entries, target)
    except ManifestError as exc:
        print(f"verify: {_printable(str(exc))}", file=sys.stderr)
        return FAILURE_EXIT
    except OSError as exc:
        where = f" at {exc.filename}" if exc.filename else ""
        print(
            _printable(
                f"verify: an engine file{where} could not be read "
                f"({exc.strerror or exc}), so the install was not checked. "
                "Run the plugin's materialize skill again."
            ),
            file=sys.stderr,
        )
        return FAILURE_EXIT
    if problems:
        _report(
            "these engine files in the project are missing or differ from the "
            "plugin's, so the install is incomplete. Run the plugin's "
            "materialize skill again; if they still differ, reinstall the plugin.",
            problems,
        )
    if extra:
        # Checked before the first start: an engine started beside such a
        # file would load it.
        print(f"verify: {_printable(unlisted_notice(extra))}", file=sys.stderr)
    if problems or extra:
        return FAILURE_EXIT
    problems = start_problems(entries, target)
    if problems:
        _report(
            "these engines do not start on this machine's python3, so the "
            "install is incomplete. Resolve the error each line names, then "
            "run the plugin's materialize skill again.",
            problems,
        )
        return FAILURE_EXIT
    print(
        f"verified: {len(entries)} engine file(s) match the plugin; "
        f"{len(engine_modules(entries))} module(s) import and "
        f"{len(engine_commands(entries))} command(s) answer --help"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
