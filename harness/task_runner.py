"""Run tasks, each in order or beside the others, time every one, and report each as it finishes.

A task is a label, a call that does the work, and whether it may run beside
others. The serial tasks run in the order given, never two at once; the
others run beside that chain and beside each other, as many at once as the
workers allow. The run returns every task's result and seconds in the order
the tasks were given, whatever finished first.

`report` is called once for each finished task, on the thread that called
`run`, as the task finishes while the run goes on. `work` and the clock run
on other threads; a caller's printing and counting in `report` need no lock.

A run ends early in one of three ways.

- A task raises. The run ends with that error; a later error is dropped.
- The calling thread is interrupted, or `report` raises. The run ends with
  that error.
- The caller sets `ended`, the event it handed in. The run ends without an
  error and returns the tasks that finished, reporting the last of them
  once all have stopped. An event serves one run.

In each case no further task starts, the serial chain stops after the task
it is in, and the tasks already running finish before `run` is left. The
run sets `ended` itself in the first two cases, so work that can stop
early reads it. After an error, what `report` was given is what the caller
keeps.

Stdlib only. The battery's suite runner turns a suite process into a task;
the ledger replay hands in one task per ledger. Tested by
tests/test_task_runner.py.
"""

import os
import queue
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Generic, TypeVar

# Sets the number of tasks run at once; 1 runs every task after the one
# before. The battery and the ledger replay read the same variable.
WORKERS_VAR = "VERIFY_HARNESS_WORKERS"
# The longest value of the workers variable that is read as a number.
MAX_WORKER_DIGITS = 4

Result = TypeVar("Result")


@dataclass(frozen=True, slots=True)
class Task(Generic[Result]):
    """One piece of work: its label, the call that does it, and whether it may run beside others."""

    label: str
    work: Callable[[], Result]
    parallel: bool


@dataclass(frozen=True, slots=True)
class FinishedTask(Generic[Result]):
    """A task that ran to its end: its place among the tasks given, what it returned and how long it took."""

    position: int
    task: Task[Result]
    result: Result
    seconds: float


@dataclass(frozen=True, slots=True)
class RunResult(Generic[Result]):
    """A run that was left without an error: its finished tasks in the order given, and its seconds from start to end."""

    finished: tuple[FinishedTask[Result], ...]
    seconds: float


class _NotStarted:
    """What a worker hands over in place of a task it left because the run had ended."""


# What a worker hands to the calling thread for one task.
_Outcome = FinishedTask[Result] | BaseException | _NotStarted
_Report = Callable[[FinishedTask[Result]], None]


def worker_count(environ: Mapping[str, str] = os.environ) -> int:
    """Return the tasks run at once: the variable's positive number, else the core count."""
    raw = environ.get(WORKERS_VAR, "")
    plain = raw.isascii() and raw.isdigit() and len(raw) <= MAX_WORKER_DIGITS
    if plain and int(raw) > 0:
        return int(raw)
    return os.cpu_count() or 1


def _collect_outcomes(
    outcomes: "queue.SimpleQueue[_Outcome[Result]]",
    expected: int,
    report: _Report[Result] | None,
) -> list[FinishedTask[Result]]:
    """Take one outcome for each task, reporting the finished ones; raise the first error, stop at a task that was not started."""
    finished: list[FinishedTask[Result]] = []
    for _ in range(expected):
        outcome = outcomes.get()
        if isinstance(outcome, BaseException):
            raise outcome
        if isinstance(outcome, _NotStarted):
            break
        finished.append(outcome)
        if report is not None:
            report(outcome)
    return finished


def _collect_remaining(
    outcomes: "queue.SimpleQueue[_Outcome[Result]]",
    report: _Report[Result] | None,
) -> list[FinishedTask[Result]]:
    """Take what the workers handed over before they stopped; raise an error among it."""
    finished: list[FinishedTask[Result]] = []
    while not outcomes.empty():
        outcome = outcomes.get()
        if isinstance(outcome, BaseException):
            raise outcome
        if isinstance(outcome, FinishedTask):
            finished.append(outcome)
            if report is not None:
                report(outcome)
    return finished


@dataclass(frozen=True, slots=True)
class TaskRunner:
    """Runs tasks with a fixed number of workers and one clock."""

    workers: int
    clock: Callable[[], float] = time.monotonic

    def run(
        self,
        tasks: Sequence[Task[Result]],
        *,
        report: _Report[Result] | None = None,
        ended: threading.Event | None = None,
    ) -> RunResult[Result]:
        """Run the tasks, the serial ones in order and the others beside them, and return each result in the order given."""
        clock = self.clock
        outcomes: queue.SimpleQueue[_Outcome[Result]] = queue.SimpleQueue()
        run_ended = ended if ended is not None else threading.Event()

        def run_task(position: int, task: Task[Result]) -> bool:
            if run_ended.is_set():
                outcomes.put(_NotStarted())
                return False
            try:
                started = clock()
                result = task.work()
                finished = FinishedTask(position, task, result, clock() - started)
            except BaseException as error:  # noqa: BLE001 — raised again on the calling thread
                # The error is handed over before the run is marked ended, so
                # it stands in the queue ahead of every task left after it.
                outcomes.put(error)
                run_ended.set()
                return False
            outcomes.put(finished)
            return True

        def run_serial_tasks(chain: Sequence[tuple[int, Task[Result]]]) -> None:
            for position, task in chain:
                if not run_task(position, task):
                    return

        numbered = list(enumerate(tasks))
        serial_tasks = [(at, task) for at, task in numbered if not task.parallel]
        parallel_tasks = [(at, task) for at, task in numbered if task.parallel]
        started = clock()
        with ThreadPoolExecutor(max_workers=max(1, self.workers)) as pool:
            try:
                if serial_tasks:
                    pool.submit(run_serial_tasks, serial_tasks)
                for position, task in parallel_tasks:
                    pool.submit(run_task, position, task)
                finished = _collect_outcomes(outcomes, len(numbered), report)
            except BaseException:
                run_ended.set()
                pool.shutdown(wait=False, cancel_futures=True)
                raise
        # Only a run its caller ended leaves outcomes behind: the tasks that
        # were running when the first one was left.
        finished += _collect_remaining(outcomes, report)
        finished.sort(key=lambda done: done.position)
        return RunResult(finished=tuple(finished), seconds=clock() - started)
