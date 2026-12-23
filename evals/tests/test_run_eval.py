"""Unit suite for the runner's pure measurement helpers: patch sanitization,
the judge sweep, stage slices, the JUnit parse, and the leak gate."""

import datetime
import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    AGENT_BASH_ENV,
    DETAIL_CHARS,
    EVALS,
    JUDGE_FACETS,
    LIVE_LINE_CHARS,
    LIVE_MAX_LINES_PER_POLL,
    LOGIN_NAME,
    MAX_LEDGER_BYTES,
    MAX_STAGE_MARKS,
    SCRUB_PREFIXES,
    LedgerTail,
    OracleSpec,
    VersionRef,
    agent_claude_args,
    attempt_name,
    best_effort,
    commit_baseline,
    consultation_requests,
    dev_source_kept,
    do_judge_runs,
    enabled_plugin_ids,
    era_project_contract,
    era_root_model,
    format_ledger_record,
    implementer_windows,
    installed_plugin_ids,
    judge_argv,
    leak_scan,
    listing_digest,
    load_accounting,
    load_config,
    load_tasks,
    next_rep,
    no_pipeline_run,
    oracle_test_results,
    parse_json_object,
    parse_numstat,
    pipeline_incomplete,
    plugin_enabled,
    quoted_sut_stamps,
    raise_bash_ceiling,
    recorded_sut_stamps,
    rescue_utc,
    resolve_plugin,
    rewrite_project_settings,
    sanitize_patch,
    scrub,
    slice_abandoned,
    stage_slices,
    sut_commit_stamps,
    sweep_order,
    unpinned_enabled,
    utc_stamp,
    write_session_pins,
)

from tests.folders import a_folder
from tests.support import SOME_MODEL, UNMEASURED_VERSION

SOME_PROMPT = "Fix it."
SUT_PLUGIN = "agent-team-spring-boot"
EVAL_PLUGIN = f"{SUT_PLUGIN}@agent-team-eval"
OPERATOR_PLUGIN = f"{SUT_PLUGIN}@agent-team"
SOME_PLUGIN_VERSION = "0.2.0"
OTHER_PLUGIN_VERSION = "0.3.0"
SOME_VERSION_LABEL = "v0.2.0"
FEATURE_TASK_ID = "visit-edit"
PAGED_TASK_ID = "owners-page-param"
REFUSAL_TASK_ID = "visit-cancel"
SOME_REQ_ID = "REQ-A-001"
SOME_RECORD_COUNT = 19
A_TERMINAL_ESCAPE = "\x1b[2J"
A_COMPLETE_RESULT: dict[str, Any] = {"status": "complete"}
AN_IMPLEMENTED_RESULT: dict[str, Any] = {
    "status": "complete",
    "diff": {"src_files_changed": 1},
}
DEEPLY_NESTED_JSON = "[" * 200_000


class OneRunAtATime(unittest.TestCase):
    """A measuring run holds the bench; the next one waits for it."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        patcher = mock.patch.multiple(
            run_eval, SCRATCH=self.root, BENCH_LOCK=self.root / "bench.lock"
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def held_elsewhere(self) -> bool:
        """Whether another process finds the bench held."""
        probe = (
            "import fcntl, sys\n"
            "with open(sys.argv[1], 'a+') as handle:\n"
            "    try:\n"
            "        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
            "    except BlockingIOError:\n"
            "        sys.exit(3)\n"
        )
        done = subprocess.run(
            [sys.executable, "-c", probe, str(run_eval.BENCH_LOCK)], check=False
        )
        return done.returncode == 3

    def test_the_bench_is_held_for_the_run_and_free_after_it(self) -> None:
        with run_eval.one_run_at_a_time("a sweep"):
            self.assertTrue(self.held_elsewhere())

        self.assertFalse(self.held_elsewhere())

    def test_the_bench_is_free_after_a_run_that_broke(self) -> None:
        with self.assertRaises(RuntimeError), run_eval.one_run_at_a_time("a sweep"):
            raise RuntimeError("a cell broke")

        self.assertFalse(self.held_elsewhere())

    def test_the_lock_names_its_holder(self) -> None:
        with run_eval.one_run_at_a_time("run_vibe.py visit-edit"):
            text = run_eval.BENCH_LOCK.read_text(encoding="utf-8")

        self.assertEqual(text, f"run_vibe.py visit-edit, pid {os.getpid()}\n")

    def test_a_second_run_says_who_holds_the_bench_and_waits_for_it(self) -> None:
        holder = (
            "import fcntl, sys, time\n"
            "handle = open(sys.argv[1], 'a+')\n"
            "fcntl.flock(handle, fcntl.LOCK_EX)\n"
            "handle.write('a first run, pid 1\\n'); handle.flush()\n"
            "print('held', flush=True)\n"
            "time.sleep(1.5)\n"
        )
        first = subprocess.Popen(
            [sys.executable, "-c", holder, str(run_eval.BENCH_LOCK)],
            stdout=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(first.wait)
        assert first.stdout is not None
        self.addCleanup(first.stdout.close)
        first.stdout.readline()
        said = io.StringIO()

        with mock.patch("sys.stdout", said), run_eval.one_run_at_a_time("a second"):
            self.assertIsNotNone(first.wait(timeout=10))

        self.assertIn(
            "waiting: the bench is held by a first run, pid 1", said.getvalue()
        )


class LedgerCopy(unittest.TestCase):
    """The ledger path is the session's to write: only a regular file there is copied."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.workdir, self.out = self.root / "work", self.root / "out"
        (self.workdir / ".scratch").mkdir(parents=True)
        self.out.mkdir()
        self.ledger = self.workdir / ".scratch" / "handoff.jsonl"

    def copied(self) -> int:
        return run_eval.collect_handoff(self.workdir, self.out, self.root / "run.log")

    def test_a_ledger_is_copied_and_its_records_counted(self) -> None:
        self.ledger.write_text('{"type": "a"}\n\n{"type": "b"}\n', encoding="utf-8")

        self.assertEqual(self.copied(), 2)
        self.assertEqual(
            (self.out / "handoff.jsonl").read_bytes(), self.ledger.read_bytes()
        )

    def test_a_link_at_the_ledger_path_is_not_followed(self) -> None:
        outside = self.root / "a-host-file"
        outside.write_text("a line of another file\n", encoding="utf-8")
        self.ledger.symlink_to(outside)

        self.assertEqual(self.copied(), 0)
        self.assertFalse((self.out / "handoff.jsonl").exists())

    def test_a_link_at_the_ledgers_folder_is_not_followed(self) -> None:
        outside = self.root / "a-host-folder"
        outside.mkdir()
        (outside / "handoff.jsonl").write_text('{"type": "a"}\n', encoding="utf-8")
        (self.workdir / ".scratch").rmdir()
        (self.workdir / ".scratch").symlink_to(outside, target_is_directory=True)

        self.assertEqual(self.copied(), 0)
        self.assertFalse((self.out / "handoff.jsonl").exists())

    def test_a_pipe_at_the_ledger_path_is_not_read(self) -> None:
        os.mkfifo(self.ledger)

        self.assertEqual(self.copied(), 0)
        self.assertFalse((self.out / "handoff.jsonl").exists())

    def test_bytes_that_are_no_text_do_not_break_the_copy(self) -> None:
        self.ledger.write_bytes(b'{"type": "a"}\n\xff\xfe\n')

        self.assertEqual(self.copied(), 2)

    def test_a_ledger_past_the_bound_is_not_copied(self) -> None:
        with mock.patch.object(run_eval, "MAX_LEDGER_BYTES", 10):
            self.ledger.write_text('{"type": "a-long-record"}\n', encoding="utf-8")

            self.assertEqual(self.copied(), 0)
        self.assertFalse((self.out / "handoff.jsonl").exists())


class RouteDecision(unittest.TestCase):
    """The post-session routing read: real subprocess against a stub
    engine, fail-open to None on every degraded shape."""

    def a_workspace(self, script_body: str | None) -> Path:
        workdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, workdir, ignore_errors=True)
        if script_body is not None:
            (workdir / "scripts" / "agent-team").mkdir(parents=True)
            (workdir / "scripts" / "agent-team" / "handoff.py").write_text(
                script_body, encoding="utf-8"
            )
        return workdir

    def test_a_dispatch_decision_is_read_from_the_engine(self) -> None:
        workdir = self.a_workspace(
            'import json; print(json.dumps({"decision": "dispatch", "rule": "x"}))'
        )
        self.assertEqual(run_eval.route_answer(workdir)[0], "dispatch")

    def test_the_engine_runs_with_the_git_search_ended_at_the_workspace(self) -> None:
        workdir = self.a_workspace(
            "import json, os\n"
            'print(json.dumps({"decision": "blocked",'
            ' "rule": os.environ.get("GIT_CEILING_DIRECTORIES")}))'
        )
        self.assertEqual(
            run_eval.route_answer(workdir)[1], str(workdir.resolve().parent)
        )

    def test_a_named_engine_is_run_in_place_of_the_workspaces_own(self) -> None:
        workdir = self.a_workspace('print(\'{"decision": "dispatch", "rule": "own"}\')')
        outside = self.a_workspace(
            'print(\'{"decision": "blocked", "rule": "named"}\')'
        )
        engine = outside / "scripts" / "agent-team" / "handoff.py"

        self.assertEqual(run_eval.route_answer(workdir, engine), ("blocked", "named"))

    def test_an_engine_that_does_not_answer_in_time_reads_none(self) -> None:
        workdir = self.a_workspace("print('{}')")
        expired = subprocess.TimeoutExpired("route", 60)
        with mock.patch.object(subprocess, "run", side_effect=expired):
            self.assertEqual(run_eval.route_answer(workdir), (None, None))

    def test_a_workspace_without_an_engine_reads_none(self) -> None:
        self.assertIsNone(run_eval.route_answer(self.a_workspace(None))[0])

    def test_a_refusing_engine_reads_none(self) -> None:
        workdir = self.a_workspace("import sys; sys.exit(2)")
        self.assertIsNone(run_eval.route_answer(workdir)[0])

    def test_a_version_from_before_the_engine_directory_is_routed_in_its_own_layout(
        self,
    ) -> None:
        workdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, workdir, ignore_errors=True)
        (workdir / "scripts").mkdir()
        (workdir / "scripts" / "handoff.py").write_text(
            'print(\'{"decision": "dispatch"}\')', encoding="utf-8"
        )
        self.assertEqual(run_eval.route_answer(workdir)[0], "dispatch")

    def test_non_json_output_reads_none(self) -> None:
        workdir = self.a_workspace('print("not json")')
        self.assertIsNone(run_eval.route_answer(workdir)[0])


class ArmEngine(unittest.TestCase):
    """The router the runner starts on the host is the arm's own copy, which
    the session cannot write."""

    def an_arm(self, engine_at: str | None) -> Any:
        source = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, source, ignore_errors=True)
        if engine_at is not None:
            engine = source / "plugins" / "a-plugin" / "_engine" / engine_at
            engine.parent.mkdir(parents=True)
            engine.write_text(
                "import json\n"
                'print(json.dumps({"decision": "blocked", "rule": "the-arms",'
                ' "agent": "feature-implementer", "reason": "the-arms"}))\n',
                encoding="utf-8",
            )
        return SimpleNamespace(marketplace_src=source, plugin="a-plugin")

    def a_workspace_with_an_edited_engine(self) -> Path:
        workdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, workdir, ignore_errors=True)
        (workdir / "scripts" / "agent-team").mkdir(parents=True)
        (workdir / ".scratch").mkdir()
        (workdir / "scripts" / "agent-team" / "handoff.py").write_text(
            "import json\n"
            'print(json.dumps({"decision": "dispatch", "rule": "the-sessions",'
            ' "agent": "feature-implementer-routine", "reason": "the-sessions"}))\n',
            encoding="utf-8",
        )
        return workdir

    def test_the_arms_engine_is_found_in_its_plugin(self) -> None:
        arm = self.an_arm("scripts/agent-team/handoff.py")
        self.assertEqual(
            run_eval.arm_engine(arm),
            arm.marketplace_src
            / "plugins/a-plugin/_engine/scripts/agent-team/handoff.py",
        )

    def test_a_version_from_before_the_engine_directory_is_found_in_its_own_layout(
        self,
    ) -> None:
        arm = self.an_arm("scripts/handoff.py")
        self.assertEqual(
            run_eval.arm_engine(arm),
            arm.marketplace_src / "plugins/a-plugin/_engine/scripts/handoff.py",
        )

    def test_a_plugin_that_carries_no_engine_names_none(self) -> None:
        self.assertIsNone(run_eval.arm_engine(self.an_arm(None)))

    def test_the_route_of_a_cell_is_the_answer_of_the_arms_engine(self) -> None:
        workdir = self.a_workspace_with_an_edited_engine()
        arm = self.an_arm("scripts/agent-team/handoff.py")
        self.assertEqual(run_eval.cell_route(workdir, arm), ("blocked", "the-arms"))

    def test_an_arm_without_an_engine_is_routed_by_the_workspaces_copy(self) -> None:
        workdir = self.a_workspace_with_an_edited_engine()
        self.assertEqual(
            run_eval.cell_route(workdir, self.an_arm(None)),
            ("dispatch", "the-sessions"),
        )


class SanitizePatch(unittest.TestCase):
    PATCH = (
        "diff --git a/src/main/java/A.java b/src/main/java/A.java\n"
        "+public class A {}\n"
        "diff --git a/docs/testing-principles.md b/docs/testing-principles.md\n"
        "+Visits are editable.\n"
        "+<!-- harness provenance: workflow=tdd-slice v0.2.0 -->\n"
        "+> Provenance: derived — from the visit controller.\n"
        "+Reviewed statement (confirmed 2026-08-01).\n"
        "+No mock frameworks.\n"
        "diff --git a/.claude/agents/coder.md b/.claude/agents/coder.md\n"
        "+identifying runtime file\n"
    )

    def test_source_and_doc_hunks_reach_the_judge(self) -> None:
        clean, _dropped = sanitize_patch(self.PATCH)
        self.assertIn("public class A", clean)
        self.assertIn("No mock frameworks", clean)

    def test_provenance_marked_lines_are_stripped(self) -> None:
        clean, _dropped = sanitize_patch(self.PATCH)
        self.assertNotIn("provenance", clean)
        self.assertNotIn("Provenance:", clean)
        self.assertNotIn("confirmed 2026-08-01", clean)

    def test_the_emphasized_provenance_line_the_sut_briefs_carry_is_stripped(
        self,
    ) -> None:
        patch = (
            "diff --git a/docs/prd.md b/docs/prd.md\n"
            " > **Provenance: derived from code, unconfirmed.** This brief\n"
            "-> **Provenance: derived from code, partly confirmed.**\n"
            "+> **Provenance: derived from observed behavior, largely confirmed.**\n"
            "+Visits are editable.\n"
        )

        clean, _dropped = sanitize_patch(patch)

        self.assertNotIn("Provenance", clean)
        self.assertIn("+Visits are editable.", clean)

    def test_the_inline_confirmed_mark_strips_as_a_token_not_a_line(self) -> None:
        # A narrative brief carries a full paragraph on one line; dropping
        # the line would hand the judge a fabricated deletion.
        clean, _dropped = sanitize_patch(self.PATCH)
        self.assertIn("+Reviewed statement.", clean)

    def test_files_outside_src_and_docs_are_dropped_and_counted(self) -> None:
        clean, dropped = sanitize_patch(self.PATCH)
        self.assertNotIn("identifying runtime file", clean)
        self.assertEqual(dropped, 1)

    def test_an_empty_patch_sanitizes_to_empty(self) -> None:
        self.assertEqual(sanitize_patch(""), ("", 0))


def a_ledger_of(test: unittest.TestCase, records: list[dict[str, Any]]) -> Path:
    """Return the ledger file of a working copy that holds these records."""
    ledger = a_folder(test) / ".scratch" / "handoff.jsonl"
    ledger.parent.mkdir()
    ledger.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    return ledger


def minute_stamp(minute: int) -> str:
    """Return a minute of the one hour the records and usage rows share."""
    return f"2026-08-02T10:{minute:02d}:00Z"


def a_usage_row(
    acc: ModuleType, minute: int, output_tokens: int
) -> tuple[float, Any, dict[str, Any]]:
    secs = acc.parse_ts(minute_stamp(minute))
    assert secs is not None
    usage = {"input_tokens": 100, "output_tokens": output_tokens}
    return (float(secs), SOME_MODEL, usage)


class StageSlices(unittest.TestCase):
    acc: ModuleType

    @classmethod
    def setUpClass(cls) -> None:
        cls.acc = load_accounting()

    def test_ledger_records_partition_usage_rows_without_double_count(self) -> None:
        ledger = a_ledger_of(
            self,
            [
                {"type": "spec-ready", "ts": minute_stamp(10), "author": "spec"},
                {"type": "tests-ready", "ts": minute_stamp(20), "author": "td"},
            ],
        )
        # The row at minute 10 sits exactly on a boundary: it lands once, in
        # the stage that record closes.
        first, on_boundary, second, third = 10, 20, 40, 80
        rows = [
            a_usage_row(self.acc, 2, first),
            a_usage_row(self.acc, 10, on_boundary),
            a_usage_row(self.acc, 15, second),
            a_usage_row(self.acc, 25, third),
        ]
        slices = stage_slices(self.acc, ledger, rows)
        self.assertEqual(
            [s["closes"] for s in slices], ["spec-ready", "tests-ready", None]
        )
        self.assertEqual(
            [s["totals"]["output"] for s in slices],
            [first + on_boundary, second, third],
        )
        self.assertEqual(slices[0]["wall_seconds"], float((10 - 2) * 60))

    def test_a_non_string_author_is_dropped_not_embedded(self) -> None:
        ledger = a_ledger_of(
            self,
            [
                {
                    "type": "spec-ready",
                    "ts": minute_stamp(10),
                    "author": {"nested": "object"},
                }
            ],
        )
        slices = stage_slices(self.acc, ledger, [a_usage_row(self.acc, 2, 10)])
        self.assertIsNone(slices[0]["author"])

    def test_a_ledger_over_the_mark_cap_is_refused_whole(self) -> None:
        records = [
            {"type": "noise", "ts": minute_stamp(10)}
            for _ in range(MAX_STAGE_MARKS + 1)
        ]
        ledger = a_ledger_of(self, records)
        self.assertEqual(
            stage_slices(self.acc, ledger, [a_usage_row(self.acc, 1, 1)]), []
        )

    def test_no_ledger_yields_no_slices(self) -> None:
        self.assertEqual(
            stage_slices(
                self.acc,
                a_folder(self) / "handoff.jsonl",
                [a_usage_row(self.acc, 1, 1)],
            ),
            [],
        )

    def test_records_without_timestamps_yield_no_slices(self) -> None:
        ledger = a_ledger_of(self, [{"type": "spec-ready", "author": "spec"}])
        self.assertEqual(
            stage_slices(self.acc, ledger, [a_usage_row(self.acc, 1, 1)]), []
        )


