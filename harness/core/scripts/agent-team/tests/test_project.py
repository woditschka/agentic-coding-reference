"""The project an engine works on, and each engine run from inside, below, and outside one."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import project
from project import (
    CLAUDE_SKILLS,
    LAYOUT,
    NO_PROJECT_EXIT,
    REPOSITORY_MARK,
    SHARED_SKILLS,
    NoProjectError,
    find_project_root,
    skills_folders,
)

from tests.folders import a_folder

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
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}

THE_FIVE_TOOLS = ("claude", "copilot", "opencode", "vibe", "codex")


def every_tool_set():
    """Return each of the 31 non-empty sets of the five tools."""
    return [
        tuple(tool for bit, tool in enumerate(THE_FIVE_TOOLS) if mask >> bit & 1)
        for mask in range(1, 1 << len(THE_FIVE_TOOLS))
    ]


class SkillsFoldersRule(unittest.TestCase):
    """Where a project's skills sit, for every set of the five tools."""

    def test_the_home_is_the_shared_folder_for_every_tool_set(self):
        for tools in every_tool_set():
            with self.subTest(tools=tools):
                self.assertEqual(skills_folders(tools).home, SHARED_SKILLS)

    def test_the_claude_folder_is_a_copy_exactly_when_claude_is_chosen(self):
        for tools in every_tool_set():
            with self.subTest(tools=tools):
                mirror = CLAUDE_SKILLS if "claude" in tools else None
                self.assertEqual(skills_folders(tools).mirror, mirror)

    def test_every_folder_is_either_held_or_absent(self):
        for tools in every_tool_set():
            with self.subTest(tools=tools):
                folders = skills_folders(tools)
                self.assertEqual(
                    sorted((*folders.present, *folders.absent)),
                    sorted((CLAUDE_SKILLS, SHARED_SKILLS)),
                )
                self.assertEqual(CLAUDE_SKILLS in folders.absent, "claude" not in tools)


def a_repository(case):
    """Return a fresh directory marked as the top of a git repository, with no layout file."""
    top = a_folder(case)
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


