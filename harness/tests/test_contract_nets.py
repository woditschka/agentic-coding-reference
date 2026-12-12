#!/usr/bin/env python3
"""The contract nets run as one: started at the same time, reported in a fixed order, one verdict, one record."""

import contextlib
import io
import itertools
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _loader import ROOT, load

REPO = ROOT.parent

nets = load("contract_nets", "contract-nets.py")

NAMES = ["replay-ledgers", "fuzz-handoff", "fuzz-grading"]
A_WAIT_S = 5
NO_DIFFERENCE, DIFFERENCE, COULD_NOT_RUN = 0, 1, 2
A_SIGNAL = 9
STDERR_FD = 2
SOME_CORES = 8


class StandInNets:
    """Stands in for starting a net: each waits for the two others, then ends with its code."""

    def __init__(self, codes=None, before_ending=lambda _name: None):
        self.codes = codes or {}
        self.before_ending = before_ending
        self.started = []
        self.all_started = threading.Barrier(len(NAMES), timeout=A_WAIT_S)

    def start(self, script, baseline):
        self.started.append((script, baseline))
        self.all_started.wait()
        name = script.stem
        self.before_ending(name)
        code = self.codes.get(name, NO_DIFFERENCE)
        found = f"DIFF from {name}\n" if code == DIFFERENCE else ""
        return subprocess.CompletedProcess(
            [str(script)], code, f"{found}{name}: its count\n"
        )


def run_main(stand_in, baseline=REPO):
    """Run the command over stand-in nets; return its exit code, stdout, stderr and the records written."""
    out, err = io.StringIO(), io.StringIO()
    ticks = itertools.count()
    with (
        tempfile.TemporaryDirectory() as tmp,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        folder = Path(tmp) / "times"
        code = nets.main(
            ["contract-nets.py", "--baseline", str(baseline)],
            stand_in.start,
            folder,
            lambda: float(next(ticks)),
        )
        records = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(folder.glob("*.json"))
        ]
    return code, out.getvalue(), err.getvalue(), records


class Run(unittest.TestCase):
    def test_the_three_nets_are_started_at_the_same_time_against_the_baseline(self):
        stand_in = StandInNets()

        code, _, _, _ = run_main(stand_in)

        # A net that waited in vain for the two others would have raised.
        self.assertEqual(code, NO_DIFFERENCE)
        self.assertCountEqual([script.stem for script, _ in stand_in.started], NAMES)
        for script, baseline in stand_in.started:
            self.assertEqual(baseline, REPO)
            self.assertTrue(script.is_file())

    def test_no_difference_in_any_net_is_exit_0(self):
        code, out, _, _ = run_main(StandInNets())

        self.assertEqual(code, NO_DIFFERENCE)
        self.assertIn("contract nets: no difference", out)

    def test_a_difference_in_one_net_is_exit_1_and_its_output_is_printed(self):
        code, out, _, _ = run_main(StandInNets({"fuzz-handoff": DIFFERENCE}))

        self.assertEqual(code, DIFFERENCE)
        self.assertIn("DIFF from fuzz-handoff", out)
        self.assertIn("contract nets: differences", out)

    def test_a_net_that_could_not_run_outranks_a_difference(self):
        code, out, _, _ = run_main(
            StandInNets({"fuzz-handoff": DIFFERENCE, "fuzz-grading": COULD_NOT_RUN})
        )

        self.assertEqual(code, COULD_NOT_RUN)
        self.assertIn("could not run (exit 2): fuzz-grading: its count", out)
        self.assertIn("contract nets: a net could not run", out)

    def test_a_net_ended_by_a_signal_could_not_run(self):
        code, out, _, _ = run_main(StandInNets({"replay-ledgers": -A_SIGNAL}))

        self.assertEqual(code, COULD_NOT_RUN)
        self.assertIn("could not run (ended by signal 9)", out)

    def test_the_nets_are_reported_in_one_order_whichever_ended_first(self):
        others_ended = threading.Event()
        named = []

        def before_ending(name):
            # The first net in the report ends last.
            if name == NAMES[0]:
                others_ended.wait(A_WAIT_S)
            named.append(name)
            if len(named) == len(NAMES) - 1:
                others_ended.set()

        _, out, _, _ = run_main(StandInNets(before_ending=before_ending))

        headings = [line[4:] for line in out.splitlines() if line.startswith("--- ")]
        rows = [line.split()[0] for line in out.splitlines() if "its count" in line]
        self.assertEqual(named[-1], NAMES[0])
        self.assertEqual(headings, NAMES)
        self.assertEqual(rows[len(NAMES) :], NAMES)

    def test_a_net_that_printed_nothing_says_so(self):
        self.assertEqual(nets.count_line("\n"), "printed nothing")

    def test_a_tree_without_the_engine_is_exit_2_and_starts_no_net(self):
        stand_in = StandInNets()
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err, records = run_main(stand_in, baseline=tmp)

        self.assertEqual((code, stand_in.started, records), (COULD_NOT_RUN, [], []))
        self.assertIn("No net was started.", err)

    def test_an_interrupt_still_shows_what_the_ended_nets_printed(self):
        def before_ending(name):
            if name == NAMES[0]:
                raise KeyboardInterrupt

        stand_in = StandInNets({"fuzz-handoff": DIFFERENCE}, before_ending)
        out = io.StringIO()
        with (
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(KeyboardInterrupt),
        ):
            nets.run_nets(REPO, stand_in.start, lambda: 0.0)

        self.assertIn("--- fuzz-handoff\nDIFF from fuzz-handoff", out.getvalue())
        self.assertNotIn("--- replay-ledgers", out.getvalue())


