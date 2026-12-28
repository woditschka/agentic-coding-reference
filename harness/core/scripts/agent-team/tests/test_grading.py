"""The grading application's own composition: the review-plan basis the engine records."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from argparse import Namespace
from pathlib import Path

from tests.support import SOME_LINES

_HERE = Path(__file__).resolve().parent.parent
_SCHEMAS = _HERE.parents[1] / "schemas" / "scratch"


def _load():
    """Load grading.py under a name that keeps its `from grading.…` imports on the package."""
    if str(_HERE) not in sys.path:
        sys.path.insert(0, str(_HERE))
    spec = importlib.util.spec_from_file_location("grading_entry", _HERE / "grading.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["grading_entry"] = mod
    spec.loader.exec_module(mod)
    return mod


grading = _load()

from dataclasses import replace  # noqa: E402

from changeset.git_facts import ChangeSet  # noqa: E402
from changeset.workspace import Member  # noqa: E402
from grading.config import REVIEWERS, Layout, validate_review  # noqa: E402
from grading.planner import Plan, PlanContext, PlanInputs  # noqa: E402
from handoff import schema  # noqa: E402

SOME_REQ_ID = "REQ-XX-001"
ANOTHER_REQ_ID = "REQ-YY-001"
SOME_TS = "2026-09-09T00:00:00Z"
SOME_TREE = "a" * 40
SOME_PREV_TREE = "b" * 40
A_PROD_FILE = "src/a.txt"
SOME_HUNKS = 2
A_MEMBER_FILE = "../product-api/src/a.txt"
HOST_PATHS = (
    "/Users/someone/repo/src/a.txt",
    "C:\\repo\\src\\a.txt",
    "../outside/../a.txt",
    "src/../../a.txt",
    "src/a\nb.txt",
)
THE_LAYOUT_FAULT = (
    "layout.toml: test must be a list of non-empty strings (got 'not a list')"
)
_HISTORY = {"build_retries": 0, "design_revisions": 0, "consultations": 0}
_CTX = PlanContext("first")
_PLAN = Plan("low", (), "full-diff", "r", ())
_GRAY_PLAN = Plan("gray", None, "full-diff", "r", ())
_LAYOUT = Layout(
    test_globs=("**/*_test.txt", "*_test.txt"),
    prod_roots=("src/",),
    sensitive=("**/auth/**",),
    module_rules=(),
    extra_reviewers=(),
    review={},
    conventions={},
)
_REVIEW = validate_review(
    {"docs": ["docs/*"], "config": ["*.toml"], "security_surface": [r"@\w+Mapping\("]},
    REVIEWERS,
)


def a_features(**overrides):
    return {
        "files": [
            {"path": A_PROD_FILE, "kind": "prod", "module": "src", "sensitive": False}
        ],
        "prod_lines": SOME_LINES,
        "test_lines": SOME_LINES,
        "hunks": SOME_HUNKS,
        "module_count": 1,
        "security_surface_paths": [],
        **overrides,
    }


def a_review_plan_record(basis):
    return {
        "type": "review-plan",
        "req_id": SOME_REQ_ID,
        "ts": SOME_TS,
        "author": "review-plan-engine",
        "risk": "gray",
        "scope": "full-diff",
        "basis": basis,
        "rationale": "small clean production change; planner judges the roster",
    }


class PlanBasisSecuritySurface(unittest.TestCase):
    """The basis carries the probe's result on every plan, so the planner reads the fact instead of re-deriving it."""

    def _basis(self, features, review=_REVIEW, plan=_PLAN):
        inputs = PlanInputs(features, _HISTORY, _CTX, _LAYOUT, review, SOME_TREE)
        return grading.plan_basis(inputs, plan)

    def test_declared_probe_with_no_hit_records_an_empty_list(self):
        surface = self._basis(a_features())["security_surface"]
        self.assertEqual(surface, {"declared": True, "paths": []})

    def test_probe_hits_ride_through(self):
        surface = self._basis(a_features(security_surface_paths=[A_PROD_FILE]))[
            "security_surface"
        ]
        self.assertEqual(surface, {"declared": True, "paths": [A_PROD_FILE]})

    def test_undeclared_probe_reads_declared_false(self):
        review = replace(_REVIEW, security_surface=())
        surface = self._basis(a_features(), review)["security_surface"]
        self.assertEqual(surface, {"declared": False, "paths": []})

    def test_unreadable_diff_keeps_paths_null(self):
        # A null probe result is a hit for the planner: the field never
        # collapses None into an empty list.
        surface = self._basis(a_features(security_surface_paths=None))[
            "security_surface"
        ]
        self.assertEqual(surface, {"declared": True, "paths": None})

    def test_a_gray_plan_carries_the_patterns_in_effect(self):
        basis = self._basis(a_features(), plan=_GRAY_PLAN)
        self.assertEqual(
            basis["security_surface"]["patterns"], list(_REVIEW.security_surface)
        )
        loaded = schema.load_schema(str(_SCHEMAS), "review-plan")
        record = a_review_plan_record(basis)
        self.assertEqual(schema.validate_record(record, loaded), [])
        basis["security_surface"]["patterns"] = "one string, no list"
        self.assertTrue(schema.validate_record(record, loaded))

    def test_a_gray_plan_without_a_probe_carries_no_patterns(self):
        review = replace(_REVIEW, security_surface=())
        surface = self._basis(a_features(), review, _GRAY_PLAN)["security_surface"]
        self.assertNotIn("patterns", surface)

    def test_basis_validates_against_the_shipped_schema(self):
        record = a_review_plan_record(self._basis(a_features()))
        loaded = schema.load_schema(str(_SCHEMAS), "review-plan")
        self.assertEqual(schema.validate_record(record, loaded), [])
        bad = dict(record, basis={**record["basis"], "security_surface": {"paths": []}})
        self.assertTrue(schema.validate_record(bad, loaded))

    def test_schema_rejects_a_host_path_in_the_surface(self):
        # The ledger is published: a path is repo-relative as the change set
        # names it, never a host path, and the schema pins that at append time.
        loaded = schema.load_schema(str(_SCHEMAS), "review-plan")
        for leaked in HOST_PATHS:
            with self.subTest(path=leaked):
                basis = self._basis(a_features(security_surface_paths=[leaked]))
                self.assertTrue(
                    schema.validate_record(a_review_plan_record(basis), loaded)
                )
        for spelled in (A_PROD_FILE, A_MEMBER_FILE):
            with self.subTest(path=spelled):
                basis = self._basis(a_features(security_surface_paths=[spelled]))
                self.assertEqual(
                    schema.validate_record(a_review_plan_record(basis), loaded), []
                )


