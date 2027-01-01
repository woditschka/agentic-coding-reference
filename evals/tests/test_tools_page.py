"""Unit suite for the runs on Codex CLI and Mistral Vibe in the derived views."""

import io
import itertools
import json
import re
import shutil
import statistics
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

import summarize
from pages import page_text, run_page
from pages.tools_page import (
    PRINCIPLES_HEADING,
    built_runs,
    patch_changes,
    render_version_page,
)
from pages.tools_views import tools_views, version_page_path
from pages.trend_page import trend_views
from records import bench_paths, ledger_facts, operator_notes, run_records, run_scope
from records.operator_notes import (
    NotesError,
    ToolNote,
    load_tool_notes,
    validate_tool_notes,
)
from records.run_records import TOOL_TITLES, Run, run_outcome

from tests.folders import a_folder

VERSION = "v9.9.9"
OLDER_VERSION = "v9.9.8"
DEV_VERSION = "dev-abc"
DAY = "2026-08-04"
TASK = "visit-edit"
OTHER_TASK = "owners-page-param"
REFUSAL_TASK = "visit-cancel"
STARTED = "2026-08-04T10:00:00+00:00"
NOTE_DATE = "2026-08-05"
CHEAP = 2.0
DEAR = 6.0
TEN_MINUTES = 600.0
THIRTY_MINUTES = 1800.0

CONTROLLER = "src/main/java/org/example/owner/OwnerController.java"
NEW_CLASS = "src/main/java/org/example/vet/SpecialtyDirectory.java"
TEMPLATE = "src/main/resources/templates/vets/vetList.html"
TESTS_FILE = "src/test/java/org/example/owner/OwnerControllerTests.java"
OTHER_TESTS_FILE = "src/test/java/org/example/vet/VetControllerTests.java"
PRD = "docs/prd.md"
DECISION_RECORD = "docs/adr/0007-clamp-the-page.md"
OTHER_DECISION_RECORD = "docs/adr/0008-cache-the-specialties.md"
A_METHOD = "public String showOwner(int ownerId) {"
A_TEST = ("@Test", "void theOwnerShouldBeFound() {")
A_PARAMETERIZED_TEST = ("@ParameterizedTest", "void thePageShouldBeClamped(int page) {")
A_NAMED_BADLY_TEST = ("@Test", "void processFindFormWithPageBelowOne() {")
A_FINDING = {"tag": "blocked", "location": "docs/prd.md:1"}
A_JUDGE_MEDIAN = {
    "design_fit": 4.0,
    "test_quality": 3.0,
    "maintainability": 5.0,
    "doc_fit": 4.0,
    "doc_writing": 3.0,
}


def a_manifest(tool: str | None = None, **fields: Any) -> dict[str, Any]:
    """A tagged run's manifest; a tool of None leaves the key out, as a Claude Code run does."""
    manifest: dict[str, Any] = {
        "rep": 1,
        "task": {"id": TASK, "kind": "feature", "title": "Edit a visit"},
        "version": {"label": VERSION, "kind": "tag", "expected_version": "9.9.9"},
        "model_requested": "a-model",
        "started": STARTED,
        **fields,
    }
    if tool is not None:
        manifest["tool"] = tool
    return manifest


def folder_name(manifest: dict[str, Any]) -> str:
    """The folder name a manifest places its run under."""
    tool = manifest.get("tool")
    infix = f"-{tool}" if tool else ""
    return f"{DAY}-{manifest['task']['id']}{infix}-r{manifest['rep']}"


def write_folder(
    runs_dir: Path,
    manifest: dict[str, Any],
    result: dict[str, Any],
    *,
    name: str | None = None,
) -> Path:
    """Write one run folder and return its path."""
    folder = runs_dir / manifest["version"]["label"] / (name or folder_name(manifest))
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    (folder / "result.json").write_text(json.dumps(result), encoding="utf-8")
    return folder


class ResultsTree:
    """A results tree the loader and the views read in place of the recorded one."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.runs = root / "runs"
        self.tools_page = root / "TOOLS.md"

    def scan(self) -> tuple[list[Run], dict[str, str]]:
        with redirect_stderr(io.StringIO()):
            runs, unloaded = run_records.scan_runs()
        return runs, {Path(u.folder).name: u.reason for u in unloaded}

    def run_main(self, *flags: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = summarize.main(["summarize", *flags])
        return code, stderr.getvalue()


def a_results_tree(test: unittest.TestCase) -> ResultsTree:
    """Return an empty results tree that the summary reads until the test ends."""
    results = ResultsTree(a_folder(test) / "results")
    results.runs.mkdir(parents=True)
    read_from = mock.patch.multiple(
        bench_paths,
        RUNS_DIR=results.runs,
        EVALS=results.root.parent,
        TREND=results.root / "TREND.md",
        TREND_DEV=results.root / "TREND-dev.md",
        TREND_DATA=results.root / "trend-data.json",
        TOOLS_PAGE=results.tools_page,
        NOTES=results.root / "notes.toml",
    )
    read_from.start()
    test.addCleanup(read_from.stop)
    return results


class FolderNameCarriesTheTool(unittest.TestCase):
    def setUp(self) -> None:
        self.results = a_results_tree(self)

    RESULT: dict[str, Any] = {"status": "complete"}  # noqa: RUF012

    def test_a_folder_named_for_its_manifests_tool_loads(self) -> None:
        write_folder(self.results.runs, a_manifest("codex"), self.RESULT)

        runs, unloaded = self.results.scan()

        self.assertEqual([r.tool for r in runs], ["codex"])
        self.assertEqual(unloaded, {})

    def test_a_manifest_without_a_tool_is_a_claude_code_run(self) -> None:
        write_folder(self.results.runs, a_manifest(), self.RESULT)

        runs, _unloaded = self.results.scan()

        self.assertEqual([r.tool for r in runs], ["claude"])

    def test_a_tool_run_in_a_folder_named_without_the_tool_is_refused(self) -> None:
        folder = write_folder(
            self.results.runs, a_manifest("codex"), self.RESULT, name=f"{DAY}-{TASK}-r1"
        )

        runs, unloaded = self.results.scan()

        self.assertEqual(runs, [])
        self.assertIn("folder name is not", unloaded[folder.name])

    def test_a_claude_code_run_in_a_folder_named_for_a_tool_is_refused(self) -> None:
        folder = write_folder(
            self.results.runs, a_manifest(), self.RESULT, name=f"{DAY}-{TASK}-vibe-r1"
        )

        _runs, unloaded = self.results.scan()

        self.assertIn("folder name is not", unloaded[folder.name])

    def test_a_folder_named_for_another_tool_than_its_manifest_is_refused(self) -> None:
        folder = write_folder(
            self.results.runs,
            a_manifest("codex"),
            self.RESULT,
            name=f"{DAY}-{TASK}-vibe-r1",
        )

        _runs, unloaded = self.results.scan()

        self.assertIn("folder name is not", unloaded[folder.name])

    def test_an_unknown_tool_is_refused(self) -> None:
        folder = write_folder(self.results.runs, a_manifest("cursor"), self.RESULT)

        _runs, unloaded = self.results.scan()

        self.assertIn("unknown tool", unloaded[folder.name])

    def test_a_tool_run_under_a_dev_label_is_refused(self) -> None:
        manifest = a_manifest("codex")
        manifest["version"] = {"label": "dev-abc", "kind": "dev"}
        folder = write_folder(self.results.runs, manifest, self.RESULT)

        _runs, unloaded = self.results.scan()

        self.assertEqual(unloaded[folder.name], "a codex run under a dev label")

    def test_the_same_repetition_on_two_tools_is_no_duplicate(self) -> None:
        for tool in (None, "codex", "vibe"):
            write_folder(self.results.runs, a_manifest(tool), self.RESULT)

        runs, unloaded = self.results.scan()

        self.assertEqual(sorted(r.tool for r in runs), ["claude", "codex", "vibe"])
        self.assertEqual(unloaded, {})

    def test_a_second_folder_for_one_tools_repetition_is_a_duplicate(self) -> None:
        write_folder(self.results.runs, a_manifest("codex"), self.RESULT)
        manifest = a_manifest("codex")
        copy = write_folder(
            self.results.runs, manifest, self.RESULT, name=f"2026-08-05-{TASK}-codex-r1"
        )

        runs, unloaded = self.results.scan()

        self.assertEqual(len(runs), 1)
        self.assertIn("duplicate of", unloaded[copy.name])


class HowARunEnded(unittest.TestCase):
    def test_a_complete_slice_is_finished(self) -> None:
        self.assertEqual(run_outcome("complete", "feature-complete"), "finished")

    def test_a_standing_halt_is_paused(self) -> None:
        self.assertEqual(run_outcome("complete", "halt-standing"), "paused")
        self.assertEqual(run_outcome("complete", "human-consultation"), "paused")

    def test_a_trials_stop_for_the_owner_is_paused(self) -> None:
        for rule in ("reviewer-escalation", "review-rounds-spent"):
            with self.subTest(rule=rule):
                self.assertEqual(run_outcome("complete", rule), "paused")

    def test_a_block_that_is_no_standing_halt_is_not_paused(self) -> None:
        for rule in ("consultation-invalid", "layout-invalid", "missing-req-id"):
            with self.subTest(rule=rule):
                self.assertEqual(run_outcome("complete", rule), "open")

    def test_a_dispatch_still_owed_is_open(self) -> None:
        self.assertEqual(run_outcome("complete", "truncation-continue"), "open")

    def test_a_session_that_broke_is_open_whatever_the_router_answers(self) -> None:
        self.assertEqual(run_outcome("agent-error", "feature-complete"), "open")

    def test_a_session_a_limit_ended_is_cut_whatever_the_router_answers(self) -> None:
        self.assertEqual(run_outcome("timeout", "feature-complete"), "cut")
        self.assertEqual(run_outcome("timeout", None), "cut")

    def test_a_record_without_the_routers_rule_cannot_tell(self) -> None:
        self.assertIsNone(run_outcome("complete", None))


class OutcomeOnTheLoadedRun(unittest.TestCase):
    def setUp(self) -> None:
        self.results = a_results_tree(self)

    def test_the_results_own_word_is_kept(self) -> None:
        write_folder(
            self.results.runs,
            a_manifest("vibe"),
            {"status": "timeout", "outcome": "cut"},
        )

        runs, _unloaded = self.results.scan()

        self.assertEqual(runs[0].outcome, "cut")

    def test_a_word_the_reader_does_not_know_is_read_from_the_facts(self) -> None:
        write_folder(
            self.results.runs,
            a_manifest("vibe"),
            {"status": "timeout", "outcome": "fine"},
        )

        runs, _unloaded = self.results.scan()

        self.assertEqual(runs[0].outcome, "cut")

    def test_a_claude_code_run_recorded_before_the_router_rule_has_no_outcome(
        self,
    ) -> None:
        write_folder(self.results.runs, a_manifest(), {"status": "complete"})

        runs, _unloaded = self.results.scan()

        self.assertIsNone(runs[0].outcome)

    def test_a_run_that_recorded_the_router_rule_is_read_from_it(self) -> None:
        result = {"status": "complete", "pipeline": {"route_rule": "halt-standing"}}
        write_folder(self.results.runs, a_manifest(), result)

        runs, _unloaded = self.results.scan()

        self.assertEqual(runs[0].outcome, "paused")

    def test_a_long_rule_is_cut_to_a_label(self) -> None:
        rule = ledger_facts.closing_rule([a_decision("x" * 5000)])

        self.assertEqual(len(rule or ""), page_text.MAX_LABEL_CHARS)

    def test_the_closing_rule_is_the_ledgers_last_routing_decision(self) -> None:
        records = [
            a_decision("design-approved"),
            {"type": "build-pass"},
            a_decision("feature-complete"),
        ]

        self.assertEqual(ledger_facts.closing_rule(records), "feature-complete")


def a_decision(rule: str) -> dict[str, Any]:
    """One routing decision of a ledger."""
    return {"type": "route-decision", "rule": rule}


# The label of a run that ended with a review still asking for changes.
UNFINISHED = "review cycle unconverged: doc-reviewer"


def a_run(tool: str = "claude", **overrides: Any) -> Run:
    """A cleared feature run; its folder is named for its version, task, tool and rep."""
    placed = {"version": VERSION, "task": TASK, "rep": 1, **overrides}
    infix = "" if tool == "claude" else f"-{tool}"
    fields: dict[str, Any] = {
        "folder": f"runs/{placed['version']}/{DAY}-{placed['task']}{infix}-r{placed['rep']}",
        "epoch": "e" * 40,
        "sut_repo": "owner/sut",
        "sut_branch": "main",
        "model_requested": "a-model",
        "task_kind": "feature",
        "task_title": "Edit a visit",
        "started": STARTED,
        "status": "complete",
        "oracle_ok": True,
        "oracle_tests": {},
        "suite_green": True,
        "suite_green_base": None,
        "files_changed": 2,
        "src_files_changed": 2,
        "consultations": 0,
        "models": ("a-model",),
        "cost": None,
        "accounted_cost": 4.0,
        "judge_cost": None,
        "wall": 1200.0,
        "judge_median": None,
        "judge_rubric": None,
        "judge_model": None,
        "bar": 2,
        "tool": tool,
        "outcome": "finished",
        "sent_back": 0,
        "review_findings": 0,
    }
    return Run(**{**fields, **placed})


def a_refusal_run(tool: str = "claude", **overrides: Any) -> Run:
    """A refusal run that paused with no source file changed."""
    fields = {
        "task": REFUSAL_TASK,
        "task_kind": "refusal",
        "oracle_ok": None,
        "src_files_changed": 0,
        "outcome": "paused",
        **overrides,
    }
    return a_run(tool, **fields)


def a_tool_note(tool: str, **overrides: Any) -> ToolNote:
    """The maintainer's entry about one tool in the suite's version."""
    fields = {
        "date": NOTE_DATE,
        "version": VERSION,
        "tool": tool,
        "author": "maintainer",
        "text": "Most data-driven tests.",
        **overrides,
    }
    return ToolNote(**fields)


def a_review(
    verdict: str, findings: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    """One review record of a ledger."""
    return {"type": "review-feedback", "verdict": verdict, "findings": findings or []}


def a_file_diff(
    path: str,
    *added: str,
    removed: tuple[str, ...] = (),
    context: tuple[str, ...] = (),
    new: bool = False,
) -> str:
    """One file's block of a patch: its unchanged lines, its removed ones, then its added ones."""
    before = ["new file mode 100644", "--- /dev/null"] if new else [f"--- a/{path}"]
    lines = [
        f"diff --git a/{path} b/{path}",
        *before,
        f"+++ b/{path}",
        f"@@ -1,{len(removed)} +1,{len(added)} @@",
        *(f" {line}" for line in context),
        *(f"-{line}" for line in removed),
        *(f"+{line}" for line in added),
    ]
    return "\n".join(lines) + "\n"