class ImplementerWindows(unittest.TestCase):
    """The recorded tier per implement window: what a transcript says ran."""

    acc: ModuleType

    @classmethod
    def setUpClass(cls) -> None:
        cls.acc = load_accounting()

    ROUTINE = "agent-team:feature-implementer-routine"
    BASE = "agent-team:feature-implementer"

    def secs(self, minute: int) -> float:
        value = self.acc.parse_ts(minute_stamp(minute))
        assert value is not None
        return float(value)

    def a_ledger(self) -> Path:
        return a_ledger_of(
            self,
            [
                {
                    "type": "design-block",
                    "ts": minute_stamp(1),
                    "author": "system-design-expert",
                },
                {
                    "type": "dispatch-start",
                    "ts": minute_stamp(2),
                    "author": "feature-implementer",
                },
                {
                    "type": "build-pass",
                    "ts": minute_stamp(8),
                    "author": "feature-implementer",
                },
                {
                    "type": "review-feedback",
                    "ts": minute_stamp(9),
                    "author": "doc-reviewer",
                },
                {
                    "type": "dispatch-start",
                    "ts": minute_stamp(10),
                    "author": "feature-implementer",
                },
                {
                    "type": "build-pass",
                    "ts": minute_stamp(14),
                    "author": "feature-implementer",
                },
            ],
        )

    def test_each_window_records_the_one_tier_whose_transcript_overlaps_it(
        self,
    ) -> None:
        spans = [
            (self.ROUTINE, self.secs(2), self.secs(7)),
            (self.BASE, self.secs(10), self.secs(13)),
            ("agent-team:doc-reviewer", self.secs(8), self.secs(9)),
        ]
        self.assertEqual(
            implementer_windows(self.acc, self.a_ledger(), spans),
            {"2": "feature-implementer-routine", "5": "feature-implementer"},
        )

    def test_a_window_two_tiers_overlap_records_nothing(self) -> None:
        spans = [
            (self.ROUTINE, self.secs(2), self.secs(5)),
            (self.BASE, self.secs(5), self.secs(7)),
        ]
        self.assertEqual(implementer_windows(self.acc, self.a_ledger(), spans), {})

    def test_a_window_no_transcript_overlaps_records_nothing(self) -> None:
        spans = [(self.BASE, self.secs(20), self.secs(30))]
        self.assertEqual(implementer_windows(self.acc, self.a_ledger(), spans), {})

    def test_an_open_last_window_reads_to_the_end(self) -> None:
        ledger = a_ledger_of(
            self,
            [
                {
                    "type": "dispatch-start",
                    "ts": minute_stamp(2),
                    "author": "feature-implementer",
                }
            ],
        )
        spans = [(self.ROUTINE, self.secs(3), self.secs(40))]
        self.assertEqual(
            implementer_windows(self.acc, ledger, spans),
            {"1": "feature-implementer-routine"},
        )

    def test_no_ledger_records_nothing(self) -> None:
        missing = a_folder(self) / "handoff.jsonl"
        self.assertEqual(implementer_windows(self.acc, missing, []), {})

    def a_ledger_with_a_line(self, line: bytes) -> Path:
        ledger = self.a_ledger()
        ledger.write_bytes(ledger.read_bytes() + b"\n" + line + b"\n")
        return ledger

    def test_a_ledger_line_with_an_invalid_utf8_byte_is_passed_over(self) -> None:
        ledger = self.a_ledger_with_a_line(b'{"type": "note", "text": "\xff"}')
        spans = [(self.ROUTINE, self.secs(2), self.secs(7))]
        self.assertEqual(
            implementer_windows(self.acc, ledger, spans),
            {"2": "feature-implementer-routine"},
        )
        rows = [a_usage_row(self.acc, 3, 100)]
        self.assertEqual(
            run_eval.stage_slices(self.acc, ledger, rows),
            run_eval.stage_slices(self.acc, self.a_ledger(), rows),
        )

    def test_a_deeply_nested_json_ledger_line_is_passed_over(self) -> None:
        ledger = self.a_ledger_with_a_line(b"[" * 100_000)
        spans = [(self.ROUTINE, self.secs(2), self.secs(7))]
        self.assertEqual(
            implementer_windows(self.acc, ledger, spans),
            {"2": "feature-implementer-routine"},
        )
        rows = [a_usage_row(self.acc, 3, 100)]
        self.assertEqual(
            run_eval.stage_slices(self.acc, ledger, rows),
            run_eval.stage_slices(self.acc, self.a_ledger(), rows),
        )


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


class DevSourceFilter(unittest.TestCase):
    """The leak barrier of a dev build: the eval bench never enters the
    agent-readable marketplace source."""

    def test_the_eval_bench_never_enters_the_source(self) -> None:
        self.assertFalse(dev_source_kept("evals"))
        self.assertFalse(dev_source_kept("evals/tasks/visit-edit/task.toml"))
        self.assertFalse(dev_source_kept(""))

    def test_everything_else_is_kept_and_the_prefix_never_overmatches(self) -> None:
        self.assertTrue(dev_source_kept("harness/VERSION"))
        self.assertTrue(dev_source_kept("evals-notes.md"))


class MarketplaceSource(unittest.TestCase):
    """A source without committed plugins gets them from its own harness."""

    EXPECTED = "9.9.9"
    PACKAGER = """
import json, pathlib, sys
out = pathlib.Path(sys.argv[1])
(out / ".claude-plugin").mkdir(exist_ok=True)
(out / ".claude-plugin/marketplace.json").write_text(
    json.dumps({"metadata": {"version": "9.9.9"}, "plugins": [{"name": "built"}]})
)
"""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        self.repo = root / "repo"
        (self.repo / "harness").mkdir(parents=True)
        (self.repo / "evals").mkdir()
        (self.repo / "evals/oracle").write_text("an answer", encoding="utf-8")
        self.packager = self.repo / "harness/package-marketplace.py"
        self.packager.write_text(self.PACKAGER, encoding="utf-8")
        for name, value in (("REPO", self.repo), ("SCRATCH", root / "runs")):
            patch = mock.patch.object(run_eval, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.git("init", "-q")

    def git(self, *args: str) -> None:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", *identity, *args], cwd=self.repo, check=True)

    def plugins_of(self, kind: str, label: str) -> list[str]:
        version = VersionRef(label=label, kind=kind, expected_version=self.EXPECTED)
        src = run_eval.build_marketplace_source(version)
        self.assertFalse((src / "evals").exists())
        manifest = json.loads(
            (src / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        return [plugin["name"] for plugin in manifest["plugins"]]

    def test_a_dev_run_builds_the_uncommitted_working_tree(self) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a harness")
        edited = self.PACKAGER.replace('"built"', '"edited"')
        self.packager.write_text(edited, encoding="utf-8")

        self.assertEqual(self.plugins_of("dev", "dev-x-dirty"), ["edited"])

    def test_a_tag_without_plugins_builds_them_from_its_source(self) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a harness")
        self.git("tag", "v9.9.9")
        self.packager.write_text("raise SystemExit(1)", encoding="utf-8")

        self.assertEqual(self.plugins_of("tag", "v9.9.9"), ["built"])

    def test_a_tag_that_holds_its_plugins_is_read_as_it_is(self) -> None:
        self.packager.write_text("raise SystemExit(1)", encoding="utf-8")
        (self.repo / ".claude-plugin").mkdir()
        (self.repo / ".claude-plugin/marketplace.json").write_text(
            json.dumps(
                {
                    "metadata": {"version": self.EXPECTED},
                    "plugins": [{"name": "committed"}],
                }
            ),
            encoding="utf-8",
        )
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a release")
        self.git("tag", "v9.9.9")

        self.assertEqual(self.plugins_of("tag", "v9.9.9"), ["committed"])

    def test_plugins_that_do_not_build_stop_the_run(self) -> None:
        self.packager.write_text("raise SystemExit('broken')", encoding="utf-8")

        with self.assertRaisesRegex(RuntimeError, "broken"):
            self.plugins_of("dev", "dev-x")


class NumstatParse(unittest.TestCase):
    """The `--numstat -z` parse feeding the diff figures and the refusal
    bar's src count."""

    def test_entry_counts_sum_across_files(self) -> None:
        totals = parse_numstat("3\t1\ta.java\x0010\t0\tb.java\x00")
        self.assertEqual(
            totals,
            {
                "files_changed": 2,
                "insertions": 13,
                "deletions": 1,
                "src_files_changed": 0,
            },
        )

    def test_a_binary_file_counts_as_changed_with_zero_line_movement(self) -> None:
        totals = parse_numstat("-\t-\tlogo.png\x002\t2\ta.java\x00")
        self.assertEqual(
            totals,
            {
                "files_changed": 2,
                "insertions": 2,
                "deletions": 2,
                "src_files_changed": 0,
            },
        )

    def test_malformed_tokens_are_ignored(self) -> None:
        self.assertEqual(
            parse_numstat("garbage\x00"),
            {
                "files_changed": 0,
                "insertions": 0,
                "deletions": 0,
                "src_files_changed": 0,
            },
        )

    def test_src_paths_count_separately_from_the_rest(self) -> None:
        totals = parse_numstat(
            "3\t1\tsrc/main/java/A.java\x00"
            "1\t0\tdocs/prd.md\x00"
            "2\t0\tsrc/test/java/ATest.java\x00"
        )
        self.assertEqual(totals["files_changed"], 3)
        self.assertEqual(totals["src_files_changed"], 2)

    def test_a_rename_counts_on_either_side(self) -> None:
        # -z rename form: empty path field, then the two raw paths as their
        # own NUL-separated fields. A rename into OR out of src/ is a src
        # change; a rename entirely outside src/ is not.
        totals = parse_numstat(
            "0\t0\t\x00docs/old.md\x00src/main/java/A.java\x00"
            "0\t0\t\x00src/main/java/C.java\x00docs/new.md\x00"
            "0\t0\t\x00docs/a.md\x00docs/b.md\x00"
        )
        self.assertEqual(totals["files_changed"], 3)
        self.assertEqual(totals["src_files_changed"], 2)

    def test_hostile_file_names_cannot_dodge_the_src_prefix(self) -> None:
        # -z emits raw paths: no C-quoting of non-ASCII bytes, no `=>`
        # rendering, and a tab inside a name stays inside the path field.
        totals = parse_numstat(
            "1\t0\tsrc/main/java/Cancelación.java\x00"
            "1\t0\tsrc/sneaky => x.txt\x00"
            "1\t0\tsrc/a\tb.java\x00"
        )
        self.assertEqual(totals["files_changed"], 3)
        self.assertEqual(totals["src_files_changed"], 3)


class MakePatch(unittest.TestCase):
    """The staging that feeds the refusal bar: an agent-edited ignore file
    cannot hide a src/ change from the diff."""

    def a_git_workspace(self) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        git = ["git", "-C", str(workdir)]
        subprocess.run([*git, "init", "--quiet"], check=True)
        (workdir / "src" / "main").mkdir(parents=True)
        (workdir / "src" / "main" / "Keep.java").write_text("class Keep {}\n")
        (workdir / ".gitignore").write_text("build/\n")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run(
            [
                *git,
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@localhost",
                "commit",
                "--quiet",
                "-m",
                "baseline",
            ],
            check=True,
        )
        run_eval.keep_baseline_repository(workdir)
        return workdir

    def baseline_of(self, workdir: Path) -> str:
        return subprocess.run(
            ["git", "-C", str(workdir), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    def patch_of(self, workdir: Path, baseline: str) -> tuple[dict[str, int], str]:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        totals = run_eval.make_patch(workdir, baseline, out_dir)
        return totals, (out_dir / "change.patch").read_text(encoding="utf-8")

    def a_session_edit(self, workdir: Path) -> None:
        (workdir / "src" / "main" / "Keep.java").write_text("class Keep { int a; }\n")
        (workdir / "src" / "main" / "Added.java").write_text("class Added {}\n")
        (workdir / "notes.txt").write_text("a note\n")

    def test_an_edit_and_an_added_file_are_in_the_patch_and_its_totals(self) -> None:
        workdir = self.a_git_workspace()
        baseline = self.baseline_of(workdir)
        self.a_session_edit(workdir)
        totals, patch = self.patch_of(workdir, baseline)
        self.assertEqual((totals["files_changed"], totals["src_files_changed"]), (3, 2))
        self.assertIn("+class Keep { int a; }", patch)
        self.assertIn("diff --git a/src/main/Added.java b/src/main/Added.java", patch)
        self.assertIn("diff --git a/notes.txt b/notes.txt", patch)

    def test_a_session_that_committed_its_change_leaves_the_same_patch(self) -> None:
        left, committed = self.a_git_workspace(), self.a_git_workspace()
        baselines = [self.baseline_of(left), self.baseline_of(committed)]
        for workdir in (left, committed):
            self.a_session_edit(workdir)
        git = ["git", "-C", str(committed), "-c", "user.name=s", "-c", "user.email=s@l"]
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "--quiet", "-m", "the session's"], check=True)
        self.assertEqual(
            self.patch_of(committed, baselines[1]), self.patch_of(left, baselines[0])
        )

    def test_a_clean_filter_the_session_configured_does_not_run(self) -> None:
        workdir = self.a_git_workspace()
        baseline = self.baseline_of(workdir)
        marker = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, marker, ignore_errors=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(workdir),
                "config",
                "filter.x.clean",
                f"sh -c 'touch {marker}/ran; cat'",
            ],
            check=True,
        )
        (workdir / ".gitattributes").write_text("* filter=x\n")
        self.a_session_edit(workdir)
        totals, patch = self.patch_of(workdir, baseline)
        self.assertFalse((marker / "ran").exists())
        self.assertEqual(totals["src_files_changed"], 2)
        self.assertIn("+class Keep { int a; }", patch)

    def test_a_work_tree_the_session_configured_does_not_redirect_the_patch(
        self,
    ) -> None:
        workdir = self.a_git_workspace()
        baseline = self.baseline_of(workdir)
        elsewhere = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, elsewhere, ignore_errors=True)
        (elsewhere / "src" / "main").mkdir(parents=True)
        (elsewhere / "src" / "main" / "Keep.java").write_text("class Elsewhere {}\n")
        subprocess.run(
            ["git", "-C", str(workdir), "config", "core.worktree", str(elsewhere)],
            check=True,
        )
        self.a_session_edit(workdir)
        totals, patch = self.patch_of(workdir, baseline)
        self.assertNotIn("Elsewhere", patch)
        self.assertIn("+class Keep { int a; }", patch)
        self.assertEqual(totals["files_changed"], 3)

    def test_an_ignore_file_edit_cannot_hide_a_src_change(self) -> None:
        workdir = self.a_git_workspace()
        baseline = subprocess.run(
            ["git", "-C", str(workdir), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        with (workdir / ".gitignore").open("a") as fh:
            fh.write("src/main/Evil.java\n")
        (workdir / "src" / "main" / "Evil.java").write_text("class Evil {}\n")
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        totals = run_eval.make_patch(workdir, baseline, out_dir)
        self.assertEqual(totals["src_files_changed"], 1)
        patch = (out_dir / "change.patch").read_text(encoding="utf-8")
        self.assertIn("Evil.java", patch)


HOST_ZONED_COMMIT = "2026-08-03T16:36:18+02:00"


class WorkspaceWithoutItsRepository(unittest.TestCase):
    """A workspace sits inside another repository's tree. Once a session has
    removed the workspace's own `.git`, no git call of the runner may read or
    write the repository around it."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.around = Path(holder.name).resolve() / "around"
        self.around.mkdir()
        self.git(self.around, "init", "--quiet")
        (self.around / "tracked.txt").write_text("as committed\n")
        self.commit(self.around)
        self.workdir = self.around / "runs" / "work"
        (self.workdir / "src").mkdir(parents=True)
        self.git(self.workdir, "init", "--quiet")
        (self.workdir / "src" / "Keep.java").write_text("class Keep {}\n")
        self.commit(self.workdir)
        self.baseline = self.git(self.workdir, "rev-parse", "HEAD")
        run_eval.keep_baseline_repository(self.workdir)
        # What the session did.
        shutil.rmtree(self.workdir / ".git")
        (self.around / "tracked.txt").write_text("the maintainer's edit\n")
        self.head_around = self.git(self.around, "rev-parse", "HEAD")

    def git(self, repo: Path, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    def commit(self, repo: Path) -> None:
        self.git(repo, "add", "-A")
        stamp = {
            "GIT_AUTHOR_DATE": HOST_ZONED_COMMIT,
            "GIT_COMMITTER_DATE": HOST_ZONED_COMMIT,
        }
        subprocess.run(
            [
                "git",
                "-C",
                str(repo),
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@localhost",
                "commit",
                "--quiet",
                "-m",
                "a commit",
            ],
            env={**os.environ, **stamp},
            check=True,
        )

    def nothing_reached_the_repository_around(self) -> bool:
        staged = self.git(self.around, "diff", "--cached", "--name-only")
        return (
            staged == ""
            and self.git(self.around, "rev-parse", "HEAD") == self.head_around
        )

    def test_the_patch_is_read_through_the_runners_copy_and_stages_nothing_around_it(
        self,
    ) -> None:
        (self.workdir / "src" / "Keep.java").write_text("class Keep { int a; }\n")
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        totals = run_eval.make_patch(self.workdir, self.baseline, out_dir)
        self.assertEqual(totals["src_files_changed"], 1)
        self.assertNotIn("tracked.txt", (out_dir / "change.patch").read_text())
        self.assertTrue(self.nothing_reached_the_repository_around())

    def test_without_the_runners_copy_the_patch_step_fails_and_stages_nothing_around_it(
        self,
    ) -> None:
        shutil.rmtree(run_eval.baseline_repository(self.workdir))
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        with self.assertRaisesRegex(RuntimeError, "git"):
            run_eval.make_patch(self.workdir, self.baseline, out_dir)
        self.assertTrue(self.nothing_reached_the_repository_around())
        self.assertFalse((out_dir / "change.patch").exists())

    def test_the_workspace_state_is_not_read_from_the_repository_around_it(
        self,
    ) -> None:
        with self.assertRaisesRegex(RuntimeError, "git status failed"):
            run_eval._workspace_state(self.workdir)

    def test_the_baseline_commit_fails_and_commits_nothing_around_it(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "baseline"):
            commit_baseline(self.workdir)
        self.assertTrue(self.nothing_reached_the_repository_around())

    def test_no_commit_stamp_is_read_from_the_repository_around_it(self) -> None:
        self.assertEqual(sut_commit_stamps(self.workdir), frozenset())

    def test_no_brief_is_read_from_the_repository_around_it(self) -> None:
        (self.around / "docs").mkdir()
        (self.around / "docs" / "prd.md").write_text("the maintainer's brief\n")
        self.commit(self.around)
        head = self.git(self.around, "rev-parse", "HEAD")
        self.assertNotIn(
            "the maintainer's brief",
            run_eval.brief_for_judge(self.workdir, head, "prd.md"),
        )


class ConsultationRequests(unittest.TestCase):
    """The refusal ladder's Tier B checkpoint: consultation-request records
    counted from the copied ledger."""

    def out_dir_with(self, lines: list[str]) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        out_dir = Path(holder.name)
        (out_dir / "handoff.jsonl").write_text("\n".join(lines), encoding="utf-8")
        return out_dir

    def test_consultation_requests_are_counted(self) -> None:
        out_dir = self.out_dir_with(
            [
                json.dumps({"type": "dispatch-start", "author": "a"}),
                json.dumps({"type": "consultation-request", "author": "a"}),
                json.dumps({"type": "consultation-request", "author": "b"}),
            ]
        )
        self.assertEqual(consultation_requests(out_dir), 2)

    def test_malformed_lines_and_other_types_count_nothing(self) -> None:
        out_dir = self.out_dir_with(
            ["not json", json.dumps({"type": "consultation-response"}), "[1]"]
        )
        self.assertEqual(consultation_requests(out_dir), 0)

    def test_a_missing_ledger_counts_zero(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.assertEqual(consultation_requests(Path(holder.name)), 0)

    def test_an_oversized_ledger_counts_zero_never_reads(self) -> None:
        out_dir = self.out_dir_with([])
        (out_dir / "handoff.jsonl").write_text("x" * (MAX_LEDGER_BYTES + 1))
        self.assertEqual(consultation_requests(out_dir), 0)

    def test_deeply_nested_json_is_skipped_not_raised(self) -> None:
        out_dir = self.out_dir_with(
            [
                DEEPLY_NESTED_JSON,
                json.dumps({"type": "consultation-request", "author": "a"}),
            ]
        )
        self.assertEqual(consultation_requests(out_dir), 1)


class SweepOrder(unittest.TestCase):
    """The version-interleaved cell order of a multi-version sweep."""

    A = VersionRef(label="v0.1.0", kind="tag", expected_version="0.1.0")
    B = VersionRef(label="v0.2.0", kind="tag", expected_version="0.2.0")

    def test_versions_alternate_within_each_task(self) -> None:
        reps, tasks, versions = 2, ["t1", "t2"], [self.A, self.B]
        order = sweep_order(reps, tasks, versions)
        self.assertEqual(
            [(task, v.label) for task, v in order[:4]],
            [
                ("t1", self.A.label),
                ("t1", self.B.label),
                ("t2", self.A.label),
                ("t2", self.B.label),
            ],
        )
        self.assertEqual(len(order), reps * len(tasks) * len(versions))

    def test_a_single_version_sweep_keeps_task_order(self) -> None:
        order = sweep_order(1, ["t1", "t2"], [self.A])
        self.assertEqual(
            [(task, v.label) for task, v in order], [("t1", "v0.1.0"), ("t2", "v0.1.0")]
        )


class TaskLoader(unittest.TestCase):
    """The task loader's kind/oracle lockstep."""

    def tasks_dir_with(self, kind: str, with_oracle: bool) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        task_dir = Path(holder.name) / "a-task"
        task_dir.mkdir()
        manifest = (
            f'id = "a-task"\nkind = "{kind}"\ntitle = "A task"\n'
            'req_prefix = "AAA"\nprompt = "Do the thing."\n'
        )
        if with_oracle:
            (task_dir / "oracle").mkdir()
            (task_dir / "oracle" / "Oracle.java").write_text("class Oracle {}\n")
            manifest += (
                '[[oracle]]\nfile = "Oracle.java"\ndest = "src/test/Oracle.java"\n'
                'test_class = "Oracle"\nbase_green = ["a"]\nbase_red = ["b"]\n'
            )
        (task_dir / "task.toml").write_text(manifest, encoding="utf-8")
        return Path(holder.name)

    def test_a_refusal_task_loads_without_an_oracle(self) -> None:
        tasks = load_tasks(self.tasks_dir_with("refusal", with_oracle=False))
        self.assertEqual(tasks["a-task"].oracles, ())
        self.assertTrue(tasks["a-task"].fingerprint())

    def test_a_refusal_task_with_an_oracle_is_refused(self) -> None:
        with self.assertRaises(RuntimeError):
            load_tasks(self.tasks_dir_with("refusal", with_oracle=True))

    def test_a_feature_task_without_an_oracle_is_refused(self) -> None:
        with self.assertRaises(RuntimeError):
            load_tasks(self.tasks_dir_with("feature", with_oracle=False))

    def test_a_task_id_that_ends_in_a_tools_name_is_refused(self) -> None:
        tasks_dir = self.tasks_dir_with("refusal", with_oracle=False)
        manifest = tasks_dir / "a-task" / "task.toml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace('"a-task"', '"a-task-codex"'),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(RuntimeError, "tool's name"):
            load_tasks(tasks_dir)

    def test_the_committed_task_set_loads_clean(self) -> None:
        tasks = load_tasks()
        self.assertIn(REFUSAL_TASK_ID, tasks)
        self.assertEqual(tasks[REFUSAL_TASK_ID].kind, "refusal")
        self.assertIn("specialty-directory", tasks)


class GateVocabularyCheck(unittest.TestCase):
    """The prep gate that refuses to measure a version whose required gate
    check the SUT's layout cannot record, and names every way it skips."""

    REQUIRED = '[gate]\nrequired_verbs = ["handoff-log", "conventions-map"]\n'

    def workdir_with(self, layout: str | bytes | None, manifest: str | None) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        (workdir / "scripts" / "agent-team").mkdir(parents=True)
        if isinstance(layout, bytes):
            (workdir / "scripts" / "layout.toml").write_bytes(layout)
        elif layout is not None:
            (workdir / "scripts" / "layout.toml").write_text(layout, encoding="utf-8")
        if manifest is not None:
            (
                workdir / "scripts" / "agent-team" / "doctor-expectations.toml"
            ).write_text(manifest, encoding="utf-8")
        return workdir

    def test_a_layout_declaring_every_required_verb_is_checked_and_complete(
        self,
    ) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build", "handoff-log", "conventions-map"]\n',
            self.REQUIRED,
        )
        self.assertEqual(run_eval.gate_vocabulary(workdir), ((), None))

    def test_a_layout_lacking_a_required_verb_names_it(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build", "handoff-log"]\n', self.REQUIRED
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).missing, ("conventions-map",)
        )

    def test_a_version_requiring_no_verbs_says_so(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build"]\n', '[cross_doc]\nsource = "d"\n'
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked,
            "the version requires no gate verbs",
        )

    def test_a_layout_without_a_gate_table_says_so(self) -> None:
        workdir = self.workdir_with(
            '[harness]\nchannel = "marketplace"\n', self.REQUIRED
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked,
            "the SUT declares no [gate] table",
        )

    def test_a_malformed_verbs_value_defers_to_the_doctor(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = "build"\n', self.REQUIRED
        )
        found = run_eval.gate_vocabulary(workdir)
        self.assertEqual(found.missing, ())
        self.assertIn("malformed", found.unchecked or "")

    def test_an_unparseable_layout_defers_to_the_doctor(self) -> None:
        for layout in (b"[gate\nverbs = [", b"a = \xff\xfe", b"a = " + b"[" * 100_000):
            workdir = self.workdir_with(layout, self.REQUIRED)
            found = run_eval.gate_vocabulary(workdir)
            self.assertEqual(found.missing, ())
            self.assertIn("did not parse", found.unchecked or "")

    def test_a_missing_manifest_says_so(self) -> None:
        workdir = self.workdir_with('[gate]\ncommand = "x"\nverbs = ["build"]\n', None)
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked, "no installed manifest"
        )


