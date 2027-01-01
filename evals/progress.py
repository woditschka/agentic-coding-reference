#!/usr/bin/env python3
"""Report a running sweep cell by cell on the bench's bar, beside a recorded version.

Usage: evals/progress.py <label> [--log FILE] [--base VERSION] [--reps N] [--task ID]...
"""

import argparse
import json
import re
import stat
import sys
import tomllib
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from records.json_values import finite
from records.ledger_facts import review_counts
from records.run_records import (
    KIND_REFUSAL,
    OTHER_TOOLS,
    Run,
    bar_version,
    completion_label,
)
from trials.trial_registry import FOLDER_WORDS, TRIALS

EVALS = Path(__file__).resolve().parent
RUNS = EVALS / "results" / "runs"
TASKS = EVALS / "tasks"
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_FIELD_CHARS = 60
UNSAFE_CATEGORIES = frozenset({"Cc", "Cf"})
# Git lengthens an abbreviation that eight digits no longer tell apart.
LABEL = re.compile(r"dev-[0-9a-f]{8,40}(-dirty)?|v\d+\.\d+\.\d+", re.ASCII)
# A trial's cells print the version label with the trial's name after it.
ARM = re.compile(rf"({LABEL.pattern})(?:-({'|'.join(TRIALS)}))?", re.ASCII)
TAGGED = re.compile(r"v(\d+)\.(\d+)\.(\d+)", re.ASCII)
LABEL_SHAPE = "dev-<8 or more hex digits>[-dirty] or v<major>.<minor>.<patch>"
ARM_SHAPE = f"{LABEL_SHAPE}, with -<trial> after it for a trial's cells"
RUN_DATE = r"\d{4}-\d{2}-\d{2}"
# A run folder on another tool, or of a trial, carries that word before its rep.
CLAUDE_RUN = re.compile(
    rf"{RUN_DATE}-(?!.*-(?:{'|'.join((*OTHER_TOOLS, *FOLDER_WORDS))})-r\d+\Z).+-r\d+",
    re.ASCII,
)
CELL_HEAD = re.compile(r"\[\d+/\d+ · (\S+) · (\S+) · r(\d{1,6})\]")
MILESTONE = re.compile(r"  \[(\d+:\d+)\] (\S+) · (\S+) · \S+(?: — (.*))?")
IMPLEMENTER = "feature-implementer"
# The ledger notes worth a line: what a reader would otherwise open the folder for.
NOTED_RULES = frozenset(
    {
        "override",
        "expert-stall-retry",
        "halt-standing",
        "halt-answered",
        "bounce-non-convergence",
        "retriage-non-convergence",
        "abort-repeat",
        "consultation-non-convergence",
        "dispatch-budget",
        "dispatch-silent",
        "grader-stalled",
    }
)


@dataclass(frozen=True, slots=True)
class Rep:
    """One finished run's facts, read from its folder."""

    cost: float
    minutes: float
    cleared: bool
    complete: bool
    detail: str


@dataclass(frozen=True, slots=True)
class RunningCell:
    """The cell a sweep log shows unfinished: its task, its rep and its milestone lines."""

    task: str
    rep: int
    steps: tuple[str, ...]

    def is_cell(self, task: str, rep: int) -> bool:
        """Tell whether the unfinished cell is the given task's given rep."""
        return (self.task, self.rep) == (task, rep)


@dataclass(frozen=True, slots=True)
class Sweep:
    """The sweep to report: its label, its rep count, the version read beside it, and where the data lives."""

    label: str
    reps: int
    base: str | None
    runs_dir: Path = RUNS
    tasks_dir: Path = TASKS
    # Empty reports every task.
    tasks: tuple[str, ...] = ()
    # The trial that ran in the team's place; None is the harness itself.
    trial: str | None = None

    @property
    def arm(self) -> str:
        """Return the name the sweep prints for its cells."""
        return self.label if self.trial is None else f"{self.label}-{self.trial}"


def complain(message: str) -> int:
    """Report one refusal on stderr and return the failing exit code."""
    print(f"progress: {message}", file=sys.stderr)
    return 1


def read_text(path: Path) -> str | None:
    """Return a regular file's text, or None when it is absent, linked, special, or over the size cap."""
    # A FIFO or a device blocks a plain read, so only a regular file is opened.
    try:
        facts = path.lstat()
        if not stat.S_ISREG(facts.st_mode) or facts.st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return None


def json_object(text: str | None) -> dict[str, Any]:
    """Return the JSON object a text holds, or an empty one for anything else."""
    if text is None:
        return {}
    try:
        value = json.loads(text)
    except (ValueError, RecursionError):
        return {}
    return value if isinstance(value, dict) else {}


