"""Audit the autofix lane: re-validate the open autofix records and find design-doc edits no record covers.

A leaf over handoff.ledger, handoff.records, handoff.non_goals, and handoff.repository.
"""

import re
from collections.abc import Callable, Sequence
from typing import NamedTuple, TypeAlias

from .ledger import Entry
from .non_goals import NG_ROW_RE, non_goal_delta
from .records import (
    MEMBER_DESIGN_PATH_RE,
    PRODUCT,
    README_PATH_RE,
    ConsultationResponse,
    DesignBlock,
    DesignDocAutofix,
    HandoffRecord,
    PrdAutofix,
    PrdEntry,
)
from .repository import ADR_INDEX, PRD_PATH, Baseline, Repository
from .timestamps import seconds_of

AutofixRecord: TypeAlias = DesignDocAutofix | PrdAutofix

DESIGN_DOC_PATH_RE = re.compile(r"^docs/(?:system-design\.md|adr/[^/]+\.md)$")
AUTOFIX_LINE_CAP = 5
AUTOFIX_CHAR_CAP = 200
AUTOFIX_CATEGORIES = ("writing-standards", "structural")
# A README restates what the design doc records; root may copy the recorded
# fact into it. No other file takes this category.
RESTATEMENT = "restatement"
_REQ_TOKEN_RE = re.compile(r"REQ-[A-Z]+-\d{3}")
_ANCHOR_ID_RE = re.compile(r'<a id="([^"]*)"')
_LINK_TARGET_RE = re.compile(r"\]\(([^)]+)\)")
_SIBLING_FOLDER_RE = re.compile(r"^\.\./([^/]+)/")
_NON_GOAL_ADR = re.compile(r"^docs/adr/[^/]*-non-goal-[^/]*\.md$", re.IGNORECASE)
_ADR_FOLDER = "docs/adr/"
UNCOVERED_MESSAGE = (
    "uncommitted change with no covering design-doc-autofix, design-block, "
    "consultation-response, or scope-overriding prd-entry record since the last commit"
)
UNDECLARED_MEMBER_MESSAGE = (
    "file names a folder scripts/layout.toml declares no member for"
)


class DesignDocAudit(NamedTuple):
    """The dirty design-doc paths no record covers, and the note the clean report prints."""

    uncovered: tuple[str, ...]
    note: str


class AutofixAudit(NamedTuple):
    """The audit's findings, the count of records it validated, and the worktree note when git could be read."""

    failures: tuple[str, ...]
    validated: int
    note: str | None


def audit_log(log: Sequence[Entry], repository: Repository) -> AutofixAudit:
    """Re-validate the open autofix records and detect uncovered design-doc edits, log-wide."""
    audited_lines = audited_autofix_lines(log)
    failures = [
        f"line {entry.no}: {error}"
        for entry in log
        if entry.no in audited_lines and isinstance(entry.record, AutofixRecord)
        for error in static_errors(entry.record, _edited_text(entry.record, repository))
        + member_errors(entry.record, repository)
    ]
    failures.extend(_unlocked_rows(log, audited_lines, repository))
    coverage = uncovered_design_doc_paths(log, repository)
    if coverage is None:
        return AutofixAudit(tuple(failures), len(audited_lines), None)
    failures.extend(f"{path}: {UNCOVERED_MESSAGE}" for path in coverage.uncovered)
    return AutofixAudit(tuple(failures), len(audited_lines), coverage.note)


def _unlocked_rows(
    log: Sequence[Entry], audited_lines: set[int], repository: Repository
) -> list[str]:
    """Name the Non-Goals rows that changed under an open PRD autofix with no scope override on the log."""
    # Scope is closed here whatever the fix's text shows: a fragment the PRD
    # holds twice cannot be placed, and a changed row can.
    if not any(
        isinstance(entry.record, PrdAutofix) and entry.no in audited_lines
        for entry in log
    ):
        return []
    changed = non_goal_delta(repository)
    if changed is None:
        return [
            f"{PRD_PATH}: the Non-Goals rows cannot be compared with the last commit"
        ]
    overridden = {
        override.non_goal_id
        for entry in log
        if isinstance(entry.record, PrdEntry)
        for override in entry.record.scope_overrides or ()
    }
    return [
        f"{PRD_PATH}: Non-Goals row {row} changed beside a prd-autofix with no scope "
        "override — scope stays with product-requirements-expert"
        for row in changed
        if row not in overridden
    ]


