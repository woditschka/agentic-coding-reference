#!/usr/bin/env python3
"""Run one tagged version on every tool, score the runs with one judge, and build the tools page.

Only the runs still missing are started, so the same command continues a
comparison that was stopped. One interrupt stops it after the run in progress,
a second ends that run. Nothing is committed.

Usage: evals/compare_tools.py --version v0.6.5 [--reps 3] [--tool codex]... [--task ID]... [--plan | --yes]
"""

import argparse
import contextlib
import fcntl
import json
import os
import signal
import statistics
import subprocess
import sys
import tomllib
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from pathlib import Path
from types import FrameType
from typing import NamedTuple

from pages import tools_page
from records import run_records
from records.run_records import KIND_REFUSAL, TOOL_CLAUDE, TOOL_TITLES, Run
from run_eval import (
    BENCH_LOCK,
    REPO,
    RUNS_DIR,
    SCRATCH,
    load_config,
    load_tasks,
    resolve_base,
    sh,
)
from tool_runs import tagged_version

EVALS = Path(__file__).resolve().parent
DEFAULT_REPS = 3
# One limit for every tool. A tool with recorded runs of the version keeps
# theirs, so its runs stay comparable with one another.
TIME_LIMIT_MINUTES = 120
STOPPED = 130
# The session ran to its end or to the limit; any other status says it broke.
RAN = frozenset({run_records.STATUS_COMPLETE, run_records.STATUS_TIMEOUT})
# Every Vibe agent file of a version pins one model, and the root runs on it.
TOOL_VIBE = "vibe"
OWN_MODEL = "the runner's own"
VIBE_AGENT_FILE = "harness/core/.vibe/agents/pipeline-coordinator.toml"


class Cell(NamedTuple):
    """One run the comparison owes: a tool on a task."""

    tool: str
    task: str


class Typical(NamedTuple):
    """What a cell's recorded runs took on average."""

    cost: float
    minutes: float


class Record(NamedTuple):
    """What a version's folder holds: runs per cell, unusable folders, and the runs' conditions."""

    finished: Counter[Cell]
    broken: list[Path]
    interrupted: list[Path]
    limits: dict[str, int]
    bases: set[str]
    models: dict[str, set[str]]


class Runner:
    """Runs one bench command at a time, and stops between two of them on request."""

    def __init__(self) -> None:
        """Start with nothing running and no stop requested."""
        self.stopping = False
        self._ending = False
        self._group: int | None = None

    def __call__(self, command: list[str]) -> int:
        """Run a command to its end and return its exit code."""
        # The command has its own session, so an interrupt on the terminal
        # reaches this process alone and a paid run is not lost by accident.
        with subprocess.Popen(command, start_new_session=True) as child:
            self._group = child.pid
            try:
                return child.wait()
            finally:
                self._group = None

    def stop(self, _signal: int, _frame: FrameType | None) -> None:
        """Stop after the run in progress; asked a second time, end that run."""
        if not self.stopping:
            self.stopping = True
            _tell("stopping after the run in progress; a second interrupt ends it")
        elif self._group is not None and not self._ending:
            self._ending = True
            _tell("ending the run in progress")
            # The runner ends its session and container itself, then exits.
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self._group, signal.SIGINT)


def _tell(message: str) -> None:
    """Write a line from a signal handler, which must not use a buffered stream."""
    os.write(sys.__stderr__.fileno() if sys.__stderr__ else 2, f"{message}\n".encode())


def _json_file(path: Path) -> dict[str, object] | None:
    """Read a record, or None when it is missing or was cut off while written."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def read_record(version_dir: Path) -> Record:
    """Count the version's recorded runs per cell, and name the broken and interrupted ones."""
    record = Record(Counter(), [], [], {}, set(), {})
    for path in sorted(version_dir.glob("*/manifest.json")):
        manifest = _json_file(path)
        result = _json_file(path.parent / "result.json")
        if manifest is None or result is None:
            record.interrupted.append(path.parent)
            continue
        task, sut = manifest.get("task"), manifest.get("sut")
        if run_records.manifest_trial(manifest) is not None:
            continue
        tool = run_records.manifest_tool(manifest)
        if tool is None or not isinstance(task, dict):
            continue
        record.finished[Cell(tool, str(task.get("id")))] += 1
        if result.get("status") not in RAN:
            record.broken.append(path.parent)
        limit = manifest.get("timeout_minutes")
        if isinstance(limit, int):
            record.limits[tool] = max(limit, record.limits.get(tool, 0))
        if isinstance(sut, dict) and sut.get("sha"):
            record.bases.add(str(sut["sha"]))
        model = manifest.get("model_requested")
        if isinstance(model, str):
            record.models.setdefault(tool, set()).add(model)
    return record


