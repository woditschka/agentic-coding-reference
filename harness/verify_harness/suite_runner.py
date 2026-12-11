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
per script. The run counts the tests it was given against the tests that ran,
so a class a job dropped fails the step.
"""

import ast
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

# The decorator's name, the attribute it sets on a class, and the module-level
# name a file assigns the decorator to. The runner imports no test tree's
# decorator, so it knows the mark by these names alone.
MARK_NAME = "parallel_safe"
CLASS_MARK = "PARALLEL_SAFE"
FILE_MARK = "suite_mark"
# Sets the number of jobs run at once; 1 runs every job after the one before,
# the way to tell a test that fails only in company from one that fails alone.
WORKERS_VAR = "VERIFY_HARNESS_WORKERS"
RAN = re.compile(r"^Ran (\d+) tests?", re.MULTILINE)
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

    def dropped(self) -> bool:
        """Say whether the jobs ran another number of tests than discovery listed."""
        return self.listed is not None and self.ran != self.listed


def _run(argv: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        list(argv), capture_output=True, text=True, cwd=cwd, check=False
    )


def worker_count(environ: Mapping[str, str] = os.environ) -> int:
    """Return the jobs run at once: the variable's positive number, else the core count."""
    raw = environ.get(WORKERS_VAR, "")
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return os.cpu_count() or 1


def _is_the_mark(node: ast.expr) -> bool:
    return isinstance(node, ast.Name) and node.id == MARK_NAME


def _opts_out(node: ast.stmt) -> bool:
    """Say whether a statement is a class decorated with the mark called with False."""
    return isinstance(node, ast.ClassDef) and any(
        isinstance(decorator, ast.Call)
        and _is_the_mark(decorator.func)
        and len(decorator.args) == 1
        and isinstance(decorator.args[0], ast.Constant)
        and decorator.args[0].value is False
        for decorator in node.decorator_list
    )


def is_marked(source: str) -> bool:
    """Say whether a suite script may run beside others: the file is marked and no class opts out."""
    # A script is one process, so one class that runs in order holds the whole
    # file in order. The mark is known by name; an alias is not seen and the
    # file stays in order.
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    file_marked = any(
        isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == FILE_MARK
            for target in node.targets
        )
        and _is_the_mark(node.value)
        for node in tree.body
    )
    return file_marked and not any(_opts_out(node) for node in tree.body)


def script_jobs(scripts: Sequence[Path], cwd: Path) -> list[Job]:
    """Give each suite script a job, beside the others when its source carries the mark."""
    return [
        Job(
            label=str(script),
            argv=(sys.executable, str(script)),
            cwd=cwd,
            parallel=is_marked(script.read_text(encoding="utf-8")),
        )
        for script in scripts
    ]


def _listed_classes(stdout: str) -> list[tuple[str, int, bool]] | None:
    lines = stdout.strip().splitlines()
    try:
        raw = json.loads(lines[-1]) if lines else None
    except ValueError:
        return None
    if not isinstance(raw, dict) or not raw:
        return None
    classes = []
    for name, entry in sorted(raw.items()):
        if name.startswith(_LOADER_PREFIX):
            return None
        if not (isinstance(entry, list) and len(entry) == LISTING_FIELDS):
            return None
        tests, marked = entry
        if not isinstance(tests, int) or not isinstance(marked, bool):
            return None
        classes.append((name, tests, marked))
    return classes


def plan_tree(listing: str, cwd: Path) -> list[Job] | None:
    """Turn a tree's class listing into jobs; None when it is unreadable or holds a failed import."""
    classes = _listed_classes(listing)
    if classes is None:
        return None
    unittest_argv = (sys.executable, "-m", "unittest")
    unmarked = [(name, tests) for name, tests, marked in classes if not marked]
    jobs = []
    if unmarked:
        # One job holds every unmarked class, in discovery's order. It is the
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


def run_jobs(
    jobs: Sequence[Job],
    *,
    workers: int,
    run: Run = _run,
    clock: Callable[[], float] = time.monotonic,
) -> Outcome:
    """Run the jobs, the serial ones in order on one worker and the others beside them."""
    serial = [job for job in jobs if not job.parallel]
    parallel = [job for job in jobs if job.parallel]

    def timed(job: Job) -> tuple[subprocess.CompletedProcess[str], float]:
        started = clock()
        result = run(job.argv, job.cwd)
        return result, clock() - started

    def run_chain() -> list[tuple[subprocess.CompletedProcess[str], float]]:
        return [timed(job) for job in serial]

    started = clock()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        chain = pool.submit(run_chain)
        beside = list(pool.map(timed, parallel))
        finished = [
            *zip(serial, chain.result(), strict=True),
            *zip(parallel, beside, strict=True),
        ]
    wall = clock() - started
    ran = 0
    failures = []
    times = []
    # The serial jobs report first and each group keeps its order, so a
    # failure reads the same on every run.
    for job, (result, seconds) in finished:
        counted = RAN.search(result.stderr)
        ran += int(counted.group(1)) if counted else 0
        times.append(JobTime(label=job.label, seconds=seconds, parallel=job.parallel))
        if result.returncode != 0:
            failures.append((job.label, result.stdout + result.stderr))
    counts = [job.tests for job in jobs]
    listed = (
        None if None in counts else sum(count for count in counts if count is not None)
    )
    return Outcome(
        ran=ran,
        listed=listed,
        failures=tuple(failures),
        times=tuple(times),
        wall=wall,
    )
