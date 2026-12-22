#!/usr/bin/env python3
"""Plant one defect at a time in an engine module and list the ones its tests miss.

Usage: harness/mutation-check.py MODULE --suite TESTS [--suite TESTS ...]
           [--function NAME ...] [--against REF] [--minutes N]

MODULE is a path below harness/core/scripts/agent-team, as changeset/emit.py.
TESTS is a test module there, as tests.changeset.test_emit. Each defect is
planted in a scratch copy; the working tree is only read.

Run it before tests are removed or moved, and on a rule that changed. With
--against, a defect the tests miss is tried on the same test modules as they
stand at REF: one that only those catch is coverage the change lost. A test module that is new
since REF is left out of the comparison.

The run plants no new defect after --minutes, two by default, finishes the
ones under test, and says how many of all defects it tried. The verdict covers those alone. A missed defect is a question, never a score: some
change nothing a caller can see. The battery does not run this script.

Exit 0 when nothing was lost against REF, 1 when a defect was, 2 when the
check could not run. Stdlib only. Tested by tests/test_mutation_check.py.
"""

import argparse
import ast
import contextlib
import io
import os
import queue
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPIED = Path("harness/core")
ENGINE = COPIED / "scripts/agent-team"
EXIT_LOST, EXIT_CANNOT_RUN = 1, 2
DEFAULT_MINUTES = 2.0
SECONDS_PER_MINUTE = 60
SUITE_TIMEOUT_SECONDS = 300
# A run on a defect may take this much longer than the run without one.
LEAST_SECONDS = 10
SLOWER_UNDER_LOAD = 5
MOST_WORKERS = 6
# Defects are tried in strides, so a run that ends early has seen the whole module.
STRIDE = 7
OPPOSITE: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
    ast.Lt: ast.GtE,
    ast.GtE: ast.Lt,
    ast.Gt: ast.LtE,
    ast.LtE: ast.Gt,
}


class CannotRunError(Exception):
    """The check has no sound answer to give; the message says why."""


@dataclass(frozen=True, slots=True)
class Mutant:
    """One planted defect: where it sits, what it does, and the module's source with it."""

    line: int
    function: str
    change: str
    source: str


@dataclass(frozen=True, slots=True)
class Verdict:
    """What the tests made of one defect; caught_before is None when no earlier suite was asked."""

    mutant: Mutant
    caught: bool
    caught_before: bool | None = None


def mutants(source: str, functions: Sequence[str] = ()) -> list[Mutant]:
    """Return every defect the check can plant in a module, or in the named functions alone."""
    found = []
    for index, (function, change, _) in enumerate(_sites(ast.parse(source))):
        if functions and function not in functions:
            continue
        # The tree is parsed again, so each defect is planted in a clean one.
        tree = ast.parse(source)
        _, _, node = list(_sites(tree))[index]
        line = node.lineno
        _plant(node, change)
        planted = ast.unparse(ast.fix_missing_locations(tree))
        found.append(Mutant(line, function, change, planted))
    return found


def _sites(
    node: ast.AST, function: str = ""
) -> Iterator[tuple[str, str, ast.expr | ast.stmt]]:
    for child in ast.iter_child_nodes(node):
        inside = child.name if isinstance(child, ast.FunctionDef) else function
        change = _change_for(child) if inside else None
        if change is not None and isinstance(child, ast.expr | ast.stmt):
            yield inside, change, child
        yield from _sites(child, inside)


def _change_for(node: ast.AST) -> str | None:
    match node:
        case ast.Compare() if type(node.ops[0]) in OPPOSITE:
            return "comparison negated"
        case ast.BoolOp():
            return "and/or swapped"
        case ast.If() | ast.IfExp():
            return "branch never taken"
        case ast.Return(value=ast.expr() as value) if not _is_none(value):
            return "result dropped"
    return None


