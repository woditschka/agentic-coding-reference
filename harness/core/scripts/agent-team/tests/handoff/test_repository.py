#!/usr/bin/env python3
"""The git repository gateway, exercised against a throwaway repository."""

import os
import subprocess
import unittest
import unittest.mock
from datetime import datetime
from pathlib import Path

from handoff import (
    PRD_PATH,
    Baseline,
    GitRepository,
    stored_prd_name,
)

from tests.folders import a_folder, work_in
from tests.support import A_DESIGN_DOC

COMMIT_DATE = "2026-01-01T00:00:00Z"
COMMIT_SECONDS = datetime.fromisoformat(COMMIT_DATE).timestamp()
A_LATER_DATE = "2026-02-01T00:00:00Z"
AN_ADR = "docs/adr/0001-x.md"
AN_ABSENT_FILE = "docs/absent.md"
PRD_TEXT = "prd\n"
LATIN1_BYTES = b"caf\xe9\n"
AN_ADR_WITH_A_NON_ASCII_NAME = "docs/adr/0002-überblick.md"
A_DOC_WITH_A_NON_ASCII_NAME = "docs/adr/0003-größe.md"
LAYOUT_PATH = "scripts/layout.toml"
A_LAYOUT_WITHOUT_MEMBERS = '[project]\nname = "x"\n'
A_LAYOUT_WITH_TWO_MEMBERS = (
    '[workspace.members.first]\npath = "../first-member"\n'
    '[workspace.members.second]\npath = "../second-member"\n'
)
GIT_ENV = {
    **os.environ,
    "GIT_COMMITTER_DATE": COMMIT_DATE,
    "GIT_AUTHOR_DATE": COMMIT_DATE,
}


def git(*argv, env=None):
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", *argv],
        check=True,
        env=env or GIT_ENV,
        capture_output=True,
        text=True,
    )


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")


# The audited docs as a project may have added them on a file system that
# folds case: one file each, under a spelling the harness does not use.
A_PRD_IN_ANOTHER_CASE = "docs/PRD.md"
A_DESIGN_DOC_IN_ANOTHER_CASE = "docs/System-Design.md"
AN_ADR_IN_ANOTHER_CASE = "docs/ADR/0001-x.md"
STAGED_TEXT = "staged\n"
A_BROKEN_GIT_CONFIG = "[core\n"


def commit_a_file(path, text):
    """Commit one file, starting the repository when the working directory has none."""
    write(path, text)
    if not Path(".git").exists():
        git("init", "-q")
    git("add", path)
    git("commit", "-q", "-m", f"add {path}")


def stage(path, text):
    """Stage the text for the path and put the working file back as it was."""
    before = Path(path).read_text(encoding="utf-8")
    write(path, text)
    git("add", path)
    write(path, before)


def seed_commit():
    write(A_DESIGN_DOC, "design\n")
    write(AN_ADR, "adr\n")
    write(PRD_PATH, "prd\n")
    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "seed")


class State(unittest.TestCase):
    def setUp(self):
        work_in(self, a_folder(self))
        self.repository = GitRepository()

    def test_a_committed_repository_is_ok(self):
        seed_commit()

        self.assertEqual(self.repository.state(), "ok")

    def test_a_repository_without_a_commit_is_unborn(self):
        git("init", "-q")

        self.assertEqual(self.repository.state(), "unborn")

    def test_a_plain_directory_is_no_repository(self):
        self.assertEqual(self.repository.state(), "no-repo")

    def test_a_repository_git_refuses_to_read_is_none_in_every_folder_below(self):
        seed_commit()
        Path(".git/config").write_text(A_BROKEN_GIT_CONFIG, encoding="utf-8")
        os.chdir("docs")

        self.assertIsNone(self.repository.state())

    def test_a_git_that_cannot_run_reads_as_none(self):
        with unittest.mock.patch.object(
            subprocess, "run", side_effect=OSError("no git")
        ):
            self.assertIsNone(self.repository.state())


class StoredPrdName(unittest.TestCase):
    def test_a_repository_that_stores_no_prd_names_the_prd_path(self):
        self.assertEqual(stored_prd_name([]), PRD_PATH)

    def test_the_one_stored_spelling_is_the_name(self):
        self.assertEqual(
            stored_prd_name([A_PRD_IN_ANOTHER_CASE]), A_PRD_IN_ANOTHER_CASE
        )

    def test_two_stored_spellings_name_no_prd(self):
        self.assertIsNone(stored_prd_name([A_PRD_IN_ANOTHER_CASE, PRD_PATH]))