def a_member(key="api", path="../product-api"):
    return Member(key=key, path=path, stack="generic", contracts=(), depends_on=())


def a_member_set(path, head=SOME_TREE):
    return ChangeSet(SOME_TREE, head, None, "worktree", None, (), member_path=path)


class PlanBasisMembers(unittest.TestCase):
    """The member map a workspace plan carries, and its absence for a single repository."""

    def test_no_declared_members_carry_no_map_and_no_key(self):
        self.assertIsNone(grading.members_basis((), [a_member_set(None)], None))
        inputs = PlanInputs(a_features(), _HISTORY, _CTX, _LAYOUT, _REVIEW, SOME_TREE)
        self.assertNotIn("members", grading.plan_basis(inputs, _PLAN))

    def test_a_present_member_records_its_snapshot_and_the_governing_plans(self):
        previous = {"api": {"tree_sha": SOME_PREV_TREE}}

        basis = grading.members_basis(
            (a_member(),),
            [a_member_set(None), a_member_set("../product-api")],
            previous,
        )

        self.assertEqual(
            basis,
            {
                "api": {
                    "path": "../product-api",
                    "present": True,
                    "tree_sha": SOME_TREE,
                    "prev_tree_sha": SOME_PREV_TREE,
                }
            },
        )

    def test_an_absent_member_is_recorded_as_absent_not_unchanged(self):
        basis = grading.members_basis((a_member(),), [a_member_set(None)], None)

        self.assertEqual(
            basis["api"],
            {
                "path": "../product-api",
                "present": False,
                "tree_sha": None,
                "prev_tree_sha": None,
            },
        )

    def test_the_schema_accepts_the_map_and_rejects_a_symbolic_member_tree(self):
        loaded = schema.load_schema(str(_SCHEMAS), "review-plan")
        good = grading.members_basis((a_member(),), [a_member_set(None)], None)
        inputs = PlanInputs(
            a_features(), _HISTORY, _CTX, _LAYOUT, _REVIEW, SOME_TREE, members=good
        )
        basis = grading.plan_basis(inputs, _PLAN)
        self.assertEqual(
            schema.validate_record(a_review_plan_record(basis), loaded), []
        )

        basis["members"]["api"]["tree_sha"] = "HEAD"
        self.assertTrue(schema.validate_record(a_review_plan_record(basis), loaded))