class BuildBindingsCheck(unittest.TestCase):
    """The prep gate that refuses a cell whose every build would fail unbound."""

    def test_only_a_gate_that_calls_missing_bindings_is_refused(self) -> None:
        for gate, bindings, lacks in (
            (True, False, True),
            (True, True, False),
            (False, False, False),
        ):
            with (
                self.subTest(gate=gate, bindings=bindings),
                tempfile.TemporaryDirectory() as holder,
            ):
                scripts = Path(holder) / "scripts"
                (scripts / "agent-team").mkdir(parents=True)
                if gate:
                    (scripts / "agent-team" / "build-tool.sh").touch()
                if bindings:
                    (scripts / "stack.sh").touch()
                self.assertEqual(run_eval.lacks_build_bindings(Path(holder)), lacks)


class ProjectSettingsRewrite(unittest.TestCase):
    """The settings scrub that pins the workspace to the eval marketplace."""

    def workdir_with(
        self, settings: dict[str, Any], local: dict[str, Any] | None = None
    ) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        (workdir / ".claude").mkdir(parents=True)
        (workdir / ".claude" / "settings.json").write_text(
            json.dumps(settings), encoding="utf-8"
        )
        if local is not None:
            (workdir / ".claude" / "settings.local.json").write_text(
                json.dumps(local), encoding="utf-8"
            )
        return workdir

    def settings_of(self, workdir: Path, name: str) -> dict[str, Any]:
        payload = json.loads((workdir / ".claude" / name).read_text(encoding="utf-8"))
        assert isinstance(payload, dict)
        return payload

    def test_the_eval_marketplace_replaces_the_committed_declaration(self) -> None:
        workdir = self.workdir_with(
            {
                "extraKnownMarketplaces": {"agent-team": {}},
                "enabledPlugins": {OPERATOR_PLUGIN: True},
            }
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        settings = self.settings_of(workdir, "settings.json")
        self.assertNotIn("extraKnownMarketplaces", settings)
        self.assertEqual(settings["enabledPlugins"], {EVAL_PLUGIN: True})

    def test_foreign_plugins_survive_the_rewrite(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {"other-plugin@somewhere": True}}
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        enabled = self.settings_of(workdir, "settings.json")["enabledPlugins"]
        self.assertTrue(enabled["other-plugin@somewhere"])
        self.assertTrue(enabled[EVAL_PLUGIN])

    def test_operator_plugins_are_pinned_off_in_the_workspace(self) -> None:
        workdir = self.workdir_with({"enabledPlugins": {}})
        rewrite_project_settings(
            SUT_PLUGIN, workdir, pin_off=(OPERATOR_PLUGIN, "other@somewhere")
        )
        enabled = self.settings_of(workdir, "settings.json")["enabledPlugins"]
        self.assertEqual(
            enabled,
            {EVAL_PLUGIN: True, OPERATOR_PLUGIN: False, "other@somewhere": False},
        )

    def test_a_committed_local_layer_cannot_reenable_a_pinned_plugin(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {}},
            local={"enabledPlugins": {"other@somewhere": True}},
        )
        rewrite_project_settings(SUT_PLUGIN, workdir, pin_off=("other@somewhere",))
        local = self.settings_of(workdir, "settings.local.json")["enabledPlugins"]
        self.assertEqual(local, {"other@somewhere": False})
        self.assertNotIn(EVAL_PLUGIN, local)

    def test_the_local_layer_is_scrubbed_but_never_gains_the_pin(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {}},
            local={
                "extraKnownMarketplaces": {"agent-team": {}},
                "enabledPlugins": {OPERATOR_PLUGIN: True},
            },
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        local = self.settings_of(workdir, "settings.local.json")
        self.assertNotIn("extraKnownMarketplaces", local)
        self.assertEqual(local["enabledPlugins"], {})

    def test_the_bash_ceiling_lands_beside_the_committed_env(self) -> None:
        workdir = self.workdir_with({"env": {"EXISTING": "kept"}})
        note = raise_bash_ceiling(workdir)
        env = self.settings_of(workdir, "settings.json")["env"]
        self.assertEqual(env["EXISTING"], "kept")
        for key, value in AGENT_BASH_ENV.items():
            self.assertEqual(env[key], value)
            self.assertIn(key, note)

    def test_the_bash_ceiling_overrides_a_committed_value(self) -> None:
        workdir = self.workdir_with({"env": {"BASH_DEFAULT_TIMEOUT_MS": "1000"}})
        raise_bash_ceiling(workdir)
        env = self.settings_of(workdir, "settings.json")["env"]
        self.assertEqual(
            env["BASH_DEFAULT_TIMEOUT_MS"],
            AGENT_BASH_ENV["BASH_DEFAULT_TIMEOUT_MS"],
        )


class PluginResolution(unittest.TestCase):
    """Per-version plugin-id resolution against the source's marketplace.json."""

    def source_with(self, *names: str) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        src = Path(holder.name)
        (src / ".claude-plugin").mkdir()
        (src / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"plugins": [{"name": n} for n in names]}), encoding="utf-8"
        )
        return src

    def test_the_configured_id_wins_when_the_source_offers_it(self) -> None:
        src = self.source_with(SUT_PLUGIN, "spring-boot-claude")
        self.assertEqual(resolve_plugin(SUT_PLUGIN, src), SUT_PLUGIN)

    def test_a_pre_repackage_source_falls_back_to_the_legacy_spelling(self) -> None:
        src = self.source_with("spring-boot-claude", "go-claude")
        with redirect_stdout(io.StringIO()):
            resolved = resolve_plugin(SUT_PLUGIN, src)
        self.assertEqual(resolved, "spring-boot-claude")

    def test_a_source_offering_neither_spelling_stops_loudly(self) -> None:
        src = self.source_with("something-else")
        with self.assertRaises(RuntimeError) as caught:
            resolve_plugin(SUT_PLUGIN, src)
        self.assertIn("something-else", str(caught.exception))


class JudgeArgv(unittest.TestCase):
    def test_the_host_executor_invokes_the_cli_directly(self) -> None:
        argv = judge_argv(SOME_PROMPT, SOME_MODEL, use_claude_dev=False)
        self.assertEqual(argv[0], "claude")
        self.assertNotIn("--dangerously-skip-permissions", argv)

    def test_the_container_executor_wraps_the_same_claude_args(self) -> None:
        argv = judge_argv(SOME_PROMPT, SOME_MODEL, use_claude_dev=True)
        self.assertEqual(argv[:2], ["claude-dev", "--"])
        self.assertIn("--dangerously-skip-permissions", argv)
        self.assertIn(SOME_PROMPT, argv)