def _edited_text(record: AutofixRecord, repository: Repository) -> str | None:
    """Return the working text of the file the record edited; None where the repository reads no such file."""
    if isinstance(record, PrdAutofix) and record.file == PRD_PATH:
        return repository.worktree_prd_text()
    if isinstance(record.file, str) and _design_lane_path(record.file):
        return repository.worktree_text(record.file)
    return None


def static_errors(record: AutofixRecord, file_text: str | None = None) -> list[str]:
    """Validate one autofix record against the allowlist; the audit is where a record is checked, the append takes any."""
    return (
        bound_errors(record) + size_errors(record) + content_errors(record, file_text)
    )


def member_errors(record: AutofixRecord, repository: Repository) -> list[str]:
    """Check that a file beside the project lies in a declared member; an unreadable layout fails it."""
    file = record.file if isinstance(record.file, str) else ""
    sibling = _SIBLING_FOLDER_RE.match(file)
    if sibling is None:
        return []
    declared = repository.member_folders()
    if declared is not None and sibling.group(1) in declared:
        return []
    return [UNDECLARED_MEMBER_MESSAGE]


def bound_errors(record: AutofixRecord) -> list[str]:
    """Check an autofix record's path, category, and size against the allowlist bounds."""
    errors: list[str] = []
    file = record.file if isinstance(record.file, str) else ""
    if isinstance(record, PrdAutofix):
        if file != PRD_PATH:
            errors.append("file is not the autofix-eligible PRD path (docs/prd.md)")
    elif not _design_lane_path(file):
        errors.append("file is not an autofix-eligible design-doc path")
    if record.category == RESTATEMENT:
        if isinstance(record, PrdAutofix) or not README_PATH_RE.fullmatch(file):
            errors.append("category restatement is eligible on a README alone")
    elif record.category not in AUTOFIX_CATEGORIES:
        errors.append("category is not autofix-eligible")
    lines = record.lines_changed
    if not (isinstance(lines, int) and 1 <= lines <= AUTOFIX_LINE_CAP):
        errors.append(f"lines_changed outside the 1-{AUTOFIX_LINE_CAP} autofix cap")
    chars = record.chars_changed
    if not (isinstance(chars, int) and 1 <= chars <= AUTOFIX_CHAR_CAP):
        errors.append(f"chars_changed outside the 1-{AUTOFIX_CHAR_CAP} autofix cap")
    return errors


def size_errors(record: AutofixRecord) -> list[str]:
    """Check the size of the change measured on the contents themselves; the record's own counts are its author's claim."""
    old = record.old_content if isinstance(record.old_content, str) else ""
    new = record.new_content if isinstance(record.new_content, str) else ""
    stretches = _changed_stretches(old, new)
    if not any(stretches):
        return ["content does not change"]
    errors: list[str] = []
    if any(len(stretch.splitlines()) > AUTOFIX_LINE_CAP for stretch in stretches):
        errors.append(
            f"content changes more than {AUTOFIX_LINE_CAP} lines, over the autofix cap"
        )
    if any(len(stretch) > AUTOFIX_CHAR_CAP for stretch in stretches):
        errors.append(
            f"content changes more than {AUTOFIX_CHAR_CAP} characters, "
            "over the autofix cap"
        )
    return errors


def _changed_stretches(old: str, new: str) -> tuple[str, str]:
    """Return each text without the start and the end the two share."""
    # The measure runs from the first changed character to the last, so two
    # edits far apart count the text between them.
    shorter = min(len(old), len(new))
    start = 0
    while start < shorter and old[start] == new[start]:
        start += 1
    end = 0
    while end < shorter - start and old[-1 - end] == new[-1 - end]:
        end += 1
    return old[start : len(old) - end], new[start : len(new) - end]


def _design_lane_path(file: str) -> bool:
    """Return whether root may apply a design-doc autofix to the file."""
    return any(
        pattern.fullmatch(file)
        for pattern in (DESIGN_DOC_PATH_RE, README_PATH_RE, MEMBER_DESIGN_PATH_RE)
    )