class CopyRecord(unittest.TestCase):
    """The record in Claude Code's copy is read from a project, so only the form the installer writes counts."""

    A_DIGEST = "a" * 64

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.copy = Path(holder.name) / "copy"
        self.copy.mkdir()

    def record(self, text):
        (self.copy / project.COPY_RECORD).write_text(text, encoding="utf-8")
        return project.read_copy_record(self.copy)

    def test_a_written_record_reads_back(self):
        text = project.copy_record_text({"b/SKILL.md": self.A_DIGEST})
        self.assertEqual(self.record(text), {"b/SKILL.md": self.A_DIGEST})

    def test_a_line_in_another_form_is_skipped_and_the_rest_is_read(self):
        read = self.record(
            f"junk\n{self.A_DIGEST} one-space.md\nABC  short.md\n"
            f"{self.A_DIGEST}  kept.md\n"
        )
        self.assertEqual(read, {"kept.md": self.A_DIGEST})

    def test_a_path_that_leaves_the_folder_is_skipped(self):
        read = self.record(
            f"{self.A_DIGEST}  ../outside.md\n{self.A_DIGEST}  /etc/hosts\n"
            f"{self.A_DIGEST}  a/../../b.md\n"
        )
        self.assertEqual(read, {})

    def test_a_record_past_the_size_limit_counts_as_no_record(self):
        line = f"{self.A_DIGEST}  kept.md\n"
        many = line * (project.COPY_RECORD_LIMIT // len(line) + 1)
        self.assertEqual(self.record(many), {})

    def test_a_linked_record_is_never_read(self):
        real = self.copy.parent / "elsewhere"
        real.write_text(f"{self.A_DIGEST}  kept.md\n", encoding="utf-8")
        (self.copy / project.COPY_RECORD).symlink_to(real)
        self.assertEqual(project.read_copy_record(self.copy), {})

    def test_the_record_itself_is_no_skill_file(self):
        self.record("")
        (self.copy / "a.md").write_text("x", encoding="utf-8")
        self.assertEqual(project.skill_files(self.copy), ["a.md"])

    def test_a_file_browsers_own_file_is_no_skill_file(self):
        (self.copy / "a").mkdir()
        (self.copy / "a" / "SKILL.md").write_text("x", encoding="utf-8")
        for name in (".DS_Store", "a/.DS_Store", "Thumbs.db", "a/desktop.ini"):
            (self.copy / name).write_text("", encoding="utf-8")
        self.assertEqual(project.skill_files(self.copy), ["a/SKILL.md"])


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
        link = a_folder(self) / "link"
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
        root = a_folder(self)
        place_layout(root)
        (root / A_SUBDIRECTORY).mkdir(parents=True)

        self.assertEqual(find_project_root(root), root)
        with self.assertRaises(NoProjectError) as raised:
            find_project_root(root / A_SUBDIRECTORY)

        self.assertIn("in no git repository", str(raised.exception))

    def test_the_message_names_the_install_step_in_both_spellings(self):
        root = a_folder(self)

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


def a_project_with_a_prd(case):
    root = a_project(case)
    (root / "docs").mkdir()
    (root / "docs" / "prd.md").write_text(A_PRD, encoding="utf-8")
    return root


def place_schemas(root):
    shutil.copytree(_SCHEMAS, root / "schemas" / "scratch")


def run_engine(engine, *argv, cwd, stdin=""):
    return subprocess.run(
        [sys.executable, "-B", str(_ENGINES / engine), *argv],
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
        env=GIT_ENV,
    )


def commit_everything(root):
    if shutil.which("git") is None:
        raise unittest.SkipTest("git unavailable")
    for argv in (
        ("init", "-q"),
        ("add", "."),
        ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init"),
    ):
        subprocess.run(["git", *argv], cwd=root, check=True, text=True, env=GIT_ENV)


def assert_refused_in_one_line(case, done, bare):
    """Assert that the engine named the layout it looked for and the folder it was run in."""
    case.assertEqual(done.returncode, NO_PROJECT_EXIT, done.stderr)
    case.assertEqual(done.stdout, "")
    case.assertEqual(len(done.stderr.splitlines()), 1, done.stderr)
    case.assertIn(LAYOUT.as_posix(), done.stderr)
    case.assertIn(str(bare), done.stderr)


class HandoffOnAProject(unittest.TestCase):
    def setUp(self):
        self.project = a_project(self)
        place_schemas(self.project)

    def append(self, *options, cwd):
        return run_engine(
            "handoff.py",
            "append",
            A_RECORD_TYPE,
            *options,
            cwd=cwd,
            stdin=json.dumps(A_RECORD),
        )

    def test_an_append_from_a_subdirectory_lands_in_the_ledger_of_the_project(self):
        done = self.append(cwd=self.project / A_SUBDIRECTORY)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.project / LEDGER).is_file())
        self.assertFalse((self.project / A_SUBDIRECTORY / LEDGER).exists())

    def test_a_relative_file_option_from_a_subdirectory_names_a_path_below_it(self):
        a_ledger = "own.jsonl"

        done = self.append("--file", a_ledger, cwd=self.project / A_SUBDIRECTORY)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.project / A_SUBDIRECTORY / a_ledger).is_file())
        self.assertFalse((self.project / a_ledger).exists())

    def test_no_project_above_is_refused_in_one_line(self):
        bare = a_repository(self)

        done = run_engine("handoff.py", "validate", cwd=bare)

        assert_refused_in_one_line(self, done, bare)

    def test_a_reader_given_its_ledger_answers_with_no_project_above(self):
        bare = a_repository(self)
        self.append(cwd=self.project)

        done = run_engine(
            "handoff.py", "view", "--file", str(self.project / LEDGER), cwd=bare
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(SOME_REQ_ID, done.stdout)

    def test_a_reader_of_the_schemas_given_its_ledger_alone_is_refused(self):
        bare = a_repository(self)
        self.append(cwd=self.project)
        ledger = str(self.project / LEDGER)

        for argv in (
            ("validate", "--file", ledger),
            ("next-retry", "--file", ledger, "--req-id", SOME_REQ_ID),
        ):
            with self.subTest(argv=argv):
                assert_refused_in_one_line(
                    self, run_engine("handoff.py", *argv, cwd=bare), bare
                )

    def test_a_validation_given_every_path_answers_with_no_project_above(self):
        bare = a_repository(self)
        self.append(cwd=self.project)

        done = run_engine(
            "handoff.py",
            "validate",
            "--file",
            str(self.project / LEDGER),
            "--schemas",
            str(self.project / "schemas" / "scratch"),
            "--layout",
            str(self.project / LAYOUT),
            cwd=bare,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 records valid", done.stdout)

    def test_a_writer_given_its_ledger_is_refused_with_no_project_above(self):
        bare = a_repository(self)

        done = self.append("--file", "own.jsonl", cwd=bare)

        assert_refused_in_one_line(self, done, bare)
        self.assertFalse((bare / "own.jsonl").exists())

    def test_help_answers_with_no_project_above(self):
        bare = a_repository(self)

        done = run_engine("handoff.py", "append", "--help", cwd=bare)

        self.assertEqual(done.returncode, 0, done.stderr)


class LedgerInsideTheProject(unittest.TestCase):
    """The default ledger, and the folder that holds it, resolve inside the project."""

    def setUp(self):
        self.project = a_project(self)
        place_schemas(self.project)

    def append(self, *, cwd):
        return run_engine(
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
        outside = a_folder(self) / "ledger.jsonl"
        outside.write_text("", encoding="utf-8")
        (self.project / LEDGER).parent.mkdir()
        (self.project / LEDGER).symlink_to(outside)

        for argv in (("validate",), ("show",), ("latest", "--type", A_RECORD_TYPE)):
            with self.subTest(argv=argv):
                self.assert_refused(
                    run_engine("handoff.py", *argv, cwd=self.project), outside
                )
        self.assert_refused(self.append(cwd=self.project), outside)
        self.assertEqual(outside.read_text(encoding="utf-8"), "")

    def test_a_ledger_folder_linked_out_of_the_project_is_refused(self):
        outside = a_folder(self)
        (self.project / LEDGER.parent).symlink_to(outside)

        done = self.append(cwd=self.project / A_SUBDIRECTORY)

        self.assert_refused(done, outside / LEDGER.name)
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_ledger_hard_linked_to_a_file_outside_the_project_is_refused(self):
        outside = a_folder(self) / "ledger.jsonl"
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


class GradingOnAProject(unittest.TestCase):
    def setUp(self):
        self.project = a_project_with_a_prd(self)
        place_schemas(self.project)

    def contracts_sync(self, cwd):
        return run_engine(
            "grading.py", "contracts-sync", "--feature", SOME_REQ_ID, cwd=cwd
        )

    def test_a_check_from_a_subdirectory_reads_the_briefs_of_the_project(self):
        design_doc = self.project / "docs" / "system-design.md"
        design_doc.write_text(f"# Design\n\n{SOME_REQ_ID}\n", encoding="utf-8")

        done = self.contracts_sync(self.project / A_SUBDIRECTORY)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("recorded in the PRD and design doc", done.stdout)

    def test_an_extract_from_a_subdirectory_appends_to_the_ledger_of_the_project(self):
        commit_everything(self.project)

        done = run_engine(
            "grading.py",
            "extract",
            "--feature",
            SOME_REQ_ID,
            "--base",
            "HEAD",
            cwd=self.project / A_SUBDIRECTORY,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        ledger = (self.project / LEDGER).read_text(encoding="utf-8")
        self.assertEqual(json.loads(ledger)["type"], "grader-features")

    def test_no_project_above_is_refused_in_one_line(self):
        bare = a_repository(self)
        assert_refused_in_one_line(self, self.contracts_sync(bare), bare)


class ChangesetOnAProject(unittest.TestCase):
    def setUp(self):
        self.project = a_project(self)

    def test_a_change_set_from_a_subdirectory_spells_paths_from_the_project(self):
        (self.project / A_CHANGED_FILE).write_text("one\n", encoding="utf-8")
        commit_everything(self.project)
        (self.project / A_CHANGED_FILE).write_text("two\n", encoding="utf-8")

        done = run_engine(
            "changeset.py",
            "--name-only",
            "--base",
            "HEAD",
            cwd=self.project / A_SUBDIRECTORY,
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [A_CHANGED_FILE])
        self.assertFalse((self.project / A_SUBDIRECTORY / ".scratch").exists())

    def test_no_project_above_is_refused_in_one_line(self):
        bare = a_repository(self)

        done = run_engine("changeset.py", "--name-only", cwd=bare)

        assert_refused_in_one_line(self, done, bare)


class BacklogOnAProject(unittest.TestCase):
    def setUp(self):
        self.project = a_project_with_a_prd(self)

    def candidates(self, cwd):
        return run_engine(
            "backlog.py", "candidates", "--no-connector", "--json", cwd=cwd
        )

    def test_candidates_from_a_subdirectory_come_from_the_prd_of_the_project(self):
        commit_everything(self.project)

        done = self.candidates(self.project / A_SUBDIRECTORY)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(SOME_REQ_ID, done.stdout)

    def test_no_project_above_is_refused_in_one_line(self):
        bare = a_repository(self)
        assert_refused_in_one_line(self, self.candidates(bare), bare)


class DoctorOnAProject(unittest.TestCase):
    def setUp(self):
        self.project = a_project_with_a_prd(self)

    def test_a_check_from_a_subdirectory_reads_the_files_of_the_project(self):
        done = run_engine("doctor.py", "check", cwd=self.project / A_SUBDIRECTORY)

        self.assertIn("PASS docs/prd.md: exists", done.stdout)

    def test_no_project_above_is_refused_in_one_line(self):
        bare = a_repository(self)

        done = run_engine("doctor.py", "check", cwd=bare)

        assert_refused_in_one_line(self, done, bare)

    def test_a_named_project_root_is_checked_with_no_project_above(self):
        bare = a_repository(self)

        done = run_engine("doctor.py", "check", "--project-root", str(bare), cwd=bare)

        self.assertIn("FAIL docs/prd.md", done.stdout)


class NoBytecode(unittest.TestCase):
    """The engines run as an agent starts them: without -B, so only the engines can keep bytecode out."""

    def test_no_engine_writes_bytecode_beside_itself(self):
        holder = a_folder(self)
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


if __name__ == "__main__":
    unittest.main()
