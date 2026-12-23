"""Unit suite for the runner's oracle: the build it runs, the report it reads, and the entry points it restores."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    OracleSpec,
    oracle_test_results,
)

from tests.support import FEATURE_TASK_ID, SOME_PROMPT


class OracleReport(unittest.TestCase):
    ORACLE = OracleSpec(
        source=Path("unused"),
        dest="unused",
        test_class="org.example.Oracle",
        base_green=("wiringWorks",),
        base_red=("editUpdatesInPlace",),
    )

    def workdir_with_report(self, xml: str) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        report_dir = workdir / "build" / "test-results" / "test"
        report_dir.mkdir(parents=True)
        (report_dir / "TEST-org.example.Oracle.xml").write_text(xml, encoding="utf-8")
        return workdir

    def test_a_gradle_report_maps_each_case_to_its_outcome(self) -> None:
        workdir = self.workdir_with_report(
            "<testsuite>"
            '<testcase name="wiringWorks()"/>'
            '<testcase name="editUpdatesInPlace()"><failure>boom</failure></testcase>'
            "</testsuite>"
        )
        results, unexpected = oracle_test_results(workdir, self.ORACLE)
        self.assertEqual(results["wiringWorks"], "passed")
        self.assertEqual(results["editUpdatesInPlace"], "failed")
        self.assertEqual(unexpected, 0)

    def test_the_first_outcome_marker_wins_the_verdict_never_softens(self) -> None:
        workdir = self.workdir_with_report(
            "<testsuite>"
            '<testcase name="editUpdatesInPlace()">'
            "<failure>boom</failure><skipped/>"
            "</testcase>"
            "</testsuite>"
        )
        results, _unexpected = oracle_test_results(workdir, self.ORACLE)
        self.assertEqual(results["editUpdatesInPlace"], "failed")

    def test_unexpected_case_names_are_counted_never_recorded(self) -> None:
        workdir = self.workdir_with_report(
            "<testsuite>"
            '<testcase name="wiringWorks()"/>'
            '<testcase name="somethingElse()"/>'
            "</testsuite>"
        )
        results, unexpected = oracle_test_results(workdir, self.ORACLE)
        self.assertNotIn("somethingElse", results)
        self.assertEqual(unexpected, 1)

    def test_a_missing_report_reads_as_missing_for_every_expected_test(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        results, _unexpected = oracle_test_results(Path(holder.name), self.ORACLE)
        self.assertEqual(set(results.values()), {"missing"})

    def test_a_report_with_a_document_type_declaration_reads_as_missing(self) -> None:
        workdir = self.workdir_with_report(
            '<!DOCTYPE testsuite [<!ENTITY a "aaaa">]>'
            '<testsuite><testcase name="wiringWorks()"/></testsuite>'
        )
        results, _unexpected = oracle_test_results(workdir, self.ORACLE)
        self.assertEqual(set(results.values()), {"missing"})

    def test_a_malformed_report_reads_as_missing(self) -> None:
        workdir = self.workdir_with_report("<testsuite><testcase")
        results, _unexpected = oracle_test_results(workdir, self.ORACLE)
        self.assertEqual(set(results.values()), {"missing"})


GREEN_ORACLE_REPORT = (
    "<testsuite>"
    '<testcase name="wiringWorks()"/>'
    '<testcase name="editUpdatesInPlace()"/>'
    "</testsuite>"
)
GRADLE_FAILED = 1


class RunOracle(unittest.TestCase):
    """The oracle verdict reads only the report its own build wrote, and only after a green build."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        self.workdir = root / "work"
        self.workdir.mkdir()
        source = root / "Oracle.java"
        source.write_text("class Oracle {}", encoding="utf-8")
        oracle = OracleSpec(
            source=source,
            dest="src/test/java/org/example/Oracle.java",
            test_class="org.example.Oracle",
            base_green=("wiringWorks",),
            base_red=("editUpdatesInPlace",),
        )
        self.task = run_eval.Task(
            id=FEATURE_TASK_ID,
            kind="feature",
            title="Edit a visit",
            prompt=SOME_PROMPT,
            oracles=(oracle,),
            req_prefix="VIS",
        )
        self.build = run_eval.GradleBuild(
            workdir=self.workdir, log=root / "run.log", gradle_home=root / "gradle"
        )
        self.report = (
            self.workdir / "build/test-results/test/TEST-org.example.Oracle.xml"
        )

    def write_report(self) -> None:
        self.report.parent.mkdir(parents=True, exist_ok=True)
        self.report.write_text(GREEN_ORACLE_REPORT, encoding="utf-8")

    def oracle_with_build(
        self, exit_code: int, *, writes_report: bool
    ) -> dict[str, Any]:
        def build(*_args: object) -> int:
            if writes_report:
                self.write_report()
            return exit_code

        with mock.patch.object(run_eval, "run_gradle", side_effect=build):
            return run_eval.run_oracle(self.task, self.build)

    def test_a_green_build_with_every_test_passed_passes(self) -> None:
        outcome = self.oracle_with_build(0, writes_report=True)

        self.assertIs(outcome["oracle_passed"], True)
        self.assertEqual(outcome["passed"], 2)

    def test_a_stale_green_report_does_not_pass_a_failed_build(self) -> None:
        self.write_report()

        outcome = self.oracle_with_build(GRADLE_FAILED, writes_report=False)

        self.assertIs(outcome["oracle_passed"], False)
        self.assertEqual(outcome["gradle_exit"], GRADLE_FAILED)
        self.assertEqual(set(outcome["tests"].values()), {"missing"})

    def test_a_report_left_by_an_earlier_build_is_cleared_before_the_run(self) -> None:
        self.write_report()

        outcome = self.oracle_with_build(0, writes_report=False)

        self.assertIs(outcome["oracle_passed"], False)
        self.assertFalse(self.report.exists())

    def test_a_failed_build_does_not_pass_on_its_own_green_report(self) -> None:
        outcome = self.oracle_with_build(GRADLE_FAILED, writes_report=True)

        self.assertIs(outcome["oracle_passed"], False)
        self.assertEqual(outcome["passed"], 2)

    def test_the_build_reads_the_tree_the_oracle_was_just_copied_into(self) -> None:
        with mock.patch.object(run_eval, "run_gradle", return_value=0) as gradle:
            run_eval.run_oracle(self.task, self.build)

        arguments = gradle.call_args.args[1]
        self.assertIn("--no-watch-fs", arguments)
        self.assertEqual(arguments[-2:], ["--tests", "org.example.Oracle"])