def content_errors(record: AutofixRecord, file_text: str | None = None) -> list[str]:
    """Check that an autofix touched nothing structural and changed no reference, on whole lines where the file's text places it."""
    old = record.old_content if isinstance(record.old_content, str) else ""
    new = record.new_content if isinstance(record.new_content, str) else ""
    whole_old, whole_new = _whole_lines(old, new, file_text)
    return _line_errors(record, whole_old, whole_new) + _fix_errors(record, new)


def _whole_lines(old: str, new: str, file_text: str | None) -> tuple[str, str]:
    """Return both contents widened to the lines of the file they sit in, unchanged unless the file holds the new content exactly once."""
    # A fragment hides the line around it: the start of a table row or of a
    # heading, the rest of an id or of a link target.
    if not new or file_text is None or file_text.count(new) != 1:
        return old, new
    before, _, rest = file_text.partition(new)
    # A neighbouring line stays out only where both contents start, or end,
    # at the line break: a break the fix itself added cuts the line it is in.
    starts_a_line = new.startswith("\n") and old.startswith("\n")
    ends_a_line = new.endswith("\n") and old.endswith("\n")
    head = "" if starts_a_line else before.rpartition("\n")[2]
    tail = "" if ends_a_line else rest.partition("\n")[0]
    return head + old + tail, head + new + tail


def _line_errors(record: AutofixRecord, old: str, new: str) -> list[str]:
    """Check the structural lines and the references of the two contents."""
    lines = [line for text in (old, new) for line in text.splitlines()]
    errors: list[str] = []
    if any(line.startswith("## ") for line in lines):
        errors.append("content touches a '## ' heading line")
    if isinstance(record, PrdAutofix) and any(NG_ROW_RE.match(line) for line in lines):
        errors.append(
            "content touches a Non-Goals table row — never autofix-eligible; "
            "scope stays with product-requirements-expert (Gate 1 scope-lock)"
        )
    if sorted(_ANCHOR_ID_RE.findall(old)) != sorted(_ANCHOR_ID_RE.findall(new)):
        errors.append("anchor ids differ between old_content and new_content")
    if sorted(_REQ_TOKEN_RE.findall(old)) != sorted(_REQ_TOKEN_RE.findall(new)):
        errors.append("REQ-ID tokens differ between old_content and new_content")
    if any(line.lstrip().startswith("```") for line in lines):
        errors.append("content touches a code-fence line")
    if sorted(_LINK_TARGET_RE.findall(old)) != sorted(_LINK_TARGET_RE.findall(new)):
        errors.append(
            "markdown link targets differ between old_content and new_content"
        )
    return errors


def _fix_errors(record: AutofixRecord, new: str) -> list[str]:
    """Check that the applied text is the reviewer's own."""
    fix = record.source_finding.fix if record.source_finding is not None else None
    if new != fix:
        return ["new_content is not byte-identical to source_finding.fix"]
    return []


def audited_autofix_lines(log: Sequence[Entry]) -> set[int]:
    """Return the lines of the autofix records not yet superseded by their slice's owning record."""
    last_design_block: dict[str, int] = {}
    last_prd_entry: dict[str, int] = {}
    for entry in log:
        # A req_id of any other type names no slice, so its record closes none.
        if not isinstance(entry.req_id, str):
            continue
        if isinstance(entry.record, DesignBlock):
            last_design_block[entry.req_id] = entry.no
        elif isinstance(entry.record, PrdEntry):
            last_prd_entry[entry.req_id] = entry.no
    audited: set[int] = set()
    for entry in log:
        if isinstance(entry.record, DesignDocAutofix):
            closing = last_design_block
        elif isinstance(entry.record, PrdAutofix):
            closing = last_prd_entry
        else:
            continue
        if not isinstance(entry.req_id, str) or entry.no > closing.get(entry.req_id, 0):
            audited.add(entry.no)
    return audited


