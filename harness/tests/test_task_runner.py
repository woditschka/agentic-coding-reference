#!/usr/bin/env python3
"""Pin the task runner's contract: sizing, order, the serial chain, reporting, errors and timing."""

import faulthandler
import itertools
import signal
import sys
import threading
import time
import unittest

from _loader import ROOT

sys.path.insert(0, str(ROOT))

import task_runner

SOME_CORES = 4
# Long enough for a task started beside another to be seen, and for a run to
# mark itself ended before a held task is let go.
A_DWELL_S = 0.05
A_WAIT_S = 5
# How long a held task waits for the run's end. Far above any delivery time of
# an interrupt on a loaded machine; a passing test never waits it out.
A_HELD_WAIT_S = 120
A_HANG_S = 120


def task(label, work=lambda: None, *, parallel):
    return task_runner.Task(label=label, work=work, parallel=parallel)


class TaskFailedError(Exception):
    """The error a failing task raises in these tests."""


def fail():
    raise TaskFailedError


def setUpModule():
    # A run that never returns fails this suite with every thread's stack,
    # in place of holding the battery.
    faulthandler.dump_traceback_later(A_HANG_S, exit=True)


def tearDownModule():
    faulthandler.cancel_dump_traceback_later()


class WorkerCount(unittest.TestCase):
    """The workers variable sizes a run; anything but a positive number means every core."""

    def test_a_positive_number_is_taken(self):
        self.assertEqual(task_runner.worker_count({task_runner.WORKERS_VAR: "1"}), 1)

    def test_zero_text_and_absence_fall_back_to_the_cores(self):
        cores = task_runner.os.cpu_count() or 1
        for environ in (
            {},
            {task_runner.WORKERS_VAR: "0"},
            {task_runner.WORKERS_VAR: "x"},
            {task_runner.WORKERS_VAR: "²"},
            {task_runner.WORKERS_VAR: "9" * 5000},
        ):
            with self.subTest(environ=environ):
                self.assertEqual(task_runner.worker_count(environ), cores)


class Results(unittest.TestCase):
    """Every task's own result comes back in the order given, whatever finished first."""

    def test_results_keep_the_given_order_and_reports_follow_the_finishing_order(self):
        second_reported = threading.Event()
        reported = []

        def report(finished_task):
            reported.append((finished_task.task.label, threading.get_ident()))
            if finished_task.task.label == "second":
                second_reported.set()

        tasks = [
            task("first", lambda: second_reported.wait(A_WAIT_S), parallel=True),
            task("second", lambda: "quick", parallel=True),
        ]
        result = task_runner.TaskRunner(SOME_CORES).run(tasks, report=report)

        self.assertEqual([done.task for done in result.finished], tasks)
        self.assertEqual([done.result for done in result.finished], [True, "quick"])
        self.assertEqual([done.position for done in result.finished], [0, 1])
        here = threading.get_ident()
        self.assertEqual(reported, [("second", here), ("first", here)])

    def test_serial_and_parallel_tasks_mixed_come_back_in_the_given_order(self):
        labels = ["beside-1", "serial-1", "beside-2", "serial-2"]
        tasks = [
            task(label, lambda label=label: label.upper(), parallel="beside" in label)
            for label in labels
        ]
        result = task_runner.TaskRunner(SOME_CORES).run(tasks)
        self.assertEqual(
            [done.result for done in result.finished], [x.upper() for x in labels]
        )

    def test_no_task_is_a_run_without_results(self):
        self.assertEqual(task_runner.TaskRunner(SOME_CORES).run([]).finished, ())


class Overlap:
    """Work that records how many of its kind ran at one time, and in which order."""

    def __init__(self, pause=lambda: time.sleep(A_DWELL_S)):
        self.pause = pause
        self.lock = threading.Lock()
        self.running = 0
        self.most = 0
        self.order = []

    def work(self, label):
        with self.lock:
            self.running += 1
            self.most = max(self.most, self.running)
            self.order.append(label)
        self.pause()
        with self.lock:
            self.running -= 1

    def tasks(self, labels, *, parallel):
        return [
            task(label, lambda label=label: self.work(label), parallel=parallel)
            for label in labels
        ]


