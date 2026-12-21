#!/usr/bin/env python3
"""Refresh the harness-managed chapters of a consumer's AGENTS.md in place, and stamp the release date.

    refresh-chapters.py <rules-file> <harness-root> [version-date] [--first-contact]

Each chapter of harness/rules-file/managed-chapters.md is found in the target
by its `## ` heading outside code fences and HTML comments and replaced
through the next such heading; every other chapter is the project's, and an
absent heading is reported and left for init or the materialize migration.

--first-contact is given by a caller that meets the project for the first
time. A rules file with no stamp line was then written by the project alone,
so a chapter it holds under a managed heading is its own text: the chapter is
kept directly after the harness chapter, under `## <title> (project)`, and a
second report line names each kept heading. Where that heading is taken, the
chapter is kept under `## <title> (project 2)`, or the next free number. A
stamped file is refreshed as without the option. Source-only, never materialized as runtime; stdlib only.
"""

import os
import re
import sys
import tempfile
from pathlib import Path

USAGE = "usage: refresh-chapters.py <rules-file> <harness-root> [version-date] [--first-contact]"
FIRST_CONTACT = "--first-contact"
# The suffix of the heading a project's own chapter is kept under.
PROJECT_SUFFIX = " (project)"
ARG_COUNTS = (3, 4)
USAGE_EXIT = 2
BYTE_ORDER_MARK = "\ufeff"
FAILURE_EXIT = 1
# The bound keeps a symlink cycle from hanging the refresh.
MAX_SYMLINK_CHAIN = 10

# The harness-reserved stamp-line prefix: the upsert removes any line matching
# it, so a consumer must not author a comment with that prefix.
STAMP_LINE = re.compile(r"^[ \t]*<!--[ \t]*harness:")


class RefreshError(Exception):
    """A source or target defect the refresh reports on stderr and exits on."""


FENCE_MARKS = ("```", "~~~")
COMMENT_OPEN, COMMENT_CLOSE = "<!--", "-->"


def _block_state(line: str, block: str | None) -> str | None:
    """Return the mark of the block a line leaves open: a code fence, a comment, or None."""
    stripped = line.lstrip(" \t")
    if block == COMMENT_OPEN:
        return None if COMMENT_CLOSE in line else block
    if block is not None:
        # A block closes only on its own mark, at least as long as the opening
        # run, so a ~~~ line or a shorter ``` line inside it stays content.
        return None if stripped.startswith(block) else block
    if stripped.startswith(FENCE_MARKS):
        return stripped[: len(stripped) - len(stripped.lstrip(stripped[0]))]
    # A comment that opens a line and closes on a later one hides the lines
    # between; the stamp line opens and closes on one line.
    if stripped.startswith(COMMENT_OPEN) and COMMENT_CLOSE not in stripped:
        return COMMENT_OPEN
    return None


def _marked(lines: list[str]) -> tuple[list[tuple[str, bool]], str | None]:
    """Return each line with whether it is a `## ` heading, and the block the last line leaves open."""
    marked: list[tuple[str, bool]] = []
    block: str | None = None
    for line in lines:
        was_open = block is not None
        block = _block_state(line, block)
        heading = not was_open and block is None and line.startswith("## ")
        marked.append((line, heading))
    return marked, block


def _refuse_hidden_chapters(lines: list[str], titles: list[str]) -> None:
    """Stop where a block that never closes holds the line of a managed heading."""
    marked, left_open = _marked(lines)
    if left_open is None:
        return
    headings = {line for line, heading in marked if heading}
    hidden = [title for title in titles if title in lines and title not in headings]
    if hidden:
        kind = "comment" if left_open == COMMENT_OPEN else "code block"
        raise RefreshError(
            f"a {kind} that never closes holds the line '{hidden[0]}', so the "
            "chapter cannot be told from the block's text and nothing was "
            f"written. Close the {kind} in AGENTS.md, then run the refresh again"
        )


def chapter_titles(lines: list[str]) -> list[str]:
    """Return each `## ` heading outside a code fence and a comment, in order."""
    return [line for line, heading in _marked(lines)[0] if heading]


def heading_present(lines: list[str], title: str) -> bool:
    """Report whether the title is present as a heading outside a code fence."""
    return title in chapter_titles(lines)


def extract_chapter(lines: list[str], title: str) -> list[str]:
    """Return the chapter from its heading through the line before the next heading, trailing blanks trimmed."""
    out: list[str] = []
    started = False
    for line, heading in _marked(lines)[0]:
        if heading and started:
            break
        if heading and line == title:
            started = True
        if started:
            out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return out


