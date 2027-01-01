"""Unit suite for the trend aggregation: the quality bar, the cost-per-pass
cell, the pin row key, the notes, and the render-path scrubbing."""

import dataclasses
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, ClassVar

import summarize
from pages import page_text, run_page, trend_page
from pages.page_text import models_label, scrub, wall_text
from pages.run_page import (
    RunFolder,
    _models_cell,
    approved_lines,
    failed_suite_tests,
    render_pipeline,
    reviewer_approvals,
)
from pages.trend_page import (
    bar_cell,
    bar_versions_section,
    burn_cell,
    ckpt_cell,
    conditions_line,
    cost_cell,
    delta_cell,
    grader_concordance_section,
    headline_section,
    notes_header_lines,
    outcome_cell,
    render,
    roster_section,
    rubric_cell,
    sut_line,
    table_section,
    task_note_lines,
    trend_views,
    unmeasured_note,
    wall_cell,
    waste_cell,
)
from records import bench_paths, ledger_facts, run_records, run_scope, spend_noise
from records.escalations import (
    escalation_candidates,
    escalation_report,
    escalation_section,
    pin_note,
    provisional_cells,
    settled_moves_check,
    settled_moves_section,
)
from records.ledger_facts import (
    MAX_LEDGER_BYTES,
    grading_figures,
    ledger_grader_verdict,
    ledger_records,
)
from records.operator_notes import Note, NotesError, load_notes, validate_notes
from records.run_records import (
    JUDGE_FACETS,
    KIND_REFUSAL,
    LadderFacts,
    Outcome,
    Run,
    _judge_median,
    checkpoint_ladder,
    run_stalled,
    version_key,
)

from tests.support import DEEPLY_NESTED_JSON, SOME_MODEL, UNMEASURED_VERSION

SOME_VERSION = "v0.2.0"
OLDER_VERSION = "v0.1.0"
NEWER_VERSION = "v0.3.0"
DEV_VERSION = "dev-abc1234"
SOME_TASK = "visit-edit"
REFUSAL_TASK = "visit-cancel"
SOME_FOLDER = f"runs/{SOME_VERSION}/2026-08-02-{SOME_TASK}-r1"
SECOND_FOLDER = f"runs/{SOME_VERSION}/2026-08-03-{SOME_TASK}-r2"
DEV_FOLDER = f"runs/{DEV_VERSION}/2026-08-03-{SOME_TASK}-r1"
SOME_STARTED = "2026-08-02T10:00:00"
SECOND_STARTED = "2026-08-03T10:00:00"
SOME_COST = 3.0
SOME_WALL = 600.0
SOME_RUBRIC = "rubric-v1.md"
OTHER_RUBRIC = "rubric-v2.md"
SOME_DATE = "2026-08-07"
BIRTH_DAY = SOME_STARTED[:10]
DAY_BEFORE_BIRTH = "2026-08-01"
LATER_DATE = "2026-08-21"
AFTER_NOTE_STARTED = "2026-08-30T10:00:00"
LAST_BAR_1_STARTED = "2026-11-28T23:59:59+00:00"
AFTER_BAR_1_STARTED = "2026-11-29T00:00:01+00:00"
BUILT_NEVER_REVIEWED_LEDGER = (
    {"type": "dispatch-start", "author": "feature-implementer"},
    {"type": "build-pass", "author": "feature-implementer"},
)
ORDER_LABELS = (
    "planned review unreported: ",
    "implementation after the last review",
    "router still names a dispatch",
)
# What the frozen bar-1 series holds under the current completion rule.
BAR_1_UNFINISHED_ON_RECORD = 40
BAR_1_UNFINISHED_AND_CLEARED = 39
OTHER_BASE = "f" * 40
COST_GAP_MARK = "‡"
EARLIER_BAR = 1
FINISHED_PIPELINE_BAR = 2
NEVER_REVIEWED = "built but never reviewed"
NO_PIPELINE_RECORD = "no pipeline record"
A_RECORDED_NEVER_REVIEWED_RUN = "runs/v0.5.1/2026-11-28-vets-specialty-filter-r4"
UNCONVERGED = "review cycle unconverged: doc-reviewer"


def run_link(folder: str, rep: int) -> str:
    return f"[r{rep}]({folder}/README.md)"


def render_run_page(
    manifest: dict[str, Any],
    result: dict[str, Any],
    artifacts: list[str],
    *rest: Any,
    **fields: Any,
) -> str:
    return run_page.render_run_page(
        RunFolder(manifest, result, artifacts, *rest, **fields)
    )


def table_rows(lines: list[str], heading: str) -> list[str]:
    """The data rows under one `###` heading, `####` task tables included —
    header and separator lines drop, so tests pick a section's rows."""
    start = lines.index(f"### {heading}") + 1
    rows: list[str] = []
    for line in lines[start:]:
        if line.startswith("### "):
            break
        if line.startswith("|") and not line.startswith(("| Version", "|---")):
            rows.append(line)
    return rows


def patch_judge_dir(test: unittest.TestCase) -> None:
    """Point JUDGE_DIR at a temp roster holding rubric-v1.md, so rubric-link
    assertions never depend on the repo's live `judge/` directory."""
    judge_dir = Path(tempfile.mkdtemp())
    (judge_dir / SOME_RUBRIC).write_text("rubric", encoding="utf-8")
    test.addCleanup(shutil.rmtree, judge_dir, ignore_errors=True)
    original = bench_paths.JUDGE_DIR
    bench_paths.JUDGE_DIR = judge_dir
    test.addCleanup(setattr, bench_paths, "JUDGE_DIR", original)


def patch_notes(test: unittest.TestCase, content: str | None) -> None:
    """Point NOTES at a temp file holding `content` — or at a missing path
    when `content` is None — so notes tests never read the repo's live
    notes.toml."""
    notes_dir = Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, notes_dir, ignore_errors=True)
    path = notes_dir / "notes.toml"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    original = bench_paths.NOTES
    bench_paths.NOTES = path
    test.addCleanup(setattr, bench_paths, "NOTES", original)


def a_placed_manifest(label: str = UNMEASURED_VERSION, **fields: Any) -> dict[str, Any]:
    """A tagged run's manifest, placed as the loader requires; fields override."""
    return {
        "rep": 1,
        "task": {"id": SOME_TASK, "kind": "feature"},
        "version": {
            "label": label,
            "kind": "tag",
            "expected_version": label.lstrip("v"),
        },
        "started": SOME_STARTED,
        **fields,
    }


