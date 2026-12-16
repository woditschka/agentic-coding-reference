"""Read what the lines of a Java patch declare, by pattern and without a parser."""

import functools
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal, NamedTuple

Area = Literal["docs", "test", "code", "resource", "other"]
AREA_DOCS: Area = "docs"
AREA_TEST: Area = "test"
AREA_CODE: Area = "code"
AREA_RESOURCE: Area = "resource"
AREA_OTHER: Area = "other"

# A source line past this length is left unread. The patterns below scan a
# line more than once, and the patch is agent-written.
MAX_LINE_CHARS = 500

_MODIFIERS = frozenset(
    {
        "public",
        "protected",
        "private",
        "static",
        "final",
        "abstract",
        "default",
        "synchronized",
    }
)
_NOT_A_TYPE = frozenset(
    {"return", "new", "throw", "else", "case", "assert", "package", "import", "yield"}
)
_NOT_A_NAME = frozenset(
    {"if", "for", "while", "switch", "catch", "try", "super", "this"}
)
_NOT_A_DECLARATION = ("@", "//", "*", "/*", "}")
# A method declaration holds at least a return type and a name.
_DECLARATION_WORDS = 2
_NOT_A_STATEMENT = ("//", "*", "/*", "import", "@", "package")
_NAME = re.compile(r"\w+")
_TYPE_WORD = re.compile(r"[\w.<>\[\],?]+")
_TYPE = re.compile(
    rf"^(?:(?:{'|'.join(sorted(_MODIFIERS))})\s+)*(?:class|interface|record|enum)\s+\w+"
)
_MAPPING = re.compile(r"^@(Get|Post|Put|Delete|Patch|Request)Mapping\b(.*)")
_MAPPING_CONSTANT = re.compile(
    r"\(\s*(?:(?:value|path)\s*=\s*)?(?:\w+\.)*([A-Z][A-Z0-9_]*)\b"
)
_STRING_CONSTANT = re.compile(r'\bString\s+([A-Z][A-Z0-9_]*)\s*=\s*"([^"]*)"\s*;')
# The closing quote is optional, so a scan never restarts inside a literal
# that does not close on its line.
_STRING = re.compile(r'"((?:[^"\\]|\\.)*)("?)')
_ANY_VERB = "Request"

_TEST_MARK = re.compile(r"^@(Test|ParameterizedTest)\b")
_PARAMETERIZED = "ParameterizedTest"
_VOID = re.compile(r"\bvoid\s+(\w+)\s*\(")
_NAMING_PATTERN = re.compile(r"^the[A-Z]\w*Should[A-Z]\w*$")
# The type's words and the blanks between them share no character, so a long
# run of blanks is read once.
_CONSTANT = re.compile(r"\bstatic\s+final(?:\s+[\w<>\[\],]+)+\s+([A-Z][A-Z0-9_]*)\s*=")
# A request path, a redirect or a view name: a value the test rules do not
# ask to be named.
_PATHLIKE = re.compile(r"^(/|redirect:)|^[a-z][\w-]*(/[\w{}-]+)+$")
_MOCK = re.compile(r"\bmock\(|\bgiven\(|\bwhen\(")
_MOCKED_BEAN = re.compile(r"@(?:MockitoBean|MockBean)\b")
_PHASE = re.compile(r"//\s*(Arrange|Act|Assert|Given|When|Then)\b", re.IGNORECASE)
_FLUENT = "assertThat("


@dataclass(frozen=True, slots=True)
class FileChange:
    """One file of a patch: its path, its added and removed lines, and its hunks."""

    path: str
    new: bool
    added: tuple[str, ...]
    removed: tuple[str, ...]
    # Every hunk line with its mark, the `@@` headers included.
    hunks: tuple[str, ...]
    text: str
    deleted: bool = False

    @property
    def area(self) -> Area:
        """Name the part of a Maven-layout project the path sits in."""
        if self.path.startswith("docs/"):
            return AREA_DOCS
        if "/test/" in self.path or self.path.startswith("src/test"):
            return AREA_TEST
        if self.path.startswith("src/main/java"):
            return AREA_CODE
        if self.path.startswith("src/main"):
            return AREA_RESOURCE
        return AREA_OTHER

    @property
    def name(self) -> str:
        """Return the file name without its directories."""
        return self.path.rsplit("/", 1)[-1]

    @property
    def short(self) -> str:
        """Return the file name with the one directory above it."""
        return "/".join(self.path.split("/")[-2:])

    @property
    def stem(self) -> str:
        """Return the file name without its directories and its extension."""
        return self.name.rsplit(".", 1)[0]


