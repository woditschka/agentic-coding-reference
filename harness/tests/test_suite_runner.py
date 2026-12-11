#!/usr/bin/env python3
"""Pin how the battery's suite runner plans jobs, schedules them, and counts what ran."""

import itertools
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from _loader import ROOT

sys.path.insert(0, str(ROOT))

from verify_harness import suite_runner

SOME_FOLDER = Path("/some/toolbox")
SOME_CORES = 4
A_JOBS_DWELL_S = 0.05


def finished(ran=0, *, code=0, out=""):
    """Return a suite process that ended with this many tests run."""
    summary = f"Ran {ran} tests in 0.001s\n" if ran else ""
    return subprocess.CompletedProcess([], code, stdout=out, stderr=summary)


def job(label, *, parallel, tests=None):
    return suite_runner.Job(
        label=label,
        argv=("run", label),
        cwd=SOME_FOLDER,
        parallel=parallel,
        tests=tests,
    )


class WorkerCount(unittest.TestCase):
    """The variable sets the jobs run at once; anything else leaves the core count."""

    def test_a_positive_number_is_taken(self):
        self.assertEqual(suite_runner.worker_count({suite_runner.WORKERS_VAR: "1"}), 1)

    def test_zero_text_and_absence_fall_back_to_the_cores(self):
        cores = suite_runner.os.cpu_count() or 1
        for environ in (
            {},
            {suite_runner.WORKERS_VAR: "0"},
            {suite_runner.WORKERS_VAR: "x"},
            {suite_runner.WORKERS_VAR: "\u00b2"},
            {suite_runner.WORKERS_VAR: "9" * 5000},
        ):
            with self.subTest(environ=environ):
                self.assertEqual(suite_runner.worker_count(environ), cores)


class ScriptMark(unittest.TestCase):
    """A suite script runs beside others when its file is marked and no class opts out."""

    def test_a_file_assigning_the_mark_at_its_top_level_is_marked(self):
        source = "from tests.marks import parallel_safe\nsuite_mark = parallel_safe\n"
        self.assertTrue(suite_runner.is_marked(source))

    def test_one_class_opting_out_holds_the_whole_script_in_order(self):
        source = (
            "suite_mark = parallel_safe\n@parallel_safe(False)\nclass A:\n    pass\n"
        )
        self.assertFalse(suite_runner.is_marked(source))

    def test_every_form_of_opting_out_holds_the_whole_script_in_order(self):
        marked = "suite_mark = parallel_safe\n"
        sources = (
            marked + "@marks.parallel_safe(False)\nclass A:\n    pass\n",
            marked + "@parallel_safe(target=False)\nclass A:\n    pass\n",
            marked
            + "if True:\n    @parallel_safe(False)\n    class A:\n        pass\n",
            marked + "suite_mark = None\n",
            marked + "suite_mark: object = None\n",
        )
        for source in sources:
            with self.subTest(source=source):
                self.assertFalse(suite_runner.is_marked(source))

    def test_a_class_mark_alone_an_alias_a_comment_and_broken_source_do_not_mark(self):
        sources = (
            "@parallel_safe\nclass A:\n    pass\n",
            "suite_mark = some_alias\n",
            "suite_mark = True\n",
            "class A:\n    suite_mark = parallel_safe\n",
            "# suite_mark = parallel_safe\n",
            "def broken(:\n",
        )
        for source in sources:
            with self.subTest(source=source):
                self.assertFalse(suite_runner.is_marked(source))


class TreePlan(unittest.TestCase):
    """A marked file's classes get a job each; every other class shares one serial job."""

    def _plan(self, classes):
        return suite_runner.plan_tree(json.dumps(classes), SOME_FOLDER)

    def test_marked_classes_run_alone_and_unmarked_ones_together_first(self):
        jobs = self._plan(
            {
                "tests.a.Slow": [3, True],
                "tests.b.Plain": [2, False],
                "tests.c.Other": [5, False],
            }
        )
        self.assertEqual(
            [(j.argv[3:], j.parallel, j.tests) for j in jobs],
            [
                (("tests.b.Plain", "tests.c.Other"), False, 7),
                (("tests.a.Slow",), True, 3),
            ],
        )

    def test_an_unmarked_tree_is_one_serial_job_holding_every_test(self):
        jobs = self._plan({"tests.a.One": [4, False], "tests.b.Two": [1, False]})
        self.assertEqual([(j.parallel, j.tests) for j in jobs], [(False, 5)])

    def test_a_listing_with_a_second_line_gives_no_plan(self):
        # A test file that prints while it is imported could pass for the listing.
        listing = "a test file printed this\n" + json.dumps({"tests.a.One": [1, True]})
        self.assertIsNone(suite_runner.plan_tree(listing, SOME_FOLDER))

    def test_a_class_name_that_is_no_dotted_name_gives_no_plan(self):
        for name in ("--locals", "-k", "tests.a.\x1b[2JOne", "tests a.One", ""):
            with self.subTest(name=name):
                listing = json.dumps({name: [1, True]})
                self.assertIsNone(suite_runner.plan_tree(listing, SOME_FOLDER))

    def test_a_failed_import_an_empty_tree_and_a_malformed_listing_give_no_plan(self):
        listings = (
            json.dumps({"unittest.loader._FailedTest": [1, False]}),
            json.dumps({}),
            "not json",
            "",
            json.dumps({"tests.a.One": [1]}),
            json.dumps({"tests.a.One": ["1", True]}),
        )
        for listing in listings:
            with self.subTest(listing=listing):
                self.assertIsNone(suite_runner.plan_tree(listing, SOME_FOLDER))

    def test_a_listing_process_that_fails_gives_no_plan(self):
        jobs = suite_runner.tree_jobs(
            SOME_FOLDER, run=lambda argv, cwd: finished(code=1)
        )
        self.assertIsNone(jobs)