class CommittedPrd(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)
        work_in(self, self.root)
        self.repository = GitRepository()

    def test_the_prd_at_head_is_read_by_lines(self):
        seed_commit()
        write(PRD_PATH, "edited\n")

        self.assertEqual(self.repository.committed_prd_lines(), ["prd"])

    def test_a_prd_untracked_at_head_reads_as_empty(self):
        write(A_DESIGN_DOC, "design\n")
        git("init", "-q")
        git("add", ".")
        git("commit", "-q", "-m", "seed")
        write(PRD_PATH, "prd\n")

        self.assertEqual(self.repository.committed_prd_lines(), [])

    def test_a_prd_committed_under_another_case_spelling_is_read(self):
        commit_a_file(A_PRD_IN_ANOTHER_CASE, PRD_TEXT)

        self.assertEqual(self.repository.committed_prd_lines(), ["prd"])

    def test_a_prd_renamed_in_the_index_reads_as_none(self):
        commit_a_file(A_PRD_IN_ANOTHER_CASE, PRD_TEXT)
        git("mv", A_PRD_IN_ANOTHER_CASE, PRD_PATH)

        self.assertIsNone(self.repository.committed_prd_lines())

    def test_a_prd_staged_and_not_committed_reads_as_empty(self):
        commit_a_file(A_DESIGN_DOC, "design\n")
        write(PRD_PATH, PRD_TEXT)
        git("add", PRD_PATH)

        self.assertEqual(self.repository.committed_prd_lines(), [])

    def test_a_nested_checkout_reads_its_own_prd(self):
        seed_commit()
        write("apps/svc/docs/prd.md", "nested prd\n")
        git("add", ".")
        git("commit", "-q", "-m", "svc")
        os.chdir(self.root / "apps" / "svc")

        self.assertEqual(self.repository.committed_prd_lines(), ["nested prd"])

    def test_a_committed_prd_that_is_not_utf8_reads_as_none(self):
        seed_commit()
        Path(PRD_PATH).write_bytes(LATIN1_BYTES)
        git("add", ".")
        git("commit", "-q", "-m", "latin-1 prd")

        self.assertIsNone(self.repository.committed_prd_lines())

    def test_no_repository_reads_as_none(self):
        self.assertIsNone(self.repository.committed_prd_lines())


class WorktreePrd(unittest.TestCase):
    def setUp(self):
        work_in(self, a_folder(self))
        self.repository = GitRepository()

    def test_a_present_prd_is_read(self):
        write(PRD_PATH, "prd\n")

        self.assertEqual(self.repository.worktree_prd_text(), "prd\n")

    def test_another_working_file_is_read_and_an_absent_one_is_none(self):
        write(A_DESIGN_DOC, "design\n")

        self.assertEqual(self.repository.worktree_text(A_DESIGN_DOC), "design\n")
        self.assertIsNone(self.repository.worktree_text(AN_ABSENT_FILE))

    def test_an_absent_prd_reads_as_empty(self):
        self.assertEqual(self.repository.worktree_prd_text(), "")

    def test_a_prd_at_the_size_cap_is_read(self):
        write(PRD_PATH, PRD_TEXT)
        at_cap = GitRepository(prd_size_cap=len(PRD_TEXT))

        self.assertEqual(at_cap.worktree_prd_text(), PRD_TEXT)

    def test_a_prd_over_the_size_cap_reads_as_none(self):
        write(PRD_PATH, PRD_TEXT)
        under_cap = GitRepository(prd_size_cap=len(PRD_TEXT) - 1)

        self.assertIsNone(under_cap.worktree_prd_text())