def uncovered_design_doc_paths(
    log: Sequence[Entry], repository: Repository
) -> DesignDocAudit | None:
    """Return the uncovered design-doc paths and the clean report's note; None when git fails."""
    state = repository.state()
    if state == "unborn":
        return DesignDocAudit(
            (), "no commit yet — direct-edit detection starts at the first commit"
        )
    if state != "ok":
        return None
    paths = repository.dirty_design_doc_paths()
    if paths is None:
        return None
    uncovered: list[str] = []
    if paths:
        baseline = repository.design_docs_baseline()
        if not baseline.readable:
            return None
        recorded = _record_cover(log, audited_autofix_lines(log), baseline.seconds)
        uncovered = _without_cover(
            paths,
            lambda path: (
                _added_non_goal_adr(path, log, baseline, repository) or recorded(path)
            ),
        )
    return DesignDocAudit(
        tuple(uncovered), f"{len(paths)} dirty design-doc path(s) covered"
    )


def _added_non_goal_adr(
    path: str, log: Sequence[Entry], baseline: Baseline, repository: Repository
) -> bool:
    """Return whether the path is a non-goal ADR the last commit does not hold, written since under a prd-entry of the product expert."""
    # Recording newly declined scope needs no override; rewording or
    # dropping a recorded decision does.
    if _NON_GOAL_ADR.fullmatch(path) is None:
        return False
    if repository.committed_at_head(path) is not False:
        return False
    return any(
        isinstance(entry.record, PrdEntry)
        and entry.author == PRODUCT
        and _newer_than(entry, baseline.seconds)
        for entry in log
    )


def _newer_than(entry: Entry, since_seconds: float | None) -> bool:
    """Return whether the record is newer than the baseline commit; every record is when there is none."""
    if since_seconds is None:
        return True
    ts = seconds_of(entry.ts)
    return ts is not None and ts > since_seconds


def uncovered_paths(
    paths: Sequence[str],
    log: Sequence[Entry],
    audited_lines: set[int],
    since_seconds: float | None,
) -> list[str]:
    """Return the dirty paths no non-superseded record newer than the baseline covers."""
    return _without_cover(paths, _record_cover(log, audited_lines, since_seconds))


def _record_cover(
    log: Sequence[Entry], audited_lines: set[int], since_seconds: float | None
) -> Callable[[str], bool]:
    """Return the test that tells whether a record of the log covers a path."""

    def covered(path: str) -> bool:
        return any(
            covers_path(entry, path, since_seconds)
            and (
                not isinstance(entry.record, DesignDocAutofix)
                or entry.no in audited_lines
            )
            for entry in log
        )

    return covered


def _without_cover(paths: Sequence[str], covered: Callable[[str], bool]) -> list[str]:
    """Return the paths the test does not cover, sorted, with the ADR index following its files."""
    # The ADR index follows its files: it is covered when every other dirty
    # ADR path is, and no record names it.
    indexes = [p for p in paths if _same_path(p, ADR_INDEX)]
    uncovered = [p for p in paths if p not in indexes and not covered(p)]
    adr_paths = [
        p for p in paths if p.casefold().startswith(_ADR_FOLDER) and p not in indexes
    ]
    if not adr_paths or any(p in uncovered for p in adr_paths):
        uncovered.extend(p for p in indexes if not covered(p))
    return sorted(uncovered)


def _same_path(named: object, path: str) -> bool:
    """Return whether a record's value names the path, in any letter case."""
    # A dirty path is spelled as the repository stores it, a record's as its
    # author wrote it, and a file system may fold the two into one file.
    return isinstance(named, str) and named.casefold() == path.casefold()


def covers_path(entry: Entry, path: str, since_seconds: float | None) -> bool:
    """Return whether a record newer than the baseline commit covers the path."""
    return _newer_than(entry, since_seconds) and record_covers(entry.record, path)


def record_covers(record: HandoffRecord, path: str) -> bool:
    """Return whether the record authorizes an uncommitted change to the path."""
    match record:
        case DesignDocAutofix(file=file):
            return _same_path(file, path)
        case DesignBlock(primary_paths=primary, supporting_paths=supporting):
            return any(_same_path(named, path) for named in (*primary, *supporting))
        case ConsultationResponse(memory_updates=updates):
            return any(_same_path(update.path, path) for update in updates)
        case PrdEntry(scope_overrides=overrides):
            # The non-goal ADR recording the owner's decision rides the
            # prd-entry that carries the scope override.
            return bool(overrides) and _NON_GOAL_ADR.fullmatch(path) is not None
        case _:
            return False
