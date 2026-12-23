"""The review's input end to end: the slice baseline, the change set, and the plan, through the three entries.

Each case runs the shipped entries beside a copy of the runtime, inside a real
repository whose base commit holds the runtime, one production file, and one doc.
A case belongs here when it shows the entries agree on one input; the rule behind
an outcome has its cases in the suite of the package that owns it.
"""

import contextlib
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from tests.built_repository import Repo
from tests.folders import a_folder

_SCRIPTS = Path(__file__).resolve().parent.parent
_SCHEMAS = _SCRIPTS.parents[1] / "schemas"

A_SLICE = "REQ-AA-001"
ANOTHER_SLICE = "REQ-BB-001"
FLOOR = [
    "code-quality-reviewer",
    "test-reviewer",
    "security-reviewer",
    "doc-reviewer",
]
A_PROD_FILE = "src/a.txt"
ANOTHER_PROD_FILE = "src/b.txt"
A_DOC = "docs/x.md"
LAYOUT = """\
test = ["**/*_test.txt"]
prod_roots = ["src/"]
sensitive = ["**/auth/**"]
exclude_globs = []

[review]
docs = ["docs/**", "*.md"]
"""
LEDGER = Path(".scratch") / "handoff.jsonl"
# The hooks and identity of the developer's own git configuration stay out of the fixture.
_GIT_ENV = {
    **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_SYSTEM": os.devnull,
}


def an_intake(req_id=A_SLICE):
    return {
        "type": "intake-decision",
        "req_id": req_id,
        "author": "human",
        "request": "add the thing",
        "decisions": [],
    }


class ReviewedProject:
    """A project repository, and the steps of one review on it, each through a shipped entry.

    A step the entry refuses raises; `run_entry` returns the answer as it came.
    """

    def __init__(self, repo: Repo) -> None:
        self.repo = repo

    def run_entry(self, entry, *argv, stdin="", cwd="."):
        script = self.repo.path / "scripts" / "agent-team" / entry
        return subprocess.run(
            [sys.executable, "-B", str(script), *argv],
            cwd=self.repo.path / cwd,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            env=_GIT_ENV,
        )

    def append(self, record):
        self._output("handoff.py", "append", record["type"], stdin=json.dumps(record))

    def begin_slice(self, req_id=A_SLICE):
        """Record the intake and the first routing decision, as root does when a slice begins."""
        self.append(an_intake(req_id))
        self._output("handoff.py", "route", "--record", "--req-id", req_id)

    def plan(self, req_id=A_SLICE):
        """Record the review plan and return it."""
        self._output("grading.py", "review-plan", "--feature", req_id)
        return self._records("review-plan")[-1]

    def changed_names(self, *argv):
        return self._output("changeset.py", "--name-only", *argv).split()

    def _records(self, record_type):
        """Return the ledger's records of one type, past any line that cannot be decoded."""
        records = []
        for line in (self.repo.path / LEDGER).read_bytes().splitlines():
            with contextlib.suppress(ValueError):
                records.append(json.loads(line))
        return [r for r in records if r.get("type") == record_type]

    def _output(self, entry, *argv, stdin=""):
        done = self.run_entry(entry, *argv, stdin=stdin)
        if done.returncode != 0:
            raise AssertionError(f"{entry} refused {argv}: {done.stderr}")
        return done.stdout


def a_reviewed_project(test: unittest.TestCase) -> ReviewedProject:
    """Return a project on its default branch with the runtime committed at the base."""
    repo = Repo(a_folder(test) / "project", env=_GIT_ENV).init()
    shutil.copytree(
        _SCRIPTS,
        repo.path / "scripts" / "agent-team",
        ignore=shutil.ignore_patterns("tests", "__pycache__", "layout*.toml"),
    )
    shutil.copytree(_SCHEMAS, repo.path / "schemas")
    repo.write("scripts/layout.toml", LAYOUT)
    repo.write(".gitignore", ".scratch/\n")
    repo.write(A_PROD_FILE, "one\ntwo\n")
    repo.write(A_DOC, "# x\n")
    repo.commit("base")
    return ReviewedProject(repo)


