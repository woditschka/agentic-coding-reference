#!/usr/bin/env python3
"""Keep the changelog's release headings: check them, and stamp the unreleased notes at a cut.

    harness/changelog.py release <version> <date>
    harness/changelog.py pending

CHANGELOG.md opens with `## [Unreleased]`, then one `## [<version>] - <date>`
section per release, newest first. The release verb turns the unreleased
notes into the section of the version being cut and leaves an empty
`## [Unreleased]` above it; it refuses when no note was written. A noted
section is one flat list closed by one `**To upgrade:**` line; the sections
before 0.5.0 owe the list alone. The pending
verb exits 1 when no note waits, so the release script can stop before its
first write. The battery calls the check. Stdlib only.
"""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import write_guard  # noqa: E402

CHANGELOG = HERE.parent / "CHANGELOG.md"
USAGE = (
    "usage: harness/changelog.py release <version> <date>\n"
    "       harness/changelog.py pending"
)
RELEASE_ARGS = 4
PENDING_ARGS = 2
USAGE_EXIT = 2
FAILURE_EXIT = 1
UNRELEASED = "## [Unreleased]"
UPGRADE_LINE = "**To upgrade:**"
# The first release whose section was written with the release.
FIRST_NOTED_RELEASE = (0, 5, 0)

_SECTION_RE = re.compile(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$")
_ROW_RE = re.compile(r"^\| v(\d+\.\d+\.\d+) \| (\d{4}-\d{2}-\d{2}) \|$")
_VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class ChangelogError(Exception):
    """A changelog the release verb cannot stamp."""


def _key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def releases(text: str) -> list[tuple[str, str]]:
    """Return every release the changelog names with its date, in file order: sections, then table rows."""
    found = []
    for line in text.splitlines():
        match = _SECTION_RE.match(line) or _ROW_RE.match(line)
        if match is not None:
            found.append((match.group(1), match.group(2)))
    return found


def unreleased_notes(text: str) -> str | None:
    """Return the text under the unreleased heading up to the next section, comments left out, or None without the heading."""
    lines = text.splitlines()
    if UNRELEASED not in lines:
        return None
    start = lines.index(UNRELEASED) + 1
    end = next(
        (i for i in range(start, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    noted = [line for line in lines[start:end] if not line.startswith("<!--")]
    return "\n".join(noted).strip()


def problems(text: str, version: str, date: str) -> list[str]:
    """List what keeps the changelog from describing the stamped release."""
    found = []
    if unreleased_notes(text) is None:
        found.append(f"no '{UNRELEASED}' heading")
    named = releases(text)
    if not named or named[0] != (version, date):
        found.append(
            f"the newest release section is not '## [{version}] - {date}' — "
            "release-version.sh stamps it at each cut"
        )
    versions = [_key(v) for v, _ in named]
    if versions != sorted(set(versions), reverse=True):
        found.append("releases are not listed newest first, each once")
    dates = [d for _, d in named]
    if dates != sorted(dates, reverse=True):
        found.append("release dates do not descend with the releases")
    found.extend(_style_problems(text))
    found.extend(
        f"malformed release heading {heading!r}"
        for heading in text.splitlines()
        if heading.startswith("## ")
        and heading != UNRELEASED
        and _SECTION_RE.match(heading) is None
    )
    return found


def _release_sections(text: str) -> list[tuple[str, list[str]]]:
    """Return each noted section, the unreleased one included, as its heading and its non-blank lines."""
    sections: list[tuple[str, list[str]]] = []
    noted = False
    for line in text.splitlines():
        if line.startswith("## "):
            noted = line == UNRELEASED or _SECTION_RE.match(line) is not None
            if noted:
                sections.append((line, []))
        elif noted and line.strip() and not line.startswith("<!--"):
            sections[-1][1].append(line)
    return sections


def _owes_upgrade_line(heading: str) -> bool:
    # The sections before the first noted release were written from the
    # commit history, and no release upgrades an install that old.
    match = _SECTION_RE.match(heading)
    return match is None or _key(match.group(1)) >= FIRST_NOTED_RELEASE


def _style_problems(text: str) -> list[str]:
    """List where a release section leaves the house form: a flat list, then one upgrade line."""
    found = []
    for heading, lines in _release_sections(text):
        if not lines:
            if heading != UNRELEASED and _owes_upgrade_line(heading):
                found.append(f"{heading}: no note — a release says what changed")
            continue
        if any(line.startswith("#") for line in lines):
            found.append(f"{heading}: a sub-heading — a release is one flat list")
        items = lines
        if _owes_upgrade_line(heading):
            items = lines[:-1]
            if not lines[-1].startswith(UPGRADE_LINE):
                found.append(f"{heading}: does not close with a '{UPGRADE_LINE}' line")
        if any(not line.startswith(("- ", "  ")) for line in items):
            found.append(f"{heading}: a line of the list is no list item")
    return found


def stamp(text: str, version: str, date: str) -> str:
    """Return the text with the unreleased notes moved under the heading of the version being cut."""
    if not _VERSION_RE.fullmatch(version) or not _DATE_RE.fullmatch(date):
        raise ChangelogError(f"{version!r} {date!r} is no <version> <YYYY-MM-DD>")
    notes = unreleased_notes(text)
    if notes is None:
        raise ChangelogError(f"CHANGELOG.md has no '{UNRELEASED}' heading")
    if not notes:
        raise ChangelogError(
            f"CHANGELOG.md has no notes under '{UNRELEASED}' — write what "
            f"{version} means for a project before the cut"
        )
    return text.replace(
        f"{UNRELEASED}\n", f"{UNRELEASED}\n\n## [{version}] - {date}\n", 1
    )


def main(argv: list[str]) -> int:
    """Run the release or the pending verb from the command line and return the exit code."""
    if len(argv) == PENDING_ARGS and argv[1] == "pending":
        if unreleased_notes(CHANGELOG.read_text(encoding="utf-8")):
            return 0
        print(
            f"changelog: no notes under '{UNRELEASED}' in CHANGELOG.md — write "
            "what the release means for a project before the cut",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    if len(argv) != RELEASE_ARGS or argv[1] != "release":
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    try:
        stamped = stamp(CHANGELOG.read_text(encoding="utf-8"), argv[2], argv[3])
    except (OSError, ChangelogError) as exc:
        print(f"changelog: {exc}", file=sys.stderr)
        return FAILURE_EXIT
    with write_guard.write_scope(CHANGELOG.parent):
        write_guard.write_text(CHANGELOG, stamped, encoding="utf-8")
    print(f"changelog: notes stamped as {argv[2]} ({argv[3]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
