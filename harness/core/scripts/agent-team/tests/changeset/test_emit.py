"""The base-ref rule and the change set the arguments name, over a real repository."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

from changeset.baseline import Ledger, baseline_for, fallback_base, read_ledger
from changeset.config import ChangeSetError
from changeset.emit import (
    base_trees,
    changesets_for,
    cmd_changeset,
    default_base,
    unnamed_slice,
)
from changeset.git_facts import WORKTREE, numstat, snapshot_worktree
from changeset.workspace import Member

SOME_COMMIT = "abc1234"
NO_GLOBS = ()
SOME_GLOBS = ("vendor/**",)
A_MEMBER_PATH = "../product-api"
A_TREE = "a" * 40
ANOTHER_TREE = "b" * 40
A_REQUIREMENT = "REQ-AA-001"
ANOTHER_REQUIREMENT = "REQ-BB-001"
AN_UNKNOWN_REQUIREMENT = "REQ-ZZ-999"
A_MISSING_COMMIT = "0" * 40
# A req_id that carries a terminal title sequence and a screen clear.
A_REQUIREMENT_WITH_CONTROL_BYTES = "X\x1b]0;t\x07\x1b[2J"


def a_member(key="api", path=A_MEMBER_PATH):
    return Member(key=key, path=path, stack="generic", contracts=(), depends_on=())


def arguments(**given):
    """Return the parsed arguments of a plain run over the working tree, changed by `given`."""
    plain = {
        "base": None,
        "head": WORKTREE,
        "base_tree": None,
        "name_only": False,
        "feature": None,
    }
    return Namespace(**{**plain, **given})


def a_decision(req_id, **fields):
    record = {"type": "route-decision", "req_id": req_id, "author": "route-engine"}
    return {**record, **fields}


def changeset_for(args):
    """Return the project's own change set of a single repository."""
    (project,) = changesets_for(args, NO_GLOBS)
    return project


class BaseTrees(unittest.TestCase):
    def test_no_override_names_no_tree(self):
        self.assertEqual(dict(base_trees(arguments(), ())), {})

    def test_a_bare_tree_is_the_projects(self):
        self.assertEqual(
            dict(base_trees(arguments(base_tree=A_TREE), ())), {None: A_TREE}
        )

    def test_a_keyed_tree_is_the_members_and_may_join_the_projects(self):
        given = arguments(base_tree=[A_TREE, f"api={ANOTHER_TREE}"])
        self.assertEqual(
            dict(base_trees(given, (a_member(),))), {None: A_TREE, "api": ANOTHER_TREE}
        )

    def test_a_key_naming_no_declared_member_is_refused(self):
        with self.assertRaises(ChangeSetError):
            base_trees(arguments(base_tree=f"web={A_TREE}"), (a_member(),))

    def test_an_empty_tree_after_the_key_is_refused(self):
        with self.assertRaises(ChangeSetError):
            base_trees(arguments(base_tree="api="), (a_member(),))

    def test_a_repeated_bare_tree_is_refused(self):
        with self.assertRaises(ChangeSetError):
            base_trees(arguments(base_tree=[A_TREE, ANOTHER_TREE]), ())


class DefaultBase(unittest.TestCase):
    def test_a_working_tree_head_leaves_the_base_to_the_slice_baseline(self):
        self.assertIsNone(default_base(arguments()))

    def test_an_explicit_base_is_kept(self):
        self.assertEqual(default_base(arguments(base="main")), "main")

    def test_a_committed_head_without_a_base_is_refused(self):
        with self.assertRaises(ChangeSetError):
            default_base(arguments(head=SOME_COMMIT))