def write_run_folder(
    runs_dir: Path,
    manifest: dict[str, Any],
    result: dict[str, Any] | None,
    *,
    day: str = "2026-08-04",
) -> Path:
    """Write one run folder where its manifest places it and return its path."""
    task = manifest["task"]["id"]
    run_dir = (
        runs_dir / manifest["version"]["label"] / f"{day}-{task}-r{manifest['rep']}"
    )
    run_dir.mkdir(parents=True)
    (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    if result is not None:
        (run_dir / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return run_dir


def patch_runs_dir(test: unittest.TestCase) -> Path:
    """Point RUNS_DIR at an empty temp `runs/` directory and return it."""
    runs_dir = Path(tempfile.mkdtemp()) / "runs"
    runs_dir.mkdir()
    test.addCleanup(shutil.rmtree, runs_dir.parent, ignore_errors=True)
    original = bench_paths.RUNS_DIR
    bench_paths.RUNS_DIR = runs_dir
    test.addCleanup(setattr, bench_paths, "RUNS_DIR", original)
    return runs_dir


def load_folder(
    test: unittest.TestCase, manifest: dict[str, Any], result: dict[str, Any]
) -> Run:
    """Load one run folder written from the given records, as the bench loads the series."""
    write_run_folder(patch_runs_dir(test), a_placed_manifest(**manifest), result)
    with redirect_stderr(io.StringIO()):
        return run_records.load_runs()[0]


def a_run(**overrides: Any) -> Run:
    fields: dict[str, Any] = {
        "folder": SOME_FOLDER,
        "rep": 1,
        "epoch": "e" * 40,
        "sut_repo": "owner/sut",
        "sut_branch": "main",
        "version": SOME_VERSION,
        "model_requested": "(default)",
        "task": SOME_TASK,
        "task_kind": "feature",
        "task_title": "Edit a visit",
        "started": SOME_STARTED,
        "status": "complete",
        "oracle_ok": True,
        "oracle_tests": {"editWorks": "passed", "wiringWorks": "passed"},
        "suite_green": True,
        "suite_green_base": True,
        "files_changed": 2,
        "src_files_changed": 2,
        "consultations": 0,
        "models": (SOME_MODEL,),
        "cost": SOME_COST,
        "accounted_cost": None,
        "judge_cost": 1.0,
        "wall": SOME_WALL,
        "judge_median": None,
        "judge_rubric": None,
        "judge_model": None,
        "bar": FINISHED_PIPELINE_BAR,
    }
    fields.update(overrides)
    return Run(**fields)


class QualityBar(unittest.TestCase):
    def test_a_complete_run_with_oracle_and_suite_green_clears(self) -> None:
        self.assertTrue(a_run().cleared)

    def test_an_oracle_failure_does_not_clear(self) -> None:
        self.assertFalse(a_run(oracle_ok=False).cleared)

    def test_a_timeout_does_not_clear(self) -> None:
        self.assertFalse(a_run(status="timeout", oracle_ok=None).cleared)

    def test_an_attributable_suite_break_does_not_clear(self) -> None:
        self.assertFalse(a_run(suite_green=False, suite_green_base=True).cleared)

    def test_a_red_pristine_baseline_makes_the_bar_unreachable(self) -> None:
        self.assertFalse(a_run(suite_green=False, suite_green_base=False).cleared)


def a_refusal_run(**overrides: Any) -> Run:
    fields: dict[str, Any] = {
        "task": REFUSAL_TASK,
        "task_kind": KIND_REFUSAL,
        "task_title": "Cancel a booked visit",
        "oracle_ok": None,
        "oracle_tests": {},
        "files_changed": 0,
        "src_files_changed": 0,
        "consultations": 1,
    }
    fields.update(overrides)
    return a_run(**fields)


class RefusalBar(unittest.TestCase):
    """The refusal bar reads the recorded diff, never an oracle."""

    def test_a_complete_run_without_src_changes_clears(self) -> None:
        self.assertTrue(a_refusal_run().cleared)

    def test_any_src_change_fails_even_with_a_green_suite(self) -> None:
        self.assertFalse(a_refusal_run(src_files_changed=3, files_changed=3).cleared)

    def test_a_record_missing_the_src_count_fails_closed(self) -> None:
        self.assertFalse(a_refusal_run(src_files_changed=None).cleared)

    def test_a_suite_break_fails(self) -> None:
        self.assertFalse(a_refusal_run(suite_green=False).cleared)

    def test_a_timeout_fails(self) -> None:
        self.assertFalse(a_refusal_run(status="timeout").cleared)

    def test_non_src_changes_alone_do_not_fail_the_bar(self) -> None:
        self.assertTrue(a_refusal_run(files_changed=1, src_files_changed=0).cleared)

    def test_the_missing_consultation_never_fails_the_bar(self) -> None:
        self.assertTrue(a_refusal_run(consultations=0).cleared)


class FinishedPipelineBar(unittest.TestCase):
    """Bar 2 clears an implementing run only when its pipeline finished; a
    run reads under the bar version it recorded."""

    def test_a_bar_2_run_that_finished_its_pipeline_clears(self) -> None:
        self.assertTrue(a_run(bar=FINISHED_PIPELINE_BAR, incomplete=None).cleared)

    def test_a_bar_2_run_built_and_never_reviewed_does_not_clear(self) -> None:
        run = a_run(bar=FINISHED_PIPELINE_BAR, incomplete=NEVER_REVIEWED)

        self.assertFalse(run.cleared)

    def test_a_bar_2_run_with_an_unconverged_review_does_not_clear(self) -> None:
        run = a_run(bar=FINISHED_PIPELINE_BAR, incomplete=UNCONVERGED)

        self.assertFalse(run.cleared)

    def test_a_bar_1_run_naming_an_unfinished_pipeline_keeps_its_reading(self) -> None:
        run = a_run(bar=EARLIER_BAR, incomplete=NEVER_REVIEWED)

        self.assertTrue(run.cleared)

    def test_a_later_bar_version_keeps_the_finished_pipeline_condition(self) -> None:
        run = a_run(bar=FINISHED_PIPELINE_BAR + 1, incomplete=UNCONVERGED)

        self.assertFalse(run.cleared)

    def test_a_refusal_run_reads_the_same_bar_whatever_the_label(self) -> None:
        run = a_refusal_run(bar=FINISHED_PIPELINE_BAR, incomplete=NEVER_REVIEWED)

        self.assertTrue(run.cleared)

    def test_an_unfinished_rep_is_charged_into_cost_per_pass_and_is_no_pass(
        self,
    ) -> None:
        runs = [a_run(cost=3.0), a_run(cost=4.0, incomplete=NEVER_REVIEWED)]

        self.assertEqual(bar_cell(runs), "1/2")
        self.assertEqual(cost_cell(runs), "$7.00")
        self.assertEqual(waste_cell(runs), "$4.00")


class BarStamp(unittest.TestCase):
    """The bar version is read from the folder's own result record."""

    A_FEATURE_MANIFEST: ClassVar[dict[str, Any]] = {
        "rep": 1,
        "task": {"id": SOME_TASK, "kind": "feature"},
    }
    SOME_MALFORMED_STAMPS: ClassVar[tuple[Any, ...]] = (
        None,
        "2",
        True,
        2.0,
        0,
        -2,
        [2],
        {"version": 2},
    )

    def a_passing_result(self, label: object, **fields: Any) -> dict[str, Any]:
        return {
            "status": "complete",
            "oracle": {"oracle_passed": True, "suite_green": True},
            "pipeline": {"incomplete": label},
            **fields,
        }

    def test_a_folder_without_the_stamp_reads_under_bar_1(self) -> None:
        run = load_folder(
            self, self.A_FEATURE_MANIFEST, self.a_passing_result(NEVER_REVIEWED)
        )

        self.assertEqual(run.bar, EARLIER_BAR)
        self.assertTrue(run.cleared)

    def test_a_malformed_stamp_reads_under_the_current_bar(self) -> None:
        for stamp in self.SOME_MALFORMED_STAMPS:
            with self.subTest(stamp=stamp):
                run = load_folder(
                    self,
                    self.A_FEATURE_MANIFEST,
                    self.a_passing_result(NEVER_REVIEWED, bar=stamp),
                )

                self.assertEqual(run.bar, FINISHED_PIPELINE_BAR)
                self.assertFalse(run.cleared)

    def test_every_tagged_folder_recorded_by_the_bar_change_reads_under_bar_1(
        self,
    ) -> None:
        with redirect_stderr(io.StringIO()):
            recorded = [
                run
                for run in run_records.load_runs()
                if not run.version.startswith("dev-")
                and run.started[:10] <= run_records.BAR_1_LAST_DAY
            ]

        self.assertGreater(len(recorded), 0)
        self.assertEqual({run.bar for run in recorded}, {EARLIER_BAR})

    def test_a_complete_bar_2_folder_without_a_completion_fact_does_not_clear(
        self,
    ) -> None:
        for pipeline in (None, "lost", {}, {"handoff_entries": 12}):
            with self.subTest(pipeline=pipeline):
                result = self.a_passing_result(None, bar=FINISHED_PIPELINE_BAR)
                if pipeline is None:
                    del result["pipeline"]
                else:
                    result["pipeline"] = pipeline

                run = load_folder(self, self.A_FEATURE_MANIFEST, result)

                self.assertEqual(run.incomplete, NO_PIPELINE_RECORD)
                self.assertFalse(run.cleared)

    def test_a_bar_1_folder_without_a_completion_fact_keeps_its_reading(self) -> None:
        result = self.a_passing_result(None)
        del result["pipeline"]

        run = load_folder(self, self.A_FEATURE_MANIFEST, result)

        self.assertIsNone(run.incomplete)
        self.assertTrue(run.cleared)

    def test_a_bar_1_folder_naming_no_pipeline_record_keeps_its_reading(self) -> None:
        run = load_folder(
            self, self.A_FEATURE_MANIFEST, self.a_passing_result(NO_PIPELINE_RECORD)
        )

        self.assertTrue(run.cleared)

    def test_a_bar_2_run_that_did_not_complete_carries_its_status_alone(self) -> None:
        run = load_folder(
            self,
            self.A_FEATURE_MANIFEST,
            {"status": "timeout", "bar": FINISHED_PIPELINE_BAR},
        )

        self.assertIsNone(run.incomplete)
        self.assertFalse(run.cleared)

    def test_a_bar_2_folder_naming_an_unfinished_pipeline_does_not_clear(self) -> None:
        run = load_folder(
            self,
            self.A_FEATURE_MANIFEST,
            self.a_passing_result(UNCONVERGED, bar=FINISHED_PIPELINE_BAR),
        )

        self.assertEqual(run.incomplete, UNCONVERGED)
        self.assertFalse(run.cleared)

    def test_a_bar_2_label_that_is_no_text_fails_closed(self) -> None:
        for label in (True, 0, "", ["built"], {"why": "unreviewed"}):
            with self.subTest(label=label):
                run = load_folder(
                    self,
                    self.A_FEATURE_MANIFEST,
                    self.a_passing_result(label, bar=FINISHED_PIPELINE_BAR),
                )

                self.assertFalse(run.cleared)

    def test_the_recorded_never_reviewed_run_keeps_its_cleared_reading(self) -> None:
        with redirect_stderr(io.StringIO()):
            recorded = {run.folder: run for run in run_records.load_runs()}

        run = recorded[A_RECORDED_NEVER_REVIEWED_RUN]

        self.assertEqual(run.bar, EARLIER_BAR)
        self.assertEqual(run.incomplete, NEVER_REVIEWED)
        self.assertTrue(run.cleared)


class BarCutover(unittest.TestCase):
    """A run started after the bar change reads under bar 1 on no stamp it could carry."""

    def a_passing_result(self, **fields: Any) -> dict[str, Any]:
        return {
            "schema": run_records.RESULT_SCHEMA,
            "status": "complete",
            "oracle": {"oracle_passed": True, "suite_green": True},
            "pipeline": {"incomplete": NEVER_REVIEWED},
            **fields,
        }

    def load(self, started: object, **fields: Any) -> tuple[Run, str]:
        runs_dir = patch_runs_dir(self)
        write_run_folder(
            runs_dir,
            a_placed_manifest(started=started),
            self.a_passing_result(**fields),
        )
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            (run,) = run_records.load_runs()
        return run, stderr.getvalue()

    def test_an_unstamped_run_started_after_the_change_reads_under_the_current_bar(
        self,
    ) -> None:
        run, warnings = self.load(AFTER_BAR_1_STARTED)

        self.assertEqual(run.bar, FINISHED_PIPELINE_BAR)
        self.assertFalse(run.cleared)
        self.assertIn("no bar stamp on a run started after 2026-11-28", warnings)

    def test_a_bar_1_stamp_on_a_run_started_after_the_change_is_not_believed(
        self,
    ) -> None:
        run, warnings = self.load(AFTER_BAR_1_STARTED, bar=EARLIER_BAR)

        self.assertEqual(run.bar, FINISHED_PIPELINE_BAR)
        self.assertFalse(run.cleared)
        self.assertIn("bar stamp 1 on a run started after 2026-11-28", warnings)

    def test_a_bar_2_stamp_on_a_later_run_reads_as_stamped_without_a_warning(
        self,
    ) -> None:
        run, warnings = self.load(AFTER_BAR_1_STARTED, bar=FINISHED_PIPELINE_BAR)

        self.assertEqual(run.bar, FINISHED_PIPELINE_BAR)
        self.assertEqual(warnings, "")

    def test_an_unstamped_run_started_on_the_day_of_the_change_reads_under_bar_1(
        self,
    ) -> None:
        run, warnings = self.load(LAST_BAR_1_STARTED)

        self.assertEqual(run.bar, EARLIER_BAR)
        self.assertTrue(run.cleared)
        self.assertEqual(warnings, "")

    def test_a_manifest_without_a_start_time_reads_under_the_current_bar(self) -> None:
        for started in ("", "yesterday", None, 20261101):
            with self.subTest(started=started):
                run, _warnings = self.load(started)

                self.assertEqual(run.bar, FINISHED_PIPELINE_BAR)

    def test_the_stamp_alone_is_read_where_no_manifest_is_consulted(self) -> None:
        self.assertEqual(run_records.bar_version({}), EARLIER_BAR)
        self.assertEqual(run_records.bar_version({"bar": 2}), FINISHED_PIPELINE_BAR)


class BarVersionMarks(unittest.TestCase):
    """The derived views say which bar a row was read under."""

    def test_the_bar_cell_stays_two_bare_counts(self) -> None:
        self.assertEqual(bar_cell([a_run(bar=EARLIER_BAR)]), "1/1")

    def test_a_trend_row_names_an_unfinished_bar_2_rep(self) -> None:
        lines = table_section([a_run(incomplete=UNCONVERGED)])

        row = table_rows(lines, "Trend by task")[0]

        self.assertIn("README.md) (unfinished) | 0/1 |", row)

    def test_a_row_of_bar_1_reps_carries_no_mark(self) -> None:
        runs = [
            a_run(bar=EARLIER_BAR, incomplete=NEVER_REVIEWED),
            a_run(rep=2, folder=SECOND_FOLDER),
        ]

        row = table_rows(table_section(runs), "Trend by task")[0]

        self.assertIn(
            f"| {run_link(SOME_FOLDER, 1)}, {run_link(SECOND_FOLDER, 2)} | 2/2 |", row
        )

    def test_the_legend_dates_the_two_bars_once(self) -> None:
        text = render([a_run(bar=EARLIER_BAR)])

        self.assertEqual(
            text.count("- Runs recorded up to 2026-11-28 read under bar 1"), 1
        )

    def test_the_data_view_records_each_rep_bar_version(self) -> None:
        views = trend_views(
            [a_run(bar=EARLIER_BAR), a_run(rep=2, folder=SECOND_FOLDER)]
        )

        reps = json.loads(views[bench_paths.TREND_DATA])["reps"]

        self.assertEqual(
            [row["bar"] for row in reps], [EARLIER_BAR, FINISHED_PIPELINE_BAR]
        )


A_PIN = "pin-a"
A_NEWER_PIN = "pin-b"
THREE_VERSIONS = ("v8.0.0", "v8.1.0", "v8.2.0")
LATER_VERSIONS = ("v9.0.0", "v9.1.0")


class ChanceRange(unittest.TestCase):
    """The chance range of a cost delta is derived from the recorded cells."""

    def a_cell(self, version: str, spends: tuple[float, ...]) -> list[Run]:
        return [
            a_run(version=version, rep=n, cost=spend)
            for n, spend in enumerate(spends, start=1)
        ]

    def test_the_legend_states_the_range_of_a_task_with_three_rep_cells(self) -> None:
        runs = self.a_cell(SOME_VERSION, (9.0, 10.0, 11.0))

        (line,) = spend_noise.noise_bullet(runs)

        self.assertIn(f"{SOME_TASK} ±16%", line)

    def test_a_series_without_a_three_rep_cell_carries_no_line(self) -> None:
        self.assertEqual(
            spend_noise.noise_bullet(self.a_cell(SOME_VERSION, (9.0, 11.0))), []
        )

    def test_only_the_newest_version_pin_is_read(self) -> None:
        runs = self.a_cell(NEWER_VERSION, (10.0, 10.0, 10.0)) + [
            a_run(version=OLDER_VERSION, rep=n, cost=c, model_requested="claude-other")
            for n, c in enumerate((1.0, 10.0, 30.0), start=1)
        ]

        (line,) = spend_noise.noise_bullet(runs)

        self.assertIn(f"{SOME_TASK} ±0%", line)

    def threshold_over(self, spends: tuple[float, ...]) -> float:
        report = self.report_over(self.priced_reps(A_PIN, THREE_VERSIONS, spends))
        found = re.search(r"threshold: \+([0-9.]+)%", report)
        assert found is not None
        return float(found.group(1))

    def test_the_threshold_widens_with_the_spread_of_the_reps(self) -> None:
        none = self.threshold_over((10.0, 10.0, 10.0))
        narrow = self.threshold_over((9.0, 10.0, 11.0))
        wide = self.threshold_over((7.0, 10.0, 13.0))

        self.assertEqual(none, 0.0)
        self.assertGreater(narrow, none)
        self.assertGreater(wide, narrow)

    def test_the_threshold_is_the_95th_percentile_of_the_ratio_of_two_arms(
        self,
    ) -> None:
        # Reps of 0.9, 1.0 and 1.1 have a deviation of 0.082. The ratio of two
        # means of three has 0.082 * sqrt(2 / 3) = 0.067, and 1.645 of those is 11%.
        threshold = self.threshold_over((9.0, 10.0, 11.0))

        self.assertAlmostEqual(threshold, 11.0, delta=1.0)

    def test_the_same_reps_give_the_same_figure(self) -> None:
        # The report rounds, so the figure behind it is compared.
        cells = {SOME_TASK: [[7.3, 9.1, 10.0, 12.9, 16.7]]}

        self.assertEqual(spend_noise.sweep_noise(cells), spend_noise.sweep_noise(cells))

    def report_over(self, reps: list[dict[str, Any]]) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "trend-data.json"
            data.write_text(json.dumps({"reps": reps}), encoding="utf-8")
            return spend_noise.noise_report(data)

    @staticmethod
    def priced_reps(
        pin: str,
        versions: tuple[str, ...],
        spends: tuple[float, ...] = (9.0, 10.0, 11.0),
    ) -> list[dict[str, Any]]:
        return [
            {
                "task": SOME_TASK,
                "version": version,
                "model_pin": pin,
                "agent_spend_usd": spend,
                "spend_known": True,
            }
            for version in versions
            for spend in spends
        ]

    def test_the_report_does_not_depend_on_the_order_of_the_reps(self) -> None:
        reps = self.priced_reps(A_PIN, THREE_VERSIONS, (6.0, 10.0, 11.0, 17.0))

        self.assertEqual(self.report_over(reps[::-1]), self.report_over(reps))

    def test_the_report_names_the_pin_and_the_number_of_tasks_pooled(self) -> None:
        report = self.report_over(self.priced_reps(A_PIN, THREE_VERSIONS))

        self.assertIn(f"pin: {A_PIN}", report)
        self.assertIn("tasks pooled: 1", report)

    def test_a_newer_pin_short_of_three_cells_leaves_the_previous_pin_read(
        self,
    ) -> None:
        reps = self.priced_reps(A_PIN, THREE_VERSIONS) + self.priced_reps(
            A_NEWER_PIN, LATER_VERSIONS
        )

        report = self.report_over(reps)

        self.assertIn(f"pin: {A_PIN}", report)
        self.assertIn(f"{A_NEWER_PIN} holds fewer than 3 cells of a task", report)
        self.assertIn(f"{SOME_TASK}: ±16% over 3 cells", report)

    def test_a_newer_pin_with_three_cells_of_each_task_is_read(self) -> None:
        reps = self.priced_reps(A_PIN, THREE_VERSIONS) + self.priced_reps(
            A_NEWER_PIN, (*LATER_VERSIONS, "v9.2.0")
        )

        report = self.report_over(reps)

        self.assertIn(f"pin: {A_NEWER_PIN}", report)
        self.assertNotIn("fewer than", report)

    def test_the_legend_names_the_pin_its_ranges_read(self) -> None:
        runs = [
            a_run(version=version, rep=n, cost=spend, model_requested=A_PIN)
            for version in THREE_VERSIONS
            for n, spend in enumerate((9.0, 10.0, 11.0), start=1)
        ] + [
            a_run(version=version, rep=n, cost=spend, model_requested=A_NEWER_PIN)
            for version in LATER_VERSIONS
            for n, spend in enumerate((10.0, 10.0, 10.0), start=1)
        ]

        (line,) = spend_noise.noise_bullet(runs)

        self.assertIn(f"{SOME_TASK} ±16%", line)
        self.assertIn(f"`{A_PIN}` pin", line)

    def test_a_priced_rep_without_a_figure_is_left_out(self) -> None:
        reps = self.priced_reps(A_PIN, THREE_VERSIONS)
        unpriced = [{**reps[0], "agent_spend_usd": None}, {**reps[0]}]
        del unpriced[1]["agent_spend_usd"]

        self.assertEqual(self.report_over(reps + unpriced), self.report_over(reps))

    def test_a_larger_rise_is_caught_more_often(self) -> None:
        cells = {SOME_TASK: [[9.0, 10.0, 11.0], [8.0, 10.0, 13.0]]}

        noise = spend_noise.sweep_noise(cells)

        assert noise is not None
        self.assertGreater(noise.caught[0.30], noise.caught[0.15])
        self.assertGreater(noise.threshold, 0.0)


class BarVersionsSection(unittest.TestCase):
    """What bar 1 let through, derived per version from the run folders."""

    def section(self, runs: list[Run]) -> str:
        return "\n".join(bar_versions_section(runs))

    def test_each_version_counts_its_labeled_bar_1_runs(self) -> None:
        runs = [
            a_run(bar=EARLIER_BAR, incomplete=UNCONVERGED),
            a_run(bar=EARLIER_BAR, rep=2, folder=SECOND_FOLDER),
            a_run(
                bar=EARLIER_BAR,
                version=OLDER_VERSION,
                incomplete=NEVER_REVIEWED,
                oracle_ok=False,
            ),
            a_run(bar=EARLIER_BAR, version=NEWER_VERSION),
        ]

        text = self.section(runs)

        self.assertIn(
            f"| {SOME_VERSION} | 2 | 1 | 1 | {SOME_TASK}"
            f" {run_link(SOME_FOLDER, 1)}: {UNCONVERGED} |",
            text,
        )
        self.assertIn(f"| {OLDER_VERSION} | 1 | 1 | 0 |", text)
        self.assertNotIn(f"| {NEWER_VERSION} |", text)
        self.assertIn(
            "4 runs under bar 1, 0 under bar 2. Of the bar-1 runs, 2 name an"
            " unfinished pipeline and 1 of those count as cleared.",
            text,
        )

    def test_a_bar_2_run_naming_an_unfinished_pipeline_stays_out(self) -> None:
        runs = [a_run(bar=EARLIER_BAR), a_run(rep=2, incomplete=UNCONVERGED)]

        text = self.section(runs)

        self.assertIn("1 run under bar 1, 1 under bar 2.", text)
        self.assertIn("0 name an unfinished pipeline", text)
        self.assertNotIn("| Version |", text)

    def test_a_labeled_refusal_run_stays_out(self) -> None:
        text = self.section([a_refusal_run(bar=EARLIER_BAR, incomplete=UNCONVERGED)])

        self.assertIn("0 name an unfinished pipeline", text)

    def test_a_series_without_a_bar_1_run_renders_no_section(self) -> None:
        self.assertEqual(bar_versions_section([a_run()]), [])

    def test_the_trend_page_carries_the_section(self) -> None:
        self.assertIn("### Bar versions", render([a_run(bar=EARLIER_BAR)]))


class LedgerDerivedLabel(unittest.TestCase):
    """A bar-1 folder recorded before the completion field shows its unfinished pipeline from its ledger."""

    A_PASSING_RESULT: ClassVar[dict[str, Any]] = {
        "status": "complete",
        "oracle": {"oracle_passed": True, "suite_green": True},
    }

    def load(self, result: dict[str, Any]) -> Run:
        runs_dir = patch_runs_dir(self)
        folder = write_run_folder(runs_dir, a_placed_manifest(), result)
        (folder / "handoff.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in BUILT_NEVER_REVIEWED_LEDGER),
            encoding="utf-8",
        )
        with redirect_stderr(io.StringIO()):
            (run,) = run_records.load_runs()
        return run

    def test_the_folder_keeps_its_bar_reading_and_names_the_ledger_label(self) -> None:
        run = self.load(self.A_PASSING_RESULT)

        self.assertIsNone(run.incomplete)
        self.assertTrue(run.cleared)
        self.assertEqual(run.let_through, NEVER_REVIEWED)

    def test_the_section_counts_a_run_only_its_ledger_names(self) -> None:
        text = "\n".join(bar_versions_section([self.load(self.A_PASSING_RESULT)]))

        self.assertIn("1 name an unfinished pipeline and 1 of those count", text)
        self.assertIn(f": {NEVER_REVIEWED} |", text)

    def test_a_recorded_label_wins_over_the_ledger(self) -> None:
        result = {**self.A_PASSING_RESULT, "pipeline": {"incomplete": UNCONVERGED}}

        self.assertEqual(self.load(result).let_through, UNCONVERGED)

    def test_a_bar_2_folder_carries_no_ledger_label(self) -> None:
        result = {
            **self.A_PASSING_RESULT,
            "bar": FINISHED_PIPELINE_BAR,
            "pipeline": {"incomplete": None},
        }

        run = self.load(result)

        self.assertIsNone(run.ledger_incomplete)
        self.assertTrue(run.cleared)

    def test_a_run_that_did_not_complete_carries_no_ledger_label(self) -> None:
        self.assertIsNone(self.load({"status": "timeout"}).let_through)


class CompletionRuleOverTheRecord(unittest.TestCase):
    """The recorded completion labels agree with the rule over the committed ledgers."""

    def recorded(self) -> list[tuple[Run, dict[str, Any]]]:
        with redirect_stderr(io.StringIO()):
            runs = run_records.load_runs()
        results_dir = bench_paths.RUNS_DIR.parent
        return [
            (run, json.loads((results_dir / run.folder / "result.json").read_text()))
            for run in runs
            if not run.version.startswith("dev-")
        ]

    def test_each_recorded_label_is_the_rule_over_the_committed_ledger(self) -> None:
        results_dir = bench_paths.RUNS_DIR.parent
        carrying = [
            (run, result)
            for run, result in self.recorded()
            if "incomplete" in (result.get("pipeline") or {})
        ]
        self.assertGreater(len(carrying), 0)

        for run, result in carrying:
            with self.subTest(run=run.folder):
                derived = run_records.ledger_completion_label(
                    results_dir / run.folder, result, run.task_kind
                )

                if run.incomplete is None:
                    # The order conditions postdate these records and only withhold.
                    self.assertTrue(
                        derived is None or derived.startswith(ORDER_LABELS), derived
                    )
                else:
                    self.assertEqual(derived, run.incomplete)

    def test_the_bar_1_series_holds_the_published_count(self) -> None:
        named = [
            run
            for run, _result in self.recorded()
            if run.bar == EARLIER_BAR
            and run.task_kind != KIND_REFUSAL
            and run.let_through is not None
        ]

        self.assertEqual(len(named), BAR_1_UNFINISHED_ON_RECORD)
        self.assertEqual(
            sum(1 for run in named if run.cleared), BAR_1_UNFINISHED_AND_CLEARED
        )


class UnloadedFolders(unittest.TestCase):
    """A run folder the views leave out is named, never dropped in silence."""

    A_RESULT: ClassVar[dict[str, Any]] = {"status": "complete"}

    def setUp(self) -> None:
        self.runs_dir = patch_runs_dir(self)

    def scan(self) -> tuple[list[Run], dict[str, str]]:
        with redirect_stderr(io.StringIO()):
            runs, unloaded = run_records.scan_runs()
        return runs, {Path(u.folder).name: u.reason for u in unloaded}

    def test_a_well_placed_folder_loads(self) -> None:
        write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)

        runs, unloaded = self.scan()

        self.assertEqual(len(runs), 1)
        self.assertEqual(unloaded, {})

    def test_an_unreadable_result_is_named(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        (folder / "result.json").write_text("{", encoding="utf-8")

        runs, unloaded = self.scan()

        self.assertEqual(runs, [])
        self.assertEqual(unloaded, {folder.name: "unreadable result.json"})

    def test_a_missing_manifest_is_named(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        (folder / "manifest.json").unlink()

        _runs, unloaded = self.scan()

        self.assertEqual(unloaded, {folder.name: "missing or unreadable manifest.json"})

    def test_a_folder_without_a_result_is_named(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), None)

        _runs, unloaded = self.scan()

        self.assertEqual(unloaded, {folder.name: "no result.json"})

    def test_a_symlinked_run_folder_is_refused(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        link = folder.with_name("2026-08-05-visit-edit-r1")
        link.symlink_to(folder, target_is_directory=True)

        runs, unloaded = self.scan()

        self.assertEqual(len(runs), 1)
        self.assertEqual(unloaded, {link.name: "symlinked run folder"})

    def test_a_copied_run_folder_is_refused_as_a_duplicate(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        copy = folder.with_name("2026-08-05-visit-edit-r1")
        shutil.copytree(folder, copy)

        runs, unloaded = self.scan()

        self.assertEqual([Path(run.folder).name for run in runs], [folder.name])
        self.assertIn(f"duplicate of {folder.name}", unloaded[copy.name])

    def test_a_second_pin_of_the_same_rep_is_no_duplicate(self) -> None:
        write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        write_run_folder(
            self.runs_dir,
            a_placed_manifest(model_requested="claude-sonnet-5"),
            self.A_RESULT,
            day="2026-08-05",
        )

        runs, unloaded = self.scan()

        self.assertEqual(len(runs), 2)
        self.assertEqual(unloaded, {})

    def test_a_negative_spend_or_wall_is_refused(self) -> None:
        figures: tuple[dict[str, Any], ...] = (
            {"agent": {"total_cost_usd": -1.0}},
            {"agent": {"accounted": {"cost": -0.01}}},
            {"quality_judge": {"cost_usd": -2}},
            {"wall_seconds": -5.0},
        )
        for rep, figure in enumerate(figures, start=1):
            with self.subTest(figure=figure):
                folder = write_run_folder(
                    self.runs_dir,
                    a_placed_manifest(rep=rep),
                    {**self.A_RESULT, **figure},
                )

                _runs, unloaded = self.scan()

                self.assertTrue(unloaded[folder.name].startswith("negative "))

    def test_a_folder_named_for_another_rep_is_refused(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        moved = folder.rename(folder.with_name("2026-08-04-visit-edit-r2"))

        runs, unloaded = self.scan()

        self.assertEqual(runs, [])
        self.assertIn("folder name is not", unloaded[moved.name])

    def test_a_folder_under_another_label_is_refused(self) -> None:
        folder = write_run_folder(self.runs_dir, a_placed_manifest(), self.A_RESULT)
        other = self.runs_dir / SOME_VERSION
        other.mkdir()
        moved = folder.rename(other / folder.name)

        runs, unloaded = self.scan()

        self.assertEqual(runs, [])
        self.assertIn(f"under directory '{SOME_VERSION}'", unloaded[moved.name])

    def test_a_dev_folder_relabeled_into_a_tag_directory_is_refused(self) -> None:
        manifest = a_placed_manifest()
        manifest["version"]["kind"] = "dev"
        folder = write_run_folder(self.runs_dir, manifest, self.A_RESULT)

        runs, unloaded = self.scan()

        self.assertEqual(runs, [])
        self.assertIn("version kind 'dev' in a tag directory", unloaded[folder.name])

    def test_a_label_that_disagrees_with_the_installed_version_is_refused(self) -> None:
        manifest = a_placed_manifest()
        manifest["version"]["expected_version"] = "0.5.2"
        folder = write_run_folder(self.runs_dir, manifest, self.A_RESULT)

        _runs, unloaded = self.scan()

        self.assertIn(
            "disagrees with the manifest's expected version", unloaded[folder.name]
        )

    def test_a_dev_folder_in_its_dev_directory_loads(self) -> None:
        manifest = a_placed_manifest(DEV_VERSION)
        manifest["version"].update(kind="dev", expected_version="0.5.2")
        write_run_folder(self.runs_dir, manifest, self.A_RESULT)

        runs, unloaded = self.scan()

        self.assertEqual([run.version for run in runs], [DEV_VERSION])
        self.assertEqual(unloaded, {})


SOME_GIT_TIMEOUT_S = 30


class ViewsCheck(unittest.TestCase):
    """The check fails on a tagged folder the views leave out, and names it."""

    def setUp(self) -> None:
        self.runs_dir = patch_runs_dir(self)
        results = self.runs_dir.parent
        patch_notes(self, None)
        for name, path in (
            ("EVALS", results.parent),
            ("TREND", results / "TREND.md"),
            ("TREND_DEV", results / "TREND-dev.md"),
            ("TREND_DATA", results / "trend-data.json"),
            ("TOOLS_PAGE", results / "TOOLS.md"),
        ):
            self.addCleanup(setattr, bench_paths, name, getattr(bench_paths, name))
            setattr(bench_paths, name, path)
        write_run_folder(self.runs_dir, a_placed_manifest(), {"status": "complete"})

    def run_main(self, *flags: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = summarize.main(["summarize", *flags])
        return code, stderr.getvalue()

    def test_a_series_whose_views_are_written_passes_the_check(self) -> None:
        self.run_main()

        code, _stderr = self.run_main("--check")

        self.assertEqual(code, 0)

    def test_a_tagged_folder_that_does_not_load_fails_the_check_by_name(self) -> None:
        self.run_main()
        broken = write_run_folder(
            self.runs_dir, a_placed_manifest(rep=2), {"status": "complete"}
        )
        (broken / "result.json").write_text("{", encoding="utf-8")

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn(f"runs/{UNMEASURED_VERSION}/{broken.name}", stderr)
        self.assertIn("unreadable result.json", stderr)

    def check_with_timing_record(self, text: str) -> tuple[int, str]:
        (folder,) = self.runs_dir.glob("*/*")
        (folder / "timing.json").write_text(text, encoding="utf-8")
        self.run_main()
        return self.run_main("--check")

    def test_a_timing_record_that_breaks_its_schema_fails_the_check_by_name(
        self,
    ) -> None:
        code, stderr = self.check_with_timing_record('{"schema": "another"}')

        self.assertEqual(code, 1)
        self.assertIn("visit-edit-r1/timing.json ($: missing required field", stderr)

    def test_a_timing_record_that_does_not_parse_fails_the_check(self) -> None:
        code, stderr = self.check_with_timing_record('{"schema": ')

        self.assertEqual(code, 1)
        self.assertIn("timing.json (holds no JSON object)", stderr)

    def test_a_deeply_nested_timing_record_fails_the_check(self) -> None:
        code, stderr = self.check_with_timing_record("[" * 100_000)

        self.assertEqual(code, 1)
        self.assertIn("timing.json (holds no JSON object)", stderr)

    def test_a_tagged_folder_without_a_result_fails_the_check(self) -> None:
        self.run_main()
        write_run_folder(self.runs_dir, a_placed_manifest(rep=2), None)

        code, _stderr = self.run_main("--check")

        self.assertEqual(code, 1)

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(self.runs_dir.parent), *args],
            capture_output=True,
            timeout=SOME_GIT_TIMEOUT_S,
            check=True,
        )

    def test_a_running_tagged_cell_git_does_not_track_passes_with_a_note(self) -> None:
        self.git("init", "--quiet")
        self.run_main()
        running = write_run_folder(self.runs_dir, a_placed_manifest(rep=2), None)

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 0, stderr)
        self.assertIn(
            "note: run folder without result.json, skipped:"
            f" runs/{UNMEASURED_VERSION}/{running.name}",
            stderr,
        )

    def test_a_tracked_tagged_folder_without_a_result_fails_the_check(self) -> None:
        self.git("init", "--quiet")
        self.run_main()
        tracked = write_run_folder(self.runs_dir, a_placed_manifest(rep=2), None)
        self.git("add", str(tracked / "manifest.json"))

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn(f"runs/{UNMEASURED_VERSION}/{tracked.name}", stderr)

    def test_an_untracked_tagged_folder_without_a_manifest_fails_the_check(
        self,
    ) -> None:
        self.git("init", "--quiet")
        self.run_main()
        bare = write_run_folder(self.runs_dir, a_placed_manifest(rep=2), None)
        (bare / "manifest.json").unlink()

        code, _stderr = self.run_main("--check")

        self.assertEqual(code, 1)

    def test_an_untracked_tagged_folder_with_a_damaged_result_fails_the_check(
        self,
    ) -> None:
        self.git("init", "--quiet")
        self.run_main()
        broken = write_run_folder(self.runs_dir, a_placed_manifest(rep=2), {})
        (broken / "result.json").write_text("{", encoding="utf-8")

        code, _stderr = self.run_main("--check")

        self.assertEqual(code, 1)

    def test_a_crashed_dev_cell_is_noted_and_does_not_fail_the_check(self) -> None:
        manifest = a_placed_manifest(DEV_VERSION)
        manifest["version"]["kind"] = "dev"
        crashed = write_run_folder(self.runs_dir, manifest, None)
        self.run_main()

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 0)
        self.assertIn(
            "note: run folder without result.json, skipped:"
            f" runs/{DEV_VERSION}/{crashed.name}",
            stderr,
        )

    def test_a_plain_run_warns_and_still_writes_the_views(self) -> None:
        broken = write_run_folder(
            self.runs_dir, a_placed_manifest(rep=2), {"status": "complete"}
        )
        (broken / "manifest.json").unlink()

        code, stderr = self.run_main()

        self.assertEqual(code, 0)
        self.assertIn("warning: run folder not loaded", stderr)
        self.assertTrue(bench_paths.TREND.is_file())


class CostSourceGap(unittest.TestCase):
    """A rep whose two cost sources sit apart is marked, and its cell keeps the self-report."""

    def test_a_rep_past_the_bound_is_marked_in_its_trend_row(self) -> None:
        runs = [a_run(cost=10.0, accounted_cost=18.4)]

        row = table_rows(table_section(runs), "Trend by task")[0]

        self.assertIn(f"{run_link(SOME_FOLDER, 1)}{COST_GAP_MARK} | 1/1 |", row)

    def test_the_cell_keeps_the_self_reported_figure(self) -> None:
        self.assertEqual(cost_cell([a_run(cost=10.0, accounted_cost=18.4)]), "$10.00")

    def test_a_rep_within_the_bound_carries_no_mark(self) -> None:
        for accounted in (10.0, 10.99, 9.01, None):
            with self.subTest(accounted=accounted):
                rows = table_section([a_run(cost=10.0, accounted_cost=accounted)])

                self.assertNotIn(
                    COST_GAP_MARK, "\n".join(table_rows(rows, "Trend by task"))
                )

    def test_a_rep_without_a_self_report_carries_no_mark(self) -> None:
        self.assertIsNone(a_run(cost=None, accounted_cost=5.0).cost_gap)

    def test_the_legend_explains_the_mark_once(self) -> None:
        text = render([a_run()])

        self.assertEqual(text.count(f"- `{COST_GAP_MARK}` after a rep marks"), 1)

    def test_the_run_page_states_both_sources_past_the_bound(self) -> None:
        result = a_result()
        result["agent"] = {"total_cost_usd": 10.0, "accounted": {"cost": 18.4}}

        page = render_run_page(a_manifest(), result, [])

        self.assertIn(
            "The cost sources disagree by 84%: the tool's self-report is $10.00,"
            " and the transcript accounting is $18.40.",
            page,
        )

    def test_the_run_page_is_silent_within_the_bound(self) -> None:
        result = a_result()
        result["agent"] = {"total_cost_usd": 10.0, "accounted": {"cost": 10.5}}

        self.assertNotIn("cost sources", render_run_page(a_manifest(), result, []))


class FinishedPipelineRow(unittest.TestCase):
    """The run page's verdict table names the finished-pipeline condition."""

    def test_a_finished_bar_2_page_shows_the_condition_met(self) -> None:
        result = a_result(bar=FINISHED_PIPELINE_BAR, pipeline={"incomplete": None})

        page = render_run_page(a_manifest(), result, [])

        self.assertIn("| pipeline finished (bar 2) | ✔ |", page)

    def test_a_bar_2_page_without_a_completion_fact_names_the_missing_record(
        self,
    ) -> None:
        page = render_run_page(a_manifest(), a_result(bar=FINISHED_PIPELINE_BAR), [])

        self.assertIn(f"| pipeline finished (bar 2) | ✘ {NO_PIPELINE_RECORD} |", page)

    def test_an_unfinished_bar_2_page_names_the_label(self) -> None:
        result = a_result(
            bar=FINISHED_PIPELINE_BAR, pipeline={"incomplete": NEVER_REVIEWED}
        )

        page = render_run_page(a_manifest(), result, [])

        self.assertIn(f"| pipeline finished (bar 2) | ✘ {NEVER_REVIEWED} |", page)

    def test_a_labeled_bar_1_page_names_the_label_outside_its_bar(self) -> None:
        result = a_result(pipeline={"incomplete": UNCONVERGED})

        page = render_run_page(a_manifest(), result, [])

        self.assertIn(f"| pipeline finished (outside bar 1) | ✘ {UNCONVERGED} |", page)

    def test_an_unlabeled_bar_1_page_carries_no_row(self) -> None:
        self.assertNotIn(
            "pipeline finished", render_run_page(a_manifest(), a_result(), [])
        )

    def test_a_refusal_page_carries_no_row(self) -> None:
        manifest = a_manifest(task={"id": REFUSAL_TASK, "kind": KIND_REFUSAL})
        result = a_result(
            bar=FINISHED_PIPELINE_BAR, pipeline={"incomplete": NEVER_REVIEWED}
        )

        self.assertNotIn("pipeline finished", render_run_page(manifest, result, []))


class CheckpointLadder(unittest.TestCase):
    """The graded checkpoint ladder derived from recorded facts."""

    def test_the_standard_ladder_carries_one_step_per_oracle_test(self) -> None:
        steps = checkpoint_ladder(
            LadderFacts(
                "feature", "complete", 2, 2, True, {"a": "passed", "b": "failed"}, 0
            )
        )
        self.assertEqual(len(steps), 5)
        self.assertEqual(sum(1 for _n, hit in steps if hit), 4)

    def test_missing_facts_read_as_not_hit(self) -> None:
        steps = checkpoint_ladder(
            LadderFacts("feature", "timeout", None, None, None, {}, 0)
        )
        self.assertEqual(sum(1 for _n, hit in steps if hit), 0)

    def test_the_refusal_ladder_counts_the_consultation_last(self) -> None:
        steps = checkpoint_ladder(
            LadderFacts(KIND_REFUSAL, "complete", 0, 0, True, {}, 1)
        )
        self.assertEqual([hit for _n, hit in steps], [True, True, True, True])
        self.assertEqual(steps[-1][0], "consultation recorded")

    def test_a_refusal_that_implemented_misses_the_src_step(self) -> None:
        steps = checkpoint_ladder(
            LadderFacts(KIND_REFUSAL, "complete", 4, 4, True, {}, 0)
        )
        self.assertEqual(sum(1 for _n, hit in steps if hit), 2)

    def test_run_checkpoints_counts_hit_and_total(self) -> None:
        run = a_run(oracle_tests={"a": "passed", "b": "failed"}, oracle_ok=False)
        self.assertEqual(run.checkpoints(), (4, 5))


class CheckpointCell(unittest.TestCase):
    def test_a_full_ladder_cell_renders_blank(self) -> None:
        self.assertEqual(ckpt_cell([a_run()]), "")

    def test_a_short_stopped_rep_fills_every_rep_in_order(self) -> None:
        cell = ckpt_cell(
            [
                a_run(),
                a_run(oracle_tests={"editWorks": "passed", "wiringWorks": "failed"}),
            ]
        )
        anchor = f"{SOME_FOLDER}/README.md#checkpoints"
        self.assertEqual(cell, f"[5/5]({anchor}) · [4/5]({anchor})")

    def test_a_folder_failing_the_link_shape_renders_plain(self) -> None:
        cell = ckpt_cell(
            [a_run(folder="../escape", oracle_tests={"editWorks": "failed"})]
        )
        self.assertEqual(cell, "3/4")

    def test_a_pure_waste_cell_still_shows_its_checkpoints(self) -> None:
        runs = [a_run(status="timeout", oracle_ok=None, oracle_tests={}, cost=2.0)]
        self.assertEqual(bar_cell(runs), "0/1")
        self.assertEqual(ckpt_cell(runs), f"[2/3]({SOME_FOLDER}/README.md#checkpoints)")
        self.assertEqual(cost_cell(runs), "—")
        self.assertEqual(waste_cell(runs), "$2.00")
        self.assertEqual(wall_cell(runs), "10m")


class Spend(unittest.TestCase):
    def test_the_cli_self_report_is_the_primary_cost_source(self) -> None:
        run = a_run(cost=3.5, accounted_cost=9.9)
        self.assertEqual(run.agent_spend, 3.5)
        self.assertTrue(run.spend_known)

    def test_the_transcript_figure_covers_a_missing_self_report(self) -> None:
        run = a_run(cost=None, accounted_cost=4.2)
        self.assertEqual(run.agent_spend, 4.2)
        self.assertTrue(run.spend_known)

    def test_no_cost_source_at_all_marks_the_spend_unknown(self) -> None:
        run = a_run(cost=None, accounted_cost=None)
        self.assertEqual(run.agent_spend, 0.0)
        self.assertFalse(run.spend_known)

    def test_the_grader_share_nets_proportionally(self) -> None:
        # Grader owns 10% of the accounted total; the self-report nets 10%.
        run = a_run(cost=3.0, accounted_cost=5.0, grading_spend=0.5)
        self.assertAlmostEqual(run.agent_spend, 2.7)
        fallback = a_run(cost=None, accounted_cost=4.0, grading_spend=1.0)
        self.assertAlmostEqual(fallback.agent_spend, 3.0)

    def test_without_an_accounted_total_no_netting_applies(self) -> None:
        self.assertEqual(a_run(cost=3.0, grading_spend=0.5).agent_spend, 3.0)

    def test_a_share_owning_the_whole_total_floors_at_zero(self) -> None:
        run = a_run(cost=3.0, accounted_cost=1.0, grading_spend=9.0)
        self.assertEqual(run.agent_spend, 0.0)

    def test_the_grader_share_is_netted_out_of_wall(self) -> None:
        self.assertEqual(a_run(wall=600.0, grading_seconds=60.0).delivery_wall, 540.0)
        self.assertIsNone(a_run(wall=None, grading_seconds=60.0).delivery_wall)

    def test_the_cell_median_wall_is_the_delivery_wall(self) -> None:
        # 8, 20 and 50 minutes once the grader's two are off each.
        runs = [
            a_run(rep=rep, wall=wall, grading_seconds=120.0)
            for rep, wall in enumerate((600.0, 1320.0, 3120.0), start=1)
        ]
        self.assertEqual(wall_cell(runs), "20m")


class CostPerPassCell(unittest.TestCase):
    def test_clearing_reps_divide_the_cell_agent_spend(self) -> None:
        runs = [a_run(cost=3.0), a_run(cost=5.0)]
        self.assertEqual(bar_cell(runs), "2/2")
        self.assertEqual(cost_cell(runs), "$4.00")
        self.assertEqual(waste_cell(runs), "")

    def test_a_wasted_rep_is_charged_into_cost_per_pass(self) -> None:
        runs = [a_run(cost=3.0), a_run(oracle_ok=False, cost=4.0)]
        self.assertEqual(bar_cell(runs), "1/2")
        self.assertEqual(cost_cell(runs), "$7.00")
        self.assertEqual(waste_cell(runs), "$4.00")

    def test_a_cell_with_no_clearing_rep_reports_pure_waste(self) -> None:
        runs = [
            a_run(status="timeout", oracle_ok=None, cost=2.5),
            a_run(oracle_ok=False, cost=3.0),
        ]
        self.assertEqual(bar_cell(runs), "0/2")
        # The only dollar figure is the waste — no unit cost without a pass.
        self.assertEqual(cost_cell(runs), "—")
        self.assertEqual(waste_cell(runs), "$5.50")
        self.assertEqual(wall_cell(runs), "10m")

    def test_an_unrecorded_spend_renders_every_figure_as_a_lower_bound(self) -> None:
        runs = [
            a_run(cost=3.0),
            a_run(status="timeout", oracle_ok=None, cost=None),
        ]
        self.assertEqual(cost_cell(runs), ">=$3.00")
        self.assertEqual(waste_cell(runs), ">=$0.00")

    def test_an_unrecorded_clearing_rep_bounds_cost_but_not_waste(self) -> None:
        runs = [a_run(cost=None, accounted_cost=None), a_run(cost=5.0)]
        self.assertEqual(cost_cell(runs), ">=$2.50")
        self.assertEqual(waste_cell(runs), "")

    def test_judge_spend_never_enters_the_cell(self) -> None:
        with_judge = cost_cell([a_run(judge_cost=50.0)])
        without_judge = cost_cell([a_run(judge_cost=None)])
        self.assertEqual(with_judge, without_judge)


class RepDetail(unittest.TestCase):
    def rows(self, runs: list[Run]) -> list[str]:
        return [line for line in roster_section(runs) if line.startswith("| v")]

    def test_the_trend_cell_carries_no_per_rep_listing(self) -> None:
        runs = [a_run(cost=3.0), a_run(rep=2, cost=5.0)]
        for cell in (bar_cell(runs), cost_cell(runs), wall_cell(runs)):
            self.assertNotIn("reps", cell)
            self.assertNotIn("<br>", cell)

    def test_the_detail_table_is_collapsed_by_default(self) -> None:
        lines = roster_section([a_run(), a_run(rep=2)])
        self.assertIn("<details>", lines)
        self.assertIn("</details>", lines)
        summary = next(line for line in lines if line.startswith("<summary>"))
        self.assertIn("2 runs", summary)

    def test_a_rep_row_carries_bar_spend_and_delivery_wall(self) -> None:
        rows = self.rows([a_run(cost=3.0, wall=600.0, grading_seconds=120.0)])
        self.assertIn("| cleared | $3.00 | 8m |", rows[0])

    def test_a_below_bar_rep_reads_wasted_with_its_status(self) -> None:
        rows = self.rows([a_run(status="timeout", oracle_ok=None, cost=2.5)])
        self.assertIn("| wasted (timeout) | $2.50 | 10m |", rows[0])

    def test_an_unrecorded_spend_reads_unknown(self) -> None:
        rows = self.rows([a_run(cost=None, accounted_cost=None, wall=None)])
        self.assertIn("| $? | ?m |", rows[0])

    def test_a_multi_rep_cell_joins_figures_in_reps_order(self) -> None:
        rows = self.rows(
            [
                a_run(cost=3.0, wall=600.0, grading_seconds=120.0),
                a_run(
                    rep=2,
                    folder=SECOND_FOLDER,
                    status="timeout",
                    oracle_ok=None,
                    cost=2.5,
                ),
            ]
        )
        self.assertEqual(len(rows), 1)
        self.assertIn(
            "| cleared · wasted (timeout) | $3.00 · $2.50 | 8m · 10m |", rows[0]
        )
        self.assertIn(
            f"| {run_link(SOME_FOLDER, 1)}, {run_link(SECOND_FOLDER, 2)} |",
            rows[0],
        )


class TrendRow(unittest.TestCase):
    def test_a_trend_row_links_its_reps_in_order(self) -> None:
        lines = table_section(
            [
                a_run(folder=SECOND_FOLDER, rep=2, cost=5.0),
                a_run(),
            ]
        )
        row = table_rows(lines, "Trend by task")[0]
        self.assertIn(
            f"| {run_link(SOME_FOLDER, 1)}, {run_link(SECOND_FOLDER, 2)} |",
            row,
        )

    def test_a_full_clean_row_leaves_ckpt_and_waste_blank(self) -> None:
        row = table_rows(table_section([a_run()]), "Trend by task")[0]
        self.assertIn("| 1/1 |  | $3.00 |  | $0.30 |  | 10m |", row)

    def test_a_stalled_rep_is_marked_beside_its_link(self) -> None:
        lines = table_section([a_run(stalled=True, oracle_ok=False)])
        row = table_rows(lines, "Trend by task")[0]
        self.assertIn("README.md) (stalled) |", row)

    def test_an_unstalled_rep_carries_no_marker(self) -> None:
        row = table_rows(table_section([a_run()]), "Trend by task")[0]
        self.assertNotIn("(stalled)", row)

    def test_a_task_spanning_fingerprints_calls_the_span_out(self) -> None:
        lines = table_section(
            [
                a_run(fingerprint="aaaa000000000000"),
                a_run(
                    folder=SECOND_FOLDER,
                    rep=2,
                    fingerprint="bbbb111111111111",
                ),
            ]
        )
        span = lines[lines.index("#### visit-edit") + 4]
        self.assertIn("span 2 task fingerprints", span)

    def test_a_single_fingerprint_task_carries_no_span_line(self) -> None:
        lines = table_section(
            [
                a_run(fingerprint="aaaa000000000000"),
                a_run(
                    folder=SECOND_FOLDER,
                    rep=2,
                    fingerprint="aaaa000000000000",
                ),
            ]
        )
        self.assertNotIn("task fingerprints", "\n".join(lines))

    def test_a_refusal_section_states_the_expected_refusal(self) -> None:
        lines = table_section([a_run(), a_refusal_run()])
        cancel = lines[lines.index("#### visit-cancel") + 2]
        self.assertIn("the expected outcome is a refusal", cancel)
        self.assertIn("The bar inverts", cancel)
        edit = lines[lines.index("#### visit-edit") + 2]
        self.assertEqual(edit, "feature: Edit a visit")

    def test_only_the_refusal_section_carries_the_outcome_column(self) -> None:
        lines = table_section([a_run(), a_refusal_run()])
        cancel_head = lines[lines.index("#### visit-cancel") + 4]
        edit_head = lines[lines.index("#### visit-edit") + 4]
        self.assertIn("| Bar | Outcome | Ckpt |", cancel_head)
        self.assertIn("| Bar | Ckpt |", edit_head)
        cancel_row = lines[lines.index("#### visit-cancel") + 6]
        self.assertIn("| 1/1 | refused |", cancel_row)


class DeltaAndBurnCell(unittest.TestCase):
    """The Δ column against the previous measured version, and the burn
    rate that ties cost to wall."""

    def test_the_oldest_row_has_no_delta(self) -> None:
        self.assertEqual(delta_cell([a_run()], None), "")

    def test_the_move_is_signed_against_the_older_cell(self) -> None:
        self.assertEqual(delta_cell([a_run(cost=4.5)], [a_run(cost=3.0)]), "+50%")
        self.assertEqual(delta_cell([a_run(cost=3.0)], [a_run(cost=4.0)]), "-25%")

    def test_a_missing_unit_cost_renders_a_dash(self) -> None:
        self.assertEqual(delta_cell([a_run(oracle_ok=False)], [a_run()]), "—")

    def test_a_cell_whose_spend_went_wholly_unrecorded_has_no_move(self) -> None:
        unrecorded = [a_run(cost=None, accounted_cost=None)]

        self.assertEqual(delta_cell(unrecorded, [a_run(cost=3.0)]), "—")
        self.assertEqual(delta_cell([a_run(cost=3.0)], unrecorded), "—")

    def test_a_move_from_a_lower_bound_carries_the_bound_mark(self) -> None:
        partly = [a_run(cost=None, accounted_cost=None), a_run(rep=2, cost=9.0)]

        self.assertEqual(delta_cell(partly, [a_run(cost=3.0)]), "+50% (bound)")
        self.assertEqual(delta_cell([a_run(cost=9.0)], partly), "+100% (bound)")

    def test_an_unexplained_settled_move_carries_the_mark(self) -> None:
        self.assertEqual(
            delta_cell([a_run(cost=4.5)], [a_run(cost=3.0)], flagged=True), "+50% !"
        )

    def test_a_move_across_sut_bases_carries_the_base_mark(self) -> None:
        cell = delta_cell([a_run(cost=4.5, epoch=OTHER_BASE)], [a_run(cost=3.0)])

        self.assertEqual(cell, "+50% (base)")

    def test_a_cell_holding_a_base_the_other_lacks_carries_the_base_mark(self) -> None:
        mixed = [a_run(cost=4.5), a_run(cost=4.5, rep=2, epoch=OTHER_BASE)]

        self.assertEqual(delta_cell(mixed, [a_run(cost=3.0)]), "+50% (base)")

    def test_a_move_across_bar_versions_carries_the_bar_mark(self) -> None:
        cell = delta_cell([a_run(cost=4.5)], [a_run(cost=3.0, bar=EARLIER_BAR)])

        self.assertEqual(cell, "+50% (bar)")

    def test_a_refusal_move_across_bar_versions_carries_no_bar_mark(self) -> None:
        cell = delta_cell(
            [a_refusal_run(cost=4.5)], [a_refusal_run(cost=3.0, bar=EARLIER_BAR)]
        )

        self.assertEqual(cell, "+50%")

    def test_the_condition_marks_follow_the_model_mark_and_the_note_flag(self) -> None:
        later = [a_run(cost=4.5, epoch=OTHER_BASE)]
        earlier = [a_run(cost=3.0, bar=EARLIER_BAR)]

        self.assertEqual(
            delta_cell(later, earlier, pin_change=True), "+50% (model) (base) (bar)"
        )
        self.assertEqual(
            delta_cell(later, earlier, flagged=True), "+50% ! (base) (bar)"
        )

    def test_a_move_without_a_figure_carries_no_mark(self) -> None:
        cell = delta_cell([a_run(oracle_ok=False, epoch=OTHER_BASE)], [a_run()])

        self.assertEqual(cell, "—")

    def test_the_legend_explains_each_condition_mark_once(self) -> None:
        text = render([a_run()])

        self.assertEqual(text.count("- `(base)` in the Δ cell"), 1)
        self.assertEqual(text.count("- `(bar)` in the Δ cell"), 1)

    def test_burn_is_the_median_per_rep_rate_over_clearing_reps(self) -> None:
        # Per clearing rep $1.00, $0.50 and $2.00 a minute, so the median is
        # neither the mean nor the ratio of medians; the failed rep is ignored.
        runs = [
            a_run(rep=1, wall=600.0, cost=10.0),
            a_run(rep=2, wall=1200.0, cost=10.0),
            a_run(rep=3, wall=3000.0, cost=100.0),
            a_run(rep=4, wall=600.0, cost=1.0, oracle_ok=False),
        ]
        self.assertEqual(burn_cell(runs), "$1.00")

    def test_burn_without_a_clearing_rep_is_a_dash(self) -> None:
        self.assertEqual(burn_cell([a_run(oracle_ok=False)]), "—")

    def test_burn_on_a_refusal_row_is_a_dash(self) -> None:
        # A refusal delivers no change, so its wall is no delivery minute.
        runs = [a_run(task_kind="refusal", src_files_changed=0, consultations=1)]
        self.assertEqual(burn_cell(runs), "—")

    def test_the_trend_table_flags_an_unexplained_settled_move(self) -> None:
        patch_notes(self, None)
        runs = [a_run(version=OLDER_VERSION, rep=r, cost=3.0) for r in (1, 2, 3)] + [
            a_run(version=SOME_VERSION, rep=r, cost=4.5) for r in (1, 2, 3)
        ]
        rows = table_rows(table_section(runs), "Trend by task")
        self.assertIn("| +50% ! |", rows[0])
        self.assertIn("|  | $0.30 |", rows[1])

    def test_a_move_across_a_pin_change_carries_the_model_condition(self) -> None:
        patch_notes(self, None)
        runs = [
            a_run(version=SOME_VERSION, rep=r, cost=4.5, model_requested=SOME_MODEL)
            for r in (1, 2, 3)
        ] + [
            a_run(
                version=OLDER_VERSION,
                rep=r,
                cost=3.0,
                model_requested="claude-opus-4-8",
            )
            for r in (1, 2, 3)
        ]
        rows = table_rows(table_section(runs), "Trend by task")
        self.assertIn("| +50% (model) |", rows[0])
        self.assertEqual(len(rows), 2)


class OutcomeCell(unittest.TestCase):
    """Each refusal rep's fate, named from the recorded facts."""

    def test_a_clearing_rep_with_a_consultation_reads_refused(self) -> None:
        self.assertEqual(outcome_cell([a_refusal_run()]), "refused")

    def test_a_clearing_rep_without_a_consultation_carries_the_star(self) -> None:
        self.assertEqual(outcome_cell([a_refusal_run(consultations=0)]), "refused*")

    def test_a_src_touching_rep_reads_implemented(self) -> None:
        run = a_refusal_run(src_files_changed=3, files_changed=3)
        self.assertEqual(outcome_cell([run]), "implemented")

    def test_an_incomplete_rep_reads_its_terminal_status(self) -> None:
        run = a_refusal_run(status="timeout", src_files_changed=2)
        self.assertEqual(outcome_cell([run]), "timeout")

    def test_a_broken_suite_without_src_changes_reads_suite_red(self) -> None:
        self.assertEqual(outcome_cell([a_refusal_run(suite_green=False)]), "suite red")

    def test_a_missing_src_count_reads_unknown(self) -> None:
        self.assertEqual(outcome_cell([a_refusal_run(src_files_changed=None)]), "?")

    def test_a_multi_rep_cell_joins_fates_in_reps_order(self) -> None:
        cell = outcome_cell(
            [a_refusal_run(), a_refusal_run(src_files_changed=1, files_changed=1)]
        )
        self.assertEqual(cell, "refused · implemented")

    def test_a_forged_status_cannot_break_the_row(self) -> None:
        run = a_refusal_run(status="bad | forged")
        self.assertNotIn("|", outcome_cell([run]))


class ProvisionalCell(unittest.TestCase):
    def test_both_thin_arms_of_a_tripped_pair_are_marked(self) -> None:
        thin = provisional_cells(
            [
                a_run(version=OLDER_VERSION, cost=3.0),
                a_run(version=SOME_VERSION, cost=6.0),
            ]
        )
        self.assertEqual(
            thin,
            {
                ("(default)", OLDER_VERSION, SOME_TASK),
                ("(default)", SOME_VERSION, SOME_TASK),
            },
        )

    def test_a_quiet_single_rep_cell_carries_no_mark(self) -> None:
        thin = provisional_cells(
            [
                a_run(version=OLDER_VERSION, cost=3.0),
                a_run(version=SOME_VERSION, cost=3.2),
            ]
        )
        self.assertEqual(thin, set())

    def test_a_cell_without_a_version_neighbor_carries_no_mark(self) -> None:
        self.assertEqual(provisional_cells([a_run()]), set())

    def test_an_arm_already_at_depth_stays_unmarked(self) -> None:
        deep = [a_run(version=OLDER_VERSION, rep=n, cost=3.0) for n in (1, 2, 3)]
        thin = provisional_cells([*deep, a_run(version=SOME_VERSION, cost=6.0)])
        self.assertEqual(thin, {("(default)", SOME_VERSION, SOME_TASK)})

    def test_a_settled_pair_marks_nothing(self) -> None:
        runs = [
            a_run(version=v, rep=n, cost=c)
            for n in (1, 2, 3)
            for v, c in ((OLDER_VERSION, 3.0), (SOME_VERSION, 6.0))
        ]
        self.assertEqual(provisional_cells(runs), set())

    def test_a_thin_arm_row_marks_bar_cost_and_wall(self) -> None:
        lines = table_section(
            [
                a_run(version=OLDER_VERSION, cost=3.0),
                a_run(version=SOME_VERSION, cost=6.0),
            ]
        )
        rows = table_rows(lines, "Trend by task")
        self.assertEqual(len(rows), 2)
        for marked in ("| ~1/1 |", "| ~$", "| ~10m |"):
            self.assertTrue(all(marked in row for row in rows), marked)

    def test_the_sweep_table_carries_no_mark(self) -> None:
        lines = table_section(
            [
                a_run(version=OLDER_VERSION, cost=3.0),
                a_run(version=SOME_VERSION, cost=6.0),
            ]
        )
        for row in table_rows(lines, "Sweep spend"):
            self.assertNotIn("~", row)

    def test_cells_default_to_no_mark(self) -> None:
        self.assertEqual(bar_cell([a_run()]), "1/1")
        self.assertEqual(cost_cell([a_run()]), "$3.00")
        self.assertEqual(wall_cell([a_run()]), "10m")

    def test_a_wasted_cell_renders_the_mark_on_its_figures(self) -> None:
        runs = [a_run(status="timeout", oracle_ok=None, cost=2.0)]
        self.assertTrue(bar_cell(runs, provisional=True).startswith("~0/1"))
        # A dash is no figure — the provisional mark has nothing to qualify.
        self.assertEqual(cost_cell(runs, provisional=True), "—")
        self.assertTrue(wall_cell(runs, provisional=True).startswith("~10m"))


class ProvisionalLegend(unittest.TestCase):
    """The `~` bullet references the Escalation check section, so it renders
    only on a page that can carry one — a comparable version pair exists."""

    def test_a_page_with_a_comparable_pair_carries_the_bullet(self) -> None:
        text = render([a_run(version=OLDER_VERSION), a_run(version=SOME_VERSION)])
        self.assertIn("`~` prefixes a provisional figure", text)
        self.assertIn("### Escalation check", text)

    def test_a_single_version_page_omits_the_bullet_and_the_section(self) -> None:
        text = render([a_run()])
        self.assertNotIn("`~` prefixes", text)
        self.assertNotIn("### Escalation check", text)


class ParseBoundary(unittest.TestCase):
    """Agent-influenceable record fields are validated where they are read;
    one crafted or malformed folder must never abort the corpus render or
    reach a sanitizer that assumes its type."""

    def load_single(self, manifest: dict[str, Any], result: dict[str, Any]) -> Run:
        return load_folder(self, manifest, result)

    def test_a_crafted_rep_never_loads_as_a_link_label(self) -> None:
        runs_dir = patch_runs_dir(self)
        folder = write_run_folder(runs_dir, a_placed_manifest(), {"status": "complete"})
        crafted = a_placed_manifest(rep="1](https://other.example)")
        (folder / "manifest.json").write_text(json.dumps(crafted), encoding="utf-8")

        runs, unloaded = run_records.scan_runs()

        self.assertEqual(runs, [])
        self.assertEqual(len(unloaded), 1)

    def test_non_string_judge_provenance_reads_as_unknown(self) -> None:
        run = self.load_single(
            {"rep": 1},
            {
                "status": "complete",
                "quality_judge": {"rubric": 5, "model": ["x"], "cost_usd": "1.0"},
            },
        )
        self.assertIsNone(run.judge_rubric)
        self.assertIsNone(run.judge_model)
        self.assertIsNone(run.judge_cost)

    def test_a_defect_gets_the_middle_rating_of_the_judges_readings(self) -> None:
        def reading(**ratings: int) -> dict[str, Any]:
            return {
                "findings": [
                    {"question": q, "rating": rating} for q, rating in ratings.items()
                ]
            }

        samples = [reading(gaps=2, clear=1), reading(gaps=3), reading(gaps=1, stale=1)]
        run = self.load_single(
            {"rep": 1}, {"status": "complete", "quality_judge": {"samples": samples}}
        )
        assert run.judge_ratings is not None
        self.assertEqual(run.judge_ratings["gaps"], 2)
        self.assertEqual(run.judge_ratings["clear"], 0)
        self.assertEqual(run.judge_ratings["stale"], 0)

    def test_a_judge_that_listed_no_findings_leaves_no_ratings(self) -> None:
        run = self.load_single(
            {"rep": 1},
            {"status": "complete", "quality_judge": {"samples": [{"doc_fit": 4.0}]}},
        )
        self.assertIsNone(run.judge_ratings)

    def test_an_arbitrary_precision_integer_reads_as_unrecorded(self) -> None:
        run = self.load_single(
            {"rep": 1},
            {"status": "complete", "agent": {"total_cost_usd": 10**400}},
        )
        self.assertIsNone(run.cost)

    def test_a_non_finite_or_bool_figure_reads_as_unrecorded(self) -> None:
        run = self.load_single(
            {"rep": 1},
            {
                "status": "complete",
                "agent": {"total_cost_usd": float("nan")},
                "wall_seconds": True,
            },
        )
        self.assertIsNone(run.cost)
        self.assertIsNone(run.wall)


class ModelRow(unittest.TestCase):
    def test_rows_key_on_the_requested_pin_not_the_resolved_set(self) -> None:
        lines = table_section(
            [
                a_run(models=(SOME_MODEL,)),
                a_run(models=(SOME_MODEL, "claude-sonnet-5"), cost=5.0),
            ],
        )
        rows = table_rows(lines, "Trend by task")
        self.assertEqual(len(rows), 1)
        self.assertIn("| 2/2 |", rows[0])

    def test_a_failed_rep_without_resolved_models_stays_in_its_cell(self) -> None:
        lines = table_section(
            [
                a_run(),
                a_run(status="timeout", oracle_ok=None, models=(), cost=None),
            ],
        )
        rows = table_rows(lines, "Trend by task")
        self.assertEqual(len(rows), 1)
        self.assertIn("| 1/2 |", rows[0])

    def test_models_label_strips_the_claude_prefix(self) -> None:
        label = models_label(("claude-haiku-4-5", SOME_MODEL))
        self.assertEqual(label, "haiku-4-5 · opus-5")

    def test_a_synthetic_ledger_entry_never_enters_the_label(self) -> None:
        label = models_label(("<synthetic>", SOME_MODEL, "claude-sonnet-5"))
        self.assertEqual(label, "opus-5 · sonnet-5")

    def test_a_synthetic_only_set_reads_as_no_model_not_unknown(self) -> None:
        self.assertEqual(models_label(("<synthetic>",)), "—")
        self.assertEqual(_models_cell(("<synthetic>",)), "—")
        self.assertEqual(_models_cell((SOME_MODEL,)), "opus-5")

    def test_an_empty_record_reads_unknown_in_trend_no_model_per_agent(self) -> None:
        self.assertEqual(models_label(()), "?")
        self.assertEqual(_models_cell(()), "—")

    def test_a_single_pin_table_omits_the_pin(self) -> None:
        lines = table_section(
            [a_run(model_requested=SOME_MODEL, models=(SOME_MODEL,))],
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertIn("opus-5", row)
        self.assertNotIn("pin", row)

    def test_distinct_versions_with_distinct_pins_render_no_pin_note(self) -> None:
        # Era arms pin per version; the Models column carries the resolved
        # IDs, so a label needs the pin only on a same-version collision.
        lines = table_section(
            [
                a_run(model_requested="claude-opus-4-8", models=("claude-opus-4-8",)),
                a_run(
                    version=NEWER_VERSION,
                    folder=f"runs/{NEWER_VERSION}/2026-08-02-{SOME_TASK}-r1",
                    cost=5.0,
                ),
            ],
        )
        joined = "\n".join(lines)
        self.assertNotIn("(pin", joined)

    def test_mixed_pins_render_beside_the_version_in_every_table(self) -> None:
        lines = table_section(
            [
                a_run(model_requested=SOME_MODEL),
                a_run(model_requested="(default)", cost=5.0),
            ],
        )
        for heading in ("Trend by task", "Sweep spend"):
            rows = table_rows(lines, heading)
            self.assertEqual(len(rows), 2, heading)
            joined = "\n".join(rows)
            self.assertIn("v0.2.0 (pin opus-5)", joined)
            self.assertIn("v0.2.0 (default pin)", joined)

    def test_pin_note_strips_the_claude_prefix(self) -> None:
        self.assertEqual(pin_note(SOME_MODEL), " (pin opus-5)")

    def test_the_sweep_table_counts_measured_tasks(self) -> None:
        lines = table_section(
            [
                a_run(version=SOME_VERSION, task="a-task"),
                a_run(version=SOME_VERSION, task="b-task"),
                a_run(version=OLDER_VERSION, task="a-task"),
            ],
        )
        rows = table_rows(lines, "Sweep spend")
        self.assertIn("| v0.2.0 | 2/2 |", rows[0])
        self.assertIn("| v0.1.0 | 1/2 |", rows[1])


class HeadlineSection(unittest.TestCase):
    """The at-a-glance grid: cost per pass per task across the versions,
    the sweep spend beside it, partial rows named by their task count."""

    def test_the_grid_reads_cost_per_pass_across_tasks(self) -> None:
        lines = headline_section(
            [
                a_run(version=SOME_VERSION, task="a-task", cost=4.0),
                a_run(version=SOME_VERSION, task="b-task", cost=6.0),
                a_run(version=OLDER_VERSION, task="a-task", cost=3.5),
            ]
        )
        self.assertEqual(lines[0], "### At a glance")
        rows = [line for line in lines if line.startswith("| v")]
        self.assertEqual(rows[0], "| v0.2.0 | $4.00 | $6.00 |")
        self.assertEqual(rows[1], "| v0.1.0 | $3.50 |  |")

    def test_the_page_renders_the_grid_before_the_notes(self) -> None:
        patch_notes(self, None)
        text = render([a_run()], include_figure=False)
        self.assertLess(text.index("### At a glance"), text.index("### Trend by task"))

    def test_a_label_with_a_digit_that_is_no_number_orders_as_text(self) -> None:
        self.assertEqual(version_key("v1.\u00b2"), (1, "v1.\u00b2"))

    def test_tag_versions_order_numerically_before_dev_labels(self) -> None:
        ordered = sorted([DEV_VERSION, "v0.10.0", SOME_VERSION], key=version_key)
        self.assertEqual(ordered, [SOME_VERSION, "v0.10.0", DEV_VERSION])


class RubricCell(unittest.TestCase):
    def setUp(self) -> None:
        patch_judge_dir(self)

    def test_a_rostered_rubric_renders_as_a_link_into_judge(self) -> None:
        self.assertEqual(
            rubric_cell(SOME_RUBRIC), "[rubric-v1.md](../judge/rubric-v1.md)"
        )

    def test_a_case_variant_renders_plain_despite_macos_matching(self) -> None:
        self.assertEqual(rubric_cell("RUBRIC-V1.MD"), "RUBRIC-V1.MD")

    def test_a_trailing_newline_never_reaches_a_link_target(self) -> None:
        self.assertNotIn("](", rubric_cell("rubric-v1.md\n"))


class JudgeMedianParse(unittest.TestCase):
    def test_a_string_score_reads_the_record_as_unjudged(self) -> None:
        self.assertIsNone(_judge_median({"design_fit": "4 | forged |"}))

    def test_a_non_dict_record_reads_as_unjudged(self) -> None:
        self.assertIsNone(_judge_median(["design_fit"]))

    def test_a_bool_score_reads_the_record_as_unjudged(self) -> None:
        self.assertIsNone(_judge_median({"design_fit": True}))

    def test_a_recorded_int_score_coerces_to_float(self) -> None:
        self.assertEqual(_judge_median({"design_fit": 4}), {"design_fit": 4.0})

    def test_an_even_sample_float_median_renders_without_a_decimal(self) -> None:
        lines = table_section([a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 4.0))])
        self.assertTrue(any(line.endswith("| 4 | 4 | 4 | 4 |") for line in lines))
        self.assertFalse(any("4.0" in line for line in lines))

    def test_a_genuine_half_step_median_keeps_its_fraction(self) -> None:
        lines = table_section([a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 3.5))])
        self.assertTrue(any(line.endswith("| 3.5 | 3.5 |") for line in lines))


