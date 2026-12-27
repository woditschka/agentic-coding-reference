import io
import os
import pathlib
import stat
import tempfile
import unittest

import agent_vm_ssh as ssh
import project_state as ps
from agent_vm_show import Narrator, StepError

from tests.marks import parallel_safe

suite_mark = parallel_safe

FAKE_SSH = """#!/bin/sh
for last; do :; done
printf '%s\\n' "$*" >> "$FAKE_LOG"
eval "$FAKE_ANSWER"
"""


class FakeMachine:
    """A stand-in for ssh on PATH: it logs its arguments and answers what a test sets."""

    def __init__(self, test):
        self.test = test
        scratch = tempfile.TemporaryDirectory()
        self.test.addCleanup(scratch.cleanup)
        self.root = pathlib.Path(scratch.name)
        program = self.root / "ssh"
        program.write_text(FAKE_SSH)
        program.chmod(program.stat().st_mode | stat.S_IXUSR)
        self.log = self.root / "log"
        self.stdin = self.root / "stdin"
        for name, value in (
            ("PATH", f"{self.root}:{os.environ['PATH']}"),
            ("FAKE_LOG", str(self.log)),
            ("FAKE_STDIN", str(self.stdin)),
        ):
            self.set_environment(name, value)
        self.lines = []
        self.admin = ssh.Admin(
            self.root / "config", "box-admin", self.lines.append, lambda _host: "s3cret"
        )
        self.session = ssh.Session(self.root / "config", "box")

    def set_environment(self, name, value):
        before = os.environ.get(name)
        os.environ[name] = value
        if before is None:
            self.test.addCleanup(os.environ.pop, name, None)
        else:
            self.test.addCleanup(os.environ.__setitem__, name, before)

    def answer(self, script):
        self.set_environment("FAKE_ANSWER", script)


class AdministratorPassword(unittest.TestCase):
    WANTS = (
        'case "$last" in "sudo -n true") echo "sudo: a password is required" >&2; exit 1;;'
        ' *) cat > "$FAKE_STDIN"; echo done;; esac'
    )

    def setUp(self):
        self.at = FakeMachine(self)

    def test_it_travels_on_the_input_and_never_in_an_argument(self):
        self.at.answer(self.WANTS)
        self.assertEqual(self.at.admin.root(["id"]), 0)
        self.assertEqual(self.at.stdin.read_text(), "s3cret\n")
        self.assertNotIn("s3cret", self.at.log.read_text())
        self.assertNotIn("s3cret", repr(self.at.admin))

    def test_it_is_not_asked_while_sudo_needs_none(self):
        self.at.answer('cat > "$FAKE_STDIN"')
        self.at.admin.root(["id"])
        self.assertEqual(self.at.stdin.read_text(), "")

    def test_a_machine_whose_sudo_asks_already_is_recognized(self):
        self.at.answer(self.WANTS)
        self.assertTrue(self.at.admin.has_password())

    def test_a_machine_whose_sudo_asks_nothing_is_recognized(self):
        self.at.answer("true")
        self.assertFalse(self.at.admin.has_password())

    def test_a_mistyped_one_is_noticed_at_once(self):
        self.at.answer('echo "sudo: a password is required" >&2; exit 1')
        with self.assertRaisesRegex(StepError, "refused the administrator's password"):
            self.at.admin.root(["id"])
        self.assertNotIn("sudo -S -p '' id", self.at.log.read_text())

    def test_a_lost_connection_does_not_ask_for_it(self):
        self.at.answer('echo "Connection refused" >&2; exit 255')
        with self.assertRaisesRegex(StepError, "Connection refused"):
            self.at.admin.root(["id"])


class Connection(unittest.TestCase):
    def setUp(self):
        self.at = FakeMachine(self)

    def test_it_forwards_nothing_and_asks_nothing(self):
        self.at.answer("true")
        self.at.admin.plain("true")
        used = self.at.log.read_text()
        self.assertIn("ClearAllForwardings=yes", used)
        self.assertIn("BatchMode=yes", used)
        self.assertIn(f"-F {self.at.root / 'config'}", used)

    def test_an_answer_above_the_limit_ends_the_connection(self):
        self.at.answer("yes")
        with self.assertRaisesRegex(ps.StateError, "more than a project"):
            self.at.session.exchange("x", None, io.BytesIO(), 1 << 20)

    def test_an_error_text_reaches_the_terminal_in_printable_form(self):
        self.at.answer("printf '\\033]0;owned\\007bad\\n' >&2; exit 1")
        with self.assertRaises(ps.StateError) as caught:
            self.at.session.exchange("x", None, io.BytesIO(), 10)
        self.assertEqual(str(caught.exception), "?]0;owned?bad")

    def test_a_staging_folder_outside_the_administrators_home_is_refused(self):
        for folder in (
            "/srv/x",
            "/home/dev/.claude-vm.abcdefgh",
            "/home/sysadmin/.claude-vm.a;reboot",
        ):
            with self.subTest(folder=folder):
                self.at.answer(f"cat >/dev/null; echo '{folder}'")
                with (
                    tempfile.TemporaryFile() as bundle,
                    self.assertRaisesRegex(StepError, "unexpected folder"),
                ):
                    self.at.admin.stage(bundle)

    def test_a_folder_name_cannot_become_a_second_command(self):
        self.at.answer("true")
        self.at.session.run_claude("x'; reboot; '")
        self.assertIn("""'work/x'"'"'; reboot; '"'"''""", self.at.log.read_text())


class Narration(unittest.TestCase):
    def test_a_failed_check_is_counted_and_an_escape_sequence_is_not_shown(self):
        with tempfile.TemporaryDirectory() as folder:
            log = pathlib.Path(folder) / "logs/x.log"
            show = Narrator(log, pathlib.Path(folder) / "durations.json")
            self.addCleanup(show.close)
            show.line("PASS one\n")
            show.line("FAIL two \x1b[2J\n")
            self.assertEqual((show.passes, show.failures), (1, ["two ?[2J"]))
            self.assertNotIn("\x1b", log.read_text())
