"""Compare what a run changed with what its triage named, and find a task's known defects in it."""

import fnmatch
import functools
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from records import bench_paths
from records.json_values import json_list


@dataclass(frozen=True)
class DefectProbe:
    """A named defect a task declares: a pattern over the added lines of its diff, optionally guarded."""

    # The probe is deterministic context over every run on record, never
    # part of the bar.

    id: str
    description: str
    added: re.Pattern[str]
    guard: re.Pattern[str] | None
    # Path prefix the probe reads; "" reads every changed file. A probe over
    # production code names its root so a doc that quotes the pattern never
    # counts.
    files: str = ""


def _probe_from_entry(manifest: Path, entry: object) -> DefectProbe:
    """Parse one `[[defect]]` table, refusing any malformed field by name."""
    if not isinstance(entry, dict):
        raise TypeError(f"{manifest}: [[defect]] entries must be tables")
    probe_id = entry.get("id")
    added = entry.get("added")
    guard = entry.get("guard")
    files = entry.get("files", "")
    if not isinstance(files, str):
        raise TypeError(
            f"{manifest}: [[defect]] {probe_id}: files must be a path prefix"
        )
    if not isinstance(probe_id, str) or not probe_id:
        raise ValueError(f"{manifest}: [[defect]] id must be a non-empty string")
    if not isinstance(added, str) or not added:
        raise ValueError(f"{manifest}: [[defect]] {probe_id}: added must be a regex")
    if guard is not None and not isinstance(guard, str):
        raise TypeError(f"{manifest}: [[defect]] {probe_id}: guard must be a regex")
    try:
        return DefectProbe(
            id=probe_id,
            description=str(entry.get("description", "")),
            added=re.compile(added),
            guard=re.compile(guard) if guard else None,
            files=files,
        )
    except re.error as error:
        raise ValueError(
            f"{manifest}: [[defect]] {probe_id}: invalid regex: {error}"
        ) from None


def load_defect_probes(
    tasks_dir: Path | None = None,
) -> dict[str, tuple[DefectProbe, ...]]:
    """Load each task's declared probes from its task.toml, failing loud on a malformed one."""
    # A missing directory is not memoized: one created later must be read.
    resolved = (tasks_dir or bench_paths.TASKS_DIR).resolve()
    if not resolved.is_dir():
        return {}
    return _read_defect_probes(resolved)


@functools.cache
def _read_defect_probes(tasks_dir: Path) -> dict[str, tuple[DefectProbe, ...]]:
    """Read every task's probes beneath one resolved tasks directory."""
    # A silently dropped probe would read as a clean history.
    probes: dict[str, tuple[DefectProbe, ...]] = {}
    for manifest in sorted(tasks_dir.glob("*/task.toml")):
        raw = tomllib.loads(manifest.read_text(encoding="utf-8"))
        declared = raw.get("defect") or []
        if not isinstance(declared, list):
            raise TypeError(f"{manifest}: [[defect]] must be an array of tables")
        loaded = tuple(_probe_from_entry(manifest, entry) for entry in declared)
        if loaded:
            probes[manifest.parent.name] = loaded
    return probes


def added_lines_by_file(patch: str) -> dict[str, list[str]]:
    """Return the added lines per changed file, keyed by the `+++ b/` header path."""
    # A `+++ ` line is a header only directly after its `--- ` partner,
    # outside any hunk; inside a hunk an added line beginning `++ ` is content.
    files: dict[str, list[str]] = {}
    current: str | None = None
    after_minus = False
    for line in patch.split("\n"):
        if line.startswith("diff "):
            current = None
            after_minus = False
            continue
        if line.startswith("--- ") and current is None:
            after_minus = True
            continue
        if line.startswith("+++ ") and after_minus:
            after_minus = False
            current = _header_path(line[4:])
            if current is not None:
                files.setdefault(current, [])
            continue
        after_minus = False
        if line.startswith("+") and current is not None:
            files[current].append(line[1:])
    return files