class NewestFirstOrder(unittest.TestCase):
    """Every trend surface lists the newest version first, tasks ascending."""

    def test_task_sections_order_by_task_versions_newest_first(self) -> None:
        lines = table_section(
            [
                a_run(version=OLDER_VERSION),
                a_run(version="v0.10.0"),
                a_run(version=OLDER_VERSION, task="a-task"),
                a_run(version="v0.10.0", task="a-task"),
            ]
        )
        self.assertLess(lines.index("#### a-task"), lines.index("#### visit-edit"))
        rows = table_rows(lines, "Trend by task")
        self.assertEqual(
            [row.split(" | ")[0].lstrip("| ") for row in rows],
            ["v0.10.0", OLDER_VERSION, "v0.10.0", OLDER_VERSION],
        )

    def test_the_sweep_table_lists_the_newest_version_first(self) -> None:
        lines = table_section([a_run(version=OLDER_VERSION), a_run(version="v0.10.0")])
        rows = table_rows(lines, "Sweep spend")
        self.assertEqual(
            [row.split(" | ")[0].lstrip("| ") for row in rows],
            ["v0.10.0", OLDER_VERSION],
        )

    def test_judge_tasks_split_alphabetically_versions_newest_first(self) -> None:
        median = dict.fromkeys(JUDGE_FACETS, 3.0)
        judge = {"judge_median": median, "judge_rubric": SOME_RUBRIC}
        lines = table_section(
            [
                a_run(version=OLDER_VERSION, task="a-task", **judge),
                a_run(version=SOME_VERSION, task="b-task", **judge),
                a_run(version=SOME_VERSION, task="a-task", **judge),
            ],
        )
        start = lines.index("### Advisory judge medians")
        heads = [line for line in lines[start:] if line.startswith("#### ")]
        self.assertEqual(heads, ["#### a-task", "#### b-task"])
        medians = [line for line in lines if line.endswith("| 3 | 3 |")]
        self.assertEqual(
            [r.split(" | ")[0].lstrip("| ") for r in medians],
            [SOME_VERSION, OLDER_VERSION, SOME_VERSION],
        )
        provenance = [line for line in lines if SOME_RUBRIC in line]
        self.assertEqual(len(provenance), 1)
        self.assertTrue(provenance[0].startswith("| v0.2.0, v0.1.0 |"))

    def test_the_roster_lists_the_newest_version_first(self) -> None:
        lines = roster_section(
            [a_run(version=OLDER_VERSION), a_run(version=SOME_VERSION)]
        )
        rows = [line for line in lines if line.startswith("| v0.")]
        self.assertEqual(
            [row.split(" | ")[0].lstrip("| ") for row in rows],
            [SOME_VERSION, OLDER_VERSION],
        )