def owed_cells(
    finished: Mapping[Cell, int], tools: Sequence[str], tasks: Sequence[str], reps: int
) -> list[Cell]:
    """Return the runs still missing, tool by tool, each round over every task."""
    return [
        Cell(tool, task)
        for tool in tools
        for done in range(reps)
        for task in tasks
        if finished.get(Cell(tool, task), 0) <= done
    ]


def vibe_pin(version: str) -> str | None:
    """Return the model the version's Vibe agent files pin, or None when it shows none."""
    shown = sh(["git", "-C", str(REPO), "show", f"{version}:{VIBE_AGENT_FILE}"])
    try:
        pin = tomllib.loads(shown.stdout).get("active_model")
    except tomllib.TOMLDecodeError:
        return None
    return pin if isinstance(pin, str) else None


def root_model(tool: str, version: str, recorded: Mapping[str, set[str]]) -> str | None:
    """Return the root model a tool's runs name, or None for the runner's own; refuse two recorded ones."""
    # A tool with recorded runs of the version keeps their model. Without
    # one, a Vibe root takes the pin of the version's agent files, since a
    # tag's Vibe configuration defines no other model.
    if tool == TOOL_CLAUDE:
        return None
    named = sorted(recorded.get(tool, ()))
    if len(named) > 1:
        raise RuntimeError(
            f"the version's recorded {TOOL_TITLES[tool]} runs are on more than one"
            f" root model ({', '.join(named)}), and a comparison needs every"
            " run on one"
        )
    if named:
        return named[0]
    return vibe_pin(version) if tool == TOOL_VIBE else None


def cell_command(
    cell: Cell, version: str, limit: int, model: str | None = None
) -> list[str]:
    """Build the runner's command line for one run of a cell."""
    python = [sys.executable, "-u"]
    chosen = ["--version", version, "--task", cell.task]
    if cell.tool == TOOL_CLAUDE:
        runner = str(EVALS / "run_eval.py")
        # The other runners read the local base, so this one does too.
        options = ["--reps", "1", "--exec", "claude-dev", "--keep-workdir", "--offline"]
        return [*python, runner, *chosen, "--timeout-minutes", str(limit), *options]
    runner = str(EVALS / f"run_{cell.tool}.py")
    named = ["--model", model] if model else []
    return [*python, runner, *chosen, *named, "--time-limit-minutes", str(limit)]


def judge_command(version: str) -> list[str]:
    """Build the command that scores the runs without a score and renders the pages."""
    runner = str(EVALS / "run_eval.py")
    return [sys.executable, "-u", runner, "--judge-runs", "--version", version]


def _tagged(runs: Iterable[Run]) -> list[Run]:
    """Return the runs of released versions, leaving the local dev runs out."""
    return [r for r in runs if run_records.version_key(r.version)[0] == 0]


def typical_cells(runs: Iterable[Run]) -> dict[Cell, Typical]:
    """Average each cell's cost and time over the newest release that recorded it."""
    by_cell: dict[Cell, dict[str, list[Run]]] = {}
    for run in _tagged(runs):
        cell = Cell(run.tool, run.task)
        by_cell.setdefault(cell, {}).setdefault(run.version, []).append(run)
    typical = {}
    for cell, versions in by_cell.items():
        newest = versions[max(versions, key=run_records.version_key)]
        costs = [c for r in newest if (c := tools_page.list_price(r)) is not None]
        minutes = [r.wall / 60 for r in newest if r.wall is not None]
        if costs and minutes:
            typical[cell] = Typical(statistics.mean(costs), statistics.mean(minutes))
    return typical


