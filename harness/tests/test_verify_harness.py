#!/usr/bin/env python3
"""Tests for the battery itself: its step list, its verdict, the tools it needs, and the times it records."""

import ast
import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from _loader import ROOT, load

sys.path.insert(0, str(ROOT))
from _battery_support import SOME_MYPY_PATH
from verify_harness import battery, suite_runner, text
from verify_harness.checks import lint, suites, sync

verify_harness_launcher = load("verify_harness_launcher", "verify-harness.py")
PENDING_TOOLS_CHANGE = "?? tools/x.py\n"
CLEAN_TREE = ""
SOME_DEV_VIEW = "evals/results/TREND-dev.md"
SOME_DEV_RUN = "evals/results/runs/dev-x"


class QuickSuiteSkipProof(unittest.TestCase):
    """The tools and eval suites skip under --quick only on a joint clean-tree proof."""

    def _battery(self, quick):
        return battery.Battery(quick=quick, strict=False)

    def _quiet(self):
        import contextlib
        import io

        sink = io.StringIO()
        return contextlib.redirect_stdout(sink), sink

    def test_no_proof_outside_quick(self):
        import unittest.mock as mock

        with mock.patch.object(suites, "git_status", return_value=CLEAN_TREE):
            self.assertIsNone(suites._quick_skip_proof(self._battery(quick=False)))

    def test_pending_change_blocks_the_proof(self):
        import unittest.mock as mock

        with mock.patch.object(
            suites, "git_status", return_value=PENDING_TOOLS_CHANGE
        ) as gs:
            self.assertIsNone(suites._quick_skip_proof(self._battery(quick=True)))
        gs.assert_called_once_with("tools/", "evals/")

    def test_clean_trees_yield_the_proof_in_quick(self):
        import unittest.mock as mock

        with mock.patch.object(suites, "git_status", return_value=CLEAN_TREE):
            self.assertIsNotNone(suites._quick_skip_proof(self._battery(quick=True)))

    def test_tools_suites_skip_runs_nothing(self):
        import unittest.mock as mock

        b = self._battery(quick=True)
        redirect, _ = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites.subprocess, "run", side_effect=AssertionError("ran a suite")
            ),
            redirect,
        ):
            suites.check_tools_suites(b)
        self.assertFalse(b.failed)

    def test_eval_suites_skip_runs_nothing_without_dev_artifacts(self):
        import unittest.mock as mock

        b = self._battery(quick=True)
        redirect, _ = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(suites, "_dev_artifacts", return_value=[]),
            mock.patch.object(
                suites.subprocess, "run", side_effect=AssertionError("ran a suite")
            ),
            redirect,
        ):
            suites.check_eval_suites(b)
        self.assertFalse(b.failed)

    def test_eval_suites_validate_views_when_dev_artifacts_exist(self):
        import subprocess as sp
        import unittest.mock as mock

        b = self._battery(quick=True)
        calls = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            return sp.CompletedProcess(cmd, 0, stdout="", stderr="")

        redirect, out = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites,
                "_dev_artifacts",
                return_value=[SOME_DEV_VIEW],
            ),
            mock.patch.object(suites.subprocess, "run", side_effect=fake_run),
            redirect,
        ):
            suites.check_eval_suites(b)
        self.assertFalse(b.failed)
        self.assertEqual(len(calls), 1)
        self.assertIn("--check", calls[0])
        self.assertIn("git-invisible", out.getvalue())

    def test_a_tracked_dev_page_or_run_is_named_and_a_released_one_is_not(self):
        import subprocess as sp
        import unittest.mock as mock

        local = [
            f"{SOME_DEV_RUN}/result.json",
            SOME_DEV_VIEW,
            "evals/results/TRIAL-a-trial-dev.md",
        ]
        released = ["evals/results/TREND.md", "evals/results/TRIAL-a-trial.md"]
        listed = sp.CompletedProcess([], 0, stdout="\n".join(local + released))
        with mock.patch.object(suites.subprocess, "run", return_value=listed):
            self.assertEqual(suites._tracked_dev_runs(), local)

    def test_eval_suites_fail_on_drifted_dev_views(self):
        import subprocess as sp
        import unittest.mock as mock

        b = self._battery(quick=True)
        import contextlib
        import io

        sink = io.StringIO()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites,
                "_dev_artifacts",
                return_value=[SOME_DEV_RUN],
            ),
            mock.patch.object(
                suites.subprocess,
                "run",
                return_value=sp.CompletedProcess([], 1, stdout="", stderr="drift"),
            ),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            suites.check_eval_suites(b)
        self.assertTrue(b.failed)