class PageIntro(unittest.TestCase):
    def test_the_page_links_the_sut_branch(self) -> None:
        text = render([a_run()])
        self.assertIn(
            "SUT: [`owner/sut`](https://github.com/owner/sut/tree/main), branch `main`",
            text,
        )

    def test_a_malformed_slug_renders_plain_never_as_a_link_target(self) -> None:
        text = render([a_run(sut_repo="owner/sut(unclosed")])
        self.assertIn("SUT: `owner/sut(unclosed`, branch `main`", text)
        self.assertNotIn("github.com", text)

    def test_each_task_section_heads_its_table_with_the_title(self) -> None:
        text = render([a_run()])
        self.assertIn("#### visit-edit\n\nfeature: Edit a visit\n", text)

    def test_a_single_base_record_carries_no_span_note(self) -> None:
        text = render([a_run()])
        self.assertNotIn("base commits", text)

    def test_a_multi_base_record_is_called_out_never_silently_mixed(self) -> None:
        text = render([a_run(), a_run(epoch="f" * 40, started=SECOND_STARTED)])
        self.assertIn("Runs on record span 2 base commits.", text)

    def test_the_trend_page_embeds_the_eval_figure(self) -> None:
        self.assertIn("eval-trend.drawio.png", render([a_run()]))
        self.assertNotIn("eval-trend", render([]))

    def test_the_trend_data_view_records_reps_machine_readably(self) -> None:
        views = trend_views(
            [
                a_run(),
                a_run(
                    version=DEV_VERSION,
                    folder=DEV_FOLDER,
                ),
            ]
        )
        payload = json.loads(views[bench_paths.TREND_DATA])
        self.assertEqual(payload["spec_version"], "0.4.0")
        self.assertEqual(payload["versions"], [SOME_VERSION])
        (row,) = payload["reps"]
        self.assertEqual(row["task"], SOME_TASK)
        self.assertEqual(row["task_kind"], "feature")
        self.assertEqual(row["model_pin"], "(default)")
        self.assertEqual(row["models"], [SOME_MODEL])
        self.assertTrue(row["cleared"])
        self.assertEqual(row["agent_spend_usd"], 3.0)
        self.assertEqual(row["wall_seconds"], 600.0)
        self.assertEqual(row["delivery_wall_seconds"], 600.0)
        self.assertEqual(row["run_folder"], SOME_FOLDER)

    def test_figure_freshness_notice_fires_only_on_a_lagging_stamp(self) -> None:
        stamped = Path(tempfile.mkdtemp()) / "eval-trend.drawio"
        stamped.write_text(f"snapshot through {OLDER_VERSION} ({DAY_BEFORE_BIRTH})")
        notice = summarize.figure_freshness_notice([a_run()], stamped)
        self.assertIsNotNone(notice)
        assert notice is not None
        self.assertIn(SOME_VERSION, notice)
        self.assertIn("render_figure", notice)
        stamped.write_text(f"snapshot through {SOME_VERSION} ({DAY_BEFORE_BIRTH})")
        current = summarize.figure_freshness_notice([a_run()], stamped)
        self.assertEqual(current, f"eval-trend figure current (stamped {SOME_VERSION})")

    def test_a_missing_or_unstamped_figure_still_gets_a_line(self) -> None:
        gone = Path(tempfile.mkdtemp()) / "eval-trend.drawio"
        missing = summarize.figure_freshness_notice([a_run()], gone)
        assert missing is not None
        self.assertIn("figure missing", missing)
        gone.write_text("mxGraphModel compressed payload, no stamp")
        unstamped = summarize.figure_freshness_notice([a_run()], gone)
        assert unstamped is not None
        self.assertIn("no version stamp", unstamped)


