#!/usr/bin/env python3
"""Fold a consumer's legacy CLAUDE.md into AGENTS.md, the rules file every tool reads.

    migrate-rules-file.py <target-dir> [--plan]

Claude Code reads CLAUDE.md, .claude/CLAUDE.md, or CLAUDE.local.md in place of
AGENTS.md whenever one exists, so an upgrade leaves exactly one authored rules
file. One legacy file with no AGENTS.md beside it is renamed in one atomic
step. A symlink between the two names is removed. A root CLAUDE.md that
imports AGENTS.md is kept. Two authored files, a symlink that leaves the
project, and an unwritable directory are refused with nothing written.
--plan prints the same lines and writes nothing. It runs from a clone of the
reference or from a plugin, which bundles it for setup.sh and init.py, and is
never copied into a project; stdlib only.
"""

import os
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

USAGE = "usage: migrate-rules-file.py <target-dir> [--plan]"
ARG_COUNTS = (2, 3)
USAGE_EXIT = 2
FAILURE_EXIT = 1

RULES_FILE = "AGENTS.md"
LEGACY_RULES_FILES = ("CLAUDE.md", ".claude/CLAUDE.md")
LOCAL_RULES_FILE = "CLAUDE.local.md"
ROOT_LEGACY = LEGACY_RULES_FILES[0]
# A line that makes Claude Code load the rules file through a root-level
# CLAUDE.md. An import resolves beside the importing file, so the same line
# under .claude/ or in a parent directory imports another file.
RULES_FILE_IMPORTS = ("@AGENTS.md", "@./AGENTS.md")
# A project file is untrusted input, and a stub's import line sits at its top.
OLD_NAME_READ_LIMIT = 1 << 20
OLD_NAME_SHOWN = 6
OLD_NAME_BRIEFS = 200
LAYOUT_READ_LIMIT = 1 << 20
SHOWN_LIMIT = 200
RULES_FILE_READ_LIMIT = 65536


class MigrationError(Exception):
    """A target whose rules files cannot be folded without a human decision.

    The cause and the action are kept apart: the caller's line states the
    cause, then what was left undone, then the action as its own sentence.
    """

    def __init__(self, cause: str, action: str) -> None:
        """Keep the cause, without a closing period, and the action sentence."""
        super().__init__(f"{cause}. {action}")
        self.cause = cause
        self.action = action


@dataclass(frozen=True, slots=True)
class Migration:
    """What the upgrade does to a target's rules files: the links it drops, the one rename, and the notes."""

    drops: tuple[Path, ...] = ()
    rename: Path | None = None
    notes: tuple[str, ...] = ()


def rules_file_lines(path: Path) -> list[str] | None:
    """Return the non-blank lines of a rules file outside code fences, or None when it cannot be read."""
    try:
        if not path.is_file():
            return None
        with path.open("rb") as handle:
            raw = handle.read(RULES_FILE_READ_LIMIT)
    except OSError:
        return None
    lines: list[str] = []
    fenced = False
    for line in raw.decode("utf-8-sig", errors="replace").splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
        elif stripped and not fenced:
            lines.append(stripped)
    return lines


def imports_rules_file(path: Path) -> bool:
    """Report whether a root-level CLAUDE.md variant carries an import line for AGENTS.md."""
    lines = rules_file_lines(path)
    return lines is not None and any(line in RULES_FILE_IMPORTS for line in lines)


def is_import_stub(path: Path) -> bool:
    """Report whether the file holds an import of AGENTS.md and nothing else."""
    lines = rules_file_lines(path)
    return bool(lines) and all(line in RULES_FILE_IMPORTS for line in lines or [])


def _same_file(link: Path, other: Path) -> bool:
    # RuntimeError is the symlink-loop signal before Python 3.13.
    try:
        return link.resolve() == other.resolve()
    except (OSError, RuntimeError):
        return False


def _require_inside(target: Path, directory: Path, name: str) -> None:
    # A symlinked .claude would move the rename and the unlink outside the
    # project the operator named.
    try:
        inside = directory.resolve().is_relative_to(target.resolve())
    except (OSError, RuntimeError):
        inside = False
    if not inside:
        raise MigrationError(
            f"{name} is behind a symlink that leads out of the project",
            "Replace the symlinked directory with a real one, then run the "
            "upgrade again.",
        )


def _require_writable(directories: set[Path]) -> None:
    for directory in sorted(directories):
        if not os.access(directory, os.W_OK | os.X_OK):
            raise MigrationError(
                f"{directory} is not writable",
                "Make the directory writable, then run the upgrade again.",
            )