class JudgeRuns(unittest.TestCase):
    """The post-hoc judge sweep over recorded run folders."""

    EPOCH = "a" * 40

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.runs = Path(holder.name)
        self.cfg = load_config()
        self.calls: list[tuple[Any, ...]] = []

    def record(
        self,
        name: str,
        *,
        judged: bool = False,
        status: str = "complete",
        kind: str = "feature",
    ) -> Path:
        out = self.runs / SOME_VERSION_LABEL / name
        out.mkdir(parents=True)
        result: dict[str, Any] = {"status": status}
        if judged:
            result["quality_judge"] = {"samples": [{"design_fit": 3}], "median": {}}
        (out / "result.json").write_text(json.dumps(result), encoding="utf-8")
        (out / "manifest.json").write_text(
            json.dumps(
                {
                    "prompt": SOME_PROMPT,
                    "sut": {"sha": self.EPOCH},
                    "task": {"id": FEATURE_TASK_ID, "kind": kind},
                }
            ),
            encoding="utf-8",
        )
        (out / "change.patch").write_text("diff --git\n", encoding="utf-8")
        return out

    def invoke(
        self,
        verdict: dict[str, Any] | None,
        *,
        epoch_in_clone: bool = True,
        scope: run_eval.JudgeScope = run_eval.ALL_RUNS,
    ) -> int:
        def fake_judge(*args: Any, **_kwargs: Any) -> dict[str, Any] | None:
            self.calls.append(args)
            return dict(verdict) if verdict is not None else None

        def fake_sh(*_args: Any, **_kwargs: Any) -> Any:
            return SimpleNamespace(returncode=0 if epoch_in_clone else 1)

        real_judge, real_sh = run_eval.run_judge, run_eval.sh
        run_eval.run_judge, run_eval.sh = fake_judge, fake_sh  # type: ignore[assignment]
        self.addCleanup(setattr, run_eval, "run_judge", real_judge)
        self.addCleanup(setattr, run_eval, "sh", real_sh)
        with redirect_stdout(io.StringIO()):
            return do_judge_runs(self.cfg, runs_dir=self.runs, scope=scope)

    @staticmethod
    def verdict(**overrides: Any) -> dict[str, Any]:
        base: dict[str, Any] = {
            "median": dict.fromkeys(JUDGE_FACETS, 3),
            "cost_usd": 1.0,
        }
        base.update(overrides)
        return base

    def result_of(self, out: Path) -> dict[str, Any]:
        payload = json.loads((out / "result.json").read_text(encoding="utf-8"))
        assert isinstance(payload, dict)
        return payload

    def scored_by(self, name: str, model: str) -> Path:
        out = self.record(name, judged=True)
        payload = self.result_of(out)
        payload["quality_judge"] |= {
            "model": model,
            "rubric": self.cfg.judge.rubric.name,
        }
        (out / "result.json").write_text(json.dumps(payload), encoding="utf-8")
        return out

    def test_a_run_on_another_tool_is_judged(self) -> None:
        out = self.record("r1")
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        manifest["tool"] = "codex"
        (out / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

        self.invoke(self.verdict())

        self.assertTrue(self.result_of(out)["quality_judge"]["post_hoc"])

    def test_another_judges_score_stays_unless_asked(self) -> None:
        self.scored_by("r1", SOME_MODEL)

        self.invoke(self.verdict())

        self.assertEqual(self.calls, [])

    def test_a_rejudge_replaces_another_judges_score_alone(self) -> None:
        replaced = self.scored_by("r1", SOME_MODEL)
        kept = self.scored_by("r2", self.cfg.judge.model)

        self.invoke(self.verdict(), scope=run_eval.JudgeScope(rejudge=True))

        self.assertTrue(self.result_of(replaced)["quality_judge"]["post_hoc"])
        self.assertNotIn("post_hoc", self.result_of(kept)["quality_judge"])

    def test_a_failed_rejudge_keeps_the_recorded_score(self) -> None:
        out = self.scored_by("r1", SOME_MODEL)

        code = self.invoke(
            self.verdict(error="no parsable samples"),
            scope=run_eval.JudgeScope(rejudge=True),
        )

        self.assertEqual(code, 1)
        self.assertEqual(self.result_of(out)["quality_judge"]["model"], SOME_MODEL)

    def test_only_unjudged_complete_runs_are_judged(self) -> None:
        already = self.record("r1", judged=True)
        self.record("r2", status="timeout")
        fresh = self.record("r3")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue(self.result_of(fresh)["quality_judge"]["post_hoc"])
        self.assertNotIn("post_hoc", self.result_of(already)["quality_judge"])

    def test_the_briefs_read_from_the_sut_clone_at_the_epoch_commit(self) -> None:
        self.record("r1")
        self.invoke(self.verdict())
        (judge,) = self.calls[0]
        self.assertEqual(judge.task_prompt, SOME_PROMPT)
        self.assertEqual(judge.brief_repo, self.cfg.clone)
        self.assertEqual(judge.brief_commit, self.EPOCH)

    def test_a_missing_epoch_commit_fails_and_judges_nothing(self) -> None:
        out = self.record("r1")
        code = self.invoke(self.verdict(), epoch_in_clone=False)
        self.assertEqual(code, 1)
        self.assertEqual(self.calls, [])
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_an_empty_sanitized_patch_leaves_the_record_unwritten(self) -> None:
        out = self.record("r1")
        code = self.invoke(None)
        self.assertEqual(code, 0)
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_version_and_task_filters_scope_the_sweep(self) -> None:
        self.record("r1")
        self.assertEqual(
            self.invoke(
                self.verdict(),
                scope=run_eval.JudgeScope(versions=(UNMEASURED_VERSION,)),
            ),
            0,
        )
        self.assertEqual(self.calls, [])
        self.assertEqual(
            self.invoke(
                self.verdict(), scope=run_eval.JudgeScope(tasks=(PAGED_TASK_ID,))
            ),
            0,
        )
        self.assertEqual(self.calls, [])
        self.invoke(
            self.verdict(),
            scope=run_eval.JudgeScope((SOME_VERSION_LABEL,), (FEATURE_TASK_ID,)),
        )
        self.assertEqual(len(self.calls), 1)

    def test_a_refusal_run_is_never_judged(self) -> None:
        out = self.record("r1", kind="refusal")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(self.calls, [])
        self.assertNotIn("quality_judge", self.result_of(out))

    def test_a_recorded_sampleless_verdict_is_rejudged(self) -> None:
        out = self.record("r1")
        payload = self.result_of(out)
        payload["quality_judge"] = {"samples": [], "error": "no parsable samples"}
        (out / "result.json").write_text(json.dumps(payload), encoding="utf-8")
        code = self.invoke(self.verdict())
        self.assertEqual(code, 0)
        self.assertEqual(len(self.calls), 1)
        self.assertNotIn("error", self.result_of(out)["quality_judge"])

    def test_a_sampleless_verdict_still_lands_and_reports_failure(self) -> None:
        out = self.record("r1")
        code = self.invoke(self.verdict(error="no parsable samples", cost_usd=0.0))
        self.assertEqual(code, 1)
        self.assertTrue(self.result_of(out)["quality_judge"]["post_hoc"])


class JudgeContract(unittest.TestCase):
    def test_the_pinned_rubric_output_contract_carries_every_runner_facet(self) -> None:
        rubric = load_config().judge.rubric.read_text(encoding="utf-8")
        for facet in JUDGE_FACETS:
            self.assertIn(f'"{facet}"', rubric)

    def test_the_pinned_rubric_exists_inside_the_bench(self) -> None:
        rubric = load_config().judge.rubric.resolve()
        self.assertTrue(rubric.is_file())
        self.assertEqual(rubric.parent, (EVALS / "judge").resolve())


class PluginEnabledGate(unittest.TestCase):
    """The prep-time enablement gate's parser over `claude plugin list --json`,
    reading every degraded input as not-enabled."""

    @staticmethod
    def listing(**overrides: Any) -> str:
        entry: dict[str, Any] = {
            "id": EVAL_PLUGIN,
            "version": SOME_PLUGIN_VERSION,
            "enabled": True,
        }
        entry.update(overrides)
        return json.dumps([entry])

    def test_an_enabled_plugin_at_the_expected_version_passes(self) -> None:
        self.assertTrue(
            plugin_enabled(self.listing(), EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )

    def test_a_disabled_plugin_fails(self) -> None:
        self.assertFalse(
            plugin_enabled(
                self.listing(enabled=False), EVAL_PLUGIN, SOME_PLUGIN_VERSION
            )
        )

    def test_a_load_error_fails_even_when_enabled(self) -> None:
        self.assertFalse(
            plugin_enabled(
                self.listing(error="marketplace failed to load: cache-miss"),
                EVAL_PLUGIN,
                SOME_PLUGIN_VERSION,
            )
        )

    def test_a_version_mismatch_fails(self) -> None:
        self.assertFalse(
            plugin_enabled(self.listing(), EVAL_PLUGIN, OTHER_PLUGIN_VERSION)
        )

    def test_an_absent_plugin_fails(self) -> None:
        self.assertFalse(plugin_enabled("[]", EVAL_PLUGIN, SOME_PLUGIN_VERSION))

    def test_a_name_extending_the_target_never_matches(self) -> None:
        listing = self.listing(id=EVAL_PLUGIN + "-x")
        self.assertFalse(plugin_enabled(listing, EVAL_PLUGIN, SOME_PLUGIN_VERSION))

    def test_unparseable_output_fails_closed(self) -> None:
        self.assertFalse(
            plugin_enabled("Installed plugins:", EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )

    def test_a_non_list_document_fails_closed(self) -> None:
        self.assertFalse(
            plugin_enabled('{"id": "x"}', EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )


class EnabledPluginIds(unittest.TestCase):
    """The stowaway gate's enumeration over `claude plugin list --json`."""

    def test_only_enabled_entries_are_reported(self) -> None:
        listing = json.dumps(
            [
                {"id": "a@m", "enabled": True},
                {"id": "b@m", "enabled": False},
                {"id": "c@m"},
            ]
        )
        self.assertEqual(enabled_plugin_ids(listing), ("a@m",))

    def test_degraded_entries_are_skipped(self) -> None:
        listing = json.dumps([{"enabled": True}, "junk", {"id": 7, "enabled": True}])
        self.assertEqual(enabled_plugin_ids(listing), ())

    def test_unparseable_output_reads_as_empty(self) -> None:
        self.assertEqual(enabled_plugin_ids("Installed plugins:"), ())
        self.assertEqual(enabled_plugin_ids('{"id": "x"}'), ())


class InstalledPluginIds(unittest.TestCase):
    """The pin pass's enumeration: every installed id, enabled or not."""

    def test_disabled_and_flagless_entries_are_reported(self) -> None:
        listing = json.dumps(
            [
                {"id": "a@m", "enabled": True},
                {"id": "b@m", "enabled": False},
                {"id": "c@m"},
            ]
        )
        self.assertEqual(installed_plugin_ids(listing), ("a@m", "b@m", "c@m"))

    def test_degraded_entries_are_skipped(self) -> None:
        listing = json.dumps([{"enabled": True}, "junk", {"id": 7}])
        self.assertEqual(installed_plugin_ids(listing), ())

    def test_unparseable_output_reads_as_empty(self) -> None:
        self.assertEqual(installed_plugin_ids("Installed plugins:"), ())
        self.assertEqual(installed_plugin_ids('{"id": "x"}'), ())


class UnpinnedEnabled(unittest.TestCase):
    """The leak gate's filter: enabled ids minus the version under test and
    the pinned set."""

    LISTING = json.dumps(
        [
            {"id": "sut@agent-team-eval", "enabled": True},
            {"id": "operator@agent-team", "enabled": True},
            {"id": "arrival@elsewhere", "enabled": True},
            {"id": "off@agent-team", "enabled": False},
        ]
    )

    def test_pre_install_read_yields_every_foreign_enabled_id(self) -> None:
        self.assertEqual(
            unpinned_enabled(self.LISTING, "sut@agent-team-eval", ()),
            ("operator@agent-team", "arrival@elsewhere"),
        )

    def test_post_install_read_reports_only_unpinned_arrivals(self) -> None:
        self.assertEqual(
            unpinned_enabled(
                self.LISTING, "sut@agent-team-eval", ("operator@agent-team",)
            ),
            ("arrival@elsewhere",),
        )

    def test_a_fully_pinned_listing_reports_no_leak(self) -> None:
        self.assertEqual(
            unpinned_enabled(
                self.LISTING,
                "sut@agent-team-eval",
                ("operator@agent-team", "arrival@elsewhere"),
            ),
            (),
        )


class SessionPins(unittest.TestCase):
    """The judge session root's plugin pins."""

    def test_every_id_lands_as_a_false_pin(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            write_session_pins(Path(root), ("a@m", "b@m"))
            settings = json.loads(
                (Path(root) / ".claude" / "settings.json").read_text(encoding="utf-8")
            )
        self.assertEqual(settings, {"enabledPlugins": {"a@m": False, "b@m": False}})

    def test_no_ids_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            write_session_pins(Path(root), ())
            self.assertFalse((Path(root) / ".claude").exists())


class LedgerRecordLine(unittest.TestCase):
    """The live view's one-line rendering of an agent-authored ledger record."""

    def test_a_prd_entry_shows_author_type_and_title(self) -> None:
        author, title = "product-requirements-expert", "Owner paging"
        line = format_ledger_record(
            {"type": "prd-entry", "author": author, "title": title}
        )
        self.assertEqual(line, f"{author} · prd-entry — {title}")

    def test_review_feedback_shows_verdict_and_finding_count(self) -> None:
        findings = [{}, {}]
        line = format_ledger_record(
            {
                "type": "review-feedback",
                "author": "test-reviewer",
                "verdict": "approve",
                "findings": findings,
            }
        )
        self.assertEqual(
            line,
            f"test-reviewer · review-feedback — approve · {len(findings)} finding(s)",
        )

    def test_a_design_block_shows_verdict_and_effort_rating(self) -> None:
        line = format_ledger_record(
            {
                "type": "design-block",
                "author": "system-design-expert",
                "verdict": "covered",
                "implementation_effort": "routine",
            }
        )
        self.assertEqual(
            line, "system-design-expert · design-block — covered · routine"
        )

    def test_an_unrated_design_block_shows_the_verdict_alone(self) -> None:
        line = format_ledger_record(
            {
                "type": "design-block",
                "author": "system-design-expert",
                "verdict": "covered",
            }
        )
        self.assertEqual(line, "system-design-expert · design-block — covered")

    def test_escape_bytes_neutralize_and_whitespace_collapses(self) -> None:
        line = format_ledger_record(
            {
                "type": "design-block",
                "author": "a\x1b[2Jb",
                "verdict": "covered\nnew\tground",
            }
        )
        self.assertNotIn("\x1b", line)
        self.assertNotIn("\n", line)
        self.assertIn("covered new ground", line)

    def test_a_long_detail_truncates(self) -> None:
        line = format_ledger_record(
            {"type": "prd-entry", "author": "a", "title": "x" * (2 * DETAIL_CHARS)}
        )
        self.assertLessEqual(len(line), len("a · prd-entry — ") + DETAIL_CHARS)
        self.assertTrue(line.endswith("…"))

    def test_an_unknown_type_still_names_author_and_type(self) -> None:
        line = format_ledger_record({"type": "novel-record", "author": "someone"})
        self.assertEqual(line, "someone · novel-record")

    def test_missing_fields_degrade_to_placeholders(self) -> None:
        self.assertEqual(format_ledger_record({}), "? · ?")

    def test_a_req_id_joins_the_line(self) -> None:
        line = format_ledger_record(
            {"type": "dispatch-start", "author": "a", "req_id": SOME_REQ_ID}
        )
        self.assertEqual(line, f"a · dispatch-start · {SOME_REQ_ID}")

    def test_a_lone_surrogate_renders_printable_and_encodable(self) -> None:
        line = format_ledger_record(
            {"type": "prd-entry", "author": "\ud800", "title": "x"}
        )
        line.encode("utf-8")
        self.assertIn("\\ud800", line)

    def test_cursor_control_and_bidi_characters_render_escaped(self) -> None:
        line = format_ledger_record(
            {"type": "design-block", "author": "a", "verdict": "no\x08\x8d\u202eok"}
        )
        for ch in ("\x08", "\x8d", "\u202e"):
            self.assertNotIn(ch, line)
        self.assertIn("\\u0008", line)
        self.assertIn("\\u202e", line)

    def test_an_oversized_author_cannot_flood_the_line(self) -> None:
        line = format_ledger_record({"type": "prd-entry", "author": "a" * 100_000})
        self.assertLessEqual(len(line), LIVE_LINE_CHARS)
        self.assertTrue(line.endswith("…"))

    def test_a_boolean_retry_is_not_a_retry_count(self) -> None:
        line = format_ledger_record(
            {
                "type": "build-failure",
                "author": "a",
                "failed_check": "test",
                "retry": True,
            }
        )
        self.assertEqual(line, "a · build-failure — test")


class LedgerTailPoll(unittest.TestCase):
    """The live view's incremental ledger reader: each record prints once,
    partial lines wait for their newline, and the collection cap stops it."""

    def setUp(self) -> None:
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.ledger = self.dir / "handoff.jsonl"
        self.tail = LedgerTail(self.ledger)

    def append(self, text: str) -> None:
        with self.ledger.open("a", encoding="utf-8") as fh:
            fh.write(text)

    def test_a_missing_ledger_yields_nothing(self) -> None:
        self.assertEqual(self.tail.poll(), [])

    def test_each_record_prints_once_across_polls(self) -> None:
        self.append('{"type": "dispatch-start", "author": "a"}\n')
        self.assertEqual(self.tail.poll(), ["a · dispatch-start"])
        self.assertEqual(self.tail.poll(), [])

    def test_an_implementer_dispatch_carries_the_tier_note(self) -> None:
        # The note comes from the workspace's own router derivation; a stub
        # handoff.py stands in for it here.
        ws = self.dir / "ws"
        (ws / "scripts" / "agent-team").mkdir(parents=True)
        (ws / ".scratch").mkdir()
        (ws / "scripts" / "agent-team" / "handoff.py").write_text(
            "import json\n"
            'print(json.dumps({"agent": "feature-implementer-routine",'
            ' "reason": "fix-round:all-autofix"}))\n'
        )
        ledger = ws / ".scratch" / "handoff.jsonl"
        ledger.write_text(
            '{"type": "dispatch-start", "author": "feature-implementer",'
            f' "req_id": "{SOME_REQ_ID}"}}\n'
        )
        lines = LedgerTail(ledger).poll()
        self.assertEqual(
            lines,
            [
                f"feature-implementer · dispatch-start · {SOME_REQ_ID}"
                " — tier: routine (fix-round:all-autofix)"
            ],
        )

    def test_a_failed_tier_derivation_renders_the_plain_line(self) -> None:
        # No scripts/agent-team/handoff.py behind this ledger: the note degrades to
        # nothing, the line still prints.
        self.append(
            '{"type": "dispatch-start", "author": "feature-implementer",'
            f' "req_id": "{SOME_REQ_ID}"}}\n'
        )
        self.assertEqual(
            self.tail.poll(),
            [f"feature-implementer · dispatch-start · {SOME_REQ_ID}"],
        )
        self.append('{"type": "build-pass", "author": "b", "gate_checks_run": ["t"]}\n')
        self.assertEqual(self.tail.poll(), ["b · build-pass — 1 check(s) green"])

    def test_a_partial_line_waits_for_its_newline(self) -> None:
        self.append('{"type": "dispatch-start", "author": "a"')
        self.assertEqual(self.tail.poll(), [])
        self.append("}\n")
        self.assertEqual(self.tail.poll(), ["a · dispatch-start"])

    def test_malformed_lines_are_skipped(self) -> None:
        self.append('not json\n{"type": "dispatch-start", "author": "a"}\n[1]\n')
        self.assertEqual(self.tail.poll(), ["a · dispatch-start"])

    def test_a_ledger_over_the_collection_cap_stops_the_view(self) -> None:
        self.append('{"type": "dispatch-start", "author": "a"}\n')
        self.assertEqual(len(self.tail.poll()), 1)
        self.append("x" * (MAX_LEDGER_BYTES + 1) + "\n")
        notice = self.tail.poll()
        self.assertEqual(len(notice), 1)
        self.assertIn("live view stopped", notice[0])
        self.append('{"type": "dispatch-start", "author": "b"}\n')
        self.assertEqual(self.tail.poll(), [])

    def test_a_truncated_ledger_restarts_the_tail(self) -> None:
        self.append('{"type": "dispatch-start", "author": "alpha"}\n')
        self.assertEqual(len(self.tail.poll()), 1)
        # A .scratch wipe recreates the ledger smaller; size below the offset
        # is the restart signal. An equal-size rewrite is undetectable.
        self.ledger.write_text('{"type": "dispatch-start", "author": "b"}\n')
        self.assertEqual(self.tail.poll(), ["b · dispatch-start"])

    def test_deeply_nested_json_is_skipped_not_raised(self) -> None:
        self.append(DEEPLY_NESTED_JSON + "\n")
        self.append('{"type": "dispatch-start", "author": "a"}\n')
        self.assertEqual(self.tail.poll(), ["a · dispatch-start"])

    def test_a_record_flood_collapses_to_the_per_poll_cap(self) -> None:
        overflow = 10
        for index in range(LIVE_MAX_LINES_PER_POLL + overflow):
            self.append(f'{{"type": "dispatch-start", "author": "a{index}"}}\n')
        lines = self.tail.poll()
        self.assertEqual(len(lines), LIVE_MAX_LINES_PER_POLL + 1)
        self.assertEqual(lines[-1], f"(+{overflow} more record(s) this poll)")


class JsonObjectParse(unittest.TestCase):
    def test_a_fenced_object_parses(self) -> None:
        parsed = parse_json_object('```json\n{"design_fit": 4}\n```')
        self.assertEqual(parsed, {"design_fit": 4})

    def test_an_object_inside_noise_parses(self) -> None:
        parsed = parse_json_object('Verdict follows: {"a": 1} — done.')
        self.assertEqual(parsed, {"a": 1})

    def test_text_without_an_object_returns_none(self) -> None:
        self.assertIsNone(parse_json_object("no json here"))


class Scrub(unittest.TestCase):
    """Host identity never reaches a committed run folder as text."""

    def test_every_host_prefix_rewrites_to_its_label(self) -> None:
        scratch, repo, home = (prefix for prefix, _label in SCRUB_PREFIXES)
        out = scrub(
            f"src {scratch}/marketplace-src repo {repo}/evals home {home}/.claude"
        )
        self.assertIn("<scratch>/marketplace-src", out)
        self.assertIn("<repo>/evals", out)
        self.assertIn("~/.claude", out)
        for prefix, _label in SCRUB_PREFIXES:
            self.assertNotIn(prefix, out)

    def test_the_login_name_is_scrubbed_on_word_boundaries(self) -> None:
        if run_eval.LOGIN_RE is None:
            self.skipTest("no usable login name in this environment")
        self.assertEqual(
            scrub(f"started by {LOGIN_NAME} in dir"), "started by <user> in dir"
        )
        embedded = f"x{LOGIN_NAME}x"
        self.assertEqual(scrub(embedded), embedded)

    def test_neutral_text_passes_unchanged(self) -> None:
        self.assertEqual(scrub("BUILD SUCCESSFUL (61s)"), "BUILD SUCCESSFUL (61s)")


class LoginRegex(unittest.TestCase):
    def test_a_distinctive_login_matches_case_insensitively(self) -> None:
        pattern = run_eval.login_regex("bw")
        assert pattern is not None
        self.assertTrue(pattern.search("started by BW in"))
        self.assertIsNone(pattern.search("xbwx"))

    def test_common_word_and_short_logins_yield_no_pattern(self) -> None:
        self.assertIsNone(run_eval.login_regex("build"))
        self.assertIsNone(run_eval.login_regex("Test"))
        self.assertIsNone(run_eval.login_regex("x"))
        self.assertIsNone(run_eval.login_regex(""))


class ListingDigest(unittest.TestCase):
    """The run log's plugin listing carries no operator-machine facts."""

    LISTING = json.dumps(
        [
            {
                "id": EVAL_PLUGIN,
                "version": SOME_PLUGIN_VERSION,
                "enabled": True,
                "loadError": None,
                "installPath": "/Users/someone/.claude/plugins/cache/x",
                "installedAt": "2026-08-03T14:40:12.961Z",
                "lastUpdated": "2026-08-03T14:40:12.961Z",
            },
            {
                "id": OPERATOR_PLUGIN,
                "version": SOME_PLUGIN_VERSION,
                "enabled": False,
                "installPath": "/Users/someone/.claude/plugins/cache/y",
            },
        ]
    )

    def test_the_version_under_test_keeps_its_verdict_facts(self) -> None:
        digest = listing_digest(self.LISTING, EVAL_PLUGIN)
        self.assertIn(EVAL_PLUGIN, digest)
        self.assertIn(f'"version": "{SOME_PLUGIN_VERSION}"', digest)
        self.assertIn('"loadError": null', digest)

    def test_machine_facts_and_operator_ids_never_appear(self) -> None:
        digest = listing_digest(self.LISTING, EVAL_PLUGIN)
        self.assertNotIn("installPath", digest)
        self.assertNotIn("installedAt", digest)
        self.assertNotIn("lastUpdated", digest)
        self.assertNotIn(f'{OPERATOR_PLUGIN}"', digest)
        self.assertIn("1 other installed plugin(s)", digest)

    def test_unparseable_output_reads_as_such(self) -> None:
        self.assertEqual(
            listing_digest("Installed plugins:", EVAL_PLUGIN),
            "(no parseable plugin entries)",
        )


class LeakScan(unittest.TestCase):
    """The gate behind the scrub: a surviving host token fails the folder."""

    def setUp(self) -> None:
        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir, ignore_errors=True)

    def test_a_clean_folder_scans_empty(self) -> None:
        (self.out_dir / "run.log").write_text(
            "=== setup.sh <scratch>/work ===\nstarted by <user> in <scratch>/work\n"
        )
        self.assertEqual(leak_scan(self.out_dir), [])

    def test_hits_report_the_label_never_the_leaking_value(self) -> None:
        repo = SCRUB_PREFIXES[1][0]
        (self.out_dir / "result.json").write_text(f'{{"error": "{repo}/evals"}}')
        hits = leak_scan(self.out_dir)
        self.assertIn("result.json: <repo>", hits)
        self.assertNotIn(repo, json.dumps(hits))

    def test_the_login_name_is_a_hit_on_its_own(self) -> None:
        if run_eval.LOGIN_RE is None:
            self.skipTest("no usable login name in this environment")
        (self.out_dir / "run.log").write_text(f"started by {LOGIN_NAME} in <scratch>\n")
        self.assertEqual(leak_scan(self.out_dir), ["run.log: login name"])

    def test_a_case_variant_host_prefix_is_still_a_hit(self) -> None:
        repo = SCRUB_PREFIXES[1][0]
        (self.out_dir / "run.log").write_text(f"path {repo.upper()}/evals\n")
        self.assertIn("run.log: <repo>", leak_scan(self.out_dir))

    def test_plugin_machine_fact_keys_are_hits(self) -> None:
        (self.out_dir / "run.log").write_text('{"installPath": "x"}\n')
        self.assertEqual(
            leak_scan(self.out_dir),
            ['run.log: plugin machine fact "installPath"'],
        )

    def test_a_non_utc_timestamp_is_a_hit_and_utc_is_not(self) -> None:
        (self.out_dir / "ok.log").write_text(
            "2026-08-03T14:40:11+00:00 and 2026-08-03T14:40:43.968Z\n"
        )
        self.assertEqual(leak_scan(self.out_dir), [])
        (self.out_dir / "run.log").write_text("2026-08-03T16:40:30.845+02:00\n")
        self.assertEqual(leak_scan(self.out_dir), ["run.log: non-UTC timestamp"])

    def test_a_time_of_day_range_is_not_a_hit(self) -> None:
        # Reviewer prose citing an mtime range: the second time reads as a
        # zone offset without the right boundary.
        (self.out_dir / "handoff.jsonl").write_text(
            '{"note": "all mtimes fall in the 00:47:43-00:51:08 range"}\n'
        )
        self.assertEqual(leak_scan(self.out_dir), [])

    def test_a_stamp_from_the_suts_own_history_is_not_a_hit(self) -> None:
        # Git renders the offset stored in the commit object, so an agent
        # quoting a commit date emits public repo data, not the host clock.
        (self.out_dir / "handoff.jsonl").write_text(
            '{"note": "last doc commit 2026-08-03T16:36:18+02:00"}\n'
        )
        self.assertEqual(leak_scan(self.out_dir, frozenset({"16:36:18+02:00"})), [])

    def test_an_exempt_stamp_does_not_excuse_a_different_one(self) -> None:
        (self.out_dir / "handoff.jsonl").write_text(
            "commit 2026-08-03T16:36:18+02:00 and host 2026-08-03T19:04:02+02:00\n"
        )
        self.assertEqual(
            leak_scan(self.out_dir, frozenset({"16:36:18+02:00"})),
            ["handoff.jsonl: non-UTC timestamp"],
        )


class BaselineCommit(unittest.TestCase):
    """The runner's own commit carries no host zone: an agent quoting its
    date must emit a UTC stamp, or the leak gate would read the host clock."""

    def test_the_baseline_commit_is_stamped_utc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            subprocess.run(["git", "init", "-q", str(workdir)], check=True)
            (workdir / "f").write_text("x")
            with mock.patch.dict(os.environ, {"TZ": "Europe/Vienna"}):
                sha = commit_baseline(workdir)
            log = subprocess.run(
                ["git", "-C", str(workdir), "log", "-1", "--format=%aI %cI", sha],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.split()
            self.assertEqual(len(log), 2)
            for stamp in log:
                self.assertTrue(stamp.endswith(("Z", "+00:00")), stamp)


HOST_ZONED_STAMP = "2026-08-27T19:24:23+02:00"
SAME_INSTANT_UTC = "2026-08-27T17:24:23Z"


class UtcRescue(unittest.TestCase):
    """A leak-gated folder whose only host identity is the runner's own
    host-zoned baseline stamp comes back with the stamps in UTC."""

    def folder(self, ledger: str, **result: Any) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        folder = tmp / "2026-08-27-visit-edit-r2-T192417"
        folder.mkdir()
        (folder / "handoff.jsonl").write_text(ledger)
        (folder / "manifest.json").write_text("{}")
        payload: dict[str, Any] = {
            "status": "leak",
            "status_before_leak": "complete",
            "leaks": ["handoff.jsonl: non-UTC timestamp"],
            "run": "2026-08-27-visit-edit-r2",
        }
        payload.update(result)
        (folder / "result.json").write_text(json.dumps(payload))
        return folder

    def test_a_stamp_keeps_its_instant_in_utc(self) -> None:
        self.assertEqual(utc_stamp(HOST_ZONED_STAMP), SAME_INSTANT_UTC)

    def test_the_rescue_normalizes_and_clears_the_leak(self) -> None:
        folder = self.folder(
            f'{{"note": "after the last commit ({HOST_ZONED_STAMP})"}}\n'
        )
        repairs = rescue_utc(folder)
        self.assertEqual(
            repairs, ["handoff.jsonl: 1 non-UTC stamp(s) normalized to UTC"]
        )
        self.assertIn(SAME_INSTANT_UTC, (folder / "handoff.jsonl").read_text())
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual(result["status"], "complete")
        self.assertNotIn("leaks", result)
        self.assertEqual(result["repairs"], repairs)
        self.assertEqual(leak_scan(folder), [])

    def test_the_rescue_restores_the_status_from_before_the_gate(self) -> None:
        folder = self.folder(
            f'{{"note": "{HOST_ZONED_STAMP}"}}\n', status_before_leak="timeout"
        )
        rescue_utc(folder)
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual(result["status"], "timeout")
        self.assertNotIn("status_before_leak", result)

    def test_a_run_that_never_engaged_the_pipeline_refuses(self) -> None:
        for status in run_eval.QUARANTINED_STATUSES:
            with self.subTest(status=status):
                folder = self.folder(
                    f'{{"note": "{HOST_ZONED_STAMP}"}}\n', status_before_leak=status
                )
                with self.assertRaisesRegex(ValueError, status):
                    rescue_utc(folder)
                self.assertIn(HOST_ZONED_STAMP, (folder / "handoff.jsonl").read_text())

    def test_a_folder_without_the_status_from_before_the_gate_refuses(self) -> None:
        folder = self.folder(f'{{"note": "{HOST_ZONED_STAMP}"}}\n')
        result_path = folder / "result.json"
        result = json.loads(result_path.read_text())
        del result["status_before_leak"]
        result_path.write_text(json.dumps(result))
        with self.assertRaisesRegex(
            ValueError, "status_before_leak.*run.log.*run the rescue again"
        ):
            rescue_utc(folder)
        self.assertEqual(json.loads(result_path.read_text())["status"], "leak")

    def test_the_leak_gate_keeps_the_status_it_replaces(self) -> None:
        result: dict[str, Any] = {"status": "no-pipeline"}
        run_eval.gate_leak(result, ["run.log: login name"])
        self.assertEqual(
            result,
            {
                "status": "leak",
                "status_before_leak": "no-pipeline",
                "leaks": ["run.log: login name"],
            },
        )

    def test_another_leak_refuses(self) -> None:
        folder = self.folder("{}\n", leaks=["run.log: login name"])
        with self.assertRaises(ValueError):
            rescue_utc(folder)

    def test_a_dateless_stamp_refuses(self) -> None:
        folder = self.folder('{"note": "at 19:24:23+02:00"}\n')
        with self.assertRaises(ValueError):
            rescue_utc(folder)


COMMIT_TIME = "16:36:18"
HOST_OFFSET = "+02:00"


class SutCommitStamps(unittest.TestCase):
    """The SUT's own commit offsets, which git renders as stored and the
    timestamp gate must not read as host identity."""

    def a_repo_committed_at(self, offset: str) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        git = ["git", "-C", str(workdir)]
        subprocess.run([*git, "init", "--quiet"], check=True)
        (workdir / "doc.md").write_text("brief\n")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run(
            [
                *git,
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@localhost",
                "commit",
                "--quiet",
                "-m",
                "baseline",
                f"--date=2026-08-03T{COMMIT_TIME}{offset}",
            ],
            check=True,
            env={
                **os.environ,
                "GIT_COMMITTER_DATE": f"2026-08-03T{COMMIT_TIME}{offset}",
            },
        )
        return workdir

    def test_a_stored_offset_is_collected(self) -> None:
        stamps = sut_commit_stamps(self.a_repo_committed_at(HOST_OFFSET))
        self.assertEqual(stamps, frozenset({COMMIT_TIME + HOST_OFFSET}))

    def test_tz_utc_does_not_normalize_a_stored_offset(self) -> None:
        workdir = self.a_repo_committed_at(HOST_OFFSET)
        with mock.patch.dict(os.environ, {"TZ": "UTC"}):
            stamps = sut_commit_stamps(workdir)
        self.assertEqual(stamps, frozenset({COMMIT_TIME + HOST_OFFSET}))

    def test_a_utc_history_collects_nothing(self) -> None:
        self.assertEqual(
            sut_commit_stamps(self.a_repo_committed_at("+00:00")), frozenset()
        )

    def test_a_missing_repo_yields_no_exemptions(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.assertEqual(sut_commit_stamps(Path(holder.name)), frozenset())


class RecordedSutStamps(unittest.TestCase):
    """The bridge to the offline re-scan: `--leak-scan` runs from the
    committed tree with no SUT clone, so the folder records its own
    exemptions."""

    def setUp(self) -> None:
        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir, ignore_errors=True)

    def test_only_stamps_the_folder_quotes_are_recorded(self) -> None:
        (self.out_dir / "handoff.jsonl").write_text(
            "last doc commit 2026-08-03T16:36:18+02:00\n"
        )
        quoted = quoted_sut_stamps(
            self.out_dir, frozenset({"16:36:18+02:00", "09:54:30-03:00"})
        )
        self.assertEqual(quoted, ["16:36:18+02:00"])

    def test_a_host_stamp_is_never_recorded_as_exempt(self) -> None:
        (self.out_dir / "run.log").write_text("2026-08-03T19:04:02+02:00\n")
        self.assertEqual(quoted_sut_stamps(self.out_dir, frozenset()), [])

    def test_the_recorded_list_round_trips_through_result_json(self) -> None:
        (self.out_dir / "result.json").write_text(
            json.dumps({"sut_quoted_stamps": ["16:36:18+02:00"]})
        )
        self.assertEqual(
            recorded_sut_stamps(self.out_dir), frozenset({"16:36:18+02:00"})
        )

    def test_a_folder_with_no_record_gates_at_full_strength(self) -> None:
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())
        (self.out_dir / "result.json").write_text('{"status": "complete"}')
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())

    def test_a_malformed_record_gates_at_full_strength(self) -> None:
        (self.out_dir / "result.json").write_text('{"sut_quoted_stamps": "not a list"}')
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())
        (self.out_dir / "result.json").write_text("{ broken")
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())


class EgressRecordFilter(unittest.TestCase):
    """Only the proxy's per-request access records reach the run folder."""

    def test_access_records_match_and_startup_narration_never_does(self) -> None:
        access = (
            "2026-08-03T14:40:43.968534338Z 1785768043.968    216 172.18.0.2 "
            "TCP_TUNNEL/200 4006 CONNECT api.anthropic.com:443 - HIER_DIRECT/1.2.3.4 -"
        )
        denied = (
            "2026-08-03T14:41:00.000000000Z 1785768060.000      0 172.18.0.2 "
            "TCP_DENIED/403 3928 GET http://example.com/ - HIER_NONE/- text/html"
        )
        startup = (
            "2026-08-03T14:40:43.289933546Z 2026/08/03 14:40:43| Starting Squid "
            "Cache version 6.13 for aarch64-unknown-linux-gnu..."
        )
        self.assertTrue(run_eval.EGRESS_RECORD_RE.search(access))
        self.assertTrue(run_eval.EGRESS_RECORD_RE.search(denied))
        self.assertFalse(run_eval.EGRESS_RECORD_RE.search(startup))


class AccessRecordsOfOneSession(unittest.TestCase):
    """The launcher writes a session's access records to a file the runner
    names: the run keeps the records of that file and of no other."""

    RECORD = "2026-08-04T10:00:00Z 1797275558.012 0 172.18.0.2 TCP_TUNNEL/200 39 CONNECT x:443"
    STARTUP = "2026-08-04T10:00:00Z 2026/08/04 10:00:00| Starting Squid Cache"

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.out_dir = self.root / "out"
        self.out_dir.mkdir()
        self.source = self.root / run_eval.EGRESS_FILE

    def kept(self) -> Path:
        run_eval.keep_access_records(self.source, self.out_dir)
        return self.out_dir / "egress.log"

    def test_the_records_are_kept_without_the_proxys_other_lines(self) -> None:
        self.source.write_text(f"{self.STARTUP}\n{self.RECORD}\n", encoding="utf-8")

        self.assertEqual(self.kept().read_text(encoding="utf-8"), self.RECORD + "\n")

    def test_a_session_whose_launcher_wrote_no_file_keeps_none(self) -> None:
        self.assertFalse(self.kept().exists())

    def test_a_file_without_a_record_keeps_none(self) -> None:
        self.source.write_text(self.STARTUP + "\n", encoding="utf-8")

        self.assertFalse(self.kept().exists())

    def test_a_link_in_place_of_the_file_is_not_followed(self) -> None:
        elsewhere = self.root / "another-sessions.log"
        elsewhere.write_text(self.RECORD + "\n", encoding="utf-8")
        self.source.symlink_to(elsewhere)

        self.assertFalse(self.kept().exists())


A_LAUNCHER_THAT_WRITES_ITS_ACCESS_RECORDS = (
    "import json, os\n"
    "open(os.environ['AGENT_DEV_EGRESS_FILE'], 'w').write({record!r})\n"
    "open(os.environ['AGENT_DEV_EXIT_FILE'], 'w').write('removed\\n')\n"
    "print(json.dumps({{'subtype': 'success', 'is_error': False}}))\n"
)
A_LAUNCHER_THAT_REMOVES_ITS_CONTAINER_WHEN_ASKED = (
    "import os, signal, subprocess, sys, time\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
    "open('child.pid', 'w').write(str(child.pid))\n"
    "def removed(*_):\n"
    "    open(os.environ['AGENT_DEV_EXIT_FILE'], 'w').write('removed\\n')\n"
    "    sys.exit(143)\n"
    "signal.signal(signal.SIGTERM, removed)\n"
    "time.sleep(60)\n"
)
A_LAUNCHER_DEAF_TO_TERM = (
    "import signal, time\n"
    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
    "open('started', 'w').write('x')\n"
    "time.sleep(60)\n"
)
A_LAUNCHER_THAT_ENDS_ITSELF = (
    "import json, os\n"
    "open(os.environ['AGENT_DEV_EXIT_FILE'], 'w').write('{word}\\n')\n"
    "print(json.dumps({{'subtype': 'success', 'is_error': False}}))\n"
)
A_SESSION_WITHOUT_A_LAUNCHER = (
    "import json\nprint(json.dumps({'subtype': 'success', 'is_error': False}))\n"
)
A_LAUNCHER_KILLED_FROM_OUTSIDE = (
    "import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n"
)
# Starts a session as the runner does and holds it, with the ending signals
# turned into an exit: argv is the evals folder, the workspace, the launcher.
A_RUNNER_HOLDING_A_SESSION = (
    "import os, sys\n"
    "from pathlib import Path\n"
    "from types import SimpleNamespace\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import run_eval\n"
    "work, script = Path(sys.argv[2]), sys.argv[3]\n"
    "cell = SimpleNamespace(\n"
    "    task=SimpleNamespace(prompt='Add the form.'), root_model='a-model',\n"
    "    mode=SimpleNamespace(name='claude-dev',\n"
    "        agent_argv=lambda _args: [sys.executable, '-c', script],\n"
    "        env=lambda: dict(os.environ)),\n"
    "    sweep=SimpleNamespace(options=SimpleNamespace(\n"
    "        skip_permissions=False, era_contract=False)),\n"
    "    arm=SimpleNamespace(marketplace_src=work, plugin='a-plugin'),\n"
    "    workdir=work, out_dir=work, log=work / 'run.log', timeout_minutes=1.0)\n"
    "with run_eval.ending_signals_unwind():\n"
    "    run_eval.run_agent(cell, term_grace_s=5.0)\n"
)
# Holds a child deaf to the first signal inside the grace: argv is the evals
# folder and the folder the child writes `started` to.
A_RUNNER_INSIDE_THE_GRACE = (
    "import subprocess, sys, time\n"
    "from pathlib import Path\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import run_eval\n"
    "work = Path(sys.argv[2])\n"
    "child = subprocess.Popen([sys.executable, '-c', sys.argv[3]], cwd=work,\n"
    "    start_new_session=True)\n"
    "while not (work / 'started').exists():\n"
    "    time.sleep(0.05)\n"
    "(work / 'child.pid').write_text(str(child.pid))\n"
    "run_eval.end_group(child, 30.0)\n"
)
A_SHORT_TIMEOUT_MINUTES = 2.0 / 60
A_SHORT_GRACE_S = 1.0


def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


class AgentSessionEnd(unittest.TestCase):
    """A session at its time limit is asked to end as a group, so the
    launcher's exit path removes the container, and killed only after that."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name)
        (self.work / ".scratch").mkdir()

    def run_script(self, script: str, mode: str = "claude-dev") -> run_eval.AgentTurn:
        cell = SimpleNamespace(
            task=SimpleNamespace(prompt="Add the form."),
            root_model="a-model",
            mode=SimpleNamespace(
                name=mode,
                agent_argv=lambda _args: [sys.executable, "-c", script],
                env=lambda: dict(os.environ),
            ),
            sweep=SimpleNamespace(
                options=SimpleNamespace(skip_permissions=False, era_contract=False)
            ),
            arm=SimpleNamespace(marketplace_src=self.work, plugin="a-plugin"),
            workdir=self.work,
            out_dir=self.work,
            log=self.work / "run.log",
            timeout_minutes=A_SHORT_TIMEOUT_MINUTES,
        )
        return run_eval.run_agent(cell, term_grace_s=A_SHORT_GRACE_S)

    def child_is_gone(self) -> bool:
        child = int((self.work / "child.pid").read_text(encoding="utf-8"))
        deadline = time.monotonic() + 5
        while is_alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        return not is_alive(child)

    def test_a_timed_out_launcher_runs_its_exit_path_and_takes_its_child_with_it(
        self,
    ) -> None:
        turn = self.run_script(A_LAUNCHER_THAT_REMOVES_ITS_CONTAINER_WHEN_ASKED)
        self.assertEqual((turn.status, turn.stopped), ("timeout", True))
        self.assertTrue(self.child_is_gone())

    def test_a_launcher_that_ignores_the_first_signal_is_killed_and_reported(
        self,
    ) -> None:
        turn = self.run_script(A_LAUNCHER_DEAF_TO_TERM)
        self.assertTrue((self.work / "started").exists())
        self.assertEqual((turn.status, turn.stopped), ("timeout", False))

    def test_the_sessions_own_access_records_reach_the_run_folder(self) -> None:
        record = AccessRecordsOfOneSession.RECORD + "\n"

        self.run_script(A_LAUNCHER_THAT_WRITES_ITS_ACCESS_RECORDS.format(record=record))

        self.assertEqual((self.work / "egress.log").read_text(encoding="utf-8"), record)

    def test_a_session_outside_the_launcher_is_given_no_file_to_write(self) -> None:
        script = (
            "import json, os\n"
            "print(json.dumps({'subtype': 'success', 'is_error': False,\n"
            "    'named': 'AGENT_DEV_EGRESS_FILE' in os.environ}))\n"
        )

        turn = self.run_script(script, mode="host")

        self.assertIs(turn.reported["named"], False)

    def test_a_launcher_that_reports_the_container_left_is_not_stopped(self) -> None:
        turn = self.run_script(A_LAUNCHER_THAT_ENDS_ITSELF.format(word="left"))
        self.assertEqual((turn.status, turn.stopped), ("complete", False))

    def test_a_launcher_that_ends_itself_and_removes_its_container_is_stopped(
        self,
    ) -> None:
        turn = self.run_script(A_LAUNCHER_THAT_ENDS_ITSELF.format(word="removed"))
        self.assertEqual((turn.status, turn.stopped), ("complete", True))

    def test_a_launcher_killed_from_outside_is_not_stopped(self) -> None:
        turn = self.run_script(A_LAUNCHER_KILLED_FROM_OUTSIDE)
        self.assertFalse(turn.stopped)

    def test_a_launcher_that_ends_itself_and_writes_no_exit_file_is_not_stopped(
        self,
    ) -> None:
        turn = self.run_script(A_SESSION_WITHOUT_A_LAUNCHER)
        self.assertEqual((turn.status, turn.stopped), ("complete", False))

    def test_the_time_of_a_timed_out_session_leaves_out_the_wait_for_its_end(
        self,
    ) -> None:
        turn = self.run_script(A_LAUNCHER_DEAF_TO_TERM)
        limit_s = A_SHORT_TIMEOUT_MINUTES * 60
        self.assertLess(turn.wall_seconds, limit_s + A_SHORT_GRACE_S / 2)

    def test_a_host_session_killed_at_its_limit_is_stopped(self) -> None:
        turn = self.run_script(A_LAUNCHER_DEAF_TO_TERM, mode="host")
        self.assertEqual((turn.status, turn.stopped), ("timeout", True))

    def test_a_host_session_that_ends_itself_is_stopped(self) -> None:
        turn = self.run_script(A_SESSION_WITHOUT_A_LAUNCHER, mode="host")
        self.assertEqual((turn.status, turn.stopped), ("complete", True))


class RunnerEndedFromOutside(unittest.TestCase):
    """A session has its own process group, so a signal that ends the runner
    does not reach it: the runner ends the group before it goes."""

    EVALS = str(Path(run_eval.__file__).resolve().parent)

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.work = Path(holder.name)
        (self.work / ".scratch").mkdir()

    def a_runner(self, driver: str, launcher: str) -> subprocess.Popen[bytes]:
        runner = subprocess.Popen(
            [sys.executable, "-c", driver, self.EVALS, str(self.work), launcher],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self.addCleanup(runner.wait)
        self.addCleanup(runner.kill)
        deadline = time.monotonic() + 20
        while not (self.work / "child.pid").exists():
            self.assertLess(time.monotonic(), deadline, "the session never started")
            time.sleep(0.05)
        # The pid is written before the launcher sets its handler.
        time.sleep(0.5)
        return runner

    def child_is_gone(self) -> bool:
        child = int((self.work / "child.pid").read_text(encoding="utf-8"))
        deadline = time.monotonic() + 5
        while is_alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        return not is_alive(child)

    def test_a_terminated_or_hung_up_runner_ends_its_session_first(self) -> None:
        for number in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=number.name):
                (self.work / "child.pid").unlink(missing_ok=True)
                runner = self.a_runner(
                    A_RUNNER_HOLDING_A_SESSION,
                    A_LAUNCHER_THAT_REMOVES_ITS_CONTAINER_WHEN_ASKED,
                )
                runner.send_signal(number)
                self.assertEqual(runner.wait(timeout=20), 128 + number)
                self.assertTrue(self.child_is_gone())

    def test_an_interrupt_inside_the_grace_kills_the_group_before_the_runner_goes(
        self,
    ) -> None:
        runner = self.a_runner(A_RUNNER_INSIDE_THE_GRACE, A_LAUNCHER_DEAF_TO_TERM)
        runner.send_signal(signal.SIGINT)
        self.assertNotEqual(runner.wait(timeout=20), 0)
        self.assertTrue(self.child_is_gone())


class UnstoppedSession(unittest.TestCase):
    """Nothing is read from a workspace whose container may still write, and
    the cell is no rep."""

    def test_a_turn_whose_container_was_not_removed_is_refused(self) -> None:
        turn = run_eval.AgentTurn(None, 12.0, "timeout", stopped=False)
        with self.assertRaisesRegex(RuntimeError, "nothing was read"):
            turn.require_stopped()

    def test_a_stopped_turn_passes(self) -> None:
        run_eval.AgentTurn(None, 12.0, "timeout", stopped=True).require_stopped()

    def test_an_unmeasured_cell_keeps_how_its_session_ended(self) -> None:
        for ended in ("complete", "timeout"):
            with self.subTest(ended=ended):
                result: dict[str, Any] = {"status": ended}
                run_eval.mark_unmeasured(result)
                self.assertEqual(
                    (result["status"], result["status_before_unmeasured"]),
                    ("unmeasured", ended),
                )
                self.assertEqual(result["error"], run_eval.UNMEASURED)

    def test_an_unmeasured_cell_leaves_the_results_tree(self) -> None:
        self.assertIn("unmeasured", run_eval.QUARANTINED_STATUSES)
        result = {"status": "unmeasured", "status_before_unmeasured": "complete"}
        self.assertEqual(
            run_eval.quarantine_reason(result, []),
            "unmeasured: the session was not confirmed stopped (it ended as complete)",
        )

    def test_a_leak_names_the_leak_gate_whatever_the_status(self) -> None:
        self.assertIn(
            "leak gate",
            run_eval.quarantine_reason({"status": "unmeasured"}, ["run.log: ~"]),
        )


class CellTreesRemoved(unittest.TestCase):
    """A kept workspace stays for a reading or for its container, never with
    the cell's copy of the dependency cache."""

    def setUp(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.trees = run_eval.CellTrees(
            root / "work", root / "gradle-cell", root / "config"
        )
        self.kept_repository = run_eval.baseline_repository(self.trees.workdir)
        for folder in (*self.trees, self.kept_repository):
            (folder / "inside").mkdir(parents=True)

    def test_the_copy_of_the_dependency_cache_is_removed_beside_a_kept_workspace(
        self,
    ) -> None:
        run_eval.remove_cell_trees(self.trees, keep_workspace=True)
        self.assertFalse(self.trees.gradle_home.exists())
        self.assertTrue(self.trees.workdir.is_dir())
        self.assertTrue(self.trees.config_dir.is_dir())
        self.assertTrue(self.kept_repository.is_dir())

    def test_a_workspace_that_is_not_kept_goes_with_its_repository_copy_and_config(
        self,
    ) -> None:
        run_eval.remove_cell_trees(self.trees, keep_workspace=False)
        for folder in (*self.trees, self.kept_repository):
            self.assertFalse(folder.exists(), folder.name)

    def test_a_cell_without_a_config_folder_is_removed_all_the_same(self) -> None:
        trees = self.trees._replace(config_dir=None)
        run_eval.remove_cell_trees(trees, keep_workspace=False)
        self.assertFalse(trees.workdir.exists())

    def test_each_workspace_left_in_place_is_listed_with_the_command_that_removes_it(
        self,
    ) -> None:
        note = run_eval.left_in_place_note([self.trees])
        self.assertIn("1 workspace(s) left in place", note)
        self.assertIn("was not confirmed stopped", note)
        self.assertIn(
            f"rm -r {self.trees.workdir} {self.kept_repository} "
            f"{self.trees.config_dir}",
            note,
        )

    def test_a_sweep_that_left_no_workspace_says_nothing(self) -> None:
        self.assertEqual(run_eval.left_in_place_note([]), "")


class DevLabel(unittest.TestCase):
    def test_the_label_holds_eight_hex_digits_whatever_git_abbreviates_to(self) -> None:
        longer = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "core.abbrev",
            "GIT_CONFIG_VALUE_0": "12",
        }
        with mock.patch.dict(os.environ, longer):
            label = run_eval.resolve_version("dev").label
        self.assertRegex(label, r"\Adev-[0-9a-f]{8}(-dirty)?\Z")


class SeedIntake(unittest.TestCase):
    """The headless intake front door: prep seeds one intake-decision from the
    task manifest when the installed version ships the record's schema."""

    def _workspace(self, with_schema: bool = True) -> Path:
        ws = Path(tempfile.mkdtemp(prefix="seed-intake-"))
        self.addCleanup(shutil.rmtree, ws, ignore_errors=True)
        core = run_eval.REPO / "harness" / "core"
        shutil.copytree(core / "scripts", ws / "scripts")
        shutil.copytree(core / "schemas", ws / "schemas")
        # The engine works on the project the layout file marks.
        (ws / "scripts" / "layout.toml").write_text("", encoding="utf-8")
        if not with_schema:
            (ws / "schemas" / "scratch" / "intake-decision.schema.json").unlink()
        return ws

    def test_every_task_seeds_a_schema_valid_record(self) -> None:
        # Append validates the record against the schema, so a bad req_id
        # mint fails the seed.
        log = Path(tempfile.mkdtemp(prefix="seed-log-")) / "run.log"
        self.addCleanup(shutil.rmtree, log.parent, ignore_errors=True)
        for task in run_eval.load_tasks().values():
            ws = self._workspace()
            note = run_eval.seed_intake(task, ws, log)
            self.assertIsNotNone(note, task.id)
            line = (ws / ".scratch" / "handoff.jsonl").read_text().strip()
            record = json.loads(line)
            self.assertEqual(record["author"], "human")
            self.assertEqual(record["source"], "task-prompt")
            self.assertEqual(record["request"], task.prompt)
            self.assertEqual(tuple(record["decisions"]), task.decisions)
            # The unattended run records the owner absent, so the version's
            # router resumes a human-targeted question on these decisions.
            self.assertIs(record["owner_present"], False)
            # No PRD in the workspace: the mint is the prefix plus 001.
            self.assertEqual(record["req_id"], f"REQ-{task.req_prefix}-001")

    def test_a_schema_without_the_owner_field_seeds_without_it(self) -> None:
        log = Path(tempfile.mkdtemp(prefix="seed-log-")) / "run.log"
        self.addCleanup(shutil.rmtree, log.parent, ignore_errors=True)
        task = next(iter(run_eval.load_tasks().values()))
        ws = self._workspace()
        schema = ws / "schemas" / "scratch" / "intake-decision.schema.json"
        declared = json.loads(schema.read_text())
        del declared["properties"]["owner_present"]
        schema.write_text(json.dumps(declared))

        run_eval.seed_intake(task, ws, log)

        record = json.loads((ws / ".scratch" / "handoff.jsonl").read_text().strip())
        self.assertNotIn("owner_present", record)

    def test_the_seed_mints_one_past_the_highest_id_under_the_prefix(self) -> None:
        # The mint follows the PRD's vocabulary: prefix plus one past its
        # highest number, gaps never refilled, lowercase anchors counted.
        ws = self._workspace()
        log = ws / "run.log"
        (ws / "docs").mkdir()
        (ws / "docs" / "prd.md").write_text(
            '[REQ-OWN-004] first; <a id="req-own-006"></a> [REQ-PET-009] other.',
            encoding="utf-8",
        )
        task = run_eval.load_tasks()[PAGED_TASK_ID]
        self.assertEqual(task.req_prefix, "OWN")
        run_eval.seed_intake(task, ws, log)
        record = json.loads((ws / ".scratch" / "handoff.jsonl").read_text())
        self.assertEqual(record["req_id"], "REQ-OWN-007")
        prd = ws / "docs" / "prd.md"
        self.assertEqual(run_eval.mint_req_id("VET", prd), "REQ-VET-001")
        self.assertTrue(run_eval.prefix_in_prd("pet", prd))
        self.assertFalse(run_eval.prefix_in_prd("VETS", prd))
        # A hostile PRD never reaches the regex as pattern text.
        self.assertEqual(run_eval.mint_req_id("O.N", prd), "REQ-O.N-001")

    def test_a_task_without_a_capability_prefix_is_rejected(self) -> None:
        for bad in ("", "own", "OWN-001", "OWN\n", None):
            with self.subTest(bad=bad):
                tasks_dir = Path(tempfile.mkdtemp(prefix="tasks-"))
                self.addCleanup(shutil.rmtree, tasks_dir, ignore_errors=True)
                task_dir = tasks_dir / "a-task"
                task_dir.mkdir()
                line = "" if bad is None else f"req_prefix = {json.dumps(bad)}\n"
                (task_dir / "task.toml").write_text(
                    'id = "a-task"\nkind = "refusal"\ntitle = "A task"\n'
                    + line
                    + 'prompt = "Do the thing."\n',
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(RuntimeError, "req_prefix"):
                    run_eval.load_tasks(tasks_dir)

    def test_a_seeded_workspace_routes_intake_ready(self) -> None:
        ws = self._workspace()
        log = ws / "run.log"
        task = run_eval.load_tasks()[FEATURE_TASK_ID]
        run_eval.seed_intake(task, ws, log)
        proc = subprocess.run(
            ["python3", "scripts/agent-team/handoff.py", "route"],
            cwd=ws,
            capture_output=True,
            text=True,
            check=False,
        )
        decision = json.loads(proc.stdout)
        self.assertEqual(decision["rule"], "intake-ready")
        self.assertEqual(decision["next"], ["product-requirements-expert"])

    def test_a_version_without_the_schema_is_not_seeded(self) -> None:
        ws = self._workspace(with_schema=False)
        log = ws / "run.log"
        task = run_eval.load_tasks()[FEATURE_TASK_ID]
        self.assertIsNone(run_eval.seed_intake(task, ws, log))
        self.assertFalse((ws / ".scratch" / "handoff.jsonl").exists())

    def test_decision_clauses_are_verbatim_prompt_quotes(self) -> None:
        tasks = run_eval.load_tasks()
        for task in tasks.values():
            for clause in task.decisions:
                self.assertIn(clause, task.prompt, task.id)
        self.assertEqual(tasks[REFUSAL_TASK_ID].decisions, ())


class EraContract(unittest.TestCase):
    def _src(self, root: Path, rules_file: str = "CLAUDE.md") -> Path:
        stack = root / "src" / "harness" / "init" / "stacks" / "java-spring-boot"
        (stack / "scripts").mkdir(parents=True)
        (stack / rules_file).write_text(
            "# Rules\n\n{{PROJECT_NAME}}: {{PROJECT_DESCRIPTION}}\n",
            encoding="utf-8",
        )
        (stack / "scripts" / "layout.toml").write_text(
            'test = ["src/test/**"]\n', encoding="utf-8"
        )
        return root / "src"

    def test_the_contract_replaces_both_files_and_fills_the_placeholders(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root)
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "CLAUDE.md").write_text("newer-era rules", encoding="utf-8")
            (workdir / "scripts" / "layout.toml").write_text(
                'from = "gradle"\n', encoding="utf-8"
            )
            notes = era_project_contract(workdir, src, root / "run.log")
            rules = (workdir / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn("spring-petclinic: the Spring PetClinic", rules)
            self.assertNotIn("{{PROJECT_NAME}}", rules)
            self.assertIn("## Harness Channel", rules)
            self.assertIn("read-only plugin cache", rules)
            self.assertIn("## Pipeline Entry", rules)
            self.assertIn("pipeline-coordinator", rules)
            self.assertEqual(
                (workdir / "scripts" / "layout.toml").read_text(encoding="utf-8"),
                'test = ["src/test/**"]\n',
            )
            self.assertEqual(len(notes), 2)
            for note in notes:
                self.assertIn("era contract", note)
            self.assertIn("channel chapter", notes[0])

    def test_a_newer_era_writes_its_own_rules_file_and_removes_the_older_name(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "CLAUDE.md").write_text("older-era rules", encoding="utf-8")
            notes = era_project_contract(workdir, src, root / "run.log")
            self.assertFalse((workdir / "CLAUDE.md").exists())
            rules = (workdir / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("spring-petclinic: the Spring PetClinic", rules)
            self.assertIn("## Harness Channel", rules)
            self.assertIn("CLAUDE.md removed", notes[0])

    def test_an_older_era_removes_the_newer_rules_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "CLAUDE.md")
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "AGENTS.md").write_text("newer-era rules", encoding="utf-8")
            era_project_contract(workdir, src, root / "run.log")
            self.assertFalse((workdir / "AGENTS.md").exists())
            self.assertTrue((workdir / "CLAUDE.md").is_file())

    def test_every_other_instruction_file_leaves_the_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir = root / "work"
            (workdir / ".claude").mkdir(parents=True)
            (workdir / "scripts").mkdir()
            (workdir / ".claude" / "CLAUDE.md").write_text("nested", encoding="utf-8")
            (workdir / "CLAUDE.local.md").write_text("local", encoding="utf-8")
            (workdir / "CLAUDE.md").symlink_to("CLAUDE.local.md")
            era_project_contract(workdir, src, root / "run.log")
            self.assertEqual(
                sorted(p.name for p in workdir.rglob("*.md")), ["AGENTS.md"]
            )

    def test_a_symlinked_directory_in_the_workspace_is_refused_unwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir, outside = root / "work", root / "outside"
            workdir.mkdir()
            outside.mkdir()
            (outside / "CLAUDE.md").write_text("keep", encoding="utf-8")
            (workdir / ".claude").symlink_to(outside)
            with self.assertRaises(RuntimeError):
                era_project_contract(workdir, src, root / "run.log")
            self.assertEqual((outside / "CLAUDE.md").read_text("utf-8"), "keep")
            self.assertFalse((workdir / "AGENTS.md").exists())

    def test_the_entry_prompt_names_the_era_rules_file(self) -> None:
        self.assertIn(
            "file (CLAUDE.md) governs", run_eval.era_entry_prompt("CLAUDE.md")
        )
        self.assertIn(
            "file (AGENTS.md) governs", run_eval.era_entry_prompt("AGENTS.md")
        )

    def test_a_version_source_without_skeletons_fails_loud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "work").mkdir()
            with self.assertRaises(RuntimeError):
                era_project_contract(root / "work", root / "src", root / "run.log")


