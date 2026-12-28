"""Aggregate the battery's step verdicts and run its render-and-compare core."""

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from verify_harness.text import ROOT, SCRATCH

SHOWN_FAILURE_LINES = 40
SHEBANG_PROBE_BYTES = 120
# The per-checkout folder of step times, one JSON file per run; git ignores it.
TIMES_DIR = SCRATCH / "battery-times"
TIMES_FILE_MODE = 0o644
SECONDS_DIGITS = 3
# A step that took at least this long says so when it ends, and is listed in
# the summary; the rest would only be noise.
SHOWN_STEP_SECONDS = 1.0


@dataclass(slots=True)
class SuiteTimes:
    """The suite jobs one step ran: each job's time, and the time the step waited for them."""

    jobs: list[tuple[str, float, bool]] = field(default_factory=list)
    wall: float = 0.0

    def work(self) -> float:
        """Return the jobs' times added up: what the step would take one job after the other."""
        return sum(seconds for _, seconds, _ in self.jobs)


class Battery:
    """Collect one run's step verdicts: notes and passes to stdout, failures to stderr."""

    def __init__(
        self,
        *,
        quick: bool,
        strict: bool = False,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Start a run: quick skips the guarded steps, strict fails on a missing tool."""
        self.quick = quick
        self.strict = strict
        self.failed = False
        self._clock = clock
        self._open_step: tuple[str, float] | None = None
        self._step_seconds: list[tuple[str, float]] = []
        self._suite_runs: dict[str, SuiteTimes] = {}

    def note(self, title: str) -> None:
        """Print a step header and start the step's time."""
        # A step has no closing call of its own: it ends where the next header
        # starts, or where the run reads the times.
        now = self._clock()
        self._close_step(now)
        self._open_step = (title, now)
        print(f"== {title} ==")

    def _close_step(self, now: float) -> None:
        if self._open_step is not None:
            title, started = self._open_step
            seconds = now - started
            self._step_seconds.append((title, seconds))
            self._open_step = None
            if seconds >= SHOWN_STEP_SECONDS:
                # Printed as the step ends, so a run in progress shows where
                # its time went without waiting for the summary.
                print(f"  took {seconds:.1f}s")

    def step_seconds(self) -> list[tuple[str, float]]:
        """Return each step's title and wall seconds, in run order."""
        if self._open_step is not None:
            self._close_step(self._clock())
        return list(self._step_seconds)

    def add_suite_times(
        self, jobs: Sequence[tuple[str, float, bool]], wall: float
    ) -> None:
        """Add one suite run to the open step: each job's label, seconds and whether it ran beside others."""
        title = self._open_step[0] if self._open_step is not None else ""
        times = self._suite_runs.setdefault(title, SuiteTimes())
        times.jobs.extend(jobs)
        times.wall += wall

    def suite_times(self) -> dict[str, "SuiteTimes"]:
        """Return the suite runs of each step that had any, by step title."""
        return dict(self._suite_runs)

    def fail(self, message: str) -> None:
        """Record and print one failure."""
        print(f"FAIL: {message}", file=sys.stderr)
        self.failed = True

    def show_fail(self, output: str) -> None:
        """Print the tail of a failed sub-suite's output with the passing noise dropped."""
        lines = [line for line in output.splitlines() if not line.startswith("ok")]
        for line in lines[-SHOWN_FAILURE_LINES:]:
            print(f"    {line}", file=sys.stderr)

    def skip(self, message: str) -> None:
        """Print a step's skip line."""
        print(f"  SKIP ({message})")

    def record_pass(self, message: str) -> None:
        """Print a step's pass line."""
        print(f"  {message}")

    def report(self, problems: list[str], pass_line: str) -> None:
        """Fail once per problem, or print the pass line when there is none."""
        for problem in problems:
            self.fail(problem)
        if not problems:
            self.record_pass(pass_line)

    def run_suite(
        self,
        label: str,
        script: str,
        skip_re: str | None = None,
        skip_label: str | None = None,
    ) -> None:
        """Run a battery sub-suite, aggregating its failure like every step."""
        runner = [sys.executable] if script.endswith(".py") else ["bash"]
        self.note(label)
        if self.quick:
            self.skip("--quick: inputs proven untouched by the guard")
            return
        result = subprocess.run(
            [*runner, str(ROOT / script)],
            capture_output=True,
            text=True,
            cwd=ROOT,
            check=False,
        )
        output = result.stdout + result.stderr
        if result.returncode != 0:
            self.fail(f"{script} did not pass:")
            self.show_fail(output)
        elif skip_re and re.search(skip_re, output, re.MULTILINE):
            self.record_pass(skip_label or "skip")
        else:
            self.record_pass("pass")


def run_record(
    b: Battery, *, started: datetime, commit: str, dirty: bool
) -> dict[str, object]:
    """Build the record of one finished run: its start, its tree, the verdict, each step's seconds."""
    steps = b.step_seconds()
    return {
        "started": started.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "dirty": dirty,
        "mode": "quick" if b.quick else "full",
        "strict": b.strict,
        "verdict": "fail" if b.failed else "pass",
        "seconds": round(sum(seconds for _, seconds in steps), SECONDS_DIGITS),
        "steps": [[title, round(seconds, SECONDS_DIGITS)] for title, seconds in steps],
        "suites": {
            title: {
                "wall": round(times.wall, SECONDS_DIGITS),
                "work": round(times.work(), SECONDS_DIGITS),
                "jobs": [
                    [label, round(seconds, SECONDS_DIGITS), parallel]
                    for label, seconds, parallel in times.jobs
                ],
            }
            for title, times in b.suite_times().items()
        },
    }


def run_file_name(started: datetime, pid: int) -> str:
    """Name a run's file by its start time and process, so two runs never share one."""
    return f"{started.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ')}-{pid}.json"


def write_run(folder: Path, name: str, record: dict[str, object]) -> Path:
    """Write one run's record as its own new file and return the path."""
    # Each run owns its file, so no two runs write to one. The file is created
    # exclusively: an existing name, or a link at it, is refused, never
    # overwritten or followed. A link in place of the folder is refused too,
    # so the file never lands outside the checkout.
    for place in (folder.parent, folder):
        if place.is_symlink():
            raise OSError(f"{place} is a link; the run's times are written to a folder")
        place.mkdir(exist_ok=True)
    path = folder / name
    data = json.dumps(record, indent=1) + "\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(path, flags, TIMES_FILE_MODE)
    try:
        os.write(fd, data.encode("utf-8"))
    finally:
        os.close(fd)
    return path


def head_commit() -> str:
    """Return the commit the checkout is on, or an empty string before the first commit."""
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )
    return result.stdout.strip()