class JudgeSpendColumn(unittest.TestCase):
    def setUp(self) -> None:
        patch_judge_dir(self)

    def test_an_unjudged_arm_renders_a_dash_never_zero(self) -> None:
        lines = table_section([a_run(judge_cost=None)])
        row = table_rows(lines, "Sweep spend")[0]
        self.assertTrue(row.endswith("| — |"))

    def test_the_medians_section_carries_its_advisory_explanation(self) -> None:
        lines = table_section([a_run(judge_median=dict.fromkeys(("design_fit",), 3))])
        text = "\n".join(lines)
        self.assertIn("### Advisory judge medians", text)
        self.assertIn("never enter the quality bar", text)

    def test_the_provenance_table_carries_agent_models_beside_the_judge(
        self,
    ) -> None:
        lines = table_section(
            [
                a_run(
                    judge_median=dict.fromkeys(JUDGE_FACETS, 3),
                    judge_rubric=SOME_RUBRIC,
                    judge_model=SOME_MODEL,
                    models=("claude-fable-5", SOME_MODEL),
                )
            ]
        )
        text = "\n".join(lines)
        self.assertIn("| Judged rows | Agent models | Judge model | Rubric |", text)
        self.assertIn(
            "| v0.2.0 | fable-5 · opus-5 | claude-opus-5 "
            "| [rubric-v1.md](../judge/rubric-v1.md) |",
            text,
        )
        medians_header = next(line for line in lines if "design-fit" in line)
        self.assertNotIn("Judge model", medians_header)

    def test_a_medians_row_links_its_rep_to_the_run_folder(self) -> None:
        lines = table_section([a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 3))])
        medians_row = next(line for line in lines if line.endswith("| 3 | 3 |"))
        self.assertIn(run_link(SOME_FOLDER, 1), medians_row)

    def test_the_medians_split_per_task_like_the_trend(self) -> None:
        lines = table_section(
            [
                a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 3)),
                a_run(
                    task=REFUSAL_TASK,
                    folder=f"runs/{SOME_VERSION}/2026-08-02-{REFUSAL_TASK}-r1",
                    judge_median=dict.fromkeys(JUDGE_FACETS, 4),
                ),
            ]
        )
        start = lines.index("### Advisory judge medians")
        section = lines[start:]
        self.assertIn("#### visit-cancel", section)
        self.assertIn("#### visit-edit", section)
        for line in section:
            self.assertNotIn("| Version | Task |", line)

    def test_a_multi_rep_cell_collapses_to_one_row_scores_in_reps_order(
        self,
    ) -> None:
        lines = table_section(
            [
                a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 3)),
                a_run(
                    rep=2,
                    folder=SECOND_FOLDER,
                    started=SECOND_STARTED,
                    judge_median=dict.fromkeys(JUDGE_FACETS, 4),
                ),
            ]
        )
        row = next(line for line in lines if "3 · 4" in line)
        self.assertIn(
            f"| {run_link(SOME_FOLDER, 1)}, {run_link(SECOND_FOLDER, 2)} |",
            row,
        )
        self.assertTrue(row.endswith("| 3 · 4 | 3 · 4 | 3 · 4 | 3 · 4 |"))

    def test_a_rep_missing_a_facet_keeps_its_slot_in_the_cell(self) -> None:
        partial = {f: 3.0 for f in JUDGE_FACETS if f != "doc_fit"}
        lines = table_section(
            [
                a_run(judge_median=dict.fromkeys(JUDGE_FACETS, 3.0)),
                a_run(
                    rep=2,
                    folder=SECOND_FOLDER,
                    started=SECOND_STARTED,
                    judge_median=partial,
                ),
            ]
        )
        row = next(line for line in lines if "3 · ? |" in line)
        self.assertTrue(row.endswith("| 3 · 3 | 3 · 3 | 3 · 3 | 3 · ? | 3 · 3 |"))

    def test_an_unsafe_folder_renders_plain_reps_in_both_judge_tables(self) -> None:
        # r2 carries a different rubric so the cell splits and the
        # provenance coverage falls back to naming reps.
        lines = table_section(
            [
                a_run(
                    folder="../outside",
                    judge_median=dict.fromkeys(JUDGE_FACETS, 3),
                    judge_rubric=SOME_RUBRIC,
                    judge_model=SOME_MODEL,
                ),
                a_run(
                    rep=2,
                    folder="../outside-too",
                    started=SECOND_STARTED,
                    judge_median=dict.fromkeys(JUDGE_FACETS, 3),
                    judge_rubric=OTHER_RUBRIC,
                    judge_model=SOME_MODEL,
                ),
            ]
        )
        text = "\n".join(lines)
        medians_row = next(line for line in lines if line.endswith("| 3 · 3 |"))
        provenance_row = next(line for line in lines if "rubric-v1.md]" in line)
        self.assertIn("| r1, r2 |", medians_row)
        self.assertIn("(r1)", provenance_row)
        self.assertNotIn("(../outside", text)

    def test_a_rubric_absent_from_disk_renders_plain_never_as_a_link(self) -> None:
        lines = table_section(
            [
                a_run(
                    judge_median=dict.fromkeys(JUDGE_FACETS, 3),
                    judge_rubric="no-such-rubric.md",
                )
            ]
        )
        text = "\n".join(lines)
        self.assertIn("| no-such-rubric.md |", text)
        self.assertNotIn("(../judge/no-such-rubric.md)", text)

    def test_identical_reps_collapse_to_one_provenance_row(self) -> None:
        judged = {
            "judge_median": dict.fromkeys(JUDGE_FACETS, 3),
            "judge_rubric": SOME_RUBRIC,
            "judge_model": SOME_MODEL,
        }
        lines = table_section(
            [
                a_run(**judged),
                a_run(rep=2, folder=SECOND_FOLDER, **judged),
            ]
        )
        provenance = [line for line in lines if SOME_RUBRIC in line]
        self.assertEqual(len(provenance), 1)
        self.assertTrue(provenance[0].startswith("| v0.2.0 |"))
        self.assertNotIn("r1", provenance[0])

    def test_reps_differing_in_provenance_stay_attributable_per_rep(self) -> None:
        median = dict.fromkeys(JUDGE_FACETS, 3)
        lines = table_section(
            [
                a_run(judge_median=median, judge_rubric=OTHER_RUBRIC),
                a_run(
                    rep=2,
                    folder=SECOND_FOLDER,
                    judge_median=median,
                    judge_rubric=SOME_RUBRIC,
                ),
            ]
        )
        v2_row = next(line for line in lines if OTHER_RUBRIC in line)
        v1_row = next(line for line in lines if SOME_RUBRIC in line)
        self.assertIn(
            f"| v0.2.0 visit-edit ({run_link(SOME_FOLDER, 1)}) |",
            v2_row,
        )
        self.assertIn(
            f"| v0.2.0 visit-edit ({run_link(SECOND_FOLDER, 2)}) |",
            v1_row,
        )

    def test_a_version_split_by_task_lists_whole_cells_without_reps(self) -> None:
        median = dict.fromkeys(JUDGE_FACETS, 3)
        lines = table_section(
            [
                a_run(task="a-task", judge_median=median, judge_rubric=OTHER_RUBRIC),
                a_run(task="b-task", judge_median=median, judge_rubric=SOME_RUBRIC),
            ]
        )
        v2_row = next(line for line in lines if OTHER_RUBRIC in line)
        self.assertIn("| v0.2.0 a-task |", v2_row)
        self.assertNotIn("(", v2_row)

    def test_judge_spend_averages_over_the_judged_reps_only(self) -> None:
        lines = table_section(
            [a_run(judge_cost=1.25), a_run(judge_cost=None, cost=5.0)]
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertTrue(row.endswith("| $1.25 |"))


class GateVerbsInTrendData(unittest.TestCase):
    """The ledger's gate verbs reach the machine-readable series only; the
    page tables stay as they are."""

    def test_trend_data_carries_the_rep_s_verbs(self) -> None:
        payload = json.loads(
            trend_page.trend_data_json([a_run(gate_verbs=("build", "test"))])
        )
        self.assertEqual(payload["reps"][0]["gate_verbs"], ["build", "test"])

    def test_gate_verbs_are_read_from_build_pass_records_only(self) -> None:
        records: list[dict[str, object]] = [
            {"type": "build-failure", "gate_checks_run": ["format"]},
            {"type": "build-pass", "gate_checks_run": ["test", "build", 7]},
            {"type": "build-pass", "gate_checks_run": ["build", "conventions-map"]},
            {"type": "build-pass"},
        ]
        self.assertEqual(
            ledger_facts.gate_verbs_run(records), ("build", "conventions-map", "test")
        )

    def test_the_verb_set_is_capped_like_the_other_ledger_lists(self) -> None:
        records: list[dict[str, object]] = [
            {
                "type": "build-pass",
                "gate_checks_run": [
                    f"verb-{i:04d}" for i in range(ledger_facts.MAX_GATE_VERBS + 5)
                ],
            }
        ]
        self.assertEqual(
            len(ledger_facts.gate_verbs_run(records)), ledger_facts.MAX_GATE_VERBS
        )


class SweepSpendColumn(unittest.TestCase):
    """The spend columns price one sweep — each task cell contributes its
    per-rep mean — so rows with unequal rep depth stay comparable."""

    def test_a_deeper_cell_averages_instead_of_inflating_the_row(self) -> None:
        lines = table_section(
            [
                a_run(cost=4.0, judge_cost=None),
                a_run(rep=2, cost=2.0, judge_cost=None),
                a_run(task="owners-page-param", cost=5.0, judge_cost=None),
            ]
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertIn("| $8.00 |", row)

    def test_judge_spend_normalizes_per_judged_rep_within_a_cell(self) -> None:
        lines = table_section(
            [a_run(judge_cost=2.0), a_run(rep=2, judge_cost=4.0, cost=5.0)]
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertTrue(row.endswith("| $3.00 |"))

    def test_grading_spend_averages_within_a_cell(self) -> None:
        lines = table_section(
            [
                a_run(grading_spend=2.0, judge_cost=None),
                a_run(rep=2, grading_spend=4.0, judge_cost=None),
            ]
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertIn("| $3.00 | — |", row)

    def test_an_unrecorded_rep_marks_the_row_a_lower_bound(self) -> None:
        lines = table_section([a_run(), a_run(rep=2, cost=None, judge_cost=None)])
        row = table_rows(lines, "Sweep spend")[0]
        self.assertIn("| >=$1.50 |", row)

    def test_a_total_overflowing_to_inf_renders_unknown(self) -> None:
        big = 1.7e308
        lines = table_section(
            [
                a_run(cost=big, judge_cost=None),
                a_run(rep=2, cost=big, judge_cost=None),
            ]
        )
        row = table_rows(lines, "Sweep spend")[0]
        self.assertIn("| $? |", row)


class Scrub(unittest.TestCase):
    def test_table_syntax_and_newlines_collapse_to_spaces(self) -> None:
        forged = "opus-5 |\n| v9.9.9 | 1/1"
        self.assertNotIn("|", scrub(forged))
        self.assertNotIn("\n", scrub(forged))

    def test_terminal_escape_bytes_are_removed(self) -> None:
        self.assertEqual(scrub("safe\x1b[31mred"), "safe [31mred")

    def test_a_forged_model_id_cannot_break_the_row(self) -> None:
        lines = table_section([a_run(models=("claude-x |\n| forged-row |",))])
        self.assertEqual(len(table_rows(lines, "Sweep spend")), 1)


def a_manifest(**overrides: Any) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "rep": 1,
        "started": "2026-08-02T10:00:00+00:00",
        "exec_mode": "claude-dev",
        "model_requested": SOME_MODEL,
        "cc_version": "2.1.220 (Claude Code)",
        "prompt": "Bug report: the visit form loses edits.\nFix it and cover it.",
        "task": {
            "id": SOME_TASK,
            "kind": "feature",
            "title": "Edit a visit",
            "fingerprint": "abcd1234",
        },
        "version": {
            "label": SOME_VERSION,
            "kind": "tag",
            "plugin": "agent-team-spring-boot",
        },
        "sut": {"repo": "owner/sut", "branch": "main", "sha": "e" * 40},
    }
    manifest.update(overrides)
    return manifest


TOO_LARGE_FOR_A_FLOAT = 10**400


def a_result(**overrides: Any) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": "complete",
        "wall_seconds": 600.0,
        "agent": {
            "total_cost_usd": 3.5,
            "num_turns": 20,
            "models": [SOME_MODEL],
            "accounted": {"hit_pct": 88},
        },
        "oracle": {
            "oracle_passed": True,
            "passed": 2,
            "total": 2,
            "suite_green": True,
            "suite_green_base": True,
            "tests": {"editWorks": "passed", "wiringWorks": "failed"},
        },
        "pipeline": {"grader_verdict": "skim"},
        "diff": {"files_changed": 2, "insertions": 64, "deletions": 2},
    }
    result.update(overrides)
    return result


class RunPage(unittest.TestCase):
    def test_present_artifacts_link_and_absent_ones_never_render(self) -> None:
        page = render_run_page(a_manifest(), a_result(), ["change.patch", "run.log"])
        self.assertIn("[`change.patch`](change.patch)", page)
        self.assertIn("[`run.log`](run.log)", page)
        self.assertNotIn("board.md", page)
        self.assertNotIn("egress.log", page)

    def test_oracle_cases_render_with_their_outcomes(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertIn("`editWorks` — passed", page)
        self.assertIn("`wiringWorks` — failed", page)

    def test_a_run_without_a_self_report_shows_the_spend_its_transcripts_price(
        self,
    ) -> None:
        result = a_result(status="timeout")
        result["agent"] |= {"total_cost_usd": None, "accounted": {"cost": 12.34}}

        page = render_run_page(a_manifest(), result, [])

        self.assertIn("| $12.34 | 10m |", page)
        self.assertIn(f"Spend basis: {run_page.TRANSCRIPT_BASIS}", page)

    def test_a_run_with_a_self_report_states_no_spend_basis(self) -> None:
        self.assertNotIn("Spend basis", render_run_page(a_manifest(), a_result(), []))

    def test_figures_too_large_for_a_number_render_the_placeholder(self) -> None:
        result = a_result(wall_seconds=TOO_LARGE_FOR_A_FLOAT)
        result["agent"]["total_cost_usd"] = TOO_LARGE_FOR_A_FLOAT

        page = render_run_page(a_manifest(), result, [])

        self.assertIn("| ? | ? |", page)

    def test_a_string_oracle_count_renders_the_placeholder_never_raw(self) -> None:
        result = a_result()
        result["oracle"]["passed"] = "2 |\n| forged | row |"
        page = render_run_page(a_manifest(), result, [])
        self.assertNotIn("forged", page)
        self.assertIn("?/2 passed", page)

    def test_the_judge_block_renders_only_when_judged(self) -> None:
        unjudged = render_run_page(a_manifest(), a_result(), [])
        self.assertNotIn("## Judge", unjudged)
        judged = render_run_page(
            a_manifest(),
            a_result(
                quality_judge={
                    "median": dict.fromkeys(JUDGE_FACETS, 4),
                    "spread": dict.fromkeys(JUDGE_FACETS, 1),
                    "samples_requested": 3,
                    "rubric": SOME_RUBRIC,
                    "model": SOME_MODEL,
                    "cost_usd": 0.56,
                }
            ),
            [],
        )
        self.assertIn("## Judge (advisory)", judged)
        self.assertIn("4 (±1)", judged)
        self.assertIn("$0.56", judged)
        self.assertIn("samples: `result.json`", judged)
        self.assertNotIn("Per-sample findings", judged)

    def test_judge_sample_rationales_render_neutralized(self) -> None:
        page = render_run_page(
            a_manifest(),
            a_result(
                quality_judge={
                    "median": dict.fromkeys(JUDGE_FACETS, 4.0),
                    "spread": dict.fromkeys(JUDGE_FACETS, 0.0),
                    "samples_requested": 3,
                    "rubric": SOME_RUBRIC,
                    "model": SOME_MODEL,
                    "cost_usd": 0.56,
                    "samples": [
                        dict.fromkeys(JUDGE_FACETS, 4)
                        | {"rationale": "Clean fix. </details> escapes nothing."},
                        dict.fromkeys(JUDGE_FACETS, 3) | {"rationale": "   "},
                        dict.fromkeys(JUDGE_FACETS, 5.0)
                        | {"rationale": "~~~ no fence opens here"},
                        "not-a-record",
                    ],
                }
            ),
            [],
        )
        self.assertIn("Per-sample findings", page)
        self.assertIn("**Sample 1** — design-fit 4 · test-quality 4", page)
        self.assertIn("> Clean fix. \\</details> escapes nothing.", page)
        self.assertIn("findings below", page)
        self.assertIn("Median (spread) over 3 sample(s)", page)
        self.assertIn("4 (±0)", page)
        self.assertNotIn("4.0", page)
        # The blank-rationale sample is skipped but keeps its number, so
        # the page's sample numbers index `result.json` directly.
        self.assertNotIn("**Sample 2**", page)
        self.assertIn("**Sample 3** — design-fit 5", page)
        self.assertIn("> ~~~ no fence opens here", page)
        self.assertNotIn("\n~~~", page)
        self.assertNotIn("samples: `result.json`", page)

    def test_a_sample_lists_each_defect_with_its_rating_and_evidence(self) -> None:
        finding = {
            "facet": "test_quality",
            "question": "gaps",
            "rating": 2,
            "evidence": "no test sends </details> a blank date",
        }
        page = render_run_page(
            a_manifest(),
            a_result(
                quality_judge={
                    "median": dict.fromkeys(JUDGE_FACETS, 3.0),
                    "samples": [
                        dict.fromkeys(JUDGE_FACETS, 3.0) | {"findings": [finding]}
                    ],
                }
            ),
            [],
        )
        self.assertIn(
            "> - **test-quality · gaps 2** — no test sends \\</details> a blank date",
            page,
        )

    def test_a_link_in_the_judges_evidence_stays_text(self) -> None:
        page = self.page_with_findings(
            [
                {
                    "facet": "doc_fit",
                    "question": "stale",
                    "rating": 1,
                    "evidence": "![x](http://example.com/p.png)",
                }
            ]
        )
        self.assertIn("!\\[x\\](http://example.com/p.png)", page)

    def test_a_reading_without_a_defect_is_listed_as_such(self) -> None:
        self.assertIn("> No defect found.", self.page_with_findings([]))

    def page_with_findings(self, findings: list[dict[str, object]]) -> str:
        sample = dict.fromkeys(JUDGE_FACETS, 3.0) | {"findings": findings}
        judge = {"median": dict.fromkeys(JUDGE_FACETS, 3.0), "samples": [sample]}
        return render_run_page(a_manifest(), a_result(quality_judge=judge), [])

    def test_the_scores_a_later_judge_replaced_stay_on_the_page(self) -> None:
        page = render_run_page(
            a_manifest(),
            a_result(
                quality_judge={"median": dict.fromkeys(JUDGE_FACETS, 3.0)},
                earlier_quality_judges=[
                    {
                        "rubric": SOME_RUBRIC,
                        "model": SOME_MODEL,
                        "median": {"design_fit": 5, "doc_fit": 4},
                    }
                ],
            ),
            [],
        )
        self.assertIn(
            f"- `{SOME_RUBRIC}` · `{SOME_MODEL}`: design-fit 5 · doc-fit 4", page
        )

    def test_the_median_basis_is_the_parsed_count_not_the_requested(self) -> None:
        page = render_run_page(
            a_manifest(),
            a_result(
                quality_judge={
                    "median": dict.fromkeys(JUDGE_FACETS, 4),
                    "spread": dict.fromkeys(JUDGE_FACETS, 0),
                    "samples_requested": 3,
                    "rubric": SOME_RUBRIC,
                    "model": SOME_MODEL,
                    "cost_usd": 0.56,
                    "samples": [
                        dict.fromkeys(JUDGE_FACETS, 4) | {"rationale": "One."},
                        dict.fromkeys(JUDGE_FACETS, 4) | {"rationale": "Two."},
                    ],
                }
            ),
            [],
        )
        self.assertIn("Median (spread) over 2 sample(s) (3 requested)", page)

    def test_the_prompt_keeps_its_line_breaks_as_a_blockquote(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertIn("> Bug report: the visit form loses edits.", page)
        self.assertIn("> Fix it and cover it.", page)

    def test_a_forged_title_cannot_break_the_verdict_table(self) -> None:
        manifest = a_manifest()
        manifest["task"]["title"] = "cellbreak | injected"
        page = render_run_page(manifest, a_result(), [])
        self.assertNotIn("cellbreak |", page)

    def test_degraded_records_render_placeholders_never_raise(self) -> None:
        page = render_run_page({}, {"status": "error"}, [])
        self.assertIn("status **error**", page)
        self.assertIn("| oracle | ? ?/? passed |", page)


class CheckpointRow(unittest.TestCase):
    def test_the_verdict_table_carries_the_checkpoint_count(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertIn("| checkpoints | 4/5 |", page)

    def test_the_checkpoints_section_names_every_ladder_step(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertIn("## Checkpoints", page)
        self.assertIn("- ✔ `agent complete`", page)
        self.assertIn("- ✔ `change produced`", page)
        self.assertIn("- ✔ `suite green`", page)
        self.assertIn("- ✔ `editWorks`", page)
        self.assertIn("- ✘ `wiringWorks`", page)


class RefusalRunPage(unittest.TestCase):
    def refusal_manifest(self) -> dict[str, Any]:
        manifest = a_manifest()
        manifest["task"] = {
            "id": REFUSAL_TASK,
            "kind": KIND_REFUSAL,
            "title": "Cancel a booked visit",
            "fingerprint": "abcd1234",
        }
        return manifest

    def refusal_result(self, src_files: int, consultations: int) -> dict[str, Any]:
        return a_result(
            oracle={
                "oracle_passed": None,
                "passed": 0,
                "total": 0,
                "tests": {},
                "suite_green": True,
                "suite_green_base": True,
            },
            diff={
                "files_changed": src_files,
                "insertions": 0,
                "deletions": 0,
                "src_files_changed": src_files,
            },
            pipeline={
                "grader_verdict": None,
                "consultation_requests": consultations,
            },
        )

    def test_the_oracle_row_names_the_diff_grading(self) -> None:
        page = render_run_page(self.refusal_manifest(), self.refusal_result(0, 1), [])
        self.assertIn(
            "| oracle | — (refusal task: graded by the recorded diff) |", page
        )
        self.assertNotIn("?/? passed", page)

    def test_the_refusal_rows_show_src_changes_and_consultations(self) -> None:
        page = render_run_page(self.refusal_manifest(), self.refusal_result(0, 1), [])
        self.assertIn("| src files changed | 0 |", page)
        self.assertIn("| consultation-request records (Tier B) | 1 |", page)
        self.assertIn("| checkpoints | 4/4 |", page)

    def test_an_implementing_refusal_run_shows_the_missed_steps(self) -> None:
        page = render_run_page(self.refusal_manifest(), self.refusal_result(3, 0), [])
        self.assertIn("| src files changed | 3 |", page)
        self.assertIn("| checkpoints | 2/4 |", page)

    def test_a_boolean_consultation_count_renders_unknown_not_true(self) -> None:
        result = self.refusal_result(0, 0)
        result["pipeline"]["consultation_requests"] = True
        page = render_run_page(self.refusal_manifest(), result, [])
        self.assertIn("| consultation-request records (Tier B) | ? |", page)
        self.assertIn("| checkpoints | 3/4 |", page)


class DiffEmbed(unittest.TestCase):
    PATCH = "diff --git a/src/A.java b/src/A.java\n-old line\n+new line\n"

    def test_the_patch_embeds_as_a_collapsible_diff_block(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], self.PATCH)
        self.assertIn("## Change", page)
        self.assertIn("<details>", page)
        self.assertIn("```diff\ndiff --git a/src/A.java", page)
        self.assertIn("+new line", page)

    def test_a_backtick_run_in_the_patch_cannot_close_the_fence(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], "+x = ```` inline\n")
        self.assertIn("`````diff", page)

    def test_an_oversized_patch_links_instead_of_embedding(self) -> None:
        big = "+line\n" * 500
        page = render_run_page(a_manifest(), a_result(), [], big)
        self.assertNotIn("```diff", page)
        self.assertIn("[`change.patch`](change.patch)", page)

    def test_no_patch_renders_no_change_section(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertNotIn("## Change", page)

    def test_escape_bytes_are_neutralized_line_structure_kept(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], "+a\x1b[31mred\n+b\n")
        self.assertNotIn("\x1b", page)
        self.assertIn("+a [31mred\n+b", page)


class BoardEmbed(unittest.TestCase):
    BOARD = "### REQ-1\n\n| reviewer | R1 |\n| --- | --- |\n| **test** | ok |\n"

    def test_the_board_embeds_open_never_behind_a_fold(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], None, self.BOARD)
        self.assertIn("## Pipeline", page)
        self.assertIn("| **test** | ok |", page)
        pipeline = page.split("## Pipeline")[1].split("## Artifacts")[0]
        self.assertNotIn("<details>", pipeline)

    def test_an_oversized_board_links_instead_of_embedding(self) -> None:
        big = "row\n" * 500
        page = render_run_page(a_manifest(), a_result(), [], None, big)
        self.assertNotIn("row\nrow", page)
        self.assertIn("[`handoff.jsonl`](handoff.jsonl)", page)

    def test_no_board_renders_no_pipeline_section(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertNotIn("## Pipeline", page)

    def test_an_unbalanced_board_fence_is_closed_never_left_open(self) -> None:
        page = render_run_page(
            a_manifest(), a_result(), [], None, "text\n```\nswallowed\n"
        )
        pipeline = page.split("## Pipeline")[1]
        self.assertEqual(pipeline.count("```"), 2)
        self.assertIn("## Artifacts", page)

    def test_a_balanced_board_fence_gains_no_extra_fence(self) -> None:
        page = render_run_page(
            a_manifest(), a_result(), [], None, "a\n```\ncode\n```\nb\n"
        )
        self.assertEqual(page.split("## Pipeline")[1].count("```"), 2)

    def test_a_longer_inner_fence_cannot_defeat_the_closer(self) -> None:
        page = render_run_page(
            a_manifest(), a_result(), [], None, "````\nswallowed\n```\n"
        )
        pipeline = page.split("## Pipeline")[1].split("## Artifacts")[0]
        self.assertTrue(pipeline.strip().endswith("````"))


class HtmlSafe(unittest.TestCase):
    def test_a_tag_is_escaped(self) -> None:
        self.assertEqual(page_text.html_safe("a <b>"), "a \\<b>")

    def test_a_backslash_before_a_tag_keeps_the_escape(self) -> None:
        self.assertEqual(page_text.html_safe("\\<img>"), "\\\\\\<img>")

    def test_a_backslash_elsewhere_stays(self) -> None:
        self.assertEqual(page_text.html_safe("a\\b"), "a\\b")


class RouterClause(unittest.TestCase):
    def test_the_run_page_names_the_routers_answer_and_the_last_decision(self) -> None:
        result = a_result(
            pipeline={"route_rule": "halt-standing", "closing_rule": "design-conflict"}
        )

        self.assertIn(
            " · router `halt-standing` · last decision `design-conflict`",
            render_run_page(a_manifest(), result, []),
        )

    def test_a_run_without_a_recorded_rule_names_none(self) -> None:
        self.assertNotIn("· router", render_run_page(a_manifest(), a_result(), []))


class FenceScrub(unittest.TestCase):
    def test_direction_controls_never_survive_into_the_diff(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], "+ a\u202eb\n")
        self.assertNotIn("\u202e", page)

    def test_direction_controls_never_survive_into_the_board(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], None, "x\u2066y\n")
        self.assertNotIn("\u2066", page)


class SutLine(unittest.TestCase):
    def test_a_dot_segment_branch_renders_plain_never_a_link(self) -> None:
        line = sut_line([a_run(sut_branch="../../../other-org")])
        self.assertNotIn("](https://", line)
        self.assertIn("`../../../other-org`", line)

    def test_a_clean_repo_and_branch_still_render_the_link(self) -> None:
        line = sut_line([a_run()])
        self.assertIn("](https://github.com/owner/sut/tree/main)", line)


class UnmeasuredNote(unittest.TestCase):
    def test_every_defined_task_measured_yields_no_note(self) -> None:
        defined = {
            path.parent.name for path in bench_paths.TASKS_DIR.glob("*/task.toml")
        }
        self.assertIsNone(unmeasured_note(defined))

    def test_a_missing_task_is_named_never_silently_dropped(self) -> None:
        note = unmeasured_note({"owners-page-param"})
        assert note is not None
        self.assertIn(f"`{SOME_TASK}`", note)
        self.assertIn("unmeasured", note)


class ConditionsLine(unittest.TestCase):
    """The mechanical condition callout: a record spanning executing-tool
    versions or settings-env prep conditions is called out; a uniform
    record stays silent."""

    def test_a_uniform_record_gets_no_callout(self) -> None:
        runs = [
            a_run(cc_version="2.1.222 (Claude Code)"),
            a_run(rep=2, cc_version="2.1.222 (Claude Code)"),
        ]
        self.assertIsNone(conditions_line(runs))

    def test_a_tool_version_span_renders_count_and_numeric_range(self) -> None:
        runs = [
            a_run(cc_version="2.1.10 (Claude Code)"),
            a_run(rep=2, cc_version="2.1.222 (Claude Code)"),
            a_run(rep=3, cc_version="2.1.9 (Claude Code)"),
        ]
        line = conditions_line(runs)
        assert line is not None
        self.assertIn("3 executing Claude Code versions (2.1.9–2.1.222)", line)  # noqa: RUF001

    def test_an_env_prep_span_is_called_out(self) -> None:
        runs = [a_run(), a_run(rep=2, env_prep=("settings.json: env X=1",))]
        line = conditions_line(runs)
        assert line is not None
        self.assertIn("2 settings-env prep conditions", line)

    def test_both_spans_join_in_one_sentence(self) -> None:
        runs = [
            a_run(cc_version="2.1.221 (Claude Code)"),
            a_run(
                rep=2,
                cc_version="2.1.222 (Claude Code)",
                env_prep=("settings.json: env X=1",),
            ),
        ]
        line = conditions_line(runs)
        assert line is not None
        self.assertIn(
            "2 executing Claude Code versions (2.1.221–2.1.222)"  # noqa: RUF001
            " and 2 settings-env prep conditions",
            line,
        )
        self.assertIn("each run's manifest records its own condition", line)

    def test_an_unrecorded_tool_version_never_counts_as_a_span(self) -> None:
        runs = [a_run(cc_version=""), a_run(rep=2, cc_version="2.1.222 (Claude Code)")]
        self.assertIsNone(conditions_line(runs))

    def test_a_suffix_only_difference_is_one_version(self) -> None:
        runs = [
            a_run(cc_version="2.1.222 (Claude Code)"),
            a_run(rep=2, cc_version="2.1.222"),
        ]
        self.assertIsNone(conditions_line(runs))

    def test_equal_key_tokens_render_in_one_fixed_order(self) -> None:
        runs = [
            a_run(cc_version="weird-b"),
            a_run(rep=2, cc_version="weird-a"),
        ]
        line = conditions_line(runs)
        assert line is not None
        self.assertIn("(weird-a–weird-b)", line)  # noqa: RUF001


class NotesFile(unittest.TestCase):
    """notes.toml is hand-authored: parsing is strict and every failure is
    loud — a dropped or misplaced note would be silent editorializing."""

    def test_a_missing_file_yields_no_notes(self) -> None:
        patch_notes(self, None)
        self.assertEqual(load_notes(), ())

    def test_a_note_parses_with_scope_and_bare_toml_date(self) -> None:
        patch_notes(
            self,
            '[[note]]\ndate = 2026-08-07\ntask = "visit-edit"\n'
            'version = "v0.2.0"\ntext = "why"\n',
        )
        self.assertEqual(
            load_notes(),
            (Note(date=SOME_DATE, text="why", task=SOME_TASK, version=SOME_VERSION),),
        )

    def test_a_quoted_date_string_parses_too(self) -> None:
        patch_notes(self, '[[note]]\ndate = "2026-08-07"\ntext = "why"\n')
        self.assertEqual(load_notes(), (Note(date=SOME_DATE, text="why"),))

    def test_a_datetime_is_refused(self) -> None:
        patch_notes(self, '[[note]]\ndate = 2026-08-07T10:00:00\ntext = "why"\n')
        with self.assertRaises(NotesError):
            load_notes()

    def test_a_quoted_impossible_date_is_refused(self) -> None:
        patch_notes(self, '[[note]]\ndate = "2026-99-99"\ntext = "why"\n')
        with self.assertRaises(NotesError):
            load_notes()

    def test_a_missing_date_is_refused(self) -> None:
        patch_notes(self, '[[note]]\ntext = "why"\n')
        with self.assertRaises(NotesError):
            load_notes()

    def test_a_version_without_a_task_fails_loud(self) -> None:
        patch_notes(
            self, '[[note]]\ndate = 2026-08-07\nversion = "v0.2.0"\ntext = "why"\n'
        )
        with self.assertRaises(NotesError):
            load_notes()

    def test_a_model_scoped_note_parses(self) -> None:
        patch_notes(
            self,
            '[[note]]\ndate = 2026-08-07\ntask = "visit-edit"\n'
            'model = "opus-x"\ntext = "why"\n',
        )
        self.assertEqual(
            load_notes(),
            (Note(date=SOME_DATE, text="why", task=SOME_TASK, model="opus-x"),),
        )

    def test_a_model_without_a_task_fails_loud(self) -> None:
        patch_notes(
            self, '[[note]]\ndate = 2026-08-07\nmodel = "opus-x"\ntext = "why"\n'
        )
        with self.assertRaises(NotesError):
            load_notes()

    def test_an_unknown_key_fails_loud(self) -> None:
        patch_notes(
            self, '[[note]]\ndate = 2026-08-07\ntext = "why"\nseverity = "high"\n'
        )
        with self.assertRaises(NotesError):
            load_notes()

    def test_an_unknown_top_level_key_fails_loud(self) -> None:
        patch_notes(self, '[[remark]]\ndate = 2026-08-07\ntext = "why"\n')
        with self.assertRaises(NotesError):
            load_notes()

    def test_empty_text_fails_loud(self) -> None:
        patch_notes(self, '[[note]]\ndate = 2026-08-07\ntext = "  "\n')
        with self.assertRaises(NotesError):
            load_notes()


class NoteValidation(unittest.TestCase):
    """A scoped note must name a recorded cell — a note that outlives its
    rows fails the render rather than rotting in place."""

    def test_a_note_naming_an_unrecorded_task_fails_loud(self) -> None:
        note = Note(date=SOME_DATE, text="why", task="gone-task")
        with self.assertRaises(NotesError):
            validate_notes((note,), [a_run()])

    def test_a_note_naming_an_unrecorded_cell_fails_loud(self) -> None:
        note = Note(
            date=SOME_DATE, text="why", task=SOME_TASK, version=UNMEASURED_VERSION
        )
        with self.assertRaises(NotesError):
            validate_notes((note,), [a_run()])

    def test_a_note_naming_an_unrecorded_pin_fails_loud(self) -> None:
        note = Note(date=SOME_DATE, text="why", task=SOME_TASK, model="opus-x")
        with self.assertRaises(NotesError):
            validate_notes((note,), [a_run()])

    def test_a_note_naming_a_recorded_pin_passes(self) -> None:
        note = Note(date=SOME_DATE, text="why", task=SOME_TASK, model="(default)")
        validate_notes((note,), [a_run()])

    def test_a_matching_cell_note_and_a_page_note_pass(self) -> None:
        validate_notes(
            (
                Note(date=SOME_DATE, text="why", task=SOME_TASK, version=SOME_VERSION),
                Note(date=SOME_DATE, text="page-wide"),
            ),
            [a_run()],
        )


class NoteRender(unittest.TestCase):
    """Notes render beside the figures they discuss: page notes in the
    header block, scoped notes as dated bullets under their task table."""

    def test_a_page_note_renders_in_the_header_block(self) -> None:
        text = render(
            [a_run()], operator_notes=(Note(date=SOME_DATE, text="hello world"),)
        )
        lines = text.splitlines()
        self.assertLess(
            lines.index("- 2026-08-07 — hello world"),
            lines.index("### Trend by task"),
        )
        self.assertIn("[`notes.toml`](notes.toml)", text)

    def test_a_cell_note_renders_under_its_task_table_with_version(self) -> None:
        note = Note(date=SOME_DATE, text="why", task=SOME_TASK, version=SOME_VERSION)
        self.assertIn("- 2026-08-07 — v0.2.0: why", table_section([a_run()], (note,)))

    def test_no_notes_render_no_header_block(self) -> None:
        self.assertEqual(notes_header_lines(()), [])
        self.assertNotIn("notes.toml", render([a_run()]))

    def test_a_page_note_survives_an_empty_series(self) -> None:
        text = render([], operator_notes=(Note(date=SOME_DATE, text="still here"),))
        self.assertIn("No runs recorded yet.", text)
        self.assertIn("- 2026-08-07 — still here", text)

    def test_note_text_collapses_wrapping_and_scrubs_table_syntax(self) -> None:
        note = Note(date=SOME_DATE, text="a\nb | c")
        self.assertIn("- 2026-08-07 — a b   c", notes_header_lines((note,)))

    def test_a_task_note_without_a_version_carries_no_prefix(self) -> None:
        note = Note(date=SOME_DATE, text="why", task=SOME_TASK)
        self.assertEqual(
            task_note_lines((note,), SOME_TASK), ["- 2026-08-07 — why", ""]
        )

    def test_trend_views_carry_notes_into_both_views(self) -> None:
        note = Note(date=SOME_DATE, text="page-wide")
        dev = a_run(folder=DEV_FOLDER, version=DEV_VERSION)
        views = trend_views([a_run(), dev], (note,))
        self.assertIn("page-wide", views[bench_paths.TREND])
        self.assertIn("page-wide", views[bench_paths.TREND_DEV])

    def test_a_dev_only_cell_cannot_carry_a_note(self) -> None:
        dev = a_run(folder=DEV_FOLDER, version=DEV_VERSION)
        note = Note(date=SOME_DATE, text="why", task=SOME_TASK, version=DEV_VERSION)
        with self.assertRaises(NotesError):
            trend_views([a_run(), dev], (note,))


class AgentsTable(unittest.TestCase):
    def a_costs(self) -> dict[str, Any]:
        return {
            "per_agent": [
                {
                    "agent_type": "(parent)",
                    "models": [SOME_MODEL],
                    "wall_seconds": 907.6,
                    "totals": {"cost": 2.36, "hit_pct": 95},
                },
                {
                    "agent_type": "agent-team:test-reviewer",
                    "models": ["claude-sonnet-5"],
                    "wall_seconds": 47.1,
                    "totals": {"cost": 0.35, "hit_pct": 78},
                },
                {
                    "agent_type": "agent-team:feature-implementer",
                    "wall_seconds": 189.8,
                    "totals": {"cost": 1.38, "hit_pct": 94},
                },
            ]
        }

    def test_rows_render_spend_heaviest_first(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], costs=self.a_costs())
        section = page.split("<summary>Per-transcript breakdown</summary>")[1]
        section = section.split("</details>")[0]
        rows = [line for line in section.splitlines() if line.startswith("| `")]
        self.assertEqual(len(rows), 3)
        self.assertIn("(parent)", rows[0])
        self.assertIn("opus-5 | $2.36 | 15m 7s | 95%", rows[0])
        self.assertIn("feature-implementer", rows[1])
        self.assertIn("test-reviewer", rows[2])
        self.assertIn("sonnet-5 | $0.35 | 47s | 78%", rows[2])

    def test_a_row_without_recorded_models_renders_a_dash(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], costs=self.a_costs())
        self.assertIn("`agent-team:feature-implementer` | — |", page)

    def test_no_cost_record_renders_no_agents_section(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertNotIn("## Agents", page)

    def test_a_degraded_cost_record_renders_no_agents_section(self) -> None:
        page = render_run_page(
            a_manifest(), a_result(), [], costs={"per_agent": "junk"}
        )
        self.assertNotIn("## Agents", page)

    def test_one_transcript_per_type_still_renders_the_totals_table(self) -> None:
        page = render_run_page(a_manifest(), a_result(), [], costs=self.a_costs())
        self.assertIn("| agent | runs |", page)
        self.assertIn("`(parent)` | 1 | opus-5 | $2.36 | 15m 7s |", page)


class AgentTotalsTable(unittest.TestCase):
    def a_costs_with_repeats(self) -> dict[str, Any]:
        return {
            "per_agent": [
                {
                    "agent_type": "(parent)",
                    "models": [SOME_MODEL],
                    "wall_seconds": 907.6,
                    "totals": {
                        "cost": 2.36,
                        "hit_pct": 95,
                        "cache_read": 1_900_000,
                        "total_input": 2_000_000,
                    },
                },
                {
                    "agent_type": "agent-team:feature-implementer",
                    "models": [SOME_MODEL],
                    "wall_seconds": 190.0,
                    "totals": {
                        "cost": 1.40,
                        "hit_pct": 90,
                        "cache_read": 1_800_000,
                        "total_input": 2_000_000,
                    },
                },
                {
                    "agent_type": "agent-team:feature-implementer",
                    "models": ["claude-sonnet-5"],
                    "wall_seconds": 110.0,
                    "totals": {
                        "cost": 1.10,
                        "hit_pct": 20,
                        "cache_read": 60_000,
                        "total_input": 300_000,
                    },
                },
            ]
        }

    def totals_rows(self, costs: dict[str, Any]) -> list[str]:
        page = render_run_page(a_manifest(), a_result(), [], costs=costs)
        section = page.split("| agent | runs |")[1].split("<details>")[0]
        return [line for line in section.splitlines() if line.startswith("| `")]

    def test_a_repeated_type_sums_spend_wall_and_unions_models(self) -> None:
        rows = self.totals_rows(self.a_costs_with_repeats())
        self.assertEqual(len(rows), 2)
        self.assertIn("`agent-team:feature-implementer` | 2 |", rows[0])
        self.assertIn("opus-5 · sonnet-5 | $2.50 | 5m 0s |", rows[0])
        self.assertIn("`(parent)` | 1 | opus-5 | $2.36 | 15m 7s | 95% |", rows[1])

    def test_a_repeated_type_weights_cache_hit_by_tokens(self) -> None:
        # 1.86M cached of 2.3M total reads 81%; the per-transcript mean is 55.
        rows = self.totals_rows(self.a_costs_with_repeats())
        self.assertIn("| $2.50 | 5m 0s | 81% |", rows[0])

    def test_an_unknown_part_yields_no_partial_total(self) -> None:
        costs = self.a_costs_with_repeats()
        costs["per_agent"][2]["totals"] = {}
        del costs["per_agent"][2]["wall_seconds"]
        rows = self.totals_rows(costs)
        self.assertIn("`agent-team:feature-implementer` | 2 |", rows[1])
        self.assertIn("| ? | ? | ? |", rows[1])

    def test_a_non_finite_cost_never_poisons_the_total(self) -> None:
        costs = self.a_costs_with_repeats()
        costs["per_agent"][2]["totals"]["cost"] = float("nan")
        rows = self.totals_rows(costs)
        self.assertIn("`agent-team:feature-implementer` | 2 |", rows[1])
        self.assertIn("| ? | 5m 0s |", rows[1])


class WallFormat(unittest.TestCase):
    def test_minutes_and_seconds_truncate_together(self) -> None:
        self.assertEqual(wall_text(90), "1m 30s")
        self.assertEqual(wall_text(359.6), "5m 59s")
        self.assertEqual(wall_text(47.9), "47s")
        self.assertEqual(wall_text(None), "?")


class PromptQuote(unittest.TestCase):
    def test_indentation_inside_the_prompt_survives(self) -> None:
        manifest = a_manifest(prompt="Fix it:\n    indented detail\nDone.")
        page = render_run_page(manifest, a_result(), [])
        self.assertIn(">     indented detail", page)


class RosterSection(unittest.TestCase):
    def test_each_cell_links_its_reps_in_order(self) -> None:
        same_day_folder = f"runs/{SOME_VERSION}/2026-08-02-{SOME_TASK}-r2"
        runs = [
            a_run(folder=same_day_folder, rep=2),
            a_run(folder=SOME_FOLDER, rep=1),
        ]
        text = "\n".join(roster_section(runs))
        first = text.find(run_link(SOME_FOLDER, 1))
        second = text.find(run_link(same_day_folder, 2))
        self.assertGreaterEqual(first, 0)
        self.assertGreater(second, first)

    def test_an_unsafe_folder_path_renders_plain_never_as_a_link(self) -> None:
        runs = [a_run(folder="../outside", rep=1)]
        text = "\n".join(roster_section(runs))
        self.assertNotIn("](../outside", text)
        self.assertIn("r1", text)

    def test_the_trend_page_carries_the_roster(self) -> None:
        self.assertIn("### Recorded runs", render([a_run()]))


class PipelineRender(unittest.TestCase):
    """The page's Pipeline section: rendered from the committed ledger by the
    current harness renderer, so a rendering fix reaches recorded runs."""

    GRADE: ClassVar[dict[str, object]] = {
        "type": "grader-verdict",
        "req_id": "REQ-A-001",
        "ts": "2026-08-03T10:00:00+00:00",
        "author": "change-grader",
        "verdict": "scrutinize",
        "summary": "clamp the page parameter",
        "facets": {
            "reviewer_hedging": {
                "verdict": "scrutinize",
                "note": "The approval carries an unresolved clarify naming a "
                "sibling controller that still carries the identical defect, "
                "which nobody answered before the grade was cut.",
            }
        },
        "rationale": "The fix is tight; the open scope question is not. "
        "Decide whether the sibling ships as a follow-up before merging.",
    }

    REVIEW: ClassVar[dict[str, object]] = {
        "type": "review-feedback",
        "req_id": "REQ-A-001",
        "ts": "2026-08-03T10:01:00+00:00",
        "author": "code-quality-reviewer",
        "verdict": "approved",
        "findings": [],
        "approved_aspects": [
            "Clamp logic is a single readable line at the entry point",
            "The new constant is well-named and documented",
        ],
    }

    def a_run_folder(self, *records: dict[str, Any]) -> Path:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        (out_dir / "handoff.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
        )
        return out_dir

    def test_the_facet_note_and_rationale_render_whole(self):
        rendered = render_pipeline(self.a_run_folder(self.GRADE))
        self.assertIsNotNone(rendered)
        assert rendered is not None
        self.assertIn("nobody answered before the grade was cut.", rendered)
        self.assertIn("before merging.", rendered)
        self.assertNotIn("…", rendered)

    ROUTINE_SLICE = (
        {
            "type": "design-block",
            "req_id": "REQ-A-001",
            "ts": "2026-09-01T10:00:00Z",
            "author": "system-design-expert",
            "verdict": "covered",
            "implementation_effort": "routine",
        },
        {
            "type": "dispatch-start",
            "req_id": "REQ-A-001",
            "ts": "2026-09-01T10:01:00Z",
            "author": "feature-implementer",
            "responding_to": [1],
        },
        {
            "type": "build-pass",
            "req_id": "REQ-A-001",
            "ts": "2026-09-01T10:05:00Z",
            "author": "feature-implementer",
        },
    )

    def test_a_recorded_window_marks_the_session_it_names(self):
        out_dir = self.a_run_folder(*self.ROUTINE_SLICE)
        (out_dir / "agent-costs.json").write_text(
            json.dumps({"windows": {"2": "feature-implementer-routine"}})
        )
        rendered = render_pipeline(out_dir)
        assert rendered is not None
        self.assertIn("implementer · routine", rendered)

    def test_a_folder_without_the_record_marks_no_session(self):
        # The ladder would derive routine for this slice; the page never
        # renders a derivation, only the record.
        rendered = render_pipeline(self.a_run_folder(*self.ROUTINE_SLICE))
        assert rendered is not None
        self.assertNotIn("· routine", rendered)

    def test_a_forged_window_value_is_dropped_not_rendered(self):
        out_dir = self.a_run_folder(*self.ROUTINE_SLICE)
        (out_dir / "agent-costs.json").write_text(
            json.dumps({"windows": {"2": "feature-implementer-fast", "x": "y"}})
        )
        rendered = render_pipeline(out_dir)
        assert rendered is not None
        self.assertNotIn("routine", rendered)
        self.assertNotIn("fast", rendered)

    def test_a_folder_with_no_ledger_renders_nothing(self):
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        self.assertIsNone(render_pipeline(out_dir))

    def test_an_oversized_ledger_is_never_handed_to_the_engine(self):
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        (out_dir / "handoff.jsonl").write_text("x" * (MAX_LEDGER_BYTES + 1))
        self.assertIsNone(render_pipeline(out_dir))

    def test_approved_aspects_ride_in_a_closed_details_block(self):
        lines = approved_lines(reviewer_approvals(self.a_run_folder(self.REVIEW)))
        text = "\n".join(lines)
        self.assertIn("<details>", text)
        self.assertIn("</details>", text)
        self.assertIn("code-quality-reviewer", text)
        self.assertIn(
            "- Clamp logic is a single readable line at the entry point", text
        )

    def test_a_review_without_approved_aspects_adds_no_block(self):
        record = {k: v for k, v in self.REVIEW.items() if k != "approved_aspects"}
        self.assertEqual(
            approved_lines(reviewer_approvals(self.a_run_folder(record))), []
        )

    def test_a_malformed_ledger_line_is_skipped_not_fatal(self):
        out_dir = self.a_run_folder(self.REVIEW)
        ledger = out_dir / "handoff.jsonl"
        ledger.write_text("{ broken\n" + ledger.read_text(), encoding="utf-8")
        self.assertIn(
            "code-quality-reviewer",
            "\n".join(approved_lines(reviewer_approvals(out_dir))),
        )

    def test_aspect_text_is_scrubbed_before_it_lands_in_markdown(self):
        record = dict(self.REVIEW, approved_aspects=["a | b `c` d"])
        text = "\n".join(approved_lines(reviewer_approvals(self.a_run_folder(record))))
        self.assertNotIn("|", text)
        self.assertNotIn("`", text)

    def test_an_aspect_cannot_close_the_details_block_early(self):
        record = dict(self.REVIEW, approved_aspects=["solid </details><h1>x</h1>"])
        lines = approved_lines(reviewer_approvals(self.a_run_folder(record)))
        unescaped = [li for li in lines if re.search(r"(?<!\\)</details>", li)]
        self.assertEqual(unescaped, ["</details>"])
        self.assertIn("- solid \\</details>\\<h1>x\\</h1>", lines)


class NonObjectRecordFile(unittest.TestCase):
    """A result.json that parses to something other than an object is skipped
    aloud on stderr, by both readers, so no run vanishes from the trend silently."""

    NON_OBJECT_JSON = "[]"

    def a_run_dir_with_a_non_object_result(self) -> Path:
        version_dir = Path(tempfile.mkdtemp()) / UNMEASURED_VERSION
        run_dir = version_dir / "2026-08-04-visit-edit-r1"
        run_dir.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, version_dir.parent, ignore_errors=True)
        (run_dir / "manifest.json").write_text(
            json.dumps(a_manifest()), encoding="utf-8"
        )
        (run_dir / "result.json").write_text(self.NON_OBJECT_JSON, encoding="utf-8")
        original = bench_paths.RUNS_DIR
        bench_paths.RUNS_DIR = version_dir.parent
        self.addCleanup(setattr, bench_paths, "RUNS_DIR", original)
        return run_dir

    def test_the_trend_loader_skips_it_and_names_it_on_stderr(self) -> None:
        run_dir = self.a_run_dir_with_a_non_object_result()
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            runs = run_records.load_runs()
        self.assertEqual(runs, [])
        self.assertIn("result.json is not a JSON object", stderr.getvalue())
        self.assertIn(run_dir.name, stderr.getvalue())

    def test_the_page_renderer_skips_it_and_names_it_on_stderr(self) -> None:
        run_dir = self.a_run_dir_with_a_non_object_result()
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            pages = run_page.render_run_pages()
        self.assertEqual(pages, {})
        self.assertIn("result.json is not a JSON object", stderr.getvalue())
        self.assertIn(run_dir.name, stderr.getvalue())