class Function(NamedTuple):
    """One method a change touches: declared by it, with its request mapping, or an existing one."""

    name: str
    mapping: str | None = None
    declared: bool = True


class AddedTest(NamedTuple):
    """One test method a change adds, with the stem of its file."""

    class_name: str
    name: str
    parameterized: bool


@dataclass(frozen=True, slots=True)
class RuleCounts:
    """What the countable test rules look at, summed over one or more runs."""

    runs: int = 0
    tests: int = 0
    parameterized: int = 0
    named_by_pattern: int = 0
    constants: int = 0
    unnamed_values: int = 0
    mock_setups: int = 0
    fluent_assertions: int = 0
    phase_comments: int = 0

    def plus(self, other: "RuleCounts") -> "RuleCounts":
        """Return the sum of two counts, field by field."""
        return RuleCounts(
            *(
                getattr(self, name) + getattr(other, name)
                for name in self.__dataclass_fields__
            )
        )


def _readable(lines: Iterable[str]) -> list[str]:
    """Return the lines short enough to read, each without its surrounding blanks."""
    return [line.strip() for line in lines if len(line) <= MAX_LINE_CHARS]


def declared_method(source: str) -> str | None:
    """Return the method a source line declares, or None."""
    line = source.strip()
    head, paren, _rest = line.partition("(")
    if not paren or line.startswith(_NOT_A_DECLARATION) or "=" in head or "." in head:
        return None
    if _TYPE.match(line):
        return None
    words = head.split()
    # An annotation may stand among the modifiers: `public @ResponseBody`.
    while words and (words[0] in _MODIFIERS or words[0].startswith("@")):
        words.pop(0)
    if len(words) < _DECLARATION_WORDS:
        return None
    *kind, name = words
    if not _NAME.fullmatch(name) or name in _NOT_A_NAME:
        return None
    if set(kind) & (_NOT_A_TYPE | _MODIFIERS):
        return None
    return name if all(_TYPE_WORD.fullmatch(word) for word in kind) else None


def _request_mapping(line: str, constants: dict[str, str]) -> tuple[str, str] | None:
    """Return the verb and path a mapping annotation names, or None for another line."""
    mapping = _MAPPING.match(line)
    if mapping is None:
        return None
    verb = "" if mapping.group(1) == _ANY_VERB else mapping.group(1).upper()
    paths = [text for text, closed in _STRING.findall(mapping.group(2)) if closed]
    named = _MAPPING_CONSTANT.search(mapping.group(2))
    if not paths and named:
        paths = [constants.get(named.group(1), named.group(1))]
    return verb, paths[0] if paths else ""


def declared_functions(hunks: Iterable[str]) -> list[Function]:
    """Return the methods the hunks' added lines declare, each with its request mapping."""
    # An unchanged line counts for what stands around a method: the type
    # below a mapping, and a constant's value. Only an added line declares.
    kept = [
        (line[0] == "+", line[1:].strip())
        for line in hunks
        if line[:1] in ("+", " ") and len(line) <= MAX_LINE_CHARS
    ]
    constants = {
        found.group(1): found.group(2)
        for _added, line in kept
        if (found := _STRING_CONSTANT.search(line))
    }
    functions: list[Function] = []
    pending: tuple[str, str] | None = None
    prefix = ""
    for added, line in kept:
        mapping = _request_mapping(line, constants)
        if mapping is not None:
            pending = mapping
        elif _TYPE.match(line):
            # A mapping above a type is the path prefix of its methods.
            prefix, pending = pending[1] if pending else "", None
        elif name := declared_method(line):
            if added:
                verb, path = pending or ("", "")
                shown = f"{verb} {prefix}{path}".strip() if pending else None
                functions.append(Function(name, shown or None))
            pending = None
    return functions


