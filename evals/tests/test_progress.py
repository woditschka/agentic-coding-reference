"""The sweep progress report: the table, the bar, the ledger notes and the running cell."""

import io
import json
import os
import shutil
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

import progress
from progress import Sweep, ledger_notes, recorded_range, rep_of, report, running_cell
from records import bench_paths, run_records

from tests.folders import a_folder

A_LABEL = "dev-0000000a-dirty"
A_BASE = "v0.1.0"
A_TASK = "widget-edit"
A_LONGER_TASK = f"big-{A_TASK}"
A_REFUSAL = "widget-cancel"
SOME_DATE = "2026-01-01"
A_LATER_DATE = "2026-01-02"
A_BAR_1_START = "2026-01-01T10:00:00+00:00"
A_START_AFTER_BAR_1 = "2026-11-29T00:00:01+00:00"
NO_SRC_CHANGE = {"src_files_changed": 0}
A_SRC_CHANGE = {"src_files_changed": 2}
A_PASSED_ORACLE = {"oracle_passed": True, "suite_green": True, "passed": 3, "total": 3}

# An escape sequence, a line break before a pipe, a direction override, and a
# tail past the length cap.
UNSAFE_TEXT = "\x1b[31mred\n|x\u202e" + "y" * progress.MAX_FIELD_CHARS
CLEANED_TEXT = ("[31mred /x" + "y" * progress.MAX_FIELD_CHARS)[
    : progress.MAX_FIELD_CHARS
]
UNSAFE_WORD = "\x1b[31mwho|\u202eend"
CLEANED_WORD = "[31mwho/end"

A_BENCH_FAILED_RUN = "runs/v0.1.18/2026-08-22-specialty-directory-r1"
A_NEVER_REVIEWED_RUN = "runs/v0.5.1/2026-11-28-vets-specialty-filter-r4"
SOME_RECORDED_RUNS = (
    A_BENCH_FAILED_RUN,
    "runs/v0.4.13/2026-11-04-owners-page-param-r1",
    "runs/v0.4.13/2026-11-04-visit-cancel-r1",
    "runs/v0.4.13/2026-11-04-visit-edit-r1",
    "runs/v0.4.13/2026-11-05-specialty-directory-r2",
    "runs/v0.4.13/2026-11-05-vets-specialty-filter-r3",
    "runs/v0.4.9/2026-10-25-vets-specialty-filter-r3",
    A_NEVER_REVIEWED_RUN,
)
THE_NOTED_RULES = (
    "override",
    "expert-stall-retry",
    "halt-standing",
    "halt-answered",
    "bounce-non-convergence",
    "retriage-non-convergence",
    "abort-repeat",
    "consultation-non-convergence",
    "dispatch-budget",
    "dispatch-silent",
    "grader-stalled",
)
A_RETURN_DEADLINE_SECONDS = 10


def a_decision(**fields: Any) -> dict[str, Any]:
    return {
        "type": "route-decision",
        "decision": "dispatch",
        "rule": "prd-approved",
        **fields,
    }


def a_start(author: str = "feature-implementer") -> dict[str, Any]:
    return {"type": "dispatch-start", "author": author}