def replace_chapter(lines: list[str], chapter: list[str], title: str) -> list[str]:
    """Return the lines with the heading-bounded chapter replaced; a fenced or commented heading bounds nothing."""
    out: list[str] = []
    skip, done = False, False
    marked, left_open = _marked(lines)
    for line, heading in marked:
        if heading and not done and line == title:
            out.extend(chapter)
            skip = True
            done = True
            continue
        if heading and skip:
            skip = False
            out.append("")
        if not skip:
            out.append(line)
    # A block left open runs to the end of the file, so the replacement would
    # drop every chapter below it.
    if skip and left_open is not None:
        kind = "comment" if left_open == COMMENT_OPEN else "code block"
        raise RefreshError(
            f"the chapter '{title}' holds a {kind} that never closes, so "
            "its end cannot be told from the chapters below it and nothing "
            f"was written. Close the {kind} in AGENTS.md, then run the "
            "refresh again"
        )
    return out


def _is_project_text(theirs: list[str], ours: list[str]) -> bool:
    # A heading with nothing below it is the skeleton's slot, and a body equal
    # to the source is the harness text already.
    body = [line.rstrip() for line in theirs[1:] if line.strip()]
    return bool(body) and body != [line.rstrip() for line in ours[1:] if line.strip()]


def with_project_chapter(
    lines: list[str], ours: list[str], title: str
) -> tuple[list[str], str | None]:
    """Return the harness chapter, followed by the project's own when it is kept, and the kept heading."""
    theirs = extract_chapter(lines, title)
    if not _is_project_text(theirs, ours):
        return ours, None
    kept_title = _free_project_title(lines, title)
    return [*ours, "", kept_title, *theirs[1:]], kept_title


def _free_project_title(lines: list[str], title: str) -> str:
    # A heading the file already holds is another chapter's: the text is kept
    # under the next free number, so a kept chapter is never written over.
    taken = set(chapter_titles(lines))
    kept_title = f"{title}{PROJECT_SUFFIX}"
    number = 1
    while kept_title in taken:
        number += 1
        kept_title = f"{title}{PROJECT_SUFFIX[:-1]} {number})"
    return kept_title


def stamp_date(lines: list[str], version_date: str) -> list[str]:
    """Return the lines with the release date stamped as the first line, replacing any prior stamp."""
    # The stamp lands in the context of every session, since AGENTS.md is the
    # one file injected into all of them; the release date stays stable across
    # re-materialize where a wall-clock stamp would not.
    kept = [line for line in lines if not STAMP_LINE.match(line)]
    return [f"<!-- harness: {version_date} -->", *kept]


def resolve_symlink(path: Path) -> Path:
    """Return the backing file of a possibly chained symlink, so the rename updates the real file."""
    orig = path
    for _ in range(MAX_SYMLINK_CHAIN + 1):
        if not path.is_symlink():
            return path
        link = path.readlink()
        path = link if link.is_absolute() else path.parent / link
    raise SystemExit(
        f"refresh-chapters: symlink chain at {orig} exceeds {MAX_SYMLINK_CHAIN} links — cycle?"
    )


def _printable(path: Path) -> str:
    # A link's text is the project's, and it reaches the operator's terminal.
    return "".join(ch if ch.isprintable() else "?" for ch in str(path))


def atomic_write(path: Path, text: str) -> None:
    """Write through a temp file in the target's directory and an atomic same-filesystem rename."""
    fd, tmp = tempfile.mkstemp(prefix=".rules-file.", dir=str(path.parent))
    try:
        # newline="": the text carries the target's own line ending.
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        # The temp file is created private; the rules file keeps its own mode.
        Path(tmp).chmod(path.stat().st_mode & 0o777)
        Path(tmp).replace(path)
    except BaseException:
        Path(tmp).unlink()
        raise


def _managed_titles(src: Path, src_lines: list[str]) -> list[str]:
    # A duplicate would replace the same target chapter twice, so the source
    # is validated before any write.
    titles = chapter_titles(src_lines)
    if not titles:
        raise RefreshError(f"{src} has no '## ' chapters")
    seen: set[str] = set()
    for title in titles:
        if title in seen:
            raise RefreshError(f"{src} has a duplicate '{title}' chapter")
        seen.add(title)
    return titles


def _release_date(root: Path, version_date: str) -> str:
    # An explicit argument wins; otherwise VERSION-DATE at the harness or
    # plugin root, the directory that holds rules-file/.
    stamp_file = root / "VERSION-DATE"
    if not version_date and stamp_file.is_file():
        return "".join(stamp_file.read_text(encoding="utf-8").split())
    return version_date


