#!/usr/bin/env python3
"""Run the three contract nets at the same time against one baseline tree, and report them as one.

Usage: harness/contract-nets.py --baseline TREE

The ledger replay and the two fuzz nets each run as a process of their own,
with their own inputs and scratch folders; both trees are only read. The
replay runs on two workers fewer than the cores, which leaves one core to
each fuzz net; a VERIFY_HARNESS_WORKERS already set is kept. A net's
progress lines reach the terminal as they are written. When all three have
ended, each net's own output prints in a fixed order, then one line per net
with its count, its verdict and its seconds, then the verdict of the set.

Exit 0 when no net found a difference, 1 when one did, 2 when a net could not
run; the three codes are the nets' own, named in differential.py. An
interrupt ends the nets too, and what each had printed by then is shown.

The seconds of each net and of the set are written to a file of their own
under .scratch/contract-net-times/ at the repository root, which git ignores. A net's
seconds are its seconds beside the two others. TREE is a checkout of the
reference, typically a git worktree at the last commit. Stdlib only. Tested
by tests/test_contract_nets.py.
"""

import argparse
import functools
import os
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import differential  # noqa: E402
from task_runner import (  # noqa: E402
    WORKERS_VAR,
    FinishedTask,
    RunResult,
    Task,
    TaskRunner,
)
from verify_harness.battery import run_file_name, write_run  # noqa: E402
from verify_harness.text import SCRATCH  # noqa: E402

# The nets in the order they are reported: the name shown, and the script.
NETS = (
    ("replay-ledgers", "replay-ledgers.py"),
    ("fuzz-handoff", "fuzz-handoff.py"),
    ("fuzz-grading", "fuzz-grading.py"),
)
# The per-checkout folder of the nets' seconds, one JSON file per run.
TIMES_DIR = SCRATCH / "contract-net-times"
SECONDS_DIGITS = 3
SECONDS_PER_MINUTE = 60
VERDICTS = {
    differential.EXIT_NO_DIFFERENCE: "no difference",
    differential.EXIT_DIFFERENCE: "differences",
}

EndedNet = subprocess.CompletedProcess[str]
# The call that runs one net's script against the baseline to its end and
# returns its exit code and stdout.
StartNet = Callable[[Path, Path], EndedNet]


def net_environment(environ: Mapping[str, str], cores: int) -> dict[str, str]:
    """Return a net's environment: the caller's, with the workers set so the nets that use one core each keep theirs."""
    # The replay sizes itself from every core and would leave the two fuzz
    # nets a small share of them. A count the caller set is left as it is.
    if WORKERS_VAR in environ:
        return dict(environ)
    return {**environ, WORKERS_VAR: str(max(1, cores - (len(NETS) - 1)))}


def _start_net(script: Path, baseline: Path) -> EndedNet:
    # stderr stays the terminal's, so a net's progress shows while it runs.
    return subprocess.run(
        [sys.executable, str(script), "--baseline", str(baseline)],
        stdout=subprocess.PIPE,
        text=True,
        check=False,
        env=net_environment(os.environ, os.cpu_count() or 1),
    )


def verdict(code: int) -> str:
    """Say what a net's exit code means: no difference, differences, or that it could not run."""
    if code < 0:
        return f"could not run (ended by signal {-code})"
    return VERDICTS.get(code, f"could not run (exit {code})")


def duration(seconds: float) -> str:
    """Render seconds as minutes and seconds."""
    minutes, rest = divmod(round(seconds), SECONDS_PER_MINUTE)
    return f"{minutes}m {rest:02d}s"


def count_line(stdout: str) -> str:
    """Return the last line a net printed, which holds its count."""
    lines = stdout.strip().splitlines()
    return lines[-1] if lines else "printed nothing"