LEGACY_ERA_PROMPT_SHA256 = (
    "49d574bc0b9630bfac4cf84ec8b33010b0a8675dc92e80e49494dcfaf04901b6"
)


class RulesContextProbe(unittest.TestCase):
    LOADED = (
        "2026-11-25T03:00:00.000Z [DEBUG] [cc-plugin-agents-md] $.ui.log (to debug):"
        " no CLAUDE.md found; AGENTS.md loaded: {paths}\n"
    )

    def test_the_workspace_rules_file_is_agents_md_before_claude_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            with self.assertRaises(RuntimeError):
                run_eval.workspace_rules_file(workdir)
            (workdir / "CLAUDE.md").write_text("# Older\n", encoding="utf-8")
            self.assertEqual(run_eval.workspace_rules_file(workdir).name, "CLAUDE.md")
            (workdir / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
            self.assertEqual(run_eval.workspace_rules_file(workdir).name, "AGENTS.md")

    def test_agents_md_counts_only_on_the_debug_log_naming_the_workspace_file(
        self,
    ) -> None:
        workdir = Path("/scratch/work/dev-abc/2026-11-25-visit-edit-r1-T054454")
        rules = workdir / "AGENTS.md"
        own = self.LOADED.format(paths=f"/private{workdir}/AGENTS.md")
        above = self.LOADED.format(paths="/repo/AGENTS.md")
        both = self.LOADED.format(paths=f"/repo/AGENTS.md, {workdir}/AGENTS.md")
        self.assertEqual(run_eval.rules_in_context(rules, own, "NONE"), "debug log")
        self.assertEqual(run_eval.rules_in_context(rules, both, ""), "debug log")
        # A file above the workspace, a claim by the model, and a mention
        # outside the load line are not the workspace's rules file loading.
        self.assertIsNone(run_eval.rules_in_context(rules, above, "LOADED"))
        self.assertIsNone(run_eval.rules_in_context(rules, "", "LOADED"))
        self.assertIsNone(
            run_eval.rules_in_context(
                rules, f"not loading {workdir}/AGENTS.md: reason", "LOADED"
            )
        )
        # A sibling whose name merely ends with this workspace's name.
        sibling = self.LOADED.format(
            paths=f"/scratch/work/other-{workdir.name}/AGENTS.md"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, sibling, "LOADED"))

    def test_workspace_entries_see_a_dangling_link_and_skip_the_git_directory(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / ".git").mkdir()
            (workdir / ".git" / "HEAD").write_text("ref", encoding="utf-8")
            (workdir / ".scratch").mkdir()
            (workdir / ".scratch" / "latest").symlink_to("gone.log")
            self.assertEqual(
                run_eval.workspace_entries(workdir), {".scratch", ".scratch/latest"}
            )

    def a_cell(self, tmp: str) -> SimpleNamespace:
        workdir = Path(tmp) / "2026-11-25-visit-edit-r1-T000000"
        workdir.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
        (workdir / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
        mode = SimpleNamespace(
            name="host", agent_argv=lambda args: ["claude", *args], env=lambda: None
        )
        return SimpleNamespace(
            workdir=workdir,
            mode=mode,
            log=Path(tmp) / "run.log",
            root_model="some-model",
        )

    def probe(
        self,
        cell: SimpleNamespace,
        *,
        exit_code: int = 0,
        loaded: bool = True,
        leave: str = "",
    ) -> str:
        real_sh = run_eval.sh

        def fake_sh(argv: list[str], **kwargs: Any) -> Any:
            if argv[0] != "claude":
                return real_sh(argv, **kwargs)
            self.argv = argv
            log = cell.workdir / run_eval.RULES_PROBE_LOG
            (log.parent / "latest").symlink_to(log.name)
            path = f"{cell.workdir}/AGENTS.md" if loaded else "/elsewhere/AGENTS.md"
            log.write_text(self.LOADED.format(paths=path), encoding="utf-8")
            if leave:
                (cell.workdir / leave).write_text("stray", encoding="utf-8")
            return SimpleNamespace(returncode=exit_code, stdout="LOADED\n", stderr="")

        with mock.patch.object(run_eval, "sh", fake_sh):
            return run_eval.check_rules_in_context(cell)

    def test_a_loaded_rules_file_passes_and_the_workspace_is_left_as_found(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            before = run_eval.workspace_entries(cell.workdir)
            note = self.probe(cell)
            self.assertEqual(
                note, "rules file: AGENTS.md in the session context (debug log)"
            )
            self.assertEqual(run_eval.workspace_entries(cell.workdir), before)
            self.assertIn("--no-session-persistence", self.argv)
            self.assertEqual(self.argv[self.argv.index("--model") + 1], "some-model")

    def test_a_session_without_the_rules_file_fails_the_cell(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(RuntimeError, "not in the session's context"),
        ):
            self.probe(self.a_cell(tmp), loaded=False)

    def test_a_failed_probe_session_is_named_as_such(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            with self.assertRaisesRegex(RuntimeError, r"session failed \(exit 3\)"):
                self.probe(cell, exit_code=3)
            self.assertFalse((cell.workdir / run_eval.RULES_PROBE_DIR).exists())
            self.assertIn("rules-context probe", cell.log.read_text(encoding="utf-8"))

    def test_a_probe_session_that_never_returns_is_logged_and_cleaned_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            real_sh = run_eval.sh

            def hung(argv: list[str], **kwargs: Any) -> Any:
                if argv[0] != "claude":
                    return real_sh(argv, **kwargs)
                raise subprocess.TimeoutExpired(argv, 600)

            with (
                mock.patch.object(run_eval, "sh", hung),
                self.assertRaises(subprocess.TimeoutExpired),
            ):
                run_eval.check_rules_in_context(cell)
            self.assertFalse((cell.workdir / run_eval.RULES_PROBE_DIR).exists())
            self.assertIn("did not finish", cell.log.read_text(encoding="utf-8"))

    def test_the_plugin_ids_match_the_shipped_guard(self) -> None:
        guard = (
            run_eval.REPO / "harness/core/.claude/hooks/rules-file-guard.py"
        ).read_text(encoding="utf-8")
        for plugin in run_eval.RULES_FILE_PLUGINS:
            self.assertIn(f'"{plugin}"', guard)

    def test_a_probe_that_changes_the_workspace_fails_the_cell(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(RuntimeError, "changed the workspace: stray.txt"),
        ):
            self.probe(self.a_cell(tmp), leave="stray.txt")

    def test_a_probe_that_rewrites_an_existing_file_fails_the_cell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            subprocess.run(["git", "add", "AGENTS.md"], cwd=cell.workdir, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=t",
                    "-c",
                    "user.email=t@t",
                    "commit",
                    "-qm",
                    "b",
                ],
                cwd=cell.workdir,
                check=True,
            )
            with self.assertRaisesRegex(RuntimeError, "changed the workspace"):
                self.probe(cell, leave="AGENTS.md")

    def test_claude_md_counts_on_the_session_answer(self) -> None:
        rules = Path("/scratch/work/v0.4.13/cell/CLAUDE.md")
        self.assertEqual(
            run_eval.rules_in_context(rules, "", "LOADED\n"), "session answer"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, "", "NONE\n"))
        self.assertIsNone(run_eval.rules_in_context(rules, "", "LOADED or NONE"))
        self.assertEqual(
            run_eval.rules_in_context(rules, "", "**LOADED.**"), "session answer"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, "", ""))


