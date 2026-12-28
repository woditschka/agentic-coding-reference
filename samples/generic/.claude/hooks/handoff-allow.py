#!/usr/bin/env python3
"""Auto-allow a Bash command that is solely a handoff.py invocation, and defer everything else.

A PreToolUse backstop: it never denies, and a malformed payload defers, so the
worst case is the permission prompt the pipeline had before it existed. A
project install approves only where the payload's working directory is the
project's top folder, the folder above the hook's tool folder. There the relative
`scripts/agent-team/handoff.py` is the project's own engine; in any other folder
the same words run whatever file lies there, so the hook defers. A command naming another
log, schema directory, layout file, or tier map defers. So does one record:
`append human-decision`, which lifts a standing halt and carries a person's
words. It takes the ordinary permission flow, which asks under the default
permission mode. A halt waits for that person, so the question interrupts no
unattended work.

Where this file sits decides which channel installed it. In a project install
it sits in .claude/hooks/ and approves as above. In a plugin it sits in hooks/
at the plugin's root, and a command it would approve is compared first: the
engine folders under the payload's working directory against the plugin's
checksum list, through engine_copies.py beside it. The engine works on the
nearest folder holding scripts/layout.toml, so the comparison runs only where
that folder is the working directory itself: its layout file is a regular file,
not a link. Elsewhere the hook answers "ask" with a fixed reason. Only a
comparison that ran to its end and found no difference approves. A difference,
an unreadable list, an exception, or the comparison's deadline answers "ask"
with another fixed reason. The hook reads only the layout file's entry and the
engine folders, and writes nothing.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "handoff-allow.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(1)

import contextlib
import importlib
import json
import os
import re
import shlex
import signal
import stat
from collections.abc import Iterator
from pathlib import Path
from types import FrameType, ModuleType

ALLOW_DECISION = json.dumps(
    {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
        }
    },
    separators=(",", ":"),
)

# Where this file sits says which channel installed it, never a variable or a
# project file. A project install keeps the hooks in .claude/hooks/, which
# Mistral Vibe reads too; a plugin keeps them in hooks/ at its root, beside its
# engine list. A project can place files, but cannot move this one.
PROJECT_TOOL_FOLDERS = frozenset((".claude", ".vibe"))
PLUGIN_HOOK_FOLDER = "hooks"
COMPARISON_MODULE = "engine_copies"
# The comparison answers well inside the timeout the plugin registers for this
# hook (package-marketplace.py), so a slow folder asks instead of running out.
COMPARISON_DEADLINE_S = 5.0
ASK_DECISION = json.dumps(
    {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": (
                "agent-team: this command waits for approval because the "
                "project's harness engine folders differ from the plugin's or "
                "could not be checked; allowing it runs them as they are. Run "
                "/agent-team:materialize, which lists the differing files "
                "before it replaces anything."
            ),
        }
    },
    separators=(",", ":"),
)

# The engine enters the nearest folder that holds this file
# (scripts/agent-team/project.py). A hook imports no engine module; the
# producer-side suite holds the two rules together.
LAYOUT = Path("scripts") / "layout.toml"
ASK_ELSEWHERE_DECISION = json.dumps(
    {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": (
                "agent-team: this command waits for approval because the folder "
                "it runs from holds no regular scripts/layout.toml, so the "
                "plugin compared no engines the command would run. Run it from "
                "the project's top folder, or allow it to run those engines "
                "unchecked."
            ),
        }
    },
    separators=(",", ":"),
)

SANCTIONED_PREFIX = "python3 scripts/agent-team/handoff.py "

# No chaining, output redirection, or substitution metacharacter may appear
# on the command line.
FORBIDDEN_METACHARS = frozenset("$`;&|>()")

# Outside the canonical heredoc line, `<` is an input redirect from a
# caller-chosen file. `{` and the glob characters `*`, `?` and `[` may expand
# into an option after this check.
PLAIN_LINE_METACHARS = frozenset("<{*?[")

# Each of these moves a read or a write to a caller-chosen path: the first
# three on every subcommand, the last on view. argparse also accepts a prefix
# of a long option. The suite walks the engine's parser against this list.
PATH_OPTIONS = ("--file", "--schemas", "--layout", "--window-tiers")

# The record type that lifts a halt: a person's answer. Its append defers to
# the ordinary permission flow.
PERSON_RECORD_TYPE = "human-decision"
APPEND_SUBCOMMAND = "append"
# The tokens before the subcommand: the interpreter and the engine's path.
ENGINE_TOKENS = 2

# `<<` is a heredoc operator only when unquoted: a `<<'EOF'` inside a quoted
# argument is a literal string, and the lines after it are real commands. No
# substring test can tell the two apart, so only the canonical append line,
# matched whole with the quoted delimiter as its tail, counts as a heredoc.
HEREDOC_APPEND_LINE = re.compile(
    r"^python3 scripts/agent-team/handoff\.py append (?P<type>[A-Za-z0-9][A-Za-z0-9_-]*) "
    r"<<(?P<quote>['\"])(?P<delim>[A-Za-z_][A-Za-z0-9_]*)(?P=quote)$"
)


def body_ends_at_delimiter(body: str, delimiter: str) -> bool:
    """Report whether the heredoc body closes at its delimiter with nothing executable after it."""
    # Even a genuine heredoc runs any line after the closing delimiter.
    seen = False
    for line in body.split("\n"):
        if seen:
            if line.strip(" \t"):
                return False
        elif line == delimiter:
            seen = True
    return seen


def names_path_option(token: str) -> bool:
    """Report whether argparse could read the token as one of the path options."""
    # An ambiguous prefix counts too: the engine rejects it, and a prompt is
    # the cheaper error.
    name = token.partition("=")[0]
    return len(name) > len("--") and any(
        option.startswith(name) for option in PATH_OPTIONS
    )


def carries_a_persons_word(tokens: list[str]) -> bool:
    """Report whether the engine words name an append of a human-decision record."""
    # Options are skipped: each one before the subcommand is a path option,
    # which defers anyway. Case is ignored, as a case-blind file system would.
    words = [
        token.casefold()
        for token in tokens[ENGINE_TOKENS:]
        if not token.startswith("-")
    ]
    return words[:2] == [APPEND_SUBCOMMAND, PERSON_RECORD_TYPE]


def plain_line_is_sanctioned(line: str) -> bool:
    """Report whether a line without a heredoc keeps to the default paths and stdin, and appends no human decision."""
    if any(ch in PLAIN_LINE_METACHARS for ch in line):
        return False
    try:
        # The shell's own word splitting, so a quoted option is still read.
        tokens = shlex.split(line)
    except ValueError:
        return False
    if carries_a_persons_word(tokens):
        return False
    return not any(names_path_option(token) for token in tokens)


def is_sanctioned(command: str) -> bool:
    """Report whether the command is exclusively a handoff.py invocation."""
    first, _, rest = command.partition("\n")
    # The shell skips spaces and tabs before a command, and no other character.
    first = first.lstrip(" \t")
    if any(ch in FORBIDDEN_METACHARS for ch in first):
        return False
    if not first.startswith(SANCTIONED_PREFIX):
        return False
    if "<<" in first:
        match = HEREDOC_APPEND_LINE.match(first)
        if not match or match.group("type").casefold() == PERSON_RECORD_TYPE:
            return False
        return body_ends_at_delimiter(rest, match.group("delim"))
    return rest.strip() == "" and plain_line_is_sanctioned(first)


def plugin_root(hook_file: str) -> Path | None:
    """Return the plugin's root when the hook file sits in a plugin's hooks folder, or None in a project install."""
    # Not resolved: a link at .claude/hooks/ leaves the file in the project's
    # folder, and its parent's name stays the tool's.
    folder = Path(hook_file).absolute().parent
    if folder.name != PLUGIN_HOOK_FOLDER or folder.parent.name in PROJECT_TOOL_FOLDERS:
        return None
    return folder.parent


PLUGIN_ROOT = plugin_root(__file__)


def project_root(hook_file: str) -> Path:
    """Return the project a project install's hook file belongs to: the folder above its tool folder."""
    # Not resolved, as in plugin_root: a link at .claude/hooks/ still names
    # the project that registered the hook.
    return Path(hook_file).absolute().parent.parent.parent