def typical_judge_cost(runs: Iterable[Run]) -> float:
    """Average what the judge cost per run over the newest judged release."""
    judged = [r for r in _tagged(runs) if r.judge_cost is not None]
    if not judged:
        return 0.0
    newest = max((r.version for r in judged), key=run_records.version_key)
    return statistics.mean(
        r.judge_cost for r in judged if r.version == newest and r.judge_cost is not None
    )


def _hours(minutes: float) -> str:
    """Render a duration as hours and minutes."""
    return f"{int(minutes) // 60}h{int(minutes) % 60:02d}m"


def plan_lines(
    owed: Sequence[Cell],
    typical: Mapping[Cell, Typical],
    judge_cost: float,
    models: Mapping[str, str | None],
) -> list[str]:
    """State the runs owed per tool with their expected cost, time and root model, then the total."""
    lines = []
    for tool in dict.fromkeys(cell.tool for cell in owed):
        cells = [cell for cell in owed if cell.tool == tool]
        known = [typical[cell] for cell in cells if cell in typical]
        unknown = len(cells) - len(known)
        line = (
            f"{TOOL_TITLES[tool]}: {len(cells)} run(s), about"
            f" ${sum(t.cost for t in known):.0f}"
            f" and {_hours(sum(t.minutes for t in known))}"
        )
        if unknown:
            line += f", {unknown} without a record"
        if tool != TOOL_CLAUDE:
            line += f", root model: {models.get(tool) or OWN_MODEL}"
        lines.append(line)
    known = [typical[cell] for cell in owed if cell in typical]
    lines.append(
        f"Total: {len(owed)} run(s), about ${sum(t.cost for t in known):.0f} and"
        f" {_hours(sum(t.minutes for t in known))}, then the judge, about"
        f" ${judge_cost:.0f}"
    )
    return lines


def run_cells(
    owed: Sequence[Cell],
    version_dir: Path,
    typical: Mapping[Cell, Typical],
    runner: Runner,
) -> int:
    """Run the owed cells one after the other; stop at the first that broke, or on request."""
    for index, cell in enumerate(owed, start=1):
        before = read_record(version_dir)
        limit = before.limits.get(cell.tool, TIME_LIMIT_MINUTES)
        print(
            f"[{index}/{len(owed)}] {TOOL_TITLES[cell.tool]} · {cell.task}", flush=True
        )
        model = root_model(cell.tool, version_dir.name, before.models)
        code = runner(cell_command(cell, version_dir.name, limit, model))
        after = read_record(version_dir)
        # A run that misses the bar is a result and the comparison goes on. A
        # broken one says the bench or the tool's login fails, and the next
        # paid run would break as well.
        if broke := [path for path in after.broken if path not in before.broken]:
            print(f"stopped: the run broke: {broke[0]}", file=sys.stderr)
            return 1
        if after.finished[cell] == before.finished[cell]:
            print(f"stopped: the run recorded no result (exit {code})", file=sys.stderr)
            return 1
        left = [typical[c].minutes for c in owed[index:] if c in typical]
        print(
            f"  {len(owed) - index} run(s) left, about {_hours(sum(left))}", flush=True
        )
        if runner.stopping:
            print("stopped; the same command continues the comparison", file=sys.stderr)
            return STOPPED
    return 0


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--version", required=True, help="a release tag, e.g. v0.6.5")
    parser.add_argument("--reps", type=int, default=DEFAULT_REPS, help="runs per task")
    parser.add_argument("--tool", action="append", choices=list(TOOL_TITLES))
    parser.add_argument("--task", action="append", help="a task id; default every task")
    parser.add_argument(
        "--keep-broken",
        action="store_true",
        help="count the recorded runs that broke, instead of refusing to start",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="print the plan and stop")
    mode.add_argument("--yes", action="store_true", help="start without asking")
    args = parser.parse_args(argv)
    if args.reps < 1:
        parser.error("--reps must be at least 1")
    return args


def _confirmed() -> bool:
    """Ask on the terminal whether to start the paid runs."""
    try:
        return input("Start these paid runs? [y/N] ").strip().lower() == "y"
    except (EOFError, KeyboardInterrupt):
        return False


