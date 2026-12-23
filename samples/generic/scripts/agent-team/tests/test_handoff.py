#!/usr/bin/env python3
"""The handoff command line: wiring, exit codes, output channels, and the rules the root still holds."""

import concurrent.futures
import contextlib
import io
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import accounting
from handoff import validate_record
from handoff.autofix import AUTOFIX_LINE_CAP
from handoff.gates import MAX_ACCEPTANCE_CRITERIA
from handoff.records import SHIPPED_AGENTS
from handoff.routing import SILENT_REPEATS

from tests.folders import a_folder, work_in
from tests.support import (
    _HERE,
    _REPO_SCHEMAS,
    A_DESIGN_DOC,
    A_SLICE,
    FLOOR,
    GOLDEN_RECORDS,
    SOME_REQ_ID,
    SOME_TS,
    Ledger,
    a_ledger,
    a_record,
    a_routed_ledger,
    a_slice_record,
    entry,
)

ANOTHER_SLICE = "REQ-B-001"
AN_UNKNOWN_SLICE = "REQ-NOPE-999"
NO_MATCH_EXIT = entry.NO_MATCH_EXIT
USAGE_EXIT = 2
RETRY_MAX = 3
A_LINE_NO_LOG_HAS = 5
A_NON_STRING = 7
IMPLEMENTER = "feature-implementer"
DOC_REVIEWER = "doc-reviewer"
A_PRD = "docs/prd.md"


class AppendCanonicalForm(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_the_receipt_names_the_appended_line(self):
        _, out, _ = self.ledger.append(a_record())
        self.assertEqual(out, "appended test-rec at line 1\n")
        _, out, _ = self.ledger.append(a_record())
        self.assertEqual(out, "appended test-rec at line 2\n")

    def test_a_supplied_timestamp_is_overwritten(self):
        code, _, err = self.ledger.append(a_record(ts="2020-01-01T00:00:00Z"))
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(self.ledger.log_lines()[0])["ts"], SOME_TS)

    def test_a_supplied_bad_timestamp_is_overwritten_before_validation(self):
        code, _, err = self.ledger.append(a_record(ts="yesterday"))
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(self.ledger.log_lines()[0])["ts"], SOME_TS)

    def test_a_missing_timestamp_is_filled(self):
        record = a_record()
        del record["ts"]
        code, _, err = self.ledger.append(record)
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(self.ledger.log_lines()[0])["ts"], SOME_TS)

    def test_append_onto_truncated_tail_warns_and_lands_glued(self):
        # No pre-write repair: a reader cannot tell crash damage from a
        # concurrent write still landing, so the append lands on the damaged
        # line and validate blocks the log until it is repaired.
        self.ledger.log.write_text(json.dumps(a_record()))
        code, out, err = self.ledger.append(a_record(note="second"))
        self.assertEqual(code, 0)
        self.assertIn("truncated", err)
        self.assertIn("at line 1", out)
        self.assertEqual(len(self.ledger.log_lines()), 1)
        code, _, err = self.ledger.run_on_log("validate")
        self.assertEqual(code, 1)


class ReviewFeedbackAnchor(unittest.TestCase):
    """The review-anchor gate reaches append: the refusal names the fix and lands nothing."""

    def setUp(self):
        self.ledger = a_ledger(self)

    def _feedback(self):
        return {
            "type": "review-feedback",
            "req_id": SOME_REQ_ID,
            "author": "test-reviewer",
            "verdict": "approved",
            "findings": [],
        }

    def _build_pass(self):
        return a_record("build-pass", author=IMPLEMENTER, gate_checks_run=["build"])

    def _start(self):
        return a_record("dispatch-start", author="test-reviewer", responding_to=[1])

    def test_a_re_review_without_its_dispatch_start_is_refused(self):
        self.ledger.write_log(self._build_pass(), self._start(), self._build_pass())
        code, _, err = self.ledger.append(self._feedback(), schemas=_REPO_SCHEMAS)
        self.assertEqual(code, 1)
        self.assertIn("no dispatch-start since the build-pass at line 3", err)
        self.assertEqual(len(self.ledger.log_lines()), 3)


class DesignSyncGate(unittest.TestCase):
    """The design-sync gate reaches append: a malformed line in the log is skipped on the way."""

    def setUp(self):
        self.ledger = a_ledger(self)

    def _build_pass(self):
        return {
            "type": "build-pass",
            "req_id": SOME_REQ_ID,
            "author": IMPLEMENTER,
            "gate_checks_run": ["build"],
        }

    def _prd_response(self):
        return a_record(
            "consultation-response",
            author="product-requirements-expert",
            in_response_to=1,
            answer="answered",
            memory_updates=[{"path": A_PRD, "summary": "an edge case added"}],
        )

    def test_a_prd_change_with_no_design_answer_is_refused(self):
        self.ledger.write_log(self._prd_response())
        with self.ledger.log.open("a", encoding="utf-8") as handle:
            handle.write("not json\n")
        code, _, err = self.ledger.append(self._build_pass(), schemas=_REPO_SCHEMAS)
        self.assertEqual(code, 1)
        self.assertIn(f"consultation-response at line 1, which changed {A_PRD}", err)
        self.assertEqual(len(self.ledger.log_lines()), 2)


class PrdEntryContract(unittest.TestCase):
    """What the shipped prd-entry schema and the append gate ask of a requirement's contract."""

    def setUp(self):
        self.ledger = a_ledger(self)

    def _prd_entry(self, criteria=1, **fields):
        return a_record(
            "prd-entry",
            author="product-requirements-expert",
            title="t",
            summary="s",
            acceptance_criteria=[f"criterion {n}" for n in range(1, criteria + 1)],
            file_targets=["src/a.txt"],
            **fields,
        )

    def test_a_prd_entry_naming_no_test_lands(self):
        code, _, err = self.ledger.append(self._prd_entry(), schemas=_REPO_SCHEMAS)

        self.assertEqual(code, 0, err)

    def test_a_prd_entry_over_the_criteria_maximum_is_refused_at_append(self):
        over = MAX_ACCEPTANCE_CRITERIA + 1

        code, _, err = self.ledger.append(self._prd_entry(over), schemas=_REPO_SCHEMAS)

        self.assertEqual(code, 1)
        self.assertIn(f"carries {over} acceptance criteria", err)
        self.assertFalse(self.ledger.log.exists())

    def test_a_recorded_prd_entry_over_the_maximum_still_validates(self):
        over = MAX_ACCEPTANCE_CRITERIA + 1
        self.ledger.write_log(self._prd_entry(over, test_names=["aTest"]))

        code, _, err = self.ledger.run_cli(
            "validate", "--file", str(self.ledger.log), "--schemas", str(_REPO_SCHEMAS)
        )

        self.assertEqual(code, 0, err)


