#!/usr/bin/env python3
"""Say what a command does while it does it, and keep the full output in a log."""

import json
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

HEARTBEAT_S = 15
SHOWN_WIDTH = 160
TAIL_LINES = 12
ACTION = ">> "
MINUTE_S = 60


class StepError(Exception):
    """A step that failed, phrased for the operator."""


def printable(text: str) -> str:
    """Reduce text to printable ASCII, because the VM may have written it."""
    return "".join(c if " " <= c <= "~" else "?" for c in text)[:SHOWN_WIDTH]


def clock(seconds: float) -> str:
    """Write a duration as minutes and seconds."""
    return f"{int(seconds) // MINUTE_S}:{int(seconds) % MINUTE_S:02d}"


class Narrator:
    """The voice of one command: numbered steps, the action under way, and a sign of life."""

    def __init__(self, log: Path, durations: Path) -> None:
        """Open the command's log and read how long each step usually takes."""
        log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.log_path = log
        self._log = log.open("a", encoding="utf-8")
        self._durations = durations
        self._action = ""
        self._since = time.monotonic()
        self._tail: list[str] = []
        self.failures: list[str] = []
        self.passes = 0

    def close(self) -> None:
        """Close the command's log."""
        self._log.close()

    def say(self, text: str) -> None:
        """Print one line of the command's own words."""
        print(text, flush=True)
        print(text, file=self._log, flush=True)

    def action(self, text: str) -> None:
        """Announce the next action."""
        self._action, self._since = text, time.monotonic()
        self.say(f"  {text} ...")

    def line(self, raw: str) -> None:
        """Take one line of a program's output: an action, a check's result, or log text."""
        text = printable(raw.rstrip("\n"))
        if text.startswith(ACTION):
            self.action(text.removeprefix(ACTION))
        elif text.startswith("PASS "):
            self.passes += 1
            print(text, file=self._log, flush=True)
        elif text.startswith(("FAIL ", "NOTE ")):
            if text.startswith("FAIL "):
                self.failures.append(text.removeprefix("FAIL "))
            self.say(f"    {text}")
        else:
            self._tail = [*self._tail, text][-TAIL_LINES:]
            print(text, file=self._log, flush=True)

    @contextmanager
    def step(self, title: str) -> Iterator[None]:
        """Run one step with its usual time, a sign of life, and its own tail on failure."""
        past = self._read_durations()
        usual = f" (usually {clock(past[title])})" if title in past else ""
        self.say(f"\n{title}{usual}")
        started, self._tail = time.monotonic(), []
        self._action, self._since = title, started
        done = threading.Event()
        beat = threading.Thread(target=self._beat, args=(done,), daemon=True)
        beat.start()
        try:
            yield
        except BaseException:
            self.say(f"  stopped after {clock(time.monotonic() - started)}")
            for text in self._tail:
                self.say(f"    | {text}")
            self.say(f"  full log: {self.log_path}")
            raise
        finally:
            done.set()
            beat.join()
        took = time.monotonic() - started
        self.say(f"  done in {clock(took)}")
        self._durations.write_text(json.dumps({**past, title: round(took)}), "utf-8")

    def _beat(self, done: threading.Event) -> None:
        while not done.wait(HEARTBEAT_S):
            waited = clock(time.monotonic() - self._since)
            print(f"    still at it after {waited}: {self._action}", flush=True)

    def _read_durations(self) -> dict[str, float]:
        try:
            held = json.loads(self._durations.read_text("utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(held, dict):
            return {}
        return {str(k): v for k, v in held.items() if isinstance(v, int | float)}


def confirmed(question: str) -> bool:
    """Ask a yes-or-no question on the terminal. Without a terminal the answer is no."""
    if not sys.stdin.isatty():
        print(f"{question} No terminal to ask on, so: no.")
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")