class StepTimes(unittest.TestCase):
    """A step's time runs from its header to the next header or the closing read."""

    def _battery(self, ticks):
        return battery.Battery(quick=False, clock=iter(ticks).__next__)

    def test_a_step_ends_where_the_next_header_starts(self):
        b = self._battery([10.0, 12.5, 20.0])
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("first")
            b.note("second")
            seconds = b.step_seconds()
        self.assertEqual(seconds, [("first", 2.5), ("second", 7.5)])

    def test_reading_twice_counts_the_last_step_once(self):
        b = self._battery([0.0, 3.0])
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("only")
            b.step_seconds()
            seconds = b.step_seconds()
        self.assertEqual(seconds, [("only", 3.0)])

    def test_a_step_of_a_second_or_more_prints_its_time_as_it_ends(self):
        b = self._battery([0.0, 0.5, 4.0])
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            b.note("fast")
            b.note("slow")
            b.note("next")
        self.assertEqual(
            sink.getvalue().splitlines(),
            ["== fast ==", "== slow ==", "  took 3.5s", "== next =="],
        )

    def test_no_step_gives_no_times(self):
        self.assertEqual(self._battery([]).step_seconds(), [])

    def test_report_lists_slow_steps_slowest_first_and_sums_all(self):
        b = self._battery([0.0, 0.5, 2.5, 12.5])
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            b.note("fast")
            b.note("slow")
            b.note("slowest")
            verify_harness_launcher._step_times(b)
        lines = sink.getvalue().splitlines()[-3:]
        self.assertEqual(
            lines,
            ["     10.0s  slowest", "      2.0s  slow", "     12.5s  all 3 steps"],
        )


class RunTimesFile(unittest.TestCase):
    """A finished run writes its times to a file of its own, named by its start."""

    SOME_START = datetime(2026, 12, 11, 9, 30, 5, tzinfo=UTC)
    SOME_COMMIT = "0" * 40
    SOME_PID = 4242
    SOME_NAME = "20261211T093005Z-4242.json"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "battery-times"

    def _finished(self, *, quick=False, failed=False):
        b = battery.Battery(quick=quick, clock=iter([0.0, 1.25, 4.0]).__next__)
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            b.note("first")
            b.note("second")
            if failed:
                b.fail("some problem")
        return b

    def _record(self, b):
        with contextlib.redirect_stdout(io.StringIO()):
            return battery.run_record(
                b, started=self.SOME_START, commit=self.SOME_COMMIT, dirty=True
            )

    def test_record_names_the_run_and_each_step(self):
        self.assertEqual(
            self._record(self._finished()),
            {
                "started": "2026-12-11T09:30:05Z",
                "commit": self.SOME_COMMIT,
                "dirty": True,
                "mode": "full",
                "strict": False,
                "verdict": "pass",
                "seconds": 4.0,
                "steps": [["first", 1.25], ["second", 2.75]],
                "suites": {},
            },
        )

    def test_record_carries_a_quick_mode_and_a_failed_verdict(self):
        record = self._record(self._finished(quick=True, failed=True))
        self.assertEqual((record["mode"], record["verdict"]), ("quick", "fail"))

    def test_file_name_is_the_start_time_and_the_process(self):
        name = battery.run_file_name(self.SOME_START, self.SOME_PID)
        self.assertEqual(name, self.SOME_NAME)

    def test_a_run_is_written_as_one_json_file_in_a_new_folder(self):
        record = self._record(self._finished())
        path = battery.write_run(self.folder, self.SOME_NAME, record)
        self.assertEqual(path, self.folder / self.SOME_NAME)
        self.assertEqual(json.loads(path.read_text()), record)

    def test_an_existing_file_of_that_name_is_refused_and_kept(self):
        first = self._record(self._finished())
        battery.write_run(self.folder, self.SOME_NAME, first)
        with self.assertRaises(FileExistsError):
            battery.write_run(
                self.folder, self.SOME_NAME, self._record(self._finished(failed=True))
            )
        self.assertEqual(json.loads((self.folder / self.SOME_NAME).read_text()), first)

    def test_a_link_at_the_file_name_is_refused_and_its_target_untouched(self):
        self.folder.mkdir()
        target = self.folder.parent / "elsewhere"
        target.write_text("")
        (self.folder / self.SOME_NAME).symlink_to(target)
        with self.assertRaises(OSError):
            battery.write_run(
                self.folder, self.SOME_NAME, self._record(self._finished())
            )
        self.assertEqual(target.read_text(), "")

    def test_an_unwritable_folder_is_reported_and_does_not_raise(self):
        missing_parent = self.folder.parent / "absent" / "absent" / "battery-times"
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._record_times(
                self._finished(), self.SOME_START, missing_parent
            )
        self.assertIn(
            "The step times were not written to battery-times/", sink.getvalue()
        )


