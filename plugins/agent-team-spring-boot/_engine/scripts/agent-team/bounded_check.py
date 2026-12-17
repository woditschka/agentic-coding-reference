#!/usr/bin/env python3
"""Run one check of the project in its turn, with an end to every wait and every run.

  scripts/agent-team/bounded_check.py <project> <script> <verb> [argument ...]

The script is started with bash and gets the verb and its arguments. Its exit
code is returned, or one of two codes of this module: the check was not
started because another one runs, or it was stopped at its limit.
"""

import sys

# This check runs on an interpreter older than the code targets. Everything
# down to the exit stays within what such an interpreter parses and imports.
if sys.version_info < (3, 11):  # noqa: UP036  # pragma: no cover
    sys.stderr.write(
        "bounded_check.py: needs Python 3.11 or later, found "
        f"{sys.version.split()[0]} at {sys.executable}. "
        "Install Python 3.11 or later and put it first on the PATH.\n"
    )
    raise SystemExit(2)

import argparse
import fcntl
import os
import select
import signal
import subprocess
import threading
import time
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import FrameType

# Bytecode beside the engines is an entry the plugin's checksum list does not
# name, and a stale file can load in place of its source. The assignment sits
# in a block, which keeps the imports below it lint-clean.
if not sys.dont_write_bytecode:
    sys.dont_write_bytecode = True

# A load by path from another working directory has no entry for this
# directory on sys.path; the import below needs one.
if (_HERE := str(Path(__file__).resolve().parent)) not in sys.path:
    sys.path.insert(0, _HERE)

from project import LAYOUT, printable

# The sysexits code for a temporary failure: the same call works later.
NOT_STARTED_EXIT = 75
# The exit code the timeout command uses.
STOPPED_EXIT = 124
SIGNAL_EXIT_BASE = 128
ENDING_SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP, signal.SIGQUIT)

# Tells the script that its check was started here, so it runs the check
# and does not hand it over again.
STARTED = "AGENT_TEAM_CHECK_STARTED"
# The turns the checks above this one hold, as process:device:inode. The
# process is the check itself, which never outlives its turn.
TURNS_HELD = "AGENT_TEAM_TURNS_HELD"
# How long the check above this one may take to end, in seconds.
SHUTDOWN_ABOVE = "AGENT_TEAM_MAX_SHUTDOWN"
# Adds the turn to the list under the process id the check keeps.
WITH_TURN = f'export {TURNS_HELD}="${{{TURNS_HELD}:-}} $$:$1"; shift; exec bash "$@"'
TURN_NOTE = "check-turn"
TURN_NOTE_LIMIT = 200
# Verbs that change what every other check reads.
NEVER_BESIDE_OTHERS = frozenset({"apply-fixes", "clean"})

POLL_SECONDS = 0.05
OUTPUT_CHUNK = 65_536
# A pipe takes this much whole or not at all.
WRITE_CHUNK = select.PIPE_BUF
# How long one write may block when another process filled the pipe first.
WRITE_SECONDS = 0.5
# After a check ended: how long its output may stay open with nothing in it,
# how much of it is still read, and how long the caller may read nothing.
LAST_OUTPUT_SECONDS = 1.0
LAST_OUTPUT_LIMIT = 4 * 1_048_576
CALLER_PATIENCE_SECONDS = 5.0
MESSAGE_PATIENCE_SECONDS = 1.0


@dataclass(frozen=True, slots=True)
class Limits:
    """The times a project sets in its `[checks]` table, None where it wants no limit, and the checks that need no turn."""

    max_wait_for_other_check_seconds: float | None = 60
    max_duration_seconds: float | None = 900
    max_shutdown_seconds: float = 10
    can_run_beside_others: tuple[str, ...] = ()

    def needs_no_turn(self, verb: str) -> bool:
        """Return whether the project lets this check run beside others."""
        return verb in self.can_run_beside_others


class WriteBlockedError(Exception):
    """A write did not go through in its time."""


class _WriteAlarm:
    # A blocked write resumes after any signal whose handler returns, so this
    # one raises, and only while a write is under way.
    writing = False

    @classmethod
    def ring(cls, _number: int, _frame: FrameType | None) -> None:
        if cls.writing:
            raise WriteBlockedError


def write_some(target: int, data: bytes) -> int:
    """Write the start of the data and return how much went through, 0 when the target takes none in time."""
    signal.signal(signal.SIGALRM, _WriteAlarm.ring)
    try:
        _WriteAlarm.writing = True
        signal.setitimer(signal.ITIMER_REAL, WRITE_SECONDS, WRITE_SECONDS)
        return os.write(target, data[:WRITE_CHUNK])
    except (WriteBlockedError, BlockingIOError):
        return 0
    finally:
        _WriteAlarm.writing = False
        signal.setitimer(signal.ITIMER_REAL, 0)