@dataclass(slots=True)
class _OpenMethod:
    """The method a walk over a hunk stands in."""

    name: str
    indent: str
    existing: bool
    in_body: bool = False

    def ends_on(self, source: str) -> bool:
        """Tell whether a line ends the method, noting where its body starts."""
        if self.in_body:
            return source == f"{self.indent}}}"
        # A signature may wrap over lines; one that ends in `;` has no body.
        self.in_body = source.endswith("{")
        return source.endswith((";", "}"))


def enclosing_functions(hunks: Iterable[str]) -> list[str]:
    """Return the existing methods whose bodies hold a changed line, in patch order."""
    # The walk follows the file as the change leaves it: a method opens on
    # a context line that declares it and closes on a `}` at the same
    # indent. A method the change declares is not existing.
    found: list[str] = []
    current: _OpenMethod | None = None
    for line in hunks:
        if line.startswith("@@"):
            current = None
            continue
        if len(line) > MAX_LINE_CHARS:
            continue
        mark, source = line[:1], line[1:].rstrip()
        declared = declared_method(source) if mark != "-" else None
        if declared and (current is None or current.in_body):
            indent = source[: len(source) - len(source.lstrip())]
            current = _OpenMethod(declared, indent, existing=mark == " ")
        if current is None:
            continue
        if mark in ("+", "-") and current.existing and current.name not in found:
            found.append(current.name)
        if mark != "-" and current.ends_on(source):
            current = None
    return found


def touched_functions(change: FileChange) -> list[Function]:
    """Return the methods a file's change declares, then the existing ones its hunks sit in."""
    declared = list(dict.fromkeys(declared_functions(change.hunks)))
    names = {function.name for function in declared}
    return declared + [
        Function(name, declared=False)
        for name in enclosing_functions(change.hunks)
        if name not in names
    ]


def test_methods(added: Iterable[str]) -> list[tuple[str, bool]]:
    """Return each test method the added lines declare, with whether it is parameterized."""
    methods: list[tuple[str, bool]] = []
    pending: bool | None = None
    for line in _readable(added):
        mark = _TEST_MARK.match(line)
        if mark:
            pending = mark.group(1) == _PARAMETERIZED
        # The mark may share its line with the method.
        if pending is not None and (found := _VOID.search(line)):
            methods.append((found.group(1), pending))
            pending = None
    return methods


def added_tests(changes: Iterable[FileChange]) -> list[AddedTest]:
    """Return the test methods a change adds across its test files."""
    return [
        AddedTest(change.stem, name, parameterized)
        for change in changes
        if change.area == AREA_TEST
        for name, parameterized in test_methods(change.added)
    ]


def follows_naming_pattern(name: str) -> bool:
    """Tell whether a test name reads `the{Subject}Should{Outcome}`."""
    return _NAMING_PATTERN.match(name) is not None


def _unnamed_values(line: str) -> int:
    """Count the string literals of a line that are neither empty nor a path."""
    return sum(
        1
        for text, closed in _STRING.findall(line)
        if closed and text and not _PATHLIKE.match(text)
    )


def _line_counts(line: str) -> RuleCounts:
    """Count what one added test line holds for the rules."""
    if _CONSTANT.search(line):
        return RuleCounts(constants=1)
    if line.startswith(_NOT_A_STATEMENT):
        # A mocked bean is declared by its annotation; no other annotation,
        # comment or import line sets up a mock.
        return RuleCounts(
            phase_comments=int(_PHASE.search(line) is not None),
            mock_setups=int(_MOCKED_BEAN.match(line) is not None),
        )
    return RuleCounts(
        unnamed_values=_unnamed_values(line),
        mock_setups=len(_MOCK.findall(line)),
        fluent_assertions=line.count(_FLUENT),
    )


def count_test_rules(changes: Sequence[FileChange]) -> RuleCounts:
    """Count, for one run's change, what the countable test rules look at."""
    tests = added_tests(changes)
    named = RuleCounts(
        runs=1,
        tests=len(tests),
        parameterized=sum(test.parameterized for test in tests),
        named_by_pattern=sum(follows_naming_pattern(test.name) for test in tests),
    )
    lines = (
        _line_counts(line)
        for change in changes
        if change.area == AREA_TEST
        for line in _readable(change.added)
    )
    return functools.reduce(RuleCounts.plus, lines, named)