def table(value: object) -> dict[str, Any]:
    """Return a record's object value, or an empty one for any other type."""
    return value if isinstance(value, dict) else {}


def clean(value: object) -> str:
    """Render a value read from a file inert in a table cell and a terminal."""
    if value is not None and not isinstance(value, (str, int, float)):
        return "?"
    folded = " ".join(str(value).splitlines())
    kept = "".join(
        char for char in folded if unicodedata.category(char) not in UNSAFE_CATEGORIES
    )
    return kept.replace("|", "/")[:MAX_FIELD_CHARS]


def task_kinds(tasks_dir: Path) -> dict[str, str]:
    """Return every task id with its kind, in directory order."""
    kinds: dict[str, str] = {}
    for manifest in sorted(tasks_dir.glob("*/task.toml")):
        try:
            task = tomllib.loads(read_text(manifest) or "")
        except (ValueError, RecursionError):
            continue
        kind = task.get("kind")
        kinds[manifest.parent.name] = kind if isinstance(kind, str) else ""
    return kinds


def latest_tagged(runs_dir: Path, reported: str) -> str | None:
    """Return the highest tagged version beside the reported one that has Claude Code run folders, or None."""
    # The reported sweep's own runs are no recorded range to read it against.
    try:
        entries = [entry for entry in runs_dir.iterdir() if entry.is_dir()]
    except OSError:
        return None
    versions = [
        (tuple(int(part) for part in match.groups()), entry.name)
        for entry in entries
        if entry.name != reported
        and (match := TAGGED.fullmatch(entry.name))
        and _has_claude_run(entry)
    ]
    return max(versions)[1] if versions else None


def _has_claude_run(version_dir: Path) -> bool:
    """Tell whether a version holds a run folder named without a tool, the form of a Claude Code run."""
    # A version recorded on another tool alone holds no cell a sweep compares with.
    try:
        return any(CLAUDE_RUN.fullmatch(entry.name) for entry in version_dir.iterdir())
    except OSError:
        return False


def cell_folders(
    version_dir: Path, task: str, trial: str | None = None
) -> dict[int, Path]:
    """Return the task's run folder per rep under a version, the latest by name when a rep has several."""
    cell = task if trial is None else f"{task}-{TRIALS[trial].word}"
    name = re.compile(rf"{RUN_DATE}-{re.escape(cell)}-r(\d+)", re.ASCII)
    try:
        entries = sorted(entry for entry in version_dir.iterdir() if entry.is_dir())
    except OSError:
        return {}
    return {
        int(match.group(1)): entry
        for entry in entries
        if (match := name.fullmatch(entry.name))
    }


def ledger(folder: Path) -> list[dict[str, Any]]:
    """Return the run's ledger records; a line that is no JSON object with a string type is skipped."""
    text = read_text(folder / "handoff.jsonl") or ""
    records = (json_object(line) for line in text.split("\n"))
    return [record for record in records if isinstance(record.get("type"), str)]


def started_of(folder: Path) -> str:
    """Return the run's manifest start time, or an empty one when the manifest names none."""
    started = json_object(read_text(folder / "manifest.json")).get("started")
    return started if isinstance(started, str) else ""


def bench_run(result: dict[str, Any], kind: str, started: str) -> Run:
    """Return the bench's record of a result, carrying the facts its bar and its spend read."""
    oracle = table(result.get("oracle"))
    agent = table(result.get("agent"))
    passed = oracle.get("oracle_passed")
    green = oracle.get("suite_green")
    src_changed = table(result.get("diff")).get("src_files_changed")
    counted = isinstance(src_changed, int) and not isinstance(src_changed, bool)
    return Run(
        folder="",
        rep=0,
        epoch="",
        sut_repo="",
        sut_branch="",
        version="",
        model_requested="",
        task="",
        task_kind=kind,
        task_title="",
        started="",
        status=str(result.get("status", "error")),
        oracle_ok=passed if isinstance(passed, bool) else None,
        oracle_tests={},
        suite_green=green if isinstance(green, bool) else None,
        suite_green_base=None,
        files_changed=None,
        src_files_changed=src_changed if counted else None,
        consultations=0,
        models=(),
        cost=finite(agent.get("total_cost_usd")),
        accounted_cost=finite(table(agent.get("accounted")).get("cost")),
        judge_cost=None,
        wall=finite(result.get("wall_seconds")),
        judge_median=None,
        judge_rubric=None,
        judge_model=None,
        bar=bar_version(result, started),
        incomplete=completion_label(result, kind, started),
    )


def grade_label(result: dict[str, Any], run: Run) -> str:
    """Name what the run was graded on: its oracle count, or a refusal's outcome."""
    if run.task_kind == KIND_REFUSAL:
        return "implemented" if run.src_files_changed else "refused"
    oracle = table(result.get("oracle"))
    return f"{clean(oracle.get('passed'))}/{clean(oracle.get('total'))}"


