"""The limits a project sets for its checks, as bounded_check.py reads them from the layout."""

import contextlib
import os
import signal
import tempfile
import unittest
from pathlib import Path

import bounded_check
from bounded_check import Limits, read_limits

A_CHECK = "test"
ANOTHER_CHECK = "lint"
DEFAULTS = Limits()


class CheckLimits(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        # The reader's message sets an alarm handler of its own.
        self.addCleanup(signal.signal, signal.SIGALRM, signal.getsignal(signal.SIGALRM))
        (self.root / "scripts").mkdir()

    def read(self, layout, verb=A_CHECK):
        """Return the limits a layout gives one check, and what the reader said on stderr."""
        (self.root / "scripts" / "layout.toml").write_text(layout)
        with self.stderr_to(self.root / "said"):
            limits = read_limits(self.root, verb)
        return limits, (self.root / "said").read_text()

    @contextlib.contextmanager
    def stderr_to(self, path):
        # The reader writes to the descriptor itself, past sys.stderr.
        kept = os.dup(2)
        try:
            with path.open("wb") as target:
                os.dup2(target.fileno(), 2)
            yield
        finally:
            os.dup2(kept, 2)
            os.close(kept)

    def duration(self, value, verb=A_CHECK):
        limits, said = self.read(f"[checks.max_duration_seconds]\n{value}\n", verb)
        return limits.max_duration_seconds, said

    def test_a_project_without_a_layout_file_gets_the_defaults(self):
        self.assertEqual(read_limits(self.root, A_CHECK), DEFAULTS)

    def test_a_layout_that_cannot_be_parsed_is_named_and_the_defaults_hold(self):
        limits, said = self.read("[checks")

        self.assertEqual(limits, DEFAULTS)
        self.assertIn("could not be read", said)

    def test_each_setting_of_the_table_reaches_its_limit(self):
        layout = (
            "[checks]\nmax_wait_for_other_check_seconds = 1\nmax_shutdown_seconds = 2\n"
            'can_run_beside_others = ["lint"]\n[checks.max_duration_seconds]\ndefault = 3\n'
        )

        self.assertEqual(self.read(layout), (Limits(1, 3, 2, (ANOTHER_CHECK,)), ""))

    def test_a_limit_named_for_one_check_holds_for_that_check_alone(self):
        limits = f"default = 3\n{A_CHECK} = 10"

        self.assertEqual(self.duration(limits, A_CHECK), (10, ""))
        self.assertEqual(self.duration(limits, ANOTHER_CHECK), (3, ""))

    def test_zero_is_no_limit(self):
        self.assertEqual(self.duration("default = 0"), (None, ""))

    def test_a_stop_keeps_its_default_limit_when_the_project_sets_zero(self):
        limits, _ = self.read("[checks]\nmax_shutdown_seconds = 0\n")

        self.assertEqual(limits.max_shutdown_seconds, DEFAULTS.max_shutdown_seconds)

    def test_an_unusable_limit_is_named_and_the_default_holds(self):
        for value in ("-1", "nan", "true", '"long"'):
            with self.subTest(value=value):
                limit, said = self.duration(f"default = {value}")

                self.assertEqual(limit, DEFAULTS.max_duration_seconds)
                self.assertIn(f"default of {limit} holds", said)

    def test_a_setting_that_should_be_a_table_is_named_and_the_defaults_hold(self):
        limits, said = self.read("checks = 5\n")

        self.assertEqual(limits, DEFAULTS)
        self.assertIn("is not a table", said)

    def test_a_check_that_changes_the_source_always_takes_a_turn(self):
        for verb in sorted(bounded_check.NEVER_BESIDE_OTHERS):
            with self.subTest(verb=verb):
                limits, said = self.read(
                    f'[checks]\ncan_run_beside_others = ["{verb}"]\n'
                )

                self.assertFalse(limits.needs_no_turn(verb))
                self.assertIn(f"names {verb}", said)

    def test_a_list_of_checks_that_holds_no_names_makes_every_check_wait(self):
        limits, said = self.read("[checks]\ncan_run_beside_others = [1]\n")

        self.assertEqual(limits.can_run_beside_others, ())
        self.assertIn("is not a list of names", said)


if __name__ == "__main__":
    unittest.main()
