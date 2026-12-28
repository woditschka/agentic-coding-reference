"""Map what a slice owes, its acceptance criteria and edge cases, beside the tests its coverage trace names.

A leaf over the PRD and the test tree. A named test is checked for presence
in the text of a test file: a commented-out or disabled test passes, and
whether a test proves its criterion is the reviewer's judgment. Every read
problem lands in the notes.
"""

import os
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from fnmatch import translate
from pathlib import Path
from typing import NamedTuple

PRD = "docs/prd.md"
_SKIP_DIRS = frozenset(
    {
        ".git",
        ".gradle",
        ".idea",
        ".scratch",
        ".venv",
        "__pycache__",
        "bin",
        "build",
        "dist",
        "node_modules",
        "out",
        "target",
        "vendor",
        "venv",
    }
)
_MAX_FILE_BYTES = 2_000_000
_EDGE_LABEL = re.compile(
    r"^\s*(?:#{1,6}\s+)?[*_]*edge cases?\s*(?:\([^)]*\))?\s*[*_]*:?[*_]*\s*$",
    re.IGNORECASE,
)
# A line opening with one of these starts a new block, never a wrapped case.
_BLOCK_OPENERS = ("#", "*", "_", "-", "|", "<", ">")
_NUMBERED = re.compile(r"^\s*(\d{1,6})\.\s+(.*)$")
_HEADING = re.compile(r"^(#{2,3})\s+(.*)$")
_SUBTEST_SEPARATOR = "/"
# A test named through what holds it: Class.method, Class#method, module::test.
_QUALIFIED = re.compile(r"[\w.#:]*[.#:](?P<member>[\w$]+)")
# Words ordinary code writes before a parenthesis and no language lets name a
# test: before a parameter list each is a statement, never a definition.
_KEYWORDS_BEFORE_A_PARENTHESIS = frozenset(
    {
        "catch",
        "const",
        "for",
        "func",
        "if",
        "import",
        "return",
        "super",
        "switch",
        "synchronized",
        "this",
        "var",
        "while",
    }
)
# A name is whole and its own: no identifier character and no member access before it.
_STARTS_A_NAME = r"(?<![\w$.])"
_ENDS_A_NAME = r"(?![\w$])"
# Type parameters hold names, bounds and one nested list, never an expression.
_TYPE_PARAMETER = r"[^<>(){};=&|]*"
_TYPE_PARAMETERS = f"<{_TYPE_PARAMETER}(?:<{_TYPE_PARAMETER}>{_TYPE_PARAMETER})*>"
_PARAMETER_LIST_FOLLOWS = rf"{_ENDS_A_NAME}\s*(?:{_TYPE_PARAMETERS}\s*)?\("
# A keyword that introduces a definition on its line, for a language that writes no parameter list.
_DEFINITION_KEYWORD_LEADS = r"\b(?:def|func|fun|fn|function|sub)[^\S\n]+"
# The last argument of a macro in capitals, the way a C or C++ framework declares a test.
_MACRO_LEADS = r"\b[A-Z][A-Z0-9_]*\s*\((?:[^()\n]*,)?\s*"
SHAPES_LOOKED_FOR = (
    "no test file carries the name before a parameter list (a control keyword "
    "there is a statement), after a definition keyword, as a test macro's last "
    "argument, or as a quoted title; a test no definition matches is traced by "
    "its quoted title where the framework has one"
)
_TAB = 9
_CONTROL = {c: None for c in range(32) if c != _TAB} | {127: None}
_BULLET_WIDTH = 120
_CASE_WIDTH = 90
_ELLIPSIS = "…"

Declared = tuple[str, tuple[str, ...]]
EdgeCase = tuple[int, str]


def walk_only(_directory: Path) -> Sequence[str] | None:
    """Name no file of the directory, so it is walked."""
    return None