def _is_none(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _plant(node: ast.AST, change: str) -> None:
    match node:
        case ast.Compare():
            node.ops[0] = OPPOSITE[type(node.ops[0])]()
        case ast.BoolOp():
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        case ast.If() | ast.IfExp():
            node.test = ast.Constant(value=False)
        case ast.Return():
            node.value = ast.Constant(value=None)
        case _:
            raise ValueError(f"no defect of the kind {change!r} fits this node")


def in_strides(found: Sequence[Mutant]) -> list[Mutant]:
    """Order the defects so that any first part of them is spread over the module."""
    return [
        found[i] for start in range(STRIDE) for i in range(start, len(found), STRIDE)
    ]


@dataclass(frozen=True, slots=True)
class Trial:
    """What each defect is tried on: the suites of today, those of the earlier commit, and the time one run may take."""

    suites: tuple[str, ...]
    earlier: tuple[str, ...] = ()
    seconds: float = SUITE_TIMEOUT_SECONDS


class Workbench:
    """A scratch copy of the engine, with the tests of an earlier commit beside it when one is named."""

    def __init__(self, folder: Path, module: str, earlier_tests: bytes | None) -> None:
        """Copy the engine's tree into the folder, and a second one that carries the earlier tests."""
        self.now = self._copy(folder / "now")
        self.before: Path | None = None
        self._module = module
        if earlier_tests is not None:
            self.before = self._copy(folder / "before")
            shutil.rmtree(self.before / "tests")
            with tarfile.open(fileobj=io.BytesIO(earlier_tests)) as archive:
                archive.extractall(folder / "before", filter="data")

    @staticmethod
    def _copy(folder: Path) -> Path:
        ignored = shutil.ignore_patterns("__pycache__")
        shutil.copytree(ROOT / COPIED, folder / COPIED, ignore=ignored)
        return folder / ENGINE

    def judge(self, mutant: Mutant, trial: Trial) -> Verdict:
        """Run the suites on the defect, and the earlier ones when the suites of today miss it."""
        (self.now / self._module).write_text(mutant.source, encoding="utf-8")
        caught = not suites_pass(self.now, trial.suites, trial.seconds)
        if caught or self.before is None:
            return Verdict(mutant, caught)
        (self.before / self._module).write_text(mutant.source, encoding="utf-8")
        passed = suites_pass(self.before, trial.earlier, trial.seconds)
        return Verdict(mutant, caught, not passed)


def suites_pass(engine: Path, suites: Sequence[str], seconds: float) -> bool:
    """Return whether the test modules pass on an engine folder; a run that hangs is ended and does not."""
    # Bytecode off reaches the commands the tests start, too: two defects of one
    # size written in one second would share a cached file.
    with subprocess.Popen(
        [sys.executable, "-m", "unittest", "-f", *suites],
        cwd=engine,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    ) as run:
        try:
            return run.wait(timeout=seconds) == 0
        except subprocess.TimeoutExpired:
            return False
        finally:
            # What a test started may outlive it, in the session the run leads.
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(run.pid, signal.SIGKILL)


def proven_trial(bench: Workbench, suites: Sequence[str]) -> Trial:
    """Return the trial for a bench whose suites, the earlier ones included, pass without a defect."""
    started = time.monotonic()
    if not suites_pass(bench.now, suites, SUITE_TIMEOUT_SECONDS):
        raise CannotRunError("the tests fail without a defect")
    seconds = LEAST_SECONDS + SLOWER_UNDER_LOAD * (time.monotonic() - started)
    if bench.before is None:
        return Trial(tuple(suites), seconds=seconds)
    before = bench.before
    earlier = [
        s for s in suites if (before / s.replace(".", "/")).with_suffix(".py").is_file()
    ]
    if not earlier:
        raise CannotRunError("none of the test modules exists at that commit")
    if not suites_pass(before, earlier, SUITE_TIMEOUT_SECONDS):
        raise CannotRunError("the earlier tests fail on the module of today")
    return Trial(tuple(suites), tuple(earlier), seconds)


def judge_all(
    found: Sequence[Mutant],
    trial: Trial,
    benches: Sequence[Workbench],
    deadline: float,
) -> list[Verdict]:
    """Judge the defects, one per bench at a time, until the deadline passes."""
    free: queue.SimpleQueue[Workbench] = queue.SimpleQueue()
    for bench in benches:
        free.put(bench)

    def judged(mutant: Mutant) -> Verdict | None:
        if time.monotonic() > deadline:
            return None
        bench = free.get()
        try:
            return bench.judge(mutant, trial)
        finally:
            free.put(bench)

    with ThreadPoolExecutor(len(benches)) as pool:
        verdicts = list(pool.map(judged, found))
    return [verdict for verdict in verdicts if verdict is not None]


def report(module: str, verdicts: Sequence[Verdict], planted: int) -> str:
    """Return the run as text: one line per missed defect, the lost ones first, then the counts."""
    missed = sorted(
        (v for v in verdicts if not v.caught),
        key=lambda v: (not v.caught_before, v.mutant.line),
    )
    lines = [
        f"{'LOST  ' if v.caught_before else 'missed'}  {module}:{v.mutant.line} "
        f"{v.mutant.function}: {v.mutant.change}"
        for v in missed
    ]
    lost = sum(1 for v in missed if v.caught_before)
    lines.append(
        f"mutation-check: {len(verdicts)} of {planted} defects tried, "
        f"{len(verdicts) - len(missed)} caught, {len(missed)} missed, {lost} lost"
    )
    return "\n".join(lines)


def _tests_at(ref: str) -> bytes:
    # The command and the pathspec are fixed; the ref is refused when git
    # would read it as an option.
    if ref.startswith("-"):
        raise CannotRunError(f"{ref!r} is no commit")
    done = subprocess.run(
        ["git", "archive", "--format=tar", ref, str(ENGINE / "tests")],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise CannotRunError(done.stderr.decode(errors="replace").strip())
    return done.stdout


def _arguments(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument(
        "module", help="the module, below harness/core/scripts/agent-team"
    )
    parser.add_argument("--suite", action="append", required=True, help="a test module")
    parser.add_argument("--function", action="append", default=[], help="only this one")
    parser.add_argument("--against", help="the commit whose tests are the comparison")
    parser.add_argument("--minutes", type=float, default=DEFAULT_MINUTES)
    return parser.parse_args(argv)


def _source_of(module: str) -> str:
    # The module is written to in each scratch copy, so its path has to stay
    # below the engine: joined to a copy, an absolute one would name the original.
    engine = (ROOT / ENGINE).resolve()
    source = (engine / module).resolve()
    if Path(module).is_absolute() or not source.is_relative_to(engine):
        raise CannotRunError(f"{module} is no path below {ENGINE}")
    if not source.is_file():
        raise CannotRunError(f"no module {module}")
    return source.read_text(encoding="utf-8")


def _check(args: argparse.Namespace) -> int:
    found = in_strides(mutants(_source_of(args.module), args.function))
    if not found:
        raise CannotRunError("nothing to plant a defect in")
    earlier = _tests_at(args.against) if args.against else None
    workers = max(1, min(MOST_WORKERS, len(found), (os.cpu_count() or 1) - 1))
    with tempfile.TemporaryDirectory() as scratch:
        benches = [
            Workbench(Path(scratch) / str(n), args.module, earlier)
            for n in range(workers)
        ]
        trial = proven_trial(benches[0], args.suite)
        deadline = time.monotonic() + args.minutes * SECONDS_PER_MINUTE
        verdicts = judge_all(found, trial, benches, deadline)
    if not verdicts:
        raise CannotRunError("the time was over before a defect was tried")
    print(report(args.module, verdicts, len(found)))
    return EXIT_LOST if any(v.caught_before for v in verdicts) else 0


def main(argv: Sequence[str]) -> int:
    """Plant the defects, print what the tests missed, and return the exit code."""
    try:
        return _check(_arguments(argv))
    except CannotRunError as exc:
        print(f"mutation-check: {exc}", file=sys.stderr)
        return EXIT_CANNOT_RUN


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
