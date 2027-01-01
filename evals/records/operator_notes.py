"""Read the operator's dated notes and check them against the runs on record."""

import datetime
import re
import tomllib
from dataclasses import dataclass

from pages.page_text import scrub

from records import bench_paths
from records.run_records import TOOL_CLAUDE, TOOL_TITLES, Run

_NOTE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
_NOTE_KEYS = frozenset({"date", "text", "task", "version", "model"})
_TOOL_NOTE_KEYS = frozenset({"date", "version", "tool", "task", "author", "text"})
NOTE_TABLE = "note"
TOOL_NOTE_TABLE = "tool_note"
_NOTES_TABLES = frozenset({NOTE_TABLE, TOOL_NOTE_TABLE})


class NotesError(ValueError):
    """A defect in the hand-authored notes file, phrased for the operator."""


@dataclass(frozen=True)
class Note:
    """One dated operator note, optionally scoped to a task, a cell, or a pin."""

    # task places the note under that task's table; version narrows it to a
    # cell; model narrows its explaining power to one pin's rows. Figures
    # never come from notes.

    date: str
    text: str
    task: str | None = None
    version: str | None = None
    model: str | None = None


@dataclass(frozen=True, slots=True)
class ToolNote:
    """One dated hand-written entry of the tools page, about one tool in one version."""

    # Without a task the text is the tool's overview text in the version's
    # section; with one it is a note under that task's table. Figures never
    # come from notes.

    date: str
    version: str
    tool: str
    author: str
    text: str
    task: str | None = None


def _note_date(value: object, where: str) -> str:
    """Return the note's date as YYYY-MM-DD, refusing a datetime or an impossible day."""
    if type(value) is datetime.date:
        return value.isoformat()
    if isinstance(value, str) and _NOTE_DATE.match(value):
        try:
            datetime.date.fromisoformat(value)
        except ValueError:
            raise NotesError(f"{where} needs a real calendar date") from None
        return value
    raise NotesError(f"{where} needs a calendar date (YYYY-MM-DD)")


