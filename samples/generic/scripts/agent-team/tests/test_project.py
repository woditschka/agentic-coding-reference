"""The project an engine works on, and each engine run from inside, below, and outside one."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from project import (
    LAYOUT,
    NO_PROJECT_EXIT,
    REPOSITORY_MARK,
    NoProjectError,
    find_project_root,
)

_ENGINES = Path(__file__).resolve().parent.parent
_SCHEMAS = _ENGINES.parents[1] / "schemas" / "scratch"

A_SUBDIRECTORY = Path("src") / "deep"
SOME_REQ_ID = "REQ-A-001"
A_PRD = f"# PRD\n\n## Requirements\n\n### {SOME_REQ_ID} Cart total\n"
A_RECORD_TYPE = "prd-entry"
A_RECORD = {
    "type": A_RECORD_TYPE,
    "req_id": SOME_REQ_ID,
    "author": "product-requirements-expert",
    "title": "Cart total",
    "summary": "A cart shows its total.",
    "acceptance_criteria": ["The total is the sum of the lines."],
    "file_targets": ["src/cart.txt"],
}
A_CHANGED_FILE = "src/cart.txt"
LEDGER = Path(".scratch") / "handoff.jsonl"
LEDGER_REFUSED_EXIT = 2
GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}


def a_directory(case):
    """Return a fresh directory, resolved, that the case removes."""
    directory = Path(tempfile.mkdtemp()).resolve()
    case.addCleanup(shutil.rmtree, directory)
    return directory


def a_repository(case):
    """Return a fresh directory marked as the top of a git repository, with no layout file."""
    top = a_directory(case)
    (top / REPOSITORY_MARK).mkdir()
    return top


def place_layout(directory):
    (directory / LAYOUT).parent.mkdir(parents=True)
    (directory / LAYOUT).write_text("", encoding="utf-8")


def a_project(case):
    """Return a repository that holds the layout file and a subdirectory."""
    root = a_repository(case)
    place_layout(root)
    (root / A_SUBDIRECTORY).mkdir(parents=True)
    (root / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
    return root


class ProjectRoot(unittest.TestCase):
    def test_the_directory_holding_the_layout_is_the_root(self):
        root = a_project(self)

        self.assertEqual(find_project_root(root), root)

    def test_a_subdirectory_finds_the_root_above_it(self):
        root = a_project(self)

        self.assertEqual(find_project_root(root / A_SUBDIRECTORY), root)

    def test_the_nearest_layout_wins_over_one_further_up(self):
        outer = a_project(self)
        inner = outer / A_SUBDIRECTORY
        place_layout(inner)

        self.assertEqual(find_project_root(inner), inner)

    def test_a_symlinked_start_resolves_to_the_project_of_its_target(self):
        root = a_project(self)
        link = a_directory(self) / "link"
        link.symlink_to(root / A_SUBDIRECTORY, target_is_directory=True)

        self.assertEqual(find_project_root(link), root)

    def test_a_project_nested_in_a_larger_repository_is_found_from_below_it(self):
        nested = a_repository(self) / "samples" / "go"
        place_layout(nested)
        (nested / A_SUBDIRECTORY).mkdir(parents=True)

        self.assertEqual(find_project_root(nested / A_SUBDIRECTORY), nested)

    def test_a_layout_above_the_top_of_the_repository_is_not_the_project(self):
        marks = {
            "a directory": lambda mark: mark.mkdir(),
            "a file": lambda mark: mark.write_text("gitdir: elsewhere\n"),
        }
        for kind, place_mark in marks.items():
            with self.subTest(mark=kind):
                checkout = a_project(self) / "checkout"
                (checkout / A_SUBDIRECTORY).mkdir(parents=True)
                place_mark(checkout / REPOSITORY_MARK)

                with self.assertRaises(NoProjectError) as raised:
                    find_project_root(checkout / A_SUBDIRECTORY)

                self.assertIn("within its git repository", str(raised.exception))

    def test_outside_a_repository_only_the_start_is_looked_at(self):
        root = a_directory(self)
        place_layout(root)
        (root / A_SUBDIRECTORY).mkdir(parents=True)

        self.assertEqual(find_project_root(root), root)
        with self.assertRaises(NoProjectError) as raised:
            find_project_root(root / A_SUBDIRECTORY)

        self.assertIn("in no git repository", str(raised.exception))

    def test_the_message_names_the_install_step_in_both_spellings(self):
        root = a_directory(self)

        with self.assertRaises(NoProjectError) as raised:
            find_project_root(root)

        self.assertIn("Run /materialize", str(raised.exception))
        self.assertIn("/agent-team:materialize on a plugin", str(raised.exception))

    def test_a_directory_named_as_the_layout_file_is_no_project(self):
        bare = a_repository(self)
        (bare / LAYOUT).mkdir(parents=True)

        with self.assertRaises(NoProjectError):
            find_project_root(bare)

    def test_no_layout_above_raises_naming_the_start(self):
        bare = a_repository(self)

        with self.assertRaises(NoProjectError) as raised:
            find_project_root(bare)

        self.assertIn(str(bare), str(raised.exception))

    def test_a_start_named_with_a_line_break_and_an_escape_byte_is_shown_without_them(
        self,
    ):
        bare = a_repository(self)

        with self.assertRaises(NoProjectError) as raised:
            find_project_root(bare / "a\nb\x1b[31mc")

        self.assertIn(f"{bare}/ab[31mc ", str(raised.exception))


class EngineCase(unittest.TestCase):
    """A project with its record schemas, a repository that holds no project, and the engines run by path."""

    def setUp(self):
        self.project = a_project(self)
        self.below = self.project / A_SUBDIRECTORY
        self.bare = a_repository(self)
        (self.project / "docs").mkdir()
        (self.project / "docs" / "prd.md").write_text(A_PRD, encoding="utf-8")
        shutil.copytree(_SCHEMAS, self.project / "schemas" / "scratch")

    def run_engine(self, engine, *argv, cwd, stdin=""):
        return subprocess.run(
            [sys.executable, "-B", str(_ENGINES / engine), *argv],
            cwd=cwd,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            env=GIT_ENV,
        )

    def commit_everything(self):
        if shutil.which("git") is None:
            self.skipTest("git unavailable")
        for argv in (
            ("init", "-q"),
            ("add", "."),
            ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init"),
        ):
            subprocess.run(
                ["git", *argv], cwd=self.project, check=True, text=True, env=GIT_ENV
            )

    def assert_refused_in_one_line(self, done):
        self.assertEqual(done.returncode, NO_PROJECT_EXIT, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
        self.assertIn(LAYOUT.as_posix(), done.stderr)
        self.assertIn(str(self.bare), done.stderr)


class HandoffOnAProject(EngineCase):
    def append(self, *options, cwd):
        return self.run_engine(
            "handoff.py",
            "append",
            A_RECORD_TYPE,
            *options,
            cwd=cwd,
            stdin=json.dumps(A_RECORD),
        )

    def test_an_append_from_a_subdirectory_lands_in_the_ledger_of_the_project(self):
        done = self.append(cwd=self.below)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.project / LEDGER).is_file())
        self.assertFalse((self.below / LEDGER).exists())

    def test_a_relative_file_option_from_a_subdirectory_names_a_path_below_it(self):
        a_ledger = "own.jsonl"

        done = self.append("--file", a_ledger, cwd=self.below)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.below / a_ledger).is_file())
        self.assertFalse((self.project / a_ledger).exists())

    def test_no_project_above_is_refused_in_one_line(self):
        done = self.run_engine("handoff.py", "validate", cwd=self.bare)

        self.assert_refused_in_one_line(done)

    def test_a_reader_given_its_ledger_answers_with_no_project_above(self):
        self.append(cwd=self.project)

        done = self.run_engine(
            "handoff.py", "view", "--file", str(self.project / LEDGER), cwd=self.bare
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(SOME_REQ_ID, done.stdout)

    def test_a_reader_of_the_schemas_given_its_ledger_alone_is_refused(self):
        self.append(cwd=self.project)
        ledger = str(self.project / LEDGER)

        for argv in (
            ("validate", "--file", ledger),
            ("next-retry", "--file", ledger, "--req-id", SOME_REQ_ID),
        ):
            with self.subTest(argv=argv):
                self.assert_refused_in_one_line(
                    self.run_engine("handoff.py", *argv, cwd=self.bare)
                )

    def test_a_validation_given_every_path_answers_with_no_project_above(self):
        self.append(cwd=self.project)

        done = self.run_engine(
            "handoff.py",
            "validate",
            "--file",
            str(self.project / LEDGER),
            "--schemas",
            str(self.project / "schemas" / "scratch"),
            "--layout",
            str(self.project / LAYOUT),
            cwd=self.bare,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 records valid", done.stdout)

    def test_a_writer_given_its_ledger_is_refused_with_no_project_above(self):
        done = self.append("--file", "own.jsonl", cwd=self.bare)

        self.assert_refused_in_one_line(done)
        self.assertFalse((self.bare / "own.jsonl").exists())

    def test_help_answers_with_no_project_above(self):
        done = self.run_engine("handoff.py", "append", "--help", cwd=self.bare)

        self.assertEqual(done.returncode, 0, done.stderr)


class LedgerInsideTheProject(EngineCase):
    """The default ledger, and the folder that holds it, resolve inside the project."""

    def append(self, *, cwd):
        return self.run_engine(
            "handoff.py", "append", A_RECORD_TYPE, cwd=cwd, stdin=json.dumps(A_RECORD)
        )

    def assert_refused(self, done, outside):
        self.assertEqual(done.returncode, LEDGER_REFUSED_EXIT, done.stderr)
        self.assertEqual(
            done.stderr,
            f"handoff.py: the handoff log leads outside the project, to {outside}, "
            "so it was not read or written. Remove the link at .scratch or "
            ".scratch/handoff.jsonl, then run the command again.\n",
        )

    def test_a_ledger_linked_out_of_the_project_is_refused(self):
        outside = a_directory(self) / "ledger.jsonl"
        outside.write_text("", encoding="utf-8")
        (self.project / LEDGER).parent.mkdir()
        (self.project / LEDGER).symlink_to(outside)

        for argv in (("validate",), ("show",), ("latest", "--type", A_RECORD_TYPE)):
            with self.subTest(argv=argv):
                self.assert_refused(
                    self.run_engine("handoff.py", *argv, cwd=self.project), outside
                )
        self.assert_refused(self.append(cwd=self.project), outside)
        self.assertEqual(outside.read_text(encoding="utf-8"), "")

    def test_a_ledger_folder_linked_out_of_the_project_is_refused(self):
        outside = a_directory(self)
        (self.project / LEDGER.parent).symlink_to(outside)

        done = self.append(cwd=self.below)

        self.assert_refused(done, outside / LEDGER.name)
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_ledger_hard_linked_to_a_file_outside_the_project_is_refused(self):
        outside = a_directory(self) / "ledger.jsonl"
        outside.write_text("", encoding="utf-8")
        (self.project / LEDGER).parent.mkdir()
        (self.project / LEDGER).hardlink_to(outside)

        done = self.append(cwd=self.project)

        self.assertEqual(done.returncode, LEDGER_REFUSED_EXIT, done.stderr)
        self.assertEqual(
            done.stderr,
            f"handoff.py: the handoff log {(self.project / LEDGER).resolve()} also "
            "has another name elsewhere, so it was not read or written. Replace "
            "it with a copy of itself, or remove the other name, then run the "
            "command again.\n",
        )
        self.assertEqual(outside.read_text(encoding="utf-8"), "")


class GradingOnAProject(EngineCase):
    def contracts_sync(self, cwd):
        return self.run_engine(
            "grading.py", "contracts-sync", "--feature", SOME_REQ_ID, cwd=cwd
        )

    def test_a_check_from_a_subdirectory_reads_the_briefs_of_the_project(self):
        design_doc = self.project / "docs" / "system-design.md"
        design_doc.write_text(f"# Design\n\n{SOME_REQ_ID}\n", encoding="utf-8")

        done = self.contracts_sync(self.below)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("recorded in the PRD and design doc", done.stdout)

    def test_an_extract_from_a_subdirectory_appends_to_the_ledger_of_the_project(self):
        self.commit_everything()

        done = self.run_engine(
            "grading.py",
            "extract",
            "--feature",
            SOME_REQ_ID,
            "--base",
            "HEAD",
            cwd=self.below,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        ledger = (self.project / LEDGER).read_text(encoding="utf-8")
        self.assertEqual(json.loads(ledger)["type"], "grader-features")

    def test_no_project_above_is_refused_in_one_line(self):
        self.assert_refused_in_one_line(self.contracts_sync(self.bare))


class ChangesetOnAProject(EngineCase):
    def test_a_change_set_from_a_subdirectory_spells_paths_from_the_project(self):
        (self.project / A_CHANGED_FILE).write_text("one\n", encoding="utf-8")
        self.commit_everything()
        (self.project / A_CHANGED_FILE).write_text("two\n", encoding="utf-8")

        done = self.run_engine(
            "changeset.py", "--name-only", "--base", "HEAD", cwd=self.below
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [A_CHANGED_FILE])
        self.assertFalse((self.below / ".scratch").exists())

    def test_no_project_above_is_refused_in_one_line(self):
        done = self.run_engine("changeset.py", "--name-only", cwd=self.bare)

        self.assert_refused_in_one_line(done)


class BacklogOnAProject(EngineCase):
    def candidates(self, cwd):
        return self.run_engine(
            "backlog.py", "candidates", "--no-connector", "--json", cwd=cwd
        )

    def test_candidates_from_a_subdirectory_come_from_the_prd_of_the_project(self):
        self.commit_everything()

        done = self.candidates(self.below)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(SOME_REQ_ID, done.stdout)

    def test_no_project_above_is_refused_in_one_line(self):
        self.assert_refused_in_one_line(self.candidates(self.bare))


class DoctorOnAProject(EngineCase):
    def test_a_check_from_a_subdirectory_reads_the_files_of_the_project(self):
        done = self.run_engine("doctor.py", "check", cwd=self.below)

        self.assertIn("PASS docs/prd.md: exists", done.stdout)

    def test_no_project_above_is_refused_in_one_line(self):
        done = self.run_engine("doctor.py", "check", cwd=self.bare)

        self.assert_refused_in_one_line(done)

    def test_a_named_project_root_is_checked_with_no_project_above(self):
        done = self.run_engine(
            "doctor.py", "check", "--project-root", str(self.bare), cwd=self.bare
        )

        self.assertIn("FAIL docs/prd.md", done.stdout)


if __name__ == "__main__":
    unittest.main()


class NoBytecode(unittest.TestCase):
    """The engines run as an agent starts them: without -B, so only the engines can keep bytecode out."""

    def test_no_engine_writes_bytecode_beside_itself(self):
        holder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, holder)
        engines = holder / "agent-team"
        shutil.copytree(
            _ENGINES, engines, ignore=shutil.ignore_patterns("tests", "__pycache__")
        )
        env = {k: v for k, v in GIT_ENV.items() if k != "PYTHONDONTWRITEBYTECODE"}
        for script in sorted(engines.glob("*.py")):
            with self.subTest(engine=script.name):
                subprocess.run(
                    [sys.executable, str(script), "--help"],
                    cwd=holder,
                    capture_output=True,
                    check=False,
                    env=env,
                )
                self.assertEqual(sorted(engines.rglob("__pycache__")), [])
