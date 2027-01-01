"""Read the record files a session wrote into its tool's store.

A session can write its own store, so a file is read only when it is a
regular file within a size bound, and a line or a file that does not parse
is skipped. Stdlib-only.
"""

import datetime
import json
import os
import stat
from collections.abc import Iterator
from pathlib import Path
from typing import Any, BinaryIO

MAX_RECORD_FILE_BYTES = 1 << 28
MILLISECONDS = 1000.0
# No run reaches a count this large; a larger one is not a count.
MAX_COUNT = 10**12
# The clock readings a record may state: the years 2000 to 3000.
EARLIEST_CLOCK_SECONDS = 946_684_800
LATEST_CLOCK_SECONDS = 32_503_680_000


def open_regular(path: Path, max_bytes: int = MAX_RECORD_FILE_BYTES) -> BinaryIO | None:
    """Open a regular file within a size bound for reading; None for any other path."""
    # Without O_NONBLOCK the open of a pipe waits for a writer. The file is
    # judged after the open, so no other file can take its place in between.
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    status = os.fstat(descriptor)
    if not stat.S_ISREG(status.st_mode) or status.st_size > max_bytes:
        os.close(descriptor)
        return None
    return os.fdopen(descriptor, "rb")


def plain_directory(path: Path) -> bool:
    """Report whether a path is a directory itself, a link to one not counted."""
    return path.is_dir() and not path.is_symlink()


def parsed(text: str) -> Any:  # noqa: ANN401 — the parse boundary yields any JSON value
    """Parse one JSON text; None when it does not parse."""
    try:
        return json.loads(text)
    # Deeply nested JSON exhausts the parser's recursion.
    except (ValueError, RecursionError):
        return None


def object_lines(path: Path) -> Iterator[dict[str, Any]]:
    """Yield each JSON object line of a record file."""
    handle = open_regular(path)
    if handle is None:
        return
    try:
        with handle:
            for line in handle:
                record = parsed(line.decode("utf-8", errors="replace"))
                if isinstance(record, dict):
                    yield record
    except OSError:
        return


def json_file(path: Path, max_bytes: int = MAX_RECORD_FILE_BYTES) -> Any:  # noqa: ANN401 — the parse boundary yields any JSON value
    """Return the JSON value a record file holds; None when it does not read."""
    handle = open_regular(path, max_bytes)
    if handle is None:
        return None
    try:
        with handle:
            return parsed(handle.read().decode("utf-8", errors="replace"))
    except OSError:
        return None


def clock_seconds(stamp: object) -> float | None:
    """Read an ISO time with an offset as seconds since the epoch; None for any other value."""
    if not isinstance(stamp, str):
        return None
    try:
        moment = datetime.datetime.fromisoformat(stamp)
        seconds = moment.timestamp() if moment.tzinfo is not None else None
    except (ValueError, OverflowError):
        return None
    if seconds is None or not EARLIEST_CLOCK_SECONDS <= seconds <= LATEST_CLOCK_SECONDS:
        return None
    return seconds


def clock_milliseconds(stamp: object) -> int | None:
    """Read a count of milliseconds since the epoch; None for any other value."""
    if not isinstance(stamp, int) or isinstance(stamp, bool):
        return None
    if not EARLIEST_CLOCK_SECONDS * 1000 <= stamp <= LATEST_CLOCK_SECONDS * 1000:
        return None
    return stamp


def count(value: object) -> int:
    """Read a token count; zero for a value that is none."""
    if (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= MAX_COUNT
    ):
        return value
    return 0


def word(value: object) -> str | None:
    """Return a JSON string as it is, and any other value as None."""
    # A list or an object cannot be looked up in a set of names.
    return value if isinstance(value, str) else None


def mapping(value: object) -> dict[str, Any]:
    """Return a JSON object as it is, and any other value as an empty one."""
    return value if isinstance(value, dict) else {}
