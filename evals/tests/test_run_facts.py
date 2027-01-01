"""Unit suite for the facts the runner reads from a finished session: its ledger, patch, stages, and timing."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any
from unittest import mock

import run_eval
from records import bench_paths, run_records
from run_eval import (
    EVALS,
    MAX_LEDGER_BYTES,
    MAX_STAGE_MARKS,
    commit_baseline,
    consultation_requests,
    implementer_windows,
    load_accounting,
    no_pipeline_run,
    parse_numstat,
    pipeline_incomplete,
    sanitize_patch,
    slice_abandoned,
    stage_slices,
    sut_commit_stamps,
)

from tests.folders import a_folder
from tests.support import DEEPLY_NESTED_JSON, SOME_MODEL, SOME_REQ_ID

SOME_RECORD_COUNT = 19
# The separators a JSON writer leaves unescaped inside a string.
UNESCAPED_SEPARATORS = ("\u2028", "\u2029", "\x85")
THE_SEED_ALONE = 1
A_COMPLETE_RESULT: dict[str, Any] = {"status": "complete"}
AN_IMPLEMENTED_RESULT: dict[str, Any] = {
    "status": "complete",
    "diff": {"src_files_changed": 1},
}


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

    def test_the_records_the_runner_seeded_are_counted_before_the_session(
        self,
    ) -> None:
        self.ledger.write_text('{"type": "intake-decision"}\n', encoding="utf-8")

        self.assertEqual(run_eval.seeded_records(self.workdir), THE_SEED_ALONE)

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

    def test_a_record_from_before_the_first_usage_row_adds_no_wall_to_the_next_slice(
        self,
    ) -> None:
        seeded, session_start, first_record = 0, 5, 7
        ledger = a_ledger_of(
            self,
            [
                {"type": "intake-decision", "ts": minute_stamp(seeded)},
                {"type": "prd-entry", "ts": minute_stamp(first_record)},
            ],
        )

        slices = stage_slices(
            self.acc, ledger, [a_usage_row(self.acc, session_start, 10)]
        )

        self.assertEqual(
            [s["wall_seconds"] for s in slices],
            [0.0, float((first_record - session_start) * 60)],
        )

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


class SubstrateGates(unittest.TestCase):
    """An era arm's run is relabelled by the records its session wrote."""

    def relabelled(self, entries: int) -> str:
        cell = SimpleNamespace(
            workdir=a_folder(self),
            out_dir=a_folder(self),
            task=SimpleNamespace(kind="feature"),
        )
        result: dict[str, Any] = {"status": "complete"}
        run_eval._apply_substrate_gates(cell, result, entries, THE_SEED_ALONE)
        return str(result["status"])

    def test_a_ledger_holding_the_runners_seed_alone_trips_the_gate(self) -> None:
        self.assertEqual(self.relabelled(THE_SEED_ALONE), "no-pipeline")

    def test_a_record_beside_the_seed_keeps_the_run(self) -> None:
        self.assertEqual(self.relabelled(THE_SEED_ALONE + 1), "complete")


class Collection(unittest.TestCase):
    def test_a_broken_ledger_on_an_era_arm_is_a_collection_error_and_no_lost_rep(
        self,
    ) -> None:
        out_dir = a_folder(self)
        (out_dir / "handoff.jsonl").write_text('"no object"\n', encoding="utf-8")
        cell = SimpleNamespace(
            workdir=a_folder(self),
            out_dir=out_dir,
            log=out_dir / "run.log",
            task=SimpleNamespace(kind="feature"),
            arm=None,
            sweep=SimpleNamespace(options=SimpleNamespace(era_contract=True)),
        )
        result: dict[str, Any] = {"status": "complete", "agent": {}}

        with (
            mock.patch.object(run_eval, "collect_handoff", return_value=2),
            mock.patch.object(run_eval, "collect_costs", return_value=None),
            mock.patch.object(run_eval, "cell_route", return_value=None),
        ):
            run_eval._collect(cell, result, None, THE_SEED_ALONE)  # type: ignore[arg-type]

        self.assertIn("not an object", result["collection_errors"][0])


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

    def test_a_separator_inside_a_record_does_not_cut_the_record(self) -> None:
        for separator in UNESCAPED_SEPARATORS:
            with (
                self.subTest(separator=separator),
                tempfile.TemporaryDirectory() as tmp,
            ):
                out = self._out_dir(Path(tmp), [])
                unconverged = self._review("test-reviewer", "changes_requested")
                unconverged["summary"] = f"a line{separator}another"
                lines = [
                    json.dumps(record, ensure_ascii=False)
                    for record in ({"type": "build-pass"}, unconverged)
                ]
                (out / "handoff.jsonl").write_text("\n".join(lines) + "\n", "utf-8")

                self.assertEqual(
                    pipeline_incomplete(out, "feature", A_COMPLETE_RESULT),
                    "review cycle unconverged: test-reviewer",
                )

    def test_deeply_nested_json_is_skipped_not_raised(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = self._out_dir(Path(tmp), [{"type": "build-pass"}])
            ledger = out / "handoff.jsonl"
            ledger.write_text(
                ledger.read_text() + DEEPLY_NESTED_JSON + "\n", encoding="utf-8"
            )

            self.assertEqual(
                pipeline_incomplete(out, "feature", A_COMPLETE_RESULT),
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
            with mock.patch.object(bench_paths, "RUNS_DIR", Path(tmp) / "runs"):
                (run,) = run_records.load_runs()

        self.assertEqual(run.bar, 2)
        self.assertFalse(run.cleared)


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


if __name__ == "__main__":
    unittest.main()