def _backing_file(rules_file: Path) -> Path:
    # The chain is followed so the rename updates the real file, but only
    # inside the project: a link that leaves it names a file of someone else.
    project = rules_file.parent.resolve()
    backing = resolve_symlink(rules_file)
    if not backing.resolve().is_relative_to(project):
        raise RefreshError(
            "AGENTS.md resolves outside the project through a symlink — "
            "replace the symlink with a real file"
        )
    return backing


class _Tally:
    """What one pass over the managed chapters did: the count replaced, the headings absent and kept."""

    def __init__(self) -> None:
        self.refreshed = 0
        self.absent: list[str] = []
        self.kept: list[str] = []


def _replace_managed(
    lines: list[str], src_lines: list[str], titles: list[str], *, keeping: bool
) -> tuple[list[str], _Tally]:
    tally = _Tally()
    for title in titles:
        if not heading_present(lines, title):
            tally.absent.append(title)
            continue
        chapter = extract_chapter(src_lines, title)
        if keeping:
            chapter, kept_title = with_project_chapter(lines, chapter, title)
            if kept_title:
                tally.kept.append(kept_title)
        lines = replace_chapter(lines, chapter, title)
        tally.refreshed += 1
    return lines, tally


def _refresh(
    rules_file: Path, root: Path, version_date: str, *, first_contact: bool
) -> int:
    src = root / "rules-file" / "managed-chapters.md"
    if not rules_file.is_file():
        raise RefreshError(f"no AGENTS.md at {rules_file}")
    if not src.is_file():
        raise RefreshError(f"missing chapter source {src}")
    src_lines = src.read_text(encoding="utf-8").splitlines()
    if not src_lines or not src_lines[0].startswith("## "):
        raise RefreshError(f"{src} must start with a '## ' heading")
    rules_file = _backing_file(rules_file)
    # read_bytes, not read_text: newline translation would hide the CRLF.
    # A CRLF target is refreshed line by line and written back with its own
    # line ending, so a rules file from a Windows checkout gets the chapters.
    raw = rules_file.read_bytes().decode("utf-8")
    # A byte-order mark stays the file's first character, above the stamp.
    mark = BYTE_ORDER_MARK if raw.startswith(BYTE_ORDER_MARK) else ""
    raw = raw[len(mark) :]
    # CRLF only when every line ends that way; a mixed file is split on LF
    # and each remaining carriage return stays in its line, byte for byte.
    crlf = raw.count("\r\n")
    newline = "\r\n" if crlf and crlf == raw.count("\n") else "\n"
    titles = _managed_titles(src, src_lines)
    # split, not splitlines: only the file's own line ending breaks a line.
    body = raw.removesuffix(newline)
    lines = body.split(newline) if raw else []
    # A stamp line says the harness wrote the managed chapters before.
    keeping = first_contact and not any(STAMP_LINE.match(line) for line in lines)
    _refuse_hidden_chapters(lines, titles)
    lines, tally = _replace_managed(lines, src_lines, titles, keeping=keeping)
    refreshed, absent = tally.refreshed, tally.absent
    version_date = _release_date(root, version_date)
    stamp_note = ", date not stamped (no VERSION-DATE)"
    if version_date:
        lines = stamp_date(lines, version_date)
        stamp_note = f", date {version_date} stamped"
    # Nothing replaced and nothing to stamp leaves the target's bytes alone.
    if refreshed or version_date:
        atomic_write(rules_file, mark + newline.join(lines) + newline)
    if absent:
        print(
            f"{refreshed} refreshed, {len(absent)} absent: {' '.join(absent)}{stamp_note}"
        )
    else:
        print(f"{refreshed} refreshed{stamp_note}")
    if tally.kept:
        print(f"kept: {'; '.join(tally.kept)}")
    return 0


def apply(
    rules_file: str | Path,
    root: str | Path,
    version_date: str = "",
    *,
    first_contact: bool = False,
) -> int:
    """Refresh every managed chapter, stamp the date, print the report, and return the exit code."""
    try:
        return _refresh(
            Path(rules_file), Path(root), version_date, first_contact=first_contact
        )
    except RefreshError as exc:
        print(f"refresh: {exc}", file=sys.stderr)
        return FAILURE_EXIT


def main(argv: list[str]) -> int:
    """Refresh from the command line and return the exit code."""
    first_contact = FIRST_CONTACT in argv[1:]
    argv = [arg for arg in argv if arg != FIRST_CONTACT]
    if len(argv) not in ARG_COUNTS:
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    return apply(*argv[1:], first_contact=first_contact)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