class LedgerReading(unittest.TestCase):
    """The ledger as the baseline reads it: one record a line, a repeated key never one."""

    def ledger(self, *lines):
        holder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, holder)
        path = holder / "handoff.jsonl"
        path.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        return read_ledger(path)

    def decision(self, req_id, **fields):
        return json.dumps(a_decision(req_id, **fields))

    def test_the_first_decision_of_a_requirement_names_its_start(self):
        ledger = self.ledger(
            self.decision(A_REQUIREMENT, start={"commit": A_TREE}),
            self.decision(A_REQUIREMENT, start={"commit": ANOTHER_TREE}),
        )

        self.assertEqual(ledger.start_of(A_REQUIREMENT).commit, A_TREE)

    def test_a_start_of_another_requirement_is_never_borrowed(self):
        ledger = self.ledger(
            self.decision(ANOTHER_REQUIREMENT, start={"commit": A_TREE}),
            self.decision(A_REQUIREMENT),
        )

        self.assertIsNone(ledger.start_of(A_REQUIREMENT))

    def test_a_start_the_engine_did_not_write_is_none(self):
        ledger = self.ledger(
            self.decision(A_REQUIREMENT, author="root", start={"commit": A_TREE})
        )

        self.assertIsNone(ledger.start_of(A_REQUIREMENT))

    def test_a_line_that_repeats_a_key_is_no_record(self):
        first, second = (
            json.dumps({"commit": tree}) for tree in (A_TREE, ANOTHER_TREE)
        )
        repeated = self.decision(A_REQUIREMENT)[:-1] + (
            f', "start": {first}, "start": {second}}}'
        )

        ledger = self.ledger(repeated)

        self.assertEqual(ledger.records, ())
        self.assertIsNone(ledger.start_of(A_REQUIREMENT))

    def test_a_requirement_is_open_until_its_closing_decision_is_its_last_record(self):
        ledger = self.ledger(
            self.decision(A_REQUIREMENT),
            self.decision(ANOTHER_REQUIREMENT),
            self.decision(A_REQUIREMENT, rule="feature-complete"),
        )

        self.assertEqual(ledger.open_requirements(), (ANOTHER_REQUIREMENT,))
        self.assertEqual(ledger.default_requirement(), ANOTHER_REQUIREMENT)

    def test_a_record_after_the_closing_decision_reopens_the_requirement(self):
        ledger = self.ledger(
            self.decision(A_REQUIREMENT, rule="feature-complete"),
            self.decision(A_REQUIREMENT),
        )

        self.assertEqual(ledger.open_requirements(), (A_REQUIREMENT,))

    def test_with_none_or_several_open_the_latest_record_names_the_default(self):
        closed = self.decision(A_REQUIREMENT, rule="feature-complete")
        several = (self.decision(A_REQUIREMENT), self.decision(ANOTHER_REQUIREMENT))

        self.assertEqual(self.ledger(closed).default_requirement(), A_REQUIREMENT)
        self.assertEqual(
            self.ledger(*several).default_requirement(), ANOTHER_REQUIREMENT
        )

    def test_a_missing_ledger_holds_no_record(self):
        self.assertEqual(
            read_ledger(Path(tempfile.gettempdir()) / "absent.jsonl").records, ()
        )


class RequirementUnderReview(unittest.TestCase):
    """A ledger of two open requirements, and the arguments that must name one of them."""

    LEDGER = Ledger((a_decision(A_REQUIREMENT), a_decision(ANOTHER_REQUIREMENT)))

    def test_a_requirement_the_ledger_holds_is_named(self):
        self.assertIsNone(unnamed_slice(arguments(feature=A_REQUIREMENT), self.LEDGER))

    def test_a_requirement_the_ledger_does_not_hold_is_refused(self):
        refusal = unnamed_slice(arguments(feature=AN_UNKNOWN_REQUIREMENT), self.LEDGER)

        self.assertIn(AN_UNKNOWN_REQUIREMENT, refusal)

    def test_two_open_requirements_without_a_name_are_refused_naming_both(self):
        refusal = unnamed_slice(arguments(), self.LEDGER)

        for expected in (A_REQUIREMENT, ANOTHER_REQUIREMENT, "--feature"):
            self.assertIn(expected, refusal)

    def test_an_explicit_base_needs_no_name(self):
        self.assertIsNone(unnamed_slice(arguments(base=SOME_COMMIT), self.LEDGER))

    def test_one_open_requirement_needs_no_name(self):
        closed = a_decision(A_REQUIREMENT, rule="feature-complete")

        self.assertIsNone(
            unnamed_slice(arguments(), Ledger((*self.LEDGER.records, closed)))
        )

    def test_the_command_prints_the_refusal_without_control_bytes_and_no_diff(self):
        holder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, holder)
        ledger = holder / "handoff.jsonl"
        ledger.write_text(
            "".join(
                json.dumps(a_decision(req_id)) + "\n"
                for req_id in (A_REQUIREMENT, A_REQUIREMENT_WITH_CONTROL_BYTES)
            ),
            encoding="utf-8",
        )
        stdout, stderr = io.StringIO(), io.StringIO()

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cmd_changeset(arguments(), NO_GLOBS, ledger=ledger)

        self.assertEqual((code, stdout.getvalue()), (1, ""))
        self.assertIn("X]0;t[2J", stderr.getvalue())
        self.assertNotIn("\x1b", stderr.getvalue())
        self.assertNotIn("\x07", stderr.getvalue())