class RunTimesFolder(unittest.TestCase):
    """The run files stay inside the checkout and out of git."""

    def test_a_link_in_place_of_the_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            link = Path(tmp) / "battery-times"
            link.symlink_to(elsewhere, target_is_directory=True)
            with self.assertRaises(OSError):
                battery.write_run(link, "a-run.json", {})
            self.assertEqual(list(elsewhere.iterdir()), [])

    def test_a_link_in_place_of_the_folder_above_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            link = Path(tmp) / ".scratch"
            link.symlink_to(elsewhere, target_is_directory=True)
            with self.assertRaises(OSError):
                battery.write_run(link / "battery-times", "a-run.json", {})
            self.assertEqual(list(elsewhere.iterdir()), [])

    def test_the_repository_ignores_a_run_file(self):
        # A run file git reported would be a pending change, and the push
        # gate would find no recorded pass for the tree.
        git = shutil.which("git")
        self.assertIsNotNone(git)
        run_file = text.rel(battery.TIMES_DIR / "some-run.json")
        ignored = subprocess.run(
            [str(git), "check-ignore", "-q", run_file],
            cwd=battery.ROOT,
            check=False,
        )
        self.assertEqual(ignored.returncode, 0)

    def test_the_placeholder_gate_stays_out_of_the_run_files(self):
        self.assertTrue(sync._outside_placeholder_scan(battery.TIMES_DIR.parent))


class SuiteStepVerdict(unittest.TestCase):
    """A suite step fails on a failed job and on a test count that differs from the listing."""

    def _reported(self, outcome):
        b = battery.Battery(quick=False)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            count = suites._tree_outcome_passes(b, "some tree", outcome)
        return b, count, out.getvalue() + err.getvalue()

    def test_every_listed_test_run_passes_with_the_count(self):
        b, count, _ = self._reported(suite_runner.Outcome(ran=5, listed=5, failures=()))
        self.assertEqual((b.failed, count), (False, "5"))

    def test_fewer_tests_run_than_listed_fails_the_step(self):
        b, count, printed = self._reported(
            suite_runner.Outcome(ran=4, listed=5, failures=())
        )
        self.assertEqual((b.failed, count), (True, None))
        self.assertIn("ran 4 of the 5 tests", printed)

    def test_no_test_run_fails_the_step(self):
        b, count, _ = self._reported(suite_runner.Outcome(ran=0, listed=0, failures=()))
        self.assertEqual((b.failed, count), (True, None))

    def test_a_failed_job_fails_the_step_and_shows_its_output_without_control_bytes(
        self,
    ):
        outcome = suite_runner.Outcome(
            ran=5, listed=5, failures=(("a\x1b[2Jjob", "it broke\x1b[2J here\n"),)
        )
        b, count, printed = self._reported(outcome)
        self.assertEqual((b.failed, count), (True, None))
        self.assertIn("it broke[2J here", printed)
        self.assertNotIn("\x1b", printed)

    def test_a_tree_whose_classes_cannot_be_listed_runs_in_order_and_says_so(self):
        b = battery.Battery(quick=False)
        sink = io.StringIO()
        with (
            mock.patch.object(suites, "tree_jobs", return_value=None),
            mock.patch.object(
                suites, "_discovered_suite_passes", return_value="7"
            ) as discovered,
            contextlib.redirect_stdout(sink),
        ):
            count = suites._tree_suite_passes(b, Path("/some/tree"), "some tree")
        self.assertEqual(count, "7")
        discovered.assert_called_once()
        self.assertIn("could not be listed; run in order", sink.getvalue())