class ScriptPlan(unittest.TestCase):
    """A suite script is one job, beside the others only when its source is marked."""

    def test_each_script_is_a_job_scheduled_by_its_mark(self):
        with tempfile.TemporaryDirectory() as tmp:
            marked = Path(tmp) / "test_marked.py"
            plain = Path(tmp) / "test_plain.py"
            marked.write_text("suite_mark = parallel_safe\n")
            plain.write_text("x = 1\n")
            jobs = suite_runner.script_jobs([marked, plain], SOME_FOLDER)
        self.assertEqual(
            [(j.label, j.parallel, j.tests) for j in jobs],
            [(str(marked), True, None), (str(plain), False, None)],
        )


class Schedule(unittest.TestCase):
    """Serial jobs never overlap one another; parallel jobs run beside them."""

    def test_serial_jobs_run_in_order_and_never_two_at_once(self):
        running, most, order = [0], [0], []
        lock = threading.Lock()

        def run(argv, _cwd):
            with lock:
                running[0] += 1
                most[0] = max(most[0], running[0])
                order.append(argv[1])
            # Long enough for a job started beside this one to be counted.
            time.sleep(A_JOBS_DWELL_S)
            with lock:
                running[0] -= 1
            return finished(1)

        jobs = [job(name, parallel=False) for name in ("first", "second", "third")]
        suite_runner.run_jobs(jobs, workers=SOME_CORES, run=run)
        self.assertEqual((order, most[0]), (["first", "second", "third"], 1))

    def test_an_interrupt_stops_the_chain_after_the_job_it_is_in(self):
        started = []

        def run(argv, _cwd):
            started.append(argv[1])
            if argv[1] == "interrupted":
                raise KeyboardInterrupt
            time.sleep(A_JOBS_DWELL_S)
            return finished(1)

        jobs = [
            job("first", parallel=False),
            job("second", parallel=False),
            job("interrupted", parallel=True),
        ]
        with self.assertRaises(KeyboardInterrupt):
            suite_runner.run_jobs(jobs, workers=SOME_CORES, run=run)
        self.assertNotIn("second", started)

    def test_parallel_jobs_overlap_the_serial_chain(self):
        both_started = threading.Barrier(2, timeout=5)

        def run(_argv, _cwd):
            both_started.wait()
            return finished(1)

        jobs = [job("serial", parallel=False), job("beside", parallel=True)]
        outcome = suite_runner.run_jobs(jobs, workers=SOME_CORES, run=run)
        self.assertEqual(outcome.ran, 2)

    def test_one_worker_still_runs_every_job(self):
        jobs = [
            job("a", parallel=False),
            job("b", parallel=True),
            job("c", parallel=True),
        ]
        outcome = suite_runner.run_jobs(
            jobs, workers=1, run=lambda argv, cwd: finished(2)
        )
        self.assertEqual(outcome.ran, 6)


class Tally(unittest.TestCase):
    """The run adds up what ran, holds it against what was listed, and keeps each failure."""

    def _run(self, results):
        return lambda argv, cwd: results[argv[1]]

    def test_tests_run_are_summed_and_match_the_listing(self):
        jobs = [job("a", parallel=False, tests=3), job("b", parallel=True, tests=2)]
        outcome = suite_runner.run_jobs(
            jobs,
            workers=SOME_CORES,
            run=self._run({"a": finished(3), "b": finished(2)}),
        )
        self.assertEqual(
            (outcome.ran, outcome.listed, outcome.dropped()), (5, 5, False)
        )

    def test_a_count_a_test_echoed_before_the_jobs_own_is_not_taken(self):
        echoed = subprocess.CompletedProcess(
            [], 0, stdout="", stderr="Ran 99 tests in 0.1s\nRan 2 tests in 0.2s\n"
        )
        jobs = [job("a", parallel=True, tests=2)]
        outcome = suite_runner.run_jobs(
            jobs, workers=SOME_CORES, run=self._run({"a": echoed})
        )
        self.assertEqual((outcome.ran, outcome.dropped()), (2, False))

    def test_a_job_that_ran_fewer_tests_than_listed_is_a_drop(self):
        jobs = [job("a", parallel=True, tests=3)]
        outcome = suite_runner.run_jobs(
            jobs, workers=SOME_CORES, run=self._run({"a": finished(2)})
        )
        self.assertTrue(outcome.dropped())

    def test_jobs_without_a_listed_count_are_never_a_drop(self):
        jobs = [job("a", parallel=False), job("b", parallel=False, tests=1)]
        outcome = suite_runner.run_jobs(
            jobs,
            workers=SOME_CORES,
            run=self._run({"a": finished(9), "b": finished(1)}),
        )
        self.assertEqual((outcome.listed, outcome.dropped()), (None, False))

    def test_failures_keep_label_and_output_serial_jobs_first(self):
        jobs = [
            job("beside", parallel=True),
            job("serial", parallel=False),
            job("passing", parallel=True),
        ]
        results = {
            "beside": finished(1, code=1, out="beside broke\n"),
            "serial": finished(1, code=1, out="serial broke\n"),
            "passing": finished(1),
        }
        outcome = suite_runner.run_jobs(
            jobs, workers=SOME_CORES, run=self._run(results)
        )
        self.assertEqual([label for label, _ in outcome.failures], ["serial", "beside"])
        self.assertIn("beside broke", outcome.failures[1][1])