def _unusable(record: Record, *, keep_broken: bool) -> list[str]:
    """Name the folders that keep the comparison from starting, each with its reason."""
    cut = [f"{path}: no readable result" for path in record.interrupted]
    broke = [] if keep_broken else record.broken
    return cut + [f"{path}: the run broke" for path in broke]


def _check_usable(unusable: Sequence[str]) -> None:
    """Refuse to start over folders whose runs the owner has not decided on."""
    if unusable:
        raise RuntimeError(
            "; ".join(unusable) + " — remove each folder to run it again,"
            " or pass --keep-broken to count a run that broke"
        )


@contextlib.contextmanager
def _only_comparison() -> Iterator[None]:
    """Hold the comparison for this process; refuse while another one or a bench run is on."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    with (SCRATCH / "compare.lock").open("a") as own, BENCH_LOCK.open("a") as bench:
        try:
            fcntl.flock(own, fcntl.LOCK_EX | fcntl.LOCK_NB)
            # Tested and released at once: each runner takes it for its run.
            fcntl.flock(bench, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(bench, fcntl.LOCK_UN)
        except BlockingIOError:
            raise RuntimeError(
                "another comparison or bench run is in progress; wait for its end"
            ) from None
        yield


def _check_base(bases: set[str]) -> None:
    """Refuse to run on another fixture commit than the version's recorded runs."""
    cfg = load_config()
    local = resolve_base(cfg, offline=True)
    if len(bases) > 1:
        raise RuntimeError(
            "the version's recorded runs are on more than one fixture commit"
            f" ({', '.join(sorted(sha[:7] for sha in bases))}), and a"
            " comparison needs every run on one"
        )
    expected = bases or {resolve_base(cfg, offline=False)}
    if expected != {local}:
        raise RuntimeError(
            f"the fixture's local branch is at {local[:7]}, the comparison needs"
            f" {', '.join(sorted(sha[:7] for sha in expected))}"
        )


def _chosen_tasks(asked: Sequence[str] | None, known: Iterable[str]) -> list[str]:
    """Return the tasks to run, every one unless some are named; refuse an unknown one."""
    known = sorted(known)
    if unknown := [task for task in asked or [] if task not in known]:
        raise RuntimeError(f"unknown task(s): {', '.join(unknown)}")
    return list(dict.fromkeys(asked or known))


def _unscored(runs: Iterable[Run], version: str) -> int:
    """Count the version's recorded runs that still owe a judge score."""
    return sum(
        r.version == version and r.task_kind != KIND_REFUSAL and r.judge_median is None
        for r in runs
    )


def _compare(
    owed: Sequence[Cell],
    version_dir: Path,
    typical: Mapping[Cell, Typical],
    runner: Runner,
) -> int:
    """Run the owed cells, then score the version and build the pages."""
    for number in (signal.SIGINT, signal.SIGTERM):
        signal.signal(number, runner.stop)
    if code := run_cells(owed, version_dir, typical, runner):
        return code
    return runner(judge_command(version_dir.name))


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    """Plan the comparison, run what is missing, then score it and build the pages."""
    args = _parse_args(argv)
    tasks = load_tasks()
    try:
        chosen = _chosen_tasks(args.task, tasks)
        version_dir = RUNS_DIR / tagged_version(args.version).label
        record = read_record(version_dir)
        tools = list(dict.fromkeys(args.tool or TOOL_TITLES))
        owed = owed_cells(record.finished, tools, chosen, args.reps)
        runs = run_records.scan_runs()[0]
        typical = typical_cells(runs)
        to_score = _unscored(runs, version_dir.name) + sum(
            tasks[cell.task].kind != KIND_REFUSAL for cell in owed
        )
        models = {
            tool: root_model(tool, version_dir.name, record.models) for tool in tools
        }
        plan = plan_lines(owed, typical, typical_judge_cost(runs) * to_score, models)
        print("\n".join(plan), flush=True)
        unusable = _unusable(record, keep_broken=args.keep_broken)
        if args.plan:
            for line in unusable:
                print(f"note: {line}")
            return 0
        with _only_comparison():
            _check_usable(unusable)
            _check_base(record.bases)
            if not args.yes and not _confirmed():
                print("nothing started")
                return 0
            return _compare(owed, version_dir, typical, runner or Runner())
    except RuntimeError as refusal:
        print(f"compare_tools: {refusal}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