class StagedPrd(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)
        work_in(self, self.root)
        self.repository = GitRepository()

    def test_a_staged_edit_is_read_while_the_working_file_reads_as_committed(self):
        commit_a_file(A_PRD_IN_ANOTHER_CASE, PRD_TEXT)
        stage(A_PRD_IN_ANOTHER_CASE, STAGED_TEXT)

        self.assertEqual(self.repository.staged_prd_text(), STAGED_TEXT)

    def test_an_index_without_a_prd_reads_as_empty(self):
        commit_a_file(A_DESIGN_DOC, "design\n")
        write(PRD_PATH, PRD_TEXT)

        self.assertEqual(self.repository.staged_prd_text(), "")

    def test_a_nested_checkout_asks_about_its_own_committed_file(self):
        commit_a_file("docs/prd.md", "root prd\n")
        commit_a_file("apps/svc/docs/adr/one.md", "nested\n")
        os.chdir(self.root / "apps" / "svc")

        self.assertTrue(self.repository.committed_at_head("docs/adr/one.md"))
        self.assertFalse(self.repository.committed_at_head("docs/prd.md"))

    def test_a_nested_checkout_reads_its_own_staged_prd(self):
        seed_commit()
        commit_a_file("apps/svc/docs/prd.md", "nested prd\n")
        os.chdir(self.root / "apps" / "svc")

        self.assertEqual(self.repository.staged_prd_text(), "nested prd\n")

    def test_a_staged_prd_that_is_not_utf8_reads_as_none(self):
        seed_commit()
        Path(PRD_PATH).write_bytes(LATIN1_BYTES)
        git("add", PRD_PATH)

        self.assertIsNone(self.repository.staged_prd_text())


class DirtyDesignDocs(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)
        work_in(self, self.root)
        self.repository = GitRepository()

    def test_a_clean_tree_has_no_dirty_paths(self):
        seed_commit()

        self.assertEqual(self.repository.dirty_design_doc_paths(), [])

    def test_a_tracked_edit_an_untracked_file_and_an_ignored_file_are_all_dirty(self):
        seed_commit()
        write(A_DESIGN_DOC, "edited\n")
        write("docs/adr/0002-new.md", "new\n")
        write(".gitignore", "docs/adr/*-ignored.md\n")
        write("docs/adr/0003-ignored.md", "ignored\n")

        self.assertEqual(
            self.repository.dirty_design_doc_paths(),
            ["docs/adr/0002-new.md", "docs/adr/0003-ignored.md", A_DESIGN_DOC],
        )

    def test_a_staged_edit_is_dirty_while_the_working_file_reads_as_committed(self):
        seed_commit()
        commit_a_file(f"apps/svc/{AN_ADR}", "adr\n")
        os.chdir(self.root / "apps" / "svc")
        stage(AN_ADR, STAGED_TEXT)

        self.assertEqual(self.repository.dirty_design_doc_paths(), [AN_ADR])

    def test_docs_of_another_case_spelling_are_dirty_under_their_stored_names(self):
        commit_a_file(A_DESIGN_DOC_IN_ANOTHER_CASE, "design\n")
        commit_a_file(AN_ADR_IN_ANOTHER_CASE, "adr\n")
        commit_a_file(".gitignore", "docs/ADR/*-ignored.md\n")
        write(A_DESIGN_DOC_IN_ANOTHER_CASE, "edited\n")
        write(AN_ADR_IN_ANOTHER_CASE, "edited\n")
        write("docs/ADR/0002-new.md", "new\n")
        write("docs/ADR/0003-ignored.md", "ignored\n")

        self.assertEqual(
            self.repository.dirty_design_doc_paths(),
            [
                AN_ADR_IN_ANOTHER_CASE,
                "docs/ADR/0002-new.md",
                "docs/ADR/0003-ignored.md",
                A_DESIGN_DOC_IN_ANOTHER_CASE,
            ],
        )

    def test_a_non_ascii_file_name_is_spelled_as_the_project_spells_it(self):
        seed_commit()
        write(A_DOC_WITH_A_NON_ASCII_NAME, "tracked\n")
        git("add", ".")
        git("commit", "-q", "-m", "tracked")
        write(A_DOC_WITH_A_NON_ASCII_NAME, "edited\n")
        write(AN_ADR_WITH_A_NON_ASCII_NAME, "new\n")

        self.assertEqual(
            self.repository.dirty_design_doc_paths(),
            [AN_ADR_WITH_A_NON_ASCII_NAME, A_DOC_WITH_A_NON_ASCII_NAME],
        )

    def test_the_prd_is_outside_the_audited_docs(self):
        seed_commit()
        write(PRD_PATH, "edited\n")

        self.assertEqual(self.repository.dirty_design_doc_paths(), [])

    def test_a_nested_checkout_reports_project_relative_paths(self):
        seed_commit()
        write("apps/svc/docs/system-design.md", "design\n")
        git("add", ".")
        git("commit", "-q", "-m", "svc")
        os.chdir(self.root / "apps" / "svc")
        write(A_DESIGN_DOC, "edited\n")

        self.assertEqual(self.repository.dirty_design_doc_paths(), [A_DESIGN_DOC])

    def test_no_repository_reads_as_none(self):
        self.assertIsNone(self.repository.dirty_design_doc_paths())


