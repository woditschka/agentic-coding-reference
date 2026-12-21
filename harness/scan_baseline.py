"""Read the reasons for a security scanner's findings and write them in the scanner's form.

A source file is TOML: one `[[rules]]` table per reason, with the rule id, a
file or folder, a pattern for the text the scanner matched, and one sentence
of reason. The scanner reads a YAML file at the root of what it scans. The
packager writes one into each plugin and one for the marketplace branch;
render-branch-baseline.py prints the one of the agent-team branch.

A pattern is a glob over the whole value, case ignored, as the scanner
matches it: "*" stands for any run of characters, directory separators and
line ends included, and "?" for one. Stdlib only.
"""

import fnmatch
import json
import re
import tomllib
from collections.abc import Iterable, Mapping
from pathlib import Path

KEYS = frozenset({"id", "path", "message", "reason"})
FILE_NAME = ".skillspector-baseline.yaml"

Rule = dict[str, str]


class BaselineError(ValueError):
    """A source file whose entries are not in the form the scanner's file needs."""


def read_rules(source: Path) -> list[Rule]:
    """Return the entries of one source file, each with exactly the four keys."""
    rules: list[Rule] = tomllib.loads(source.read_text(encoding="utf-8"))["rules"]
    for rule in rules:
        if set(rule) != KEYS:
            raise BaselineError(
                f"{source.name}: an entry needs exactly {sorted(KEYS)}, got {sorted(rule)}"
            )
    return rules


def _glob(pattern: str) -> re.Pattern[str]:
    return re.compile(fnmatch.translate(pattern), re.IGNORECASE)


def path_matches(pattern: str, relative: str) -> bool:
    """Return whether a file's path below the scanned folder matches an entry's path."""
    return _glob(pattern).match(relative) is not None


def holds_text(rule: Mapping[str, str], path: Path) -> bool:
    """Return whether a file holds the text an entry's pattern matches."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return _glob(f"*{rule['message']}*").match(text) is not None


def files_of(rule: Mapping[str, str], files: Mapping[str, Path]) -> list[str]:
    """Return the paths, of those given, that sit under the entry's path and hold its text."""
    return [
        relative
        for relative, path in sorted(files.items())
        if path_matches(rule["path"], relative) and holds_text(rule, path)
    ]


def render(header: Iterable[str], rules: Iterable[Mapping[str, str]]) -> str:
    """Return the scanner's file: the header as comments, then one entry per rule."""
    lines = [f"# {line}".rstrip() for line in header]
    lines += ["version: 2", "rules:"]
    for rule in rules:
        # A JSON string is a YAML double-quoted scalar.
        lines.append(f"  - id: {json.dumps(rule['id'])}")
        lines.extend(
            f"    {key}: {json.dumps(rule[key])}"
            for key in ("path", "message", "reason")
        )
    return "\n".join(lines) + "\n"