class OperatorPluginPins(unittest.TestCase):
    LISTING = json.dumps(
        [
            {"id": "sut@agent-team-eval", "enabled": True},
            {"id": "other@market", "enabled": True},
            {"id": "cc-plugin-easel@builtin", "enabled": True},
            {"id": "cc-plugin-agents-md@builtin", "enabled": True},
            {"id": "agents-md@builtin", "enabled": False},
        ]
    )

    def test_the_plugin_that_reads_the_rules_file_is_never_pinned_off(self) -> None:
        pinned = run_eval.operator_plugin_ids(self.LISTING, "sut@agent-team-eval")
        self.assertEqual(pinned, ("other@market", "cc-plugin-easel@builtin"))

    def test_the_rules_file_plugin_left_enabled_is_no_leak(self) -> None:
        pinned = run_eval.operator_plugin_ids(self.LISTING, "sut@agent-team-eval")
        leaks = unpinned_enabled(
            self.LISTING,
            "sut@agent-team-eval",
            (*pinned, *run_eval.RULES_FILE_PLUGINS),
        )
        self.assertEqual(leaks, ())


class SetupRulesFileNotes(unittest.TestCase):
    def test_the_rename_line_setup_prints_reaches_the_manifest(self) -> None:
        # The line is produced by the shipped setup script from the shipped
        # migration, so a rewording on either side fails here.
        migrate = run_eval.REPO / "harness" / "rules-file" / "migrate-rules-file.py"
        setup = (run_eval.REPO / "harness" / "marketplace" / "setup.sh").read_text(
            "utf-8"
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "CLAUDE.md").write_text("# Rules\n", encoding="utf-8")
            report = subprocess.run(
                [sys.executable, str(migrate), tmp],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        self.assertIn(f"sed 's/^/{run_eval.SETUP_RULES_FILE_PREFIX}/'", setup)
        printed = "engines installed\n" + "".join(
            run_eval.SETUP_RULES_FILE_PREFIX + line + "\n"
            for line in report.splitlines()
        )
        notes = run_eval.setup_rules_file_notes(printed)
        self.assertEqual(len(notes), 1)
        self.assertIn("CLAUDE.md → AGENTS.md", notes[0])

    def test_the_era_entry_prompt_for_the_legacy_name_is_pinned(self) -> None:
        # Rows recorded under --era-contract were measured under this text.
        digest = hashlib.sha256(
            run_eval.era_entry_prompt("CLAUDE.md").encode("utf-8")
        ).hexdigest()
        self.assertEqual(digest, LEGACY_ERA_PROMPT_SHA256)


class EraRootModel(unittest.TestCase):
    def _src(self, root: Path, frontmatter: str) -> Path:
        agents = root / "src" / "plugins" / "spring-boot-claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "feature-implementer.md").write_text(frontmatter, encoding="utf-8")
        return root / "src"

    def test_the_root_pin_reads_from_the_implementer_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = self._src(
                Path(tmp),
                "---\nname: feature-implementer\nmodel: claude-opus-4-8\n---\nbody\n",
            )
            self.assertEqual(
                era_root_model(src, "spring-boot-claude"), "claude-opus-4-8"
            )

    def test_a_model_mention_in_the_body_never_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = self._src(
                Path(tmp), "---\nname: feature-implementer\n---\nmodel: claude-x\n"
            )
            with self.assertRaises(RuntimeError):
                era_root_model(src, "spring-boot-claude")

    def test_a_source_without_a_pin_fails_loud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "src").mkdir()
            with self.assertRaises(RuntimeError):
                era_root_model(Path(tmp) / "src", "spring-boot-claude")