def shortfalls(result: dict[str, Any], run: Run, build_failures: int) -> list[str]:
    """Name what the run recorded beside its grade: an error, an unfinished pipeline, a red suite, build failures."""
    flags = []
    if run.status != "complete":
        flags.append(clean(result.get("error") or run.status))
    elif run.suite_green is not True:
        flags.append("suite not green")
    if run.incomplete is not None:
        flags.append(clean(run.incomplete))
    if build_failures:
        flags.append(f"{build_failures} build failure")
    return flags


def rep_of(folder: Path, kind: str) -> Rep | None:
    """Return a finished run's facts, or None while it has no result."""
    result = json_object(read_text(folder / "result.json"))
    if not result:
        return None
    run = bench_run(result, kind, started_of(folder))
    records = ledger(folder)
    counts = Counter(record["type"] for record in records)
    sent_back = review_counts(records).sent_back
    detail = f"{grade_label(result, run)} · {counts['dispatch-start']} disp · {sent_back} sent back"
    flags = shortfalls(result, run, counts["build-failure"])
    if flags:
        detail += " · " + "; ".join(flags)
    return Rep(
        cost=run.accounted_cost or run.cost or 0.0,
        minutes=(run.wall or 0.0) / 60,
        cleared=run.cleared,
        complete=run.status == "complete",
        detail=detail,
    )


def recorded_range(runs_dir: Path, version: str | None, task: str, kind: str) -> str:
    """Render the cost and time range the task's completed reps recorded under a version."""
    if version is None:
        return ""
    reps = [
        rep
        for folder in cell_folders(runs_dir / version, task).values()
        if (rep := rep_of(folder, kind)) is not None and rep.complete
    ]
    if not reps:
        return ""
    costs = [rep.cost for rep in reps]
    minutes = [rep.minutes for rep in reps]
    return f"${min(costs):.2f} to {max(costs):.2f} · {min(minutes):.0f} to {max(minutes):.0f}m"


def named_agents(decision: dict[str, Any]) -> list[str]:
    """Return the agents a route decision names next, an implementer variant under the base name."""
    agents = decision.get("next")
    return [
        IMPLEMENTER if agent.startswith(IMPLEMENTER) else agent
        for agent in (agents if isinstance(agents, list) else [])
        if isinstance(agent, str)
    ]


def decision_notes(line: int, decision: dict[str, Any], named: list[str]) -> list[str]:
    """Name a route decision's noted rule or halt, and its sequenced round."""
    notes = []
    rule = decision.get("rule")
    halted = decision.get("decision") == "blocked" and rule != "feature-complete"
    if halted or (isinstance(rule, str) and rule in NOTED_RULES):
        notes.append(f"L{line} {clean(rule)}")
    later = decision.get("then")
    if isinstance(later, list) and later:
        first = clean(named[0]) if named else "?"
        notes.append(f"L{line} {first} first, then {len(later)}")
    return notes


def ledger_notes(folder: Path) -> list[str]:
    """Name what the ledger shows beyond the result: unnamed starts, overrides, halts and rewrites."""
    notes: list[str] = []
    named: list[str] = []
    decided = False
    for line, record in enumerate(ledger(folder), 1):
        if record["type"] == "route-decision":
            decided = True
            named = named_agents(record)
            notes += decision_notes(line, record, named)
        elif (
            record["type"] == "dispatch-start"
            and decided
            and record.get("author") not in named
        ):
            notes.append(f"L{line} start not named: {clean(record.get('author'))}")
    return notes


def running_cell(log_text: str, label: str) -> RunningCell | None:
    """Return the cell of the labelled sweep that the log shows unfinished, or None."""
    # One log holds every version of a paired sweep, each under its own label.
    cells = re.split(r"(?m)^(?=\[\d+/\d+ )", log_text)
    current = cells[-1] if cells else ""
    head = CELL_HEAD.match(current)
    if head is None or head.group(1) != label or "\n  -> " in current:
        return None
    steps = []
    for line in current.splitlines()[1:]:
        step = MILESTONE.match(line)
        if step is None:
            continue
        clock, who, what, detail = step.groups()
        tail = f" — {clean(detail)}" if detail else ""
        steps.append(f"  {clock}  {clean(who)} · {clean(what)}{tail}")
    return RunningCell(head.group(2), int(head.group(3)), tuple(steps))


def reported_kinds(sweep: Sweep) -> dict[str, str]:
    """Return the kinds of the tasks the sweep reports."""
    kinds = task_kinds(sweep.tasks_dir)
    if not sweep.tasks:
        return kinds
    return {task: kind for task, kind in kinds.items() if task in sweep.tasks}