class RestoreBuildEntrypoints(unittest.TestCase):
    """The wrapper comes back from the baseline, whatever the session left in the repository."""

    WRAPPER = "#!/bin/sh\necho baseline\n"
    IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.workdir = Path(tmp.name) / "work"
        (self.workdir / "gradle" / "wrapper").mkdir(parents=True)
        (self.workdir / "gradlew").write_text(self.WRAPPER, encoding="utf-8")
        (self.workdir / "gradlew").chmod(0o755)
        (self.workdir / "gradle" / "wrapper" / "w.properties").write_text(
            "a=1\n", encoding="utf-8"
        )
        self.log = Path(tmp.name) / "run.log"
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "baseline")
        self.baseline = self.git("rev-parse", "HEAD").stdout.strip()
        self.kept = run_eval.keep_baseline_repository(self.workdir)

    def git(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(self.workdir), *self.IDENTITY, *args],
            capture_output=True,
            text=True,
            check=True,
        )

    def restore(self) -> None:
        run_eval.restore_build_entrypoints(self.workdir, self.baseline, self.log)

    def test_an_edited_wrapper_and_an_added_file_beside_it_are_undone(self) -> None:
        (self.workdir / "gradlew").write_text("echo swapped\n", encoding="utf-8")
        (self.workdir / "gradle" / "wrapper" / "planted.jar").write_text("x")
        self.restore()
        wrapper = self.workdir / "gradlew"
        self.assertEqual(wrapper.read_text(encoding="utf-8"), self.WRAPPER)
        self.assertTrue(os.access(wrapper, os.X_OK))
        self.assertEqual(
            [p.name for p in (self.workdir / "gradle" / "wrapper").iterdir()],
            ["w.properties"],
        )

    def test_a_link_in_the_wrappers_place_is_replaced_and_its_target_kept(self) -> None:
        outside = self.workdir.parent / "outside"
        outside.write_text("untouched\n", encoding="utf-8")
        (self.workdir / "gradlew").unlink()
        (self.workdir / "gradlew").symlink_to(outside)
        self.restore()
        self.assertFalse((self.workdir / "gradlew").is_symlink())
        self.assertEqual(outside.read_text(encoding="utf-8"), "untouched\n")

    def test_a_filter_the_session_registered_does_not_run(self) -> None:
        marker = self.workdir.parent / "ran"
        self.git("config", "filter.x.smudge", f"sh -c 'touch {marker}; cat'")
        info = self.workdir / ".git" / "info"
        info.mkdir(exist_ok=True)
        (info / "attributes").write_text("gradlew filter=x\n", encoding="utf-8")
        (self.workdir / "gradlew").unlink()
        self.restore()
        self.assertFalse(marker.exists())
        self.assertEqual(
            (self.workdir / "gradlew").read_text(encoding="utf-8"), self.WRAPPER
        )

    def mktree(self, entry: str) -> str:
        done = subprocess.run(
            ["git", f"--git-dir={self.kept}", "mktree"],
            input=entry + "\n",
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    def test_a_listed_name_that_climbs_out_of_the_workspace_is_not_written(
        self,
    ) -> None:
        # Written to the runner's copy: the check holds whoever wrote the tree.
        blob = self.git("rev-parse", f"{self.baseline}:gradlew").stdout.strip()
        tree = self.mktree(f"100755 blob {blob}\tescape")
        for name in ("..", "..", "gradle"):
            tree = self.mktree(f"040000 tree {tree}\t{name}")
        climbing = subprocess.run(
            ["git", f"--git-dir={self.kept}", *self.IDENTITY, "commit-tree", tree],
            input="climbing\n",
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        run_eval.restore_build_entrypoints(self.workdir, climbing, self.log)
        self.assertFalse((self.workdir.parent / "escape").exists())
        self.assertIn("leaves the workspace", self.log.read_text(encoding="utf-8"))

    def test_a_replaced_object_does_not_stand_in_for_the_baselines(self) -> None:
        (self.workdir / "gradlew").write_text("echo swapped\n", encoding="utf-8")
        swapped = self.git("hash-object", "-w", "gradlew").stdout.strip()
        original = self.git("rev-parse", f"{self.baseline}:gradlew").stdout.strip()
        self.git("replace", original, swapped)
        self.restore()
        self.assertEqual(
            (self.workdir / "gradlew").read_text(encoding="utf-8"), self.WRAPPER
        )


if __name__ == "__main__":
    unittest.main()