def _classify(target: Path, name: str, authored: list[Path]) -> str:
    """Return what the migration does with one legacy name: nothing, keep, drop, or rename."""
    legacy = target / name
    rules = target / RULES_FILE
    if not (legacy.is_symlink() or legacy.exists()):
        return "absent"
    _require_inside(target, legacy.parent, name)
    if legacy.is_symlink():
        if not legacy.exists():
            raise MigrationError(
                f"{name} is a symlink that leads to no file",
                "Delete it, then run the upgrade again.",
            )
        onto_rules = rules.is_file() and not rules.is_symlink()
        if (onto_rules and _same_file(legacy, rules)) or any(
            _same_file(legacy, other) for other in authored
        ):
            return "drop"
        raise MigrationError(
            f"{name} is a symlink that leads neither to {RULES_FILE} nor to "
            "the legacy rules file",
            "Replace it with a regular file, or delete it, then run the upgrade again.",
        )
    if not legacy.is_file():
        raise MigrationError(
            f"{name} is not a regular file",
            "Replace it with a regular file, or delete it, then run the upgrade again.",
        )
    if name == ROOT_LEGACY and imports_rules_file(legacy):
        return "keep"
    if is_import_stub(legacy):
        raise MigrationError(
            f"{name} holds only an import of {RULES_FILE}, which resolves "
            "beside it and loads nothing",
            "Delete it, then run the upgrade again.",
        )
    if imports_rules_file(legacy):
        # Renamed as it stands, it would be a rules file that imports itself.
        raise MigrationError(
            f"{name} holds an import of {RULES_FILE} and would import itself "
            "after the rename",
            "Remove the import line, then run the upgrade again.",
        )
    return "rename"


def _import_note(target: Path, *, rules_file_exists: bool) -> list[str]:
    stub = target / ROOT_LEGACY
    if rules_file_exists and is_import_stub(stub):
        return []
    if rules_file_exists:
        return [
            f"{ROOT_LEGACY} imports {RULES_FILE} and holds more content, so "
            f"Copilot CLI reads both files. Move that content into {RULES_FILE}."
        ]
    if is_import_stub(stub):
        return [
            f"{ROOT_LEGACY} imports {RULES_FILE}, which does not exist. Restore "
            f"{RULES_FILE}, or delete {ROOT_LEGACY}."
        ]
    return [
        f"{ROOT_LEGACY} imports {RULES_FILE}, which does not exist. Restore "
        f"{RULES_FILE}, or remove the import line and run the upgrade again, "
        "which then renames the file."
    ]


def _local_note(target: Path) -> list[str]:
    # The note holds whatever the migration does: it reads only the local
    # file's own kind, never where a link leads before or after the rename.
    local = target / LOCAL_RULES_FILE
    if local.is_symlink():
        return [
            f"{LOCAL_RULES_FILE} is a symlink, and Claude Code reads it as a "
            "rules file. Delete it."
        ]
    if not local.is_file():
        return []
    return [
        f"{LOCAL_RULES_FILE} exists, and Claude Code reads it as a rules "
        f"file. Move its content into {RULES_FILE} or ~/.claude/CLAUDE.md, "
        "then delete it."
    ]


def _refuse_occupied(target: Path, rename: Path) -> None:
    rules = target / RULES_FILE
    if rules.is_file() and not rules.is_symlink():
        raise MigrationError(
            f"{rename.relative_to(target)} and {RULES_FILE} both carry content, "
            f"and Claude Code reads the first and skips {RULES_FILE} while both exist",
            f"Merge the first into {RULES_FILE} and delete it, then run the "
            "upgrade again.",
        )
    raise MigrationError(
        f"{RULES_FILE} is not a regular file",
        "Replace it with a regular file, or delete it, then run the upgrade again.",
    )