class Schedule(unittest.TestCase):
    """Serial tasks never overlap one another; parallel tasks run beside them and each other."""

    def test_serial_tasks_run_in_order_and_never_two_at_once(self):
        overlap = Overlap()
        tasks = overlap.tasks(("first", "second", "third"), parallel=False)
        task_runner.TaskRunner(SOME_CORES).run(tasks)
        self.assertEqual(
            (overlap.order, overlap.most), (["first", "second", "third"], 1)
        )

    def test_parallel_tasks_run_at_the_same_time(self):
        both_started = threading.Barrier(2, timeout=A_WAIT_S)
        tasks = [task(label, both_started.wait, parallel=True) for label in "ab"]
        self.assertEqual(len(task_runner.TaskRunner(SOME_CORES).run(tasks).finished), 2)

    def test_a_parallel_task_runs_beside_the_serial_chain(self):
        both_started = threading.Barrier(2, timeout=A_WAIT_S)
        tasks = [
            task("serial", both_started.wait, parallel=False),
            task("beside", both_started.wait, parallel=True),
        ]
        self.assertEqual(len(task_runner.TaskRunner(SOME_CORES).run(tasks).finished), 2)

    def test_no_more_tasks_run_at_once_than_there_are_workers(self):
        # Each task waits for a second one, so two are seen at once for certain.
        overlap = Overlap(pause=threading.Barrier(2, timeout=A_WAIT_S).wait)
        tasks = overlap.tasks("abcdef", parallel=True)
        task_runner.TaskRunner(2).run(tasks)
        self.assertEqual((overlap.most, len(overlap.order)), (2, 6))

    def test_one_worker_runs_every_task_one_after_another(self):
        overlap = Overlap()
        tasks = [
            *overlap.tasks("a", parallel=False),
            *overlap.tasks("bc", parallel=True),
        ]
        result = task_runner.TaskRunner(1).run(tasks)
        self.assertEqual((overlap.most, len(result.finished)), (1, 3))

    def test_a_worker_count_below_one_runs_as_one(self):
        overlap = Overlap()
        result = task_runner.TaskRunner(0).run(overlap.tasks("ab", parallel=True))
        self.assertEqual((overlap.most, len(result.finished)), (1, 2))