class VerdictAfterTheTimes(unittest.TestCase):
    """The verdict is printed even when the report of the times fails."""

    def test_a_failing_times_report_still_prints_the_verdict(self):
        launcher = verify_harness_launcher
        with (
            mock.patch.object(launcher, "_run_steps"),
            mock.patch.object(launcher, "_step_times", side_effect=RuntimeError),
            mock.patch.object(launcher, "_verdict", return_value=0) as verdict,
            self.assertRaises(RuntimeError),
        ):
            launcher.main(["verify-harness.py"])
        verdict.assert_called_once()


class SuiteTimesReport(unittest.TestCase):
    """A step's suite jobs are kept under its title and summed into job time and wait."""

    def _battery(self):
        b = battery.Battery(quick=False, clock=iter([0.0, 9.0, 20.0]).__next__)
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("tools unit suites")
            b.add_suite_times([("a: Slow", 6.0, True), ("a: Plain", 2.0, False)], 6.5)
            b.add_suite_times([("b: Other", 1.0, True)], 1.5)
            b.note("a step without suites")
        return b

    def test_runs_of_one_step_add_up_under_its_title(self):
        times = self._battery().suite_times()
        self.assertEqual(list(times), ["tools unit suites"])
        self.assertEqual(
            (times["tools unit suites"].work(), times["tools unit suites"].wall),
            (9.0, 8.0),
        )

    def test_the_record_holds_each_job_with_work_and_wait(self):
        with contextlib.redirect_stdout(io.StringIO()):
            record = battery.run_record(
                self._battery(), started=datetime.now(UTC), commit="", dirty=False
            )
        self.assertEqual(
            record["suites"],
            {
                "tools unit suites": {
                    "wall": 8.0,
                    "work": 9.0,
                    "jobs": [
                        ["a: Slow", 6.0, True],
                        ["a: Plain", 2.0, False],
                        ["b: Other", 1.0, True],
                    ],
                }
            },
        )

    def test_the_summary_states_wait_and_job_time_and_lists_the_slowest_job_first(self):
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._suite_times(self._battery())
        lines = sink.getvalue().splitlines()
        self.assertIn(
            "      8.0s waited for     9.0s of job time  tools unit suites "
            "(3 jobs, 2 beside others)",
            lines,
        )
        self.assertEqual(
            lines[lines.index("Slowest 3 suite jobs:") + 1],
            "      6.0s  a: Slow (tools unit suites, beside others)",
        )

    def test_a_run_without_suite_jobs_prints_no_summary(self):
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._suite_times(battery.Battery(quick=True))
        self.assertEqual(sink.getvalue(), "")


