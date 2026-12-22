#!/usr/bin/env python3
"""The mutation check: the defects it plants, the order it tries them in, and what it reports."""

import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from _loader import load
from marks import parallel_safe

# Every test writes only under its own temporary folder.
suite_mark = parallel_safe

check = load("mutation_check", "mutation-check.py")

A_MODULE = "limits.py"
A_SUITE = "tests.test_limits"
A_RULE = "def allowed(count):\n    return count < 3\n"
A_TEST_THAT_HOLDS_THE_RULE = (
    "import unittest\nimport limits\n\n\nclass Limit(unittest.TestCase):\n"
    "    def test_only_a_count_below_three_is_allowed(self):\n"
    "        self.assertIs(limits.allowed(2), True)\n"
    "        self.assertIs(limits.allowed(3), False)\n"
)
A_TEST_THAT_HOLDS_NOTHING = (
    "import unittest\nimport limits\n\n\nclass Limit(unittest.TestCase):\n"
    "    def test_the_rule_can_be_called(self):\n"
    "        limits.allowed(2)\n"
)


def a_mutant(line=1):
    return check.Mutant(line, "allowed", "result dropped", "")


class PlantedDefects(unittest.TestCase):
    """What one line of code becomes, one defect at a time."""

    def planted(self, body, functions=()):
        source = f"def rule(a, b):\n    {body}\n"
        return {
            m.change: m.source.split("\n", 1)[1].strip()
            for m in check.mutants(source, functions)
        }

    def test_a_returned_comparison_is_negated_and_its_result_dropped(self):
        self.assertEqual(
            self.planted("return a < b"),
            {"comparison negated": "return a >= b", "result dropped": "return None"},
        )

    def test_an_and_becomes_an_or(self):
        self.assertEqual(self.planted("x = a and b"), {"and/or swapped": "x = a or b"})

    def test_a_branch_is_never_taken(self):
        self.assertEqual(
            self.planted("x = 1 if a else 2"),
            {"branch never taken": "x = 1 if False else 2"},
        )

    def test_a_return_of_nothing_holds_no_defect(self):
        self.assertEqual(self.planted("return None"), {})

    def test_a_named_function_keeps_the_others_whole(self):
        self.assertEqual(self.planted("return a", functions=("another",)), {})


class TryingOrder(unittest.TestCase):
    def test_the_first_defects_tried_are_spread_over_the_module(self):
        found = [a_mutant(line) for line in range(2 * check.STRIDE)]

        ordered = check.in_strides(found)

        self.assertEqual([m.line for m in ordered[:2]], [0, check.STRIDE])
        self.assertCountEqual(ordered, found)

    def test_a_passed_deadline_leaves_the_defects_untried(self):
        bench = mock.Mock()

        verdicts = check.judge_all(
            [a_mutant()], check.Trial((A_SUITE,)), [bench], time.monotonic()
        )

        self.assertEqual(verdicts, [])


class ReportText(unittest.TestCase):
    def test_a_lost_defect_comes_before_a_missed_one_and_both_are_counted(self):
        verdicts = [
            check.Verdict(a_mutant(1), caught=False, caught_before=False),
            check.Verdict(a_mutant(2), caught=False, caught_before=True),
            check.Verdict(a_mutant(3), caught=True),
        ]

        self.assertEqual(
            check.report(A_MODULE, verdicts, planted=4).splitlines(),
            [
                "LOST    limits.py:2 allowed: result dropped",
                "missed  limits.py:1 allowed: result dropped",
                "mutation-check: 3 of 4 defects tried, 1 caught, 2 missed, 1 lost",
            ],
        )


class ModulePath(unittest.TestCase):
    """The check writes to the module in each scratch copy, so its path stays below the engine."""

    def test_an_absolute_path_is_refused_and_the_file_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            module = Path(folder) / A_MODULE
            module.write_text(A_RULE)

            with mock.patch("builtins.print"):
                code = check.main([str(module), "--suite", A_SUITE])

            self.assertEqual(
                (code, module.read_text()), (check.EXIT_CANNOT_RUN, A_RULE)
            )

    def test_a_path_that_climbs_out_of_the_engine_is_refused(self):
        with mock.patch("builtins.print"):
            code = check.main(["../../../mutation-check.py", "--suite", A_SUITE])

        self.assertEqual(code, check.EXIT_CANNOT_RUN)


class WholeRun(unittest.TestCase):
    """A repository whose last commit holds the rule under test."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.suite = self.root / check.ENGINE / "tests" / "test_limits.py"
        self.suite.parent.mkdir(parents=True)
        (self.suite.parent / "__init__.py").write_text("")
        (self.root / check.ENGINE / A_MODULE).write_text(A_RULE)
        self.suite.write_text(A_TEST_THAT_HOLDS_THE_RULE)
        self.git("init", "-q")
        self.commit_all("base")

    def git(self, *argv):
        subprocess.run(["git", "-C", str(self.root), *argv], check=True)

    def commit_all(self, message):
        self.git("add", "-A")
        self.git(
            *("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", message)
        )

    def run_check(self, *extra, module=A_MODULE):
        with mock.patch.object(check, "ROOT", self.root), mock.patch("builtins.print"):
            return check.main([module, "--suite", A_SUITE, *extra])

    def test_a_suite_that_lost_its_assertions_is_told_from_the_one_before(self):
        self.suite.write_text(A_TEST_THAT_HOLDS_NOTHING)

        self.assertEqual(self.run_check("--against", "HEAD"), check.EXIT_LOST)

    def test_a_suite_that_still_holds_the_rule_has_lost_nothing(self):
        self.assertEqual(self.run_check("--against", "HEAD"), 0)

    def test_a_test_module_new_since_the_commit_is_left_out_of_the_comparison(self):
        self.suite.write_text(A_TEST_THAT_HOLDS_NOTHING)
        self.commit_all("weak")
        (self.suite.parent / "test_new.py").write_text(A_TEST_THAT_HOLDS_NOTHING)

        self.assertEqual(
            self.run_check("--suite", "tests.test_new", "--against", "HEAD"), 0
        )

    def test_earlier_tests_that_fail_on_the_module_of_today_cannot_be_compared(self):
        self.suite.write_text("raise RuntimeError\n")
        self.commit_all("broken")
        self.suite.write_text(A_TEST_THAT_HOLDS_THE_RULE)

        self.assertEqual(self.run_check("--against", "HEAD"), check.EXIT_CANNOT_RUN)

    def test_a_run_without_time_for_one_defect_gives_no_verdict(self):
        self.assertEqual(self.run_check("--minutes", "0"), check.EXIT_CANNOT_RUN)

    def test_a_suite_that_hangs_on_a_defect_is_ended_and_counts_as_a_catch(self):
        engine = self.root / check.ENGINE
        self.suite.write_text("import time\ntime.sleep(60)\n")

        self.assertFalse(check.suites_pass(engine, [A_SUITE], seconds=0.5))

    def test_a_suite_that_fails_without_a_defect_cannot_be_checked(self):
        self.suite.write_text("raise RuntimeError\n")

        self.assertEqual(self.run_check(), check.EXIT_CANNOT_RUN)


if __name__ == "__main__":
    unittest.main()