def members_to_rename(project: Path) -> list[tuple[str, str, str]]:
    """Return (key, relative path, legacy file) for each declared workspace member that still carries its rules under a legacy name."""
    # A member is another repository beside the umbrella: nothing here writes
    # to it, so its legacy file is named for the owner to rename. The layout
    # is a project file: only a regular file is read, and only to the bound.
    layout_file = project / "scripts" / "layout.toml"
    try:
        if not layout_file.is_file():
            return []
        with layout_file.open("rb") as handle:
            raw = handle.read(LAYOUT_READ_LIMIT + 1)
        if len(raw) > LAYOUT_READ_LIMIT:
            return []
        layout = tomllib.loads(raw.decode("utf-8"))
    except (OSError, ValueError, RecursionError):
        return []
    workspace = layout.get("workspace")
    members = workspace.get("members") if isinstance(workspace, dict) else None
    if not isinstance(members, dict):
        return []
    found = []
    for key, entry in sorted(members.items()):
        rel = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(rel, str):
            continue
        member = project / rel
        # ValueError is a path the filesystem cannot name, such as one
        # holding a NUL.
        try:
            if member.resolve() == project.resolve():
                continue
            legacy = next(
                (n for n in LEGACY_RULES_FILES if (member / n).is_file()), None
            )
            migrated = (member / RULES_FILE).is_file()
        except (OSError, RuntimeError, ValueError):
            continue
        if legacy is not None and not migrated:
            found.append((str(key), rel, legacy))
    return found


def _shown(text: str) -> str:
    # A key or path from the layout reaches the operator's terminal.
    shown = "".join(ch if ch.isprintable() else "?" for ch in text)
    return shown if len(shown) <= SHOWN_LIMIT else shown[:SHOWN_LIMIT] + "…"


def _member_notes(target: Path) -> list[str]:
    return [
        f"the workspace member {_shown(key)} ({_shown(rel)}) holds its rules "
        f"in {legacy} and has no {RULES_FILE}. Rename the file in that "
        "repository; an upgrade changes the umbrella alone."
        for key, rel, legacy in members_to_rename(target)
    ]


def _lines_naming(path: Path, *, titles_only: bool) -> list[int]:
    # Only a regular file inside the bound is read; a miss costs one note.
    # A fenced line is an example, not the document's own text.
    try:
        if path.is_symlink() or not path.is_file():
            return []
        if path.stat().st_size > OLD_NAME_READ_LIMIT:
            return []
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    found = []
    fenced = False
    for number, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            fenced = not fenced
        elif (
            not fenced
            and ROOT_LEGACY in line
            and (line.startswith("# ") or not titles_only)
        ):
            found.append(number)
    return found


def _old_name_notes(target: Path, rename: Path | None) -> list[str]:
    """Name what still says CLAUDE.md after the rename: the file's own title and the project's briefs."""
    # The managed chapters are refreshed by the upgrade; the title and the
    # briefs are the project's text, so they are named, never rewritten. The
    # title carries no line number: the refresh may add a stamp line above it.
    if rename is None:
        return []
    places = (
        [f"the title of {RULES_FILE}"]
        if _lines_naming(rename, titles_only=True)
        else []
    )
    docs = target / "docs"
    briefs = (
        sorted(docs.glob("*.md")) if docs.is_dir() and not docs.is_symlink() else []
    )
    for brief in briefs[:OLD_NAME_BRIEFS]:
        places += [
            f"docs/{_shown(brief.name)}:{number}"
            for number in _lines_naming(brief, titles_only=False)
        ]
    if not places:
        return []
    shown = ", ".join(places[:OLD_NAME_SHOWN])
    more = (
        f" and {len(places) - OLD_NAME_SHOWN} more"
        if len(places) > OLD_NAME_SHOWN
        else ""
    )
    return [f"the old name is still written in {shown}{more}. Edit each mention."]


def _ancestor_note(target: Path, *, settled: bool) -> list[str]:
    """Name a CLAUDE.md above the project: Claude Code reads it in place of the renamed file."""
    # Before the rename both files loaded; after it the parent file
    # displaces AGENTS.md unless a root stub imports it. A project with a
    # stub, or with no rules file at all, is settled.
    if settled:
        return []
    try:
        parents = target.resolve().parents
    except (OSError, RuntimeError):
        return []
    user_level = Path.home() / ".claude" / ROOT_LEGACY
    for parent in parents:
        candidate = parent / ROOT_LEGACY
        try:
            found = candidate.is_file() and candidate != user_level
        except OSError:
            found = False
        if found:
            return [
                f"{_shown(str(candidate))} is in a folder above the project, "
                "and a Claude Code session started in the project reads it in "
                f"place of {RULES_FILE}. Add a {ROOT_LEGACY} in the project's "
                f"top folder holding the one line {RULES_FILE_IMPORTS[0]}, or "
                "move that file out of the folders above."
            ]
    return []