def say(message: str) -> None:
    """Report one line about the run on stderr, unless nobody takes it in time."""
    left = f"bounded_check.py: {message}\n".encode(errors="replace")
    deadline = time.monotonic() + MESSAGE_PATIENCE_SECONDS
    while left and time.monotonic() < deadline:
        try:
            if select.select([], [2], [], POLL_SECONDS)[1]:
                left = left[write_some(2, left) :]
        except OSError:
            return


# --- The settings ---


def read_limits(root: Path, verb: str) -> Limits:
    """Return the project's limits for one check; an unusable value is named and its default holds."""
    try:
        with (root / LAYOUT).open("rb") as handle:
            layout = tomllib.load(handle)
    except FileNotFoundError:
        return Limits()
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        say(f"{LAYOUT} could not be read ({exc}), so the default limits hold.")
        return Limits()
    checks = _table(layout, "checks")
    durations = _table(checks, "max_duration_seconds", prefix="checks.")
    defaults = Limits()
    key = verb if verb in durations else "default"
    return Limits(
        _seconds_or_no_limit(
            checks,
            "max_wait_for_other_check_seconds",
            defaults.max_wait_for_other_check_seconds,
        ),
        _seconds_or_no_limit(
            durations,
            key,
            defaults.max_duration_seconds,
            prefix="checks.max_duration_seconds.",
        ),
        # A stop without a limit would be a run without an end.
        _seconds_or_no_limit(
            checks, "max_shutdown_seconds", defaults.max_shutdown_seconds
        )
        or defaults.max_shutdown_seconds,
        _verbs(checks, "can_run_beside_others"),
    )


def _table(
    parent: Mapping[str, object], key: str, *, prefix: str = ""
) -> Mapping[str, object]:
    value = parent.get(key, {})
    if isinstance(value, dict):
        return value
    say(f"{prefix}{key} in {LAYOUT} is not a table, so its defaults hold.")
    return {}


def _seconds_or_no_limit(
    table: Mapping[str, object],
    key: str,
    default: float | None,
    *,
    prefix: str = "checks.",
) -> float | None:
    value = table.get(key, default)
    if value is None or value is default:
        return default
    if isinstance(value, bool) or not isinstance(value, int | float) or not value >= 0:
        say(
            f"{prefix}{printable(key)} in {LAYOUT} is not a number of seconds, "
            f"so the default of {default:g} holds."
        )
        return default
    # Zero is the project's word for no limit, and so is a time no timer takes.
    return float(value) if 0 < value <= threading.TIMEOUT_MAX else None


def _verbs(table: Mapping[str, object], key: str) -> tuple[str, ...]:
    value = table.get(key, [])
    if not isinstance(value, list) or not all(isinstance(verb, str) for verb in value):
        say(f"checks.{key} in {LAYOUT} is not a list of names, so every check waits.")
        return ()
    for verb in sorted(NEVER_BESIDE_OTHERS.intersection(value)):
        say(f"checks.{key} in {LAYOUT} names {verb}, which always takes a turn.")
    return tuple(verb for verb in value if verb not in NEVER_BESIDE_OTHERS)


# --- The end from outside ---


class EndRequest:
    """The signal by which the program that started this one asked it to end, if any did."""

    def __init__(self) -> None:
        """Note the ending signals from now on, leaving alone those the caller ignores."""
        self.signal_number: int | None = None
        for each in ENDING_SIGNALS:
            if signal.getsignal(each) is not signal.SIG_IGN:
                signal.signal(each, self._note)

    def _note(self, number: int, _frame: FrameType | None) -> None:
        # Only noted, never raised: the run acts on it where it can still
        # stop the check, whatever it was doing when the signal came.
        self.signal_number = number

    @property
    def received(self) -> bool:
        """Return whether the run was asked to end."""
        return self.signal_number is not None


# --- The turn ---