def report(sweep: Sweep, log_text: str = "") -> list[str]:
    """Render the sweep's table, its totals, and the running cell's timeline."""
    kinds = reported_kinds(sweep)
    running = running_cell(log_text, sweep.arm)
    ranges = {
        task: recorded_range(sweep.runs_dir, sweep.base, task, kind)
        for task, kind in kinds.items()
    }
    folders = {
        task: cell_folders(sweep.runs_dir / sweep.label, task, sweep.trial)
        for task in kinds
    }
    rows = []
    finished = []
    cells = 0
    # A rep on disk above the asked count is a cell the sweep holds, so it is
    # reported; a cell above the count with no folder is not owed.
    highest = max((rep for found in folders.values() for rep in found), default=0)
    for rep_no in range(1, max(sweep.reps, highest) + 1):
        for task, kind in kinds.items():
            name = f"{clean(task)} r{rep_no}"
            folder = folders[task].get(rep_no)
            if folder is None and rep_no > sweep.reps:
                continue
            cells += 1
            rep = rep_of(folder, kind) if folder else None
            if folder is None or rep is None:
                live = running is not None and running.is_cell(task, rep_no)
                state = "RUNNING" if live else ("started" if folder else "pending")
                rows.append(f"| {name} | {state} | | | | {ranges[task]} | |")
                continue
            finished.append(rep)
            rows.append(
                f"| {name} | {'PASS' if rep.cleared else 'FAIL'} | {rep.detail} | "
                f"{rep.minutes:.1f}m | ${rep.cost:.2f} | {ranges[task]} | "
                f"{'; '.join(ledger_notes(folder))} |"
            )
    cleared = sum(1 for rep in finished if rep.cleared)
    base = clean(sweep.base) if sweep.base else "recorded"
    lines = [
        f"{clean(sweep.arm)} · {len(finished)}/{cells} done · "
        f"{cleared} pass · {len(finished) - cleared} fail · "
        f"${sum(rep.cost for rep in finished):.2f} spent (whole run)",
        f"| Cell | State | Detail | Time | Cost (whole run) | {base} range | Ledger |",
        "|---|---|---|---|---|---|---|",
        *rows,
    ]
    if running is not None:
        lines += [
            "",
            f"Running cell — {clean(running.task)} r{running.rep}",
            *running.steps,
        ]
    return lines


def split_arm(arm: str) -> tuple[str, str | None]:
    """Split the name a sweep prints for its cells into the version label and the trial."""
    for name in TRIALS:
        if arm.endswith(f"-{name}"):
            return arm.removesuffix(f"-{name}"), name
    return arm, None


def team_range(label: str, trial: str | None) -> str | None:
    """Return the version whose team runs stand beside a trial's, or None where the label has none on record."""
    return label if trial is not None and TAGGED.fullmatch(label) else None


def refusal(args: argparse.Namespace) -> str | None:
    """Return why the arguments name no reportable sweep, or None when they do."""
    for name, form, shape in (
        (args.label, ARM, ARM_SHAPE),
        (args.base, LABEL, LABEL_SHAPE),
    ):
        if name is not None and not form.fullmatch(name):
            return f"a label reads {shape}, not {clean(name)!r}"
    unknown = sorted(set(args.tasks) - set(task_kinds(TASKS)))
    if unknown:
        return (
            f"no such task under {TASKS}: {', '.join(clean(task) for task in unknown)}"
        )
    return None


def main(argv: Sequence[str]) -> int:
    """Print the report for one sweep label and return the exit code."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "label",
        help="the sweep's run-folder label, e.g. dev-1a2b3c4d-dirty, "
        "with -<trial> after it for a trial's cells",
    )
    parser.add_argument("--log", help="the sweep's own log, for the running cell")
    parser.add_argument(
        "--base", help="the recorded version to read beside (default: latest tag)"
    )
    parser.add_argument(
        "--reps", type=int, default=1, help="reps per task the sweep runs"
    )
    parser.add_argument(
        "--task",
        action="append",
        default=[],
        dest="tasks",
        metavar="ID",
        help="report this task only; repeatable (default: every task)",
    )
    args = parser.parse_args(argv[1:])
    refused = refusal(args)
    if refused:
        return complain(refused)
    log_text = ""
    if args.log:
        read = read_text(Path(args.log))
        if read is None:
            return complain(
                f"cannot read {args.log}: no regular file of at most {MAX_FILE_BYTES} bytes"
            )
        log_text = read
    label, trial = split_arm(args.label)
    sweep = Sweep(
        label,
        args.reps,
        args.base or team_range(label, trial) or latest_tagged(RUNS, label),
        tasks=tuple(args.tasks),
        trial=trial,
    )
    print("\n".join(report(sweep, log_text)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