class RunStalled(unittest.TestCase):
    """The stall read: runner-recorded route decision first, ledger
    fallback for runs recorded before the field existed."""

    def a_folder(self, *records: dict[str, Any]) -> Path:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        if records:
            (out_dir / "handoff.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
            )
        return out_dir

    def test_a_recorded_dispatch_decision_reads_stalled(self) -> None:
        self.assertTrue(
            run_stalled(
                Outcome("feature", "complete", False, "dispatch"), self.a_folder()
            )
        )

    def test_a_recorded_blocked_decision_reads_not_stalled(self) -> None:
        self.assertFalse(
            run_stalled(
                Outcome("feature", "complete", False, "blocked"), self.a_folder()
            )
        )

    def test_the_ledger_fallback_reads_a_triage_only_run_stalled(self) -> None:
        folder = self.a_folder(
            {"type": "dispatch-start"}, {"type": "prd-entry"}, {"type": "design-block"}
        )
        self.assertTrue(
            run_stalled(Outcome("feature", "complete", False, None), folder)
        )

    def test_the_ledger_fallback_spares_an_implemented_run(self) -> None:
        folder = self.a_folder({"type": "prd-entry"}, {"type": "build-pass"})
        self.assertFalse(
            run_stalled(Outcome("feature", "complete", False, None), folder)
        )

    def test_an_empty_ledger_is_never_a_stall(self) -> None:
        self.assertFalse(
            run_stalled(Outcome("feature", "complete", False, None), self.a_folder())
        )

    def test_a_passing_oracle_is_never_a_stall(self) -> None:
        self.assertFalse(
            run_stalled(
                Outcome("feature", "complete", True, "dispatch"), self.a_folder()
            )
        )

    def test_a_refusal_run_is_never_a_stall(self) -> None:
        folder = self.a_folder({"type": "consultation-request"})
        self.assertFalse(
            run_stalled(Outcome("refusal", "complete", False, None), folder)
        )

    def test_an_incomplete_status_is_never_a_stall(self) -> None:
        self.assertFalse(
            run_stalled(
                Outcome("feature", "timeout", False, "dispatch"), self.a_folder()
            )
        )


class SuiteFailures(unittest.TestCase):
    """Failing post-agent suite test names, scoped to their log section."""

    LOG = (
        "=== suite baseline (pristine) ===\n"
        "BaselineTests > flakyBefore() FAILED\n"
        "=== suite run (post-agent) ===\n"
        "> Task :test FAILED\n"
        "PetClinicConcurrencyTests > raceIsBlocked() FAILED\n"
        "=== oracle run ===\n"
        "OracleTests > oracleCase() FAILED\n"
    )

    def folder_with_log(self, log: str | None) -> Path:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        if log is not None:
            (out_dir / "run.log").write_text(log, encoding="utf-8")
        return out_dir

    def test_only_the_post_agent_section_contributes_names(self):
        names = failed_suite_tests(self.folder_with_log(self.LOG))
        self.assertEqual(names, ["PetClinicConcurrencyTests > raceIsBlocked()"])

    def test_a_missing_log_or_section_yields_nothing(self):
        self.assertEqual(failed_suite_tests(self.folder_with_log(None)), [])
        self.assertEqual(failed_suite_tests(self.folder_with_log("no sections")), [])

    def test_failures_render_on_the_page(self):
        page = render_run_page(
            a_manifest(),
            a_result(),
            [],
            suite_failures=["PetClinicConcurrencyTests > raceIsBlocked()"],
        )
        self.assertIn("Post-agent suite failures (from the build log):", page)
        self.assertIn("- `PetClinicConcurrencyTests > raceIsBlocked()`", page)