class ConventionsMapOfANamedRequirement(unittest.TestCase):
    def test_the_feature_option_reaches_the_command(self):
        with (
            unittest.mock.patch.object(grading, "enter_project"),
            unittest.mock.patch.object(
                grading, "cmd_conventions_map", return_value=0
            ) as command,
        ):
            grading.main(["conventions-map", "--feature", ANOTHER_REQ_ID])

        self.assertEqual(command.call_args.args[0].feature, ANOTHER_REQ_ID)


class BrokenLayoutFailsLoud(unittest.TestCase):
    """An install whose layout does not parse as the engine needs, beside a copy of the entry."""

    def setUp(self):
        self.tree = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tree)
        scripts = self.tree / "scripts"
        shutil.copytree(
            _HERE,
            scripts / "agent-team",
            ignore=shutil.ignore_patterns("tests", "__pycache__", "layout*.toml"),
        )
        (scripts / "layout.toml").write_text('test = "not a list"\n', encoding="utf-8")
        self.entry = scripts / "agent-team" / "grading.py"

    def _run(self, command):
        # A committed head with no base is an argument fault on its own; the
        # install fault must win over it.
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.entry),
                command,
                "--feature",
                SOME_REQ_ID,
                "--head",
                "HEAD",
            ],
            cwd=self.tree,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_extract_reports_one_line_and_appends_nothing(self):
        done = self._run("extract")

        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stderr.splitlines(), [f"extract: {THE_LAYOUT_FAULT}"])
        self.assertFalse((self.tree / ".scratch" / "handoff.jsonl").exists())

    def test_review_plan_reports_one_line_and_appends_nothing(self):
        done = self._run("review-plan")

        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stderr.splitlines(), [f"review-plan: {THE_LAYOUT_FAULT}"])
        self.assertFalse((self.tree / ".scratch" / "handoff.jsonl").exists())


A_FILE_NAME_GIT_QUOTES = 'we"ird.txt'
A_FILE_NAME_WITH_A_TAB = "a\tb.txt"


class ContractsSyncMessage(unittest.TestCase):
    def setUp(self):
        self.docs = Path(tempfile.mkdtemp()) / "docs"
        self.addCleanup(shutil.rmtree, self.docs.parent)
        self.docs.mkdir()
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.docs.parent)
        (self.docs / "prd.md").write_text(SOME_REQ_ID, encoding="utf-8")

    def message(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = grading.cmd_contracts_sync(Namespace(feature=SOME_REQ_ID))
        self.assertEqual(code, 0)
        return stdout.getvalue()

    def test_an_absent_design_doc_is_reported_as_vacuous_not_as_recorded(self):
        self.assertEqual(self.message(), "contracts-sync: vacuous: design doc absent\n")

    def test_both_docs_naming_the_slice_print_the_success_line(self):
        (self.docs / "system-design.md").write_text(SOME_REQ_ID, encoding="utf-8")

        self.assertIn("recorded in the PRD and design doc", self.message())


def install_in_a_repository(test, repo, tree):
    """Install the engines and a layout in the tree and commit the repository that holds it."""
    test.addCleanup(shutil.rmtree, repo)
    scripts = tree / "scripts"
    shutil.copytree(
        _HERE,
        scripts / "agent-team",
        ignore=shutil.ignore_patterns("tests", "__pycache__", "layout*.toml"),
    )
    shutil.copytree(_SCHEMAS, tree / "schemas" / "scratch")
    (scripts / "layout.toml").write_text(
        'test = ["*_test.txt"]\nprod_roots = ["src/"]\nsensitive = []\n',
        encoding="utf-8",
    )
    (tree / ".gitignore").write_text(".scratch/\n", encoding="utf-8")
    for argv in (
        ("init", "-q"),
        ("add", "-A"),
        ("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base"),
    ):
        subprocess.run(
            ["git", "-C", str(repo), *argv], check=True, capture_output=True, text=True
        )
    (tree / "src").mkdir()


def extract_since_head(tree):
    """Run the installed extract over the working tree and return the finished process."""
    return run_installed(tree, "extract")


def run_installed(tree, command):
    """Run one installed grading command over the working tree and return the finished process."""
    return subprocess.run(
        [
            sys.executable,
            "-B",
            str(tree / "scripts" / "agent-team" / "grading.py"),
            command,
            "--feature",
            SOME_REQ_ID,
            "--base",
            "HEAD",
        ],
        cwd=tree,
        capture_output=True,
        text=True,
        check=False,
    )


def the_one_record(tree):
    ledger = tree / ".scratch" / "handoff.jsonl"
    (record,) = [json.loads(line) for line in ledger.read_text().splitlines()]
    return record


class ExtractOverAFileNameGitQuotes(unittest.TestCase):
    """An installed project at the top of its repository."""

    def setUp(self):
        self.tree = Path(tempfile.mkdtemp())
        install_in_a_repository(self, self.tree, self.tree)

    def test_a_file_name_git_quotes_in_the_diff_header_is_read_whole(self):
        (self.tree / "src" / A_FILE_NAME_GIT_QUOTES).write_text("x\n", encoding="utf-8")

        done = extract_since_head(self.tree)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            [row["path"] for row in the_one_record(self.tree)["features"]["files"]],
            [f"src/{A_FILE_NAME_GIT_QUOTES}"],
        )

    def test_a_file_name_with_a_tab_yields_the_null_row_named_in_one_line(self):
        # The listing spells such a name quoted to keep its columns, so it
        # equals no path the diff shows: the change reads as not shown whole.
        (self.tree / "src" / A_FILE_NAME_WITH_A_TAB).write_text("x\n", encoding="utf-8")

        done = extract_since_head(self.tree)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stderr, "")
        self.assertIn("diff features are null (-> scrutinize)", done.stdout)
        self.assertIsNone(the_one_record(self.tree)["features"]["files"])