class ReviewInput(unittest.TestCase):
    """One requirement under way: what its plan was sized on is what its reviewers read."""

    def setUp(self):
        self.project = a_reviewed_project(self)

    def test_work_committed_mid_slice_stays_in_the_plan_and_the_change_set(self):
        self.project.begin_slice()
        self.project.repo.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.project.repo.commit("wip")
        self.project.repo.write(A_DOC, "# x fixed\n")

        plan = self.project.plan()

        self.assertEqual(
            [f["path"] for f in plan["basis"]["files"]], [A_DOC, A_PROD_FILE]
        )
        self.assertEqual((plan["risk"], plan["basis"]["triggers"]), ("gray", []))
        self.assertEqual(self.project.changed_names(), [A_DOC, A_PROD_FILE])
        self.assertEqual(
            self.project.changed_names("--feature", A_SLICE), [A_DOC, A_PROD_FILE]
        )

    def test_a_fix_round_reads_only_what_changed_since_the_reviewed_tree(self):
        self.project.begin_slice()
        self.project.repo.write(A_DOC, "# x fixed\n")
        reviewed = self.project.plan()["basis"]["tree_sha"]
        self.project.repo.write(A_PROD_FILE, "one\ntwo\nthree\n")

        self.assertEqual(
            self.project.changed_names("--base-tree", reviewed), [A_PROD_FILE]
        )

    def test_a_slice_without_a_recorded_start_takes_the_full_roster(self):
        self.project.append(an_intake())
        self.project.repo.write(A_DOC, "# x fixed\n")

        plan = self.project.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["no-slice-start"])

    def test_a_projects_own_workflow_and_schema_take_the_config_reviewers(self):
        self.project.begin_slice()
        self.project.repo.write(".github/workflows/ci.yml", "on: push\n")
        self.project.repo.write("schemas/api.json", "{}\n")

        plan = self.project.plan()

        self.assertEqual(
            (plan["risk"], plan["roster"]),
            ("low", ["code-quality-reviewer", "security-reviewer"]),
        )

    def test_a_ledger_that_cannot_be_decoded_takes_the_full_roster(self):
        self.project.begin_slice()
        with (self.project.repo.path / LEDGER).open("ab") as ledger:
            ledger.write(b'{"type": "build-failure", "note": "\xff"}\n')
        self.project.repo.write(A_PROD_FILE, "one\ntwo\nthree\n")

        plan = self.project.plan()

        self.assertEqual(plan["risk"], "high")
        self.assertIn("null-history", plan["basis"]["triggers"])


class NamedSlice(unittest.TestCase):
    """Two requirements in one ledger: the first committed its work, the second edits the working tree."""

    def setUp(self):
        self.project = a_reviewed_project(self)
        self.project.begin_slice(A_SLICE)
        self.project.repo.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.project.repo.commit("the first requirement's work")
        self.project.begin_slice(ANOTHER_SLICE)
        self.project.repo.write(ANOTHER_PROD_FILE, "one\n")

    def test_the_named_requirement_reads_the_set_its_plan_was_sized_on(self):
        planned = [f["path"] for f in self.project.plan(A_SLICE)["basis"]["files"]]

        self.assertEqual(planned, [A_PROD_FILE, ANOTHER_PROD_FILE])
        self.assertEqual(self.project.changed_names("--feature", A_SLICE), planned)

    def test_an_unnamed_requirement_among_two_ends_the_command_as_a_failure(self):
        done = self.project.run_entry("changeset.py", "--name-only")

        self.assertEqual((done.returncode, done.stdout), (1, ""))

    def test_a_run_from_a_subdirectory_reads_the_same_set(self):
        done = self.project.run_entry(
            "changeset.py", "--name-only", "--feature", A_SLICE, cwd="src"
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [A_PROD_FILE, ANOTHER_PROD_FILE])


if __name__ == "__main__":
    unittest.main()
