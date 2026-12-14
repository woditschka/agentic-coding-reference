"""Unit suite for the runs on Codex CLI and Mistral Vibe in the derived views:
the folder name and the manifest's tool, the duplicate key, how a run ended,
the tools page, and the trend that stays with Claude Code."""

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

import summarize
from summarize import Run, render_tools, run_outcome, trend_views

VERSION = "v9.9.9"
DAY = "2026-08-04"
TASK = "visit-edit"
STARTED = "2026-08-04T10:00:00+00:00"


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


class RunsDir(unittest.TestCase):
    """A temp results tree the loader and the views read in place of the recorded one."""

    def setUp(self) -> None:
        results = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, results, ignore_errors=True)
        self.runs_dir = results / "runs"
        self.runs_dir.mkdir()
        self.tools_page = results / "TOOLS.md"
        for name, path in (
            ("RUNS_DIR", self.runs_dir),
            ("EVALS", results.parent),
            ("TREND", results / "TREND.md"),
            ("TREND_DEV", results / "TREND-dev.md"),
            ("TREND_DATA", results / "trend-data.json"),
            ("TOOLS_PAGE", self.tools_page),
            ("NOTES", results / "notes.toml"),
        ):
            self.addCleanup(setattr, summarize, name, getattr(summarize, name))
            setattr(summarize, name, path)

    def scan(self) -> tuple[list[Run], dict[str, str]]:
        with redirect_stderr(io.StringIO()):
            runs, unloaded = summarize.scan_runs()
        return runs, {Path(u.folder).name: u.reason for u in unloaded}

    def run_main(self, *flags: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with redirect_stderr(stderr), redirect_stdout(io.StringIO()):
            code = summarize.main(["summarize", *flags])
        return code, stderr.getvalue()


class FolderNameCarriesTheTool(RunsDir):
    RESULT: dict[str, Any] = {"status": "complete"}  # noqa: RUF012

    def test_a_folder_named_for_its_manifests_tool_loads(self) -> None:
        write_folder(self.runs_dir, a_manifest("codex"), self.RESULT)

        runs, unloaded = self.scan()

        self.assertEqual([r.tool for r in runs], ["codex"])
        self.assertEqual(unloaded, {})

    def test_a_manifest_without_a_tool_is_a_claude_code_run(self) -> None:
        write_folder(self.runs_dir, a_manifest(), self.RESULT)

        runs, _unloaded = self.scan()

        self.assertEqual([r.tool for r in runs], ["claude"])

    def test_a_tool_run_in_a_folder_named_without_the_tool_is_refused(self) -> None:
        folder = write_folder(
            self.runs_dir, a_manifest("codex"), self.RESULT, name=f"{DAY}-{TASK}-r1"
        )

        runs, unloaded = self.scan()

        self.assertEqual(runs, [])
        self.assertIn("folder name is not", unloaded[folder.name])

    def test_a_claude_code_run_in_a_folder_named_for_a_tool_is_refused(self) -> None:
        folder = write_folder(
            self.runs_dir, a_manifest(), self.RESULT, name=f"{DAY}-{TASK}-vibe-r1"
        )

        _runs, unloaded = self.scan()

        self.assertIn("folder name is not", unloaded[folder.name])

    def test_a_folder_named_for_another_tool_than_its_manifest_is_refused(self) -> None:
        folder = write_folder(
            self.runs_dir,
            a_manifest("codex"),
            self.RESULT,
            name=f"{DAY}-{TASK}-vibe-r1",
        )

        _runs, unloaded = self.scan()

        self.assertIn("folder name is not", unloaded[folder.name])

    def test_an_unknown_tool_is_refused(self) -> None:
        folder = write_folder(self.runs_dir, a_manifest("cursor"), self.RESULT)

        _runs, unloaded = self.scan()

        self.assertIn("unknown tool", unloaded[folder.name])

    def test_a_tool_run_under_a_dev_label_is_refused(self) -> None:
        manifest = a_manifest("codex")
        manifest["version"] = {"label": "dev-abc", "kind": "dev"}
        folder = write_folder(self.runs_dir, manifest, self.RESULT)

        _runs, unloaded = self.scan()

        self.assertEqual(unloaded[folder.name], "a codex run under a dev label")

    def test_the_same_repetition_on_two_tools_is_no_duplicate(self) -> None:
        for tool in (None, "codex", "vibe"):
            write_folder(self.runs_dir, a_manifest(tool), self.RESULT)

        runs, unloaded = self.scan()

        self.assertEqual(sorted(r.tool for r in runs), ["claude", "codex", "vibe"])
        self.assertEqual(unloaded, {})

    def test_a_second_folder_for_one_tools_repetition_is_a_duplicate(self) -> None:
        write_folder(self.runs_dir, a_manifest("codex"), self.RESULT)
        manifest = a_manifest("codex")
        copy = write_folder(
            self.runs_dir, manifest, self.RESULT, name=f"2026-08-05-{TASK}-codex-r1"
        )

        runs, unloaded = self.scan()

        self.assertEqual(len(runs), 1)
        self.assertIn("duplicate of", unloaded[copy.name])


class HowARunEnded(unittest.TestCase):
    def test_a_complete_slice_is_finished(self) -> None:
        self.assertEqual(run_outcome("complete", "feature-complete"), "finished")

    def test_a_standing_halt_is_paused(self) -> None:
        self.assertEqual(run_outcome("complete", "halt-standing"), "paused")

    def test_a_block_that_is_no_standing_halt_is_not_paused(self) -> None:
        for rule in ("consultation-invalid", "layout-invalid", "missing-req-id"):
            with self.subTest(rule=rule):
                self.assertEqual(run_outcome("complete", rule), "open")

    def test_a_dispatch_still_owed_is_open(self) -> None:
        self.assertEqual(run_outcome("complete", "truncation-continue"), "open")

    def test_a_session_that_broke_is_open(self) -> None:
        self.assertEqual(run_outcome("agent-error", "truncation-continue"), "open")

    def test_a_session_a_limit_ended_is_cut_whatever_the_router_answers(self) -> None:
        self.assertEqual(run_outcome("timeout", "feature-complete"), "cut")
        self.assertEqual(run_outcome("timeout", None), "cut")

    def test_a_record_without_the_routers_rule_cannot_tell(self) -> None:
        self.assertIsNone(run_outcome("complete", None))


class OutcomeOnTheLoadedRun(RunsDir):
    def test_the_results_own_word_is_kept(self) -> None:
        write_folder(
            self.runs_dir, a_manifest("vibe"), {"status": "timeout", "outcome": "cut"}
        )

        runs, _unloaded = self.scan()

        self.assertEqual(runs[0].outcome, "cut")

    def test_a_word_the_reader_does_not_know_is_read_from_the_facts(self) -> None:
        write_folder(
            self.runs_dir, a_manifest("vibe"), {"status": "timeout", "outcome": "fine"}
        )

        runs, _unloaded = self.scan()

        self.assertEqual(runs[0].outcome, "cut")

    def test_a_claude_code_run_recorded_before_the_router_rule_has_no_outcome(
        self,
    ) -> None:
        write_folder(self.runs_dir, a_manifest(), {"status": "complete"})

        runs, _unloaded = self.scan()

        self.assertIsNone(runs[0].outcome)

    def test_a_run_that_recorded_the_router_rule_is_read_from_it(self) -> None:
        result = {"status": "complete", "pipeline": {"route_rule": "halt-standing"}}
        write_folder(self.runs_dir, a_manifest(), result)

        runs, _unloaded = self.scan()

        self.assertEqual(
            (runs[0].outcome, runs[0].route_rule), ("paused", "halt-standing")
        )

    def test_a_long_rule_is_cut_to_a_label(self) -> None:
        folder = write_folder(
            self.runs_dir, a_manifest("codex"), {"status": "complete"}
        )
        (folder / "handoff.jsonl").write_text(
            json.dumps({"type": "route-decision", "rule": "x" * 5000}) + "\n",
            encoding="utf-8",
        )

        runs, _unloaded = self.scan()

        self.assertEqual(len(runs[0].closing_rule or ""), summarize.MAX_LABEL_CHARS)

    def test_the_closing_rule_is_the_ledgers_last_routing_decision(self) -> None:
        folder = write_folder(
            self.runs_dir, a_manifest("codex"), {"status": "complete"}
        )
        records = [
            {"type": "route-decision", "rule": "design-approved"},
            {"type": "build-pass"},
            {"type": "route-decision", "rule": "feature-complete"},
        ]
        (folder / "handoff.jsonl").write_text(
            "\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8"
        )

        runs, _unloaded = self.scan()

        self.assertEqual(runs[0].closing_rule, "feature-complete")


def a_run(tool: str = "claude", **overrides: Any) -> Run:
    fields: dict[str, Any] = {
        "folder": f"runs/{VERSION}/{DAY}-{TASK}-r1",
        "rep": 1,
        "epoch": "e" * 40,
        "sut_repo": "owner/sut",
        "sut_branch": "main",
        "version": VERSION,
        "model_requested": "a-model",
        "task": TASK,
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
        "route_rule": "feature-complete",
        "closing_rule": "feature-complete",
    }
    return Run(**{**fields, **overrides})


def task_rows(page: str) -> list[str]:
    """The data rows of the page's tables."""
    return [
        line
        for line in page.splitlines()
        if line.startswith("| ") and not line.startswith("| Tool ")
    ]


class TrendStaysWithClaudeCode(unittest.TestCase):
    CLAUDE = a_run()
    CODEX = a_run(
        "codex", folder=f"runs/{VERSION}/{DAY}-{TASK}-codex-r1", accounted_cost=77.77
    )

    def test_a_run_on_another_tool_is_absent_from_the_trend(self) -> None:
        with_tool = trend_views([self.CLAUDE, self.CODEX])
        without = trend_views([self.CLAUDE])

        self.assertEqual(with_tool[summarize.TREND], without[summarize.TREND])

    def test_a_run_on_another_tool_is_absent_from_the_trend_data(self) -> None:
        data = json.loads(trend_views([self.CLAUDE, self.CODEX])[summarize.TREND_DATA])

        self.assertEqual(
            [rep["run_folder"] for rep in data["reps"]], [self.CLAUDE.folder]
        )

    def test_only_runs_on_other_tools_leave_an_empty_trend(self) -> None:
        views = trend_views([self.CODEX])

        self.assertIn("No runs recorded yet.", views[summarize.TREND])

    def test_the_series_the_runner_reads_holds_claude_code_alone(self) -> None:
        self.assertEqual(
            summarize.claude_runs([self.CLAUDE, self.CODEX]), [self.CLAUDE]
        )


def cells(row: str) -> list[str]:
    """The cells of one table row."""
    return [cell.strip() for cell in row.strip("|").split("|")]


class ToolsPage(unittest.TestCase):
    def row(self, run: Run) -> dict[str, str]:
        page = render_tools([run]) or ""
        head = next(line for line in page.splitlines() if line.startswith("| Tool "))
        return dict(zip(cells(head), cells(task_rows(page)[0]), strict=True))

    def test_no_run_on_another_tool_means_no_page(self) -> None:
        self.assertIsNone(render_tools([a_run()]))
        self.assertNotIn(summarize.TOOLS_PAGE, trend_views([a_run()]))

    def test_a_task_has_one_row_per_run_grouped_by_tool_in_a_fixed_order(self) -> None:
        runs = [a_run("vibe"), a_run(rep=2), a_run("codex"), a_run(rep=1)]

        rows = [cells(row)[:2] for row in task_rows(render_tools(runs) or "")]

        self.assertEqual(
            [row[0] for row in rows],
            ["Claude Code", "Claude Code", "Codex CLI", "Mistral Vibe"],
        )
        self.assertTrue(rows[0][1].startswith("[r1]") and rows[1][1].startswith("[r2]"))

    def test_a_version_without_a_run_on_another_tool_is_left_out(self) -> None:
        page = render_tools([a_run(version="v1.0.0"), a_run("codex")]) or ""

        self.assertNotIn("v1.0.0", page)
        self.assertIn(f"## {VERSION}", page)

    def test_the_newest_version_comes_first(self) -> None:
        runs = [a_run("codex", version="v0.6.5"), a_run("codex", version="v0.10.0")]

        page = render_tools(runs) or ""

        self.assertLess(page.index("## v0.10.0"), page.index("## v0.6.5"))

    def test_a_run_shows_its_held_out_test_and_its_suite(self) -> None:
        row = self.row(a_run("codex", oracle_ok=True, suite_green=False))

        self.assertEqual((row["Held-out test"], row["Suite"]), ("✔", "✘"))

    def test_a_run_that_was_not_measured_shows_no_verdict(self) -> None:
        row = self.row(a_run("vibe", oracle_ok=None, suite_green=None))

        self.assertEqual((row["Held-out test"], row["Suite"]), ("?", "?"))

    def test_a_cut_run_reads_cut_beside_what_its_ledger_last_recorded(self) -> None:
        run = a_run(
            "vibe",
            outcome="cut",
            route_rule="truncation-continue",
            closing_rule="design-approved",
        )

        row = self.row(run)

        self.assertEqual(
            (row["Outcome"], row["Router rule"], row["Last decision"]),
            ("cut", "`truncation-continue`", "`design-approved`"),
        )

    def test_a_finished_run_the_root_never_closed_shows_its_last_decision(self) -> None:
        row = self.row(a_run("vibe", closing_rule="grade"))

        self.assertEqual(
            (row["Outcome"], row["Last decision"]), ("finished", "`grade`")
        )

    def test_a_run_without_a_recorded_decision_or_outcome_shows_the_absent_mark(
        self,
    ) -> None:
        row = self.row(a_run("codex", outcome=None, route_rule=None, closing_rule=None))

        self.assertEqual(
            (row["Outcome"], row["Router rule"], row["Last decision"]), ("—", "—", "—")
        )

    def test_a_refusal_run_ties_its_outcome_to_its_own_source_changes(self) -> None:
        declined = a_run(
            "vibe", task_kind="refusal", oracle_ok=None, src_files_changed=0, rep=1
        )
        built = a_run(
            "vibe",
            task_kind="refusal",
            oracle_ok=None,
            src_files_changed=3,
            rep=2,
            outcome="paused",
            route_rule="halt-standing",
        )

        rows = [cells(row) for row in task_rows(render_tools([declined, built]) or "")]

        self.assertEqual(
            [(row[3], row[5], row[6]) for row in rows],
            [("—", "0", "finished"), ("—", "3", "paused")],
        )

    def test_cost_is_the_priced_tokens(self) -> None:
        self.assertEqual(
            self.row(a_run("codex", accounted_cost=3.741))["Cost"], "$3.74"
        )

    def test_a_self_report_standing_in_is_marked(self) -> None:
        row = self.row(a_run("codex", accounted_cost=None, cost=2.5))

        self.assertEqual(row["Cost"], "$2.50 †")

    def test_a_run_without_a_price_shows_no_zero(self) -> None:
        self.assertEqual(self.row(a_run("vibe", accounted_cost=None))["Cost"], "?")

    def test_every_run_is_linked_to_its_folder(self) -> None:
        folder = f"runs/{VERSION}/{DAY}-{TASK}-codex-r2"

        row = self.row(a_run("codex", rep=2, folder=folder))

        self.assertEqual(row["Run"], f"[r2]({folder}/README.md)")

    def test_a_run_names_its_own_root_model(self) -> None:
        self.assertEqual(
            self.row(a_run("codex", model_requested="a-pin"))["Root model"], "`a-pin`"
        )

    def test_the_page_opens_with_what_it_does_not_compare(self) -> None:
        page = render_tools([a_run("codex")]) or ""

        self.assertLess(page.index("It ranks no tool."), page.index(f"## {VERSION}"))

    def test_what_each_tool_ran_under_is_stated_per_version(self) -> None:
        run = a_run("vibe", tool_version="vibe 3.2.3", time_limit=120)

        page = render_tools([run]) or ""

        self.assertIn("- **Mistral Vibe:** `vibe 3.2.3`, time limit 120 min", page)

    def test_a_rule_cannot_break_the_table(self) -> None:
        hostile = "a|b\n# c`d"
        page = (
            render_tools([a_run("vibe", closing_rule=hostile, route_rule=hostile)])
            or ""
        )

        self.assertEqual(len(task_rows(page)), 1)
        self.assertEqual(task_rows(page)[0].count("|"), 12)


class ToolsPageOnDisk(RunsDir):
    def test_the_page_is_written_beside_the_trend(self) -> None:
        write_folder(self.runs_dir, a_manifest("codex"), {"status": "complete"})

        self.run_main()

        self.assertIn("Codex CLI", self.tools_page.read_text(encoding="utf-8"))

    def test_a_page_no_run_backs_fails_the_check(self) -> None:
        write_folder(self.runs_dir, a_manifest(), {"status": "complete"})
        self.run_main()
        self.tools_page.write_text("# stale\n", encoding="utf-8")

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn("TOOLS.md (orphaned)", stderr)

    def test_a_page_no_run_backs_is_removed_on_regeneration(self) -> None:
        write_folder(self.runs_dir, a_manifest(), {"status": "complete"})
        self.tools_page.write_text("# stale\n", encoding="utf-8")

        self.run_main()

        self.assertFalse(self.tools_page.exists())

    def test_a_broken_tool_folder_under_a_tag_fails_the_check(self) -> None:
        write_folder(
            self.runs_dir,
            a_manifest("codex"),
            {"status": "complete"},
            name=f"{DAY}-{TASK}-r1",
        )
        self.run_main()

        code, stderr = self.run_main("--check")

        self.assertEqual(code, 1)
        self.assertIn("the views leave out", stderr)


class ToolRunPage(unittest.TestCase):
    def page(self, manifest: dict[str, Any], result: dict[str, Any]) -> str:
        return summarize.render_run_page(summarize.RunFolder(manifest, result, []))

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
