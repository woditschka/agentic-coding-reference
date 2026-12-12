#!/usr/bin/env python3
"""Replay every recorded eval ledger through a baseline tree and this one, and diff the decisions.

Usage: harness/replay-ledgers.py --baseline TREE [--ledgers DIR]

For every committed ledger under evals/results/runs (or DIR), every prefix of
the log is routed and the whole log is rendered in text, verbose text, and
Markdown, through both trees. The ledgers run beside each other, each in a
scratch folder of its own; VERIFY_HARNESS_WORKERS sets how many at once, as it
does for the battery. Each ledger is named on stderr with its count as it
finishes. The differences print in the ledgers' order at the end, also after
an interrupt. The run closes with its seconds and its slowest ledgers. A
refactor that preserves behavior prints no difference and exits 0. TREE is a checkout of the reference, typically a git
worktree at the last commit. Stdlib only. Tested by tests/test_replay_ledgers.py.
"""

import argparse
import functools
import sys
import tempfile
import threading
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import differential  # noqa: E402
from task_runner import (  # noqa: E402
    FinishedTask,
    RunResult,
    Task,
    TaskRunner,
    worker_count,
)

ROOT = HERE.parent
VIEW_MODES: tuple[list[str], ...] = ([], ["--verbose"], ["--markdown"])
# The slowest ledgers named after a run.
SHOWN_SLOWEST = 3
# One ledger's replay as the task runner hands it back.
ReplayedLedger = FinishedTask[list[differential.Difference]]
# The call that replays one ledger: the ledger, the trees, its scratch folder,
# and the question whether the run has ended.
LedgerReplay = Callable[
    [Path, differential.Trees, Path, Callable[[], bool]],
    list[differential.Difference],
]


def ledgers(root: Path) -> list[Path]:
    """Return every recorded handoff ledger under the eval results, in path order."""
    return sorted(root.glob("v*/*/handoff.jsonl"))


def prefixes(ledger: Path) -> Iterator[tuple[int, bytes]]:
    """Yield the ledger's line-count prefixes as raw bytes, each newline-terminated."""
    lines = ledger.read_bytes().split(b"\n")
    if lines and lines[-1] == b"":
        lines = lines[:-1]
    for count in range(1, len(lines) + 1):
        yield count, b"\n".join(lines[:count]) + b"\n"


def replay_ledger(
    ledger: Path,
    trees: differential.Trees,
    scratch: Path,
    run_ended: Callable[[], bool] = lambda: False,
) -> list[differential.Difference]:
    """Route every prefix and render every view of one ledger through both trees; stop early once the run has ended."""
    log = scratch / "handoff.jsonl"
    label = (
        str(ledger.relative_to(ROOT)) if ledger.is_relative_to(ROOT) else str(ledger)
    )
    found: list[differential.Difference] = []
    for count, prefix in prefixes(ledger):
        if run_ended():
            return found
        log.write_bytes(prefix)
        difference = differential.compare(
            f"{label} route@{count}", trees, ["route", "--file", str(log)]
        )
        if difference is not None:
            found.append(difference)
    for mode in VIEW_MODES:
        difference = differential.compare(
            f"{label} view {' '.join(mode)}".rstrip(),
            trees,
            ["view", "--file", str(log), *mode],
        )
        if difference is not None:
            found.append(difference)
    return found


def run_label(ledger: Path) -> str:
    """Name a ledger by its version and its run folder."""
    return f"{ledger.parent.parent.name}/{ledger.parent.name}"


def print_differences(replayed: list[ReplayedLedger]) -> None:
    """Print every difference of the replayed ledgers, in the order the ledgers were given."""
    for ledger in sorted(replayed, key=lambda ledger: ledger.position):
        for difference in ledger.result:
            print(differential.report(difference))


def replay_ledgers(
    recorded: Sequence[Path],
    trees: differential.Trees,
    replay_one: LedgerReplay = replay_ledger,
) -> RunResult[list[differential.Difference]]:
    """Replay the ledgers beside each other, naming each on stderr as it finishes, then print the differences in the ledgers' order."""
    run_ended = threading.Event()
    replayed: list[ReplayedLedger] = []

    def report(ledger: ReplayedLedger) -> None:
        replayed.append(ledger)
        print(
            f"replayed {ledger.task.label}: {len(ledger.result)} difference(s)",
            file=sys.stderr,
        )

    try:
        with tempfile.TemporaryDirectory() as scratch:
            # Every replay rewrites its own handoff.jsonl once a prefix, so
            # each gets a folder named by its position.
            def replay_in_own_folder(
                position: int, ledger: Path
            ) -> list[differential.Difference]:
                folder = Path(scratch) / f"{position:04d}"
                folder.mkdir()
                return replay_one(ledger, trees, folder, run_ended.is_set)

            tasks = [
                Task(
                    run_label(ledger),
                    functools.partial(replay_in_own_folder, position, ledger),
                    parallel=True,
                )
                for position, ledger in enumerate(recorded)
            ]
            return TaskRunner(worker_count()).run(tasks, report=report, ended=run_ended)
    finally:
        # Also after an interrupt or a ledger that could not be replayed: the
        # differences of the ledgers replayed by then are printed.
        print_differences(replayed)


def main(argv: list[str]) -> int:
    """Replay the ledgers and print every difference; exit 1 when any exists, 2 when the net could not run."""
    parser = argparse.ArgumentParser(
        description="replay eval ledgers through two trees"
    )
    parser.add_argument(
        "--baseline", required=True, help="a checkout to compare against"
    )
    parser.add_argument(
        "--ledgers",
        default=str(ROOT / differential.LEDGER_ROOT),
        help="the runs directory",
    )
    args = parser.parse_args(argv[1:])
    try:
        baseline = differential.resolve_tree(args.baseline)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return differential.EXIT_COULD_NOT_RUN
    recorded = ledgers(Path(args.ledgers))
    if not recorded:
        print(f"no ledgers under {args.ledgers}", file=sys.stderr)
        return differential.EXIT_COULD_NOT_RUN
    result = replay_ledgers(recorded, differential.Trees(baseline, ROOT))
    slowest = sorted(result.finished, key=lambda ledger: ledger.seconds, reverse=True)
    print(
        f"{result.seconds:.0f}s for the run; slowest: "
        + ", ".join(
            f"{ledger.task.label} {ledger.seconds:.0f}s"
            for ledger in slowest[:SHOWN_SLOWEST]
        ),
        file=sys.stderr,
    )
    differences = sum(len(ledger.result) for ledger in result.finished)
    print(f"{len(recorded)} ledgers, {differences} differences")
    return (
        differential.EXIT_DIFFERENCE if differences else differential.EXIT_NO_DIFFERENCE
    )


if __name__ == "__main__":
    raise SystemExit(differential.exit_code(main, sys.argv))