class ExtractInAProjectBelowTheRepositoryTop(unittest.TestCase):
    """An installed project in the folder proj of a repository, with a new file in it and one beside it."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.tree = self.repo / "proj"
        install_in_a_repository(self, self.repo, self.tree)
        (self.tree / "src" / "app.txt").write_text("x\n", encoding="utf-8")
        (self.repo / "src").mkdir()
        (self.repo / "src" / "beside.txt").write_text("x\n", encoding="utf-8")

    def test_the_features_name_the_projects_file_from_the_project_folder(self):
        done = extract_since_head(self.tree)

        self.assertEqual(done.returncode, 0, done.stderr)
        rows = the_one_record(self.tree)["features"]["files"]
        self.assertEqual(
            [(row["path"], row["kind"]) for row in rows], [("src/app.txt", "prod")]
        )

    def test_extract_says_how_many_paths_outside_the_project_folder_it_left_out(self):
        done = extract_since_head(self.tree)

        self.assertEqual(
            done.stderr,
            "extract: 1 changed path outside the project folder proj/ is "
            "not in this change set (outside-project)\n",
        )

    def test_the_review_plan_is_the_full_battery_and_names_the_change_left_out(self):
        done = run_installed(self.tree, "review-plan")

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("1 changed path outside the project folder", done.stderr)
        record = the_one_record(self.tree)
        self.assertEqual((record["risk"], record["scope"]), ("high", "full-diff"))
        self.assertEqual(record["basis"]["triggers"], ["outside-project"])


A_DEFINED_TEST = "shouldSumTheLinePrices"
AN_UNDEFINED_TEST = "shouldRefuseAnOversizedCart"
A_CRITERION = "The total is the sum of the line prices."
A_GROUPED_PRD = f"""### Cart totals

A cart shows its total `[{SOME_REQ_ID}]`.