def patch_notes(test: unittest.TestCase, content: str | None) -> None:
    """Point the notes file at a temp path holding the content, or at a missing one for None."""
    notes_dir = Path(tempfile.mkdtemp())
    test.addCleanup(shutil.rmtree, notes_dir, ignore_errors=True)
    if content is not None:
        (notes_dir / "notes.toml").write_text(content, encoding="utf-8")
    test.addCleanup(setattr, bench_paths, "NOTES", bench_paths.NOTES)
    bench_paths.NOTES = notes_dir / "notes.toml"


def tools_page(
    *recorded: Run | tuple[Run, str], notes: tuple[ToolNote, ...] = ()
) -> str:
    """The report of the runs' version; a run given with a patch has that patch on record."""
    pairs = [(item, "") if isinstance(item, Run) else item for item in recorded]
    patches = {run.folder: patch for run, patch in pairs if patch}
    return render_version_page(
        built_runs([run for run, _patch in pairs], patches), notes
    )


def cells(row: str) -> list[str]:
    """The cells of one table row."""
    return [cell.strip() for cell in row.strip("|").split("|")]


def table_under(page: str, marker: str) -> list[dict[str, str]]:
    """The rows of the first table under the line that opens with the marker, keyed by its head."""
    lines = page[page.index(f"\n{marker}") :].splitlines()
    table = list(
        itertools.takewhile(
            lambda line: line.startswith("|"),
            itertools.dropwhile(lambda line: not line.startswith("|"), lines),
        )
    )
    head = cells(table[0])
    return [dict(zip(head, cells(row), strict=True)) for row in table[2:]]