class DesignDocsBaseline(unittest.TestCase):
    def setUp(self):
        work_in(self, a_folder(self))
        self.repository = GitRepository()

    def test_the_last_commit_touching_the_docs_is_the_baseline(self):
        seed_commit()

        self.assertEqual(
            self.repository.design_docs_baseline(), Baseline(True, COMMIT_SECONDS)
        )

    def test_a_doc_of_another_case_spelling_sets_the_baseline(self):
        commit_a_file(A_DESIGN_DOC_IN_ANOTHER_CASE, "design\n")

        self.assertEqual(
            self.repository.design_docs_baseline(), Baseline(True, COMMIT_SECONDS)
        )

    def test_a_commit_elsewhere_does_not_move_the_baseline(self):
        seed_commit()
        write("unrelated.txt", "x\n")
        later = {
            **GIT_ENV,
            "GIT_COMMITTER_DATE": A_LATER_DATE,
            "GIT_AUTHOR_DATE": A_LATER_DATE,
        }
        git("add", ".", env=later)
        git("commit", "-q", "-m", "x", env=later)

        self.assertEqual(
            self.repository.design_docs_baseline(), Baseline(True, COMMIT_SECONDS)
        )

    def test_no_commit_touching_the_docs_is_readable_without_seconds(self):
        write("other.txt", "x\n")
        git("init", "-q")
        git("add", ".")
        git("commit", "-q", "-m", "seed")

        self.assertEqual(self.repository.design_docs_baseline(), Baseline(True, None))

    def test_no_repository_is_unreadable(self):
        self.assertEqual(self.repository.design_docs_baseline(), Baseline(False))


class MemberFolders(unittest.TestCase):
    def setUp(self):
        work_in(self, a_folder(self))
        self.repository = GitRepository()

    def folders_declared_by(self, layout):
        write(LAYOUT_PATH, layout)
        return self.repository.member_folders()

    def a_member_with(self, entry):
        return self.folders_declared_by(f"[workspace.members]\nfirst = {entry}\n")

    def test_a_project_without_a_layout_has_no_members(self):
        self.assertEqual(self.repository.member_folders(), frozenset())

    def test_a_layout_without_the_members_table_has_no_members(self):
        self.assertEqual(
            self.folders_declared_by(A_LAYOUT_WITHOUT_MEMBERS), frozenset()
        )

    def test_each_declared_member_is_named_by_its_folder(self):
        self.assertEqual(
            self.folders_declared_by(A_LAYOUT_WITH_TWO_MEMBERS),
            {"first-member", "second-member"},
        )

    def test_a_layout_that_is_not_toml_reads_as_none(self):
        self.assertIsNone(self.folders_declared_by("[workspace.members\n"))

    def test_a_layout_that_is_not_utf8_reads_as_none(self):
        Path(LAYOUT_PATH).parent.mkdir(parents=True)
        Path(LAYOUT_PATH).write_bytes(LATIN1_BYTES)

        self.assertIsNone(self.repository.member_folders())

    def test_a_folder_in_place_of_the_layout_reads_as_none(self):
        Path(LAYOUT_PATH).mkdir(parents=True)

        self.assertIsNone(self.repository.member_folders())

    def test_a_path_that_is_not_one_folder_beside_the_project_names_no_member(self):
        for path in (
            "../a/b",
            "../a/",
            "a",
            "./a",
            "/a",
            "../..",
            "../.",
            "..",
            "",
            "../a\\nb",
        ):
            with self.subTest(path=path):
                self.assertEqual(
                    self.a_member_with(f'{{ path = "{path}" }}'), frozenset()
                )

    def test_a_member_of_another_shape_names_no_member(self):
        for entry in ('"../a"', "7", "{ path = 7 }", '{ path = ["../a"] }', "{}"):
            with self.subTest(entry=entry):
                self.assertEqual(self.a_member_with(entry), frozenset())

    def test_a_workspace_or_members_value_that_is_no_table_has_no_members(self):
        for layout in ('workspace = "x"\n', '[workspace]\nmembers = ["../a"]\n'):
            with self.subTest(layout=layout):
                self.assertEqual(self.folders_declared_by(layout), frozenset())

    def test_a_malformed_member_leaves_the_others_declared(self):
        layout = A_LAYOUT_WITH_TWO_MEMBERS + "[workspace.members.third]\npath = 7\n"

        self.assertEqual(
            self.folders_declared_by(layout), {"first-member", "second-member"}
        )


if __name__ == "__main__":
    unittest.main()