**Edge cases:**
1. An empty cart shows a total of zero.
"""
A_REASON = "the import path ships in the next slice"


class CoverageTraceGate(unittest.TestCase):
    """A build-pass appended in an installed project: the ledger writer asks the grading engine to check the trace."""

    def setUp(self):
        self.tree = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tree)
        scripts = self.tree / "scripts"
        shutil.copytree(
            _HERE,
            scripts / "agent-team",
            ignore=shutil.ignore_patterns("tests", "__pycache__", "layout*.toml"),
        )
        shutil.copytree(_SCHEMAS, self.tree / "schemas" / "scratch")
        (scripts / "layout.toml").write_text(
            'test = ["*_test.txt"]\nprod_roots = ["src/"]\nsensitive = []\n'
            'test_name_pattern = "^should[A-Z]\\\\w+$"\n',
            encoding="utf-8",
        )
        (self.tree / "docs").mkdir()
        (self.tree / "docs" / "prd.md").write_text(A_GROUPED_PRD, encoding="utf-8")
        (self.tree / "cart_test.txt").write_text(
            f"{A_DEFINED_TEST}()\n", encoding="utf-8"
        )
        self._run(
            "handoff.py",
            ["append", "prd-entry"],
            {
                "type": "prd-entry",
                "req_id": SOME_REQ_ID,
                "author": "product-requirements-expert",
                "title": "Cart total",
                "summary": "A cart shows its total.",
                "acceptance_criteria": [A_CRITERION],
                "file_targets": ["src/a.txt"],
            },
        )

    def _run(self, script, argv, record=None):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.tree / "scripts" / "agent-team" / script),
                *argv,
            ],
            cwd=self.tree,
            input="" if record is None else json.dumps(record),
            capture_output=True,
            text=True,
            check=False,
        )

    def _append_build_pass(self, coverage):
        record = {
            "type": "build-pass",
            "req_id": SOME_REQ_ID,
            "author": "feature-implementer",
            "gate_checks_run": ["build"],
            "coverage": coverage,
        }
        return self._run("handoff.py", ["append", "build-pass"], record)

    def _ledger_types(self):
        ledger = self.tree / ".scratch" / "handoff.jsonl"
        return [json.loads(line)["type"] for line in ledger.read_text().splitlines()]

    def test_a_complete_trace_lands_and_the_map_shows_it(self):
        done = self._append_build_pass(
            [
                {"criterion": 1, "tests": [A_DEFINED_TEST]},
                {"edge_case": 1, "reason": A_REASON},
            ]
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("build-pass", self._ledger_types())
        rendered = self._run("grading.py", ["coverage-map", "--feature", SOME_REQ_ID])
        self.assertIn(f"✔ {A_DEFINED_TEST}  (cart_test.txt)", rendered.stdout)
        self.assertIn(f"outside the slice: {A_REASON}", rendered.stdout)
        self.assertNotIn("owed", rendered.stdout)

    def test_a_trace_naming_an_undefined_test_keeps_the_build_pass_off_the_ledger(
        self,
    ):
        done = self._append_build_pass(
            [
                {"criterion": 1, "tests": [AN_UNDEFINED_TEST]},
                {"edge_case": 1, "reason": A_REASON},
            ]
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn(
            f"test {AN_UNDEFINED_TEST} (criterion 1) is not defined in the test tree",
            done.stderr,
        )
        self.assertEqual(self._ledger_types(), ["prd-entry"])

    def test_a_build_pass_on_another_ledger_path_is_checked_against_that_ledger(self):
        elsewhere = self.tree / "elsewhere.jsonl"
        shutil.copy(self.tree / ".scratch" / "handoff.jsonl", elsewhere)
        untraced = {
            "type": "build-pass",
            "req_id": SOME_REQ_ID,
            "author": "feature-implementer",
            "gate_checks_run": ["build"],
        }

        done = self._run(
            "handoff.py", ["append", "build-pass", "--file", str(elsewhere)], untraced
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("carries no coverage trace", done.stderr)
        self.assertEqual(len(elsewhere.read_text().splitlines()), 1)

    def test_a_test_git_ignores_does_not_define_a_traced_name(self):
        subprocess.run(["git", "init", "-q", str(self.tree)], check=True, text=True)
        (self.tree / ".gitignore").write_text("old-runs/\n", encoding="utf-8")
        (self.tree / "old-runs").mkdir()
        (self.tree / "old-runs" / "stale_test.txt").write_text(
            f"{AN_UNDEFINED_TEST}()\n", encoding="utf-8"
        )

        done = self._append_build_pass(
            [
                {"criterion": 1, "tests": [AN_UNDEFINED_TEST]},
                {"edge_case": 1, "reason": A_REASON},
            ]
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("is not defined in the test tree", done.stderr)

    def test_a_check_fed_something_other_than_a_record_reports_and_fails(self):
        done = self._run("grading.py", ["coverage-check", "--feature", SOME_REQ_ID])

        self.assertEqual(done.returncode, 1)
        self.assertIn("coverage-check: stdin is not a JSON object", done.stderr)


if __name__ == "__main__":
    unittest.main()