def _under(path: str, prefix: str) -> bool:
    """Tell whether path sits under the directory prefix names, an empty prefix matching every path."""
    if not prefix:
        return True
    root = prefix.rstrip("/")
    return path == root or path.startswith(root + "/")


def defect_hits(patch: str, probes: tuple[DefectProbe, ...]) -> dict[str, bool]:
    """Judge each probe against the recorded diff: an added match with no guard added in the same file."""
    # Only added lines count, so a defect the diff removes or leaves
    # untouched is not the change's; the guard is file-scoped.
    by_file = added_lines_by_file(patch)
    hits: dict[str, bool] = {}
    for probe in probes:
        hit = False
        for path, lines in by_file.items():
            if not _under(path, probe.files):
                continue
            present = any(probe.added.search(line) for line in lines)
            guarded = probe.guard is not None and any(
                probe.guard.search(line) for line in lines
            )
            if present and not guarded:
                hit = True
                break
        hits[probe.id] = hit
    return hits


# Scope coverage reads two agent-authored surfaces, the ledger's triage and
# the patch. Each is capped so one committed hostile folder cannot stall
# every later render; an input over its cap renders as unrecorded.
MAX_PATCH_BYTES = 1024 * 1024
MAX_TRIAGE_ENTRIES = 500
MAX_TEST_NAMES = 500
_DOCS_ROOT = "docs"
_TRIAGE_PATH_FIELDS = ("primary_paths", "supporting_paths")
_DESIGN_AUTHOR = "system-design-expert"
_PRD_AUTHORS = frozenset({"product-requirements-expert", "system-design-expert"})
_GLOB_CHARS = frozenset("*?[")
_WORD = re.compile(r"\w+")
# A test file: a path with `test` in a directory or file name, which covers
# src/test/, *_test.go, *Test.java and *Tests.java without a stack layout.
_TEST_PATH = re.compile(r"test", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ScopeFacts:
    """The triage-versus-delivery comparison over one run's recorded ledger and patch."""

    # Tier B context, deterministic over committed records, never part of
    # the bar. A file outside the triage is one no design-block named; a
    # required test name the patch never carries is one the slice's
    # contract named and the change does not, dropped or renamed.

    files: int
    outside_triage: tuple[str, ...]
    tests_required: int
    tests_delivered: int


def _unquoted(name: str) -> str:
    """Return a header path without the quotes git puts around a name with special bytes."""
    if name != '"' and name.startswith('"') and name.endswith('"'):
        inner = name[1:-1]
        try:
            # git writes a special byte as an octal escape of its UTF-8 form
            return (
                inner.encode("latin-1")
                .decode("unicode_escape")
                .encode("latin-1")
                .decode("utf-8")
            )
        except (UnicodeDecodeError, UnicodeEncodeError):
            return inner
    return name


def _header_path(target: str) -> str | None:
    """Return a `---`/`+++` header's path without its `a/` or `b/` prefix, or None for /dev/null."""
    name = _unquoted(target.strip())
    if name == "/dev/null":
        return None
    return name[2:] if name[:2] in ("a/", "b/") else name


def patch_files(patch: str) -> set[str]:
    """Return every path the patch touches by its header lines: post-image name, pre-image for a deletion."""
    # A pure rename carries no `---`/`+++` pair, only `rename to`; the
    # header forms are read only outside a file's hunks, as the added-line
    # scan reads them, so hunk content never names a phantom file.
    files: set[str] = set()
    minus: str | None = None
    seen_minus = False
    in_hunks = False
    for line in patch.split("\n"):
        if line.startswith("diff "):
            in_hunks = False
            seen_minus = False
            continue
        if in_hunks:
            continue
        if line.startswith("rename to "):
            files.add(_unquoted(line[len("rename to ") :].strip()))
        elif line.startswith("--- "):
            minus = _header_path(line[4:])
            seen_minus = True
            continue
        elif line.startswith("+++ ") and seen_minus:
            path = _header_path(line[4:])
            if path is None:
                path = minus
            if path is not None:
                files.add(path)
            in_hunks = True
        seen_minus = False
    return files


def _triage_entries(records: list[dict[str, object]]) -> tuple[str, ...] | None:
    """Collect the entries every design expert's design-block names, or None when none was recorded."""
    # Every design-block counts, not the latest: a mid-slice record, a fix
    # round or the carry after a requirements consultation, need not repeat
    # the original paths. A superseded re-triage's paths count too, which
    # can only undercount.
    entries: list[str] = []
    seen = False
    for record in records:
        if (
            record.get("type") != "design-block"
            or record.get("author") != _DESIGN_AUTHOR
        ):
            continue
        seen = True
        for key in _TRIAGE_PATH_FIELDS:
            entries += [p for p in json_list(record.get(key)) if isinstance(p, str)]
        for pattern in json_list(record.get("patterns")):
            ref = pattern.get("ref") if isinstance(pattern, dict) else None
            if isinstance(ref, str):
                entries.append(re.split(r"[:#\s]", ref, maxsplit=1)[0])
    return (
        tuple(dict.fromkeys(e.strip() for e in entries if e.strip())) if seen else None
    )


def _triaged(path: str, entries: tuple[str, ...]) -> bool:
    """Tell whether an entry names the path: as the file, a directory above it, or a glob."""
    return any(
        fnmatch.fnmatchcase(path, entry)
        if _GLOB_CHARS & set(entry)
        else _under(path, entry)
        for entry in entries
    )


def _required_tests(records: list[dict[str, object]]) -> tuple[str, ...]:
    """Unite the latest prd-entry's test names per requirement id, blanks and duplicates dropped."""
    latest: dict[str, list[str]] = {}
    for record in records:
        if (
            record.get("type") != "prd-entry"
            or record.get("author") not in _PRD_AUTHORS
            or not isinstance(record.get("req_id"), str)
        ):
            continue
        latest[str(record.get("req_id"))] = [
            n.strip() for n in json_list(record.get("test_names")) if isinstance(n, str)
        ]
    return tuple(dict.fromkeys(n for names in latest.values() for n in names if n))


def _delivered(names: tuple[str, ...], by_file: dict[str, list[str]]) -> int:
    """Count the names an added line of a test file carries whole."""
    # Word tokens are collected once, so an identifier name costs one set
    # lookup; a name with other characters scans the joined text once.
    added = [
        line
        for path, lines in by_file.items()
        if _TEST_PATH.search(path) and not _under(path, _DOCS_ROOT)
        for line in lines
    ]
    tokens = {token for line in added for token in _WORD.findall(line)}
    text = "\n".join(added)
    return sum(
        1
        for name in names
        if (
            name in tokens
            if _WORD.fullmatch(name)
            else re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text) is not None
        )
    )


def scope_facts(records: list[dict[str, object]], patch: str) -> ScopeFacts | None:
    """Compare the recorded patch with the ledger's triage, or None when either input is unusable."""
    entries = _triage_entries(records)
    names = _required_tests(records)
    if (
        entries is None
        or len(patch) > MAX_PATCH_BYTES
        or len(entries) > MAX_TRIAGE_ENTRIES
        or len(names) > MAX_TEST_NAMES
    ):
        return None
    # docs/ is the experts' surface, written on the slice's behalf; every
    # other file counts toward the implementer's scope.
    by_file = added_lines_by_file(patch)
    files = sorted(p for p in patch_files(patch) if not _under(p, _DOCS_ROOT))
    return ScopeFacts(
        files=len(files),
        outside_triage=tuple(p for p in files if not _triaged(p, entries)),
        tests_required=len(names),
        tests_delivered=_delivered(names, by_file),
    )
