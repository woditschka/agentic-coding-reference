"""A check run through bounded_check.py takes its turn and always ends."""

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "bounded_check.py"
# Far above every limit the tests set, far below a hang.
RETURNS_WITHIN = 20


def is_running(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        facts = Path(f"/proc/{pid}/stat").read_text()
    except OSError:
        return True
    # In a container whose first process collects no orphans, an ended process
    # stays listed, in state Z. The state follows the name in parentheses.
    return facts.rpartition(")")[2].split()[0] != "Z"


class BoundedCheckTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        (self.root / "scripts").mkdir()
        self.limits()

    def limits(self, durations="default = 10", **settings):
        settings = {
            "max_wait_for_other_check_seconds": 0.3,
            "max_shutdown_seconds": 1,
            **settings,
        }
        lines = "\n".join(f"{key} = {value}" for key, value in settings.items())
        (self.root / "scripts" / "layout.toml").write_text(
            f"[checks]\n{lines}\n[checks.max_duration_seconds]\n{durations}\n"
        )

    def command(self, body, verb="test", *arguments):
        script = self.root / f"{verb}.sh"
        script.write_text(body)
        return [
            sys.executable,
            str(ENGINE),
            str(self.root),
            str(script),
            verb,
            *arguments,
        ]

    def run_check(self, body, verb="test", *arguments):
        return subprocess.run(
            self.command(body, verb, *arguments),
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
            timeout=RETURNS_WITHIN,
        )

    def start(self, body, verb="test"):
        process = subprocess.Popen(
            self.command(body, verb),
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(process.communicate)
        self.addCleanup(process.kill)
        return process

    def wait_for(self, name):
        deadline = time.monotonic() + RETURNS_WITHIN
        while not (self.root / name).exists():
            self.assertLess(time.monotonic(), deadline, f"{name} never appeared")
            time.sleep(0.02)

    def assert_gone(self, pid_file):
        written = (self.root / pid_file).read_text()
        if not written:
            # Ended between opening the file and writing its number.
            time.sleep(0.5)
            written = (self.root / pid_file).read_text()
            self.assertEqual("", written)
            return
        pid = int(written)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if not is_running(pid):
                return
            time.sleep(0.05)
        self.fail(f"process {pid} is still running")

    # --- the result ---

    def test_the_exit_code_and_both_outputs_reach_the_caller(self):
        done = self.run_check("echo out $2; echo err >&2; exit 7", "test", "OneTest")
        self.assertEqual(7, done.returncode)
        self.assertEqual(("out OneTest\n", "err\n"), (done.stdout, done.stderr))

    def test_both_outputs_keep_their_order_where_the_caller_joins_them(self):
        done = subprocess.run(
            self.command("echo one; echo two >&2; echo three"),
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
            timeout=RETURNS_WITHIN,
        )
        self.assertEqual("one\ntwo\nthree\n", done.stdout)

    def test_a_caller_that_reads_late_gets_the_last_line(self):
        check = self.start("head -c 200000 /dev/zero | tr '\\0' x; echo LAST")
        time.sleep(1.5)
        self.assertTrue(check.communicate(timeout=RETURNS_WITHIN)[0].endswith("LAST\n"))

    def test_a_project_without_a_layout_file_runs_its_checks(self):
        (self.root / "scripts" / "layout.toml").unlink()
        self.assertEqual(0, self.run_check("exit 0").returncode)

    def test_a_long_output_arrives_whole(self):
        done = self.run_check("head -c 3000000 /dev/zero | tr '\\0' x")
        self.assertEqual(3_000_000, len(done.stdout))

    # --- every run ends ---

    def test_a_check_that_never_returns_is_stopped_and_has_no_result(self):
        self.limits("default = 0.5")
        done = self.run_check("echo begun; echo $$ > pid; sleep 600")
        self.assertEqual(124, done.returncode)
        self.assertIn("begun", done.stdout)
        self.assertIn("has no result", done.stderr)
        self.assert_gone("pid")

    def test_a_check_that_ignores_the_stop_is_killed_with_its_children(self):
        self.limits("default = 0.5", max_shutdown_seconds=0.3)
        done = self.run_check(
            "trap '' TERM; (trap '' TERM; while :; do sleep 0.1; done) & "
            "echo $! > child; while :; do sleep 0.1; done"
        )
        self.assertEqual(124, done.returncode)
        self.assert_gone("child")

    def test_a_check_that_asks_for_input_gets_none(self):
        done = self.run_check("read -r answer || echo no input")
        self.assertEqual("no input\n", done.stdout)

    def test_a_process_left_behind_holds_up_neither_the_result_nor_the_turn(self):
        left = self.run_check("sleep 600 & echo $! > left; exit 0")
        self.addCleanup(
            lambda: os.kill(int((self.root / "left").read_text()), signal.SIGKILL)
        )
        self.assertEqual(0, left.returncode)
        self.assertEqual(0, self.run_check("exit 0").returncode)

    def test_a_limit_named_for_one_check_holds_for_that_check_alone(self):
        self.limits("default = 0.3\ntest = 10")
        self.assertEqual(0, self.run_check("sleep 1", "test").returncode)
        self.assertEqual(124, self.run_check("sleep 5", "lint").returncode)

    def test_zero_lets_a_check_run_past_the_default_limit(self):
        self.limits("default = 0.3\ntest = 0")
        self.assertEqual(0, self.run_check("sleep 1", "test").returncode)

    def test_a_stop_ends_even_when_the_project_sets_its_limit_to_zero(self):
        self.limits("default = 0.3", max_shutdown_seconds=0)
        self.assertEqual(124, self.run_check("sleep 600").returncode)

    # --- turns ---

    def test_zero_waits_until_the_other_check_is_done(self):
        self.limits(max_wait_for_other_check_seconds=0)
        self.start("touch running; sleep 1", "build")
        self.wait_for("running")
        self.assertEqual(0, self.run_check("exit 0").returncode)

    def test_a_second_check_is_handed_back_while_the_first_runs(self):
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        second = self.run_check("touch second")
        self.assertEqual(75, second.returncode)
        self.assertIn("build is running since", second.stderr)
        self.assertFalse((self.root / "second").exists())

    def test_three_checks_at_once_run_one_after_the_other(self):
        self.limits(max_wait_for_other_check_seconds=15)
        body = "mkdir busy || exit 9; sleep 0.3; rmdir busy"
        started = [self.start(body, verb) for verb in ("test", "lint", "build")]
        self.assertEqual([0, 0, 0], [p.wait(RETURNS_WITHIN) for p in started])

    def test_a_check_named_in_the_layout_runs_beside_another(self):
        self.limits(can_run_beside_others='["check-format"]')
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        self.assertEqual(0, self.run_check("exit 0", "check-format").returncode)

    def test_a_check_inside_a_check_does_not_wait_for_it(self):
        inner = self.command("echo inner", "lint")
        done = self.run_check(" ".join(f"'{part}'" for part in inner))
        self.assertEqual((0, "inner\n"), (done.returncode, done.stdout))

    def test_a_check_inside_another_projects_check_does_not_wait_for_its_own(self):
        other = self.root / "other"
        other.mkdir()
        innermost = " ".join(f"'{part}'" for part in self.command("echo in", "lint"))
        (other / "middle.sh").write_text(innermost)
        middle = f"'{sys.executable}' '{ENGINE}' '{other}' '{other}/middle.sh' build"
        done = self.run_check(middle)
        self.assertEqual((0, "in\n"), (done.returncode, done.stdout))

    def test_a_check_started_by_one_that_needs_no_turn_takes_its_own(self):
        self.limits(can_run_beside_others='["lint"]')
        inner = " ".join(f"'{part}'" for part in self.command("touch inner", "test"))
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        self.assertEqual(75, self.run_check(inner, "lint").returncode)
        self.assertFalse((self.root / "inner").exists())

    def test_a_process_left_behind_by_an_ended_check_takes_its_own_turn(self):
        inner = " ".join(f"'{part}'" for part in self.command("touch inner", "test"))
        self.run_check(
            f"(while [ ! -e go ]; do sleep 0.1; done; {inner}; echo $? > code) &"
        )
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        (self.root / "go").touch()
        self.wait_for("code")
        self.assertFalse((self.root / "inner").exists())

    def test_a_process_of_an_ended_check_waits_while_the_last_output_is_delivered(self):
        inner = " ".join(f"'{part}'" for part in self.command("touch inner", "test"))
        self.start(f"(sleep 0.5; {inner}; echo $? > code) & echo $! > left", "lint")
        self.wait_for("left")
        self.limits(max_wait_for_other_check_seconds=5)
        second = self.start("touch running; sleep 4; [ ! -e inner ]", "build")
        self.limits()
        self.assertEqual(0, second.wait(RETURNS_WITHIN))

    def test_a_stop_reaches_a_check_inside_one_that_needs_no_turn(self):
        self.limits("default = 10", can_run_beside_others='["lint"]')
        stubborn = "trap '' TERM; echo $$ > pid; while :; do sleep 0.1; done"
        inner = " ".join(f"'{part}'" for part in self.command(stubborn, "test"))
        outer = self.start(inner, "lint")
        self.wait_for("pid")
        outer.terminate()
        outer.wait(RETURNS_WITHIN)
        self.assert_gone("pid")

    def test_removing_the_scratch_folder_does_not_free_the_turn(self):
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        shutil.rmtree(self.root / ".scratch")
        self.assertEqual(75, self.run_check("exit 0").returncode)

    def test_a_check_that_changes_the_source_never_runs_beside_another(self):
        self.limits(can_run_beside_others='["apply-fixes"]')
        self.start("touch running; sleep 600", "build")
        self.wait_for("running")
        self.assertEqual(75, self.run_check("exit 0", "apply-fixes").returncode)

    def test_the_turn_is_free_after_the_holder_is_killed(self):
        holder = self.start("echo $$ > pid; touch running; sleep 600")
        self.wait_for("running")
        self.addCleanup(
            lambda: os.kill(int((self.root / "pid").read_text()), signal.SIGKILL)
        )
        holder.kill()
        holder.wait(RETURNS_WITHIN)
        self.assertEqual(0, self.run_check("exit 0", "lint").returncode)

    def test_a_caller_that_ends_the_run_ends_the_check_too(self):
        holder = self.start("echo $$ > pid; touch running; sleep 600")
        self.wait_for("running")
        holder.terminate()
        self.assertEqual(128 + signal.SIGTERM, holder.wait(RETURNS_WITHIN))
        self.assert_gone("pid")

    def test_an_end_at_any_moment_of_the_start_leaves_no_check_behind(self):
        for attempt in range(12):
            holder = self.start(f"echo $$ > pid{attempt}; sleep 600")
            time.sleep(0.03 + attempt * 0.01)
            holder.terminate()
            holder.wait(RETURNS_WITHIN)
            if (self.root / f"pid{attempt}").exists():
                self.assert_gone(f"pid{attempt}")

    def test_an_end_during_the_stop_still_kills_the_check(self):
        self.limits("default = 1", max_shutdown_seconds=2)
        holder = self.start("trap '' TERM; echo $$ > pid; while :; do sleep 0.1; done")
        self.wait_for("pid")
        time.sleep(1.5)
        holder.terminate()
        holder.wait(RETURNS_WITHIN)
        self.assert_gone("pid")

    def test_a_caller_that_reads_nothing_holds_up_neither_the_end_nor_the_turn(self):
        self.limits("default = 1")
        unread, held_open = os.pipe()
        self.addCleanup(os.close, unread)
        # Output without an end: how much an unread pipe takes differs by system.
        holder = subprocess.Popen(
            self.command("touch running; yes", "build"),
            cwd=self.root,
            stdout=held_open,
            stderr=held_open,
        )
        self.addCleanup(holder.kill)
        os.close(held_open)
        self.wait_for("running")
        self.limits(max_wait_for_other_check_seconds=5)
        self.assertEqual(0, self.run_check("exit 0", "lint").returncode)
        self.assertEqual(124, holder.wait(RETURNS_WITHIN))

    def test_another_writer_on_an_unread_pipe_does_not_hold_up_the_end(self):
        self.limits("default = 1")
        unread, shared = os.pipe()
        self.addCleanup(os.close, unread)
        other = subprocess.Popen(["yes"], stdout=shared)
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        holder = subprocess.Popen(
            self.command("yes"), cwd=self.root, stdout=shared, stderr=shared
        )
        self.addCleanup(holder.kill)
        os.close(shared)
        until = time.monotonic() + 0.8
        while time.monotonic() < until:
            os.read(unread, 4096)
        self.assertEqual(124, holder.wait(RETURNS_WITHIN))

    def test_a_caller_that_closed_its_output_gets_the_exit_code(self):
        body = "head -c 200000 /dev/zero; exit 7"
        command = " ".join(f"'{part}'" for part in self.command(body))
        done = subprocess.run(
            ["bash", "-c", f"{command} >&- 2>&-"],
            cwd=self.root,
            check=False,
            timeout=RETURNS_WITHIN,
        )
        self.assertEqual(7, done.returncode)

    # --- in doubt, run ---

    def test_a_note_that_cannot_be_written_does_not_keep_a_check_from_running(self):
        (self.root / ".scratch" / "check-turn").mkdir(parents=True)
        done = self.run_check("echo ran")
        self.assertEqual((0, "ran\n"), (done.returncode, done.stdout))

    def test_a_project_folder_that_cannot_be_listed_does_not_keep_a_check_from_running(
        self,
    ):
        command = self.command("echo ran")
        self.root.chmod(0o311)
        self.addCleanup(self.root.chmod, 0o700)
        done = subprocess.run(
            command, cwd=self.root, capture_output=True, text=True, check=False
        )
        self.assertEqual((0, "ran\n"), (done.returncode, done.stdout))

    def test_a_linked_scratch_folder_is_not_written_to(self):
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        (self.root / ".scratch").symlink_to(elsewhere)
        self.assertEqual(0, self.run_check("exit 0").returncode)
        self.assertEqual([], list(elsewhere.iterdir()))

    def test_an_unusable_limit_is_named_and_the_default_holds(self):
        for value in ("-1", "nan", "true", '"long"'):
            with self.subTest(value=value):
                self.limits(f"default = {value}")
                done = self.run_check("exit 0")
                self.assertEqual(0, done.returncode)
                self.assertIn("default of 900 holds", done.stderr)


if __name__ == "__main__":
    unittest.main()