PROJECT_ROOT = project_root(__file__)


def is_project_root(workdir: object, project: Path) -> bool:
    """Report whether the working directory is the project's top folder."""
    if not isinstance(workdir, str) or not workdir:
        return False
    try:
        return Path(workdir).samefile(project)
    except (OSError, ValueError):
        return False


class DeadlinePassedError(Exception):
    """The comparison ran past its deadline."""


def _expire(_signum: int, _frame: FrameType | None) -> None:
    raise DeadlinePassedError


@contextlib.contextmanager
def _deadline(seconds: float) -> Iterator[None]:
    """Raise DeadlinePassedError in the block once the seconds pass, where the platform offers a timer."""
    if not hasattr(signal, "setitimer"):
        yield
        return
    previous = signal.signal(signal.SIGALRM, _expire)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def _comparison(plugin: Path) -> ModuleType:
    """Import the plugin's comparison module from its hooks folder, ahead of every other place on the import path."""
    # The import system spells a module's file from an absolute path entry.
    folder = (plugin / PLUGIN_HOOK_FOLDER).resolve()
    # A module of the same name imported earlier, or found further down the
    # path, is not the plugin's: the one imported must come from its folder.
    sys.modules.pop(COMPARISON_MODULE, None)
    sys.path.insert(0, str(folder))
    try:
        module = importlib.import_module(COMPARISON_MODULE)
    finally:
        sys.path.remove(str(folder))
    if Path(module.__file__ or "") != folder / f"{COMPARISON_MODULE}.py":
        raise ImportError(f"{COMPARISON_MODULE} did not load from {folder}")
    return module