class Bench:
    """The recorded runs and the task definitions a sweep's report reads."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.runs = root / "runs"
        self.tasks = root / "tasks"

    def define(self, task: str, kind: str) -> None:
        (self.tasks / task).mkdir(parents=True)
        (self.tasks / task / "task.toml").write_text(
            f'id = "{task}"\nkind = "{kind}"\n', encoding="utf-8"
        )

    def a_run_folder(self, label: str, task: str, rep: int = 1) -> Path:
        folder = self.runs / label / f"{SOME_DATE}-{task}-r{rep}"
        folder.mkdir(parents=True)
        return folder

    def a_run(
        self,
        label: str,
        task: str,
        rep: int = 1,
        *,
        records: list[dict[str, Any]] | None = None,
        **result: Any,
    ) -> Path:
        # `started` is the manifest's start time, never a result field.
        started = result.pop("started", A_BAR_1_START)
        folder = self.a_run_folder(label, task, rep)
        base: dict[str, Any] = {
            "status": "complete",
            "wall_seconds": 600,
            "agent": {"accounted": {"cost": 2.5}},
            "oracle": A_PASSED_ORACLE,
            "pipeline": {"incomplete": None},
        }
        (folder / "result.json").write_text(
            json.dumps({**base, **result}), encoding="utf-8"
        )
        (folder / "manifest.json").write_text(
            json.dumps({"started": started}), encoding="utf-8"
        )
        (folder / "handoff.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records or []),
            encoding="utf-8",
        )
        return folder

    def lines(
        self, log_text: str = "", reps: int = 1, tasks: tuple[str, ...] = ()
    ) -> list[str]:
        sweep = Sweep(A_LABEL, reps, A_BASE, self.runs, self.tasks, tasks)
        return report(sweep, log_text)

    def row(self, task: str, rep: int = 1, log_text: str = "") -> str:
        return next(
            line
            for line in self.lines(log_text, reps=rep)
            if line.startswith(f"| {task} r{rep} ")
        )


def a_bench(test: unittest.TestCase) -> Bench:
    """Return a bench of two feature tasks and one refusal, with no run recorded."""
    bench = Bench(a_folder(test))
    bench.define(A_TASK, "feature")
    bench.define(A_LONGER_TASK, "feature")
    bench.define(A_REFUSAL, "refusal")
    return bench


class Bar(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = a_bench(self)

    def test_a_finished_cell_shows_its_figures_beside_the_recorded_range(self) -> None:
        self.bench.a_run(A_BASE, A_TASK, 1, agent={"accounted": {"cost": 2.0}})
        self.bench.a_run(A_BASE, A_TASK, 2, agent={"accounted": {"cost": 3.0}})
        self.bench.a_run(A_LABEL, A_TASK)

        row = self.bench.row(A_TASK)

        self.assertIn("| PASS |", row)
        self.assertIn("| 10.0m | $2.50 |", row)
        self.assertIn("$2.00 to 3.00 · 10 to 10m", row)

    def test_a_failed_oracle_fails_the_cell(self) -> None:
        self.bench.a_run(
            A_LABEL,
            A_TASK,
            oracle={**A_PASSED_ORACLE, "oracle_passed": False, "passed": 1},
        )

        self.assertIn("| FAIL | 1/3", self.bench.row(A_TASK))

    def test_a_red_suite_fails_the_cell_and_says_so(self) -> None:
        self.bench.a_run(
            A_LABEL, A_TASK, oracle={**A_PASSED_ORACLE, "suite_green": False}
        )

        row = self.bench.row(A_TASK)

        self.assertIn("| FAIL |", row)
        self.assertIn("suite not green", row)

    def test_an_errored_run_fails_the_cell_whatever_its_oracle_says(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, status="timeout")

        row = self.bench.row(A_TASK)

        self.assertIn("| FAIL |", row)
        self.assertIn("timeout", row)

    def test_an_unfinished_pipeline_fails_a_bar_2_cell_and_is_named(self) -> None:
        labels = ("review cycle unconverged", "built but never reviewed")
        for rep, label in enumerate(labels, start=1):
            self.bench.a_run(
                A_LABEL, A_TASK, rep, bar=2, pipeline={"incomplete": label}
            )

        for rep, label in enumerate(labels, start=1):
            with self.subTest(label=label):
                row = self.bench.row(A_TASK, rep)

                self.assertIn("| FAIL |", row)
                self.assertIn(label, row)

    def test_a_finished_pipeline_passes_a_bar_2_cell(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, bar=2)

        self.assertIn("| PASS |", self.bench.row(A_TASK))

    def test_an_unfinished_pipeline_under_bar_1_is_named_and_passes(self) -> None:
        self.bench.a_run(
            A_LABEL, A_TASK, pipeline={"incomplete": "review cycle unconverged"}
        )

        row = self.bench.row(A_TASK)

        self.assertIn("| PASS |", row)
        self.assertIn("review cycle unconverged", row)

    def test_an_unstamped_run_started_after_the_bar_change_reads_under_the_current_bar(
        self,
    ) -> None:
        self.bench.a_run(
            A_LABEL,
            A_TASK,
            started=A_START_AFTER_BAR_1,
            pipeline={"incomplete": "review cycle unconverged"},
        )

        self.assertIn("| FAIL |", self.bench.row(A_TASK))

    def test_a_run_started_after_the_bar_change_must_record_its_pipeline(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, started=A_START_AFTER_BAR_1, pipeline=None)

        row = self.bench.row(A_TASK)

        self.assertIn("| FAIL |", row)
        self.assertIn("no pipeline record", row)

    def test_a_run_without_a_manifest_start_reads_under_the_current_bar(self) -> None:
        folder = self.bench.a_run(
            A_LABEL, A_TASK, pipeline={"incomplete": "review cycle unconverged"}
        )
        (folder / "manifest.json").unlink()

        self.assertIn("| FAIL |", self.bench.row(A_TASK))

    def test_a_bar_2_cell_without_a_completion_fact_fails_and_says_so(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, bar=2, pipeline="lost")

        row = self.bench.row(A_TASK)

        self.assertIn("| FAIL |", row)
        self.assertIn("no pipeline record", row)

    def test_a_bar_2_refusal_clears_whatever_the_label(self) -> None:
        self.bench.a_run(
            A_LABEL,
            A_REFUSAL,
            bar=2,
            oracle={"suite_green": True},
            diff=NO_SRC_CHANGE,
            pipeline={"incomplete": "built but never reviewed"},
        )

        self.assertIn("| PASS | refused", self.bench.row(A_REFUSAL))

    def test_a_build_failure_is_counted_and_left_to_the_bench_bar(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, records=[{"type": "build-failure"}])

        row = self.bench.row(A_TASK)

        self.assertIn("| PASS |", row)
        self.assertIn("1 build failure", row)

    def test_a_refusal_clears_on_no_source_change(self) -> None:
        self.bench.a_run(
            A_LABEL, A_REFUSAL, oracle={"suite_green": True}, diff=NO_SRC_CHANGE
        )

        self.assertIn("| PASS | refused", self.bench.row(A_REFUSAL))

    def test_a_refusal_that_changed_source_fails(self) -> None:
        self.bench.a_run(
            A_LABEL, A_REFUSAL, oracle={"suite_green": True}, diff=A_SRC_CHANGE
        )

        self.assertIn("| FAIL | implemented", self.bench.row(A_REFUSAL))

    def test_a_cell_with_no_folder_is_pending(self) -> None:
        self.assertIn("| pending |", self.bench.row(A_TASK))

    def test_a_cell_with_a_folder_and_no_result_is_started(self) -> None:
        self.bench.a_run_folder(A_LABEL, A_TASK)

        self.assertIn("| started |", self.bench.row(A_TASK))

    def test_the_headline_counts_done_passed_and_whole_run_spend(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK)
        self.bench.a_run(
            A_LABEL,
            A_REFUSAL,
            oracle={"suite_green": True},
            diff=A_SRC_CHANGE,
            agent={"accounted": {"cost": 1.0}},
        )

        lines = self.bench.lines()

        self.assertEqual(
            lines[0],
            f"{A_LABEL} · 2/3 done · 1 pass · 1 fail · $3.50 spent (whole run)",
        )
        self.assertIn("| Cost (whole run) |", lines[1])

    def test_a_rep_on_disk_above_the_asked_count_is_reported(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, 1)
        self.bench.a_run_folder(A_LABEL, A_TASK, 4)

        lines = self.bench.lines(reps=1, tasks=(A_TASK, A_REFUSAL))
        text = "\n".join(lines)

        self.assertIn(f"| {A_TASK} r4 | started |", text)
        self.assertNotIn(f"{A_REFUSAL} r4", text)
        self.assertNotIn(f"{A_TASK} r2", text)
        self.assertIn("1/3 done", lines[0])

    def test_a_rep_above_the_asked_count_of_another_task_is_left_out(self) -> None:
        self.bench.a_run(A_LABEL, A_REFUSAL, 4, oracle={"suite_green": True})

        text = "\n".join(self.bench.lines(reps=1, tasks=(A_TASK,)))

        self.assertNotIn("r4", text)

    def test_a_task_limit_narrows_the_table_and_the_totals(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK)
        self.bench.a_run(
            A_LABEL, A_REFUSAL, oracle={"suite_green": True}, diff=NO_SRC_CHANGE
        )

        lines = self.bench.lines(tasks=(A_TASK,))

        self.assertIn("1/1 done · 1 pass · 0 fail · $2.50 spent", lines[0])
        self.assertNotIn(A_REFUSAL, "\n".join(lines))


class BenchParity(unittest.TestCase):
    def test_recorded_runs_clear_exactly_where_the_bench_clears_them(self) -> None:
        with redirect_stderr(io.StringIO()):
            bench = {run.folder: run for run in run_records.load_runs()}
        kinds = progress.task_kinds(progress.TASKS)

        for name in SOME_RECORDED_RUNS:
            with self.subTest(run=name):
                rep = rep_of(progress.RUNS.parent / name, kinds[bench[name].task])

                self.assertIsNotNone(rep)
                self.assertEqual(rep and rep.cleared, bench[name].cleared)

    def test_a_bar_2_copy_of_a_recorded_unfinished_run_fails_as_on_the_bench(
        self,
    ) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        folder = Path(holder.name) / "runs" / "v0.5.1" / Path(A_NEVER_REVIEWED_RUN).name
        shutil.copytree(progress.RUNS.parent / A_NEVER_REVIEWED_RUN, folder)
        result = json.loads((folder / "result.json").read_text(encoding="utf-8"))
        (folder / "result.json").write_text(
            json.dumps({**result, "bar": 2}), encoding="utf-8"
        )
        self.addCleanup(setattr, bench_paths, "RUNS_DIR", bench_paths.RUNS_DIR)
        bench_paths.RUNS_DIR = Path(holder.name) / "runs"
        with redirect_stderr(io.StringIO()):
            (bench,) = run_records.load_runs()

        rep = rep_of(folder, "feature")

        self.assertFalse(bench.cleared)
        self.assertIs(rep and rep.cleared, False)

    def test_a_recorded_run_with_a_red_suite_fails_as_on_the_bench(self) -> None:
        folder = progress.RUNS.parent / A_BENCH_FAILED_RUN

        rep = rep_of(folder, "feature")

        self.assertIs(rep and rep.cleared, False)


class CellLookup(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = a_bench(self)

    def test_a_longer_task_id_ending_the_same_way_is_another_cell(self) -> None:
        self.bench.a_run(A_LABEL, A_LONGER_TASK)

        self.assertIn("| pending |", self.bench.row(A_TASK))
        self.assertIn("| PASS |", self.bench.row(A_LONGER_TASK))

    def test_the_latest_folder_of_a_cell_is_the_one_reported(self) -> None:
        passed = self.bench.a_run(A_LABEL, A_TASK)
        passed.rename(passed.with_name(f"{A_LATER_DATE}-{A_TASK}-r1"))
        self.bench.a_run(A_LABEL, A_TASK, status="timeout")

        self.assertIn("| PASS |", self.bench.row(A_TASK))


class RecordedRange(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = Bench(a_folder(self))

    def range_of(self, task: str) -> str:
        return recorded_range(self.bench.runs, A_BASE, task, "feature")

    def test_the_range_reads_the_named_task_only(self) -> None:
        self.bench.a_run(A_BASE, A_TASK, agent={"accounted": {"cost": 2.0}})
        self.bench.a_run(A_BASE, A_REFUSAL, agent={"accounted": {"cost": 9.0}})
        self.bench.a_run(A_BASE, A_LONGER_TASK, agent={"accounted": {"cost": 7.0}})

        self.assertEqual(self.range_of(A_TASK), "$2.00 to 2.00 · 10 to 10m")

    def test_a_rep_that_errored_stays_out_of_the_range(self) -> None:
        self.bench.a_run(A_BASE, A_TASK, 1, agent={"accounted": {"cost": 2.0}})
        self.bench.a_run(
            A_BASE, A_TASK, 2, status="timeout", agent={"accounted": {"cost": 0.1}}
        )

        self.assertEqual(self.range_of(A_TASK), "$2.00 to 2.00 · 10 to 10m")

    def test_a_task_with_no_recorded_rep_has_no_range(self) -> None:
        self.assertEqual(self.range_of(A_TASK), "")


class LedgerNotes(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = Bench(a_folder(self))

    def test_a_start_the_decision_does_not_name_is_noted(self) -> None:
        folder = self.bench.a_run(
            A_LABEL,
            A_TASK,
            records=[a_decision(next=["system-design-expert"]), a_start()],
        )

        self.assertEqual(
            ledger_notes(folder), ["L2 start not named: feature-implementer"]
        )

    def test_a_named_start_and_the_routine_variant_are_quiet(self) -> None:
        folder = self.bench.a_run(
            A_LABEL,
            A_TASK,
            records=[a_decision(next=["feature-implementer-routine"]), a_start()],
        )

        self.assertEqual(ledger_notes(folder), [])

    def test_a_halt_and_a_sequenced_round_are_noted(self) -> None:
        folder = self.bench.a_run(
            A_LABEL,
            A_TASK,
            records=[
                a_decision(next=["system-design-expert"], then=["feature-implementer"]),
                a_decision(decision="blocked", rule="design-conflict"),
                a_decision(decision="blocked", rule="feature-complete"),
            ],
        )

        self.assertEqual(
            ledger_notes(folder),
            ["L1 system-design-expert first, then 1", "L2 design-conflict"],
        )

    def test_every_noted_rule_is_reported(self) -> None:
        for rep, rule in enumerate(THE_NOTED_RULES, 1):
            with self.subTest(rule=rule):
                folder = self.bench.a_run(
                    A_LABEL, A_TASK, rep, records=[a_decision(rule=rule)]
                )

                self.assertEqual(ledger_notes(folder), [f"L1 {rule}"])

    def test_a_ledger_without_recorded_decisions_notes_nothing(self) -> None:
        folder = self.bench.a_run(A_LABEL, A_TASK, records=[a_start()])

        self.assertEqual(ledger_notes(folder), [])

    def test_a_next_and_a_then_that_are_no_lists_read_as_empty(self) -> None:
        folder = self.bench.a_run(
            A_LABEL, A_TASK, records=[a_decision(next="everyone", then={"a": 1})]
        )

        self.assertEqual(ledger_notes(folder), [])


class RunningCell(unittest.TestCase):
    LOG = (
        f"[1/2 · {A_LABEL} · {A_TASK} · r1] workspace at abc\n"
        "  [00:30] product-requirements-expert · dispatch-start · REQ-A-001\n"
        "  [02:10] product-requirements-expert · prd-entry · REQ-A-001 — a title\n"
    )
    SECOND_REP_LOG = f"[4/6 · {A_LABEL} · {A_TASK} · r2] workspace at abc\n"

    def setUp(self) -> None:
        self.bench = a_bench(self)

    def test_the_unfinished_cell_is_named_with_its_milestones(self) -> None:
        cell = running_cell(self.LOG, A_LABEL)

        self.assertIsNotNone(cell)
        assert cell is not None
        self.assertEqual((cell.task, cell.rep), (A_TASK, 1))
        self.assertEqual(
            cell.steps[-1], "  02:10  product-requirements-expert · prd-entry — a title"
        )

    def test_a_finished_cell_is_not_running(self) -> None:
        self.assertIsNone(
            running_cell(
                self.LOG + "  -> complete · oracle 3/3 · $2.50 · 600s\n", A_LABEL
            )
        )

    def test_the_report_marks_the_running_cell_and_appends_its_timeline(self) -> None:
        lines = self.bench.lines(self.LOG)

        self.assertIn(f"| {A_TASK} r1 | RUNNING |", "\n".join(lines))
        self.assertEqual(lines[-3], f"Running cell — {A_TASK} r1")

    def test_only_the_cell_of_that_task_and_that_rep_is_running(self) -> None:
        table = "\n".join(self.bench.lines(self.SECOND_REP_LOG, reps=2))

        self.assertIn(f"| {A_TASK} r2 | RUNNING |", table)
        self.assertIn(f"| {A_TASK} r1 | pending |", table)
        self.assertIn(f"| {A_REFUSAL} r2 | pending |", table)

    def test_the_running_cell_of_another_version_in_the_same_log_is_not_this_sweeps(
        self,
    ) -> None:
        other = self.LOG.replace(A_LABEL, A_BASE)

        self.assertIn(f"| {A_TASK} r1 | pending |", "\n".join(self.bench.lines(other)))


class UnsafeText(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = a_bench(self)

    def assert_inert(self, text: str) -> None:
        for char in ("\x1b", "\n", "\u202e"):
            self.assertNotIn(char, text)

    def test_an_escape_a_line_break_a_pipe_and_a_direction_override_in_a_result_error_are_dropped(
        self,
    ) -> None:
        self.bench.a_run(A_LABEL, A_TASK, status="error", error=UNSAFE_TEXT)

        row = self.bench.row(A_TASK)

        self.assertIn(f"sent back · {CLEANED_TEXT} |", row)
        self.assert_inert(row)

    def test_an_escape_a_line_break_a_pipe_and_a_direction_override_in_a_ledger_rule_are_dropped(
        self,
    ) -> None:
        folder = self.bench.a_run(
            A_LABEL,
            A_TASK,
            records=[a_decision(decision="blocked", rule=UNSAFE_TEXT)],
        )

        self.assertEqual(ledger_notes(folder), [f"L1 {CLEANED_TEXT}"])

    def test_an_escape_a_line_break_a_pipe_and_a_direction_override_in_a_ledger_author_are_dropped(
        self,
    ) -> None:
        folder = self.bench.a_run(
            A_LABEL, A_TASK, records=[a_decision(next=[]), a_start(UNSAFE_TEXT)]
        )

        self.assertEqual(ledger_notes(folder), [f"L2 start not named: {CLEANED_TEXT}"])

    def test_an_escape_a_pipe_and_a_direction_override_in_a_log_milestone_are_dropped(
        self,
    ) -> None:
        log = (
            f"[1/2 · {A_LABEL} · {A_TASK} · r1] workspace at abc\n"
            f"  [00:30] {UNSAFE_WORD} · {UNSAFE_WORD} · REQ-A-001 — {UNSAFE_WORD}\n"
        )

        cell = running_cell(log, A_LABEL)

        self.assertEqual(
            cell and cell.steps,
            (f"  00:30  {CLEANED_WORD} · {CLEANED_WORD} — {CLEANED_WORD}",),
        )

    def test_a_first_agent_holding_a_pipe_is_named_without_it(self) -> None:
        folder = self.bench.a_run(
            A_LABEL, A_TASK, records=[a_decision(next=["a|b"], then=["c"])]
        )

        self.assertEqual(ledger_notes(folder), ["L1 a/b first, then 1"])


class MalformedRunFolder(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = a_bench(self)

    def a_raw_ledger(self, content: bytes) -> Path:
        folder = self.bench.a_run(A_LABEL, A_TASK)
        (folder / "handoff.jsonl").write_bytes(content)
        return folder

    @unittest.skipUnless(hasattr(os, "mkfifo"), "the platform has no FIFO")
    def test_a_fifo_as_the_ledger_reads_as_empty_without_blocking(self) -> None:
        folder = self.bench.a_run(A_LABEL, A_TASK)
        (folder / "handoff.jsonl").unlink()
        os.mkfifo(folder / "handoff.jsonl")
        rows: list[str] = []
        reader = threading.Thread(
            target=lambda: rows.append(self.bench.row(A_TASK)), daemon=True
        )

        reader.start()
        reader.join(A_RETURN_DEADLINE_SECONDS)

        self.assertFalse(reader.is_alive())
        self.assertIn("| PASS | 3/3 · 0 disp", rows[0])

    def test_a_symlinked_result_reads_as_no_result(self) -> None:
        folder = self.bench.a_run(A_LABEL, A_TASK)
        elsewhere = self.bench.root / "elsewhere.json"
        (folder / "result.json").rename(elsewhere)
        (folder / "result.json").symlink_to(elsewhere)

        self.assertIn("| started |", self.bench.row(A_TASK))

    def test_a_result_over_the_size_cap_reads_as_no_result(self) -> None:
        folder = self.bench.a_run(A_LABEL, A_TASK)
        with (folder / "result.json").open("ab") as result:
            result.write(b" " * progress.MAX_FILE_BYTES)

        self.assertIn("| started |", self.bench.row(A_TASK))

    def test_a_wall_and_a_cost_that_are_no_numbers_read_as_zero(self) -> None:
        self.bench.a_run(
            A_LABEL, A_TASK, wall_seconds="abc", agent={"accounted": {"cost": [2.5]}}
        )

        self.assertIn("| 0.0m | $0.00 |", self.bench.row(A_TASK))

    def test_a_review_that_blocked_counts_as_sent_back(self) -> None:
        reviews = [
            {"type": "review-feedback", "verdict": verdict}
            for verdict in ("blocked", "changes_requested", "approved")
        ]
        self.bench.a_run(A_LABEL, A_TASK, records=reviews)

        self.assertIn("· 2 sent back", self.bench.row(A_TASK))

    def test_a_pipeline_that_is_a_string_reads_as_empty(self) -> None:
        self.bench.a_run(A_LABEL, A_TASK, pipeline="str")

        self.assertIn("| PASS | 3/3 · 0 disp · 0 sent back |", self.bench.row(A_TASK))

    def test_an_oracle_an_agent_and_an_accounted_that_are_no_objects_read_as_empty(
        self,
    ) -> None:
        self.bench.a_run(A_LABEL, A_TASK, oracle=[True], agent="free")
        self.bench.a_run(A_LABEL, A_LONGER_TASK, agent={"accounted": 2.5})

        self.assertIn("| FAIL | None/None", self.bench.row(A_TASK))
        self.assertIn("| $0.00 |", self.bench.row(A_TASK))
        self.assertIn("| $0.00 |", self.bench.row(A_LONGER_TASK))

    def test_a_record_whose_type_is_a_list_is_skipped(self) -> None:
        self.a_raw_ledger(
            b'{"type": ["dispatch-start"]}\n' + json.dumps(a_start()).encode() + b"\n"
        )

        self.assertIn("· 1 disp ·", self.bench.row(A_TASK))

    def test_bytes_that_are_no_utf8_in_the_ledger_leave_the_other_lines_read(
        self,
    ) -> None:
        self.a_raw_ledger(
            b'{"type": "dispatch-start", "author": "\xff\xfe"}\n\xff\xfe\n'
            + json.dumps(a_start()).encode()
            + b"\n"
        )

        self.assertIn("· 2 disp ·", self.bench.row(A_TASK))

    def test_a_deeply_nested_json_ledger_line_is_skipped(self) -> None:
        self.a_raw_ledger(b"[" * 200_000 + b"\n" + json.dumps(a_start()).encode())

        self.assertIn("· 1 disp ·", self.bench.row(A_TASK))

    def test_a_deeply_nested_json_result_reads_as_no_result(self) -> None:
        folder = self.bench.a_run(A_LABEL, A_TASK)
        (folder / "result.json").write_bytes(b'{"status":' + b"[" * 200_000)

        self.assertIn("| started |", self.bench.row(A_TASK))

    def test_one_malformed_cell_leaves_the_other_cells_reported(self) -> None:
        self.a_raw_ledger(b'{"type": {"a": []}, "next": 1}\n\x00\x1b[2J\n')
        self.bench.a_run(A_LABEL, A_LONGER_TASK, wall_seconds=None, oracle="none")

        lines = self.bench.lines()

        self.assertIn("2/3 done · 1 pass · 1 fail", lines[0])


class LatestTagged(unittest.TestCase):
    def setUp(self) -> None:
        self.bench = Bench(a_folder(self))

    def test_the_default_base_is_the_highest_version_by_number(self) -> None:
        for version in ("v0.4.9", "v0.4.13", A_LABEL):
            (self.bench.runs / version / "2026-08-04-a-task-r1").mkdir(parents=True)

        self.assertEqual(progress.latest_tagged(self.bench.runs, A_LABEL), "v0.4.13")

    def test_the_reported_version_is_no_base_for_itself(self) -> None:
        for version in ("v0.4.9", "v0.4.13"):
            (self.bench.runs / version / "2026-08-04-a-task-r1").mkdir(parents=True)

        self.assertEqual(progress.latest_tagged(self.bench.runs, "v0.4.13"), "v0.4.9")

    def test_a_version_recorded_on_another_tool_alone_is_no_base(self) -> None:
        (self.bench.runs / "v0.4.9" / "2026-08-04-a-task-r1").mkdir(parents=True)
        for tool in ("codex", "vibe"):
            (self.bench.runs / "v0.4.13" / f"2026-08-04-a-task-{tool}-r1").mkdir(
                parents=True
            )

        self.assertEqual(progress.latest_tagged(self.bench.runs, A_LABEL), "v0.4.9")

    def test_a_missing_runs_directory_has_no_default_base(self) -> None:
        self.assertIsNone(progress.latest_tagged(self.bench.runs, A_LABEL))


class CommandLine(unittest.TestCase):
    def exit_and_stderr(self, *arguments: str) -> tuple[int, str]:
        complaint = io.StringIO()
        with redirect_stderr(complaint), redirect_stdout(io.StringIO()):
            code = progress.main(["progress.py", *arguments])
        return code, complaint.getvalue()

    def test_a_well_formed_label_is_reported(self) -> None:
        code, complaint = self.exit_and_stderr(A_LABEL)

        self.assertEqual((code, complaint), (0, ""))

    def test_a_dev_label_of_a_longer_commit_abbreviation_is_reported(self) -> None:
        code, complaint = self.exit_and_stderr("dev-0000000ab-dirty")

        self.assertEqual((code, complaint), (0, ""))

    def test_a_label_of_another_shape_exits_1(self) -> None:
        for label in ("../v0.1.0", "dev-0000000-dirty", "v0.1", f"{A_LABEL}\n"):
            with self.subTest(label=label):
                code, complaint = self.exit_and_stderr(label)

                self.assertEqual(code, 1)
                self.assertIn("a label reads", complaint)

    def test_a_base_of_another_shape_exits_1(self) -> None:
        code, complaint = self.exit_and_stderr(A_LABEL, "--base", "../..")

        self.assertEqual(code, 1)
        self.assertIn("a label reads", complaint)

    def test_an_unknown_task_exits_1(self) -> None:
        code, complaint = self.exit_and_stderr(A_LABEL, "--task", A_TASK)

        self.assertEqual(code, 1)
        self.assertIn(f"no such task under {progress.TASKS}: {A_TASK}", complaint)

    def test_an_unreadable_log_exits_1(self) -> None:
        missing = str(a_folder(self) / "no-such.log")

        code, complaint = self.exit_and_stderr(A_LABEL, "--log", missing)

        self.assertEqual(code, 1)
        self.assertIn(f"cannot read {missing}", complaint)


if __name__ == "__main__":
    unittest.main()
