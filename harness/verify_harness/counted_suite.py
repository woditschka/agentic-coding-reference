"""Run one unittest suite as Python would, and print how many of its tests started a process.

    counted_suite.py -m unittest NAME...    the named classes, from the working directory
    counted_suite.py SCRIPT                 one suite script

A process started in setUpClass or setUpModule belongs to no test and is not
counted. The count is the last line on stderr. The battery holds it to the limits in
harness/pyramid-limits.toml, so the measure costs no run of its own.
"""

import atexit
import runpy
import sys
import unittest
from pathlib import Path

PROCESS_EVENTS = frozenset(
    {"subprocess.Popen", "os.fork", "os.posix_spawn", "os.system"}
)
MODULE_FLAG = "-m"


class ProcessCount:
    """The processes started so far, and the tests that started at least one."""

    def __init__(self) -> None:
        """Start at zero of each."""
        self.processes = 0
        self.tests = 0

    def hear(self, event: str, _args: object) -> None:
        """Count one audit event when it starts a process."""
        if event in PROCESS_EVENTS:
            self.processes += 1

    def report(self) -> None:
        """Print the count of tests in the form the suite runner reads."""
        print(f"Started a process: {self.tests} tests", file=sys.stderr)


def count_tests(count: ProcessCount) -> None:
    """Make every test from here on add itself to the count when it starts a process."""
    run = unittest.TestCase.run

    def counted(
        self: unittest.TestCase, result: unittest.TestResult | None = None
    ) -> unittest.TestResult | None:
        before = count.processes
        try:
            return run(self, result)
        finally:
            count.tests += count.processes > before

    unittest.TestCase.run = counted  # type: ignore[method-assign]


def main(argv: list[str]) -> None:
    """Install the count, then run the module or the script as the interpreter would."""
    count = ProcessCount()
    sys.addaudithook(count.hear)
    count_tests(count)
    atexit.register(count.report)
    if argv[0] == MODULE_FLAG:
        sys.argv = argv[1:]
        sys.path[0] = str(Path.cwd())
        runpy.run_module(argv[1], run_name="__main__", alter_sys=True)
    else:
        sys.argv = argv
        sys.path[0] = str(Path(argv[0]).resolve().parent)
        runpy.run_path(argv[0], run_name="__main__")


if __name__ == "__main__":
    main(sys.argv[1:])