class AppendValidation(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_a_record_type_that_differs_from_the_argument_is_rejected(self):
        code, _, err = self.ledger.append(a_record(), rtype="strict-rec")
        self.assertEqual(code, 1)
        self.assertIn("does not match", err)

    def test_an_unknown_record_type_is_rejected_naming_the_known_ones(self):
        code, _, err = self.ledger.append({"type": "nope"}, rtype="nope")
        self.assertEqual(code, 1)
        self.assertIn("known types", err)
        self.assertIn("test-rec", err)

    def test_a_non_object_record_is_rejected(self):
        code, _, err = self.ledger.run_cli(
            "append",
            "test-rec",
            "--file",
            str(self.ledger.log),
            "--schemas",
            str(self.ledger.schemas),
            stdin="[1, 2]",
        )
        self.assertEqual(code, 1)
        self.assertIn("JSON object", err)


class EngineOnlyRecords(unittest.TestCase):
    """The records only an engine command writes, offered on the agent-facing append path."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_a_review_plan_authored_as_the_engine_is_refused(self):
        forged = a_slice_record(
            "review-plan", author="review-plan-engine", risk="low", roster=FLOOR[:1]
        )

        code, _, err = self.ledger.append(forged)

        self.assertEqual(code, 1)
        self.assertIn("review-plan-engine", err)
        self.assertFalse(self.ledger.log.exists())

    def test_the_planners_own_review_plan_is_accepted(self):
        plan = a_slice_record(
            "review-plan", author="review-planner", risk="low", roster=FLOOR[:1]
        )

        code, _, err = self.ledger.append(plan)

        self.assertEqual(code, 0, err)

    def test_a_grader_features_record_is_refused(self):
        forged = a_slice_record("grader-features", author="change-grader", features={})

        code, _, err = self.ledger.append(forged)

        self.assertEqual(code, 1)
        self.assertIn("grading.py extract", err)
        self.assertFalse(self.ledger.log.exists())


class AppendHardening(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_nan_on_stdin_is_rejected_before_any_write(self):
        code, _, err = self.ledger.run_cli(
            "append",
            "test-rec",
            "--file",
            str(self.ledger.log),
            "--schemas",
            str(self.ledger.schemas),
            stdin='{"type": "test-rec", "extra": NaN}',
        )
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", err)
        self.assertFalse(self.ledger.log.exists())

    def test_a_type_that_leads_out_of_the_schemas_folder_appends_nothing(self):
        outside = self.ledger.schemas.parent / "elsewhere.schema.json"
        outside.write_text(json.dumps({"type": "object"}))
        code, _, err = self.ledger.append({"type": "../elsewhere"})
        self.assertEqual(code, 1)
        self.assertIn("'../elsewhere' is not a record type name", err)
        self.assertFalse(self.ledger.log.exists())

    def test_next_retry_warns_above_schema_maximum(self):
        retry_schema = {
            "type": "object",
            "properties": {
                "retry": {"type": "integer", "minimum": 1, "maximum": RETRY_MAX}
            },
        }
        self.ledger.write_schema("build-failure", retry_schema)
        self.ledger.write_log(
            {"type": "design-block", "req_id": A_SLICE},
            *(
                {"type": "build-failure", "req_id": A_SLICE, "retry": retry}
                for retry in range(1, RETRY_MAX + 1)
            ),
        )
        code, out, err = self.ledger.run_on_log("next-retry", "--req-id", A_SLICE)
        self.assertEqual(code, 0)
        self.assertEqual(out, f"{RETRY_MAX + 1}\n")
        self.assertIn("exceeds the schema maximum", err)


class ValidateCommand(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def validate(self):
        return self.ledger.run_on_log("validate")

    def test_a_clean_log_reports_its_record_count(self):
        self.ledger.append(a_record())
        self.ledger.append({"type": "ref-rec", "facet": "skim"})
        code, out, err = self.validate()
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "2 records valid\n")

    def test_an_unknown_type_fails_naming_the_missing_schema(self):
        self.ledger.write_log({"type": "mystery"})
        code, _, err = self.validate()
        self.assertEqual(code, 1)
        self.assertIn("no schema for record type 'mystery'", err)

    def test_a_missing_log_fails(self):
        code, _, err = self.validate()
        self.assertEqual(code, 1)
        self.assertIn("no handoff log", err)


class QueryCommands(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_latest_returns_the_last_matching_record(self):
        self.ledger.write_log(
            {"type": "design-block", "req_id": A_SLICE, "verdict": "covered"},
            {"type": "design-block", "req_id": A_SLICE, "verdict": "minor"},
            {"type": "design-block", "req_id": ANOTHER_SLICE, "verdict": "new"},
        )
        code, out, err = self.ledger.run_cli(
            "latest",
            "--type",
            "design-block",
            "--req-id",
            A_SLICE,
            "--file",
            str(self.ledger.log),
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["verdict"], "minor")

    def test_the_with_line_flag_prefixes_the_line_number(self):
        self.ledger.write_log({"type": "design-block", "req_id": A_SLICE})
        code, out, _ = self.ledger.run_cli(
            "latest",
            "--type",
            "design-block",
            "--with-line",
            "--file",
            str(self.ledger.log),
        )
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("1\t"))

    def test_latest_without_a_match_exits_no_match(self):
        self.ledger.write_log({"type": "design-block", "req_id": A_SLICE})
        code, _, err = self.ledger.run_cli(
            "latest", "--type", "build-pass", "--file", str(self.ledger.log)
        )
        self.assertEqual(code, NO_MATCH_EXIT)
        self.assertIn("no build-pass record", err)

    def test_latest_refuses_a_corrupt_log(self):
        self.ledger.log.write_text("not json\n")
        code, _, err = self.ledger.run_cli(
            "latest", "--type", "design-block", "--file", str(self.ledger.log)
        )
        self.assertEqual(code, 1)
        self.assertIn("run validate", err)

    def test_next_retry_counts_after_latest_design_block(self):
        self.ledger.write_log(
            {"type": "design-block", "req_id": A_SLICE},
            {"type": "build-failure", "req_id": A_SLICE, "retry": 1},
            {"type": "build-failure", "req_id": ANOTHER_SLICE, "retry": 1},
            {"type": "build-failure", "req_id": A_SLICE, "retry": 2},
            {"type": "design-block", "req_id": A_SLICE, "supersedes_record_at": 1},
            {"type": "build-failure", "req_id": A_SLICE, "retry": 1},
        )
        code, out, err = self.ledger.run_cli(
            "next-retry", "--req-id", A_SLICE, "--file", str(self.ledger.log)
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "2\n")

    def test_next_retry_without_a_design_block_exits_no_match(self):
        self.ledger.write_log({"type": "build-failure", "req_id": A_SLICE, "retry": 1})
        code, _, err = self.ledger.run_cli(
            "next-retry", "--req-id", A_SLICE, "--file", str(self.ledger.log)
        )
        self.assertEqual(code, NO_MATCH_EXIT)
        self.assertIn("no design-block", err)


class ShowCommand(unittest.TestCase):
    def setUp(self):
        self.ledger = a_ledger(self)

    def test_show_marks_an_unparseable_line(self):
        self.ledger.log.write_text(json.dumps(a_record()) + "\nnot json\n")
        code, out, _ = self.ledger.run_cli("show", "--file", str(self.ledger.log))
        self.assertEqual(code, 0)
        self.assertIn("UNPARSEABLE", out)
        self.assertIn(f"test-rec · {SOME_REQ_ID}", out)

    def test_show_with_no_matching_record_says_so(self):
        self.ledger.write_log({"type": "design-block", "req_id": A_SLICE})
        code, out, _ = self.ledger.run_cli(
            "show", "--type", "build-pass", "--file", str(self.ledger.log)
        )
        self.assertEqual(code, 0)
        self.assertIn("no matching records", out)

    def test_show_on_a_directory_at_the_log_path_fails_cleanly(self):
        # Every other reader degrades to the clean error form on a directory
        # at the log path; show follows instead of raising IsADirectoryError.
        self.ledger.log.unlink(missing_ok=True)
        self.ledger.log.mkdir()
        code, _, err = self.ledger.run_cli("show", "--file", str(self.ledger.log))
        self.assertNotEqual(code, 0)
        self.assertIn("cannot read", err)
        self.assertNotIn("Traceback", err)

    def test_show_never_emits_a_terminal_escape(self):
        # show prints an unparseable line raw and builds a header from record
        # fields; neither may carry an escape byte to the reader's terminal.
        self.ledger.log.write_text(
            json.dumps(a_record(type="test-rec")) + "\n"
            "raw \x1b]0;title\x07\x1b[2J line\n"
        )
        code, out, _ = self.ledger.run_cli("show", "--file", str(self.ledger.log))
        self.assertEqual(code, 0)
        self.assertNotIn("\x1b", out)
        self.assertIn("UNPARSEABLE", out)


ENGINE_WRITTEN = frozenset({"grader-features"})


class GoldenCanonicalBytes(unittest.TestCase):
    """The append path writes each golden record's exact bytes."""

    def setUp(self):
        self.ledger = a_ledger(self)

    def _append(self, rtype, record):
        log = self.ledger.log.with_name(f"{rtype}.jsonl")
        paths = ("--file", str(log), "--schemas", str(_REPO_SCHEMAS))
        code, _, err = self.ledger.run_cli(
            "append", rtype, *paths, stdin=json.dumps(record)
        )
        self.assertEqual(code, 0, err)
        return log.read_bytes()

    def test_every_golden_type_resolves_to_a_schema(self):
        # A materialized sample adds stack types beside the core schemas, so
        # the golden set is a subset of the tree's schemas, never equal to it.
        covered = {rtype for rtype, _, _ in GOLDEN_RECORDS}
        on_disk = {
            p.name[: -len(".schema.json")] for p in _REPO_SCHEMAS.glob("*.schema.json")
        }
        self.assertTrue(covered <= on_disk, covered - on_disk)

    def _engine_bytes(self, rtype, record):
        """Return the line an engine command writes: the append path refuses the type."""
        schema = entry.load_schema(str(_REPO_SCHEMAS), rtype)
        stamped = {**record, "ts": SOME_TS}
        self.assertEqual(entry.validate_record(stamped, schema), [])
        line = entry.dumps_canonical(entry.canonicalize(stamped, schema, schema))
        return (line + "\n").encode("utf-8")

    def test_canonical_bytes_are_frozen(self):
        for rtype, record, expected in GOLDEN_RECORDS:
            with self.subTest(schema=rtype):
                write = self._engine_bytes if rtype in ENGINE_WRITTEN else self._append
                self.assertEqual(write(rtype, record), expected)


class AuditAutofixCommand(unittest.TestCase):
    """audit-autofix and the design-block gate reach the command line over a real repository."""

    SOME_COMMIT_DATE = "2026-01-01T00:00:00Z"

    def setUp(self):
        self.ledger = a_ledger(self)
        self.repo = self.work_in_a_fresh_project()
        (self.repo / "docs" / "adr").mkdir(parents=True)
        (self.repo / A_DESIGN_DOC).write_text("design\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "init")

    def work_in_a_fresh_project(self):
        """Return an empty project folder, the process's own until the test ends."""
        fresh = a_folder(self)
        (fresh / "scripts").mkdir()
        (fresh / "scripts" / "layout.toml").write_text("", encoding="utf-8")
        work_in(self, fresh)
        return fresh

    def git(self, *argv):
        subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", *argv],
            check=True,
            env={
                **os.environ,
                "GIT_COMMITTER_DATE": self.SOME_COMMIT_DATE,
                "GIT_AUTHOR_DATE": self.SOME_COMMIT_DATE,
            },
            capture_output=True,
            text=True,
        )

    def audit(self):
        return self.ledger.run_cli("audit-autofix", "--file", str(self.ledger.log))

    def autofix_record(self, **over):
        new_content = "new text"
        base = {
            "type": "design-doc-autofix",
            "req_id": A_SLICE,
            "ts": SOME_TS,
            "author": "root",
            "file": A_DESIGN_DOC,
            "category": "writing-standards",
            "source_finding": {
                "review_feedback_author": DOC_REVIEWER,
                "review_feedback_ts": SOME_TS,
                "tag": "autofix",
                "location": f"{A_DESIGN_DOC}:1",
                "description": "d",
                "fix": new_content,
            },
            "old_content": "old text",
            "new_content": new_content,
            "lines_changed": 1,
            "chars_changed": len(new_content),
        }
        base.update(over)
        return base

    def edit_design_doc(self):
        (self.repo / A_DESIGN_DOC).write_text("edited\n", encoding="utf-8")

    def test_a_clean_log_and_clean_tree_pass(self):
        self.ledger.write_log(self.autofix_record())
        code, out, err = self.audit()
        self.assertEqual(code, 0, err)
        self.assertEqual(
            out,
            "autofix audit clean: 1 record(s) validated, 0 dirty design-doc path(s) covered\n",
        )

    def test_a_missing_log_and_clean_tree_pass(self):
        code, _, err = self.audit()
        self.assertEqual(code, 0, err)

    def test_a_static_failure_reaches_stderr_with_its_line(self):
        self.ledger.write_log(self.autofix_record(lines_changed=AUTOFIX_LINE_CAP + 1))
        code, _, err = self.audit()
        self.assertEqual(code, 1)
        self.assertIn(
            f"line 1: lines_changed outside the 1-{AUTOFIX_LINE_CAP} autofix cap", err
        )

    def test_an_uncovered_path_reaches_stderr(self):
        self.edit_design_doc()
        self.ledger.write_log(a_slice_record("build-pass"))
        code, _, err = self.audit()
        self.assertEqual(code, 1)
        self.assertIn(f"{A_DESIGN_DOC}: uncommitted change with no covering", err)

    def test_a_dirty_log_fails_before_the_audit(self):
        self.ledger.log.write_text("not json\n", encoding="utf-8")
        code, _, err = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("log is not clean", err)

    def test_the_unborn_note_reaches_stdout(self):
        fresh = self.work_in_a_fresh_project()
        self.git("init", "-q")
        (fresh / "docs").mkdir()
        (fresh / A_DESIGN_DOC).write_text("new\n", encoding="utf-8")
        self.ledger.write_log(self.autofix_record())
        code, out, err = self.audit()
        self.assertEqual(code, 0, err)
        self.assertIn("no commit yet", out)

    def test_no_repository_fails_closed(self):
        self.work_in_a_fresh_project()
        self.ledger.write_log(self.autofix_record())
        code, _, err = self.audit()
        self.assertEqual(code, 1)
        self.assertIn("cannot read the git worktree state; the audit fails closed", err)

    def append_design_block(self, **paths):
        record = {
            "type": "design-block",
            "req_id": A_SLICE,
            "author": "system-design-expert",
            "verdict": "covered",
            "architectural_fit": "Fits.",
            "primary_paths": ["src/x.py"],
            **paths,
        }
        return self.ledger.append(record, schemas=_REPO_SCHEMAS)

    def test_a_design_block_append_refuses_an_unlisted_dirty_design_doc_path(self):
        self.edit_design_doc()
        code, _, err = self.append_design_block()
        self.assertEqual(code, 1)
        self.assertIn(A_DESIGN_DOC, err)
        self.assertFalse(self.ledger.log.exists())

    def test_a_design_block_append_accepts_the_listed_path(self):
        self.edit_design_doc()
        code, _, err = self.append_design_block(supporting_paths=[A_DESIGN_DOC])
        self.assertEqual(code, 0, err)
        self.assertEqual(len(self.ledger.log_lines()), 1)

    def test_a_design_block_append_on_a_dirty_log_is_refused(self):
        self.ledger.log.write_text("not json\n", encoding="utf-8")
        code, _, err = self.append_design_block()
        self.assertEqual(code, 1)
        self.assertIn("log is not clean — run validate", err)
        self.assertEqual(self.ledger.log.read_text(encoding="utf-8"), "not json\n")


class AccountingDegradation(unittest.TestCase):
    def test_broken_accounting_module_never_gates_the_writer(self):
        # The overlay's import guard catches any import-time error, not just a
        # missing module: SyntaxError is not an ImportError subclass.
        with tempfile.TemporaryDirectory() as td:
            scripts = Path(td)
            shutil.copy(_HERE / "handoff.py", scripts / "handoff.py")
            shutil.copy(_HERE / "project.py", scripts / "project.py")
            shutil.copy(_HERE / "gitcall.py", scripts / "gitcall.py")
            shutil.copytree(_HERE / "handoff", scripts / "handoff")
            (scripts / "accounting.py").write_text("def broken(:\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(scripts / "handoff.py"), "--help"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)


class ConcurrentAppends(unittest.TestCase):
    """Lock-free appends from parallel writers land exactly once with exact receipts."""

    # A failure here means the host filesystem does not honor O_APPEND write
    # atomicity, so parallel appends are unsafe on it; network mounts are the
    # known offender.

    WORKERS = 4
    APPENDS = 6
    A_FILE_MODE = 0o644
    # Real review-feedback runs to tens of KB, and page-crossing writes are
    # the size class where atomicity is not free.
    MULTI_PAGE_PAD = "x" * 6000

    def setUp(self):
        self.ledger = a_ledger(self)

    def test_interleaved_descriptors_yield_exact_offsets(self):
        # Each lseek(SEEK_CUR) bounds its own write, so each prefix count
        # names that writer's true line.
        fd_a = os.open(
            self.ledger.log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, self.A_FILE_MODE
        )
        fd_b = os.open(self.ledger.log, os.O_WRONLY | os.O_APPEND)
        try:
            os.write(fd_a, b'{"one":1}\n')
            os.write(fd_b, b'{"two":2}\n')
            end_a = os.lseek(fd_a, 0, os.SEEK_CUR)
            end_b = os.lseek(fd_b, 0, os.SEEK_CUR)
        finally:
            os.close(fd_a)
            os.close(fd_b)
        raw = self.ledger.log.read_bytes()
        self.assertEqual(raw[:end_a].count(b"\n"), 1)
        self.assertEqual(raw[:end_b].count(b"\n"), 2)

    def test_parallel_appends_land_exactly_with_exact_receipts(self):
        self.ledger.write_schema("stress-rec", {"type": "object", "required": ["type"]})

        def worker(w):
            pad = self.MULTI_PAGE_PAD if w % 2 else ""
            receipts = []
            for seq in range(self.APPENDS):
                record = {
                    "type": "stress-rec",
                    "worker": w,
                    "seq": seq,
                    "pad": pad,
                }
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(_HERE / "handoff.py"),
                        "append",
                        "stress-rec",
                        "--file",
                        str(self.ledger.log),
                        "--schemas",
                        str(self.ledger.schemas),
                        "--layout",
                        str(self.ledger.layout),
                    ],
                    input=json.dumps(record),
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                match = re.search(r"at line (\d+)", proc.stdout)
                self.assertIsNotNone(match, proc.stdout)
                receipts.append((w, seq, int(match.group(1))))
            return receipts

        with concurrent.futures.ThreadPoolExecutor(self.WORKERS) as pool:
            receipts = [
                r for chunk in pool.map(worker, range(self.WORKERS)) for r in chunk
            ]

        total = self.WORKERS * self.APPENDS
        lines = self.ledger.log_lines()
        self.assertEqual(len(lines), total)
        code, _, err = self.ledger.run_on_log("validate")
        self.assertEqual(code, 0, err)
        self.assertEqual(
            sorted(line_no for _, _, line_no in receipts), list(range(1, total + 1))
        )
        for w, seq, line_no in receipts:
            record = json.loads(lines[line_no - 1])
            self.assertEqual((record["worker"], record["seq"]), (w, seq))


class BuildPassPlanEngine(unittest.TestCase):
    """A build-pass append on the default ledger composes the review-plan engine, failing open."""

    def setUp(self):
        self.ledger = a_ledger(self)
        self.ledger.write_schema(
            "build-pass", {"type": "object", "required": ["type", "req_id"]}
        )
        self.ledger.write_schema(
            "prd-entry", {"type": "object", "required": ["type", "req_id"]}
        )
        # Point the CLI's default ledger into the fixture, so an append
        # without --file (the runtime shape) lands here, not in the repo.
        pin = unittest.mock.patch.object(entry, "DEFAULT_LOG", str(self.ledger.log))
        pin.start()
        self.addCleanup(pin.stop)

    def _append_default_file(self, rtype, spawn):
        with unittest.mock.patch.object(
            subprocess, "run", side_effect=spawn
        ) as spawned:
            code, out, err = self.ledger.run_cli(
                "append",
                rtype,
                "--schemas",
                str(self.ledger.schemas),
                stdin=json.dumps({"type": rtype, "req_id": A_SLICE}),
            )
        return code, out, err, spawned

    def test_build_pass_on_the_default_ledger_spawns_the_engine(self):
        ok = subprocess.CompletedProcess(
            [], 0, stdout=f"review-plan: appended low plan for {A_SLICE}\n", stderr=""
        )
        code, out, err, spawned = self._append_default_file(
            "build-pass", lambda *a, **k: ok
        )
        self.assertEqual(0, code, err)
        spawned.assert_called_once()
        argv = spawned.call_args.args[0]
        self.assertEqual(sys.executable, argv[0])
        # -E -B: PYTHON* env never shapes the child's imports; no bytecode.
        self.assertEqual(["-E", "-B"], argv[1:3])
        self.assertTrue(argv[3].endswith("grading.py"))
        self.assertEqual(["review-plan", "--feature", A_SLICE], argv[4:])
        self.assertIn("review-plan: appended low plan", out)

    def test_a_failed_engine_leaves_the_append_green_and_warns(self):
        bad = subprocess.CompletedProcess([], 1, stdout="", stderr="boom\n")
        code, out, err, _ = self._append_default_file("build-pass", lambda *a, **k: bad)
        self.assertEqual(0, code)
        self.assertIn("appended build-pass", out)
        self.assertIn("falls back to the full battery", err)

    def test_an_engine_that_cannot_start_leaves_the_append_green(self):
        def raise_oserror(*_args, **_kwargs):
            raise OSError("no interpreter")

        code, out, err, _ = self._append_default_file("build-pass", raise_oserror)
        self.assertEqual(0, code)
        self.assertIn("appended build-pass", out)
        self.assertIn("falls back to the full battery", err)

    def test_a_file_redirected_append_never_spawns(self):
        other = self.ledger.log.parent / "redirected.jsonl"
        with unittest.mock.patch.object(subprocess, "run") as spawned:
            code, _, err = self.ledger.run_cli(
                "append",
                "build-pass",
                "--file",
                str(other),
                "--schemas",
                str(self.ledger.schemas),
                stdin=json.dumps({"type": "build-pass", "req_id": A_SLICE}),
            )
        self.assertEqual(0, code, err)
        spawned.assert_not_called()
        self.assertIn("redirected ledger", err)
        self.assertIn("falls back to the full battery", err)

    def test_the_default_reached_through_a_symlinked_folder_still_spawns(self):
        # Another path to the default ledger is not a redirect: a comparison
        # of the spellings alone would silently skip the engine.
        link = a_folder(self) / "project"
        link.symlink_to(self.ledger.log.parent)
        spelled = link / self.ledger.log.name
        ok = subprocess.CompletedProcess(
            [], 0, stdout=f"review-plan: appended low plan for {A_SLICE}\n", stderr=""
        )
        with unittest.mock.patch.object(
            subprocess, "run", side_effect=lambda *a, **k: ok
        ) as spawned:
            code, _, err = self.ledger.run_cli(
                "append",
                "build-pass",
                "--file",
                str(spelled),
                "--schemas",
                str(self.ledger.schemas),
                stdin=json.dumps({"type": "build-pass", "req_id": A_SLICE}),
            )
        self.assertEqual(0, code, err)
        spawned.assert_called_once()

    def _owing_slice(self):
        self.ledger.write_log({"type": "prd-entry", "req_id": A_SLICE})

    def _check_then_plan(self, check):
        """Return a child double: the coverage check answers as given, the plan engine succeeds."""
        plan = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        return lambda argv, **_: check if "coverage-check" in argv else plan

    def test_a_build_pass_whose_trace_the_check_accepts_lands(self):
        self._owing_slice()
        accepted = subprocess.CompletedProcess([], 0, stdout="", stderr="")

        code, out, err, _ = self._append_default_file(
            "build-pass", self._check_then_plan(accepted)
        )

        self.assertEqual(0, code, err)
        self.assertIn("appended build-pass at line 2", out)

    def test_a_trace_with_gaps_refuses_the_build_pass_naming_each(self):
        self._owing_slice()
        gaps = subprocess.CompletedProcess(
            [],
            entry.TRACE_GAPS_EXIT,
            stdout="",
            stderr="coverage-check: criterion 1 has neither tests nor a reason in the trace\n"
            "coverage-check: edge case 2 has neither tests nor a reason in the trace\n",
        )

        code, _, err, _ = self._append_default_file(
            "build-pass", self._check_then_plan(gaps)
        )

        self.assertEqual(1, code)
        self.assertIn("criterion 1 has neither tests nor a reason", err)
        self.assertIn("edge case 2 has neither tests nor a reason", err)
        self.assertIn("its coverage trace is incomplete", err)
        self.assertEqual(len(self.ledger.log_lines()), 1)

    def test_a_redirected_ledger_is_gated_like_the_default(self):
        other = self.ledger.log.parent / "redirected.jsonl"
        other.write_text(json.dumps({"type": "prd-entry", "req_id": A_SLICE}) + "\n")
        gaps = subprocess.CompletedProcess(
            [], entry.TRACE_GAPS_EXIT, stdout="", stderr="coverage-check: a gap\n"
        )
        with unittest.mock.patch.object(subprocess, "run", return_value=gaps):
            code, _, err = self.ledger.run_cli(
                "append",
                "build-pass",
                "--file",
                str(other),
                "--schemas",
                str(self.ledger.schemas),
                stdin=json.dumps({"type": "build-pass", "req_id": A_SLICE}),
            )

        self.assertEqual(1, code)
        self.assertIn("its coverage trace is incomplete", err)
        self.assertEqual(len(other.read_text().splitlines()), 1)

    def test_a_check_that_cannot_start_refuses_the_build_pass(self):
        self._owing_slice()

        def raise_oserror(*_args, **_kwargs):
            raise OSError("no interpreter")

        code, _, err, _ = self._append_default_file("build-pass", raise_oserror)

        self.assertEqual(1, code)
        self.assertIn("the coverage check could not run: no interpreter", err)
        self.assertEqual(len(self.ledger.log_lines()), 1)

    def test_a_check_that_times_out_refuses_the_build_pass(self):
        self._owing_slice()

        def time_out(argv, **_kwargs):
            raise subprocess.TimeoutExpired(argv, entry.ENGINE_TIMEOUT_SECONDS)

        code, _, err, _ = self._append_default_file("build-pass", time_out)

        self.assertEqual(1, code)
        self.assertIn("the coverage check could not run", err)
        self.assertIn("timed out", err)
        self.assertEqual(len(self.ledger.log_lines()), 1)

    def test_a_check_that_crashes_is_reported_as_not_run_with_its_last_lines(self):
        self._owing_slice()
        crashed = subprocess.CompletedProcess(
            [], 1, stdout="", stderr="Traceback\ncoverage-check: layout.toml: broken\n"
        )

        code, _, err, _ = self._append_default_file(
            "build-pass", self._check_then_plan(crashed)
        )

        self.assertEqual(1, code)
        self.assertIn("the coverage check could not run", err)
        self.assertIn("layout.toml: broken", err)
        self.assertNotIn("its coverage trace is incomplete", err)
        self.assertEqual(len(self.ledger.log_lines()), 1)

    def test_an_unclean_req_id_on_an_owing_slice_is_refused_before_any_child(self):
        unclean = "--flag"
        self.ledger.write_log({"type": "prd-entry", "req_id": unclean})
        with unittest.mock.patch.object(subprocess, "run") as spawned:
            code, _, err = self.ledger.run_cli(
                "append",
                "build-pass",
                "--schemas",
                str(self.ledger.schemas),
                stdin=json.dumps({"type": "build-pass", "req_id": unclean}),
            )

        self.assertEqual(1, code)
        self.assertIn("not a clean REQ-XX-NNN token", err)
        spawned.assert_not_called()

    def test_the_check_s_output_is_sanitized_before_echo(self):
        self._owing_slice()
        colored = subprocess.CompletedProcess(
            [],
            entry.TRACE_GAPS_EXIT,
            stdout="",
            stderr="coverage-check: \x1b[31mgap\x1b[0m\n",
        )

        _, _, err, _ = self._append_default_file(
            "build-pass", self._check_then_plan(colored)
        )

        self.assertNotIn("\x1b", err)

    def test_other_record_types_never_spawn(self):
        code, _, err, spawned = self._append_default_file(
            "prd-entry", unittest.mock.MagicMock()
        )
        self.assertEqual(0, code, err)
        spawned.assert_not_called()

    def test_an_unclean_req_id_never_reaches_argv(self):
        # The permissive fixture schema admits shapes the shipped pattern
        # rejects, so the spawn's own fullmatch re-check refuses them,
        # including the trailing newline a `$` pattern tolerates.
        for req in (f"{A_SLICE}\n", "--flag", f"{A_SLICE} extra", A_NON_STRING):
            with self.subTest(req=req):
                with unittest.mock.patch.object(subprocess, "run") as spawned:
                    code, out, err = self.ledger.run_cli(
                        "append",
                        "build-pass",
                        "--schemas",
                        str(self.ledger.schemas),
                        stdin=json.dumps({"type": "build-pass", "req_id": req}),
                    )
                self.assertEqual(0, code, err)
                self.assertIn("appended build-pass", out)
                spawned.assert_not_called()
                self.assertIn("falls back to the full battery", err)

    def test_engine_output_is_sanitized_before_echo(self):
        colored = subprocess.CompletedProcess(
            [], 0, stdout="review-plan: appended \x1b[31mlow\x1b[0m plan\n", stderr=""
        )
        code, out, _, _ = self._append_default_file(
            "build-pass", lambda *a, **k: colored
        )
        self.assertEqual(0, code)
        self.assertNotIn("\x1b", out)
        escaped = subprocess.CompletedProcess(
            [], 1, stdout="", stderr="x\x1b]0;t\x07y\n"
        )
        code, _, err, _ = self._append_default_file(
            "build-pass", lambda *a, **k: escaped
        )
        self.assertEqual(0, code)
        self.assertNotIn("\x1b", err)


class ViewCommand(unittest.TestCase):
    """The view subcommand's wiring: flags, environment, layout, and the transcript overlay."""

    def setUp(self):
        self.ledger = a_ledger(self)
        # An empty projects tree keeps the cost overlay independent of the host.
        patcher = unittest.mock.patch.dict(
            os.environ,
            {"CLAUDE_PROJECTS_ROOT": str(self.ledger.log.parent / "no-projects")},
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def view(self, *extra):
        return self.ledger.run_cli(
            "view",
            "--file",
            str(self.ledger.log),
            "--layout",
            str(self.ledger.layout),
            *extra,
        )

    def a_routine_slice(self):
        # An involved-rated initial runs the base; the all-autofix fix round
        # that follows is the routine window.
        return (
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="involved"
            ),
            a_slice_record("dispatch-start", author=IMPLEMENTER, responding_to=[1]),
            a_slice_record("build-pass"),
            a_slice_record(
                "review-feedback",
                author=DOC_REVIEWER,
                verdict="changes_requested",
                findings=[
                    {
                        "tag": "autofix",
                        "location": "src/widget:1",
                        "description": "d",
                        "severity": "minor",
                        "fix": "x",
                    }
                ],
            ),
            a_slice_record("dispatch-start", author=IMPLEMENTER, responding_to=[4]),
            a_slice_record("build-pass"),
        )

    def test_a_missing_log_renders_a_message(self):
        code, out, err = self.view("--no-color")
        self.assertEqual(code, 0, err)
        self.assertIn("no handoff log", out)

    def test_the_color_flag_forces_ansi_through_a_pipe(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="t"))
        with unittest.mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            code, out, err = self.view("--color")
        self.assertEqual(code, 0, err)
        self.assertIn("\x1b[", out)

    def test_color_follows_the_tty_unless_no_color_is_set(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="T"))

        class Tty(io.StringIO):
            def isatty(self):
                return True

        argv = [
            "view",
            "--file",
            str(self.ledger.log),
            "--layout",
            str(self.ledger.layout),
        ]
        with unittest.mock.patch.dict(os.environ, {"NO_COLOR": "1"}):
            os.environ.pop("NO_COLOR")
            out = Tty()
            with contextlib.redirect_stdout(out):
                entry.main(argv)
            self.assertIn("\x1b[", out.getvalue())
            os.environ["NO_COLOR"] = "1"
            out = Tty()
            with contextlib.redirect_stdout(out):
                entry.main(argv)
            self.assertNotIn("\x1b[", out.getvalue())

    def test_color_and_no_color_are_mutually_exclusive(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="t"))
        code, _, err = self.view("--color", "--no-color")
        self.assertEqual(code, USAGE_EXIT)
        self.assertIn("not allowed with", err)

    def test_markdown_and_a_color_flag_are_mutually_exclusive(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="t"))
        for flag in ("--color", "--no-color"):
            code, _, err = self.view("--markdown", flag)
            self.assertEqual(code, USAGE_EXIT)
            self.assertIn("not allowed with", err)

    def test_the_layout_turns_grading_off(self):
        self.ledger.layout.write_text("[harness]\nauto_grade = false\n")
        self.ledger.write_log(
            a_slice_record("prd-entry", title="t"), a_slice_record("build-pass")
        )
        _, out, _ = self.view("--no-color")
        self.assertIn("grading disabled", out)

    def test_an_extra_reviewer_from_the_layout_gets_a_lane(self):
        self.ledger.layout.write_text(
            '[harness]\nextra_reviewers = ["perf-reviewer"]\n'
        )
        self.ledger.write_log(
            a_slice_record(
                "review-feedback",
                author="code-quality-reviewer",
                verdict="approved",
                findings=[],
            )
        )
        _, out, _ = self.view("--no-color")
        self.assertEqual(
            len([line for line in out.splitlines() if line.startswith("perf")]), 1
        )

    def test_a_malformed_layout_roster_falls_back_to_the_floor(self):
        self.ledger.layout.write_text('[harness]\nextra_reviewers = "oops"\n')
        self.ledger.write_log(
            a_slice_record("review-feedback", verdict="approved", findings=[])
        )
        code, out, _ = self.view("--no-color")
        self.assertEqual(code, 0)
        self.assertIn("code-quality", out)

    def test_an_unparseable_layout_fails_closed(self):
        self.ledger.layout.write_text("[harness\n")
        self.ledger.write_log(a_slice_record("prd-entry", title="t"))
        code, _, err = self.view("--no-color")
        self.assertEqual(code, 1)
        self.assertIn("cannot be parsed", err)

    def test_the_routine_window_of_a_rated_slice_is_annotated(self):
        self.ledger.write_log(*self.a_routine_slice())
        code, out, err = self.view("--no-color")
        self.assertEqual(code, 0, err)
        self.assertIn("(implementer · routine)", out)
        self.assertIn("(implementer)  ", out)

    def test_a_routine_rated_initial_is_annotated(self):
        self.ledger.write_log(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="routine"
            ),
            a_slice_record("dispatch-start", author=IMPLEMENTER, responding_to=[1]),
            a_slice_record("build-pass"),
        )
        code, out, err = self.view("--no-color")
        self.assertEqual(code, 0, err)
        self.assertIn("(implementer · routine)", out)

    def test_an_unrated_slice_never_annotates_fix_rounds(self):
        design, dispatch, build, review, fix_dispatch, fix_build = (
            self.a_routine_slice()
        )
        del design["implementation_effort"]
        self.ledger.write_log(design, dispatch, build, review, fix_dispatch, fix_build)
        _, out, _ = self.view("--no-color")
        self.assertNotIn("· routine", out)

    def test_an_unknown_req_id_exits_no_match_through_main(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="T"))
        code, out, _ = self.view("--no-color", "--req-id", AN_UNKNOWN_SLICE)
        self.assertEqual(code, NO_MATCH_EXIT)
        self.assertIn(f"no records for {AN_UNKNOWN_SLICE}", out)

    def test_markdown_renders_the_selected_slice(self):
        self.ledger.write_log(a_slice_record("prd-entry", title="T"))
        code, out, err = self.view("--markdown", "--req-id", A_SLICE)
        self.assertEqual(code, 0, err)
        self.assertIn(f"### {A_SLICE} — T", out)

    def test_a_dirty_log_renders_with_the_parse_errors_as_a_footer(self):
        self.ledger.log.write_text(
            json.dumps(a_slice_record("prd-entry", title="T")) + "\nnot json\n"
        )
        code, out, _ = self.view("--no-color")
        self.assertEqual(code, 0)
        self.assertIn("prd-entry", out)
        self.assertIn("line 2: invalid JSON", out)

    def test_a_recorded_window_map_outranks_the_derivation(self):
        design, dispatch, build = self.a_routine_slice()[:3]
        self.ledger.write_log(design, dispatch, build)
        recorded = self.ledger.log.parent / "windows.json"
        recorded.write_text(json.dumps({"2": "feature-implementer-routine"}))
        _, out, _ = self.view("--no-color", "--window-tiers", str(recorded))
        self.assertIn("(implementer · routine)", out)

    def test_an_empty_recorded_map_marks_nothing(self):
        self.ledger.write_log(*self.a_routine_slice())
        recorded = self.ledger.log.parent / "windows.json"
        recorded.write_text("{}")
        _, out, _ = self.view("--no-color", "--window-tiers", str(recorded))
        self.assertNotIn("· routine", out)

    def test_a_malformed_recorded_map_fails_closed(self):
        self.ledger.write_log(*self.a_routine_slice())
        recorded = self.ledger.log.parent / "windows.json"
        recorded.write_text(json.dumps({"2": "feature-implementer-fast"}))
        code, _, err = self.view("--no-color", "--window-tiers", str(recorded))
        self.assertEqual(code, 1)
        self.assertIn("window tiers", err)

    def test_a_forged_tier_key_is_scrubbed(self):
        design, dispatch, build = self.a_routine_slice()[:3]
        dispatch["_tier"] = "routine"
        self.ledger.write_log(design, dispatch, build)
        _, out, _ = self.view("--no-color")
        self.assertNotIn("· routine", out)

    OPUS = "claude-opus-4-8"
    DISPATCH_TS = "2026-07-06T10:05:00Z"
    IN_WINDOW_TS = "2026-07-06T10:10:00Z"
    ALSO_IN_WINDOW_TS = "2026-07-06T10:11:00Z"
    BUILD_PASS_TS = "2026-07-06T10:20:00Z"
    STEP_DURATION = "15m"
    INPUT_TOKENS = 1000
    OUTPUT_TOKENS = 500
    A_FOREIGN_INPUT = 77_000

    def _subagents_dir(self):
        slug = accounting.slug_for(str(Path.cwd()))
        return self.ledger.log.parent / "projects" / slug / "sess1" / "subagents"

    def _transcript(self, agent_id, agent_type, usage, ts):
        subagents = self._subagents_dir()
        subagents.mkdir(parents=True, exist_ok=True)
        message = {
            "type": "assistant",
            "timestamp": ts,
            "message": {"model": self.OPUS, "usage": usage},
        }
        (subagents / f"agent-{agent_id}.jsonl").write_text(json.dumps(message) + "\n")
        (subagents / f"agent-{agent_id}.meta.json").write_text(
            json.dumps({"agentType": agent_type})
        )

    def _synthetic_project(self, usage):
        self._transcript("x", IMPLEMENTER, usage, self.IN_WINDOW_TS)

    def _view_with_projects(self):
        with unittest.mock.patch.dict(
            os.environ,
            {"CLAUDE_PROJECTS_ROOT": str(self.ledger.log.parent / "projects")},
        ):
            self.ledger.write_log(
                a_slice_record(
                    "dispatch-start",
                    author=IMPLEMENTER,
                    ts=self.DISPATCH_TS,
                    responding_to=[0],
                ),
                a_slice_record(
                    "build-pass",
                    author=IMPLEMENTER,
                    ts=self.BUILD_PASS_TS,
                    gate_checks_run=["test"],
                ),
            )
            return self.view("--no-color")

    def _step_figures(self):
        input_rate, output_rate = accounting.PRICE["opus"]
        cost = (
            self.INPUT_TOKENS * input_rate + self.OUTPUT_TOKENS * output_rate
        ) / accounting.TOKENS_PER_MILLION
        return (
            f"◷ {self.STEP_DURATION} │ Σ ▲{accounting.format_tokens(self.INPUT_TOKENS)}"
            f" ▼{accounting.format_tokens(self.OUTPUT_TOKENS)}"
            f" ${accounting.format_cost(cost)} │ ⛁ 0%"
        )

    def test_the_cost_overlay_reads_the_transcripts_end_to_end(self):
        self._synthetic_project(
            {
                "input_tokens": self.INPUT_TOKENS,
                "output_tokens": self.OUTPUT_TOKENS,
                "cache_read_input_tokens": 0,
            }
        )
        code, out, err = self._view_with_projects()
        self.assertEqual(code, 0, err)
        self.assertIn(self._step_figures(), out)

    def test_the_header_roll_up_ignores_foreign_agents_in_the_window(self):
        self._synthetic_project(
            {
                "input_tokens": self.INPUT_TOKENS,
                "output_tokens": self.OUTPUT_TOKENS,
                "cache_read_input_tokens": 0,
            }
        )
        self._transcript(
            "y",
            "Explore",
            {"input_tokens": self.A_FOREIGN_INPUT},
            self.ALSO_IN_WINDOW_TS,
        )
        code, out, err = self._view_with_projects()
        self.assertEqual(code, 0, err)
        self.assertIn(f"│ {self._step_figures()}", out)

    def test_a_malformed_transcript_degrades_to_no_figures(self):
        self._synthetic_project(
            {"input_tokens": "1200", "output_tokens": self.OUTPUT_TOKENS}
        )
        code, out, err = self._view_with_projects()
        self.assertEqual(code, 0, err)
        self.assertNotIn("Traceback", err)
        self.assertIn(f"◷ {self.STEP_DURATION}", out)