class ChangeSetForArguments(unittest.TestCase):
    """A repository with one base commit, one later commit, and an edit in the working tree."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo)
        cwd = Path.cwd()
        os.chdir(self.repo)
        self.addCleanup(os.chdir, cwd)
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        (self.repo / ".gitignore").write_text(".scratch/\n")
        (self.repo / "keep.txt").write_text("a\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.first = self.git("rev-parse", "HEAD")
        (self.repo / "keep.txt").write_text("b\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "second")
        self.second = self.git("rev-parse", "HEAD")
        (self.repo / "keep.txt").write_text("c\n")

    def git(self, *args):
        done = subprocess.run(
            ["git", *args], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def test_the_working_tree_diffs_against_head_by_default(self):
        changeset = changeset_for(arguments())

        self.assertEqual((changeset.base, changeset.tip), (self.second, self.second))
        self.assertEqual(changeset.head_kind, "worktree")
        self.assertNotEqual(changeset.head, self.git("rev-parse", "HEAD^{tree}"))

    def test_a_committed_range_narrows_its_base_to_the_merge_base(self):
        changeset = changeset_for(arguments(base=self.first, head="HEAD"))

        self.assertEqual(changeset.merge_base, self.first)
        self.assertEqual((changeset.base, changeset.head), (self.first, self.second))
        self.assertEqual(changeset.head_kind, "commit")

    def test_a_tree_override_diffs_the_raw_tree_with_no_tip(self):
        tree = self.git("rev-parse", "HEAD^{tree}")

        changeset = changeset_for(arguments(base_tree=tree))

        self.assertEqual((changeset.base, changeset.tip), (tree, None))
        self.assertTrue(changeset.resolved)

    def test_a_symbolic_tree_override_is_refused(self):
        with self.assertRaises(ChangeSetError):
            changeset_for(arguments(base_tree="HEAD"))

    def test_an_unresolvable_base_leaves_the_set_unresolved(self):
        changeset = changeset_for(arguments(base="nope"))

        self.assertIsNone(changeset.base)
        self.assertFalse(changeset.resolved)

    def drop_object(self, name):
        """Remove one loose object, so every git read that needs it fails."""
        (self.repo / ".git" / "objects" / name[:2] / name[2:]).unlink()

    def test_a_start_whose_ancestry_git_cannot_walk_is_a_git_failure(self):
        (self.repo / "keep.txt").write_text("d\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "third")
        self.drop_object(self.second)

        baseline = baseline_for(self.first)

        self.assertEqual(baseline.reason, "git-failed")

    def test_a_start_off_the_history_is_named_as_no_ancestor(self):
        self.git("checkout", "-q", "--orphan", "rewritten")
        self.git("commit", "-qm", "rewritten")

        self.assertEqual(baseline_for(self.first).reason, "slice-start-not-ancestor")

    def test_a_start_that_names_no_object_is_named_as_unreachable(self):
        self.assertEqual(
            baseline_for(A_MISSING_COMMIT).reason, "slice-start-unreachable"
        )

    def test_the_fallback_base_is_the_merge_base_with_the_default_branch(self):
        self.git("branch", "-M", "main")
        self.git("checkout", "-q", "-b", "feature")
        self.git("commit", "-qam", "branch work")

        self.assertEqual(fallback_base(), self.second)

    def test_a_recorded_start_is_the_base_and_the_emit_says_nothing_about_it(self):
        ledger = self.repo / ".scratch" / "handoff.jsonl"
        ledger.parent.mkdir()
        start = a_decision(A_REQUIREMENT, start={"commit": self.first})
        ledger.write_text(json.dumps(start) + "\n", encoding="utf-8")
        self.git("commit", "-qam", "all of the work")
        stdout, stderr = io.StringIO(), io.StringIO()

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cmd_changeset(arguments(name_only=True), NO_GLOBS, ledger=ledger)

        self.assertEqual((code, stderr.getvalue()), (0, ""))
        self.assertEqual(stdout.getvalue().split(), ["keep.txt"])
        self.assertEqual(changeset_for(arguments()).base, self.first)

    def test_a_rule_in_the_clones_own_exclude_file_is_named_as_a_local_override(self):
        (self.repo / ".git" / "info" / "exclude").write_text("secret.txt\n")
        (self.repo / "secret.txt").write_text("hidden from the snapshot\n")

        changeset = changeset_for(arguments())

        self.assertIn("local-git-override", changeset.forced)

    def test_a_layout_edit_of_an_earlier_round_still_drops_the_fix_deltas_filter(self):
        (self.repo / "scripts").mkdir()
        (self.repo / "scripts" / "layout.toml").write_text("sensitive = []\n")
        earlier = snapshot_worktree()
        (self.repo / "keep.txt").write_text("d\n")

        (project,) = changesets_for(arguments(base_tree=earlier), SOME_GLOBS)

        self.assertIn("layout-changed", project.forced)
        self.assertEqual(project.exclude_globs, ())

    def test_a_layout_check_git_cannot_run_is_a_git_failure(self):
        self.drop_object(self.git("rev-parse", f"{self.first}^{{tree}}"))

        changeset = changeset_for(arguments(base=self.first))

        self.assertEqual(changeset.forced, ("git-failed",))

    def test_the_emit_lists_the_changed_paths_with_name_only(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = cmd_changeset(arguments(name_only=True), NO_GLOBS)

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue().split(), ["keep.txt"])
        self.assertIn(
            "recorded slice start not used (no-slice-start)", stderr.getvalue()
        )

    def test_the_emit_refuses_an_unresolvable_base(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = cmd_changeset(arguments(base="nope"), NO_GLOBS)

        self.assertEqual(code, 1)
        self.assertIn("unresolved", stderr.getvalue())


class ProjectBelowTheRepositoryTop(unittest.TestCase):
    """A repository whose project sits in a folder below its top, with a layout file at each level."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.repo)
        self.project = self.repo / "proj"
        for folder in (self.repo, self.project):
            (folder / "scripts").mkdir(parents=True)
            (folder / "scripts" / "layout.toml").write_text("sensitive = []\n")
        (self.project / ".gitignore").write_text(".scratch/\n")
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        cwd = Path.cwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, cwd)

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
        )

    def test_an_edit_to_the_projects_layout_file_forces_and_drops_the_filter(self):
        (self.project / "scripts" / "layout.toml").write_text("sensitive = ['x']\n")

        (project,) = changesets_for(arguments(), SOME_GLOBS)

        self.assertIn("layout-changed", project.forced)
        self.assertEqual(project.exclude_globs, ())

    def test_an_edit_to_the_top_folders_layout_file_is_not_the_projects(self):
        (self.repo / "scripts" / "layout.toml").write_text("sensitive = ['x']\n")

        (project,) = changesets_for(arguments(), SOME_GLOBS)

        self.assertNotIn("layout-changed", project.forced)
        self.assertIn("outside-project", project.forced)
        self.assertEqual(project.exclude_globs, SOME_GLOBS)

    def write(self, folder, name):
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n")

    def emitted(self, globs=NO_GLOBS, **kwargs):
        """Return what the command prints for the working tree; its messages land in self.stderr."""
        stdout, self.stderr = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(self.stderr),
        ):
            code = cmd_changeset(arguments(**kwargs), globs)
        self.assertEqual(code, 0, self.stderr.getvalue())
        return stdout.getvalue()

    def test_a_changed_file_is_spelled_from_the_project_folder(self):
        self.write(self.project, "src/app.py")

        (project,) = changesets_for(arguments(), NO_GLOBS)

        self.assertEqual(self.emitted(name_only=True), "src/app.py\n")
        self.assertIn("+++ b/src/app.py\n", self.emitted())
        self.assertNotIn("outside", self.stderr.getvalue())
        self.assertNotIn("outside-project", project.forced)
        self.assertEqual(
            numstat(str(project.base), str(project.head), project.pathspecs),
            "1\t0\tsrc/app.py\n",
        )

    def test_a_change_outside_the_project_folder_is_not_in_the_set(self):
        self.write(self.repo, "other/app.py")

        self.assertEqual(self.emitted(name_only=True), "")
        self.assertEqual(self.emitted(), "")

    def test_a_change_in_a_sibling_folder_of_a_nested_project_is_reported(self):
        self.write(self.project, "src/app.py")
        self.write(self.repo, "other/app.py")
        self.write(self.repo, "other/more.py")

        (project,) = changesets_for(arguments(), SOME_GLOBS)
        listing = self.emitted(name_only=True)

        self.assertIn("outside-project", project.forced)
        self.assertEqual(project.outside_paths, 2)
        self.assertEqual(project.exclude_globs, SOME_GLOBS)
        self.assertEqual(listing, "src/app.py\n")
        self.assertEqual(
            self.stderr.getvalue().splitlines()[-1],
            "changeset: 2 changed paths outside the project folder proj/ are "
            "not in this change set (outside-project)",
        )

    def test_a_folder_whose_name_begins_like_the_projects_is_outside_it(self):
        self.write(self.repo, "proj-two/app.py")

        (project,) = changesets_for(arguments(), NO_GLOBS)

        self.assertEqual(project.outside_paths, 1)

    def test_an_exclude_glob_is_read_from_the_project_folder(self):
        self.write(self.project, "vendor/lib.py")
        self.write(self.project, "src/vendor/app.py")

        self.assertEqual(
            self.emitted(SOME_GLOBS, name_only=True), "src/vendor/app.py\n"
        )


