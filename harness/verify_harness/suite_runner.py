"""Run the battery's Python suites: each job alone and in order, or beside the others.

A test opts in to running beside others with the ``parallel_safe`` mark its
test tree defines: ``suite_mark = parallel_safe`` at the top of a file for
every class in it, ``@parallel_safe`` on one class, ``@parallel_safe(False)``
on a class of a marked file that runs in order. The mark is a claim: each test
writes only under a temporary folder of its own and reads nothing another
test changes. A class's own mark decides, then its file's; with neither the
class runs as it always did, after the unmarked class before it.

Two kinds of suite become jobs. A discovery tree gives one job per marked
class and one job for all the others. A list of suite scripts gives one job
per script. A tree's run counts the tests discovery listed against the tests
that ran, so a class a job dropped fails the step; a script is held to its
exit code and to at least one test run, since only the script can count its
tests. The scheduling itself,
serial chain, workers, timing and interrupt, is the task runner's; this module
turns a suite process into one of its tasks and reads what unittest printed.
"""

import ast
import functools
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from task_runner import RunResult, Task, TaskRunner

# The decorator's name, the attribute it sets on a class, and the module-level
# name a file assigns the decorator to. The runner imports no test tree's
# decorator, so it knows the mark by these names alone.
MARK_NAME = "parallel_safe"
CLASS_MARK = "PARALLEL_SAFE"
FILE_MARK = "suite_mark"
RAN = re.compile(r"^Ran (\d+) tests?", re.MULTILINE)
NO_TEST_RAN = "ran no test: the suite ends without unittest.main(), or holds no test\n"
STARTED = re.compile(r"^Started a process: (\d+) tests", re.MULTILINE)
# Runs a suite as Python would and adds the count of tests that start a process.
COUNTED = (sys.executable, str(Path(__file__).resolve().parent / "counted_suite.py"))
# A listed class name becomes an argument of the job's command, so it is held
# to a dotted Python name; anything else could be read as an option.
CLASS_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
# A listing entry is a test count and the file's mark.
LISTING_FIELDS = 2

# Runs in the suite's own interpreter and folder: lists every test class the
# discovery finds, with its test count and its file's mark, as one JSON line.
_LISTING = f"""
import json, sys, unittest

def walk(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from walk(item)
        else:
            yield item

classes = {{}}
for test in walk(unittest.defaultTestLoader.discover("tests", top_level_dir=".")):
    kind = type(test)
    name = kind.__module__ + "." + kind.__qualname__
    own = vars(kind).get("{CLASS_MARK}")
    whole_file = getattr(sys.modules.get(kind.__module__), "{FILE_MARK}", None)
    marked = own if isinstance(own, bool) else (
        getattr(whole_file, "__name__", None) == "{MARK_NAME}"
    )
    entry = classes.setdefault(name, [0, marked])
    entry[0] += 1
print(json.dumps(classes))
"""
# A file that fails to import is listed by unittest under its own loader
# module; such a tree is run by plain discovery, which reports the failure.
_LOADER_PREFIX = "unittest."

Run = Callable[[Sequence[str], Path], subprocess.CompletedProcess[str]]


@dataclass(frozen=True, slots=True)
class Job:
    """One suite process: its command, its folder, and whether it may run beside others."""

    label: str
    argv: tuple[str, ...]
    cwd: Path
    parallel: bool
    # The tests discovery lists for the job; None when only the job can count them.
    tests: int | None = None


@dataclass(frozen=True, slots=True)
class JobTime:
    """How long one job took, and whether it ran beside others."""

    label: str
    seconds: float
    parallel: bool


@dataclass(frozen=True, slots=True)
class Outcome:
    """What a run found: the tests run and listed, each failed job, and where the time went."""

    ran: int
    listed: int | None
    failures: tuple[tuple[str, str], ...]
    # Each job's own time, and the time the whole run took from start to end.
    times: tuple[JobTime, ...] = ()
    wall: float = 0.0
    # The tests that started a process; None when a job printed no count.
    starting: int | None = None

    def dropped(self) -> bool:
        """Say whether the jobs ran another number of tests than discovery listed."""
        return self.listed is not None and self.ran != self.listed


def _run(argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(argv), capture_output=True, text=True, cwd=cwd, check=False
    )


def _is_the_mark(node: ast.expr) -> bool:
    return isinstance(node, ast.Name) and node.id == MARK_NAME


def _names_the_mark(node: ast.expr) -> bool:
    return _is_the_mark(node) or (
        isinstance(node, ast.Attribute) and node.attr == MARK_NAME
    )


def _calls_the_mark(node: ast.AST) -> bool:
    """Say whether a node is a class decorated with the mark called with arguments."""
    return isinstance(node, ast.ClassDef) and any(
        isinstance(decorator, ast.Call) and _names_the_mark(decorator.func)
        for decorator in node.decorator_list
    )


def _assigns_file_mark(node: ast.AST) -> bool:
    targets: list[ast.expr] = []
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, ast.AnnAssign | ast.AugAssign):
        targets = [node.target]
    return any(
        isinstance(target, ast.Name) and target.id == FILE_MARK for target in targets
    )