@dataclass(frozen=True, slots=True)
class Sources:
    """Where a slice's tests are looked for: the project root, the layout's test globs, the declared members beside it.

    The listing names the files below a directory relative to it, or None to have it walked.
    """

    root: Path
    test_globs: Sequence[str]
    members: Sequence[str] = ()
    listing: Callable[[Path], Sequence[str] | None] = walk_only


class _Section(NamedTuple):
    level: int
    heading: str
    body: str


class _EdgeCases(NamedTuple):
    """One requirement's group: its heading, its numbered cases, and whether an edge-case label was seen."""

    group: str | None
    cases: list[EdgeCase]
    labelled: bool


@dataclass(frozen=True, slots=True)
class TraceItem:
    """One item of a coverage trace: the criterion or edge case it covers, its tests, or the reason no test carries it."""

    criterion: int | None = None
    edge_case: int | None = None
    tests: tuple[str, ...] = ()
    reason: str = ""


@dataclass(frozen=True, slots=True)
class Contract:
    """What the ledger records for one slice; declared and trace are None when the records carry neither."""

    criteria: tuple[str, ...] = ()
    declared: tuple[str, ...] | None = None
    trace: tuple[TraceItem, ...] | None = None
    trace_line: int | None = None


@dataclass(frozen=True, slots=True)
class Obligation:
    """One criterion or edge case the slice owes, beside the tests and the reason its trace names."""

    number: int
    text: str
    tests: tuple[Declared, ...] = ()
    reason: str = ""


@dataclass(frozen=True, slots=True)
class CoverageMap:
    """The map for one slice; criteria is None without a prd-entry, declared is set only in the untraced older form."""

    req_id: str
    done_when: tuple[str, ...]
    criteria: tuple[Obligation, ...] | None
    declared: tuple[Declared, ...] | None
    group: str | None
    edge_cases: tuple[Obligation, ...]
    traced: bool = False
    trace_line: int | None = None
    strays: tuple[str, ...] = ()
    notes: tuple[str, ...] = field(default_factory=tuple)


def contract_from(
    prd_entry: Mapping[str, object] | None,
    coverage: object,
    trace_line: int | None = None,
) -> Contract | None:
    """Decode the slice's contract from its raw prd-entry and a raw coverage field; None without a prd-entry."""
    if prd_entry is None:
        return None
    names = prd_entry.get("test_names")
    return Contract(
        criteria=_strings(prd_entry.get("acceptance_criteria")),
        declared=_strings(names) if isinstance(names, list) else None,
        trace=_trace_items(coverage),
        trace_line=trace_line if isinstance(coverage, list) else None,
    )


def _trace_items(coverage: object) -> tuple[TraceItem, ...] | None:
    if not isinstance(coverage, list):
        return None
    return tuple(_trace_item(raw) for raw in coverage)


def _trace_item(raw: object) -> TraceItem:
    if not isinstance(raw, dict):
        return TraceItem()
    reason = raw.get("reason")
    return TraceItem(
        criterion=_number(raw.get("criterion")),
        edge_case=_number(raw.get("edge_case")),
        tests=_strings(raw.get("tests")),
        reason=reason.strip() if isinstance(reason, str) else "",
    )