class RealNet(unittest.TestCase):
    def test_a_started_net_has_its_stdout_kept_and_its_stderr_let_through(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            tempfile.TemporaryFile("w+") as terminal,
        ):
            script = Path(tmp) / "a-net.py"
            script.write_text(
                "import sys\nprint(sys.argv[1:])\nprint('progress', file=sys.stderr)\n",
                encoding="utf-8",
            )
            # The net inherits the process's own stderr, so a file stands in
            # for the terminal at the descriptor itself.
            sys.stderr.flush()
            real_stderr = os.dup(STDERR_FD)
            os.dup2(terminal.fileno(), STDERR_FD)
            try:
                ended = nets._start_net(script, REPO)
            finally:
                os.dup2(real_stderr, STDERR_FD)
                os.close(real_stderr)
            terminal.seek(0)
            shown = terminal.read()

        self.assertEqual(ended.stdout, f"{['--baseline', str(REPO)]}\n")
        self.assertEqual(shown, "progress\n")


class Workers(unittest.TestCase):
    """The replay leaves a core to each fuzz net, unless the caller set the workers."""

    def test_two_workers_fewer_than_the_cores_are_handed_to_a_net(self):
        environment = nets.net_environment({"PATH": "/bin"}, SOME_CORES)

        self.assertEqual(environment, {"PATH": "/bin", "VERIFY_HARNESS_WORKERS": "6"})

    def test_a_machine_with_few_cores_still_gets_one_worker(self):
        self.assertEqual(nets.net_environment({}, 2)["VERIFY_HARNESS_WORKERS"], "1")

    def test_a_count_the_caller_set_is_kept(self):
        environment = nets.net_environment({"VERIFY_HARNESS_WORKERS": "3"}, SOME_CORES)

        self.assertEqual(environment["VERIFY_HARNESS_WORKERS"], "3")

    def test_a_started_net_receives_that_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "a-net.py"
            script.write_text(
                "import os\nprint(os.environ['VERIFY_HARNESS_WORKERS'])\n",
                encoding="utf-8",
            )
            ended = nets._start_net(script, REPO)

        expected = nets.net_environment(os.environ, os.cpu_count() or 1)
        self.assertEqual(ended.stdout.strip(), expected["VERIFY_HARNESS_WORKERS"])


class Record(unittest.TestCase):
    def test_a_run_writes_one_record_with_each_nets_seconds_and_verdict(self):
        _, _, _, records = run_main(StandInNets({"replay-ledgers": DIFFERENCE}))

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["verdict"], "differences")
        self.assertEqual(
            [(name, verdict) for name, _, verdict in record["nets"]],
            [
                ("replay-ledgers", "differences"),
                ("fuzz-handoff", "no difference"),
                ("fuzz-grading", "no difference"),
            ],
        )
        # The counting clock ticks once per reading: every net took at least
        # one tick and the set spans them all.
        seconds = [seconds for _, seconds, _ in record["nets"]]
        self.assertTrue(all(each >= 1 for each in seconds))
        self.assertGreater(record["seconds"], max(seconds))

    def test_a_record_that_cannot_be_written_leaves_the_verdict(self):
        stand_in = StandInNets()
        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as err,
        ):
            not_a_folder = Path(tmp) / "times"
            not_a_folder.write_text("", encoding="utf-8")
            code = nets.main(
                ["contract-nets.py", "--baseline", str(REPO)],
                stand_in.start,
                not_a_folder,
            )

        self.assertEqual(code, NO_DIFFERENCE)
        self.assertIn("The verdict does not depend on them.", err.getvalue())


class Wording(unittest.TestCase):
    def test_seconds_read_as_minutes_and_seconds(self):
        self.assertEqual(
            [nets.duration(seconds) for seconds in (0, 59.6, 1145)],
            ["0m 00s", "1m 00s", "19m 05s"],
        )


if __name__ == "__main__":
    unittest.main()