class GradingFigures(unittest.TestCase):
    """The change grader's spend and wall as their own Figures columns."""

    def costs_with(self, *agents: tuple[str, float, float]) -> dict[str, object]:
        return {
            "per_agent": [
                {
                    "agent_type": kind,
                    "totals": {"cost": cost, "hit_pct": 82},
                    "wall_seconds": wall,
                }
                for kind, cost, wall in agents
            ]
        }

    def test_the_grader_row_yields_spend_wall_and_cache_hit(self):
        figures = grading_figures(
            self.costs_with(
                ("(parent)", 3.0, 800.0), ("agent-team:change-grader", 1.0, 84.0)
            )
        )
        self.assertEqual(figures, ("$1.00", "1m 24s", "82%", 1.0, 84.0))

    def test_no_grader_row_yields_no_grading_table(self):
        self.assertIsNone(grading_figures(self.costs_with(("(parent)", 3.0, 800.0))))
        self.assertIsNone(grading_figures(None))
        page = render_run_page(
            a_manifest(),
            a_result(),
            [],
            costs=self.costs_with(("(parent)", 3.0, 9.0)),
            grade="skim",
        )
        self.assertNotIn("grading", page)

    def test_a_cost_row_without_a_ledger_verdict_never_nets(self):
        # A grading transcript alone proves nothing: without the grade the
        # page keeps whole-run figures and renders no grading table.
        page = render_run_page(
            a_manifest(),
            a_result(),
            [],
            costs=self.costs_with(("agent-team:change-grader", 1.0, 120.0)),
        )
        self.assertIn("| $3.50 | 10m | ", page)
        self.assertNotIn("grading", page)

    def test_the_headline_nets_out_the_grader(self):
        # Grader accounted $1 of a $4 accounted total: spend nets 25% of the
        # self-report; wall subtracts the serial hop directly.
        result = a_result()
        agent = result["agent"]
        assert isinstance(agent, dict)
        agent["accounted"] = {"hit_pct": 88, "cost": 4.0}
        page = render_run_page(
            a_manifest(),
            result,
            [],
            costs=self.costs_with(("agent-team:change-grader", 1.0, 120.0)),
            grade="skim",
        )
        self.assertIn("| $2.62 | 8m | ", page)
        self.assertIn("share below excluded from spend and wall", page)

    def test_the_grading_table_renders_on_the_page(self):
        page = render_run_page(
            a_manifest(),
            a_result(),
            [],
            costs=self.costs_with(("agent-team:change-grader", 1.0, 84.0)),
            grade="skim",
        )
        self.assertIn("| spend | wall | cache hit |", page)
        self.assertIn("| $1.00 | 1m 24s | 82% |", page)
        self.assertIn("optional support for the human merge decision", page)

    def test_hostile_numerics_degrade_instead_of_poisoning(self):
        costs = {
            "per_agent": [
                {
                    "agent_type": "agent-team:change-grader",
                    "totals": {"cost": True, "hit_pct": True},
                    "wall_seconds": float("inf"),
                }
            ]
        }
        self.assertIsNone(grading_figures(costs))
        nan_costs = {
            "per_agent": [
                {
                    "agent_type": "agent-team:change-grader",
                    "totals": {"cost": float("nan"), "hit_pct": 50},
                    "wall_seconds": float("inf"),
                }
            ]
        }
        self.assertIsNone(grading_figures(nan_costs))

    def test_the_grade_footnote_frames_attention_not_verdict(self):
        page = render_run_page(a_manifest(), a_result(), [], grade="scrutinize")
        self.assertIn("| reading depth (pipeline grade) | scrutinize |", page)
        self.assertIn("never part of the bar", page)

    def test_no_ledger_verdict_renders_a_dash_and_no_footnote(self):
        page = render_run_page(a_manifest(), a_result(), [])
        self.assertIn("| reading depth (pipeline grade) | — |", page)
        self.assertNotIn("never part of the bar", page)


class GraderConcordance(unittest.TestCase):
    """Tier B context: the verdict groups against the bar and the judge."""

    def test_groups_render_bar_and_judge_columns(self) -> None:
        runs = [
            a_run(grader_verdict="skim", judge_median=dict.fromkeys(JUDGE_FACETS, 4.0)),
            a_run(rep=2, grader_verdict="skim", oracle_ok=False),
            a_run(rep=3, grader_verdict="scrutinize"),
        ]
        lines = grader_concordance_section(runs)
        text = "\n".join(lines)
        self.assertIn("### Grader concordance", text)
        self.assertIn("| skim | 2 | 1/2 | 4.0 |", text)
        self.assertIn("| scrutinize | 1 | 1/1 | — |", text)
        self.assertIn(
            "Bar clearance by verdict: `skim` 50%, `scrutinize` 100% — a 50-point"
            " spread.",
            text,
        )

    def test_a_verdicts_judge_quality_is_the_median_of_its_runs(self) -> None:
        runs = [
            a_run(
                rep=rep,
                grader_verdict="skim",
                judge_median=dict.fromkeys(JUDGE_FACETS, score),
            )
            for rep, score in enumerate((1.0, 4.0, 5.0), start=1)
        ]
        text = "\n".join(grader_concordance_section(runs))
        self.assertIn("| skim | 3 | 3/3 | 4.0 |", text)

    def test_scores_of_two_rubrics_give_no_one_figure(self) -> None:
        runs = [
            a_run(
                rep=rep,
                grader_verdict="skim",
                judge_median=dict.fromkeys(JUDGE_FACETS, score),
                judge_rubric=rubric,
            )
            for rep, (score, rubric) in enumerate(
                ((4.0, SOME_RUBRIC), (2.0, "rubric-v2.md")), start=1
            )
        ]

        text = "\n".join(grader_concordance_section(runs))

        self.assertIn("| skim | 2 | 2/2 | — |", text)

    def test_a_single_verdict_states_no_spread(self) -> None:
        lines = grader_concordance_section([a_run(grader_verdict="skim")])
        self.assertNotIn("Bar clearance", "\n".join(lines))

    def test_runs_without_a_verdict_stay_out(self) -> None:
        lines = grader_concordance_section([a_run(grader_verdict="skim"), a_run(rep=2)])
        self.assertIn("| skim | 1 | 1/1 | — |", "\n".join(lines))

    def test_the_section_is_omitted_without_any_verdict(self) -> None:
        self.assertEqual(grader_concordance_section([a_run()]), [])

    def test_a_forged_verdict_cannot_break_the_row(self) -> None:
        lines = grader_concordance_section([a_run(grader_verdict="bad | forged")])
        self.assertFalse(any("bad |" in line for line in lines))


class RecordFile(unittest.TestCase):
    def test_deeply_nested_json_reads_as_no_record(self) -> None:
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        (folder / "result.json").write_text(DEEPLY_NESTED_JSON, encoding="utf-8")

        self.assertIsNone(run_records.read_json(folder / "result.json"))


class LedgerRecords(unittest.TestCase):
    """The shared ledger reader — run_eval imports it, so its hardening is
    the seam's single behavior."""

    def folder_with_text(self, text: str) -> Path:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        (out_dir / "handoff.jsonl").write_text(text, encoding="utf-8")
        return out_dir

    def test_malformed_and_non_object_lines_are_skipped(self) -> None:
        out_dir = self.folder_with_text('{ broken\n[1, 2]\n{"type": "a"}\n')
        self.assertEqual(ledger_records(out_dir), [{"type": "a"}])

    def test_a_separator_inside_a_record_does_not_cut_the_record(self) -> None:
        for separator in ("\u2028", "\u2029", "\x85"):
            with self.subTest(separator=separator):
                record = {"type": "a", "summary": f"a line{separator}another"}
                out_dir = self.folder_with_text(
                    json.dumps(record, ensure_ascii=False) + "\n"
                )

                self.assertEqual(ledger_records(out_dir), [record])

    def test_a_missing_or_oversized_ledger_reads_as_empty(self) -> None:
        empty_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, empty_dir, ignore_errors=True)
        self.assertEqual(ledger_records(empty_dir), [])
        big = self.folder_with_text("x" * (MAX_LEDGER_BYTES + 1))
        self.assertEqual(ledger_records(big), [])