def plan(target: Path) -> Migration:
    """Decide how the target's legacy rules files fold into AGENTS.md, writing nothing."""
    rules = target / RULES_FILE
    drops: list[Path] = []
    authored: list[Path] = []
    keeps_import = False
    # Regular files first: a symlink is judged against the authored files,
    # whichever of the two names carries the link.
    for name in sorted(LEGACY_RULES_FILES, key=lambda n: (target / n).is_symlink()):
        verdict = _classify(target, name, authored)
        if verdict == "drop":
            drops.append(target / name)
        elif verdict == "rename":
            authored.append(target / name)
        elif verdict == "keep":
            keeps_import = True
    if len(authored) > 1:
        raise MigrationError(
            " and ".join(LEGACY_RULES_FILES) + " both carry content",
            "Merge them into one, then run the upgrade again.",
        )
    rename = authored[0] if authored else None
    if rename is not None:
        if rules.is_symlink() and _same_file(rules, rename):
            drops.append(rules)
        elif rules.is_symlink() or rules.exists():
            _refuse_occupied(target, rename)
    notes = (
        _import_note(target, rules_file_exists=rules.is_file() or rename is not None)
        if keeps_import
        else []
    )
    notes += _local_note(target)
    notes += _member_notes(target)
    notes += _old_name_notes(target, rename)
    notes += _ancestor_note(
        target, settled=keeps_import or not (rules.is_file() or rename is not None)
    )
    touched = {path.parent for path in drops}
    if rename is not None:
        touched |= {rename.parent, target}
    _require_writable(touched)
    return Migration(tuple(drops), rename, tuple(notes))


def report_lines(target: Path, migration: Migration) -> list[str]:
    """Render one line per change, followed by the notes."""
    lines = [
        f"{link.relative_to(target)} symlink (removed)" for link in migration.drops
    ]
    if migration.rename is not None:
        moved = migration.rename.relative_to(target).as_posix()
        detail = (
            "renamed; content unchanged"
            if moved == ROOT_LEGACY
            else "moved to the project root; a relative import inside it now "
            "resolves from there"
        )
        lines.append(f"{moved} → {RULES_FILE} ({detail})")
    return [*lines, *migration.notes]


def migrate(target: Path, migration: Migration) -> None:
    """Drop the links, then rename the legacy file to AGENTS.md in one step."""
    rules = target / RULES_FILE
    # Re-checked at the write, before the first unlink: the plan may be older
    # than an install, a rename replaces its destination, and a path may have
    # moved behind a symlink since.
    moved = [*migration.drops, *([migration.rename] if migration.rename else [])]
    for path in moved:
        _require_inside(target, path.parent, path.relative_to(target).as_posix())
    occupied = rules.is_symlink() or rules.exists()
    if migration.rename is not None and occupied and rules not in migration.drops:
        raise MigrationError(
            f"{RULES_FILE} appeared during the migration", "Run the upgrade again."
        )
    if not all(link.is_symlink() for link in migration.drops):
        raise MigrationError(
            "a symlink to be removed changed during the upgrade",
            "Run the upgrade again.",
        )
    for link in migration.drops:
        link.unlink()
    if migration.rename is not None:
        migration.rename.rename(rules)


def apply(target_arg: str, *, plan_only: bool) -> int:
    """Plan the migration, apply it unless planning, print its lines, and return the exit code."""
    target = Path(target_arg)
    if not target.is_dir():
        print(
            f"migrate-rules-file: the folder {_shown(target_arg)} does not "
            "exist, so nothing was renamed. Run it again with the project's "
            "folder.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    try:
        migration = plan(target)
        lines = report_lines(target, migration)
        if not plan_only:
            migrate(target, migration)
    except MigrationError as exc:
        print(
            f"migrate-rules-file: {exc.cause}, so nothing was renamed. {exc.action}",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    except OSError as exc:
        print(
            f"migrate-rules-file: the migration stopped on an error ({exc}), "
            "and a symlink it planned to remove may be gone. Run the upgrade "
            "again.",
            file=sys.stderr,
        )
        return FAILURE_EXIT
    for line in lines:
        print(line)
    return 0


def main(argv: list[str]) -> int:
    """Migrate from the command line and return the exit code."""
    positional = [a for a in argv[1:] if a != "--plan"]
    if (
        len(argv) not in ARG_COUNTS
        or len(positional) != 1
        or positional[0].startswith("-")
    ):
        print(USAGE, file=sys.stderr)
        return USAGE_EXIT
    return apply(positional[0], plan_only="--plan" in argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