class Errors(unittest.TestCase):
    """A task that raises ends the run: its error leaves, nothing new starts, what runs finishes."""

    def test_the_tasks_own_error_leaves_the_run(self):
        error = TaskFailedError("this one")

        def work():
            raise error

        with self.assertRaises(TaskFailedError) as raised:
            task_runner.TaskRunner(SOME_CORES).run([task("a", work, parallel=True)])
        self.assertIs(raised.exception, error)

    def test_a_serial_task_that_raises_stops_the_chain(self):
        started = []
        tasks = [
            task("raises", fail, parallel=False),
            task("after", lambda: started.append("after"), parallel=False),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(SOME_CORES).run(tasks)
        self.assertEqual(started, [])

    def test_a_task_waiting_for_a_worker_is_not_started(self):
        started = []
        tasks = [
            task("raises", fail, parallel=True),
            task("waiting", lambda: started.append("waiting"), parallel=True),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(1).run(tasks)
        self.assertEqual(started, [])

    def test_a_task_already_running_finishes_before_the_error_leaves(self):
        both_started = threading.Barrier(2, timeout=A_WAIT_S)
        finished = []

        def runs_on():
            both_started.wait()
            time.sleep(A_DWELL_S)
            finished.append("ran to its end")

        def raises():
            both_started.wait()
            raise TaskFailedError

        tasks = [task("on", runs_on, parallel=True), task("x", raises, parallel=True)]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(SOME_CORES).run(tasks)
        self.assertEqual(finished, ["ran to its end"])

    def test_a_task_reported_before_the_error_stays_reported(self):
        first_reported = threading.Event()
        reported = []

        def report(finished_task):
            reported.append(finished_task.task.label)
            first_reported.set()

        def raises_after_the_report():
            first_reported.wait(A_WAIT_S)
            raise TaskFailedError

        tasks = [
            task("first", parallel=True),
            task("raises", raises_after_the_report, parallel=True),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(SOME_CORES).run(tasks, report=report)
        self.assertEqual(reported, ["first"])

    def test_work_that_reads_the_runs_event_learns_that_the_run_ended(self):
        both_started = threading.Barrier(2, timeout=A_WAIT_S)
        ended = threading.Event()
        learned = []

        def reads_the_event():
            both_started.wait()
            learned.append(ended.wait(A_WAIT_S))

        def raises():
            both_started.wait()
            raise TaskFailedError

        tasks = [
            task("reads", reads_the_event, parallel=True),
            task("raises", raises, parallel=True),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(SOME_CORES).run(tasks, ended=ended)
        self.assertEqual(learned, [True])

    def test_an_error_from_the_clock_before_or_after_the_work_leaves_the_run(self):
        for fails_at in (1, 2):
            with self.subTest(worker_side_call=fails_at):
                calls = itertools.count(1)
                caller = threading.current_thread()

                def clock(calls=calls, caller=caller, fails_at=fails_at):
                    on_a_worker = threading.current_thread() is not caller
                    if on_a_worker and next(calls) == fails_at:
                        raise TaskFailedError
                    return 0.0

                runner = task_runner.TaskRunner(SOME_CORES, clock)
                with self.assertRaises(TaskFailedError):
                    runner.run([task("a", parallel=True)])


class EndedFromOutside(unittest.TestCase):
    """An interrupt or an error in the report ends the run with that error; the caller's own event ends it without one."""

    def held_then_after(self, ended, started, before_waiting=lambda: None):
        """Return a serial task that waits for the run's end, and one after it that must not start."""

        def held():
            started.append("held")
            before_waiting()
            ended.wait(A_HELD_WAIT_S)

        return [
            task("held", held, parallel=False),
            task("after", lambda: started.append("after"), parallel=False),
        ]

    @unittest.skipUnless(
        threading.current_thread() is threading.main_thread(),
        "an interrupt reaches the main thread alone",
    )
    def test_an_interrupt_while_waiting_ends_the_run_and_stops_the_chain(self):
        ended = threading.Event()
        started = []

        def interrupt():
            signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)

        tasks = self.held_then_after(ended, started, interrupt)
        with self.assertRaises(KeyboardInterrupt):
            task_runner.TaskRunner(SOME_CORES).run(tasks, ended=ended)
        self.assertEqual(started, ["held"])

    def test_an_error_from_the_report_ends_the_run_and_stops_the_chain(self):
        ended = threading.Event()
        held_started = threading.Event()
        started = []

        def report(_finished_task):
            raise TaskFailedError

        tasks = [
            task("quick", lambda: held_started.wait(A_WAIT_S), parallel=True),
            *self.held_then_after(ended, started, held_started.set),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(SOME_CORES).run(tasks, report=report, ended=ended)
        self.assertEqual(started, ["held"])

    def test_a_run_ended_by_its_caller_returns_the_tasks_that_finished(self):
        ended = threading.Event()
        started = []

        def ends_the_run():
            ended.set()
            return "finished"

        tasks = [
            task("ends", ends_the_run, parallel=False),
            task("after", lambda: started.append("after"), parallel=False),
            task("waiting", lambda: started.append("waiting"), parallel=True),
        ]
        result = task_runner.TaskRunner(1).run(tasks, ended=ended)
        self.assertEqual([done.result for done in result.finished], ["finished"])
        self.assertEqual(started, [])

    def test_a_task_running_when_the_caller_ends_the_run_is_still_returned(self):
        ended = threading.Event()
        both_started = threading.Barrier(2, timeout=A_WAIT_S)
        reported = []

        def ends_the_run():
            both_started.wait()
            ended.set()
            return "ended it"

        def runs_on():
            both_started.wait()
            ended.wait(A_WAIT_S)
            time.sleep(A_DWELL_S)
            return "ran on"

        tasks = [
            task("ends", ends_the_run, parallel=True),
            task("on", runs_on, parallel=True),
            *[task(f"left-{n}", parallel=True) for n in range(SOME_CORES)],
        ]
        result = task_runner.TaskRunner(2).run(
            tasks, report=lambda done: reported.append(done.task.label), ended=ended
        )
        self.assertEqual(
            [done.result for done in result.finished], ["ended it", "ran on"]
        )
        self.assertCountEqual(reported, ["ends", "on"])

    def test_a_task_that_raises_after_the_caller_ended_the_run_still_ends_it_with_its_error(
        self,
    ):
        ended = threading.Event()
        both_started = threading.Barrier(2, timeout=A_WAIT_S)

        def ends_the_run():
            both_started.wait()
            ended.set()

        def raises_later():
            both_started.wait()
            ended.wait(A_WAIT_S)
            time.sleep(A_DWELL_S)
            raise TaskFailedError

        tasks = [
            task("ends", ends_the_run, parallel=True),
            task("raises", raises_later, parallel=True),
            task("left", parallel=True),
        ]
        with self.assertRaises(TaskFailedError):
            task_runner.TaskRunner(2).run(tasks, ended=ended)

    def test_a_run_ended_before_it_starts_runs_nothing(self):
        ended = threading.Event()
        ended.set()
        started = []
        tasks = [
            task("serial", lambda: started.append("serial"), parallel=False),
            task("beside", lambda: started.append("beside"), parallel=True),
        ]
        result = task_runner.TaskRunner(SOME_CORES).run(tasks, ended=ended)
        self.assertEqual((result.finished, started), ((), []))


class Times(unittest.TestCase):
    """Each task's own seconds are kept beside the seconds of the whole run."""

    def test_every_task_is_timed_and_the_run_spans_them(self):
        ticks = itertools.count()
        tasks = [task("serial", parallel=False), task("beside", parallel=True)]
        result = task_runner.TaskRunner(1, clock=lambda: float(next(ticks))).run(tasks)
        self.assertTrue(all(done.seconds > 0 for done in result.finished))
        self.assertGreater(
            result.seconds, max(done.seconds for done in result.finished)
        )


if __name__ == "__main__":
    unittest.main()
