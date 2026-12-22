"""The review's input end to end: the slice baseline, the change set, and the plan, through the three entries.

Each case runs the shipped entries beside a copy of the runtime, inside a real
repository whose base commit holds the runtime, one production file, and one doc.
A case belongs here when it shows the entries agree on one input; the rule behind
an outcome has its cases in the suite of the package that owns it.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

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
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def an_intake(req_id=A_SLICE):
    return {
        "type": "intake-decision",
        "req_id": req_id,
        "author": "human",
        "request": "add the thing",
        "decisions": [],
    }


class ReviewCase(unittest.TestCase):
    """A project repository on its default branch with the runtime committed at the base."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.repo)
        shutil.copytree(
            _SCRIPTS,
            self.repo / "scripts" / "agent-team",
            ignore=shutil.ignore_patterns("tests", "__pycache__", "layout*.toml"),
        )
        shutil.copytree(_SCHEMAS, self.repo / "schemas")
        self.write("scripts/layout.toml", LAYOUT)
        self.write(".gitignore", ".scratch/\n")
        self.write(A_PROD_FILE, "one\ntwo\n")
        self.write(A_DOC, "# x\n")
        self.git("init", "-q", "-b", "main")
        self.base = self.commit("base")

    def write(self, path, text):
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def git(self, *args):
        done = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
            env=_GIT_ENV,
        )
        return done.stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run_entry(self, entry, *argv, stdin="", env=None, cwd=None):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(self.repo / "scripts" / "agent-team" / entry),
                *argv,
            ],
            cwd=self.repo if cwd is None else self.repo / cwd,
            input=stdin,
            capture_output=True,
            text=True,
            check=False,
            env={**_GIT_ENV, **(env or {})},
        )

    def append(self, record):
        done = self.run_entry(
            "handoff.py", "append", record["type"], stdin=json.dumps(record)
        )
        self.assertEqual(done.returncode, 0, done.stderr)

    def records(self, record_type):
        lines = (self.repo / LEDGER).read_bytes().split(b"\n")
        parsed = []
        for line in lines:
            try:
                parsed.append(json.loads(line))
            except ValueError:
                continue
        return [r for r in parsed if r.get("type") == record_type]

    def begin_slice(self, req_id=A_SLICE):
        """Record the intake and the first routing decision, as root does when a slice begins."""
        self.append(an_intake(req_id))
        done = self.run_entry("handoff.py", "route", "--record", "--req-id", req_id)
        self.assertEqual(done.returncode, 0, done.stderr)

    def plan(self, req_id=A_SLICE):
        done = self.run_entry("grading.py", "review-plan", "--feature", req_id)
        self.assertEqual(done.returncode, 0, done.stderr)
        return self.records("review-plan")[-1]

    def changed_names(self, *argv):
        done = self.run_entry("changeset.py", "--name-only", *argv)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.split()


class ReviewInput(ReviewCase):
    """One requirement under way: what its plan was sized on is what its reviewers read."""

    def test_work_committed_mid_slice_stays_in_the_plan_and_the_change_set(self):
        self.begin_slice()
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("wip")
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual(
            [f["path"] for f in plan["basis"]["files"]], [A_DOC, A_PROD_FILE]
        )
        self.assertEqual((plan["risk"], plan["basis"]["triggers"]), ("gray", []))
        self.assertEqual(self.changed_names(), [A_DOC, A_PROD_FILE])
        self.assertEqual(self.changed_names("--feature", A_SLICE), [A_DOC, A_PROD_FILE])

    def test_a_fix_round_reads_only_what_changed_since_the_reviewed_tree(self):
        self.begin_slice()
        self.write(A_DOC, "# x fixed\n")
        reviewed = self.plan()["basis"]["tree_sha"]
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        self.assertEqual(self.changed_names("--base-tree", reviewed), [A_PROD_FILE])

    def test_a_slice_without_a_recorded_start_takes_the_full_roster(self):
        self.append(an_intake())
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["no-slice-start"])

    def test_a_projects_own_workflow_and_schema_take_the_config_reviewers(self):
        self.begin_slice()
        self.write(".github/workflows/ci.yml", "on: push\n")
        self.write("schemas/api.json", "{}\n")

        plan = self.plan()

        self.assertEqual(
            (plan["risk"], plan["roster"]),
            ("low", ["code-quality-reviewer", "security-reviewer"]),
        )

    def test_a_ledger_that_cannot_be_decoded_takes_the_full_roster(self):
        self.begin_slice()
        with (self.repo / LEDGER).open("ab") as ledger:
            ledger.write(b'{"type": "build-failure", "note": "\xff"}\n')
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        plan = self.plan()

        self.assertEqual(plan["risk"], "high")
        self.assertIn("null-history", plan["basis"]["triggers"])


class NamedSlice(ReviewCase):
    """Two requirements in one ledger: the first committed its work, the second edits the working tree."""

    def setUp(self):
        super().setUp()
        self.begin_slice(A_SLICE)
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("the first requirement's work")
        self.begin_slice(ANOTHER_SLICE)
        self.write(ANOTHER_PROD_FILE, "one\n")

    def test_the_named_requirement_reads_the_set_its_plan_was_sized_on(self):
        planned = [f["path"] for f in self.plan(A_SLICE)["basis"]["files"]]

        self.assertEqual(planned, [A_PROD_FILE, ANOTHER_PROD_FILE])
        self.assertEqual(self.changed_names("--feature", A_SLICE), planned)

    def test_an_unnamed_requirement_among_two_ends_the_command_as_a_failure(self):
        done = self.run_entry("changeset.py", "--name-only")

        self.assertEqual((done.returncode, done.stdout), (1, ""))

    def test_a_run_from_a_subdirectory_reads_the_same_set(self):
        done = self.run_entry(
            "changeset.py", "--name-only", "--feature", A_SLICE, cwd="src"
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [A_PROD_FILE, ANOTHER_PROD_FILE])


if __name__ == "__main__":
    unittest.main()