def _notes_entries(table: str) -> list[object]:
    """Return one array of tables of the notes file, refusing a key the file does not define."""
    if not bench_paths.NOTES.is_file():
        return []
    try:
        data = tomllib.loads(bench_paths.NOTES.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise NotesError(f"{bench_paths.NOTES.name}: {error}") from error
    unknown = sorted(set(data) - _NOTES_TABLES)
    if unknown:
        raise NotesError(f"{bench_paths.NOTES.name}: unknown top-level keys {unknown}")
    entries = data.get(table, [])
    if not isinstance(entries, list):
        raise NotesError(
            f"{bench_paths.NOTES.name}: `{table}` must be an array of tables"
        )
    return entries


def load_notes() -> tuple[Note, ...]:
    """Load the operator notes, refusing a malformed entry rather than misplacing prose."""
    return tuple(
        _note_from_entry(entry, f"{bench_paths.NOTES.name}: note {index}")
        for index, entry in enumerate(_notes_entries(NOTE_TABLE), start=1)
    )


def load_tool_notes() -> tuple[ToolNote, ...]:
    """Load the hand-written entries of the tools page, refusing a malformed one."""
    return tuple(
        _tool_note_from_entry(entry, f"{bench_paths.NOTES.name}: tool_note {index}")
        for index, entry in enumerate(_notes_entries(TOOL_NOTE_TABLE), start=1)
    )


def _scope_field(entry: dict[str, object], key: str, where: str) -> str | None:
    """Return one optional string scope of a note, refusing another type."""
    value = entry.get(key)
    if value is not None and not isinstance(value, str):
        raise NotesError(f"{where}: {key} must be a string")
    return value


def _note_from_entry(entry: object, where: str) -> Note:
    """Parse one note table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise NotesError(f"{where} is not a table")
    unknown = sorted(set(entry) - _NOTE_KEYS)
    if unknown:
        raise NotesError(f"{where} has unknown keys {unknown}")
    text = entry.get("text")
    if not isinstance(text, str) or not text.strip():
        raise NotesError(f"{where} needs a non-empty text")
    task = _scope_field(entry, "task", where)
    version = _scope_field(entry, "version", where)
    model = _scope_field(entry, "model", where)
    if version is not None and task is None:
        raise NotesError(f"{where} scopes a version without a task")
    if model is not None and task is None:
        raise NotesError(f"{where} scopes a model without a task")
    return Note(
        date=_note_date(entry.get("date"), where),
        text=text,
        task=task,
        version=version,
        model=model,
    )


def _required_field(entry: dict[str, object], key: str, where: str) -> str:
    """Return one mandatory string field of an entry, refusing its absence or another type."""
    value = entry.get(key)
    if not isinstance(value, str) or not value.strip():
        raise NotesError(f"{where} needs a non-empty {key}")
    return value


def _tool_note_from_entry(entry: object, where: str) -> ToolNote:
    """Parse one tool_note table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise NotesError(f"{where} is not a table")
    unknown = sorted(set(entry) - _TOOL_NOTE_KEYS)
    if unknown:
        raise NotesError(f"{where} has unknown keys {unknown}")
    tool = _required_field(entry, "tool", where)
    if tool not in TOOL_TITLES:
        raise NotesError(
            f"{where} names the unknown tool {tool!r}; the tools are"
            f" {', '.join(TOOL_TITLES)}"
        )
    return ToolNote(
        date=_note_date(entry.get("date"), where),
        version=_required_field(entry, "version", where),
        tool=tool,
        author=_required_field(entry, "author", where),
        text=_required_field(entry, "text", where),
        task=_scope_field(entry, "task", where),
    )


def validate_tool_notes(notes: tuple[ToolNote, ...], runs: list[Run]) -> None:
    """Refuse a tools-page entry the page has no place for."""
    # A version the page leaves out, a tool without a run in it, and a task
    # the tool has not run there each leave the text nowhere to render. A
    # second overview text for one tool and version would replace the first.
    compared = {r.version for r in runs if r.tool != TOOL_CLAUDE}
    on_tool = {(r.version, r.tool) for r in runs}
    cells = {(r.version, r.tool, r.task) for r in runs}
    overviews: set[tuple[str, str]] = set()
    for note in notes:
        about = (
            f"{bench_paths.NOTES.name}: tool_note for {note.tool!r} in {note.version!r}"
        )
        if (note.version, note.tool) not in on_tool:
            raise NotesError(f"{about}: no recorded run of that tool in that version")
        if note.version not in compared:
            raise NotesError(
                f"{about}: the version has no recorded run on another tool than"
                " Claude Code, so the tools page leaves it out"
            )
        if note.task is None:
            if (note.version, note.tool) in overviews:
                raise NotesError(f"{about}: a second entry without a task")
            overviews.add((note.version, note.tool))
        elif (note.version, note.tool, note.task) not in cells:
            raise NotesError(f"{about}: no recorded run of task {note.task!r}")


def validate_notes(notes: tuple[Note, ...], runs: list[Run]) -> None:
    """Refuse a scoped note that names no recorded task, cell, or pin."""
    tasks = {r.task for r in runs}
    cells = {(r.task, r.version) for r in runs}
    pins = {r.model_requested for r in runs}
    for note in notes:
        if note.task is not None and note.task not in tasks:
            raise NotesError(
                f"{bench_paths.NOTES.name}: no recorded task {note.task!r}"
            )
        if note.version is not None and (note.task, note.version) not in cells:
            raise NotesError(
                f"{bench_paths.NOTES.name}: no recorded cell {note.task!r} / {note.version!r}"
            )
        if note.model is not None and note.model not in pins:
            raise NotesError(
                f"{bench_paths.NOTES.name}: no recorded pin {note.model!r}"
            )


def note_text(note: Note | ToolNote) -> str:
    """Render the note as one paragraph, however the TOML author wrapped it."""
    return scrub(" ".join(note.text.split()))