def run_nets(
    baseline: Path, start_net: StartNet, clock: Callable[[], float]
) -> RunResult[EndedNet]:
    """Run every net beside the others against the baseline, naming each on stderr as it ends."""
    ended: dict[str, EndedNet] = {}

    def start(name: str, script: str) -> EndedNet:
        net = start_net(HERE / script, baseline)
        ended[name] = net
        return net

    def report(net: FinishedTask[EndedNet]) -> None:
        print(
            f"contract-nets: {net.task.label} ended after {duration(net.seconds)}: "
            f"{verdict(net.result.returncode)}.",
            file=sys.stderr,
        )

    tasks = [
        Task(name, functools.partial(start, name, script), parallel=True)
        for name, script in NETS
    ]
    try:
        return TaskRunner(len(tasks), clock).run(tasks, report=report)
    except BaseException:
        # An interrupt reaches the nets too, and each prints what it found
        # before it ends: that output is shown, not dropped.
        for name, _ in NETS:
            if name in ended:
                print_output(name, ended[name])
        raise


def exit_code(result: RunResult[EndedNet]) -> int:
    """Return the set's exit code: a net that could not run outranks a difference."""
    codes = {net.result.returncode for net in result.finished}
    if codes <= {differential.EXIT_NO_DIFFERENCE}:
        return differential.EXIT_NO_DIFFERENCE
    if codes <= {differential.EXIT_NO_DIFFERENCE, differential.EXIT_DIFFERENCE}:
        return differential.EXIT_DIFFERENCE
    return differential.EXIT_COULD_NOT_RUN


def set_verdict(result: RunResult[EndedNet]) -> str:
    """Say the set's verdict in words."""
    code = exit_code(result)
    return VERDICTS.get(code, "a net could not run")


def print_output(name: str, net: EndedNet) -> None:
    """Print one net's own output under its name."""
    print(f"--- {name}")
    print(net.stdout.rstrip())


def print_report(result: RunResult[EndedNet]) -> None:
    """Print each net's own output in the nets' order, then one line per net and the set's verdict."""
    for net in result.finished:
        print_output(net.task.label, net.result)
    print()
    width = max(len(name) for name, _ in NETS)
    for net in result.finished:
        print(
            f"{net.task.label:<{width}}  {duration(net.seconds):>8}  "
            f"{verdict(net.result.returncode)}: {count_line(net.result.stdout)}"
        )
    print(f"contract nets: {set_verdict(result)}, {duration(result.seconds)}")


def run_record(result: RunResult[EndedNet], started: datetime) -> dict[str, object]:
    """Build the record of one run: its start, its verdict, the set's seconds and each net's."""
    return {
        "started": started.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": set_verdict(result),
        "seconds": round(result.seconds, SECONDS_DIGITS),
        "nets": [
            [
                net.task.label,
                round(net.seconds, SECONDS_DIGITS),
                verdict(net.result.returncode),
            ]
            for net in result.finished
        ],
    }


def record_times(result: RunResult[EndedNet], started: datetime, folder: Path) -> None:
    """Write the run's seconds to their own file; a failed write never changes the verdict."""
    name = run_file_name(started, os.getpid())
    try:
        write_run(folder, name, run_record(result, started))
    except OSError as error:
        print(
            f"contract-nets: the seconds were not written to {folder.name}/{name}: "
            f"{error}. The verdict does not depend on them.",
            file=sys.stderr,
        )


def main(
    argv: list[str],
    start_net: StartNet = _start_net,
    folder: Path = TIMES_DIR,
    clock: Callable[[], float] = time.monotonic,
) -> int:
    """Run the nets and report them; exit 1 on a difference, 2 when a net could not run."""
    parser = argparse.ArgumentParser(
        description="run the contract nets at the same time"
    )
    parser.add_argument(
        "--baseline", required=True, help="a checkout to compare against"
    )
    args = parser.parse_args(argv[1:])
    try:
        baseline = differential.resolve_tree(args.baseline)
    except ValueError as exc:
        print(f"contract-nets: {exc}. No net was started.", file=sys.stderr)
        return differential.EXIT_COULD_NOT_RUN
    started = datetime.now(UTC)
    result = run_nets(baseline, start_net, clock)
    print_report(result)
    record_times(result, started, folder)
    return exit_code(result)


if __name__ == "__main__":
    raise SystemExit(differential.exit_code(main, sys.argv))
