"""Render the text pieces the derived pages share, each inert in a terminal and in Markdown."""

import re
from collections.abc import Iterable

from records.json_values import finite

# The completion label is derived from the agent-authored ledger, so its
# rendered length is bounded like the other ledger-derived texts.
MAX_LABEL_CHARS = 160
MAX_LISTED_PATHS = 100


# Control bytes, escape sequences, table syntax, code-span backticks, and
# direction-control, zero-width, or line/paragraph-separator characters have
# no place in a cell — a backtick in agent-influenced content could close
# the span the renderer wraps it in, a bidi override reorders rendered text,
# and U+2028/29 visually split a line mid-string in terminals and on GitHub.
CELL_UNSAFE = re.compile(
    r"[\x00-\x1f\x7f-\x9f|`\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff]+"
)

# A GitHub owner/name slug and a URL-safe branch name. A run-folder field
# failing the shape renders as plain text, never inside a link target.
REPO_SLUG = re.compile(r"^[\w.-]+/[\w.-]+\Z")
BRANCH_SAFE = re.compile(r"^[\w./-]+\Z")
# A `.` or `..` path segment inside a URL normalizes to a different target;
# a repo or branch carrying one renders as plain text, never as a link.
DOT_SEGMENT = re.compile(r"(?:^|/)\.+(?:/|\Z)")
# A relative link target assembled from on-disk names. Every segment starts
# with a word character — no traversal, no hidden dirs, no scheme, no
# separators beyond `/` — or the name renders as plain text.
LINK_SAFE = re.compile(r"^\w[\w.-]*(?:/\w[\w.-]*)*\Z")


def scrub(text: str) -> str:
    """Neutralize agent-influenceable bytes before they land in markdown or a terminal."""
    return CELL_UNSAFE.sub(" ", text).strip()


# The CLI ledger lists `<synthetic>` for locally synthesized turns; it is not
# a model, and the angle brackets vanish as an HTML tag on GitHub.
SYNTHETIC_MODEL = "<synthetic>"


def models_label(models: tuple[str, ...]) -> str:
    """Render a models list, `—` for a record holding only the synthetic entry and `?` for none."""
    real = [m for m in models if m != SYNTHETIC_MODEL]
    if not real:
        return "—" if models else "?"
    return scrub(" · ".join(m.removeprefix("claude-") for m in real))


GREEN = "✔"
RED = "✘"

# Past this many lines the page links the diff or board instead of inlining it.
EMBED_MAX_LINES = 400
# The tools page links a patch of few but very long lines as well.
EMBED_MAX_CHARS = 100_000
# Control bytes have no place in an embedded diff; newline and tab stay —
# unlike the cell scrub, the fence must preserve line structure. Direction
# controls and zero-width characters go the way of the cell scrub: a bidi
# override in an agent-authored patch line would reorder the rendered diff.
FENCE_UNSAFE = re.compile(
    r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff]+"
)
_BACKTICK_RUN = re.compile(r"`+")
# A markdown fence is three or more backticks; a line indented four or more
# is a code line, never a fence.
FENCE_MIN_BACKTICKS = 3
CODE_INDENT = 4
SECONDS_PER_MINUTE = 60


# The lookbehind lets a run of backslashes be read once, never from each of
# its places.
_TAG_OPENING = re.compile(r"(?<!\\)(\\*)<")
_LINK_BRACKET = re.compile(r"(?<!\\)(\\*)([\[\]])")


def quote_safe(text: str) -> str:
    """Make quoted judge text safe in a page: no tag opens, and no link or image goes live."""
    return _LINK_BRACKET.sub(r"\1\1\\\2", html_safe(text))


def html_safe(text: str) -> str:
    """Scrub a string and escape the `<` that could close a surrounding details block."""
    # A backslash the text itself puts before the `<` would undo the escape.
    return _TAG_OPENING.sub(r"\1\1\\<", scrub(text))


def fenced_diff(patch: str) -> list[str]:
    """Render the patch as a diff block no patch content can close."""
    clean = FENCE_UNSAFE.sub(" ", patch).rstrip("\n")
    longest = max((len(run) for run in _BACKTICK_RUN.findall(clean)), default=0)
    fence = "`" * max(FENCE_MIN_BACKTICKS, longest + 1)
    return [f"{fence}diff", clean, fence]


def diff_fence(patch: str) -> list[str]:
    """Render the patch as a collapsible diff block."""
    return [
        "<details>",
        "<summary>Diff (rendered from <code>change.patch</code>)</summary>",
        "",
        *fenced_diff(patch),
        "",
        "</details>",
    ]


def yes_no_mark(value: object) -> str:
    """Render a boolean fact as a check, a cross, or `?` when unrecorded."""
    if value is None:
        return "?"
    return GREEN if value else RED


def wall_text(seconds: object) -> str:
    """Render seconds as minutes and seconds."""
    value = finite(seconds)
    if value is None:
        return "?"
    if value >= SECONDS_PER_MINUTE:
        return f"{int(value // SECONDS_PER_MINUTE)}m {int(value % SECONDS_PER_MINUTE)}s"
    return f"{int(value)}s"


ABSENT = "—"
UNRECORDED = "?"


def count_of(number: int, noun: str) -> str:
    """Render a count with its noun, plural past one."""
    return f"{number} {noun}{'' if number == 1 else 's'}"


def table_row(cells: Iterable[str]) -> str:
    """Render one table row."""
    return "| " + " | ".join(cells) + " |"


def table_rule(columns: int) -> str:
    """Render the rule under a table head."""
    return "|" + "---|" * columns


def code_cell(text: str | None) -> str:
    """Render an agent-influenced label as code, or the absent mark."""
    label = scrub(text)[:MAX_LABEL_CHARS] if text else ""
    return f"`{label}`" if label else ABSENT


def html_fold(summary: str, body: list[str]) -> list[str]:
    """Render lines in a fold under a summary of fixed text and scrubbed names."""
    return [
        "<details>",
        f"<summary>{summary}</summary>",
        "",
        *body,
        "",
        "</details>",
        "",
    ]
