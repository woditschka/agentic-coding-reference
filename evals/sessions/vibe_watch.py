"""Follow the journals of a running Vibe session and keep each finished request.

Vibe removes a session's older journal files while it runs. The watch holds
each file open from the poll that first sees it, so a file removed later is
still read to its end. A session can write its own store, so the watch reads
regular files alone, holds a bounded number of them, and drops a line past a
length no real journal reaches. Stdlib-only.
"""

import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Self

from sessions.session_records import open_regular, parsed, plain_directory
from sessions.vibe_sessions import JournalScan, journal_files

POLL_SECONDS = 1.0
READ_BYTES = 1 << 20
# One poll reads at most this much of one file, so it ends while a session writes.
MAX_POLL_BYTES = 1 << 26
# The longest journal line of a recorded run held 0.6 MB.
MAX_LINE_BYTES = 1 << 24
# A recorded run held up to 40 sessions with two journal files each.
MAX_FOLLOWED_FILES = 512
# How long the session's end waits for the last poll.
LAST_POLL_SECONDS = 30.0
# The three record kinds a request is read from all carry one of these.
REQUEST_MARKS = (b'"action_intent"', b'"action_result"', b'"core_input"')


@dataclass(slots=True)
class _Follow:
    """One journal file held open, and the parts of a line it has not ended yet."""

    handle: BinaryIO
    parts: list[bytes] = field(default_factory=list)
    held: int = 0
    # Set while a line past the length bound runs: its rest is dropped too.
    dropping: bool = False

    def new_lines(self) -> Iterator[bytes]:
        """Yield each line the file has ended since the last read, up to the poll's bound."""
        read = 0
        while read < MAX_POLL_BYTES and (chunk := self.handle.read(READ_BYTES)):
            read += len(chunk)
            *ended, rest = chunk.split(b"\n")
            for piece in ended:
                line = self._ended(piece)
                if line is not None:
                    yield line
            self._hold(rest)

    def _hold(self, piece: bytes) -> None:
        """Keep a piece of a line that has not ended, unless the line passes the bound."""
        if self.dropping:
            return
        self.parts.append(piece)
        self.held += len(piece)
        if self.held > MAX_LINE_BYTES:
            self.parts, self.held, self.dropping = [], 0, True

    def _ended(self, piece: bytes) -> bytes | None:
        """Return the line a piece ends; None for a line that passed the bound."""
        self._hold(piece)
        line = None if self.dropping else b"".join(self.parts)
        self.parts, self.held, self.dropping = [], 0, False
        return line


class JournalWatch:
    """Poll the journals of one run's sessions and append each finished request to a file."""

    def __init__(self, find_store: Callable[[], Path | None], out: Path) -> None:
        """Watch the store `find_store` names once the run has one, writing to `out`."""
        self._find_store = find_store
        self._out = out
        self._store: Path | None = None
        self._follows: dict[Path, _Follow] = {}
        self._scans: dict[str, JournalScan] = {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def __enter__(self) -> Self:
        """Start polling."""
        self._out.unlink(missing_ok=True)
        self._thread.start()
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        """Poll once more and stop; a last poll that does not end is left behind."""
        self._stop.set()
        self._thread.join(LAST_POLL_SECONDS)

    def _run(self) -> None:
        try:
            while not self._stop.wait(POLL_SECONDS):
                self.poll()
            self.poll()
        except Exception:  # noqa: BLE001 — a watch that breaks leaves the run to the store's own records
            self._out.unlink(missing_ok=True)
        finally:
            for follow in self._follows.values():
                follow.handle.close()

    def poll(self) -> None:
        """Read what every journal file has gained, the files of a session in the order Vibe wrote them."""
        self._store = self._store or self._find_store()
        if self._store is None:
            return
        self._hold_new_files(self._store)
        lines: list[str] = []
        for path in sorted(self._follows):
            # A journal file sits at <session>/journal/<sequence>.jsonl.
            session = path.parent.parent.name
            scan = self._scans.setdefault(session, JournalScan(session))
            read = 0
            for line in self._follows[path].new_lines():
                read += 1
                lines.extend(_request_lines(scan, line))
            if not read and not path.exists():
                self._follows.pop(path).handle.close()
        if lines:
            with self._out.open("a", encoding="utf-8") as out:
                out.writelines(lines)

    def _hold_new_files(self, store: Path) -> None:
        """Open each journal file the store has gained."""
        for session_dir in store.iterdir():
            if not plain_directory(session_dir):
                continue
            for path in journal_files(session_dir):
                if path in self._follows:
                    continue
                if len(self._follows) >= MAX_FOLLOWED_FILES:
                    raise ValueError(f"more than {MAX_FOLLOWED_FILES} journal files")
                handle = open_regular(path)
                if handle is not None:
                    self._follows[path] = _Follow(handle)


def _request_lines(scan: JournalScan, line: bytes) -> Iterator[str]:
    """Yield the output line of the request a journal line completes, when it completes one."""
    if not any(mark in line for mark in REQUEST_MARKS):
        return
    record = parsed(line.decode("utf-8", errors="replace"))
    request = scan.take(record) if isinstance(record, dict) else None
    if request is not None:
        yield request.as_line()