class StrictToolPresence(unittest.TestCase):
    """A missing or non-running lint tool fails under --strict and skips without it."""

    def _failed_when_absent(self, check, strict, on_path=False):
        """Run one check with the tool absent, or on PATH but failing to exec when on_path."""
        import contextlib
        import io
        import unittest.mock as mock

        b = battery.Battery(quick=False, strict=strict)
        sink = io.StringIO()
        which = SOME_MYPY_PATH if on_path else None
        with (
            mock.patch.object(lint.shutil, "which", return_value=which),
            mock.patch.object(
                lint.subprocess, "run", side_effect=FileNotFoundError(2, "No such file")
            ),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            check(b)
        return b.failed

    _GATED = (
        lint.check_bandit,
        lint.check_shellcheck,
        lint.check_ruff_format,
        lint.check_ruff_lint,
        lint.check_mypy,
    )

    def test_missing_tool_fails_under_strict(self):
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertTrue(self._failed_when_absent(check, strict=True))

    def test_missing_tool_only_skips_without_strict(self):
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertFalse(self._failed_when_absent(check, strict=False))

    def test_a_tool_on_path_that_does_not_exec_is_treated_as_missing(self):
        # A pipx shim whose venv interpreter was removed is found by PATH lookup
        # yet raises ENOENT on exec; the verdict must match a missing tool.
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertTrue(
                    self._failed_when_absent(check, strict=True, on_path=True)
                )
                self.assertFalse(
                    self._failed_when_absent(check, strict=False, on_path=True)
                )


def _load_launcher():
    spec = importlib.util.spec_from_file_location(
        "verify_harness_launcher", ROOT / "verify-harness.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _normalized(label):
    return "".join(ch for ch in re.sub(r"\(.*?\)", "", label).lower() if ch.isalnum())


def _header_steps(source):
    """Return the header's (id, label) pairs in step order, read from both columns."""
    header = source.split('"""')[1]
    table = header.split("re-enumerating:\n", 1)[1].split("\n\n", 1)[0]
    steps = []
    for line in table.splitlines():
        for column in (line[:41], line[41:]):
            match = re.match(r"^\s*(\d)([a-z]*)\s+(.+?)\s*$", column)
            if match:
                steps.append(((int(match.group(1)), match.group(2)), match.group(3)))
    return [label for _, label in sorted(steps, key=lambda step: step[0])]


def _dispatched_titles(source):
    """Return the note title of every step `_run_steps` dispatches, in order."""
    launcher = {
        n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)
    }
    return _titles_in(launcher["_run_steps"], launcher)


def _titles_in(function, launcher):
    titles = []
    for call in (
        s.value
        for s in function.body
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)
    ):
        if isinstance(call.func, ast.Attribute):
            titles.append(call.args[0].value)
        elif call.func.id in launcher:
            titles.extend(_titles_in(launcher[call.func.id], launcher))
        else:
            titles.append(_note_title(call.func.id))
    return titles


def _note_title(function_name):
    for path in (ROOT / "verify_harness" / "checks").glob("*.py"):
        for node in ast.parse(path.read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name == function_name:
                for call in ast.walk(node):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "note"
                    ):
                        argument = call.args[0]
                        if isinstance(argument, ast.JoinedStr):
                            argument = argument.values[0]
                        return argument.value
    raise AssertionError(f"no note title for {function_name}")


class LauncherHeader(unittest.TestCase):
    def test_the_header_lists_every_dispatched_step_in_order(self):
        source = (ROOT / "verify-harness.py").read_text()
        labels = _header_steps(source)
        titles = _dispatched_titles(source)
        self.assertEqual(len(labels), len(titles))
        for label, title in zip(labels, titles, strict=True):
            self.assertTrue(
                _normalized(title).startswith(_normalized(label)), (label, title)
            )


class LauncherVerdict(unittest.TestCase):
    def test_an_unknown_flag_is_a_usage_failure_with_exit_two(self):
        launcher = _load_launcher()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = launcher.main(["verify-harness.py", "--bogus"])
        self.assertEqual(code, 2)
        self.assertTrue(err.getvalue().startswith("FAIL: usage:"))

    def test_a_failed_run_ends_with_the_verdict_line(self):
        launcher = _load_launcher()
        b = battery.Battery(quick=False)
        b.failed = True
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = launcher._verdict(b)
        self.assertEqual(code, 1)
        self.assertIn("FAIL: verify-harness: see failures above", err.getvalue())


if __name__ == "__main__":
    unittest.main()