def _number(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _strings(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


def _sections(prd: str) -> list[_Section]:
    """Return every `##` or `###` section; the preamble carries an empty heading."""
    out: list[_Section] = []
    level, heading = 0, ""
    body: list[str] = []
    for line in prd.splitlines():
        found = _HEADING.match(line)
        if found:
            if heading or body:
                out.append(_Section(level, heading, "\n".join(body)))
            level, heading, body = len(found.group(1)), found.group(2).strip(), []
        else:
            body.append(line)
    if heading or body:
        out.append(_Section(level, heading, "\n".join(body)))
    return out


def done_when_bullets(prd: str, req_id: str) -> list[str]:
    """Return the bullets opening with the requirement's id, in backticks, brackets, bold, or bare."""
    tag = re.compile(
        r"^\s*[-*]\s+[`*]*\[?" + re.escape(req_id) + r"\]?[`*]*\s*[:—-]?\s*(.*)$"
    )
    return [
        found.group(1).strip()
        for line in prd.splitlines()
        if (found := tag.match(line))
    ]


def edge_cases_for(prd: str, req_id: str) -> tuple[str | None, list[EdgeCase]]:
    """Return the heading of the first section naming the id, the anchor form preferred, and the edge cases listed from that naming on."""
    found = _edge_cases_of(prd, req_id)
    return found.group, found.cases


def _edge_cases_of(prd: str, req_id: str) -> _EdgeCases:
    anchor = re.compile(r'id="' + re.escape(req_id.lower()) + r'"')
    mention = re.compile(r"\b" + re.escape(req_id) + r"\b")
    sections = [section for section in _sections(prd) if section.heading]
    named = _first_naming(sections, anchor) or _first_naming(sections, mention)
    if named is None:
        return _EdgeCases(None, [], labelled=False)
    index, at = named
    group = sections[index]
    labelled = [
        section.body
        for section in _subsections(sections, index)
        if _EDGE_LABEL.match(section.heading)
    ]
    # Groups may share one heading, each naming its requirements above its
    # own list, so the list read is the first from the naming on. Position
    # cannot tell a requirement added below its group's list from one of the
    # next group. A requirement named below the last list shares the
    # section's first.
    below = group.body[group.body.rfind("\n", 0, at) + 1 :]
    cases = _numbered_cases(below if _has_edge_label(below) else group.body)
    for body in labelled:
        cases.extend(_numbered_cases(body, opened=True))
    in_body = _has_edge_label(group.body)
    return _EdgeCases(group.heading, cases, labelled=in_body or bool(labelled))


def _first_naming(
    sections: Sequence[_Section], name: re.Pattern[str]
) -> tuple[int, int] | None:
    """Return the index of the first section whose body the pattern matches, and where."""
    for index, section in enumerate(sections):
        found = name.search(section.body)
        if found:
            return index, found.start()
    return None


def _has_edge_label(text: str) -> bool:
    return any(_EDGE_LABEL.match(line) for line in text.splitlines())


def _subsections(sections: Sequence[_Section], index: int) -> Iterator[_Section]:
    """Yield the deeper sections directly under the one at the index."""
    for section in sections[index + 1 :]:
        if section.level <= sections[index].level:
            return
        yield section


def _numbered_cases(body: str, *, opened: bool = False) -> list[EdgeCase]:
    """Return the numbered list under the edge-case label, wrapped lines joined, closed by the next block."""
    cases: list[EdgeCase] = []
    after_blank = False
    for line in body.splitlines():
        if _EDGE_LABEL.match(line):
            opened, after_blank = True, False
            continue
        if not opened:
            continue
        found = _NUMBERED.match(line)
        if not line.strip():
            after_blank = True
        elif found:
            cases.append((int(found.group(1)), found.group(2).strip()))
            after_blank = False
        elif cases and _continues_case(line, after_blank=after_blank):
            number, text = cases[-1]
            cases[-1] = (number, f"{text} {line.strip()}")
            after_blank = False
        else:
            break
    return cases


def _continues_case(line: str, *, after_blank: bool) -> bool:
    """Return whether a line wraps the case above it: indented, or flush with no blank line and no block opener."""
    if line[:1] in (" ", "\t"):
        return True
    return not after_blank and not line.startswith(_BLOCK_OPENERS)


def test_files(sources: Sources) -> dict[str, Path]:
    """Return the files matching a test glob, keyed by the path spelled from the project.

    A member's files carry its declared path in front, the spelling a layout glob
    reaching it uses. A walk enters no VCS, build, or dependency tree, and a
    symlink is never followed.
    """
    matchers = [re.compile(translate(glob)) for glob in sources.test_globs]
    trees = [("", sources.root)]
    trees.extend((f"{member}/", sources.root / member) for member in sources.members)
    found: dict[str, Path] = {}
    for prefix, directory in trees:
        for relative in _files_under(sources, directory):
            spelled = prefix + relative
            if any(matcher.match(spelled) for matcher in matchers):
                path = directory / relative
                if path.is_file() and not path.is_symlink():
                    found[spelled] = path
    return dict(sorted(found.items()))


def _files_under(sources: Sources, directory: Path) -> Iterator[str]:
    """Yield the relative path of every file of the project under the directory.

    The sources' listing names the files where it can, so an ignored tree of
    any size is never entered, and a listed file counts whatever its folder
    is called. Where there is no listing, the directory is walked past the
    skipped trees.
    """
    listed = sources.listing(directory)
    yield from _walked(directory) if listed is None else listed


def _walked(directory: Path) -> Iterator[str]:
    """Walk the directory, pruning the skipped trees before descending into them."""
    for current, directories, names in os.walk(directory):
        directories[:] = [d for d in directories if d not in _SKIP_DIRS]
        inside = Path(current).relative_to(directory).as_posix()
        prefix = "" if inside == "." else f"{inside}/"
        for name in names:
            yield prefix + name


def _read(path: Path, notes: list[str], label: str) -> str:
    try:
        if path.stat().st_size > _MAX_FILE_BYTES:
            notes.append(f"{label} skipped: larger than {_MAX_FILE_BYTES} bytes")
            return ""
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        notes.append(f"{label} unreadable: {exc.__class__.__name__}")
        return ""


def coverage_map(
    req_id: str, sources: Sources, contract: Contract | None
) -> CoverageMap:
    """Return the slice's map over the PRD, the test files of the sources, and the contract the ledger records."""
    notes: list[str] = []
    prd_path = sources.root / PRD
    prd = _read(prd_path, notes, PRD) if prd_path.is_file() else ""
    if not prd_path.is_file():
        notes.append(f"{PRD} is absent — no bullets or edge cases to map")
    if contract is None:
        notes.append(
            f"no prd-entry on record for {req_id} — no acceptance criteria to map"
        )
    files = test_files(sources)
    texts = {spelled: _read(path, notes, spelled) for spelled, path in files.items()}
    if not files:
        notes.append("no test files match the layout's test globs")
    group, cases, labelled = _edge_cases_of(prd, req_id)
    if labelled and not cases:
        notes.append(
            f"{group} carries an edge-case label but no numbered case could be read "
            "— number the cases `1.`, `2.` under the label"
        )
    trace = (contract.trace if contract else None) or ()
    return CoverageMap(
        req_id=req_id,
        done_when=tuple(done_when_bullets(prd, req_id)),
        criteria=None if contract is None else _criteria(contract, trace, texts),
        declared=_declared(contract, texts),
        group=group,
        edge_cases=_edge_cases(cases, trace, texts),
        traced=contract is not None and contract.trace is not None,
        trace_line=contract.trace_line if contract else None,
        strays=tuple(_strays(trace, contract, group, cases)),
        notes=tuple(notes),
    )


def _criteria(
    contract: Contract, trace: Sequence[TraceItem], texts: Mapping[str, str]
) -> tuple[Obligation, ...]:
    return tuple(
        _obligation(
            number, text, [item for item in trace if item.criterion == number], texts
        )
        for number, text in enumerate(contract.criteria, 1)
    )


def _edge_cases(
    cases: Sequence[EdgeCase], trace: Sequence[TraceItem], texts: Mapping[str, str]
) -> tuple[Obligation, ...]:
    return tuple(
        _obligation(
            number, text, [item for item in trace if item.edge_case == number], texts
        )
        for number, text in cases
    )


def _obligation(
    number: int, text: str, items: Sequence[TraceItem], texts: Mapping[str, str]
) -> Obligation:
    """Pool the items covering one obligation: their tests in first-named order, the first reason given."""
    names = list(dict.fromkeys(name for item in items for name in item.tests))
    reason = next((item.reason for item in items if item.reason), "")
    return Obligation(number, text, _defined_in(names, texts), reason)


def _declared(
    contract: Contract | None, texts: Mapping[str, str]
) -> tuple[Declared, ...] | None:
    """Return the test names an older prd-entry declares beside their files; None when it names none."""
    if contract is None or contract.declared is None:
        return None
    return _defined_in(contract.declared, texts)


def _strays(
    trace: Sequence[TraceItem],
    contract: Contract | None,
    group: str | None,
    cases: Sequence[EdgeCase],
) -> list[str]:
    """Name every trace item that covers nothing the slice owes."""
    count = len(contract.criteria) if contract else 0
    numbered = {number for number, _ in cases}
    where = group or "the PRD"
    strays: list[str] = []
    for position, item in enumerate(trace, 1):
        label = f"coverage item {position}"
        if (item.criterion is None) == (item.edge_case is None):
            both = item.criterion is not None
            strays.append(
                f"{label} names {'both' if both else 'neither'} a criterion "
                f"{'and' if both else 'nor'} an edge case"
            )
        elif item.criterion is not None and not 1 <= item.criterion <= count:
            strays.append(
                f"{label} names criterion {item.criterion}; the prd-entry has {count}"
            )
        elif item.edge_case is not None and item.edge_case not in numbered:
            strays.append(
                f"{label} names edge case {item.edge_case}; {where} numbers no such case"
            )
    return strays


def trace_gaps(coverage: CoverageMap) -> list[str]:
    """Name every gap the slice's trace leaves; empty when the trace is complete or nothing is owed."""
    if coverage.criteria is None:
        return []
    if not coverage.traced:
        return [
            "build-pass carries no coverage trace — its `coverage` field names the "
            "tests for each acceptance criterion and each numbered edge case"
        ]
    gaps: list[str] = []
    owed = [("criterion", item) for item in coverage.criteria]
    owed.extend(("edge case", item) for item in coverage.edge_cases)
    for kind, obligation in owed:
        if not obligation.tests and not obligation.reason:
            gaps.append(
                f"{kind} {obligation.number} has neither tests nor a reason in the trace"
            )
        gaps.extend(_undefined(obligation, kind))
    return [*gaps, *coverage.strays]


def _undefined(obligation: Obligation, kind: str) -> list[str]:
    return [
        f"test {name} ({kind} {obligation.number}) is not defined in the test tree: "
        f"{SHAPES_LOOKED_FOR}"
        for name, files in obligation.tests
        if not files
    ]


def _defined_in(
    declared: Sequence[str], texts: Mapping[str, str]
) -> tuple[Declared, ...]:
    """Pair every named test with the files defining it."""
    return tuple(
        (name, tuple(path for path, text in texts.items() if _defines(name, text)))
        for name in declared
    )


def _defines(name: str, text: str) -> bool:
    """Return whether a test file carries the name in the shape of a definition.

    A check of presence in text, never of a running test: a definition that
    is commented out or disabled passes it, and so does a call of the name.
    A subtest is found by the test before its first slash, and a qualified
    name by its last part.
    """
    parent = name.partition(_SUBTEST_SEPARATOR)[0]
    qualified = _QUALIFIED.fullmatch(parent)
    member = () if qualified is None else (qualified.group("member"),)
    return any(_carries(spelling, text) for spelling in (name, parent, *member))


def _carries(name: str, text: str) -> bool:
    """Return whether the text holds the name where a test is defined.

    The name stands before a parameter list, after a definition keyword of
    its line, as the last argument of a macro in capitals, or as a quoted or
    backticked title. A control keyword before a parenthesis is a statement.
    """
    if not name.strip():
        return False
    escaped = re.escape(name)
    shapes = [
        _DEFINITION_KEYWORD_LEADS + escaped + _ENDS_A_NAME,
        _MACRO_LEADS + escaped + r"\s*\)",
        r"([\"'`])" + escaped + r"\1",
    ]
    if name not in _KEYWORDS_BEFORE_A_PARENTHESIS:
        shapes.append(_STARTS_A_NAME + escaped + _PARAMETER_LIST_FOLLOWS)
    return any(re.search(shape, text) is not None for shape in shapes)


def _cut(text: str, width: int = _CASE_WIDTH) -> str:
    text = text.translate(_CONTROL)
    return text if len(text) <= width else text[: width - 1] + _ELLIPSIS


def render(coverage: CoverageMap) -> str:
    """Render the map for the terminal, control characters dropped."""
    lines = [f"coverage-map: {_clean(coverage.req_id)}"]
    lines.extend(f"  note: {_clean(note)}" for note in coverage.notes)
    lines.append(
        f"  Done-when bullets ({len(coverage.done_when)}) — each needs a test that proves it:"
    )
    lines.extend(
        f"    {i}. {_cut(text, _BULLET_WIDTH)}"
        for i, text in enumerate(coverage.done_when, 1)
    )
    where = f" of {_clean(coverage.group)}" if coverage.group else ""
    edge_heading = f"  Edge cases{where} ({len(coverage.edge_cases)})"
    if coverage.declared is not None and not coverage.traced:
        lines.extend(_render_declared(coverage.declared))
        lines.append(f"{edge_heading} — each needs a test or a walk note:")
        lines.extend(
            f"    {case.number}. {_cut(case.text)}" for case in coverage.edge_cases
        )
        return "\n".join(lines)
    lines.extend(_render_criteria(coverage))
    if coverage.declared is not None:
        lines.extend(_render_declared(coverage.declared))
    lines.append(
        f"{edge_heading} — each needs tests, or the reason it is outside the slice:"
    )
    for case in coverage.edge_cases:
        lines.append(f"    {case.number}. {_cut(case.text)}")
        lines.extend(_render_proof(case, "outside the slice"))
    if coverage.strays:
        lines.append("  Trace defects:")
        lines.extend(f"    {_clean(stray)}" for stray in coverage.strays)
    return "\n".join(lines)


def _render_criteria(coverage: CoverageMap) -> list[str]:
    if coverage.criteria is None:
        return ["  Acceptance criteria: none on record"]
    if not coverage.traced:
        source = "no build-pass trace on record"
    elif coverage.trace_line is None:
        source = "the trace under check"
    else:
        source = f"trace of the build-pass at line {coverage.trace_line}"
    lines = [f"  Acceptance criteria ({len(coverage.criteria)}) — {source}:"]
    for criterion in coverage.criteria:
        lines.append(f"    {criterion.number}. {_cut(criterion.text, _BULLET_WIDTH)}")
        lines.extend(_render_proof(criterion, "no test"))
    return lines


def _render_proof(obligation: Obligation, reason_label: str) -> list[str]:
    """Render the tests and the reason one obligation's trace names, or the mark that it is owed."""
    lines = []
    for name, files in obligation.tests:
        if files:
            lines.append(
                f"       ✔ {_clean(name)}  ({', '.join(_clean(f) for f in files)})"
            )
        else:
            lines.append(f"       ✗ {_clean(name)} — not defined in the test tree")
    if obligation.reason:
        lines.append(f"       {reason_label}: {_cut(obligation.reason)}")
    if not obligation.tests and not obligation.reason:
        lines.append("       owed — neither tests nor a reason")
    return lines


def _render_declared(declared: tuple[Declared, ...]) -> list[str]:
    present = sum(1 for _, files in declared if files)
    lines = [f"  Declared tests: {present} of {len(declared)} present"]
    for name, files in declared:
        tail = f"  ({', '.join(_clean(f) for f in files)})" if files else ""
        lines.append(f"    {'✔' if files else '✗'} {_clean(name)}{tail}")
    return lines


def _clean(text: str) -> str:
    return text.translate(_CONTROL)