def is_marked(source: str) -> bool:
    """Say whether a suite script may run beside others: the file is marked and no class opts out."""
    # A script is one process, so one class that runs in order holds the whole
    # file in order. The source is read, not imported, and every form the
    # reading is unsure of keeps the script in order: the file mark under
    # another name, a second assignment to it, and the mark called with any
    # argument on any class, wherever the class sits.
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    assignments = [node for node in ast.walk(tree) if _assigns_file_mark(node)]
    if len(assignments) != 1:
        return False
    only = assignments[0]
    file_marked = (
        only in tree.body and isinstance(only, ast.Assign) and _is_the_mark(only.value)
    )
    return file_marked and not any(_calls_the_mark(node) for node in ast.walk(tree))


def script_jobs(scripts: Sequence[Path], cwd: Path) -> list[Job]:
    """Give each suite script a job, beside the others when its source carries the mark."""
    return [
        Job(
            label=str(script),
            argv=(*COUNTED, str(script)),
            cwd=cwd,
            parallel=is_marked(script.read_text(encoding="utf-8")),
        )
        for script in scripts
    ]


def _listed_class(name: str, entry: object) -> tuple[str, int, bool] | None:
    """Read one listing entry; None for a failed import, a bad name, or a malformed entry."""
    if name.startswith(_LOADER_PREFIX) or not CLASS_NAME.fullmatch(name):
        return None
    if not (isinstance(entry, list) and len(entry) == LISTING_FIELDS):
        return None
    tests, marked = entry
    if not isinstance(tests, int) or not isinstance(marked, bool):
        return None
    return name, tests, marked


def _listed_classes(stdout: str) -> list[tuple[str, int, bool]] | None:
    # The listing is the child's whole output. A test module that prints while
    # it is imported adds lines, and such a tree is run by plain discovery.
    lines = stdout.strip().splitlines()
    if len(lines) != 1:
        return None
    try:
        raw = json.loads(lines[0])
    except ValueError:
        return None
    if not isinstance(raw, dict) or not raw:
        return None
    classes = [_listed_class(name, entry) for name, entry in sorted(raw.items())]
    if any(entry is None for entry in classes):
        return None
    return [entry for entry in classes if entry is not None]


def plan_tree(listing: str, cwd: Path) -> list[Job] | None:
    """Turn a tree's class listing into jobs; None when it is unreadable or holds a failed import."""
    classes = _listed_classes(listing)
    if classes is None:
        return None
    unittest_argv = (*COUNTED, "-m", "unittest")
    unmarked = [(name, tests) for name, tests, marked in classes if not marked]
    jobs = []
    if unmarked:
        # One job holds every unmarked class, sorted by name. It is the
        # longest, so it comes first.
        jobs.append(
            Job(
                label=f"{len(unmarked)} classes of the unmarked files",
                argv=(*unittest_argv, *(name for name, _ in unmarked)),
                cwd=cwd,
                parallel=False,
                tests=sum(tests for _, tests in unmarked),
            )
        )
    jobs.extend(
        Job(
            label=name, argv=(*unittest_argv, name), cwd=cwd, parallel=True, tests=tests
        )
        for name, tests, marked in classes
        if marked
    )
    return jobs


def tree_jobs(cwd: Path, run: Run = _run) -> list[Job] | None:
    """List the discovery tree under cwd as jobs; None when its classes cannot be listed."""
    listing = run((sys.executable, "-c", _LISTING), cwd)
    if listing.returncode != 0:
        return None
    return plan_tree(listing.stdout, cwd)


def tally(
    jobs: Sequence[Job],
    result: RunResult[subprocess.CompletedProcess[str]],
) -> Outcome:
    """Sum what the finished jobs printed: the tests run, each failure's output, and each job's seconds."""
    ran = 0
    starting: int | None = 0
    failures = []
    times = []
    unlisted = {job.label for job in jobs if job.tests is None}
    # The serial jobs come first and each group keeps its order, so a failure
    # reads the same on every run.
    for finished_task in sorted(result.finished, key=lambda done: done.task.parallel):
        process = finished_task.result
        label = finished_task.task.label
        # unittest prints its count last, so the last match is the job's own;
        # a test that echoes another run's output comes before it.
        counted = RAN.findall(process.stderr)
        job_ran = int(counted[-1]) if counted else 0
        ran += job_ran
        started = STARTED.findall(process.stderr)
        starting = (
            starting + int(started[-1]) if started and starting is not None else None
        )
        # A time holds no process output: the battery writes it to a record.
        times.append(
            JobTime(
                label=label,
                seconds=finished_task.seconds,
                parallel=finished_task.task.parallel,
            )
        )
        if process.returncode != 0:
            failures.append((label, process.stdout + process.stderr))
        elif label in unlisted and not job_ran:
            # No listing holds such a job to a count, and a script whose
            # tests never start exits zero.
            failures.append((label, NO_TEST_RAN + process.stdout + process.stderr))
    counts = [job.tests for job in jobs]
    listed = (
        None if None in counts else sum(count for count in counts if count is not None)
    )
    return Outcome(
        ran=ran,
        listed=listed,
        failures=tuple(failures),
        times=tuple(times),
        wall=result.seconds,
        starting=starting,
    )


def run_jobs(
    jobs: Sequence[Job],
    *,
    workers: int,
    run: Run = _run,
    clock: Callable[[], float] = time.monotonic,
) -> Outcome:
    """Run the jobs, the serial ones in order on one worker and the others beside them."""
    tasks = [
        Task(job.label, functools.partial(run, job.argv, job.cwd), job.parallel)
        for job in jobs
    ]
    return tally(jobs, TaskRunner(workers, clock).run(tasks))