def enters_itself(workdir: object) -> bool:
    """Report whether the engine started in the working directory takes that directory for its project: its layout file is a regular file there."""
    # A regular file passes the engine's own test in its first folder, so the
    # engine enters the working directory. A link is refused even where the
    # engine would follow it: the hook reads no file a link points to.
    if not isinstance(workdir, str) or not workdir:
        return False
    try:
        return stat.S_ISREG(os.lstat(Path(workdir) / LAYOUT).st_mode)
    except (OSError, ValueError):
        return False


def copies_match(plugin: Path, workdir: object) -> bool:
    """Report whether the engines under the working directory match the plugin's list; raise when that cannot be told."""
    if not isinstance(workdir, str) or not workdir:
        return False
    # No exemption: a declared extension at a listed path is still a
    # changed engine for the approval.
    return not _comparison(plugin).differing(plugin, Path(workdir))


def _compared(plugin: Path, payload: dict[str, object]) -> str:
    """Return the allow decision over engines that match the plugin's list in the folder the engine enters, and an ask decision over any other answer."""
    if not enters_itself(payload.get("cwd")):
        return ASK_ELSEWHERE_DECISION
    try:
        with _deadline(COMPARISON_DEADLINE_S):
            matched = copies_match(plugin, payload.get("cwd"))
    except BaseException:  # noqa: BLE001 — a qualifying command over an unknown copy asks
        return ASK_DECISION
    return ALLOW_DECISION if matched else ASK_DECISION


def decide(payload_text: str, plugin: Path | None = PLUGIN_ROOT) -> str | None:
    """Return the decision for one hook payload, or None to defer; a project install approves at its top folder alone, a plugin after a comparison."""
    try:
        payload = json.loads(payload_text)
        tool = payload.get("tool_name")
        command = payload.get("tool_input", {}).get("command", "")
    except (json.JSONDecodeError, AttributeError):
        return None
    if tool != "Bash":
        return None
    if not isinstance(command, str) or not command:
        return None
    if not is_sanctioned(command):
        return None
    if plugin is not None:
        return _compared(plugin, payload)
    at_the_top = is_project_root(payload.get("cwd"), PROJECT_ROOT)
    return ALLOW_DECISION if at_the_top else None


def main() -> int:
    """Print the decision for the payload on stdin, or nothing to defer."""
    try:
        decision = decide(sys.stdin.read())
    except Exception:  # noqa: BLE001 — a backstop never breaks the permission chain; it defers
        return 0
    if decision is not None:
        print(decision)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