class Turn:
    """The right to run a check in one project, held through a lock the operating system ends with this process."""

    def __init__(self, root: Path) -> None:
        """Open the project's directory, which carries the lock: no cleanup removes it."""
        self.root = root
        facts = root.stat()
        self.place = f"{facts.st_dev}:{facts.st_ino}"
        self._directory: int | None = None
        try:
            # No child inherits the descriptor, so none can keep the turn.
            self._directory = os.open(root, os.O_RDONLY)
        except OSError as exc:
            say(f"{root} could not be opened ({exc}), so the check runs unlocked.")

    def held_above(self) -> bool:
        """Return whether a check that still runs above this process holds this project's turn."""
        for mark in os.environ.get(TURNS_HELD, "").split():
            check, _, place = mark.partition(":")
            if place == self.place and check.isdecimal() and _is_alive(int(check)):
                return True
        return False

    def take(self, verb: str, max_wait: float | None, end: EndRequest) -> bool:
        """Wait for the turn; return False when another check still runs at the limit or the run was asked to end."""
        if self._directory is None:
            return True
        deadline = _deadline(max_wait)
        announced = False
        while not end.received:
            try:
                fcntl.flock(self._directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    say(f"{self._running()}, so {verb} was not started. Call it again.")
                    return False
                if not announced:
                    say(f"{self._running()}; {verb} waits for it.")
                    announced = True
                time.sleep(POLL_SECONDS)
            except OSError as exc:
                say(f"no lock on {self.root} ({exc}), so the check runs anyway.")
                return True
            else:
                self._note(verb)
                return True
        return False

    def release(self) -> None:
        """End the turn, so the next check can start."""
        if self._directory is not None:
            os.close(self._directory)

    def _note(self, verb: str) -> None:
        # The note only informs a waiting check, so a failure to write it
        # changes nothing. A linked folder belongs to somebody else.
        folder = self.root / ".scratch"
        try:
            folder.mkdir(exist_ok=True)
            if folder.is_symlink():
                return
            started = time.strftime("%H:%M:%S")
            flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
            # Opened without waiting: a pipe at this path has no reader.
            note = os.open(folder / TURN_NOTE, flags | os.O_NONBLOCK, 0o600)
            try:
                os.write(note, f"{verb} is running since {started}".encode())
            finally:
                os.close(note)
        except OSError:
            return

    def _running(self) -> str:
        try:
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            note = os.open(self.root / ".scratch" / TURN_NOTE, flags)
            try:
                text = os.read(note, TURN_NOTE_LIMIT).decode(errors="replace")
            finally:
                os.close(note)
        except OSError:
            text = ""
        return printable(text) or "another check is running"


def _is_alive(process: int) -> bool:
    try:
        os.kill(process, 0)
    except (ProcessLookupError, OverflowError):
        return False
    except PermissionError:
        return True
    return True


def _deadline(seconds: float | None) -> float:
    return float("inf") if seconds is None else time.monotonic() + seconds


# --- The output ---


class Relay:
    """The way of a check's output to the caller, which never blocks this process."""

    def __init__(self, routes: Mapping[int, int]) -> None:
        """Take the output descriptors of the check, each with the caller's descriptor it goes to."""
        self._routes = dict(routes)
        self._pending = dict.fromkeys(routes, b"")
        self._unread: set[int] = set()

    @property
    def open(self) -> bool:
        """Return whether the check, or a process it left behind, can still write."""
        return bool(self._routes)

    @property
    def undelivered(self) -> bool:
        """Return whether the caller has yet to read output already taken from the check."""
        return any(self._pending.values())

    def step(self) -> int:
        """Wait a moment for something to move, move it, and return how many bytes were read or delivered."""
        sources = [s for s in self._routes if not self._pending[s]]
        targets = {self._routes[s]: s for s in self._routes if self._pending[s]}
        if not self._routes:
            time.sleep(POLL_SECONDS)
            return 0
        readable, writable, _ = select.select(sources, list(targets), [], POLL_SECONDS)
        moved = sum(self._deliver(targets[target], target) for target in writable)
        return moved + sum(self._read(source) for source in readable)

    def _read(self, source: int) -> int:
        chunk = os.read(source, OUTPUT_CHUNK)
        if not chunk:
            del self._routes[source]
        elif source not in self._unread:
            self._pending[source] = chunk
        return len(chunk)

    def _deliver(self, source: int, target: int) -> int:
        try:
            sent = write_some(target, self._pending[source])
        except OSError:
            # The caller closed its end. The check goes on, and is read on:
            # a full pipe would stop it.
            self._unread.add(source)
            self._pending[source] = b""
            return 0
        self._pending[source] = self._pending[source][sent:]
        if not sent:
            time.sleep(POLL_SECONDS)
        return sent

    def finish(self, end: EndRequest) -> None:
        """Deliver the last output of an ended check, as long as the caller goes on reading."""
        closes_by = time.monotonic() + LAST_OUTPUT_SECONDS
        patience = _deadline(CALLER_PATIENCE_SECONDS)
        moved_in_all = 0
        while self.open and not end.received and moved_in_all < LAST_OUTPUT_LIMIT:
            moved = self.step()
            moved_in_all += moved
            if moved:
                patience = _deadline(CALLER_PATIENCE_SECONDS)
            elif self.undelivered:
                if time.monotonic() >= patience:
                    say("the last output was dropped, since nobody read it.")
                    return
            elif time.monotonic() >= closes_by:
                # Only a process the check left behind holds the output open.
                return


# --- The run ---


class Check:
    """One check in a process group of its own."""

    def __init__(self, command: list[str], turn: Turn, limits: Limits) -> None:
        """Start the command with bash in the project, without input."""
        marked = ["-c", WITH_TURN, "bash", turn.place, *command]
        self._max_shutdown = limits.max_shutdown_seconds
        self._process = subprocess.Popen(
            ["bash", *(command if limits.needs_no_turn(command[1]) else marked)],
            cwd=turn.root,
            env={
                **os.environ,
                STARTED: "1",
                SHUTDOWN_ABOVE: str(limits.max_shutdown_seconds),
            },
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            # One pipe keeps the order of the two where the caller has one.
            stderr=subprocess.STDOUT if _same_target() else subprocess.PIPE,
            start_new_session=True,
        )
        pipes = ((self._process.stdout, 1), (self._process.stderr, 2))
        self.output = Relay({pipe.fileno(): fd for pipe, fd in pipes if pipe})

    def wait(self, max_duration: float | None, end: EndRequest) -> int | None:
        """Return the check's exit code, or None when it ran to its limit or the run was asked to end."""
        deadline = _deadline(max_duration)
        while (code := self._process.poll()) is None:
            if end.received or time.monotonic() >= deadline:
                return None
            self.output.step()
        return code if code >= 0 else SIGNAL_EXIT_BASE - code

    def stop(self) -> None:
        """Ask every process of the check to end, and kill those left at the limit."""
        self._signal(signal.SIGTERM)
        deadline = _deadline(self._max_shutdown)
        while self._exists() and time.monotonic() < deadline:
            self.output.step()
        self._signal(signal.SIGKILL)

    def _exists(self) -> bool:
        # An ended leader counts as a member of its group until it is collected.
        self._process.poll()
        return self._signal(0)

    def _signal(self, number: int) -> bool:
        try:
            os.killpg(self._process.pid, number)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True


def _same_target() -> bool:
    return os.path.samestat(os.fstat(1), os.fstat(2))


def run_bounded(command: list[str], turn: Turn, limits: Limits, end: EndRequest) -> int:
    """Run one check in its turn and return its exit code, or the code for why it has none."""
    verb = command[1]
    if not limits.needs_no_turn(verb) and not turn.take(
        verb, limits.max_wait_for_other_check_seconds, end
    ):
        return _outside_end(verb, end) if end.received else NOT_STARTED_EXIT
    check = Check(command, turn, limits)
    code = check.wait(limits.max_duration_seconds, end)
    if code is None:
        check.stop()
    # The next check starts now, however long the caller takes to read.
    turn.release()
    check.output.finish(end)
    if code is not None:
        return code
    if end.received:
        return _outside_end(verb, end)
    say(
        f"{verb} was stopped after {limits.max_duration_seconds:g} seconds, so it "
        f"has no result. The limit is set under checks.max_duration_seconds in {LAYOUT}."
    )
    return STOPPED_EXIT


def _outside_end(verb: str, end: EndRequest) -> int:
    say(f"{verb} was ended from outside, so it has no result.")
    return SIGNAL_EXIT_BASE + (end.signal_number or 0)


# --- The command ---


def _within_the_stop_above(limits: Limits) -> Limits:
    # A check above is stopped at the same moment. This one must be done
    # first, or it is killed before it has ended its own processes.
    try:
        above = float(os.environ.get(SHUTDOWN_ABOVE, "inf"))
    except ValueError:
        return limits
    return replace(
        limits, max_shutdown_seconds=min(limits.max_shutdown_seconds, above / 2)
    )


def _open_standard_streams() -> None:
    # A caller may close one. The next file opened would take its number and
    # receive what is meant for the caller.
    for standard in range(3):
        try:
            os.fstat(standard)
        except OSError:
            os.open(os.devnull, os.O_RDWR)


def main(argv: list[str] | None = None) -> int:
    """Run one check from the command line and return its exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("project", help="the directory the check runs in")
    parser.add_argument("script", help="the bash script that holds the checks")
    parser.add_argument("verb", help="the check to run")
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    _open_standard_streams()
    args = parser.parse_args(argv)
    root = Path(args.project).resolve()
    command = [str(Path(args.script).resolve()), args.verb, *args.arguments]
    turn = Turn(root)
    if turn.held_above():
        # A check that starts another one holds the turn, the limit and the
        # process group for both.
        inner = subprocess.run(
            ["bash", *command], cwd=root, env={**os.environ, STARTED: "1"}, check=False
        )
        return inner.returncode
    limits = _within_the_stop_above(read_limits(root, args.verb))
    return run_bounded(command, turn, limits, EndRequest())


if __name__ == "__main__":
    raise SystemExit(main())