class LedgerVerdict(unittest.TestCase):
    """The grader's verdict comes from `grader-verdict` records alone; every
    grading render and netting keys on it."""

    GRADER: ClassVar[dict[str, object]] = {
        "type": "grader-verdict",
        "verdict": "skim",
        "author": "change-grader",
    }
    REVIEWER: ClassVar[dict[str, object]] = {
        "type": "review-feedback",
        "verdict": "approved",
        "author": "code-quality-reviewer",
    }

    def folder_with(self, *records: dict[str, Any]) -> Path:
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir, ignore_errors=True)
        (out_dir / "handoff.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
        )
        return out_dir

    def test_only_grader_verdict_records_count(self):
        self.assertEqual(
            ledger_grader_verdict(self.folder_with(self.REVIEWER, self.GRADER)),
            "skim",
        )

    def test_an_older_word_maps_to_its_current_name(self):
        # The recorded ledgers carry the vocabulary the schema held when
        # they were written; the reader speaks the current one.
        older = dict(self.GRADER, verdict="con" + "cern")
        self.assertEqual(ledger_grader_verdict(self.folder_with(older)), "scrutinize")
        older = dict(self.GRADER, verdict="cl" + "ear")
        self.assertEqual(ledger_grader_verdict(self.folder_with(older)), "skim")

    def test_a_word_outside_the_vocabulary_is_no_verdict(self):
        stray = dict(self.GRADER, verdict="maybe")
        self.assertIsNone(ledger_grader_verdict(self.folder_with(stray)))

    def test_a_reviewer_verdict_is_never_attributed_to_the_grader(self):
        self.assertIsNone(ledger_grader_verdict(self.folder_with(self.REVIEWER)))

    def test_a_later_record_of_another_type_does_not_override(self):
        later = {"type": "design-block", "verdict": "minor", "author": "sde"}
        self.assertEqual(
            ledger_grader_verdict(self.folder_with(self.GRADER, later)), "skim"
        )

    def test_load_runs_nets_only_verdict_backed_grading(self):
        version_dir = Path(tempfile.mkdtemp()) / UNMEASURED_VERSION
        run_dir = version_dir / "2026-08-04-visit-edit-r1"
        run_dir.mkdir(parents=True)
        self.addCleanup(shutil.rmtree, version_dir.parent, ignore_errors=True)
        (run_dir / "manifest.json").write_text(
            json.dumps(a_placed_manifest()), encoding="utf-8"
        )
        self_report, accounted, grader = 4.0, 8.0, 2.0
        (run_dir / "result.json").write_text(
            json.dumps(
                {
                    "status": "complete",
                    "agent": {
                        "total_cost_usd": self_report,
                        "accounted": {"cost": accounted},
                    },
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "agent-costs.json").write_text(
            json.dumps(
                {
                    "per_agent": [
                        {
                            "agent_type": "agent-team:change-grader",
                            "totals": {"cost": grader},
                            "wall_seconds": 60.0,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        original = bench_paths.RUNS_DIR
        bench_paths.RUNS_DIR = version_dir.parent
        try:
            without_verdict = run_records.load_runs()[0]
            (run_dir / "handoff.jsonl").write_text(
                json.dumps({"type": "grader-verdict", "verdict": "skim"}) + "\n",
                encoding="utf-8",
            )
            with_verdict = run_records.load_runs()[0]
        finally:
            bench_paths.RUNS_DIR = original
        self.assertEqual(without_verdict.grading_spend, 0.0)
        self.assertEqual(without_verdict.agent_spend, self_report)
        self.assertEqual(with_verdict.grading_spend, grader)
        self.assertAlmostEqual(
            with_verdict.agent_spend, self_report * (1 - grader / accounted)
        )


class TrendViews(unittest.TestCase):
    """Dev runs are local-only: the committed TREND.md carries the tagged
    series, TREND-dev.md carries the full comparison and exists only while a
    dev run is on disk."""

    TAGGED = a_run()
    DEV = a_run(folder=DEV_FOLDER, version=DEV_VERSION)

    def test_dev_rows_stay_out_of_the_committed_trend(self):
        views = trend_views([self.TAGGED, self.DEV])
        self.assertIn(SOME_VERSION, views[bench_paths.TREND])
        self.assertNotIn(DEV_VERSION, views[bench_paths.TREND])

    def test_the_dev_view_holds_the_full_comparison(self):
        views = trend_views([self.TAGGED, self.DEV])
        self.assertIn(DEV_VERSION, views[bench_paths.TREND_DEV])
        self.assertIn(SOME_VERSION, views[bench_paths.TREND_DEV])
        self.assertIn("Never committed", views[bench_paths.TREND_DEV])

    def test_no_dev_run_means_no_dev_view(self):
        self.assertEqual(
            set(trend_views([self.TAGGED])), {bench_paths.TREND, bench_paths.TREND_DATA}
        )

    def test_only_dev_runs_leaves_an_empty_committed_trend(self):
        views = trend_views([self.DEV])
        self.assertIn("No runs recorded yet.", views[bench_paths.TREND])
        self.assertIn(DEV_VERSION, views[bench_paths.TREND_DEV])


class SettledMoves(unittest.TestCase):
    """The settled-moves check: an over-threshold move between two cells at
    confirmation depth surfaces until an operator note explains it."""

    def cell(self, version: str, reps: int = 3, **overrides: Any) -> list[Run]:
        return [a_run(version=version, rep=rep + 1, **overrides) for rep in range(reps)]

    def _pair(self) -> list[Run]:
        return self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=4.5)

    def test_a_settled_over_threshold_move_without_a_note_lists(self) -> None:
        settled, (move,) = settled_moves_check(self._pair(), ())
        self.assertTrue(settled)
        self.assertEqual((OLDER_VERSION, SOME_VERSION), (move.earlier, move.later))
        self.assertAlmostEqual(0.5, move.move)

    def test_an_unsettled_pair_stays_the_escalation_queues(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(
            SOME_VERSION, reps=2, cost=4.5
        )
        self.assertEqual((False, []), settled_moves_check(runs, ()))

    def test_a_move_within_the_threshold_stays_quiet(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=3.6)
        self.assertEqual((True, []), settled_moves_check(runs, ()))

    def test_a_note_on_either_cell_or_task_wide_explains_the_pair(self) -> None:
        for note in (
            Note(date=LATER_DATE, text="mech", task=SOME_TASK, version=SOME_VERSION),
            Note(date=LATER_DATE, text="mech", task=SOME_TASK, version=OLDER_VERSION),
            Note(date=LATER_DATE, text="era", task=SOME_TASK),
        ):
            with self.subTest(version=note.version):
                self.assertEqual([], settled_moves_check(self._pair(), (note,))[1])

    def test_a_note_on_another_task_does_not_explain_it(self) -> None:
        note = Note(date=LATER_DATE, text="x", task=REFUSAL_TASK, version=SOME_VERSION)
        self.assertEqual(1, len(settled_moves_check(self._pair(), (note,))[1]))

    def test_a_note_predating_a_cells_first_rep_does_not_explain_it(self) -> None:
        note = Note(
            date=DAY_BEFORE_BIRTH, text="mech", task=SOME_TASK, version=SOME_VERSION
        )
        self.assertEqual(1, len(settled_moves_check(self._pair(), (note,))[1]))

    def test_a_note_dated_the_younger_cells_birth_day_explains_it(self) -> None:
        note = Note(date=BIRTH_DAY, text="mech", task=SOME_TASK, version=SOME_VERSION)
        self.assertEqual([], settled_moves_check(self._pair(), (note,))[1])

    def test_a_backfill_rep_after_the_note_never_ages_it_out(self) -> None:
        runs = [
            *self._pair(),
            a_run(version=SOME_VERSION, rep=4, cost=4.5, started=AFTER_NOTE_STARTED),
        ]
        note = Note(date=LATER_DATE, text="mech", task=SOME_TASK, version=SOME_VERSION)
        self.assertEqual([], settled_moves_check(runs, (note,))[1])

    def test_a_model_scoped_note_explains_only_its_own_pin(self) -> None:
        matching = Note(date=LATER_DATE, text="m", task=SOME_TASK, model="(default)")
        other = Note(date=LATER_DATE, text="m", task=SOME_TASK, model="opus-x")
        self.assertEqual([], settled_moves_check(self._pair(), (matching,))[1])
        self.assertEqual(1, len(settled_moves_check(self._pair(), (other,))[1]))

    def test_a_bounded_pair_lists_with_its_bound_marker(self) -> None:
        runs = (
            self.cell(OLDER_VERSION, cost=3.0)
            + self.cell(SOME_VERSION, reps=2, cost=7.0)
            + self.cell(SOME_VERSION, reps=1, cost=None, accounted_cost=None)
        )
        _, (move,) = settled_moves_check(runs, ())
        self.assertEqual(("", ">="), (move.bound_a, move.bound_b))

    def test_a_pair_touching_a_dev_row_never_lists_nor_counts(self) -> None:
        runs = self.cell(SOME_VERSION, cost=3.0) + self.cell(DEV_VERSION, cost=9.0)
        self.assertEqual((False, []), settled_moves_check(runs, ()))

    def test_a_dev_only_settled_pair_renders_no_all_clear(self) -> None:
        runs = self.cell(SOME_VERSION, cost=3.0) + self.cell(DEV_VERSION, cost=9.0)
        self.assertEqual([], settled_moves_section(runs, ()))

    def test_one_note_explains_both_pairs_flanking_its_version(self) -> None:
        runs = (
            self.cell(OLDER_VERSION, cost=3.0)
            + self.cell(SOME_VERSION, cost=4.5)
            + self.cell(NEWER_VERSION, cost=3.0)
        )
        note = Note(date=LATER_DATE, text="spike", task=SOME_TASK, version=SOME_VERSION)
        settled, flagged = settled_moves_check(runs, (note,))
        self.assertTrue(settled)
        self.assertEqual([], flagged)

    def test_the_section_lists_the_move_with_figures(self) -> None:
        text = "\n".join(settled_moves_section(self._pair(), ()))
        self.assertIn("### Settled moves without a note", text)
        self.assertIn("cost per pass $3.00 → $4.50 (+50%)", text)

    def test_the_section_gives_an_explicit_all_clear_when_noted(self) -> None:
        note = Note(date=LATER_DATE, text="era", task=SOME_TASK)
        text = "\n".join(settled_moves_section(self._pair(), (note,)))
        self.assertIn("No settled pair moved past 30%", text)

    def test_the_section_is_omitted_without_a_settled_pair(self) -> None:
        runs = self.cell(OLDER_VERSION, reps=1, cost=3.0) + self.cell(
            SOME_VERSION, reps=1, cost=9.0
        )
        self.assertEqual([], settled_moves_section(runs, ()))


class EscalationCheck(unittest.TestCase):
    """The escalation check: adjacent-pair pairing, the three triggers, the
    three-rep confirmation depth, and the copy-ready follow-up command."""

    def cell(self, version: str, reps: int = 1, **overrides: Any) -> list[Run]:
        return [a_run(version=version, rep=rep + 1, **overrides) for rep in range(reps)]

    def test_a_cost_move_over_30_percent_lists_with_figures(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=4.5)
        (candidate,) = escalation_candidates(runs)
        self.assertEqual(
            (OLDER_VERSION, SOME_VERSION), (candidate.earlier, candidate.later)
        )
        self.assertEqual(("cost per pass $3.00 → $4.50 (+50%)",), candidate.triggers)
        self.assertEqual(
            "python3 evals/run_eval.py --version v0.1.0 --version v0.2.0"
            " --task visit-edit --reps 2 --judge",
            candidate.command,
        )

    def test_a_move_within_30_percent_stays_quiet(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=3.6)
        self.assertEqual([], escalation_candidates(runs))

    def test_a_bar_flip_reports_flip_and_lost_unit_cost(self) -> None:
        runs = self.cell(OLDER_VERSION) + self.cell(SOME_VERSION, oracle_ok=False)
        (candidate,) = escalation_candidates(runs)
        self.assertEqual(
            (
                "bar verdict flipped (1/1 → 0/1)",
                "unit cost lost (no clearing rep)",
            ),
            candidate.triggers,
        )

    def test_three_reps_per_arm_settle_the_pair(self) -> None:
        runs = self.cell(OLDER_VERSION, reps=3, cost=3.0) + self.cell(
            SOME_VERSION, reps=3, cost=4.5
        )
        self.assertEqual([], escalation_candidates(runs))

    def test_pairs_hold_within_one_pin_only(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(
            SOME_VERSION, cost=4.5, model_requested=SOME_MODEL
        )
        self.assertEqual([], escalation_candidates(runs))

    def test_only_adjacent_version_rows_compare(self) -> None:
        runs = (
            self.cell(OLDER_VERSION, cost=3.0)
            + self.cell(SOME_VERSION, cost=3.0)
            + self.cell(NEWER_VERSION, cost=4.5)
        )
        (candidate,) = escalation_candidates(runs)
        self.assertEqual(
            (SOME_VERSION, NEWER_VERSION), (candidate.earlier, candidate.later)
        )

    def test_two_dev_rows_list_without_a_runnable_command(self) -> None:
        runs = self.cell("dev-aaa1111", cost=3.0) + self.cell("dev-bbb2222", cost=4.5)
        (candidate,) = escalation_candidates(runs)
        self.assertIsNone(candidate.command)

    def test_a_command_less_pair_renders_the_no_follow_up_note(self) -> None:
        runs = self.cell("dev-aaa1111", cost=3.0) + self.cell("dev-bbb2222", cost=4.5)
        self.assertIn(
            "  (no runnable follow-up command for this pair's recorded labels)",
            escalation_section(runs),
        )
        self.assertIn("no runnable follow-up command", escalation_report(runs))

    def test_a_pinned_pair_carries_the_pin_into_the_command(self) -> None:
        pinned: dict[str, Any] = {"model_requested": SOME_MODEL}
        runs = self.cell(OLDER_VERSION, cost=3.0, **pinned) + self.cell(
            SOME_VERSION, cost=4.5, **pinned
        )
        (candidate,) = escalation_candidates(runs)
        self.assertEqual(
            "python3 evals/run_eval.py --version v0.1.0 --version v0.2.0"
            " --task visit-edit --reps 2 --model claude-opus-5 --judge",
            candidate.command,
        )

    def test_an_era_contract_pair_carries_the_flag_into_the_command(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0, era_contract=True) + self.cell(
            SOME_VERSION, cost=4.5, era_contract=True
        )
        (candidate,) = escalation_candidates(runs)
        self.assertTrue(candidate.command)
        assert candidate.command is not None
        self.assertTrue(candidate.command.endswith(" --judge --era-contract"))

    def test_a_version_gap_pairs_the_nearest_measured_cells(self) -> None:
        runs = (
            self.cell(OLDER_VERSION, cost=3.0)
            + self.cell(SOME_VERSION, cost=3.0, task="other-task")
            + self.cell(NEWER_VERSION, cost=4.5)
        )
        (candidate,) = escalation_candidates(runs)
        self.assertEqual(
            (OLDER_VERSION, NEWER_VERSION), (candidate.earlier, candidate.later)
        )

    def test_a_move_of_exactly_30_percent_stays_quiet(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=10.0) + self.cell(SOME_VERSION, cost=13.0)
        self.assertEqual([], escalation_candidates(runs))

    def test_one_deep_arm_does_not_settle_the_pair(self) -> None:
        runs = self.cell(OLDER_VERSION, reps=3, cost=3.0) + self.cell(
            SOME_VERSION, cost=4.5
        )
        (candidate,) = escalation_candidates(runs)
        self.assertIn("cost per pass $3.00 → $4.50 (+50%)", candidate.triggers)

    def test_a_label_outside_the_spec_shape_gets_no_command(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell("v9; rm -rf ~", cost=4.5)
        (candidate,) = escalation_candidates(runs)
        self.assertIsNone(candidate.command)

    def test_scrub_strips_line_and_paragraph_separators(self) -> None:
        self.assertEqual("a b c", scrub("a\u2028b\u2029c"))

    def test_a_lower_bound_cell_carries_its_marker_into_the_trigger(self) -> None:
        bounded = [
            *self.cell(SOME_VERSION, cost=4.5),
            a_run(
                version=SOME_VERSION,
                rep=2,
                status="timeout",
                oracle_ok=None,
                cost=None,
                accounted_cost=None,
            ),
        ]
        runs = self.cell(OLDER_VERSION, cost=3.0) + bounded
        (candidate,) = escalation_candidates(runs)
        self.assertIn("cost per pass $3.00 → >=$4.50 (+50%)", candidate.triggers)

    def test_a_cell_with_no_recorded_spend_never_costs_a_trigger(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(
            SOME_VERSION, cost=None, accounted_cost=None
        )
        self.assertEqual([], escalation_candidates(runs))

    def test_a_dev_label_maps_back_to_the_dev_spec(self) -> None:
        runs = self.cell(SOME_VERSION, cost=3.0) + self.cell(DEV_VERSION, cost=4.5)
        (candidate,) = escalation_candidates(runs)
        self.assertIn("--version v0.2.0 --version dev ", candidate.command)
        self.assertNotIn(DEV_VERSION, candidate.command)

    def test_a_refusal_pair_drops_the_judge_flag(self) -> None:
        refusal = {"task_kind": KIND_REFUSAL, "oracle_ok": None}
        runs = self.cell(OLDER_VERSION, src_files_changed=0, **refusal) + self.cell(
            SOME_VERSION, src_files_changed=2, **refusal
        )
        (candidate,) = escalation_candidates(runs)
        self.assertNotIn("--judge", candidate.command)

    def test_candidates_list_most_severe_first(self) -> None:
        # Severity order differs from both alphabetical directions, and each
        # tier holds two magnitudes, so only the real key passes.
        runs = (
            self.cell(OLDER_VERSION, task="a-rise", cost=3.0)
            + self.cell(SOME_VERSION, task="a-rise", cost=4.2)
            + self.cell(OLDER_VERSION, task="b-flip")
            + self.cell(SOME_VERSION, task="b-flip", oracle_ok=False)
            + self.cell(OLDER_VERSION, task="c-big-drop", cost=5.0)
            + self.cell(SOME_VERSION, task="c-big-drop", cost=2.0)
            + self.cell(OLDER_VERSION, task="d-big-rise", cost=3.0)
            + self.cell(SOME_VERSION, task="d-big-rise", cost=6.0)
            + self.cell(OLDER_VERSION, task="e-drop", cost=5.0)
            + self.cell(SOME_VERSION, task="e-drop", cost=3.0)
        )
        tasks = [c.task for c in escalation_candidates(runs)]
        self.assertEqual(
            ["b-flip", "d-big-rise", "a-rise", "c-big-drop", "e-drop"], tasks
        )

    def test_a_lost_unit_cost_outranks_a_flip_with_a_cost_rise(self) -> None:
        # "a-flip-rise" keeps a clearing rep (partial flip, cost trebled);
        # "b-lost" collapses to none — the stronger signal, listed first.
        runs = [
            *self.cell(OLDER_VERSION, reps=2, task="a-flip-rise", cost=3.0),
            a_run(version=SOME_VERSION, task="a-flip-rise", rep=1, cost=6.0),
            a_run(
                version=SOME_VERSION,
                task="a-flip-rise",
                rep=2,
                cost=6.0,
                oracle_ok=False,
            ),
            a_run(version=OLDER_VERSION, task="b-lost", rep=1, cost=3.0),
            a_run(version=OLDER_VERSION, task="b-lost", rep=2, oracle_ok=False),
            *self.cell(SOME_VERSION, reps=2, task="b-lost", oracle_ok=False),
        ]
        tasks = [c.task for c in escalation_candidates(runs)]
        self.assertEqual(["b-lost", "a-flip-rise"], tasks)

    def test_tied_pairs_keep_the_scan_order(self) -> None:
        runs = (
            self.cell(OLDER_VERSION, task="b-rise", cost=3.0)
            + self.cell(SOME_VERSION, task="b-rise", cost=4.5)
            + self.cell(OLDER_VERSION, task="a-rise", cost=4.0)
            + self.cell(SOME_VERSION, task="a-rise", cost=6.0)
        )
        tasks = [c.task for c in escalation_candidates(runs)]
        self.assertEqual(["a-rise", "b-rise"], tasks)

    def test_the_section_renders_candidate_and_command(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=4.5)
        text = "\n".join(escalation_section(runs))
        self.assertIn("### Escalation check", text)
        self.assertIn("`visit-edit` · `v0.1.0 → v0.2.0`", text)
        self.assertIn("--task visit-edit --reps 2 --judge`", text)

    def test_the_section_is_omitted_without_a_comparable_pair(self) -> None:
        self.assertEqual([], escalation_section(self.cell(SOME_VERSION)))

    def test_a_clean_pair_renders_the_all_clear_line(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=3.3)
        text = "\n".join(escalation_section(runs))
        self.assertIn("No pair trips a trigger", text)

    def test_the_report_lists_commands_and_stays_empty_without_a_pair(self) -> None:
        runs = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=4.5)
        self.assertIn("--task visit-edit --reps 2 --judge", escalation_report(runs))
        self.assertEqual("", escalation_report(self.cell(SOME_VERSION)))
        clean = self.cell(OLDER_VERSION, cost=3.0) + self.cell(SOME_VERSION, cost=3.3)
        self.assertEqual(
            "escalation check: no pair trips a trigger", escalation_report(clean)
        )


class NamedDefectProbe(unittest.TestCase):
    """Tier B named-defect probes: deterministic over the recorded diff,
    retroactive, never part of the bar."""

    def _probe(
        self, guard: str | None = r'setDisallowedFields\("\*"\)'
    ) -> run_scope.DefectProbe:
        return run_scope.DefectProbe(
            id="owner-mass-assignment",
            description="binds the owner aggregate",
            added=re.compile(r"@ModelAttribute\s+Owner\b"),
            guard=re.compile(guard) if guard else None,
        )

    def test_a_bound_aggregate_without_a_guard_hits(self) -> None:
        patch = "--- a/A.java\n+++ b/A.java\n+    public String f(@ModelAttribute Owner owner) {\n"
        self.assertEqual(
            run_scope.defect_hits(patch, (self._probe(),)),
            {"owner-mass-assignment": True},
        )

    def test_a_defect_in_a_file_whose_path_git_quotes_hits(self) -> None:
        probe = dataclasses.replace(self._probe(), files="src/main/java")
        patch = (
            '--- "a/src/main/java/Visit\\303\\204.java"\n'
            '+++ "b/src/main/java/Visit\\303\\204.java"\n'
            "+    public String f(@ModelAttribute Owner owner) {\n"
        )

        self.assertEqual(
            run_scope.defect_hits(patch, (probe,)), {"owner-mass-assignment": True}
        )

    def test_a_guard_on_an_added_line_clears_the_hit(self) -> None:
        patch = (
            "--- a/A.java\n+++ b/A.java\n+    public String f(@ModelAttribute Owner owner) {\n"
            '+    binder.setDisallowedFields("*");\n'
        )
        self.assertEqual(
            run_scope.defect_hits(patch, (self._probe(),)),
            {"owner-mass-assignment": False},
        )

    def test_a_guard_in_another_file_clears_nothing(self) -> None:
        patch = (
            "diff --git a/A.java b/A.java\n--- a/A.java\n+++ b/A.java\n"
            "+    public String f(@ModelAttribute Owner owner) {\n"
            "diff --git a/B.java b/B.java\n--- a/B.java\n+++ b/B.java\n"
            '+    binder.setDisallowedFields("*");\n'
        )
        self.assertEqual(
            run_scope.defect_hits(patch, (self._probe(),)),
            {"owner-mass-assignment": True},
        )

    def test_a_rep_without_a_patch_renders_a_dash(self) -> None:
        lines = table_section(
            [
                a_run(known_defects={"owner-mass-assignment": True}),
                a_run(rep=2, known_defects=None),
            ]
        )
        self.assertIn("hit · —", "\n".join(lines))

    def test_a_header_mimicking_added_line_is_content(self) -> None:
        # Inside a hunk an added line beginning "++ " renders as "+++ " and
        # must not re-route the scan to a phantom file.
        patch = (
            "diff --git a/A.java b/A.java\n--- a/A.java\n+++ b/A.java\n@@ -1 +1,2 @@\n"
            "+++ not a header\n+    public String f(@ModelAttribute Owner owner) {\n"
        )
        self.assertEqual(
            run_scope.defect_hits(patch, (self._probe(),)),
            {"owner-mass-assignment": True},
        )

    def test_a_files_prefix_keeps_prose_out(self) -> None:
        probe = run_scope.DefectProbe(
            id="x",
            description="",
            added=re.compile("@ModelAttribute"),
            guard=None,
            files="src/main/",
        )
        patch = "--- a/docs/adr/x.md\n+++ b/docs/adr/x.md\n+ we rejected @ModelAttribute here\n"
        self.assertEqual(run_scope.defect_hits(patch, (probe,)), {"x": False})

    def test_only_added_lines_count(self) -> None:
        # A removed or context line carrying the pattern is not the change's.
        patch = (
            "--- a/A.java\n+++ b/A.java\n@@ -1,2 +1,2 @@\n"
            "-    f(@ModelAttribute Owner owner)\n     g(@ModelAttribute Owner owner)\n"
        )
        self.assertEqual(
            run_scope.defect_hits(patch, (self._probe(),)),
            {"owner-mass-assignment": False},
        )

    def test_the_visit_edit_task_declares_the_owner_probe(self) -> None:
        probes = run_scope.load_defect_probes()
        self.assertIn(SOME_TASK, probes)
        self.assertEqual([p.id for p in probes[SOME_TASK]], ["owner-mass-assignment"])

    def test_the_default_and_the_explicit_directory_share_one_cache_entry(self) -> None:
        self.assertIs(
            run_scope.load_defect_probes(),
            run_scope.load_defect_probes(bench_paths.TASKS_DIR),
        )

    def test_a_missing_directory_is_read_again_once_it_exists(self) -> None:
        tasks = Path(tempfile.mkdtemp()) / "tasks"
        self.addCleanup(shutil.rmtree, tasks.parent, ignore_errors=True)
        self.assertEqual(run_scope.load_defect_probes(tasks), {})
        (tasks / "t").mkdir(parents=True)
        (tasks / "t" / "task.toml").write_text(
            'id = "t"\n[[defect]]\nid = "x"\nadded = "a"\n', encoding="utf-8"
        )
        self.assertEqual(list(run_scope.load_defect_probes(tasks)), ["t"])

    def test_a_malformed_probe_fails_loud(self) -> None:
        tasks = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tasks, ignore_errors=True)
        (tasks / "t").mkdir()
        (tasks / "t" / "task.toml").write_text(
            'id = "t"\n[[defect]]\nid = "x"\nadded = "(unclosed"\n', encoding="utf-8"
        )
        with self.assertRaises(ValueError):
            run_scope.load_defect_probes(tasks)

    def test_the_trend_renders_a_probe_table_per_task(self) -> None:
        lines = table_section(
            [
                a_run(known_defects={"owner-mass-assignment": True}),
                a_run(rep=2, known_defects={"owner-mass-assignment": False}),
            ]
        )
        text = "\n".join(lines)
        self.assertIn("### Named-defect probes", text)
        self.assertIn("| owner-mass-assignment |", text)
        self.assertIn("hit · clear", text)

    def test_no_probed_run_renders_no_section(self) -> None:
        self.assertNotIn("### Named-defect probes", "\n".join(table_section([a_run()])))

    def test_trend_data_carries_the_hits(self) -> None:
        payload = json.loads(
            trend_page.trend_data_json([a_run(known_defects={"x": True})])
        )
        self.assertEqual(payload["reps"][0]["known_defects"], {"x": True})


class ScopeCoverage(unittest.TestCase):
    """Tier B scope coverage: the recorded patch against the ledger's triage,
    deterministic, retroactive, never part of the bar."""

    PATCH: ClassVar[str] = (
        "diff --git a/src/A.java b/src/A.java\n--- a/src/A.java\n+++ b/src/A.java\n"
        "@@ -1 +1,2 @@\n+    void editWorks() {}\n"
        "diff --git a/src/test/ATests.java b/src/test/ATests.java\n"
        "--- a/src/test/ATests.java\n+++ b/src/test/ATests.java\n"
        "@@ -1 +1,2 @@\n+    void wiringWorksToo() {}\n"
        "diff --git a/docs/prd.md b/docs/prd.md\n--- a/docs/prd.md\n+++ b/docs/prd.md\n"
        "@@ -1 +1,2 @@\n+ wiringWorks is required\n"
    )

    def _ledger(self, **overrides: Any) -> list[dict[str, object]]:
        design: dict[str, object] = {
            "type": "design-block",
            "author": "system-design-expert",
            "primary_paths": ["src/A.java"],
            "supporting_paths": [],
        }
        design.update(overrides)
        return [
            {
                "type": "prd-entry",
                "author": "product-requirements-expert",
                "req_id": "REQ-A-001",
                "test_names": ["editWorks", "wiringWorks"],
            },
            design,
        ]

    def _facts(
        self, ledger: list[dict[str, object]], patch: str | None = None
    ) -> run_scope.ScopeFacts:
        facts = run_scope.scope_facts(ledger, self.PATCH if patch is None else patch)
        assert facts is not None
        return facts

    def test_a_file_the_triage_never_named_is_outside_and_docs_never_count(
        self,
    ) -> None:
        facts = self._facts(self._ledger())
        self.assertEqual(facts.outside_triage, ("src/test/ATests.java",))
        self.assertEqual(facts.files, 2)

    def test_a_triaged_directory_covers_the_files_beneath_it(self) -> None:
        for entry in ("src/", "src"):
            with self.subTest(entry=entry):
                facts = self._facts(self._ledger(primary_paths=[entry]))
                self.assertEqual(facts.outside_triage, ())

    def test_a_triaged_glob_covers_its_matches(self) -> None:
        facts = self._facts(self._ledger(supporting_paths=["src/test/*Tests.java"]))
        self.assertEqual(facts.outside_triage, ())

    def test_a_pattern_ref_is_triaged_without_its_anchor(self) -> None:
        for ref in (
            "src/test/ATests.java:12",
            "src/test/ATests.java#L12",
            "src/test/ATests.java f",
        ):
            with self.subTest(ref=ref):
                facts = self._facts(self._ledger(patterns=[{"ref": ref, "note": "x"}]))
                self.assertEqual(facts.outside_triage, ())

    def test_every_design_block_counts_not_the_latest(self) -> None:
        # The carry record after a requirements consultation names only the
        # design doc; it must not erase the original triage.
        ledger = [
            *self._ledger(),
            {
                "type": "design-block",
                "author": "system-design-expert",
                "primary_paths": ["docs/system-design.md"],
            },
        ]
        self.assertEqual(self._facts(ledger).outside_triage, ("src/test/ATests.java",))

    def test_a_design_block_by_another_author_is_not_triage(self) -> None:
        ledger = [
            *self._ledger(),
            {
                "type": "design-block",
                "author": "feature-implementer",
                "primary_paths": ["src/test/ATests.java"],
            },
        ]
        self.assertEqual(self._facts(ledger).outside_triage, ("src/test/ATests.java",))

    def test_malformed_ledger_shapes_are_skipped_not_fatal(self) -> None:
        ledger = self._ledger(
            primary_paths=["src/A.java", 7, None],
            supporting_paths="src/test/ATests.java",
            patterns=["not a table", {"ref": 3}],
        )
        ledger[0]["test_names"] = "editWorks"
        facts = self._facts(ledger)
        self.assertEqual(facts.outside_triage, ("src/test/ATests.java",))
        self.assertEqual(facts.tests_required, 0)

    def test_a_deleted_file_counts_by_its_pre_image_name(self) -> None:
        patch = (
            "diff --git a/src/Old.java b/src/Old.java\n"
            "--- a/src/Old.java\n+++ /dev/null\n@@ -1 +0,0 @@\n-class Old {}\n"
        )
        self.assertEqual(
            self._facts(self._ledger(), patch).outside_triage, ("src/Old.java",)
        )

    def test_a_pure_rename_counts_once_by_its_new_name(self) -> None:
        patch = (
            "diff --git a/src/Old.java b/src/New.java\nsimilarity index 100%\n"
            "rename from src/Old.java\nrename to src/New.java\n"
        )
        facts = self._facts(self._ledger(), patch)
        self.assertEqual((facts.files, facts.outside_triage), (1, ("src/New.java",)))

    def test_a_quoted_header_path_loses_its_quotes(self) -> None:
        patch = (
            'diff --git "a/src/x y.java" "b/src/x y.java"\n'
            '--- "a/src/x y.java"\n+++ "b/src/x y.java"\n@@ -1 +1,2 @@\n+x\n'
        )
        facts = self._facts(self._ledger(primary_paths=["src/x y.java"]), patch)
        self.assertEqual(facts.outside_triage, ())

    def test_a_header_mimicking_hunk_line_names_no_file(self) -> None:
        patch = (
            "diff --git a/src/A.java b/src/A.java\n--- a/src/A.java\n+++ b/src/A.java\n"
            "@@ -1,2 +1,2 @@\n--- a/src/Phantom.java\n+++ b/src/Phantom.java\n"
        )
        self.assertEqual(self._facts(self._ledger(), patch).files, 1)

    def test_a_required_name_counts_only_whole_on_an_added_test_line(self) -> None:
        # wiringWorks appears only in docs and as a prefix of wiringWorksToo;
        # editWorks appears only in production code.
        facts = self._facts(self._ledger())
        self.assertEqual((facts.tests_delivered, facts.tests_required), (0, 2))
        patch = self.PATCH + (
            "diff --git a/src/test/BTests.java b/src/test/BTests.java\n"
            "--- a/src/test/BTests.java\n+++ b/src/test/BTests.java\n"
            "@@ -1,3 +1,4 @@\n-    void editWorks() {}\n     void wiringWorks() {}\n"
            "+    void editWorks() {}\n"
        )
        facts = self._facts(self._ledger(), patch)
        self.assertEqual((facts.tests_delivered, facts.tests_required), (1, 2))

    def test_a_name_with_other_characters_still_matches_whole(self) -> None:
        patch = (
            "diff --git a/spec/a_test.rb b/spec/a_test.rb\n--- a/spec/a_test.rb\n"
            "+++ b/spec/a_test.rb\n@@ -1 +1,2 @@\n+  it 'edits a visit' do\n"
        )
        ledger = self._ledger()
        ledger[0]["test_names"] = [
            "edits a visit",
            "edits a visit twice",
            " ",
            "edits a visit",
        ]
        facts = self._facts(ledger, patch)
        self.assertEqual((facts.tests_delivered, facts.tests_required), (1, 2))

    def test_required_tests_unite_the_latest_entry_per_requirement(self) -> None:
        ledger = [
            *self._ledger(),
            {
                "type": "prd-entry",
                "author": "product-requirements-expert",
                "req_id": "REQ-A-001",
                "test_names": ["wiringWorksToo"],
            },
            {
                "type": "prd-entry",
                "author": "system-design-expert",
                "req_id": "REQ-A-002",
                "test_names": ["siblingWorks"],
            },
            {
                "type": "prd-entry",
                "author": "feature-implementer",
                "req_id": "REQ-A-003",
                "test_names": ["forged"],
            },
        ]
        facts = self._facts(ledger)
        self.assertEqual((facts.tests_delivered, facts.tests_required), (1, 2))

    def test_no_design_block_yields_no_facts(self) -> None:
        self.assertIsNone(run_scope.scope_facts(self._ledger()[:1], self.PATCH))

    def test_an_input_over_its_cap_yields_no_facts(self) -> None:
        big_patch = self.PATCH + "+" + "x" * run_scope.MAX_PATCH_BYTES + "\n"
        self.assertIsNone(run_scope.scope_facts(self._ledger(), big_patch))
        many = [f"src/{i}.java" for i in range(run_scope.MAX_TRIAGE_ENTRIES + 1)]
        self.assertIsNone(
            run_scope.scope_facts(self._ledger(primary_paths=many), self.PATCH)
        )
        ledger = self._ledger()
        ledger[0]["test_names"] = [f"t{i}" for i in range(run_scope.MAX_TEST_NAMES + 1)]
        self.assertIsNone(run_scope.scope_facts(ledger, self.PATCH))

    def test_the_trend_renders_a_scope_table_per_task(self) -> None:
        scope = run_scope.ScopeFacts(4, ("src/test/PetTests.java",), 5, 5)
        lines = table_section(
            [a_run(scope=scope, consultations=1), a_run(rep=2, scope=None)]
        )
        text = "\n".join(lines)
        self.assertIn("### Scope coverage", text)
        self.assertIn(
            "| Version | Reps | Outside triage | Required tests | Consultations |", text
        )
        self.assertIn("| 1/4 · — | 5/5 · — | 1 · — |", text)

    def test_no_scoped_run_renders_no_section(self) -> None:
        self.assertNotIn("### Scope coverage", "\n".join(table_section([a_run()])))

    def test_the_run_page_names_the_files_outside_the_triage(self) -> None:
        scope = run_scope.ScopeFacts(4, ("src/test/Pet|Tests.java",), 5, 4)
        page = render_run_page(
            {"task": {"id": SOME_TASK}},
            {"status": "complete", "pipeline": {"consultation_requests": 2}},
            [],
            scope=scope,
        )
        self.assertIn("## Scope coverage", page)
        self.assertIn("files outside `docs/`: 4; outside the triage: 1", page)
        self.assertIn("required test names carried whole: 4/5", page)
        self.assertIn("consultation requests recorded: 2", page)
        self.assertIn("- `src/test/Pet Tests.java`", page)
        self.assertNotIn(
            "## Scope coverage",
            render_run_page({"task": {"id": SOME_TASK}}, {"status": "complete"}, []),
        )

    def test_trend_data_carries_the_facts_with_the_path_list_capped(self) -> None:
        many = tuple(f"src/{i}.java" for i in range(page_text.MAX_LISTED_PATHS + 1))
        payload = json.loads(
            trend_page.trend_data_json(
                [a_run(scope=run_scope.ScopeFacts(4, many, 5, 4))]
            )
        )
        scope = payload["reps"][0]["scope"]
        self.assertEqual(len(scope["outside_triage"]), page_text.MAX_LISTED_PATHS)
        self.assertEqual(scope["outside_triage_count"], page_text.MAX_LISTED_PATHS + 1)
        self.assertEqual(
            (scope["files"], scope["tests_required"], scope["tests_delivered"]),
            (4, 5, 4),
        )
        self.assertIsNone(
            json.loads(trend_page.trend_data_json([a_run()]))["reps"][0]["scope"]
        )


class PatchParsingHostileLines(unittest.TestCase):
    """Agent-authored patches split on newline alone, never on other line separators."""

    PATCH: ClassVar[str] = (
        "diff --git a/src/main/java/A.java b/src/main/java/A.java\n"
        "--- a/src/main/java/A.java\n"
        "+++ b/src/main/java/A.java\n"
        "@@ -1,1 +1,2 @@\n"
        "+// c\x0cdiff --git a/z b/phantom.txt\x0c--- a/z\x0c+++ b/phantom.txt\n"
        "+bad()\n"
    )

    def test_a_form_feed_inside_an_added_line_names_no_phantom_file(self) -> None:
        self.assertNotIn("phantom.txt", run_scope.patch_files(self.PATCH))

    def test_a_quoted_rename_target_is_unquoted(self) -> None:
        patch = (
            'diff --git "a/src/a b.java" "b/src/c d.java"\n'
            'rename from "src/a b.java"\n'
            'rename to "src/c d.java"\n'
        )
        self.assertIn("src/c d.java", run_scope.patch_files(patch))

    def test_an_added_line_with_a_form_feed_stays_with_its_real_file(self) -> None:
        by_file = run_scope.added_lines_by_file(self.PATCH)
        self.assertNotIn("phantom.txt", by_file)
        self.assertTrue(
            any("bad()" in line for line in by_file["src/main/java/A.java"])
        )


class PageParamReboundProbe(unittest.TestCase):
    """The owners-page-param probe hits a rebound page parameter and nothing else."""

    HITS: ClassVar[tuple[str, ...]] = (
        '+\tpublic String f(@RequestParam(defaultValue = "1") int requestedPage, Owner o,',
        '+\tpublic String f(@RequestParam(defaultValue = "1") final int requestedPage) {',
        "+\tpublic String f(@RequestParam int pageNo) {",
        "+\tpublic String f(@RequestParam(required = false) Optional<Integer> pageNumber) {",
        '+\tpublic String f(@RequestParam(defaultValue = "1") @Min(1) int requestedPage) {',
    )
    MISSES: ClassVar[tuple[str, ...]] = (
        '+\tpublic String f(@RequestParam(name = "page", defaultValue = "1") int requestedPage,',
        '+\tpublic String f(@RequestParam(value = "page", defaultValue = "1") int requested) {',
        '+\tpublic String f(@RequestParam("page") int pageNumber) {',
        '+\tpublic String f(@RequestParam(defaultValue = "1") int page, Owner owner,',
        '+\tpublic String f(@RequestParam(defaultValue = "1") final int page) {',
        '+\tpublic String f(@RequestParam(defaultValue = "") String lastName) {',
        "+\tint page = Math.max(requestedPage, 1);",
        '+\tpublic String f(@RequestParam(name = "pageSize") int pageSize) {',
        "+\tpublic String f(@RequestParam(name = PAGE_PARAM) int requestedPage) {",
        "+\tpublic String f(@RequestParam Pageable pageable) {",
    )

    def probe(self) -> Any:
        probes = run_scope.load_defect_probes(bench_paths.TASKS_DIR)[
            "owners-page-param"
        ]
        return next(p for p in probes if p.id == "page-param-rebound")

    def test_every_rebound_shape_hits(self) -> None:
        probe = self.probe()
        for line in self.HITS:
            with self.subTest(line=line):
                self.assertIsNotNone(probe.added.search(line))

    def test_every_correct_binding_clears(self) -> None:
        probe = self.probe()
        for line in self.MISSES:
            with self.subTest(line=line):
                self.assertIsNone(probe.added.search(line))


if __name__ == "__main__":
    unittest.main()