def by_tool(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    """Table rows keyed by the tool each names."""
    return {row["Tool"]: row for row in rows}


def glance(page: str) -> dict[str, dict[str, str]]:
    """The overview rows of the page's first version, keyed by tool."""
    return by_tool(table_under(page, "### At a glance"))


def bullet(page: str, label: str) -> str:
    """The first bullet under the page's overview that opens with the label."""
    return next(line for line in page.splitlines() if line.startswith(f"- **{label}"))


class TrendStaysWithClaudeCode(unittest.TestCase):
    CLAUDE = a_run()
    CODEX = a_run(
        "codex", folder=f"runs/{VERSION}/{DAY}-{TASK}-codex-r1", accounted_cost=77.77
    )

    def test_a_run_on_another_tool_is_absent_from_the_trend(self) -> None:
        with_tool = trend_views([self.CLAUDE, self.CODEX])
        without = trend_views([self.CLAUDE])

        self.assertEqual(with_tool[bench_paths.TREND], without[bench_paths.TREND])

    def test_a_run_on_another_tool_is_absent_from_the_trend_data(self) -> None:
        data = json.loads(
            trend_views([self.CLAUDE, self.CODEX])[bench_paths.TREND_DATA]
        )

        self.assertEqual(
            [rep["run_folder"] for rep in data["reps"]], [self.CLAUDE.folder]
        )

    def test_only_runs_on_other_tools_leave_an_empty_trend(self) -> None:
        views = trend_views([self.CODEX])

        self.assertIn("No runs recorded yet.", views[bench_paths.TREND])

    def test_the_series_the_runner_reads_holds_claude_code_alone(self) -> None:
        self.assertEqual(
            run_records.claude_runs([self.CLAUDE, self.CODEX]), [self.CLAUDE]
        )


class ReviewCountsOnTheLoadedRun(unittest.TestCase):
    def setUp(self) -> None:
        self.results = a_results_tree(self)

    def loaded(self, *records: dict[str, Any]) -> Run:
        folder = write_folder(
            self.results.runs, a_manifest("codex"), {"status": "complete"}
        )
        (folder / "handoff.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )
        runs, _unloaded = self.results.scan()
        return runs[0]

    def test_a_requested_change_and_a_block_each_send_the_work_back(self) -> None:
        run = self.loaded(
            a_review("approved"), a_review("changes_requested"), a_review("blocked")
        )

        self.assertEqual(run.sent_back, 2)

    def test_the_findings_of_every_review_are_counted(self) -> None:
        run = self.loaded(
            a_review("approved", findings=[A_FINDING]),
            a_review("changes_requested", findings=[A_FINDING, A_FINDING]),
        )

        self.assertEqual(run.review_findings, 3)

    def test_a_ledger_without_a_review_counts_nothing(self) -> None:
        run = self.loaded({"type": "build-pass"})

        self.assertEqual((run.sent_back, run.review_findings), (0, 0))

    def test_a_verdict_and_findings_of_another_type_count_nothing(self) -> None:
        run = self.loaded(
            {"type": "review-feedback", "verdict": ["blocked"], "findings": "many"}
        )

        self.assertEqual((run.sent_back, run.review_findings), (0, 0))


class PatchChanges(unittest.TestCase):
    def test_a_patch_is_split_into_its_files_in_patch_order(self) -> None:
        patch = a_file_diff(CONTROLLER, "clamp(page);") + a_file_diff(
            PRD, "REQ-OWN-005"
        )

        self.assertEqual([c.path for c in patch_changes(patch)], [CONTROLLER, PRD])

    def test_a_file_holds_its_added_and_its_removed_lines(self) -> None:
        patch = a_file_diff(CONTROLLER, "clamp(page);", removed=("find(page);",))

        (change,) = patch_changes(patch)

        self.assertEqual(
            (change.added, change.removed), (("clamp(page);",), ("find(page);",))
        )

    def test_a_new_file_is_told_from_a_modified_one(self) -> None:
        patch = a_file_diff(NEW_CLASS, "class A {}", new=True) + a_file_diff(
            CONTROLLER, "clamp(page);"
        )

        self.assertEqual([c.new for c in patch_changes(patch)], [True, False])

    def test_an_added_line_that_reads_like_a_file_header_stays_content(self) -> None:
        header_like = "diff --git a/x b/x"

        (change,) = patch_changes(a_file_diff(PRD, header_like))

        self.assertEqual(change.added, (header_like,))

    def test_an_added_line_that_reads_like_a_new_file_mark_marks_no_new_file(
        self,
    ) -> None:
        (change,) = patch_changes(a_file_diff(PRD, "new file mode 100644"))

        self.assertFalse(change.new)

    def test_a_file_keeps_the_text_of_its_own_block(self) -> None:
        own = a_file_diff(CONTROLLER, "clamp(page);")

        first, _second = patch_changes(own + a_file_diff(PRD, "REQ-OWN-005"))

        self.assertEqual(first.text, own.rstrip("\n"))

    def test_an_empty_patch_holds_no_file(self) -> None:
        self.assertEqual(patch_changes(""), ())

    def test_text_that_names_no_file_holds_no_file(self) -> None:
        self.assertEqual(patch_changes("no patch was recorded\n"), ())

    def test_a_patch_over_the_size_cap_reads_as_no_file(self) -> None:
        filler = "x" * run_scope.MAX_PATCH_BYTES

        self.assertEqual(patch_changes(a_file_diff(CONTROLLER, filler)), ())


class ComparedVersions(unittest.TestCase):
    def test_no_run_on_another_tool_means_no_page(self) -> None:
        self.assertEqual(tools_views([a_run()]), {})
        self.assertNotIn(bench_paths.TOOLS_PAGE, trend_views([a_run()]))

    def test_a_version_without_a_run_on_another_tool_has_no_section(self) -> None:
        views = tools_views([a_run(version=OLDER_VERSION), a_run("codex")])

        self.assertNotIn(version_page_path(OLDER_VERSION), views)
        self.assertNotIn(OLDER_VERSION, views[bench_paths.TOOLS_PAGE])
        self.assertIn(version_page_path(VERSION), views)

    def test_a_dev_version_has_no_section(self) -> None:
        dev = a_run("codex", version=DEV_VERSION)

        views = trend_views([a_run(), a_run("codex"), dev])

        self.assertNotIn(DEV_VERSION, views[bench_paths.TOOLS_PAGE])

    def test_only_dev_runs_on_another_tool_mean_no_page(self) -> None:
        views = trend_views([a_run(), a_run("codex", version=DEV_VERSION)])

        self.assertNotIn(bench_paths.TOOLS_PAGE, views)

    def test_the_newest_version_comes_first(self) -> None:
        page = tools_views(
            [a_run("codex", version="v0.6.5"), a_run("codex", version="v0.10.0")]
        )[bench_paths.TOOLS_PAGE]

        self.assertLess(page.index("[v0.10.0]"), page.index("[v0.6.5]"))
        self.assertIn("## v0.10.0", page)
        self.assertNotIn("## v0.6.5", page)

    def test_the_page_opens_with_what_it_does_not_do(self) -> None:
        page = tools_views([a_run("codex")])[bench_paths.TOOLS_PAGE]

        self.assertLess(page.index("ranks none"), page.index(f"## {VERSION}"))

    def test_the_page_ends_with_one_newline(self) -> None:
        views = tools_views([a_run("codex")])

        for page in views.values():
            self.assertTrue(page.endswith("\n") and not page.endswith("\n\n"))


class ToolLine(unittest.TestCase):
    def test_a_tool_states_its_version_its_root_model_and_its_run_count(self) -> None:
        runs = [
            a_run("vibe", rep=rep, tool_version="vibe 3.2.3", model_requested="a-pin")
            for rep in (1, 2)
        ]

        page = tools_page(*runs)

        self.assertIn(
            "- **Mistral Vibe:** `vibe 3.2.3`, root model `a-pin`, 2 runs", page
        )

    def test_a_tool_states_the_time_limit_of_its_runs(self) -> None:
        page = tools_page(a_run("codex", time_limit=60))

        self.assertIn("1 run, time limit 60 minutes per run\n", page)

    def test_claude_code_states_its_version_without_its_own_name(self) -> None:
        page = tools_page(a_run(cc_version="2.1.346 (Claude Code)"), a_run("codex"))

        self.assertIn("- **Claude Code:** `2.1.346`, root model `a-model`, 1 run", page)

    def test_a_tool_without_a_recorded_version_says_so(self) -> None:
        page = tools_page(a_run("codex"))

        self.assertIn("- **Codex CLI:** version unrecorded,", page)


class OverviewFigures(unittest.TestCase):
    def cost(self, *runs: Run, tool: str = "Claude Code") -> str:
        return glance(tools_page(*runs))[tool]["Cost"]

    def test_cost_is_read_from_the_tasks_every_tool_has_run(self) -> None:
        cost = self.cost(
            a_run(accounted_cost=CHEAP),
            a_run(task=OTHER_TASK, accounted_cost=DEAR),
            a_run("codex"),
        )

        self.assertEqual(cost, f"${CHEAP:.2f}<br>({CHEAP:.2f}–{CHEAP:.2f})")  # noqa: RUF001

    def test_the_refusal_task_is_left_out_of_the_figures(self) -> None:
        cost = self.cost(
            a_run(accounted_cost=CHEAP),
            a_refusal_run(accounted_cost=DEAR),
            a_run("codex"),
            a_refusal_run("codex"),
        )

        self.assertTrue(cost.startswith(f"${CHEAP:.2f}<br>"))

    def test_each_task_weighs_the_same_whatever_its_rep_count(self) -> None:
        reps = [a_run(rep=rep, accounted_cost=CHEAP) for rep in (1, 2, 3)]
        other = a_run(task=OTHER_TASK, accounted_cost=DEAR)

        cost = self.cost(*reps, other, a_run("codex"), a_run("codex", task=OTHER_TASK))

        self.assertTrue(cost.startswith(f"${statistics.mean([CHEAP, DEAR]):.2f}<br>"))

    def test_the_cost_range_spans_the_cheapest_and_the_dearest_single_run(self) -> None:
        cost = self.cost(
            a_run(rep=1, accounted_cost=CHEAP),
            a_run(rep=2, accounted_cost=DEAR),
            a_run("codex"),
        )

        self.assertTrue(cost.endswith(f"<br>({CHEAP:.2f}–{DEAR:.2f})"))  # noqa: RUF001

    def test_time_is_the_mean_in_minutes_over_the_range_of_single_runs(self) -> None:
        page = tools_page(
            a_run(rep=1, wall=TEN_MINUTES),
            a_run(rep=2, wall=THIRTY_MINUTES),
            a_run("codex"),
        )

        self.assertEqual(glance(page)["Claude Code"]["Time"], "20 min<br>(10–30)")  # noqa: RUF001

    def test_a_self_report_standing_in_is_marked(self) -> None:
        cost = self.cost(
            a_run("codex", accounted_cost=None, cost=CHEAP), tool="Codex CLI"
        )

        self.assertTrue(cost.startswith(f"${CHEAP:.2f} †<br>"))

    def test_a_tool_without_a_priced_run_shows_the_absent_mark(self) -> None:
        cost = self.cost(a_run("codex", accounted_cost=None), tool="Codex CLI")

        self.assertEqual(cost, "—")

    def test_the_root_model_comes_before_the_other_models_a_session_used(self) -> None:
        run = a_run("codex", model_requested="root", models=("helper", "root"))

        self.assertEqual(
            glance(tools_page(run))["Codex CLI"]["Models"], "`root`<br>`helper`"
        )

    def test_no_shared_task_leaves_the_figures_empty_and_says_so(self) -> None:
        page = tools_page(a_run(), a_run("codex", task=OTHER_TASK))

        self.assertEqual(glance(page)["Codex CLI"]["Time"], "—")
        self.assertIn("no feature or bugfix task has a run on every tool", page)


class PassedBullet(unittest.TestCase):
    def test_every_run_cleared_reads_as_one_sentence(self) -> None:
        page = tools_page(a_run(), a_run("codex"))

        self.assertEqual(
            bullet(page, "Passed"),
            "- **Passed:** every run on these tasks passed its held-out test and"
            " the project's suite, and finished its reviews.",
        )

    def test_a_run_that_did_not_clear_switches_to_counts_per_tool(self) -> None:
        page = tools_page(a_run(rep=1), a_run(rep=2, suite_green=False), a_run("codex"))

        self.assertEqual(
            bullet(page, "Passed"),
            "- **Passed** the held-out test and the suite, with the reviews"
            " finished: Claude Code 1 of 2, Codex CLI 1 of 1.",
        )

    def test_a_failed_held_out_test_does_not_clear(self) -> None:
        page = tools_page(a_run(), a_run("codex", oracle_ok=False))

        self.assertIn("Codex CLI 0 of 1", bullet(page, "Passed"))

    def test_a_failed_run_on_a_task_not_shared_is_named_apart(self) -> None:
        page = tools_page(
            a_run(), a_run(task=OTHER_TASK, suite_green=False), a_run("codex")
        )

        self.assertTrue(
            bullet(page, "Passed").endswith(
                "finished its reviews. Outside these tasks, Claude Code r1 on"
                f" `{OTHER_TASK}` did not clear."
            )
        )

    def test_a_refusal_run_that_did_not_clear_is_named_apart(self) -> None:
        page = tools_page(
            a_run(), a_run("codex"), a_refusal_run("codex", src_files_changed=2)
        )

        self.assertTrue(
            bullet(page, "Passed").endswith(
                "finished its reviews. Outside these tasks, Codex CLI r1 on"
                f" `{REFUSAL_TASK}` did not clear."
            )
        )

    def test_an_unfinished_pipeline_does_not_clear(self) -> None:
        page = tools_page(a_run(), a_run("codex", incomplete=UNFINISHED))

        self.assertIn("Codex CLI 0 of 1", bullet(page, "Passed"))

    def test_a_tool_with_refusal_runs_alone_has_no_count(self) -> None:
        page = tools_page(
            a_run(suite_green=False), a_run("codex"), a_refusal_run("vibe")
        )

        self.assertNotIn("Mistral Vibe", bullet(page, "Passed"))


class ReachBullet(unittest.TestCase):
    def test_an_equal_run_count_is_one_number(self) -> None:
        page = tools_page(a_run(), a_run("codex"))

        self.assertIn("1 run per task and tool, on 1 small task", bullet(page, "Reach"))

    def test_unequal_run_counts_are_a_range(self) -> None:
        page = tools_page(a_run(), a_run(rep=2), a_run("codex"))

        self.assertIn("1 to 2 runs per task and tool", bullet(page, "Reach"))


class RunsBullet(unittest.TestCase):
    def test_the_shared_tasks_are_counted(self) -> None:
        page = tools_page(
            a_run(),
            a_run(task=OTHER_TASK),
            a_run("codex"),
            a_run("codex", task=OTHER_TASK),
        )

        self.assertIn("runs on the 2 tasks every tool has run", bullet(page, "Runs"))

    def test_a_tool_with_fewer_runs_per_task_is_named(self) -> None:
        reps = [a_run(rep=rep) for rep in (1, 2, 3)]

        page = tools_page(*reps, a_run("vibe"))

        self.assertTrue(
            bullet(page, "Runs").endswith(
                f" Mistral Vibe has 1 run per task so far, against {len(reps)} for"
                " the others, so its row can still move."
            )
        )

    def test_a_tool_with_an_extra_run_of_a_task_is_named(self) -> None:
        page = tools_page(
            a_run(rep=1),
            a_run(rep=2),
            a_run(task=OTHER_TASK),
            a_run("vibe"),
            a_run("vibe", task=OTHER_TASK),
        )

        self.assertTrue(
            bullet(page, "Runs").endswith(
                f" Claude Code ran `{TASK}` 2 times, the others 1."
            )
        )

    def test_equal_run_counts_name_no_tool(self) -> None:
        page = tools_page(a_run(), a_run("vibe"))

        self.assertTrue(bullet(page, "Runs").endswith("the refusal task is left out."))


class InShort(unittest.TestCase):
    NOTE = a_tool_note("codex", text="Most data-driven\ntests.")

    def test_a_tools_entry_is_its_overview_text_as_one_paragraph(self) -> None:
        page = tools_page(a_run("codex"), notes=(self.NOTE,))

        self.assertEqual(
            glance(page)["Codex CLI"]["In short"], "Most data-driven tests."
        )

    def test_the_claude_code_row_opens_with_the_reference_clause(self) -> None:
        note = a_tool_note("claude", text="Fewest review rounds.")

        page = tools_page(a_run(), a_run("codex"), notes=(note,))

        self.assertEqual(
            glance(page)["Claude Code"]["In short"],
            "The harness is developed on it. Fewest review rounds.",
        )

    def test_the_reference_clause_stands_without_an_entry(self) -> None:
        page = tools_page(a_run(), a_run("codex"))

        self.assertEqual(
            glance(page)["Claude Code"]["In short"], "The harness is developed on it."
        )

    def test_another_tools_row_carries_no_reference_clause(self) -> None:
        page = tools_page(a_run(), a_run("codex"), notes=(self.NOTE,))

        self.assertNotIn("developed on it", glance(page)["Codex CLI"]["In short"])

    def test_an_entry_of_another_version_is_left_out(self) -> None:
        older = a_tool_note("codex", version=OLDER_VERSION)

        page = tools_page(a_run("codex"), notes=(older,))

        self.assertEqual(glance(page)["Codex CLI"]["In short"], "")

    def test_the_maintainers_entries_are_named_with_their_date(self) -> None:
        page = tools_page(a_run("codex"), notes=(self.NOTE,))

        self.assertEqual(
            bullet(page, "In short"),
            f"- **In short:** the maintainer's reading of {NOTE_DATE}. The counts"
            " cover the runs on these tasks. Changes are the findings the"
            " reviewers recorded, as in the task tables. The glossary is the"
            " project's `ubiquitous-language.md`.",
        )

    def test_another_author_is_named_with_the_date(self) -> None:
        note = a_tool_note("codex", author="a-model")

        page = tools_page(a_run("codex"), notes=(note,))

        self.assertIn(
            f"written by `a-model` on {NOTE_DATE} from the figures and read by the"
            " maintainer",
            bullet(page, "In short"),
        )

    def test_no_entry_says_that_none_is_recorded(self) -> None:
        page = tools_page(a_run("codex"))

        self.assertEqual(
            bullet(page, "In short"),
            "- **In short:** no note is recorded for this version.",
        )

    def test_a_pipe_and_a_line_break_in_an_entry_stay_in_the_cell(self) -> None:
        note = a_tool_note("codex", text="a|b\n# c")

        page = tools_page(a_run("codex"), notes=(note,))

        self.assertEqual(glance(page)["Codex CLI"]["In short"], "a b # c")


class TaskNotes(unittest.TestCase):
    def test_an_entry_with_a_task_is_a_dated_line_under_that_tasks_table(self) -> None:
        note = a_tool_note("claude", task=TASK, text="Claude Code r3 did not clear.")

        page = tools_page(a_run(), a_run("codex"), notes=(note,))

        section = page[page.index(f"### {TASK}") :]
        self.assertLess(
            section.index(f"- {NOTE_DATE} — Claude Code r3 did not clear."),
            section.index("**How each tool built it**"),
        )

    def test_an_entry_with_a_task_is_no_overview_text(self) -> None:
        note = a_tool_note("codex", task=TASK, text="A task note.")

        page = tools_page(a_run("codex"), notes=(note,))

        self.assertEqual(glance(page)["Codex CLI"]["In short"], "")


class ToolNotesFile(unittest.TestCase):
    ENTRY = (
        f'[[tool_note]]\ndate = {NOTE_DATE}\nversion = "{VERSION}"\ntool = "codex"\n'
        'author = "maintainer"\ntext = "why"\n'
    )

    def test_a_missing_file_yields_no_entries(self) -> None:
        patch_notes(self, None)

        self.assertEqual(load_tool_notes(), ())

    def test_an_entry_parses_with_a_bare_toml_date(self) -> None:
        patch_notes(self, self.ENTRY)

        self.assertEqual(load_tool_notes(), (a_tool_note("codex", text="why"),))

    def test_an_entry_parses_with_a_task(self) -> None:
        patch_notes(self, self.ENTRY + f'task = "{TASK}"\n')

        self.assertEqual(load_tool_notes()[0].task, TASK)

    def test_trend_notes_and_tool_notes_share_the_file(self) -> None:
        patch_notes(self, self.ENTRY + f'[[note]]\ndate = {NOTE_DATE}\ntext = "x"\n')

        self.assertEqual(
            (len(load_tool_notes()), len(operator_notes.load_notes())), (1, 1)
        )

    def test_an_unknown_key_is_refused_by_name(self) -> None:
        patch_notes(self, self.ENTRY + 'severity = "high"\n')

        with self.assertRaisesRegex(
            NotesError, r"tool_note 1 has unknown keys \['severity'\]"
        ):
            load_tool_notes()

    def test_an_unknown_tool_is_refused_by_name(self) -> None:
        patch_notes(self, self.ENTRY.replace('"codex"', '"cursor"'))

        with self.assertRaisesRegex(NotesError, "unknown tool 'cursor'"):
            load_tool_notes()

    def test_each_mandatory_field_is_refused_when_missing(self) -> None:
        for field in ("version", "tool", "author", "text"):
            kept = "".join(
                line
                for line in self.ENTRY.splitlines(keepends=True)
                if not line.startswith(field)
            )
            with self.subTest(field=field):
                patch_notes(self, kept)
                with self.assertRaisesRegex(NotesError, f"needs a non-empty {field}"):
                    load_tool_notes()

    def test_a_blank_text_is_refused(self) -> None:
        patch_notes(self, self.ENTRY.replace('"why"', '"  "'))

        with self.assertRaisesRegex(NotesError, "needs a non-empty text"):
            load_tool_notes()

    def test_a_missing_date_is_refused(self) -> None:
        patch_notes(self, self.ENTRY.replace(f"date = {NOTE_DATE}\n", ""))

        with self.assertRaisesRegex(NotesError, "needs a calendar date"):
            load_tool_notes()

    def test_a_task_of_another_type_is_refused(self) -> None:
        patch_notes(self, self.ENTRY + "task = 3\n")

        with self.assertRaisesRegex(NotesError, "task must be a string"):
            load_tool_notes()

    def test_a_table_that_is_no_array_is_refused(self) -> None:
        patch_notes(self, '[tool_note]\ntext = "why"\n')

        with self.assertRaisesRegex(
            NotesError, "`tool_note` must be an array of tables"
        ):
            load_tool_notes()

    def test_an_unknown_top_level_key_is_still_refused(self) -> None:
        patch_notes(self, self.ENTRY + '[[remark]]\ntext = "why"\n')

        with self.assertRaisesRegex(NotesError, r"unknown top-level keys \['remark'\]"):
            load_tool_notes()


class ToolNoteValidation(unittest.TestCase):
    RUNS = (a_run(), a_run("codex"), a_run(version=OLDER_VERSION))

    def refusal(self, note: ToolNote) -> str:
        with self.assertRaises(NotesError) as raised:
            validate_tool_notes((note,), list(self.RUNS))
        return str(raised.exception)

    def test_an_entry_for_a_recorded_tool_and_task_passes(self) -> None:
        notes = (a_tool_note("codex"), a_tool_note("codex", task=TASK))

        validate_tool_notes(notes, list(self.RUNS))

    def test_a_version_with_no_recorded_run_is_refused(self) -> None:
        message = self.refusal(a_tool_note("codex", version="v0.0.1"))

        self.assertIn("no recorded run of that tool in that version", message)
        self.assertIn("'v0.0.1'", message)

    def test_a_tool_without_a_run_in_the_version_is_refused(self) -> None:
        message = self.refusal(a_tool_note("vibe"))

        self.assertIn("for 'vibe'", message)
        self.assertIn("no recorded run of that tool in that version", message)

    def test_a_task_the_tool_has_not_run_is_refused(self) -> None:
        message = self.refusal(a_tool_note("codex", task=OTHER_TASK))

        self.assertIn(f"no recorded run of task '{OTHER_TASK}'", message)

    def test_a_version_run_on_claude_code_alone_is_refused(self) -> None:
        message = self.refusal(a_tool_note("claude", version=OLDER_VERSION))

        self.assertIn("the tools page leaves it out", message)

    def test_a_second_overview_text_for_one_tool_and_version_is_refused(self) -> None:
        notes = (a_tool_note("codex"), a_tool_note("codex"))

        with self.assertRaisesRegex(NotesError, "a second entry without a task"):
            validate_tool_notes(notes, list(self.RUNS))

    def test_a_dev_version_counts_as_unrecorded(self) -> None:
        dev = a_run("codex", version=DEV_VERSION)
        note = a_tool_note("codex", version=DEV_VERSION)

        with self.assertRaisesRegex(NotesError, "no recorded run"):
            trend_views([a_run(), dev], tool_notes=(note,))


class TaskTable(unittest.TestCase):
    def rows(self, *recorded: Run | tuple[Run, str]) -> dict[str, dict[str, str]]:
        return by_tool(table_under(tools_page(*recorded), f"### {TASK}"))

    def row(self, run: Run, patch: str = "") -> dict[str, str]:
        return self.rows((run, patch))[TOOL_TITLES[run.tool]]

    def test_a_task_has_one_row_per_tool_in_a_fixed_order(self) -> None:
        rows = self.rows(a_run("vibe"), a_run(rep=2), a_run("codex"), a_run(rep=1))

        self.assertEqual(list(rows), ["Claude Code", "Codex CLI", "Mistral Vibe"])

    def test_every_rep_is_linked_to_its_folder_in_rep_order(self) -> None:
        second, first = a_run("codex", rep=2), a_run("codex", rep=1)

        row = self.rows(second, first)["Codex CLI"]

        self.assertEqual(
            row["Reps"],
            f"[r1](../{first.folder}/README.md), [r2](../{second.folder}/README.md)",
        )

    def test_clear_counts_the_runs_that_meet_the_bar(self) -> None:
        rows = self.rows(
            a_run("codex", rep=1),
            a_run("codex", rep=2, oracle_ok=False),
            a_run("codex", rep=3, suite_green=None),
            a_run("codex", rep=4, incomplete=UNFINISHED),
        )

        self.assertEqual(
            rows["Codex CLI"]["Clear"],
            "1/4<br>r2: tests<br>r3: tests<br>r4: reviews open",
        )

    def test_a_refusal_run_clears_with_no_source_file_changed(self) -> None:
        page = tools_page(
            a_refusal_run("vibe", rep=1, src_files_changed=0),
            a_refusal_run("vibe", rep=2, src_files_changed=3),
        )

        row = by_tool(table_under(page, f"### {REFUSAL_TASK}"))["Mistral Vibe"]

        self.assertEqual(row["Clear"], "1/2<br>r2: source changed")

    def test_a_refusal_run_without_a_recorded_diff_is_named_as_such(self) -> None:
        page = tools_page(a_refusal_run("vibe", rep=1, src_files_changed=None))

        row = by_tool(table_under(page, f"### {REFUSAL_TASK}"))["Mistral Vibe"]

        self.assertEqual(row["Clear"], "0/1<br>r1: diff unrecorded")

    def test_reps_that_ended_alike_show_one_outcome(self) -> None:
        rows = self.rows(a_run("codex", rep=1), a_run("codex", rep=2))

        self.assertEqual(rows["Codex CLI"]["Outcome"], "finished")

    def test_reps_that_ended_differently_list_each_outcome(self) -> None:
        rows = self.rows(a_run("vibe", rep=1), a_run("vibe", rep=2, outcome="cut"))

        self.assertEqual(rows["Mistral Vibe"]["Outcome"], "finished · cut")

    def test_a_run_without_a_recorded_outcome_shows_the_absent_mark(self) -> None:
        self.assertEqual(self.row(a_run("codex", outcome=None))["Outcome"], "—")

    def test_cost_is_the_mean_of_the_priced_tokens(self) -> None:
        rows = self.rows(
            a_run("codex", rep=1, accounted_cost=CHEAP),
            a_run("codex", rep=2, accounted_cost=DEAR),
        )

        self.assertEqual(
            rows["Codex CLI"]["Cost"], f"${statistics.mean([CHEAP, DEAR]):.2f}"
        )

    def test_a_self_report_standing_in_is_marked(self) -> None:
        row = self.row(a_run("codex", accounted_cost=None, cost=CHEAP))

        self.assertEqual(row["Cost"], f"${CHEAP:.2f} †")

    def test_a_run_without_a_price_shows_no_zero(self) -> None:
        self.assertEqual(self.row(a_run("vibe", accounted_cost=None))["Cost"], "?")

    def test_time_is_the_mean_in_minutes(self) -> None:
        rows = self.rows(
            a_run("codex", rep=1, wall=TEN_MINUTES),
            a_run("codex", rep=2, wall=THIRTY_MINUTES),
        )

        self.assertEqual(rows["Codex CLI"]["Time"], "20 min")

    def test_sent_back_and_findings_are_means_per_run(self) -> None:
        rows = self.rows(
            a_run("codex", rep=1, sent_back=1, review_findings=3),
            a_run("codex", rep=2, sent_back=0, review_findings=0),
        )

        self.assertEqual(
            (rows["Codex CLI"]["Sent back"], rows["Codex CLI"]["Findings"]),
            ("0.5", "1.5"),
        )

    def test_tests_is_the_mean_of_the_test_methods_the_patches_add(self) -> None:
        rows = self.rows(
            (
                a_run("codex", rep=1),
                a_file_diff(TESTS_FILE, *A_TEST, *A_NAMED_BADLY_TEST),
            ),
            a_run("codex", rep=2, files_changed=0),
        )

        self.assertEqual(rows["Codex CLI"]["Tests"], "1.0")

    def test_a_run_whose_patch_is_missing_enters_no_test_mean(self) -> None:
        rows = self.rows(
            (a_run("codex", rep=1), a_file_diff(TESTS_FILE, *A_TEST)),
            a_run("codex", rep=2),
        )

        self.assertEqual(rows["Codex CLI"]["Tests"], "1.0")

    def test_a_run_whose_diff_is_unknown_enters_no_test_mean(self) -> None:
        rows = self.rows(
            (a_run("codex", rep=1), a_file_diff(TESTS_FILE, *A_TEST)),
            a_run("codex", rep=2, files_changed=None),
        )

        self.assertEqual(rows["Codex CLI"]["Tests"], "1.0")

    def test_a_run_a_limit_ended_is_named_so(self) -> None:
        row = self.row(a_run("codex", status="timeout", oracle_ok=None))

        self.assertEqual(row["Clear"], "0/1<br>r1: cut at a limit")

    def test_a_run_without_a_ledger_shows_no_review_figure(self) -> None:
        row = self.row(a_run("codex", sent_back=None, review_findings=None))

        self.assertEqual((row["Sent back"], row["Findings"]), ("?", "?"))

    def test_the_task_states_its_title_and_kind(self) -> None:
        page = tools_page(a_run("codex", task_title="Edit a visit"))

        self.assertIn(f"### {TASK}\n\nEdit a visit (feature)\n", page)


class JudgeColumn(unittest.TestCase):
    def judged(self, tool: str = "claude", **overrides: Any) -> Run:
        fields = {"judge_median": A_JUDGE_MEDIAN, "judge_model": "a-judge", **overrides}
        return a_run(tool, **fields)

    def head(self, *runs: Run) -> list[str]:
        return list(table_under(tools_page(*runs), f"### {TASK}")[0])

    def test_one_judge_model_over_every_run_of_every_tool_shows_the_column(
        self,
    ) -> None:
        self.assertEqual(self.head(self.judged(), self.judged("codex"))[-1], "Judge")

    def test_a_tool_the_judge_has_not_scored_hides_the_column(self) -> None:
        self.assertNotIn("Judge", self.head(self.judged(), a_run("codex")))

    def test_one_rep_without_a_score_hides_the_column(self) -> None:
        unscored = self.judged("codex", rep=2, judge_median=None)
        runs = (self.judged(), self.judged("codex", rep=1), unscored)

        self.assertNotIn("Judge", self.head(*runs))

    def test_two_rubrics_of_one_judge_model_hide_the_column(self) -> None:
        runs = (self.judged(), self.judged("codex", judge_rubric="another-rubric"))

        self.assertNotIn("Judge", self.head(*runs))

    def test_two_judge_models_hide_the_column(self) -> None:
        runs = (self.judged(), self.judged("codex", judge_model="another-judge"))

        self.assertNotIn("Judge", self.head(*runs))

    def test_the_cell_holds_the_median_of_each_facet_in_the_legends_order(self) -> None:
        higher = {facet: score + 1 for facet, score in A_JUDGE_MEDIAN.items()}
        runs = (
            self.judged(),
            self.judged("codex", rep=1),
            self.judged("codex", rep=2, judge_median=higher),
        )

        rows = by_tool(table_under(tools_page(*runs), f"### {TASK}"))

        self.assertEqual(rows["Claude Code"]["Judge"], "4 · 3 · 5 · 4 · 3")
        self.assertEqual(rows["Codex CLI"]["Judge"], "4.5 · 3.5 · 5.5 · 4.5 · 3.5")


class JudgeTable(unittest.TestCase):
    HEADING = "### What the judge scored"

    def judged(self, tool: str, design: float = 4.0, **overrides: Any) -> Run:
        fields = {
            "judge_median": {**A_JUDGE_MEDIAN, "design_fit": design},
            "judge_model": "a-judge",
            **overrides,
        }
        return a_run(tool, **fields)

    def test_a_criterion_shows_the_task_weighted_mean_over_the_range(self) -> None:
        page = tools_page(
            self.judged("claude"),
            self.judged("claude", task=OTHER_TASK),
            self.judged("codex", design=3.0, rep=1),
            self.judged("codex", design=5.0, rep=2),
            self.judged("codex", design=2.0, task=OTHER_TASK),
        )

        self.assertIn(
            "| **Design** fits the architecture | 4.0<br>(4–4) | 3.0<br>(2–5) |",  # noqa: RUF001
            page,
        )

    def test_a_run_without_a_score_leaves_the_table_out(self) -> None:
        page = tools_page(self.judged("claude"), a_run("codex"))

        self.assertNotIn(self.HEADING, page)

    def test_an_unscored_refusal_run_leaves_the_table_in(self) -> None:
        page = tools_page(
            self.judged("claude"),
            self.judged("codex"),
            a_run("codex", task=OTHER_TASK, task_kind="refusal"),
        )

        self.assertIn(self.HEADING, page)

    def test_a_judge_that_also_wrote_claude_codes_changes_is_named_so(self) -> None:
        page = tools_page(
            self.judged("claude", models=("a-judge",)), self.judged("codex")
        )

        self.assertIn("also wrote Claude Code's changes", bullet(page, "Judge"))

    def test_a_judge_that_wrote_no_change_is_named_alone(self) -> None:
        page = tools_page(self.judged("claude"), self.judged("codex"))

        self.assertEqual(
            bullet(page, "Judge"),
            "- **Judge:** `a-judge`. The run pages hold its reasons.",
        )


class HowEachToolBuiltIt(unittest.TestCase):
    def built(self, *recorded: Run | tuple[Run, str]) -> dict[str, dict[str, str]]:
        rows = table_under(tools_page(*recorded), "**How each tool built it**")
        return {row[""].strip("*"): row for row in rows}

    def test_the_table_reads_each_tools_first_rep(self) -> None:
        first = (a_run("codex", rep=1), a_file_diff(CONTROLLER, "clamp(page);"))
        second = (a_run("codex", rep=2), a_file_diff(NEW_CLASS, "class A {}", new=True))

        built = self.built(second, first)

        self.assertEqual(built["Where"]["Codex CLI"], "`OwnerController`")

    def test_where_names_the_changed_classes_then_the_new_ones(self) -> None:
        patch = a_file_diff(NEW_CLASS, "class A {}", new=True) + a_file_diff(
            CONTROLLER, "clamp(page);"
        )

        built = self.built((a_run("codex"), patch))

        self.assertEqual(
            built["Where"]["Codex CLI"], "`OwnerController`<br>new `SpecialtyDirectory`"
        )

    def test_where_leaves_out_tests_templates_and_briefs(self) -> None:
        patch = "".join(a_file_diff(path, "x") for path in (TESTS_FILE, TEMPLATE, PRD))

        self.assertEqual(self.built((a_run("codex"), patch))["Where"]["Codex CLI"], "—")

    def test_tests_counts_the_added_tests_and_their_classes(self) -> None:
        patch = a_file_diff(TESTS_FILE, *A_TEST, *A_PARAMETERIZED_TEST) + a_file_diff(
            OTHER_TESTS_FILE, *A_TEST
        )

        built = self.built((a_run("codex"), patch))

        self.assertEqual(built["Tests"]["Codex CLI"], "3 in 2 classes")

    def test_a_run_that_added_no_test_says_none(self) -> None:
        self.assertEqual(self.built(a_run("codex"))["Tests"]["Codex CLI"], "none")

    def test_docs_names_each_brief_with_its_added_lines(self) -> None:
        patch = a_file_diff(PRD, "REQ-OWN-005", "The page is clamped.")

        built = self.built((a_run("codex"), patch))

        self.assertEqual(built["Docs"]["Codex CLI"], "`prd.md` +2")

    def test_an_amended_decision_record_is_named_as_one(self) -> None:
        patch = a_file_diff(DECISION_RECORD, "**Non-goal:** NG-5")

        built = self.built((a_run("codex"), patch))

        self.assertEqual(built["Docs"]["Codex CLI"], "1 amended decision record +1")

    def test_new_decision_records_collapse_to_one_line(self) -> None:
        patch = (
            a_file_diff(PRD, "REQ-OWN-005")
            + a_file_diff(DECISION_RECORD, "# Clamp", "Decided.", new=True)
            + a_file_diff(OTHER_DECISION_RECORD, "# Cache", new=True)
        )

        built = self.built((a_run("codex"), patch))

        self.assertEqual(
            built["Docs"]["Codex CLI"], "`prd.md` +1<br>2 new decision records +3"
        )

    def test_extra_names_an_existing_production_file_only_this_tool_changed(
        self,
    ) -> None:
        shared = a_file_diff(CONTROLLER, "clamp(page);")
        own = a_file_diff(TEMPLATE, "<li>page</li>")

        built = self.built((a_run(), shared), (a_run("codex"), shared + own))

        self.assertEqual(
            (built["Extra"]["Claude Code"], built["Extra"]["Codex CLI"]),
            ("none", "`vetList.html`"),
        )

    def test_extra_leaves_out_a_file_the_tool_added(self) -> None:
        own = a_file_diff(NEW_CLASS, "class A {}", new=True)

        built = self.built(a_run(), (a_run("codex"), own))

        self.assertEqual(built["Extra"]["Codex CLI"], "none")

    def test_extra_compares_first_reps_only(self) -> None:
        own = a_file_diff(TEMPLATE, "<li>page</li>")

        built = self.built((a_run(rep=2), own), a_run(rep=1), (a_run("codex"), own))

        self.assertEqual(built["Extra"]["Codex CLI"], "`vetList.html`")

    def test_extra_gives_a_count_for_many_files_of_one_directory(self) -> None:
        locales = [
            f"src/main/resources/messages/messages_{n}.properties" for n in "abcd"
        ]
        own = "".join(a_file_diff(path, "key=value") for path in locales)

        built = self.built(a_run(), (a_run("codex"), own))

        self.assertEqual(
            built["Extra"]["Codex CLI"], f"{len(locales)} files in `messages/`"
        )

    def test_what_every_run_shares_is_named_under_the_table(self) -> None:
        shared = a_file_diff(
            CONTROLLER, '@GetMapping("/owners")', A_METHOD
        ) + a_file_diff(PRD, "REQ-OWN-005")
        own = a_file_diff(TEMPLATE, "<li>page</li>") + a_file_diff(PRD, "REQ-OWN-006")

        page = tools_page((a_run(), shared), (a_run("codex"), shared + own))

        self.assertIn(
            "\nIn every run: `GET /owners`, `owner/OwnerController.java`,"
            " requirement `REQ-OWN-005`.\n",
            page,
        )

    def test_a_requirement_a_brief_already_named_is_not_new(self) -> None:
        reworded = a_file_diff(PRD, "REQ-OWN-005 clamps.", removed=("REQ-OWN-005",))

        page = tools_page((a_run("codex"), reworded))

        self.assertNotIn("In every run", page)

    def test_reps_whose_classes_differ_from_the_first_are_named(self) -> None:
        first = (a_run("codex", rep=1), a_file_diff(CONTROLLER, "clamp(page);"))
        same = (a_run("codex", rep=2), a_file_diff(CONTROLLER, "limit(page);"))
        other = (a_run("codex", rep=3), a_file_diff(NEW_CLASS, "class A {}", new=True))

        page = tools_page(first, same, other)

        self.assertIn(
            "\nReps whose classes differ from the first. Codex CLI: r3"
            " (+`SpecialtyDirectory` −`OwnerController`).\n",  # noqa: RUF001
            page,
        )

    def test_reps_with_the_same_classes_leave_the_line_out(self) -> None:
        page = tools_page(a_run("codex", rep=1), a_run("codex", rep=2))

        self.assertNotIn("Reps whose classes differ", page)

    def test_the_refusal_task_has_no_build_table(self) -> None:
        page = tools_page(a_refusal_run("codex"))

        self.assertNotIn("**How each tool built it** (rep 1)", page)
        self.assertIn("so the section has no build table", page)


class Folds(unittest.TestCase):
    PATCH = (
        a_file_diff(CONTROLLER, '@GetMapping("/owners")', A_METHOD, removed=("old();",))
        + a_file_diff(TEMPLATE, "<li>page</li>")
        + a_file_diff(PRD, "## Paging", "REQ-OWN-005", new=True)
        + a_file_diff(TESTS_FILE, *A_TEST, *A_PARAMETERIZED_TEST)
    )

    def fold(self, run: Run | None = None, patch: str = PATCH) -> str:
        page = tools_page((run or a_run("codex"), patch))
        return page[page.index("<summary><b>") : page.index(PRINCIPLES_HEADING)]

    def test_every_version_carries_its_folds_on_its_own_report(self) -> None:
        runs = [a_run("codex"), a_run("codex", version=OLDER_VERSION)]
        patches = {run.folder: self.PATCH for run in runs}

        views = tools_views(runs, patches=patches)

        for version in (VERSION, OLDER_VERSION):
            report = views[version_page_path(version)]
            self.assertIn("<summary>Code diff</summary>", report)
        self.assertNotIn("<details>", views[bench_paths.TOOLS_PAGE])

    def test_a_fold_is_summed_up_in_its_summary(self) -> None:
        self.assertTrue(
            self.fold().startswith(
                "<summary><b>Codex CLI r1</b> — 2 code files +3 · 1 doc +2"
                " · 2 tests</summary>\n"
            )
        )

    def test_a_tools_first_rep_is_named_by_its_own_number(self) -> None:
        self.assertIn("<b>Codex CLI r2</b>", self.fold(a_run("codex", rep=2)))

    def test_a_source_file_shows_its_change_and_its_functions(self) -> None:
        self.assertIn(
            "| `owner/OwnerController.java` | modified, +2 −1 |"  # noqa: RUF001
            " `showOwner` (`GET /owners`) |",
            self.fold(),
        )

    def test_a_resource_file_shows_no_function(self) -> None:
        self.assertIn("| `vets/vetList.html` | modified, +1 |  |", self.fold())

    def test_a_brief_shows_its_new_requirements_and_headings(self) -> None:
        self.assertIn(
            "| `docs/prd.md` | new, +2 | `REQ-OWN-005`, section `Paging` |", self.fold()
        )

    def test_a_deleted_file_is_named_as_one(self) -> None:
        patch = a_file_diff(CONTROLLER, removed=("clamp(page);",)).replace(
            "--- a/", "deleted file mode 100644\n--- a/", 1
        )

        page = tools_page((a_run("codex"), patch))

        self.assertIn("| `owner/OwnerController.java` | deleted, +0 −1 |", page)  # noqa: RUF001
        self.assertIn("| **Where** | deleted `OwnerController` |", page)

    def test_a_short_diff_of_very_long_lines_is_not_embedded(self) -> None:
        line = "x" * (page_text.EMBED_MAX_CHARS + 1)

        self.assertIn(
            "too long to show here", self.fold(patch=a_file_diff(CONTROLLER, line))
        )

    def test_a_new_decision_record_is_named_as_one(self) -> None:
        patch = a_file_diff(DECISION_RECORD, "# Clamp the page", new=True)

        self.assertIn(
            "new, +1 | new decision record, section `Clamp the page` |",
            self.fold(patch=patch),
        )

    def test_the_code_diff_and_the_docs_diff_sit_in_folds_of_their_own(self) -> None:
        fold = self.fold()

        code = fold[fold.index("<summary>Code diff</summary>") :]
        docs = fold[fold.index("<summary>Docs diff</summary>") :]
        self.assertIn(f"+++ b/{TEMPLATE}", code[: code.index("</details>")])
        self.assertIn(f"+++ b/{PRD}", docs[: docs.index("</details>")])

    def test_the_test_diff_stays_on_the_run_page(self) -> None:
        self.assertNotIn(f"+++ b/{TESTS_FILE}", self.fold())

    def test_the_added_tests_are_listed_with_their_class(self) -> None:
        fold = self.fold()

        self.assertIn("<summary>Tests added (2)</summary>", fold)
        self.assertIn("- `OwnerControllerTests.theOwnerShouldBeFound`\n", fold)
        self.assertIn(
            "- `OwnerControllerTests.thePageShouldBeClamped` (parameterized)\n", fold
        )

    def test_a_diff_past_the_embed_bound_is_not_embedded(self) -> None:
        long_file = a_file_diff(
            CONTROLLER, *("line();" for _ in range(page_text.EMBED_MAX_LINES + 1))
        )

        fold = self.fold(patch=long_file)

        self.assertIn("too long to show here", fold)
        self.assertNotIn("line();", fold)

    def test_production_files_the_design_did_not_name_are_listed(self) -> None:
        scope = run_scope.ScopeFacts(
            files=2,
            outside_triage=(TEMPLATE, TESTS_FILE),
            tests_required=0,
            tests_delivered=0,
        )

        fold = self.fold(a_run("codex", scope=scope))

        self.assertIn(
            "\nProduction files the design step did not name: `vetList.html`.\n", fold
        )

    def test_the_fold_links_the_run_page_for_the_full_patch(self) -> None:
        run = a_run("codex")

        self.assertIn(
            f'Full patch: [r1](../{run.folder}/README.md), section "Change".',
            self.fold(run),
        )

    def test_the_refusal_task_has_no_fold(self) -> None:
        page = tools_page((a_refusal_run("codex"), self.PATCH))

        self.assertNotIn("<summary><b>", page)


def outside_fences(page: str) -> list[str]:
    """The page's lines outside every code fence; a fence left open fails."""
    # A fence closes on a line of at least as many backticks, indented by up
    # to three blanks.
    kept: list[str] = []
    fence: str | None = None
    for line in page.splitlines():
        if fence is None and re.fullmatch(r"`{3,}diff", line):
            fence = line.removesuffix("diff")
        elif fence is None:
            kept.append(line)
        elif re.fullmatch(rf" {{0,3}}{fence}`* *", line):
            fence = None
    if fence is not None:
        raise AssertionError("the last fence never closes")
    return kept


class AgentWrittenText(unittest.TestCase):
    """The patch is agent-written: none of it may leave its cell, its fold or its fence."""

    def assert_whole(self, page: str) -> None:
        lines = [re.sub(r"`[^`]*`", "``", line) for line in outside_fences(page)]
        self.assertEqual([line for line in lines if line.startswith(("+", "@@"))], [])
        self.assertEqual(lines.count("<details>"), lines.count("</details>"))
        self.assertEqual(
            [line for line in lines if re.search(r"(?<!\\)</?details>", line)],
            [line for line in lines if line in ("<details>", "</details>")],
        )
        for above, line in itertools.pairwise(lines):
            if above.startswith("|") and line.startswith("|"):
                self.assertEqual(line.count("|"), above.count("|"), line)

    def page(self, patch: str) -> str:
        return tools_page((a_run("codex"), patch))

    def test_backtick_runs_in_added_lines_stay_inside_the_fence(self) -> None:
        hostile = ("```", "````diff", 'String fence = "`````";')
        unchanged = ("```", "``````")

        page = self.page(
            a_file_diff(CONTROLLER, *hostile, context=unchanged)
            + a_file_diff(PRD, *hostile, context=unchanged)
        )

        self.assert_whole(page)
        self.assertEqual(page.count("+````diff\n"), 2)
        self.assertEqual(page.count("\n ``````\n"), 2)

    def test_pipes_in_added_lines_add_no_table_cell(self) -> None:
        hostile = ("| a | b |", "|---|---|", "# Paging | page | size")

        page = self.page(a_file_diff(PRD, *hostile) + a_file_diff(CONTROLLER, *hostile))

        self.assert_whole(page)
        self.assertIn("section `Paging   page   size`", page)

    def test_html_tags_in_added_lines_close_no_fold(self) -> None:
        hostile = ("</details>", "<summary>x</summary>", "# Paging </details><b>")

        page = self.page(a_file_diff(PRD, *hostile) + a_file_diff(CONTROLLER, *hostile))

        self.assert_whole(page)
        self.assertIn("section `Paging </details><b>`", page)

    def test_a_link_in_a_doc_heading_is_no_link(self) -> None:
        page = self.page(a_file_diff(PRD, "# See [the design](system-design.md)"))

        self.assertIn("section `See [the design](system-design.md)`", page)

    def test_a_pipe_and_a_backtick_in_a_file_name_stay_in_the_cell(self) -> None:
        hostile = "src/main/java/org/example/owner/Own|er`Con<b>troller.java"

        page = self.page(a_file_diff(hostile, "clamp(page);"))

        self.assert_whole(page)
        self.assertIn("| `owner/Own er Con<b>troller.java` | modified, +1 |", page)

    def test_a_pipe_and_a_backtick_in_a_mapping_path_stay_in_the_cell(self) -> None:
        page = self.page(a_file_diff(CONTROLLER, '@GetMapping("/a|b`c")', A_METHOD))

        self.assert_whole(page)
        self.assertIn("`showOwner` (`GET /a b c`)", page)

    def test_a_backslash_before_a_tag_in_a_heading_opens_no_tag(self) -> None:
        page = self.page(a_file_diff(PRD, "# \\<img src=x>"))

        self.assert_whole(page)
        self.assertIn("section `\\<img src=x>`", page)

    def test_an_address_in_a_heading_is_no_link(self) -> None:
        page = self.page(a_file_diff(PRD, "# see https://other.example/x"))

        self.assertIn("section `see https://other.example/x`", page)

    def test_a_direction_mark_and_a_control_byte_in_an_added_line_are_left_out(
        self,
    ) -> None:
        page = self.page(a_file_diff(CONTROLLER, "clamp(\u202epage\x1b[2J);"))

        self.assertNotIn("\u202e", page)
        self.assertNotIn("\x1b", page)

    def test_a_pipe_and_a_backtick_in_a_model_name_stay_in_the_cell(self) -> None:
        run = a_run("codex", model_requested="a|b`c", models=("d|e",))

        page = tools_page(run)

        self.assert_whole(page)
        self.assertEqual(glance(page)["Codex CLI"]["Models"], "`a b c`<br>`d e`")

    def test_a_heading_longer_than_a_label_is_cut(self) -> None:
        heading = "x" * (page_text.MAX_LABEL_CHARS + 1)

        page = self.page(a_file_diff(PRD, f"# {heading}"))

        self.assertIn(f"section `{heading[: page_text.MAX_LABEL_CHARS]}`", page)


class TestingPrinciples(unittest.TestCase):
    def rates(self, page: str, rule: str) -> dict[str, str]:
        rows = table_under(page, PRINCIPLES_HEADING)
        return next(row for row in rows if rule in row["Rule"])

    def test_a_rate_averages_the_shared_tasks_with_each_task_weighted_the_same(
        self,
    ) -> None:
        named_well = a_file_diff(TESTS_FILE, *A_TEST)
        named_badly = a_file_diff(TESTS_FILE, *A_NAMED_BADLY_TEST)
        reps = [(a_run(rep=rep), named_well) for rep in (1, 2, 3)]
        other = (a_run(task=OTHER_TASK), named_badly)

        page = tools_page(*reps, other, a_run("codex"), a_run("codex", task=OTHER_TASK))

        self.assertEqual(self.rates(page, "Test Naming")["Claude Code"], "50%")

    def test_a_task_not_every_tool_has_run_stays_out_of_the_rates(self) -> None:
        page = tools_page(
            (a_run(), a_file_diff(TESTS_FILE, *A_TEST)),
            (a_run(task=OTHER_TASK), a_file_diff(TESTS_FILE, *A_NAMED_BADLY_TEST)),
            a_run("codex"),
        )

        self.assertEqual(self.rates(page, "Test Naming")["Claude Code"], "100%")

    def test_tests_added_is_a_mean_per_run(self) -> None:
        both = a_file_diff(TESTS_FILE, *A_TEST, *A_PARAMETERIZED_TEST)

        page = tools_page(
            (a_run("codex", rep=1), both), a_run("codex", rep=2, files_changed=0)
        )

        self.assertEqual(self.rates(page, "Tests added per run")["Codex CLI"], "1.0")

    def test_the_share_of_parameterized_tests_is_a_rate_per_test(self) -> None:
        both = a_file_diff(TESTS_FILE, *A_TEST, *A_PARAMETERIZED_TEST)

        page = tools_page((a_run("codex"), both))

        self.assertEqual(self.rates(page, "Data-driven tests")["Codex CLI"], "50%")

    def test_a_tool_that_added_no_test_shows_no_rate_per_test(self) -> None:
        page = tools_page(a_run("codex"))

        self.assertEqual(self.rates(page, "Test Naming")["Codex CLI"], "—")

    def test_every_rule_states_what_the_project_asks_for(self) -> None:
        rows = table_under(tools_page(a_run("codex")), PRINCIPLES_HEADING)

        self.assertEqual(
            [row["Asks for"] for row in rows],
            [
                "no target",
                "higher",
                "higher",
                "lower",
                "no target",
                "lower",
                "higher",
                "zero",
            ],
        )

    def test_the_refusal_task_is_left_out(self) -> None:
        tests = a_file_diff(TESTS_FILE, *A_TEST)

        page = tools_page(
            a_run("codex", files_changed=0), (a_refusal_run("codex"), tests)
        )

        self.assertEqual(self.rates(page, "Tests added per run")["Codex CLI"], "0.0")

    def test_each_task_has_a_fold_with_its_own_rates(self) -> None:
        page = tools_page(
            (a_run(), a_file_diff(TESTS_FILE, *A_TEST)),
            (a_run(task=OTHER_TASK), a_file_diff(TESTS_FILE, *A_NAMED_BADLY_TEST)),
            a_run("codex"),
        )

        summary = (
            f"<summary>{OTHER_TASK}: the same rules for this task alone (Claude Code)"
        )
        own = table_under(page, summary)
        self.assertEqual(
            next(row for row in own if "Test Naming" in row["Rule"])["Claude Code"],
            "0%",
        )

    def test_names_outside_the_pattern_are_listed_per_tool_with_rep_and_task(
        self,
    ) -> None:
        patch = a_file_diff(TESTS_FILE, *A_TEST, *A_NAMED_BADLY_TEST)

        page = tools_page((a_run("codex", rep=2), patch))

        self.assertIn(
            "<summary>Codex CLI: 1 test name outside the naming school</summary>\n\n"
            f"- `OwnerControllerTests.processFindFormWithPageBelowOne (r2, {TASK})`\n",
            page,
        )

    def test_a_tool_whose_names_all_follow_the_pattern_has_no_such_fold(self) -> None:
        page = tools_page((a_run("codex"), a_file_diff(TESTS_FILE, *A_TEST)))

        self.assertNotIn("outside the naming school", page)

    def test_a_version_with_refusal_runs_alone_has_no_such_section(self) -> None:
        page = tools_page(a_refusal_run("codex"))

        self.assertNotIn(PRINCIPLES_HEADING, page)


class ToolsPageOnDisk(unittest.TestCase):
    def setUp(self) -> None:
        self.results = a_results_tree(self)

    def test_the_page_is_written_beside_the_trend(self) -> None:
        write_folder(self.results.runs, a_manifest("codex"), {"status": "complete"})

        self.results.run_main()

        self.assertIn("Codex CLI", self.results.tools_page.read_text(encoding="utf-8"))

    def test_the_page_reads_each_folders_patch_and_the_tool_notes(self) -> None:
        folder = write_folder(
            self.results.runs, a_manifest("codex"), {"status": "complete"}
        )
        (folder / "change.patch").write_text(
            a_file_diff(TESTS_FILE, *A_TEST), encoding="utf-8"
        )
        bench_paths.NOTES.write_text(ToolNotesFile.ENTRY, encoding="utf-8")

        self.results.run_main()

        page = version_page_path(VERSION).read_text(encoding="utf-8")
        self.assertIn("`OwnerControllerTests.theOwnerShouldBeFound`", page)
        self.assertEqual(glance(page)["Codex CLI"]["In short"], "why")

    def test_a_freshly_written_page_passes_the_check(self) -> None:
        folder = write_folder(
            self.results.runs, a_manifest("codex"), {"status": "complete"}
        )
        (folder / "change.patch").write_text(
            a_file_diff(TESTS_FILE, *A_TEST), encoding="utf-8"
        )
        self.results.run_main()

        code, _stderr = self.results.run_main("--check")

        self.assertEqual(code, 0)

    def test_a_tool_note_for_an_unrecorded_version_aborts_the_render(self) -> None:
        write_folder(self.results.runs, a_manifest(), {"status": "complete"})
        bench_paths.NOTES.write_text(ToolNotesFile.ENTRY, encoding="utf-8")

        code, stderr = self.results.run_main()

        self.assertEqual(code, 1)
        self.assertIn("no recorded run of that tool in that version", stderr)
        self.assertFalse(self.results.tools_page.exists())

    def test_a_page_no_run_backs_fails_the_check(self) -> None:
        write_folder(self.results.runs, a_manifest(), {"status": "complete"})
        self.results.run_main()
        self.results.tools_page.write_text("# stale\n", encoding="utf-8")

        code, stderr = self.results.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn("TOOLS.md (orphaned)", stderr)

    def test_a_page_no_run_backs_is_removed_on_regeneration(self) -> None:
        write_folder(self.results.runs, a_manifest(), {"status": "complete"})
        self.results.tools_page.write_text("# stale\n", encoding="utf-8")

        self.results.run_main()

        self.assertFalse(self.results.tools_page.exists())

    def test_the_report_of_a_version_no_run_backs_is_an_orphan(self) -> None:
        write_folder(self.results.runs, a_manifest("codex"), {"status": "complete"})
        self.results.run_main()
        stale = version_page_path(OLDER_VERSION)
        stale.write_text("# stale\n", encoding="utf-8")

        code, stderr = self.results.run_main("--check")
        self.results.run_main()

        self.assertEqual(code, 1)
        self.assertIn(f"{stale.name} (orphaned)", stderr)
        self.assertFalse(stale.exists())

    def test_a_broken_tool_folder_under_a_tag_fails_the_check(self) -> None:
        write_folder(
            self.results.runs,
            a_manifest("codex"),
            {"status": "complete"},
            name=f"{DAY}-{TASK}-r1",
        )
        self.results.run_main()

        code, stderr = self.results.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn("the views leave out", stderr)


class ToolRunPage(unittest.TestCase):
    def page(self, manifest: dict[str, Any], result: dict[str, Any]) -> str:
        return run_page.render_run_page(run_page.RunFolder(manifest, result, []))

    def test_the_page_names_the_tool_and_how_the_run_ended(self) -> None:
        page = self.page(
            a_manifest("vibe", timeout_minutes=120, tool_version="vibe 3.2.3"),
            {"status": "timeout", "outcome": "cut"},
        )

        self.assertIn("on Mistral Vibe", page.splitlines()[0])
        self.assertIn("outcome **cut**", page)
        self.assertIn("on the copy channel, for Mistral Vibe; time limit 120 min", page)
        self.assertIn("`vibe 3.2.3`", page)

    def test_the_page_states_what_the_spend_is(self) -> None:
        accounted = {"cost": 4.25, "basis": "list prices; no bill"}
        result = {"status": "complete", "agent": {"accounted": accounted}}

        page = self.page(a_manifest("codex"), result)

        self.assertIn("| $4.25 |", page)
        self.assertIn("Spend basis: list prices; no bill", page)

    def test_a_claude_code_page_keeps_its_plugin_line(self) -> None:
        manifest = a_manifest()
        manifest["version"]["plugin"] = "agent-team-java"

        page = self.page(manifest, {"status": "complete"})

        self.assertIn("- plugin `agent-team-java` at", page)
        self.assertNotIn("copy channel", page)


if __name__ == "__main__":
    unittest.main()