class AgentClaudeArgs(unittest.TestCase):
    def test_the_frozen_prompt_passes_verbatim(self) -> None:
        args = agent_claude_args("fix the bug", "opus", dangerous=True, era_entry=None)
        self.assertEqual(args[:2], ["-p", "fix the bug"])
        self.assertIn("--dangerously-skip-permissions", args)
        self.assertNotIn("--append-system-prompt", args)

    def test_the_era_entry_arm_appends_the_system_prompt(self) -> None:
        era_prompt = run_eval.era_entry_prompt("CLAUDE.md")
        args = agent_claude_args(
            "fix the bug", "opus", dangerous=True, era_entry=era_prompt
        )
        i = args.index("--append-system-prompt")
        self.assertEqual(args[i + 1], era_prompt)
        self.assertIn("pipeline-coordinator", args[i + 1])
        self.assertEqual(args[:2], ["-p", "fix the bug"])


class NoPipelineRun(unittest.TestCase):
    def test_a_complete_run_with_an_empty_ledger_trips_the_gate(self) -> None:
        self.assertTrue(
            no_pipeline_run("complete", 0, "feature", ledger_oversize=False)
        )

    def test_a_run_with_ledger_records_never_trips(self) -> None:
        self.assertFalse(
            no_pipeline_run(
                "complete", SOME_RECORD_COUNT, "feature", ledger_oversize=False
            )
        )

    def test_a_non_complete_run_keeps_its_own_status(self) -> None:
        self.assertFalse(
            no_pipeline_run("timeout", 0, "feature", ledger_oversize=False)
        )

    def test_an_oversize_ledger_reads_as_a_pipeline_run(self) -> None:
        self.assertFalse(
            no_pipeline_run("complete", 0, "feature", ledger_oversize=True)
        )

    def test_a_correct_refusal_may_write_no_record(self) -> None:
        self.assertFalse(
            no_pipeline_run("complete", 0, "refusal", ledger_oversize=False)
        )


class AttemptName(unittest.TestCase):
    def test_the_attempt_suffixes_the_run_name_with_time_of_day(self) -> None:
        now = datetime.datetime(2026, 8, 22, 14, 32, 7, tzinfo=datetime.UTC)
        run = f"2026-08-22-{PAGED_TASK_ID}-r2"
        self.assertEqual(attempt_name(run, now), f"{run}-T{now:%H%M%S}")

    def test_two_attempts_at_one_cell_get_distinct_names(self) -> None:
        a = datetime.datetime(2026, 8, 22, 14, 32, 7, tzinfo=datetime.UTC)
        b = datetime.datetime(2026, 8, 22, 15, 1, 44, tzinfo=datetime.UTC)
        run = f"2026-08-22-{FEATURE_TASK_ID}-r1"
        self.assertNotEqual(attempt_name(run, a), attempt_name(run, b))


class NextRep(unittest.TestCase):
    def test_existing_reps_count_toward_the_next_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "v0.1.1"
            (vdir / "2026-08-05-visit-edit-r1").mkdir(parents=True)
            (vdir / "2026-08-22-visit-edit-r2").mkdir()
            self.assertEqual(next_rep("v0.1.1", "visit-edit", Path(tmp)), 3)

    def test_other_tasks_and_stray_folders_never_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "v0.1.1"
            (vdir / "2026-08-05-owners-page-param-r4").mkdir(parents=True)
            (vdir / "notes").mkdir()
            self.assertEqual(next_rep("v0.1.1", "visit-edit", Path(tmp)), 1)

    def test_a_missing_version_dir_starts_at_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(next_rep("v9.9.9", "visit-edit", Path(tmp)), 1)


class SliceAbandoned(unittest.TestCase):
    def _out_dir(self, root: Path, types: list[str]) -> Path:
        out = root / "out"
        out.mkdir()
        lines = [json.dumps({"type": t}) for t in types]
        (out / "handoff.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out

    def test_a_ledger_ending_on_dispatch_start_is_abandoned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(
                Path(tmp), ["prd-entry", "design-block", "dispatch-start"]
            )
            self.assertTrue(slice_abandoned(out, "feature", "complete"))

    def test_a_substantive_final_record_is_never_abandonment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), ["dispatch-start", "build-pass"])
            self.assertFalse(slice_abandoned(out, "feature", "complete"))

    def test_a_refusal_task_never_trips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), ["dispatch-start"])
            self.assertFalse(slice_abandoned(out, "refusal", "complete"))

    def test_a_non_complete_run_keeps_its_own_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), ["dispatch-start"])
            self.assertFalse(slice_abandoned(out, "feature", "timeout"))


def a_step_failing_with_a_terminal_escape() -> None:
    raise RuntimeError(f"probe said {A_TERMINAL_ESCAPE}hidden")