class Times(unittest.TestCase):
    """Each job's own time is kept beside the time the whole run took."""

    def test_every_job_is_timed_with_its_label_and_schedule(self):
        ticks = itertools.count()
        jobs = [job("serial", parallel=False), job("beside", parallel=True)]
        outcome = suite_runner.run_jobs(
            jobs,
            workers=1,
            run=lambda _argv, _cwd: finished(1),
            clock=lambda: float(next(ticks)),
        )
        self.assertEqual(
            [(t.label, t.parallel) for t in outcome.times],
            [("serial", False), ("beside", True)],
        )
        self.assertTrue(all(t.seconds > 0 for t in outcome.times))
        self.assertGreater(outcome.wall, max(t.seconds for t in outcome.times))


MARKS_MODULE = (ROOT.parent / "tools/agent-dev/tests/marks.py").read_text()
PASSING_TESTS = "    def test_a(self): pass\n    def test_b(self): pass\n"


class RealTree(unittest.TestCase):
    """The listing and the jobs agree with unittest on a real tree carrying the shipped mark."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tests = self.root / "tests"
        self.tests.mkdir()
        (self.tests / "__init__.py").write_text("")
        (self.tests / "marks.py").write_text(MARKS_MODULE)

    def _file(self, name, body):
        header = "import unittest\nfrom tests.marks import parallel_safe\n"
        (self.tests / name).write_text(header + body)

    def _schedule(self):
        jobs = suite_runner.tree_jobs(self.root)
        return {
            job.label.rsplit(".", 1)[-1]: job.parallel for job in jobs if job.parallel
        }, jobs

    def test_a_marked_and_an_unmarked_file_run_every_test_once(self):
        self._file(
            "test_marked.py",
            "suite_mark = parallel_safe\nclass Marked(unittest.TestCase):\n"
            + PASSING_TESTS,
        )
        self._file("test_plain.py", "class Plain(unittest.TestCase):\n" + PASSING_TESTS)
        beside, jobs = self._schedule()
        outcome = suite_runner.run_jobs(jobs, workers=SOME_CORES)
        self.assertEqual(list(beside), ["Marked"])
        self.assertEqual((outcome.ran, outcome.listed, outcome.failures), (4, 4, ()))

    def test_a_class_mark_counts_in_an_unmarked_file(self):
        self._file(
            "test_mixed.py",
            "@parallel_safe\nclass Beside(unittest.TestCase):\n"
            + PASSING_TESTS
            + "class InOrder(unittest.TestCase):\n"
            + PASSING_TESTS,
        )
        beside, _ = self._schedule()
        self.assertEqual(list(beside), ["Beside"])

    def test_a_class_opts_out_of_a_marked_file(self):
        self._file(
            "test_mixed.py",
            "suite_mark = parallel_safe\n"
            "class Beside(unittest.TestCase):\n"
            + PASSING_TESTS
            + "@parallel_safe(False)\nclass InOrder(unittest.TestCase):\n"
            + PASSING_TESTS,
        )
        beside, _ = self._schedule()
        self.assertEqual(list(beside), ["Beside"])

    def test_a_subclass_does_not_inherit_its_parents_mark(self):
        self._file(
            "test_mixed.py",
            "@parallel_safe\nclass Parent(unittest.TestCase):\n"
            + PASSING_TESTS
            + "class Child(Parent):\n    def test_c(self): pass\n",
        )
        beside, _ = self._schedule()
        self.assertEqual(list(beside), ["Parent"])


class MarksModules(unittest.TestCase):
    """Each test tree carries its own copy of the mark, and the copies are one text."""

    def test_the_two_marks_modules_are_the_same_text(self):
        harness_marks = (ROOT / "tests" / "marks.py").read_text(encoding="utf-8")
        self.assertEqual(harness_marks, MARKS_MODULE)


if __name__ == "__main__":
    unittest.main()