class RouteCommand(unittest.TestCase):
    """The route subcommand's wiring: the log's damage modes, the layout file, and the slice flag."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_a_missing_log_escalates_with_no_active_slice(self):
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "escalate")
        self.assertEqual(decision["rule"], "no-active-slice")

    def test_an_empty_log_escalates_with_no_active_slice(self):
        self.ledger.log.write_text("")
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "escalate")
        self.assertEqual(decision["rule"], "no-active-slice")

    def test_a_dirty_log_blocks_with_the_parse_errors(self):
        self.ledger.log.write_text(
            json.dumps(a_slice_record("prd-entry")) + "\ngarbage\n"
        )
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "dirty-log")
        self.assertIn("line 2: invalid JSON (Expecting value)", decision["errors"][0])

    def test_a_truncated_final_line_blocks(self):
        # An agent dying mid-append leaves no trailing newline; route refuses
        # to guess over it.
        self.ledger.log.write_text(
            json.dumps(a_slice_record("prd-entry")) + "\n" + '{"type": "desi'
        )
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "dirty-log")

    def test_a_directory_at_the_log_path_blocks_with_exit_zero(self):
        self.ledger.log.mkdir()
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "dirty-log")
        self.assertIn("cannot read", decision["errors"][0])

    def test_an_unparseable_layout_blocks(self):
        self.ledger.layout.write_text("[harness\nbroken = ")
        self.ledger.write_log(a_slice_record("build-pass"))
        decision = self.ledger.route("--layout", str(self.ledger.layout))
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "layout-unreadable")

    def test_the_layout_file_reaches_the_router(self):
        self.ledger.layout.write_text(
            '[harness]\nextra_reviewers = ["perf-reviewer"]\n'
        )
        self.ledger.write_log(a_slice_record("build-pass"))
        decision = self.ledger.route("--layout", str(self.ledger.layout))
        self.assertEqual(decision["next"][-1], "perf-reviewer")

    def test_the_req_id_flag_selects_the_slice(self):
        self.ledger.write_log(
            a_slice_record("prd-entry"),
            a_slice_record("prd-entry", req_id=ANOTHER_SLICE),
        )
        decision = self.ledger.route("--req-id", A_SLICE)
        self.assertEqual(decision["req_id"], A_SLICE)
        self.assertEqual(decision["next"], ["system-design-expert"])

    def test_a_schema_gate_reads_the_schemas_directory(self):
        strict = {"type": "object", "required": ["type", "title"]}
        self.ledger.write_schema("prd-entry", strict)
        self.ledger.write_log(a_slice_record("prd-entry"))
        decision = self.ledger.route()
        self.assertEqual(decision["rule"], "prd-gate-failed")
        self.assertIn("title", " ".join(decision["context"]["errors"]))


class RecordedDecisions(unittest.TestCase):
    """route --record writes what it decided; the plain form writes nothing."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def decisions(self):
        return [
            json.loads(line)
            for line in self.ledger.log_lines()
            if json.loads(line)["type"] == "route-decision"
        ]

    def test_the_plain_form_appends_nothing(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        self.ledger.route()

        self.assertEqual(self.decisions(), [])

    def test_the_recording_form_appends_the_decision_it_prints(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        printed = self.ledger.route("--record")

        (recorded,) = self.decisions()
        self.assertEqual(recorded["rule"], printed["rule"])
        self.assertEqual(recorded["next"], printed["next"])
        self.assertEqual(recorded["author"], "route-engine")
        self.assertEqual(recorded["basis"], 1)

    def test_a_repeated_dispatch_is_recorded_every_time(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        self.ledger.route("--record")
        self.ledger.route("--record")

        self.assertEqual(
            [d["rule"] for d in self.decisions()], ["prd-approved", "prd-approved"]
        )

    def test_a_dispatch_repeated_with_no_record_between_halts_on_the_fourth_call(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        for _ in range(3):
            self.ledger.route("--record")

        fourth = self.ledger.route("--record")
        after_the_halt = self.ledger.log_lines()
        fifth = self.ledger.route("--record")

        self.assertEqual(fourth["decision"], "blocked")
        self.assertEqual(fourth["rule"], "dispatch-silent")
        self.assertEqual(fourth["context"]["silent"], ["system-design-expert"])
        self.assertEqual(fourth["context"]["repeated_rule"], "prd-approved")
        self.assertEqual(fourth["context"]["halt_line"], len(after_the_halt))
        self.assertEqual(
            [d["decision"] for d in self.decisions()],
            ["dispatch", "dispatch", "dispatch", "blocked"],
        )
        self.assertEqual(fifth["rule"], "halt-standing")
        self.assertEqual(self.ledger.log_lines(), after_the_halt)

    def test_the_answered_silent_halt_lets_the_dispatch_be_recorded_again(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        for _ in range(3):
            self.ledger.route("--record")
        halt_line = self.ledger.route("--record")["context"]["halt_line"]
        landed, _, err = self.ledger.append(an_answer(halt_line))

        decision = self.ledger.route("--record")

        self.assertEqual(landed, 0, err)
        self.assertEqual(decision["rule"], "prd-approved")
        self.assertEqual(self.decisions()[-1]["rule"], "prd-approved")

    def test_a_repeated_halt_that_does_not_stand_is_recorded_once(self):
        self.ledger.write_log(
            a_slice_record("build-pass"),
            *[
                a_slice_record(
                    "review-feedback", author=r, verdict="approved", findings=[]
                )
                for r in FLOOR
            ],
            a_slice_record("grader-verdict", author="change-grader", verdict="skim"),
        )

        first = self.ledger.route("--record")
        second = self.ledger.route("--record")

        self.assertEqual(first["rule"], "feature-complete")
        self.assertEqual(second["rule"], "feature-complete")
        self.assertEqual([d["rule"] for d in self.decisions()], ["feature-complete"])

    def test_a_repeated_judgment_is_recorded_once(self):
        self.ledger.write_log(a_slice_record("design-block", verdict="refactor-first"))

        self.ledger.route("--record")
        self.ledger.route("--record")

        self.assertEqual(
            [(d["decision"], d["rule"]) for d in self.decisions()],
            [("escalate", "refactor-first")],
        )

    def test_a_halt_of_another_rule_after_a_recorded_one_is_recorded(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert"),
            a_slice_record("design-block", verdict="conflicting", escalations=["e"]),
        )
        self.ledger.layout.write_text('[harness]\nextra_reviewers = "perf-reviewer"\n')
        self.ledger.route("--record", "--layout", str(self.ledger.layout))
        self.ledger.layout.write_text("")

        halt = self.ledger.route("--record", "--layout", str(self.ledger.layout))

        self.assertEqual(
            [d["rule"] for d in self.decisions()], ["layout-invalid", "design-conflict"]
        )
        self.assertEqual(halt["context"]["halt_line"], len(self.ledger.log_lines()))

    def test_the_owners_that_follow_are_recorded_beside_the_first(self):
        prd_finding = {
            "tag": "clarify",
            "location": "docs/prd.md:9",
            "description": "d",
            "clarify_target": "product-requirements-expert",
        }
        code_finding = {
            "tag": "blocked",
            "location": "src/widget:1",
            "description": "d",
            "severity": "critical",
        }
        self.ledger.write_log(
            a_slice_record("build-pass"),
            *[
                a_slice_record(
                    "review-feedback", author=r, verdict="approved", findings=[]
                )
                for r in FLOOR[1:]
            ],
            a_slice_record(
                "review-feedback",
                author=FLOOR[0],
                verdict="changes_requested",
                findings=[prd_finding, code_finding],
            ),
        )

        printed = self.ledger.route("--record")

        (recorded,) = self.decisions()
        self.assertEqual(printed["rule"], "process-findings")
        self.assertEqual(recorded["next"], ["product-requirements-expert"])
        self.assertEqual(recorded["then"], ["feature-implementer"])

    def test_a_decision_with_no_owner_to_follow_records_no_then(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        self.ledger.route("--record")

        self.assertNotIn("then", self.decisions()[0])

    def test_a_decision_for_a_req_id_the_ledger_does_not_hold_is_not_recorded(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        before = self.ledger.log_lines()

        decision = self.ledger.route("--record", "--req-id", "REQ-Z-999")

        self.assertEqual(decision["rule"], "unknown-req-id")
        self.assertEqual(self.ledger.log_lines(), before)

    def test_a_dirty_log_decision_is_not_recorded(self):
        self.ledger.log.write_text(
            json.dumps(a_slice_record("prd-entry")) + "\ngarbage\n"
        )
        before = self.ledger.log.read_text()

        decision = self.ledger.route("--record")

        self.assertEqual(decision["rule"], "dirty-log")
        self.assertEqual(self.ledger.log.read_text(), before)

    def test_a_recorded_decision_does_not_change_the_next_one(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        before = self.ledger.route()

        self.ledger.route("--record")

        self.assertEqual(self.ledger.route(), before)

    def test_a_halt_is_recorded_without_agents(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert"),
            a_slice_record("design-block", verdict="conflicting", escalations=["e"]),
        )

        self.ledger.route("--record")

        (recorded,) = self.decisions()
        self.assertEqual(recorded["decision"], "blocked")
        self.assertNotIn("next", recorded)

    def test_an_agent_cannot_append_the_record(self):
        code, _, err = self.ledger.append(
            a_slice_record("route-decision", decision="dispatch", rule="override")
        )

        self.assertEqual(code, 1)
        self.assertIn("the engine's record", err)

    def test_an_unnamed_start_is_refused_and_a_named_one_lands(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        self.ledger.route("--record")

        refused, _, err = self.ledger.append(
            a_slice_record(
                "dispatch-start", author="feature-implementer", responding_to=[1]
            )
        )
        landed, _, _ = self.ledger.append(
            a_slice_record(
                "dispatch-start", author="system-design-expert", responding_to=[1]
            )
        )

        self.assertEqual(refused, 1)
        self.assertIn("is not named by the routing decision", err)
        self.assertEqual(landed, 0)

    def test_an_override_is_recorded_and_lets_its_agent_start(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )
        self.ledger.route("--record")

        code, out, _ = self.ledger.run_on_log(
            "route-override",
            "--req-id",
            A_SLICE,
            "--next",
            "feature-implementer",
            "--reason",
            "the owner ordered a direct fix",
        )
        landed, _, _ = self.ledger.append(
            a_slice_record(
                "dispatch-start", author="feature-implementer", responding_to=[1]
            )
        )

        self.assertEqual(code, 0)
        self.assertIn("recorded override", out)
        self.assertEqual(self.decisions()[-1]["author"], "root")
        self.assertEqual(landed, 0)


def an_answer(halt_line, outcome="continue", **fields):
    base = {
        "author": "human",
        "halt_line": halt_line,
        "outcome": outcome,
        "decision": "go on",
    }
    return a_slice_record("human-decision", **{**base, **fields})


class StandingHaltCommand(unittest.TestCase):
    """A recorded halt prints the line its answer names, is recorded once, and takes one answer."""

    HALT_LINE = 3

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert"),
            a_slice_record("design-block", verdict="conflicting", escalations=["e"]),
        )

    def test_the_printed_halt_carries_the_line_just_written(self):
        halt = self.ledger.route("--record")

        self.assertEqual(halt["rule"], "design-conflict")
        self.assertEqual(halt["context"]["halt_line"], self.HALT_LINE)
        self.assertEqual(len(self.ledger.log_lines()), self.HALT_LINE)

    def test_the_plain_form_prints_no_halt_line(self):
        halt = self.ledger.route()

        self.assertNotIn("halt_line", halt["context"])

    def test_a_standing_halt_is_not_recorded_a_second_time(self):
        self.ledger.route("--record")
        before = self.ledger.log_lines()

        standing = self.ledger.route("--record")

        self.assertEqual(standing["rule"], "halt-standing")
        self.assertEqual(standing["context"]["halt_line"], self.HALT_LINE)
        self.assertEqual(self.ledger.log_lines(), before)

    def test_an_answer_naming_the_halt_lands_and_is_then_named_by_the_router(self):
        self.ledger.route("--record")

        landed, _, err = self.ledger.append(an_answer(self.HALT_LINE))
        answered = self.ledger.route("--record")

        self.assertEqual(landed, 0, err)
        self.assertEqual(answered["rule"], "halt-answered")
        self.assertEqual(answered["context"]["answer_line"], self.HALT_LINE + 1)
        self.assertNotIn("halt_line", answered["context"])

    def test_an_answer_naming_no_halt_is_refused(self):
        self.ledger.route("--record")
        before = self.ledger.log_lines()

        code, _, err = self.ledger.append(an_answer(self.HALT_LINE - 1))

        self.assertEqual(code, 1)
        self.assertIn("halt_line 2 names no recorded halt of REQ-A-001", err)
        self.assertEqual(self.ledger.log_lines(), before)

    def test_an_answer_before_any_halt_is_recorded_is_refused(self):
        code, _, err = self.ledger.append(an_answer(self.HALT_LINE))

        self.assertEqual(code, 1)
        self.assertIn("names no recorded halt", err)

    def test_a_second_answer_to_an_answered_halt_is_refused(self):
        self.ledger.route("--record")
        self.ledger.append(an_answer(self.HALT_LINE))
        before = self.ledger.log_lines()

        code, _, err = self.ledger.append(an_answer(self.HALT_LINE))

        self.assertEqual(code, 1)
        self.assertIn("already has its answer", err)
        self.assertEqual(self.ledger.log_lines(), before)

    def test_an_answer_that_stops_lands_and_leaves_the_halt_standing(self):
        self.ledger.route("--record")

        landed, _, err = self.ledger.append(an_answer(self.HALT_LINE, outcome="stop"))
        standing = self.ledger.route("--record")

        self.assertEqual(landed, 0, err)
        self.assertEqual(standing["rule"], "halt-standing")
        self.assertEqual(standing["context"]["halt_line"], self.HALT_LINE)

    def test_no_agent_starts_while_the_halt_stands(self):
        self.ledger.route("--record")

        code, _, err = self.ledger.append(
            a_slice_record(
                "dispatch-start", author="system-design-expert", responding_to=[1]
            )
        )

        self.assertEqual(code, 1)
        self.assertIn("This dispatch ends here", err)
        self.assertIn("report this refusal to root", err)


class UnwritableLedger(unittest.TestCase):
    """The recording form prints its decision even when the record cannot be written."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

    def record(self):
        code, out, err = self.ledger.run_on_log("route", "--record")
        return code, json.loads(out), err

    def test_a_read_only_ledger_still_prints_the_decision(self):
        before = self.ledger.log.read_text()
        self.ledger.log.chmod(0o444)
        self.addCleanup(self.ledger.log.chmod, 0o644)

        code, decision, err = self.record()

        self.assertEqual(code, 0)
        self.assertEqual(decision["rule"], "prd-approved")
        self.assertIn("route-decision not recorded: cannot append to", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(self.ledger.log.read_text(), before)

    def test_a_symlinked_ledger_still_prints_the_decision(self):
        real = self.ledger.log.with_name("real.jsonl")
        self.ledger.log.rename(real)
        self.ledger.log.symlink_to(real)
        before = real.read_text()

        code, decision, err = self.record()

        self.assertEqual(code, 0)
        self.assertEqual(decision["rule"], "prd-approved")
        self.assertIn("route-decision not recorded: cannot append to", err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(real.read_text(), before)

    def test_a_halt_that_could_not_be_recorded_prints_no_halt_line(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )
        self.ledger.log.chmod(0o444)
        self.addCleanup(self.ledger.log.chmod, 0o644)

        code, decision, _ = self.record()

        self.assertEqual(code, 0)
        self.assertEqual(decision["rule"], "design-conflict")
        self.assertNotIn("halt_line", decision["context"])

    def test_a_missing_decision_schema_still_prints_the_decision(self):
        (self.ledger.schemas / "route-decision.schema.json").unlink()
        before = self.ledger.log.read_text()

        code, decision, err = self.record()

        self.assertEqual(code, 0)
        self.assertEqual(decision["rule"], "prd-approved")
        self.assertIn("route-decision not recorded", err)
        self.assertEqual(self.ledger.log.read_text(), before)


class OverrideRefusals(unittest.TestCase):
    """route-override records only a named agent for a known slice with no unanswered halt, and says why."""

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

    def override(self, req_id=A_SLICE, agents=("feature-implementer",), reason="why"):
        return self.ledger.run_on_log(
            "route-override", "--req-id", req_id, "--next", *agents, "--reason", reason
        )

    def assert_refused(self, result, because):
        code, out, err = result
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn(f"override not recorded: {because}", err)
        self.assertEqual(len(self.ledger.log_lines()), self.lines_before)

    def refused(self, because, **arguments):
        self.lines_before = len(self.ledger.log_lines())
        self.assert_refused(self.override(**arguments), because)

    def test_an_unanswered_halt_refuses_the_override(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )
        self.ledger.route("--record")

        self.refused("the halt recorded at line 2 has no answer")

    def test_a_halt_the_human_stopped_on_refuses_the_override(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )
        self.ledger.route("--record")
        self.ledger.append(an_answer(2, outcome="stop"))

        self.refused("the halt recorded at line 2 has no answer")

    def test_an_answered_halt_lets_the_override_land(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )
        self.ledger.route("--record")
        self.ledger.append(an_answer(2))

        code, out, err = self.override(agents=("system-design-expert",))

        self.assertEqual(code, 0, err)
        self.assertIn("recorded override: dispatch system-design-expert", out)

    def test_another_slices_halt_does_not_refuse_the_override(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert"),
            a_slice_record(
                "design-block",
                verdict="conflicting",
                escalations=["e"],
                req_id=ANOTHER_SLICE,
            ),
        )
        self.ledger.route("--record")

        code, _, err = self.override()

        self.assertEqual(code, 0, err)

    def test_the_human_is_no_agent_to_dispatch(self):
        self.refused("--next names no agent: human", agents=("human",))

    def test_a_next_that_is_no_agent_name_is_refused(self):
        for name in (
            "Feature Implementer",
            "feature implementer",
            "Feature-Implementer",
            "feature_implementer",
            "feature-implementer\n",
            "9-implementer",
            "",
        ):
            with self.subTest(name=name):
                self.refused("--next names no agent", agents=(name,))

    def test_a_name_no_agent_of_the_project_carries_is_refused(self):
        self.refused(
            "--next names no agent of the project: no-such-agent",
            agents=("feature-implementer", "no-such-agent"),
        )

    def test_every_agent_the_harness_ships_may_be_named(self):
        for name in sorted(SHIPPED_AGENTS):
            with self.subTest(name=name):
                code, _, err = self.override(agents=(name,))
                self.assertEqual(code, 0, err)

    def test_a_reviewer_the_layout_adds_may_be_named(self):
        self.ledger.layout.write_text(
            '[harness]\nextra_reviewers = ["api-contract-reviewer"]\n',
            encoding="utf-8",
        )
        code, _, err = self.override(agents=("api-contract-reviewer",))
        self.assertEqual(code, 0, err)

    def test_an_agent_the_project_defines_for_any_tool_may_be_named(self):
        for definition in (
            ".claude/agents/schema-migrator.md",
            ".github/agents/schema-migrator.agent.md",
            ".opencode/agents/schema-migrator.md",
            ".vibe/agents/schema-migrator.toml",
            ".codex/agents/schema-migrator.toml",
        ):
            with self.subTest(definition=definition):
                path = Path(definition)
                path.parent.mkdir(parents=True)
                path.write_text("x\n", encoding="utf-8")
                code, _, err = self.override(agents=("schema-migrator",))
                self.assertEqual(code, 0, err)
                path.unlink()
                self.refused(
                    "--next names no agent of the project: schema-migrator",
                    agents=("schema-migrator",),
                )

    def test_a_name_that_only_resembles_a_definition_is_refused(self):
        agents = Path(".claude/agents")
        agents.mkdir(parents=True)
        (agents / "README.md").write_text("x\n", encoding="utf-8")
        (agents / "linked.md").symlink_to(self.ledger.layout)
        (agents / "folder.md").mkdir()
        for name in ("readme", "linked", "folder"):
            with self.subTest(name=name):
                self.refused(
                    f"--next names no agent of the project: {name}", agents=(name,)
                )

    def test_a_definition_in_a_linked_agents_folder_is_refused(self):
        elsewhere = Path("elsewhere")
        elsewhere.mkdir()
        (elsewhere / "outsider.md").write_text("x\n", encoding="utf-8")
        Path(".claude").mkdir()
        Path(".claude/agents").symlink_to(elsewhere.resolve(), target_is_directory=True)
        self.refused(
            "--next names no agent of the project: outsider", agents=("outsider",)
        )

    def test_a_definition_under_a_linked_tool_folder_is_refused(self):
        elsewhere = Path("elsewhere")
        (elsewhere / "agents").mkdir(parents=True)
        (elsewhere / "agents" / "outsider.md").write_text("x\n", encoding="utf-8")
        Path(".claude").symlink_to(elsewhere.resolve(), target_is_directory=True)
        self.refused(
            "--next names no agent of the project: outsider", agents=("outsider",)
        )

    def test_a_layout_given_on_the_command_line_adds_no_agent(self):
        other = Path("other.toml")
        other.write_text('[harness]\nextra_reviewers = ["api-reviewer"]\n')
        self.lines_before = len(self.ledger.log_lines())
        result = self.ledger.run_on_log(
            "route-override",
            "--layout",
            str(other),
            "--req-id",
            A_SLICE,
            "--next",
            "api-reviewer",
            "--reason",
            "why",
        )
        self.assert_refused(result, "--next names no agent of the project")

    def test_a_layout_that_cannot_name_the_reviewers_refuses_with_its_cause(self):
        for text, cause in (
            ("[harness\n", "cannot be parsed"),
            ('[harness]\nextra_reviewers = "api-reviewer"\n', "extra_reviewers"),
        ):
            with self.subTest(text=text):
                self.ledger.layout.write_text(text, encoding="utf-8")
                self.lines_before = len(self.ledger.log_lines())
                result = self.override(agents=("api-reviewer",))
                self.assert_refused(result, "")
                self.assertIn(cause, result[2])
                self.assertIn("the agents of the project cannot be told", result[2])

    def test_one_bad_name_among_good_ones_refuses_the_whole_override(self):
        self.refused(
            "--next names no agent: Some Agent",
            agents=("feature-implementer", "Some Agent"),
        )

    def test_a_malformed_req_id_is_refused_even_when_the_ledger_holds_it(self):
        for req_id in ("REQ-a-001", "REQ-A-1", "REQ-A-001\n", "req"):
            with self.subTest(req_id=req_id):
                self.ledger.write_log(a_slice_record("prd-entry", req_id=req_id))

                self.refused("--req-id is not a requirement id", req_id=req_id)

    def test_a_req_id_with_no_records_is_refused(self):
        self.refused("no records for REQ-Z-999", req_id="REQ-Z-999")

    def test_a_blank_reason_is_refused(self):
        for reason in ("", "   ", "\t\n"):
            with self.subTest(reason=reason):
                self.refused("--reason is empty", reason=reason)

    def test_an_override_the_ledger_cannot_take_exits_one(self):
        self.ledger.log.chmod(0o444)
        self.addCleanup(self.ledger.log.chmod, 0o644)

        code, out, err = self.override()

        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("route-decision not recorded: cannot append to", err)
        self.assertNotIn("Traceback", err)


class MalformedDecisionLines(unittest.TestCase):
    """A route-decision line whose strings are lists or numbers never crashes a command that reads the ledger."""

    SHAPES = (
        {"decision": "blocked", "rule": ["design-conflict"]},
        {"decision": "dispatch", "rule": "prd-approved", "next": [["x"], {"a": 1}]},
        {"decision": 7, "rule": "prd-approved", "next": ["system-design-expert"]},
    )

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def ledger_with(self, shape):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert"),
            a_slice_record("route-decision", author="route-engine", **shape),
        )

    def test_route_decides_past_the_line(self):
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                self.ledger_with(shape)

                decision = self.ledger.route("--record")

                self.assertEqual(decision["rule"], "prd-approved")
                self.assertEqual(decision["next"], ["system-design-expert"])

    def test_a_dispatch_start_is_refused_as_unnamed_and_nothing_crashes(self):
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                self.ledger_with(shape)

                code, _, err = self.ledger.append(
                    a_slice_record(
                        "dispatch-start",
                        author="system-design-expert",
                        responding_to=[1],
                    )
                )

                self.assertEqual(code, 1)
                self.assertIn("is not named by the routing decision at line 2", err)
                self.assertNotIn("Traceback", err)

    def test_an_answer_naming_the_line_is_refused_and_nothing_crashes(self):
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                self.ledger_with(shape)

                code, _, err = self.ledger.append(an_answer(2))

                self.assertEqual(code, 1)
                self.assertIn("names no recorded halt", err)

    def test_an_override_lands_past_the_line(self):
        for shape in self.SHAPES:
            with self.subTest(shape=shape):
                self.ledger_with(shape)

                code, _, err = self.ledger.run_on_log(
                    "route-override",
                    "--req-id",
                    A_SLICE,
                    "--next",
                    "system-design-expert",
                    "--reason",
                    "why",
                )

                self.assertEqual(code, 0, err)


def real_schema(record_type):
    return json.loads((_REPO_SCHEMAS / f"{record_type}.schema.json").read_text())


class RealDecisionSchemas(unittest.TestCase):
    """The records the route commands write, and the human's answer, hold against the shipped schemas."""

    SHIPPED = ("route-decision", "human-decision")
    LONGEST_REASON = 500

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        for name in self.SHIPPED:
            shutil.copy(_REPO_SCHEMAS / f"{name}.schema.json", self.ledger.schemas)

    def written(self, record_type):
        records = [json.loads(line) for line in self.ledger.log_lines()]
        return [record for record in records if record["type"] == record_type]

    def assert_valid(self, record):
        self.assertEqual(validate_record(record, real_schema(record["type"])), [])

    def override(self, reason="the owner ordered a direct fix"):
        return self.ledger.run_on_log(
            "route-override",
            "--req-id",
            A_SLICE,
            "--next",
            "feature-implementer",
            "--reason",
            reason,
        )

    def test_a_recorded_dispatch_is_valid(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        self.ledger.route("--record")

        (recorded,) = self.written("route-decision")
        self.assertEqual(recorded["decision"], "dispatch")
        self.assert_valid(recorded)

    def test_a_recorded_halt_is_valid(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )

        self.ledger.route("--record")

        (recorded,) = self.written("route-decision")
        self.assertEqual(recorded["decision"], "blocked")
        self.assert_valid(recorded)

    def test_a_recorded_judgment_is_valid(self):
        self.ledger.write_log(a_slice_record("design-block", verdict="refactor-first"))

        self.ledger.route("--record")

        (recorded,) = self.written("route-decision")
        self.assertEqual(recorded["decision"], "escalate")
        self.assert_valid(recorded)

    def test_a_recorded_dispatch_with_owners_to_follow_is_valid(self):
        findings = [
            {
                "tag": "clarify",
                "location": "docs/prd.md:9",
                "description": "d",
                "clarify_target": "product-requirements-expert",
            },
            {
                "tag": "blocked",
                "location": "src/widget:1",
                "description": "d",
                "severity": "critical",
            },
        ]
        self.ledger.write_log(
            a_slice_record("build-pass"),
            *[
                a_slice_record(
                    "review-feedback", author=r, verdict="approved", findings=[]
                )
                for r in FLOOR[1:]
            ],
            a_slice_record(
                "review-feedback",
                author=FLOOR[0],
                verdict="changes_requested",
                findings=findings,
            ),
        )

        self.ledger.route("--record")

        (recorded,) = self.written("route-decision")
        self.assertEqual(recorded["then"], ["feature-implementer"])
        self.assert_valid(recorded)

    def test_a_recorded_override_is_valid(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        code, _, err = self.override()

        self.assertEqual(code, 0, err)
        (recorded,) = self.written("route-decision")
        self.assertEqual(recorded["rule"], "override")
        self.assert_valid(recorded)

    def test_an_answer_of_each_outcome_is_valid(self):
        for outcome in ("continue", "stop"):
            with self.subTest(outcome=outcome):
                self.ledger.write_log(
                    a_slice_record(
                        "design-block", verdict="conflicting", escalations=["e"]
                    )
                )
                self.ledger.route("--record")

                code, _, err = self.ledger.append(an_answer(2, outcome))

                self.assertEqual(code, 0, err)
                (answer,) = self.written("human-decision")
                self.assertEqual(answer["outcome"], outcome)
                self.assert_valid(answer)

    def test_an_override_reason_at_the_length_cap_lands_and_one_past_it_does_not(self):
        self.ledger.write_log(
            a_slice_record("prd-entry", author="product-requirements-expert")
        )

        at_the_cap, _, err = self.override("r" * self.LONGEST_REASON)
        past_it, out, refusal = self.override("r" * (self.LONGEST_REASON + 1))

        self.assertEqual(at_the_cap, 0, err)
        self.assertEqual(past_it, 1)
        self.assertEqual(out, "")
        self.assertIn("route-decision not recorded", refusal)
        self.assertEqual(len(self.written("route-decision")), 1)

    def a_decision(self, **fields):
        base = {
            "author": "route-engine",
            "decision": "dispatch",
            "rule": "prd-approved",
            "basis": 1,
        }
        return a_slice_record("route-decision", **{**base, **fields})

    def test_a_next_or_then_item_that_is_no_agent_name_is_refused(self):
        for name in ("Feature Implementer", "feature implementer", "Feature", ""):
            for field in ("next", "then"):
                with self.subTest(field=field, name=name):
                    record = self.a_decision(**{field: [name]})

                    errors = validate_record(record, real_schema("route-decision"))

                    self.assertEqual(len(errors), 1, errors)
                    self.assertIn(field, errors[0])

    def test_an_answer_without_an_outcome_is_refused(self):
        answer = an_answer(2)
        del answer["outcome"]

        errors = validate_record(answer, real_schema("human-decision"))

        self.assertEqual(len(errors), 1, errors)
        self.assertIn("outcome", errors[0])

    def test_an_answer_with_an_unknown_outcome_is_refused(self):
        errors = validate_record(
            an_answer(2, outcome="proceed"), real_schema("human-decision")
        )

        self.assertEqual(len(errors), 1, errors)
        self.assertIn("outcome", errors[0])

    def test_an_answer_whose_text_is_only_whitespace_is_refused(self):
        for text in ("", " ", "\n\t "):
            with self.subTest(text=text):
                errors = validate_record(
                    an_answer(2, decision=text), real_schema("human-decision")
                )

                self.assertEqual(len(errors), 1, errors)
                self.assertIn("decision", errors[0])

    def test_an_override_reason_that_is_only_whitespace_is_refused(self):
        record = self.a_decision(author="root", rule="override", reason="  ")

        errors = validate_record(record, real_schema("route-decision"))

        self.assertEqual(len(errors), 1, errors)
        self.assertIn("reason", errors[0])

    def test_an_append_refuses_an_answer_the_shipped_schema_refuses(self):
        self.ledger.write_log(
            a_slice_record("design-block", verdict="conflicting", escalations=["e"])
        )
        self.ledger.route("--record")
        before = self.ledger.log_lines()
        missing_outcome = an_answer(2)
        del missing_outcome["outcome"]

        for answer in (missing_outcome, an_answer(2, decision="   ")):
            with self.subTest(answer=answer):
                code, _, _ = self.ledger.append(answer)

                self.assertEqual(code, 1)
                self.assertEqual(self.ledger.log_lines(), before)


class TierCommand(unittest.TestCase):
    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_the_tier_command_prints_the_derivation(self):
        self.ledger.write_log(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="routine"
            )
        )
        code, out, err = self.ledger.run_cli("tier", "--file", str(self.ledger.log))
        self.assertEqual(code, 0, err)
        derived = json.loads(out)
        self.assertEqual(derived["req_id"], A_SLICE)
        self.assertEqual(derived["agent"], "feature-implementer-routine")
        self.assertEqual(derived["reason"], "initial:rated-routine")

    def test_an_involved_rating_derives_the_base_initial(self):
        self.ledger.write_log(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="involved"
            )
        )
        code, out, err = self.ledger.run_cli("tier", "--file", str(self.ledger.log))
        self.assertEqual(code, 0, err)
        derived = json.loads(out)
        self.assertEqual(derived["agent"], IMPLEMENTER)
        self.assertEqual(derived["reason"], "initial")

    def test_a_missing_log_reads_the_base_tier(self):
        code, out, err = self.ledger.run_cli("tier", "--file", str(self.ledger.log))
        self.assertEqual(code, 0, err)
        derived = json.loads(out)
        self.assertEqual(derived["agent"], IMPLEMENTER)
        self.assertEqual(derived["reason"], "no-records")


class ValidateDispatchDiscipline(unittest.TestCase):
    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def validate(self):
        return self.ledger.run_on_log("validate")

    def test_a_substantive_record_without_a_dispatch_start_warns(self):
        self.ledger.write_log(a_slice_record("build-pass", author=IMPLEMENTER))
        code, _, err = self.validate()
        self.assertEqual(code, 0, err)
        self.assertIn("no prior dispatch-start", err)

    def test_the_warning_sanitizes_agent_authored_fields(self):
        control_bytes = "\x1b]0;title\x07\x1b[31mtext\x1b[0m"
        self.ledger.write_log(a_slice_record("build-pass", author=control_bytes))
        code, _, err = self.validate()
        self.assertEqual(code, 0, err)
        self.assertIn("no prior dispatch-start", err)
        self.assertNotIn("\x1b", err)
        self.assertNotIn("\x07", err)


class AppendRespondingTo(unittest.TestCase):
    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_a_dangling_pointer_is_rejected(self):
        # Append is the one moment the referent set is known.
        code, _, err = self.ledger.append(
            a_slice_record("dispatch-start", responding_to=[A_LINE_NO_LOG_HAS]),
            rtype="dispatch-start",
        )
        self.assertEqual(code, 1)
        self.assertIn("non-existent log line", err)

    def test_an_unterminated_last_line_still_counts_as_a_referent(self):
        self.ledger.log.write_text('{"a":1}\n{"b":2}\n{"c":3}', encoding="utf-8")
        code, _, err = self.ledger.append(
            a_slice_record("dispatch-start", responding_to=[3]), rtype="dispatch-start"
        )
        self.assertEqual(code, 0, err)


class DuplicateKeyFailClosed(unittest.TestCase):
    """A log line with duplicate keys fails at parse, before any schema check."""

    DUP_LINE = '{"type": "prd-entry", "req_id": "REQ-A-001", "req_id": "REQ-A-002"}\n'

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_validate_reports_a_duplicate_key_as_a_parse_error(self):
        self.ledger.log.write_text(self.DUP_LINE, encoding="utf-8")
        code, _, err = self.ledger.run_on_log("validate")
        self.assertEqual(code, 1)
        self.assertIn("invalid JSON", err)
        self.assertIn('duplicate key: "req_id"', err)
        self.assertNotIn("Traceback", err)

    def test_route_blocks_on_a_duplicate_key_line(self):
        self.ledger.log.write_text(self.DUP_LINE, encoding="utf-8")
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "dirty-log")
        self.assertIn('duplicate key: "req_id"', decision["errors"][0])


class DuplicateKeyControlBytesSanitized(unittest.TestCase):
    """A control byte in a duplicated key never reaches the terminal raw from any command."""

    # A key carrying ESC/BEL/CR, duplicated. The controls are escaped so the
    # line is valid JSON; json decodes them to raw bytes before the hook runs.
    DUP = (
        '{"type": "prd-entry", "k\\u001b\\u0007\\u000dx": 1, '
        '"k\\u001b\\u0007\\u000dx": 2}\n'
    )

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def _assert_no_control_bytes(self, text):
        self.assertIn("duplicate key", text)
        for ch in ("\x1b", "\x07", "\r"):
            self.assertNotIn(ch, text)

    def test_validate_stderr_is_sanitized(self):
        self.ledger.log.write_text(self.DUP, encoding="utf-8")
        code, _, err = self.ledger.run_on_log("validate")
        self.assertEqual(code, 1)
        self._assert_no_control_bytes(err)

    def test_append_stderr_is_sanitized(self):
        code, _, err = self.ledger.run_cli(
            "append",
            "prd-entry",
            "--file",
            str(self.ledger.log),
            "--schemas",
            str(self.ledger.schemas),
            stdin=self.DUP.strip(),
        )
        self.assertEqual(code, 1)
        self._assert_no_control_bytes(err)

    def test_the_route_errors_entry_is_sanitized(self):
        self.ledger.log.write_text(self.DUP, encoding="utf-8")
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self._assert_no_control_bytes(" ".join(decision.get("errors", [])))


class NonUtf8Log(unittest.TestCase):
    """A non-UTF-8 byte in the log is a dirty-log parse error in every command, never a traceback."""

    BAD = b'{"type": "prd-entry", "req_id": "REQ-A-001"}\n\xff\xfe\n'

    def setUp(self):
        self.ledger = a_routed_ledger(self)

    def test_route_blocks_with_exit_zero(self):
        self.ledger.log.write_bytes(self.BAD)
        decision = self.ledger.route()
        self.assertEqual(decision["decision"], "blocked")
        self.assertEqual(decision["rule"], "dirty-log")
        self.assertIn("not valid UTF-8", " ".join(decision.get("errors", [])))

    def test_validate_exits_one_cleanly(self):
        self.ledger.log.write_bytes(self.BAD)
        code, _, err = self.ledger.run_on_log("validate")
        self.assertEqual(code, 1)
        self.assertIn("not valid UTF-8", err)
        self.assertNotIn("Traceback", err)

    def test_view_renders_the_problem_footer_with_exit_zero(self):
        self.ledger.log.write_bytes(self.BAD)
        code, out, err = self.ledger.run_cli("view", "--file", str(self.ledger.log))
        self.assertEqual(code, 0, err)
        self.assertIn("not valid UTF-8", out)

    def test_show_degrades_without_a_traceback(self):
        self.ledger.log.write_bytes(self.BAD)
        code, _, err = self.ledger.run_cli("show", "--file", str(self.ledger.log))
        self.assertNotEqual(code, 0)
        self.assertIn("not valid UTF-8", err)
        self.assertNotIn("Traceback", err)


class ScopeLockDelta(unittest.TestCase):
    """The Non-Goals delta reaches the PRD gate through the command line over a real repository."""

    PRD = (
        "# PRD\n\n## Non-Goals\n\n"
        "| ID | Non-Goal | Rationale |\n"
        "|----|----------|-----------|\n"
        "| NG-5 | Changing a record | Stated reason |\n"
    )

    def setUp(self):
        self.ledger = a_routed_ledger(self)
        self.root = self.ledger.log.parent
        (self.root / "docs").mkdir()
        (self.root / A_PRD).write_text(self.PRD, encoding="utf-8")
        for argv in (
            ("init", "-q"),
            ("add", A_PRD),
            ("commit", "-q", "-m", "seed"),
        ):
            subprocess.run(
                ["git", "-c", "user.email=t@t", "-c", "user.name=t", *argv],
                cwd=self.root,
                check=True,
                capture_output=True,
                text=True,
            )
        (self.root / A_PRD).write_text(
            self.PRD.replace("Changing a record", "Cancelling only"), encoding="utf-8"
        )
        self.ledger.write_log(a_slice_record("prd-entry"))

    def test_a_changed_row_reaches_gate_one(self):
        decision = self.ledger.route()
        self.assertEqual(decision["rule"], "prd-gate-failed")
        self.assertIn("NG-5", " ".join(decision["context"]["errors"]))

    def test_an_unavailable_git_fails_closed(self):
        with unittest.mock.patch.object(
            subprocess, "run", side_effect=OSError("no git")
        ):
            decision = self.ledger.route()
        self.assertEqual(decision["rule"], "prd-gate-failed")
        self.assertIn(
            f"cannot read the {A_PRD} scope-lock baseline",
            " ".join(decision["context"]["errors"]),
        )


DESIGNER = "system-design-expert"
PRODUCT = "product-requirements-expert"
GRADER = "change-grader"


class RecordedRun:
    """A run that records its decisions: the steps its agents and its coordinator take on the ledger.

    A refused record, decision or order raises, so a scenario never plays on
    past it. `start` returns the answer: whether an agent may start is what
    some tests ask.
    """

    def __init__(self, ledger: Ledger) -> None:
        self.ledger = ledger

    def record(self, record_type, req_id, **fields):
        raw = {"type": record_type, "req_id": req_id, "author": "tester", **fields}
        self._land(self.ledger.append(raw))

    def decide(self, req_id):
        return self.ledger.route("--record", "--req-id", req_id)

    def start(self, author, req_id):
        """Append an agent's dispatch-start and return what the engine answered."""
        return self.ledger.append(
            {
                "type": "dispatch-start",
                "req_id": req_id,
                "author": author,
                "responding_to": [1],
            }
        )

    def order(self, agent, req_id):
        """Record the coordinator's order of one agent for a requirement, off the table."""
        order = ("--req-id", req_id, "--next", agent)
        why = ("--reason", "the coordinator orders it")
        self._land(self.ledger.run_on_log("route-override", *order, *why))

    def records(self):
        return [json.loads(line) for line in self.ledger.log_lines()]

    def resumes(self):
        """Return the req_id of every recorded refactor-resume decision, in ledger order."""
        return [
            r["req_id"] for r in self.records() if r.get("rule") == "refactor-resume"
        ]

    def _land(self, answer):
        code, _, err = answer
        if code != 0:
            raise AssertionError(f"the engine refused the record: {err}")


def a_recorded_run(test: unittest.TestCase) -> RecordedRun:
    """Return a run on an empty ledger, with the grading child answered as passed.

    The grading child is a process boundary these routing scenarios do not
    exercise: every coverage check it asks for is answered as passed.
    """
    passed = subprocess.CompletedProcess([], 0, stdout="", stderr="")
    spawn = subprocess.run

    def answer(argv, **kwargs):
        return passed if "coverage-check" in argv else spawn(argv, **kwargs)

    child = unittest.mock.patch.object(subprocess, "run", side_effect=answer)
    child.start()
    test.addCleanup(child.stop)
    return RecordedRun(a_routed_ledger(test))


class RefactorResumeRecorded(unittest.TestCase):
    """A refactor sibling that completes hands the designer back to the original requirement, in a run that records its decisions."""

    ORIGINAL = "REQ-AA-001"
    SIBLING = "REQ-BB-001"

    def setUp(self):
        self.recorded = a_recorded_run(self)

    def a_completed_sibling(self):
        original, sibling = self.ORIGINAL, self.SIBLING
        self.recorded.record("intake-decision", original, author="human")
        self.recorded.record("prd-entry", original, author=PRODUCT)
        self.recorded.decide(original)
        self.assertEqual(self.recorded.start(DESIGNER, original)[0], 0)
        self.recorded.record(
            "design-block", original, author=DESIGNER, verdict="refactor-first"
        )
        self.recorded.record("prd-entry", sibling, author=DESIGNER)
        self.recorded.decide(original)
        self.recorded.decide(sibling)
        self.recorded.order(IMPLEMENTER, sibling)
        self.assertEqual(self.recorded.start(IMPLEMENTER, sibling)[0], 0)
        self.recorded.record("build-pass", sibling, author=IMPLEMENTER)
        self.recorded.decide(sibling)
        for reviewer in FLOOR:
            self.assertEqual(self.recorded.start(reviewer, sibling)[0], 0)
            self.recorded.record(
                "review-feedback",
                sibling,
                author=reviewer,
                verdict="approved",
                findings=[],
            )
        self.recorded.decide(sibling)
        self.assertEqual(self.recorded.start(GRADER, sibling)[0], 0)
        self.recorded.record("grader-verdict", sibling, author=GRADER, verdict="skim")

    def test_the_designer_may_start_under_the_original_requirement(self):
        self.a_completed_sibling()

        resume = self.recorded.decide(self.SIBLING)
        code, _, err = self.recorded.start(DESIGNER, self.ORIGINAL)

        self.assertEqual(resume["rule"], "refactor-resume")
        self.assertEqual(resume["context"]["original_req_id"], self.ORIGINAL)
        self.assertEqual(code, 0, err)

    def test_a_plain_route_after_the_resume_still_names_the_designer(self):
        self.a_completed_sibling()
        self.recorded.decide(self.SIBLING)

        again = self.recorded.ledger.route("--record")
        code, _, err = self.recorded.start(DESIGNER, self.ORIGINAL)

        self.assertEqual(
            (again["rule"], again["req_id"]), ("refactor-resume", self.ORIGINAL)
        )
        self.assertEqual(again["next"], [DESIGNER])
        self.assertEqual(code, 0, err)

    def test_the_originals_own_routing_resumes_once_the_sibling_closed(self):
        self.a_completed_sibling()

        resume = self.recorded.decide(self.ORIGINAL)
        code, _, err = self.recorded.start(DESIGNER, self.ORIGINAL)

        self.assertEqual(resume["rule"], "refactor-resume")
        self.assertEqual(resume["context"]["refactor_req_id"], self.SIBLING)
        self.assertEqual(code, 0, err)

    def test_the_resume_is_recorded_under_the_original_alone(self):
        self.a_completed_sibling()

        self.recorded.decide(self.SIBLING)
        self.recorded.decide(self.SIBLING)

        self.assertEqual(self.recorded.resumes(), [self.ORIGINAL, self.ORIGINAL])

    def test_a_designer_that_stays_silent_halts_the_original_not_the_sibling(self):
        self.a_completed_sibling()
        for _ in range(SILENT_REPEATS):
            self.recorded.decide(self.SIBLING)

        halted = self.recorded.decide(self.SIBLING)

        self.assertEqual(
            (halted["rule"], halted["req_id"]), ("dispatch-silent", self.ORIGINAL)
        )

    def test_the_original_waits_while_its_sibling_is_in_review(self):
        self.a_completed_sibling()
        self.recorded.record("build-pass", self.SIBLING, author=IMPLEMENTER)

        waiting = self.recorded.decide(self.ORIGINAL)

        self.assertEqual(waiting["rule"], "refactor-first")

    def test_the_sibling_closes_once_the_original_is_re_triaged(self):
        self.a_completed_sibling()
        self.recorded.decide(self.SIBLING)
        self.assertEqual(self.recorded.start(DESIGNER, self.ORIGINAL)[0], 0)
        self.recorded.record(
            "design-block", self.ORIGINAL, author=DESIGNER, verdict="covered"
        )

        closed = self.recorded.decide(self.SIBLING)
        original = self.recorded.decide(self.ORIGINAL)

        self.assertEqual(closed["rule"], "feature-complete")
        self.assertEqual(original["rule"], "design-approved")

    def test_the_resume_names_the_designer_under_no_other_requirement(self):
        self.a_completed_sibling()
        self.recorded.record("intake-decision", "REQ-CC-001", author="human")
        self.recorded.ledger.route("--record", "--req-id", "REQ-CC-001")

        self.recorded.decide(self.SIBLING)
        code, _, _ = self.recorded.start(DESIGNER, "REQ-CC-001")

        self.assertEqual(code, 1)


REFACTOR_FIRST = "refactor-first"
COVERED = "covered"
# The designer starts and writes nothing.
SILENT = None
# More decisions than any scripted run needs: a run still going past it is looping.
STEP_BUDGET = 60
AN_ORIGINAL = "REQ-AA-001"
ANOTHER_ORIGINAL = "REQ-CC-001"
AN_UNRELATED_REQUIREMENT = "REQ-UU-001"
A_BUG_FIX = "REQ-FF-001"
FIRST_RETRY = 1
FIRST_OF_TWO_SLICES = {"index": 1, "of": 2}
THE_FIRST_REFACTOR = "REQ-RA-001"
THE_SECOND_REFACTOR = "REQ-RB-001"
THE_THIRD_REFACTOR = "REQ-RC-001"
GRADING_OFF = "[harness]\nauto_grade = false\n"


class RefactorFirstFlow(unittest.TestCase):
    """Whole refactor-first runs through the recording engine: a script of designer verdicts plays the agents.

    Each run follows every decision the engine records until each original
    requirement ends. A run that passes the step budget, repeats a decision
    with no new record between, or lets a requirement leave its wait while
    its own refactor is unfinished fails.
    """

    def setUp(self):
        self.recorded = a_recorded_run(self)
        self.verdicts = {}
        self.refactor_of = {}
        self.minted = 0
        self.steps = 0
        self.entry_first = False
        self.held_entries = None
        self.refactor_plan = None
        self.latest = None

    def peek(self, req_id):
        """Return the requirement's decision without recording it."""
        return self.recorded.ledger.route("--req-id", req_id)

    def open(self, req_id):
        """Record the human's intake of a requirement and return its lane."""
        self.recorded.record("intake-decision", req_id, author="human")
        return [req_id]

    def play(self, agent, req_id):
        """Append what one dispatched agent writes for the requirement."""
        self.assertEqual(self.recorded.start(agent, req_id)[0], 0)
        if agent == DESIGNER:
            self.triage(req_id)
        elif agent == PRODUCT:
            self.recorded.record("prd-entry", req_id, author=agent)
        elif agent == GRADER:
            self.recorded.record("grader-verdict", req_id, author=agent, verdict="skim")
        elif agent in FLOOR:
            self.recorded.record(
                "review-feedback", req_id, author=agent, verdict="approved", findings=[]
            )
        else:
            self.recorded.record("build-pass", req_id, author=agent)

    def triage(self, req_id):
        """Write the designer's next scripted verdict, with the sibling entry a refactor-first verdict carries."""
        verdict = self.verdicts[req_id].pop(0)
        if verdict is SILENT:
            return
        earlier = [
            line
            for line, raw in enumerate(self.recorded.records(), 1)
            if raw["type"] == "design-block" and raw["req_id"] == req_id
        ]
        supersedes = {"supersedes_record_at": earlier[-1]} if earlier else {}
        block = {"author": DESIGNER, "verdict": verdict, **supersedes}
        if verdict != REFACTOR_FIRST:
            self.recorded.record("design-block", req_id, **block)
            return
        self.minted += 1
        sibling = f"REQ-R{chr(ord('A') + self.minted - 1)}-001"
        self.refactor_of[req_id] = sibling
        plan = {"slice_of": self.refactor_plan} if self.refactor_plan else {}
        entry = {"author": DESIGNER, **plan}
        if self.held_entries is not None:
            self.recorded.record("design-block", req_id, **block)
            self.held_entries.append(sibling)
        elif self.entry_first:
            self.recorded.record("prd-entry", sibling, **entry)
            self.recorded.record("design-block", req_id, **block)
        else:
            self.recorded.record("design-block", req_id, **block)
            self.recorded.record("prd-entry", sibling, **entry)

    def order_the_refactor(self, lane):
        """Play the coordinator on a refactor-first escalation: the sibling's first agent is ordered off the table."""
        sibling = self.refactor_of[lane[-1]]
        lane.append(sibling)
        self.recorded.decide(sibling)
        agent = DESIGNER if self.verdicts.get(sibling) else IMPLEMENTER
        self.recorded.order(agent, sibling)
        self.play(agent, sibling)

    def step(self, lane, *, holds_the_wait=True):
        """Record the next decision of the lane's open slice and play it; return the decision when it ends the lane."""
        self.steps += 1
        if self.steps > STEP_BUDGET:
            self.fail(f"no end within {STEP_BUDGET} decisions; latest {self.latest}")
        if holds_the_wait:
            self.assert_the_waits_hold(lane)
        decision = self.recorded.decide(lane[-1])
        agent_records = sum(
            1 for raw in self.recorded.records() if raw["type"] != "route-decision"
        )
        seen = (decision["req_id"], decision["rule"], agent_records)
        self.assertNotEqual(seen, self.latest, "the same decision with no new record")
        self.latest = seen
        self.assertIn(
            decision["req_id"], lane, f"a decision outside the lane: {decision}"
        )
        while lane[-1] != decision["req_id"]:
            lane.pop()
        if decision["decision"] == "dispatch":
            for agent in decision["next"]:
                self.play(agent, decision["req_id"])
        elif decision["rule"] == REFACTOR_FIRST:
            self.order_the_refactor(lane)
        else:
            lane.pop()
            return None if lane else decision
        return None

    def assert_the_waits_hold(self, lane):
        """Assert each waiting requirement of the lane answers with its wait, or with the resume its own refactor earned."""
        for waiting, refactor in itertools.pairwise(lane):
            decision = self.peek(waiting)
            earned = decision.get("context", {}).get("refactor_req_id") == refactor
            self.assertTrue(
                decision["rule"] == REFACTOR_FIRST
                or (decision["rule"] == "refactor-resume" and earned),
                f"{waiting} left its wait on {refactor}: {decision}",
            )

    def built(self):
        """Return the requirement of every build-pass, in ledger order."""
        return [
            raw["req_id"]
            for raw in self.recorded.records()
            if raw["type"] == "build-pass"
        ]

    def run_until_waiting(self, lane):
        """Play the lane until the coordinator has ordered its first refactor."""
        while len(lane) == 1:
            self.step(lane)

    def run_until_the_verdict(self, lane):
        """Play the lane until the designer has entered its refactor, the coordinator still to order it."""
        while lane[0] not in self.refactor_of:
            self.step(lane)
        return self.refactor_of[lane[0]]

    def run_until_graded(self, lane):
        """Play the lane until its first slice to be graded has its verdict."""
        while "grader-verdict" not in [raw["type"] for raw in self.recorded.records()]:
            self.step(lane)

    def run_to_the_end(self, *lanes, holds_the_wait=True):
        """Play the lanes in turn until each ends; return the rule that ended each original."""
        ended = {}
        open_lanes = [lane for lane in lanes if lane]
        while open_lanes:
            lane = open_lanes.pop(0)
            original = lane[0]
            last = self.step(lane, holds_the_wait=holds_the_wait)
            if last is None:
                open_lanes.append(lane)
            else:
                ended[original] = last["rule"]
        return ended

    def test_one_refactor_then_the_original_is_built_to_completion(self):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(self.built(), [THE_FIRST_REFACTOR, AN_ORIGINAL])
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_a_verdict_emitted_again_before_the_refactor_closes_still_completes(self):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}
        lane = self.open(AN_ORIGINAL)
        self.run_until_waiting(lane)
        the_refactor_under_way = self.refactor_of[AN_ORIGINAL]
        self.recorded.order(DESIGNER, AN_ORIGINAL)
        self.verdicts[AN_ORIGINAL].insert(0, REFACTOR_FIRST)

        self.play(DESIGNER, AN_ORIGINAL)
        self.refactor_of[AN_ORIGINAL] = the_refactor_under_way
        ended = self.run_to_the_end(lane)

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_a_second_refactor_ordered_after_the_first_closed_completes(self):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, REFACTOR_FIRST, COVERED]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(
            self.built(), [THE_FIRST_REFACTOR, THE_SECOND_REFACTOR, AN_ORIGINAL]
        )
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL] * 2)

    def test_three_refactors_in_a_row_complete(self):
        self.verdicts = {AN_ORIGINAL: [*[REFACTOR_FIRST] * 3, COVERED]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(
            self.built(),
            [THE_FIRST_REFACTOR, THE_SECOND_REFACTOR, THE_THIRD_REFACTOR, AN_ORIGINAL],
        )
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL] * 3)

    def test_two_waiting_requirements_each_resume_on_their_own_refactor(self):
        self.verdicts = {
            AN_ORIGINAL: [REFACTOR_FIRST, COVERED],
            ANOTHER_ORIGINAL: [REFACTOR_FIRST, COVERED],
        }

        ended = self.run_to_the_end(self.open(AN_ORIGINAL), self.open(ANOTHER_ORIGINAL))

        self.assertEqual(
            ended,
            {AN_ORIGINAL: "feature-complete", ANOTHER_ORIGINAL: "feature-complete"},
        )
        self.assertEqual(
            sorted(self.recorded.resumes()), [AN_ORIGINAL, ANOTHER_ORIGINAL]
        )

    def test_a_refactor_that_needs_a_refactor_of_its_own_holds_the_original(self):
        self.verdicts = {
            AN_ORIGINAL: [REFACTOR_FIRST, COVERED],
            THE_FIRST_REFACTOR: [REFACTOR_FIRST, COVERED],
        }

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(
            self.built(), [THE_SECOND_REFACTOR, THE_FIRST_REFACTOR, AN_ORIGINAL]
        )
        self.assertEqual(self.recorded.resumes(), [THE_FIRST_REFACTOR, AN_ORIGINAL])

    def test_an_unrelated_requirement_completes_beside_the_wait_and_resumes_nothing(
        self,
    ):
        self.verdicts = {
            AN_ORIGINAL: [REFACTOR_FIRST, COVERED],
            AN_UNRELATED_REQUIREMENT: [COVERED],
        }
        waiting = self.open(AN_ORIGINAL)
        self.run_until_waiting(waiting)

        unrelated = self.run_to_the_end(self.open(AN_UNRELATED_REQUIREMENT))
        still_waiting = self.peek(AN_ORIGINAL)
        ended = self.run_to_the_end(waiting)

        self.assertEqual(unrelated, {AN_UNRELATED_REQUIREMENT: "feature-complete"})
        self.assertEqual(still_waiting["rule"], REFACTOR_FIRST)
        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_a_slice_the_implementer_opened_beside_the_wait_completes_and_resumes_nothing(
        self,
    ):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}
        waiting = self.open(AN_ORIGINAL)
        self.run_until_waiting(waiting)

        self.play(IMPLEMENTER, A_BUG_FIX)
        beside = self.run_to_the_end([A_BUG_FIX])
        still_waiting = self.peek(AN_ORIGINAL)
        ended = self.run_to_the_end(waiting)

        self.assertEqual(beside, {A_BUG_FIX: "feature-complete"})
        self.assertEqual(still_waiting["rule"], REFACTOR_FIRST)
        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_an_implementer_that_stalls_inside_a_refactor_is_handed_to_the_operator(
        self,
    ):
        # Known limit: a refactor slice has no design-block, so the stall reads as one before the design.
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}
        refactor = self.run_until_the_verdict(self.open(AN_ORIGINAL))
        self.recorded.order(IMPLEMENTER, refactor)

        self.assertEqual(self.recorded.start(IMPLEMENTER, refactor)[0], 0)
        stalled = self.recorded.decide(refactor)

        self.assertEqual(
            (stalled["decision"], stalled["rule"]),
            ("escalate", "truncation-before-design"),
        )

    def test_a_build_that_fails_inside_a_refactor_is_handed_to_the_operator(self):
        # Known limit: a refactor slice has no design-block, so no retry has a design to build on.
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}
        refactor = self.run_until_the_verdict(self.open(AN_ORIGINAL))
        self.recorded.order(IMPLEMENTER, refactor)
        self.assertEqual(self.recorded.start(IMPLEMENTER, refactor)[0], 0)

        self.recorded.record(
            "build-failure", refactor, author=IMPLEMENTER, retry=FIRST_RETRY
        )
        failed = self.recorded.decide(refactor)

        self.assertEqual(
            (failed["decision"], failed["rule"]),
            ("escalate", "failure-without-design"),
        )

    def test_a_refactor_split_in_two_resumes_the_original_after_its_first_slice(self):
        # Known limit: the second slice is still open when the original resumes.
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}
        self.refactor_plan = FIRST_OF_TWO_SLICES
        lane = self.open(AN_ORIGINAL)

        self.run_until_graded(lane)
        after_the_first_slice = self.peek(AN_ORIGINAL)

        self.assertEqual(after_the_first_slice["rule"], "refactor-resume")

    def test_a_new_entry_on_a_waiting_requirement_sends_it_back_to_triage(self):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, REFACTOR_FIRST, COVERED]}
        lane = self.open(AN_ORIGINAL)
        self.run_until_waiting(lane)
        self.recorded.order(PRODUCT, AN_ORIGINAL)

        self.play(PRODUCT, AN_ORIGINAL)
        re_entered = self.peek(AN_ORIGINAL)
        ended = self.run_to_the_end(lane, holds_the_wait=False)

        self.assertEqual(
            (re_entered["rule"], re_entered["next"]), ("prd-approved", [DESIGNER])
        )
        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(
            self.built(), [THE_FIRST_REFACTOR, THE_SECOND_REFACTOR, AN_ORIGINAL]
        )
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_with_grading_off_the_rosters_approval_closes_the_refactor(self):
        self.recorded.ledger.layout.write_text(GRADING_OFF, encoding="utf-8")
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, COVERED]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])
        self.assertNotIn(
            "grader-verdict", [raw["type"] for raw in self.recorded.records()]
        )

    def test_a_designer_silent_after_the_resume_halts_the_original(self):
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, *[SILENT] * STEP_BUDGET]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "expert-stalled"})
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL])

    def test_a_refactor_entered_before_its_verdict_is_built_and_resumes(self):
        self.entry_first = True
        self.verdicts = {AN_ORIGINAL: [REFACTOR_FIRST, REFACTOR_FIRST, COVERED]}

        ended = self.run_to_the_end(self.open(AN_ORIGINAL))

        self.assertEqual(ended, {AN_ORIGINAL: "feature-complete"})
        self.assertEqual(
            self.built(), [THE_FIRST_REFACTOR, THE_SECOND_REFACTOR, AN_ORIGINAL]
        )
        self.assertEqual(self.recorded.resumes(), [AN_ORIGINAL] * 2)

    def assert_the_later_wait_resumes_on(self, refactor):
        """Require a closed refactor to resume the requirement that began to wait last."""
        earlier, later = self.peek(AN_ORIGINAL), self.peek(ANOTHER_ORIGINAL)
        self.assertEqual(earlier["rule"], REFACTOR_FIRST)
        self.assertEqual(later["rule"], "refactor-resume")
        self.assertEqual(later["context"]["refactor_req_id"], refactor)

    def test_a_second_refactor_opened_while_another_requirement_waits_goes_to_the_later_wait(
        self,
    ):
        # Known limit: with two requirements waiting, line order alone says whose refactor a new slice is.
        self.verdicts = {
            AN_ORIGINAL: [REFACTOR_FIRST, COVERED],
            ANOTHER_ORIGINAL: [REFACTOR_FIRST, COVERED],
        }
        lane = self.open(AN_ORIGINAL)
        self.run_until_waiting(lane)
        self.run_until_waiting(self.open(ANOTHER_ORIGINAL))
        self.recorded.order(DESIGNER, AN_ORIGINAL)
        self.verdicts[AN_ORIGINAL].insert(0, REFACTOR_FIRST)

        self.play(DESIGNER, AN_ORIGINAL)
        lane.pop()
        self.order_the_refactor(lane)
        self.run_until_graded(lane)

        self.assert_the_later_wait_resumes_on(lane[-1])

    def test_the_first_of_two_refactors_entered_after_both_verdicts_goes_to_the_later_wait(
        self,
    ):
        # Known limit: both entries follow both verdicts, so line order gives the first one away.
        self.verdicts = {
            AN_ORIGINAL: [REFACTOR_FIRST, COVERED],
            ANOTHER_ORIGINAL: [REFACTOR_FIRST, COVERED],
        }
        self.held_entries = []
        lanes = [self.open(AN_ORIGINAL), self.open(ANOTHER_ORIGINAL)]
        for lane in (*lanes, *lanes):
            self.step(lane)

        for sibling in self.held_entries:
            self.recorded.record("prd-entry", sibling, author=DESIGNER)
        self.run_until_graded(lanes[0])

        self.assert_the_later_wait_resumes_on(lanes[0][-1])