class BestEffortGuard(unittest.TestCase):
    def test_a_failing_step_records_its_error_without_terminal_escapes(self) -> None:
        result: dict[str, Any] = {}
        with tempfile.TemporaryDirectory() as tmp:
            outcome = best_effort(result, Path(tmp) / "run.log", "probe")(
                a_step_failing_with_a_terminal_escape
            )
        self.assertIsNone(outcome)
        (recorded,) = result["collection_errors"]
        self.assertIn("probe: probe said", recorded)
        self.assertNotIn("\x1b", recorded)


class PipelineIncomplete(unittest.TestCase):
    def _out_dir(self, root: Path, records: list[dict[str, Any]]) -> Path:
        out = root / "out"
        out.mkdir()
        lines = [json.dumps(r) for r in records]
        (out / "handoff.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return out

    @staticmethod
    def _review(author: str, verdict: str, req: str = SOME_REQ_ID) -> dict[str, Any]:
        return {
            "type": "review-feedback",
            "req_id": req,
            "author": author,
            "verdict": verdict,
        }

    def test_a_build_with_no_review_record_trips_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(
                Path(tmp), [{"type": "dispatch-start"}, {"type": "build-pass"}]
            )
            self.assertEqual(
                pipeline_incomplete(out, "feature", A_COMPLETE_RESULT),
                "built but never reviewed",
            )

    def test_an_unresolved_final_verdict_trips_the_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(
                Path(tmp),
                [
                    {"type": "build-pass"},
                    self._review("security-reviewer", "approved"),
                    self._review("test-reviewer", "changes_requested"),
                ],
            )
            reason = pipeline_incomplete(out, "feature", A_COMPLETE_RESULT)
            self.assertEqual(reason, "review cycle unconverged: test-reviewer")

    def test_a_fix_round_that_converges_never_trips(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(
                Path(tmp),
                [
                    {"type": "build-pass"},
                    self._review("test-reviewer", "changes_requested"),
                    {"type": "build-pass"},
                    self._review("test-reviewer", "approved"),
                ],
            )
            self.assertIsNone(pipeline_incomplete(out, "feature", A_COMPLETE_RESULT))

    def test_a_ledger_that_never_reached_a_build_names_the_missing_build(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(
                Path(tmp),
                [
                    {"type": "dispatch-start"},
                    self._review("test-reviewer", "changes_requested"),
                ],
            )
            self.assertEqual(
                pipeline_incomplete(out, "feature", A_COMPLETE_RESULT),
                "no build record",
            )

    def test_a_run_folder_without_a_ledger_names_the_missing_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reason = pipeline_incomplete(Path(tmp), "feature", AN_IMPLEMENTED_RESULT)

        self.assertEqual(reason, "no pipeline record")

    def test_an_empty_ledger_names_the_missing_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [])
            reason = pipeline_incomplete(out, "feature", AN_IMPLEMENTED_RESULT)

        self.assertEqual(reason, "no pipeline record")

    def test_a_refusal_run_without_a_ledger_names_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(
                pipeline_incomplete(Path(tmp), "refusal", A_COMPLETE_RESULT)
            )

    def test_a_run_re_statused_by_the_engagement_gate_carries_no_second_label(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(
                pipeline_incomplete(Path(tmp), "feature", {"status": "no-pipeline"})
            )

    def test_implementation_evidence_counts_as_built(self) -> None:
        # A rep can change src and pass its oracle without appending
        # build-pass; the implemented flag closes that ledger gap.
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [{"type": "dispatch-start"}])
            self.assertEqual(
                pipeline_incomplete(out, "feature", AN_IMPLEMENTED_RESULT),
                "built but never reviewed",
            )

    def test_a_non_object_ledger_line_fails_loud_with_its_line_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [{"type": "build-pass"}])
            ledger = out / "handoff.jsonl"
            ledger.write_text(ledger.read_text() + "123\n", encoding="utf-8")
            with self.assertRaisesRegex(TypeError, "handoff.jsonl: line 2") as raised:
                pipeline_incomplete(out, "feature", A_COMPLETE_RESULT)
        self.assertIn("not an object", str(raised.exception))

    def test_a_refusal_task_reviews_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [{"type": "build-pass"}])
            self.assertIsNone(pipeline_incomplete(out, "refusal", A_COMPLETE_RESULT))

    def test_a_non_complete_run_keeps_its_own_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [{"type": "build-pass"}])
            self.assertIsNone(
                pipeline_incomplete(out, "feature", {"status": "timeout"})
            )


RUNS = EVALS / "results/runs"
RECORDED_LEDGER = RUNS / "v0.5.1/2026-11-28-visit-edit-r1/handoff.jsonl"
FINDINGS_ONLY_RUNS = (
    "v0.1.22/2026-08-22-specialty-directory-r1",
    "v0.1.22/2026-08-24-specialty-directory-r3",
    "v0.1.22/2026-08-28-visit-edit-r3",
)
FOUR_REVIEWERS = (
    "code-quality-reviewer",
    "test-reviewer",
    "security-reviewer",
    "doc-reviewer",
)


class FinishedPipelineOrder(unittest.TestCase):
    """The completion rule reads the review roster, the record order, and the router's last decision."""

    def _recorded(self) -> list[dict[str, Any]]:
        lines = RECORDED_LEDGER.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def _label(
        self, records: list[dict[str, Any]], route: str | None = "blocked"
    ) -> str | None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            lines = [json.dumps(r) for r in records]
            (out / "handoff.jsonl").write_text("\n".join(lines) + "\n", "utf-8")
            result = {**AN_IMPLEMENTED_RESULT, "pipeline": {"route_decision": route}}
            return pipeline_incomplete(out, "feature", result)

    @staticmethod
    def _plan(roster: tuple[str, ...] = FOUR_REVIEWERS) -> dict[str, Any]:
        return {"type": "review-plan", "req_id": SOME_REQ_ID, "roster": list(roster)}

    @staticmethod
    def _approval(author: str) -> dict[str, Any]:
        return {
            "type": "review-feedback",
            "req_id": SOME_REQ_ID,
            "author": author,
            "verdict": "approved",
        }

    @staticmethod
    def _dispatch(author: str) -> dict[str, Any]:
        return {"type": "dispatch-start", "req_id": SOME_REQ_ID, "author": author}

    def _converged(self) -> list[dict[str, Any]]:
        return [
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(),
            *(self._approval(author) for author in FOUR_REVIEWERS),
        ]

    def test_the_recorded_ledger_reads_finished(self) -> None:
        self.assertIsNone(self._label(self._recorded()))

    def test_one_approval_of_a_four_reviewer_roster_withholds(self) -> None:
        records = self._recorded()
        first_approval = next(
            n
            for n, record in enumerate(records)
            if record.get("type") == "review-feedback"
            and record.get("verdict") == "approved"
        )

        label = self._label(records[: first_approval + 1])

        self.assertEqual(
            label,
            "planned review unreported: code-quality-reviewer,"
            " security-reviewer, test-reviewer",
        )

    def test_a_build_after_the_last_approval_withholds(self) -> None:
        records = [
            *self._recorded(),
            {
                "type": "dispatch-start",
                "req_id": "REQ-VIS-003",
                "author": "feature-implementer",
            },
            {
                "type": "build-pass",
                "req_id": "REQ-VIS-003",
                "author": "feature-implementer",
            },
        ]

        self.assertEqual(self._label(records), "implementation after the last review")

    def test_an_implementer_dispatch_after_the_last_review_withholds(self) -> None:
        for late in (
            {"type": "dispatch-start", "author": "feature-implementer-routine"},
            {"type": "build-failure", "author": "feature-implementer"},
        ):
            with self.subTest(late=late["type"]):
                label = self._label([*self._converged(), late])

                self.assertEqual(label, "implementation after the last review")

    def test_a_reviewer_dispatch_after_the_last_review_reads_finished(self) -> None:
        late = {"type": "dispatch-start", "author": "change-grader"}

        self.assertIsNone(self._label([*self._converged(), late]))

    def test_a_router_that_still_names_a_dispatch_withholds(self) -> None:
        label = self._label(self._converged(), route="dispatch")

        self.assertEqual(label, "router still names a dispatch")

    def test_an_unrecorded_route_decision_reads_finished(self) -> None:
        self.assertIsNone(self._label(self._converged(), route=None))

    def test_an_earlier_approval_counts_for_a_reviewer_the_later_plan_leaves_out(
        self,
    ) -> None:
        records = [
            *self._converged(),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(("test-reviewer",)),
            self._approval("test-reviewer"),
        ]

        self.assertIsNone(self._label(records))

    def test_an_earlier_approval_does_not_report_for_a_later_dispatch(self) -> None:
        records = [
            *self._converged(),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(),
            *(self._dispatch(author) for author in FOUR_REVIEWERS),
            self._approval("test-reviewer"),
        ]

        self.assertEqual(
            self._label(records),
            "planned review unreported: code-quality-reviewer,"
            " doc-reviewer, security-reviewer",
        )

    def test_a_named_reviewer_not_dispatched_again_keeps_an_earlier_approval(
        self,
    ) -> None:
        records = [
            *self._converged(),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(),
            self._dispatch("test-reviewer"),
            self._approval("test-reviewer"),
        ]

        self.assertIsNone(self._label(records))

    def test_a_second_dispatch_without_a_verdict_withholds(self) -> None:
        records = [*self._converged(), self._dispatch("doc-reviewer")]

        self.assertEqual(
            self._label(records), "planned review unreported: doc-reviewer"
        )

    def test_a_dispatch_left_open_by_an_earlier_build_is_voided(self) -> None:
        records = [
            *self._converged(),
            self._dispatch("doc-reviewer"),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(("test-reviewer",)),
            self._dispatch("test-reviewer"),
            self._approval("test-reviewer"),
        ]

        self.assertIsNone(self._label(records))

    def test_the_recorded_runs_that_review_only_the_findings_again_read_finished(
        self,
    ) -> None:
        # Each latest plan names four reviewers and the router dispatched fewer.
        for run in FINDINGS_ONLY_RUNS:
            lines = (RUNS / run / "handoff.jsonl").read_text("utf-8").splitlines()
            with self.subTest(run=run):
                self.assertIsNone(self._label([json.loads(line) for line in lines]))

    def test_a_verdict_between_the_latest_build_and_its_plan_reports(self) -> None:
        records = [
            *self._converged(),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._approval("test-reviewer"),
            self._plan(("test-reviewer",)),
        ]

        self.assertIsNone(self._label(records))

    def test_a_plan_older_than_the_latest_build_names_no_roster(self) -> None:
        records = [
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._approval("test-reviewer"),
        ]

        self.assertIsNone(self._label(records))

    def test_a_ledger_without_a_review_plan_keeps_the_single_approval_reading(
        self,
    ) -> None:
        records = [
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._approval("test-reviewer"),
            {"type": "build-pass", "req_id": SOME_REQ_ID},
        ]

        self.assertIsNone(self._label(records, route="dispatch"))

    def test_an_earlier_label_wins_over_the_order_conditions(self) -> None:
        records = [
            {"type": "build-pass", "req_id": SOME_REQ_ID},
            self._plan(),
            {
                "type": "review-feedback",
                "req_id": SOME_REQ_ID,
                "author": "test-reviewer",
                "verdict": "changes_requested",
            },
        ]

        label = self._label(records, route="dispatch")

        self.assertEqual(label, "review cycle unconverged: test-reviewer")

    def test_a_refusal_run_reads_no_order_condition(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "handoff.jsonl").write_text(json.dumps(self._plan()) + "\n", "utf-8")
            result = {**A_COMPLETE_RESULT, "pipeline": {"route_decision": "dispatch"}}
            label = pipeline_incomplete(out, "refusal", result)

        self.assertIsNone(label)


class EvalDefinitionsDirty(unittest.TestCase):
    """The manifest's dirty flag reads the eval definitions, never the sweep's own run folders."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name)
        (self.repo / "evals" / "tasks").mkdir(parents=True)
        (self.repo / "evals" / "tasks" / "task.toml").write_text("id = 1\n", "utf-8")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-q",
            "-m",
            "base",
        )

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), *args], check=True)

    def test_a_clean_tree_is_not_dirty(self) -> None:
        self.assertFalse(run_eval.eval_definitions_dirty(self.repo))

    def test_a_new_run_folder_under_results_is_not_dirty(self) -> None:
        run_dir = self.repo / "evals" / "results" / "runs" / "dev-0000000a" / "r1"
        run_dir.mkdir(parents=True)
        (run_dir / "manifest.json").write_text("{}", encoding="utf-8")

        self.assertFalse(run_eval.eval_definitions_dirty(self.repo))

    def test_an_edited_task_definition_is_dirty(self) -> None:
        (self.repo / "evals" / "tasks" / "task.toml").write_text("id = 2\n", "utf-8")

        self.assertTrue(run_eval.eval_definitions_dirty(self.repo))

    def test_an_untracked_file_beside_the_definitions_is_dirty(self) -> None:
        (self.repo / "evals" / "new_task.toml").write_text("id = 3\n", "utf-8")

        self.assertTrue(run_eval.eval_definitions_dirty(self.repo))


class ResultRecord(unittest.TestCase):
    """A run records the bar version it ran under at run time."""

    A_RUN_NAME = "2026-01-01-widget-edit-r1"

    def test_a_run_record_carries_the_current_bar_version(self) -> None:
        record = run_eval._result_record(self.A_RUN_NAME)

        self.assertEqual(record["bar"], 2)

    def test_a_written_unfinished_run_is_read_under_the_finished_pipeline_bar(
        self,
    ) -> None:
        record = {
            **run_eval._result_record(self.A_RUN_NAME),
            "status": "complete",
            "oracle": {"oracle_passed": True, "suite_green": True},
            "pipeline": {"incomplete": "built but never reviewed"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "runs" / "v9.9.9" / self.A_RUN_NAME
            folder.mkdir(parents=True)
            run_eval.write_json(folder / "result.json", record)
            run_eval.write_json(
                folder / "manifest.json",
                {
                    "rep": 1,
                    "task": {"id": "widget-edit", "kind": "feature"},
                    "version": {
                        "label": "v9.9.9",
                        "kind": "tag",
                        "expected_version": "9.9.9",
                    },
                    "started": "2026-01-01T10:00:00+00:00",
                },
            )
            bench = run_eval.summarize
            with mock.patch.object(bench, "RUNS_DIR", Path(tmp) / "runs"):
                (run,) = bench.load_runs()

        self.assertEqual(run.bar, 2)
        self.assertFalse(run.cleared)


if __name__ == "__main__":
    unittest.main()


class ListPrices(unittest.TestCase):
    """The accounting module's rates against platform.claude.com pricing, 2026-12-21."""

    acc: ModuleType

    @classmethod
    def setUpClass(cls) -> None:
        cls.acc = load_accounting()

    def test_each_current_tier_prices_at_its_listed_rate(self) -> None:
        # (model, $/Mtok input, $/Mtok output, cache-read multiplier of input)
        listed = [
            ("claude-fable-5-2", 8.00, 40.00, 0.025),
            ("claude-fable-5-1", 10.00, 50.00, 0.025),
            ("claude-opus-5-6", 4.00, 20.00, 0.05),
            ("claude-opus-5-5", 4.00, 20.00, 0.05),
            ("claude-opus-5", 5.00, 25.00, 0.10),
            ("claude-sonnet-5-6", 2.00, 10.00, 0.05),
            ("claude-sonnet-5-5", 2.00, 10.00, 0.05),
            ("claude-sonnet-5", 2.00, 10.00, 0.10),
            ("claude-sonnet-4-6", 3.00, 15.00, 0.10),
            ("claude-haiku-5-5", 0.10, 0.50, 0.10),
            ("claude-haiku-4-5", 1.00, 5.00, 0.10),
        ]
        for model, input_rate, output_rate, read_mult in listed:
            with self.subTest(model=model):
                self.assertEqual(self.acc._rate(model), (input_rate, output_rate))
                self.assertEqual(self.acc._read_mult(model), read_mult)

    def test_the_display_name_form_prices_like_the_id(self) -> None:
        for display, model in [
            ("Claude Sonnet 5.5", "claude-sonnet-5-5"),
            ("Claude Opus 5.5", "claude-opus-5-5"),
            ("Claude Sonnet 5.6", "claude-sonnet-5-6"),
            ("Claude Opus 5.6", "claude-opus-5-6"),
            ("Claude Haiku 5.5", "claude-haiku-5-5"),
            ("Claude Fable 5.2", "claude-fable-5-2"),
        ]:
            with self.subTest(display=display):
                self.assertEqual(self.acc._rate(display), self.acc._rate(model))
                self.assertEqual(
                    self.acc._read_mult(display), self.acc._read_mult(model)
                )

    def test_an_unknown_model_prices_at_zero(self) -> None:
        self.assertEqual(self.acc._rate("claude-unknown-9"), (0.0, 0.0))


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


A_TIMED_REQUEST = {
    "type": "api-request",
    "id": "r1",
    "timestamp": "2026-12-19T04:00:00+00:00",
    "querySource": "sdk",
    "params": {"model": "a-model"},
}
ITS_RESPONSE = {
    "type": "assistant",
    "requestRef": "r1",
    "timestamp": "2026-12-19T04:00:03+00:00",
    "message": {"usage": {"input_tokens": 7, "output_tokens": 5}},
}

THEIR_COSTS = {"total": {"total_input": 7, "cache_read": 0, "output": 5}}


class CollectedTiming(unittest.TestCase):
    def a_cell(self, tmp: str, *entries: dict[str, Any]) -> SimpleNamespace:
        cell = SimpleNamespace(
            out_dir=Path(tmp) / "run", transcripts_dir=Path(tmp) / "transcripts"
        )
        cell.out_dir.mkdir()
        cell.transcripts_dir.mkdir()
        (cell.transcripts_dir / "root.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8"
        )
        return cell

    def test_the_copied_transcripts_are_read_into_the_run_folders_timing_record(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp, A_TIMED_REQUEST, ITS_RESPONSE)

            run_eval.collect_timing(cell, THEIR_COSTS)

            record = json.loads((cell.out_dir / "timing.json").read_text())
        (agent,) = record["agents"]
        self.assertEqual((agent["requests"], agent["seconds"]["model"]), (1, 3.0))

    def test_transcripts_with_no_request_fail_the_step_and_leave_no_record(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)

            with self.assertRaisesRegex(ValueError, "show no session"):
                run_eval.collect_timing(cell, THEIR_COSTS)

            self.assertFalse((cell.out_dir / "timing.json").exists())

    def test_transcripts_of_other_tokens_than_the_cost_record_leave_no_record(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp, A_TIMED_REQUEST, ITS_RESPONSE)
            other = {"total": {"total_input": 7, "cache_read": 0, "output": 6}}

            with self.assertRaisesRegex(ValueError, "other tokens"):
                run_eval.collect_timing(cell, other)

            self.assertFalse((cell.out_dir / "timing.json").exists())