class WorkspaceChangeSets(unittest.TestCase):
    """A project repository and one sibling member, each with a base commit and a working-tree edit."""

    def setUp(self):
        parent = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, parent)
        self.project = parent / "product"
        self.member = parent / "product-api"
        for repo, name in ((self.project, "keep.txt"), (self.member, "api.txt")):
            repo.mkdir()
            self.git(repo, "init", "-q")
            self.git(repo, "config", "user.email", "t@example.com")
            self.git(repo, "config", "user.name", "t")
            (repo / ".gitignore").write_text(".scratch/\n")
            (repo / name).write_text("a\n")
            self.git(repo, "add", "-A")
            self.git(repo, "commit", "-qm", "base")
            (repo / name).write_text("b\n")
        cwd = Path.cwd()
        os.chdir(self.project)
        self.addCleanup(os.chdir, cwd)

    def git(self, repo, *args):
        done = subprocess.run(
            ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    def emitted(self, members, **kwargs):
        stdout, self.stderr = io.StringIO(), io.StringIO()
        with (
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(self.stderr),
        ):
            code = cmd_changeset(arguments(**kwargs), NO_GLOBS, members)
        self.assertEqual(code, 0)
        return stdout.getvalue()

    def test_a_present_member_adds_its_own_set_after_the_projects(self):
        sets = changesets_for(arguments(), NO_GLOBS, (a_member(),))

        self.assertEqual([c.member_path for c in sets], [None, A_MEMBER_PATH])
        self.assertTrue(all(c.resolved for c in sets))

    def test_an_absent_member_adds_no_set(self):
        sets = changesets_for(arguments(), NO_GLOBS, (a_member(path="../missing"),))

        self.assertEqual([c.member_path for c in sets], [None])

    def test_the_listing_spells_a_members_paths_from_the_project(self):
        out = self.emitted((a_member(),), name_only=True)

        self.assertEqual(out.split(), ["keep.txt", f"{A_MEMBER_PATH}/api.txt"])
        self.assertIn(f"not used in {A_MEMBER_PATH!r}", self.stderr.getvalue())

    def test_the_diff_headers_spell_a_members_paths_from_the_project(self):
        out = self.emitted((a_member(),))

        self.assertIn("+++ b/keep.txt", out)
        self.assertIn(f"+++ b/{A_MEMBER_PATH}/api.txt", out)

    def test_an_exclude_glob_reaching_no_member_is_refused(self):
        with self.assertRaises(ChangeSetError):
            changesets_for(arguments(), ("../nobody/**",), (a_member(),))

    def test_a_keyed_tree_override_rebases_the_member_only(self):
        member_tree = self.git(self.member, "rev-parse", "HEAD^{tree}")

        sets = changesets_for(
            arguments(base_tree=[f"api={member_tree}"]), NO_GLOBS, (a_member(),)
        )

        self.assertEqual((sets[0].tip is not None, sets[1].tip), (True, None))
        self.assertEqual(sets[1].base, member_tree)


if __name__ == "__main__":
    unittest.main()