def git_status(*paths: str) -> str:
    """Return the porcelain status of the given paths, every untracked file named."""
    # The option holds whatever status.showUntrackedFiles says.
    result = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", "--", *paths],
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=True,
    )
    return result.stdout


def _shebang_interpreter(path: Path) -> bytes:
    """Return the interpreter name a file's shebang resolves to, or b"" without one."""
    try:
        with path.open("rb") as handle:
            first = handle.readline(SHEBANG_PROBE_BYTES).rstrip()
    except OSError:
        return b""
    if not first.startswith(b"#!"):
        return b""
    tokens = first[2:].split()
    interpreter = tokens[0].rsplit(b"/", 1)[-1] if tokens else b""
    if interpreter == b"env" and len(tokens) > 1:
        interpreter = tokens[1]
    return interpreter


def shell_scripts(base: Path) -> Iterator[Path]:
    """Yield every shell script under base: *.sh plus extensionless sh or bash commands."""
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix == ".sh" or (
            not path.suffix and _shebang_interpreter(path) in (b"sh", b"bash")
        ):
            yield path


@dataclass(frozen=True, slots=True)
class RenderCheck:
    """One deterministic render whose tracked paths must come back unchanged."""

    paths: tuple[str, ...]
    command: tuple[str, ...]
    changed_message: str
    fix_message: str


def check_render_faithful(
    b: Battery,
    render: RenderCheck,
    on_result: Callable[[subprocess.CompletedProcess[str]], None] | None = None,
) -> bool:
    """Run a render between two status snapshots and fail on any change it introduced."""
    before = git_status(*render.paths)
    result = subprocess.run(
        list(render.command), capture_output=True, text=True, cwd=ROOT, check=False
    )
    if on_result:
        on_result(result)
    after = git_status(*render.paths)
    if before == after:
        return True
    before_set, after_set = set(before.splitlines()), set(after.splitlines())
    detail = [
        *(f"  < {line}" for line in sorted(before_set - after_set)),
        *(f"  > {line}" for line in sorted(after_set - before_set)),
        render.fix_message,
    ]
    b.fail(render.changed_message + "\n" + "\n".join(detail))
    return False
