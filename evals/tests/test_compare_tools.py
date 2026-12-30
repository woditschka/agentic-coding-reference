"""The tool comparison: what is owed, in which order, at what price, and when it stops."""

import fcntl
import io
import json
import shutil
import signal
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import compare_tools
import run_codex
import run_eval
import run_vibe
from compare_tools import (
    Cell,
    Runner,
    Typical,
    cell_command,
    owed_cells,
    plan_lines,
    read_record,
    root_model,
    run_cells,
    typical_cells,
)

from tests.folders import a_folder

A_VERSION = "v0.1.0"
A_TASK = "widget-edit"
ANOTHER_TASK = "widget-list"
A_REFUSAL = "widget-cancel"
A_BASE = "0" * 40
ANOTHER_BASE = "1" * 40
A_RECORDED_MODEL = "a-recorded-model"
A_PINNED_MODEL = "a-pinned-model"
A_COMMITTER = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
CLAUDE = Cell("claude", A_TASK)
CODEX = Cell("codex", A_TASK)
VIBE = Cell("vibe", A_TASK)


def a_run(**overrides: Any) -> Any:
    """A recorded run as the estimate reads it: one hour for four dollars."""
    fields: dict[str, Any] = {
        "tool": CODEX.tool,
        "task": CODEX.task,
        "version": A_VERSION,
        "wall": 3600.0,
        "accounted_cost": 4.0,
        "cost": None,
        "judge_cost": None,
        "judge_median": None,
        "task_kind": "feature",
    }
    return SimpleNamespace(**{**fields, **overrides})


class VersionFolder:
    """A version's results folder, filled the way the runners fill it."""

    def __init__(self, runs: Path) -> None:
        self.runs = runs
        self.path = runs / A_VERSION

    def add(self, cell: Cell, rep: int = 1, **recorded: Any) -> Path:
        """Record a run; `status=None` leaves it without a result."""
        folder = self.path / f"2026-01-01-{cell.task}-{cell.tool}-r{rep}"
        folder.mkdir(parents=True)
        manifest: dict[str, Any] = {
            "task": {"id": cell.task},
            "timeout_minutes": recorded.get("limit", 120),
            "sut": {"sha": recorded.get("base", A_BASE)},
        }
        if cell.tool != "claude":
            manifest["tool"] = cell.tool
        if "model" in recorded:
            manifest["model_requested"] = recorded["model"]
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        status = recorded.get("status", "complete")
        if status is not None:
            result = json.dumps({"status": status})
            (folder / "result.json").write_text(result, encoding="utf-8")
        return folder


def a_version_folder(test: unittest.TestCase) -> VersionFolder:
    """Return the folder of a version without a run; it is not on disk yet."""
    return VersionFolder(a_folder(test))


class ReadRecord(unittest.TestCase):
    def setUp(self) -> None:
        self.version = a_version_folder(self)

    def test_finished_runs_are_counted_per_cell(self) -> None:
        self.version.add(CODEX, 1)
        self.version.add(CODEX, 2)
        self.version.add(VIBE)

        finished = read_record(self.version.path).finished

        self.assertEqual((finished[CODEX], finished[VIBE]), (2, 1))

    def test_a_folder_without_a_result_is_an_interrupted_run(self) -> None:
        folder = self.version.add(CODEX, status=None)

        record = read_record(self.version.path)

        self.assertEqual(record.interrupted, [folder])
        self.assertEqual(record.finished[CODEX], 0)

    def test_a_result_cut_off_while_written_is_an_interrupted_run(self) -> None:
        folder = self.version.add(CODEX)
        (folder / "result.json").write_text('{"status": "comp', encoding="utf-8")

        self.assertEqual(read_record(self.version.path).interrupted, [folder])

    def test_a_manifest_without_a_tool_is_a_claude_code_run(self) -> None:
        self.version.add(CLAUDE)

        self.assertEqual(read_record(self.version.path).finished[CLAUDE], 1)

    def test_the_root_model_of_a_tools_runs_is_kept(self) -> None:
        self.version.add(VIBE, model=A_RECORDED_MODEL)

        self.assertEqual(
            read_record(self.version.path).models, {"vibe": {A_RECORDED_MODEL}}
        )

    def test_a_version_without_a_folder_has_no_runs(self) -> None:
        self.assertFalse(read_record(self.version.path).finished)


class OwedCells(unittest.TestCase):
    def test_each_tool_takes_every_task_before_the_next_rep(self) -> None:
        owed = owed_cells({}, ["codex"], [A_TASK, ANOTHER_TASK], reps=2)

        self.assertEqual(
            [cell.task for cell in owed], [A_TASK, ANOTHER_TASK, A_TASK, ANOTHER_TASK]
        )

    def test_finished_runs_are_not_owed_again(self) -> None:
        owed = owed_cells({CODEX: 2}, ["codex", "vibe"], [A_TASK], reps=3)

        self.assertEqual(owed, [CODEX, VIBE, VIBE, VIBE])

    def test_more_runs_than_asked_for_owe_nothing(self) -> None:
        self.assertEqual(owed_cells({CODEX: 4}, ["codex"], [A_TASK], reps=3), [])


class CellCommand(unittest.TestCase):
    def parsed(self, tool: str) -> Any:
        """The cell's options as the tool's own runner reads them."""
        command = cell_command(Cell(tool, A_TASK), A_VERSION, limit=45)
        runner = {"claude": run_eval, "codex": run_codex, "vibe": run_vibe}[tool]
        with mock.patch.object(sys, "argv", command[2:]):
            parsed = runner._parse_args()
        return parsed[1] if isinstance(parsed, tuple) else parsed

    def test_the_claude_code_runner_accepts_the_command(self) -> None:
        args = self.parsed("claude")

        self.assertEqual((args.version, args.task), ([A_VERSION], [A_TASK]))
        self.assertEqual((args.reps, args.timeout_minutes), (1, 45))
        self.assertTrue(args.offline)

    def test_the_other_runners_accept_the_command(self) -> None:
        for tool in ("codex", "vibe"):
            with self.subTest(tool=tool):
                args = self.parsed(tool)

                self.assertEqual((args.version, args.task), (A_VERSION, A_TASK))
                self.assertEqual(args.time_limit_minutes, 45)

    def test_a_named_root_model_reaches_the_other_runners(self) -> None:
        for tool, runner in (("codex", run_codex), ("vibe", run_vibe)):
            with self.subTest(tool=tool):
                command = cell_command(
                    Cell(tool, A_TASK), A_VERSION, 45, A_RECORDED_MODEL
                )
                with mock.patch.object(sys, "argv", command[2:]):
                    args = runner._parse_args()

                self.assertEqual(args.model, A_RECORDED_MODEL)


class RootModel(unittest.TestCase):
    def test_a_tool_keeps_the_model_of_its_recorded_runs(self) -> None:
        recorded = {"vibe": {A_RECORDED_MODEL}}

        self.assertEqual(root_model("vibe", A_VERSION, recorded), A_RECORDED_MODEL)

    def test_recorded_runs_of_a_tool_on_two_models_are_refused(self) -> None:
        recorded = {"vibe": {A_RECORDED_MODEL, A_PINNED_MODEL}}

        with self.assertRaisesRegex(RuntimeError, "more than one root model"):
            root_model("vibe", A_VERSION, recorded)

    def test_the_other_tools_without_a_recorded_run_name_no_model(self) -> None:
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                self.assertIsNone(root_model(tool, A_VERSION, {}))


class VersionAgentPin(unittest.TestCase):
    """A repository whose one tagged version pins a model in its Vibe agent file."""

    def setUp(self) -> None:
        self.repo = a_folder(self)
        agent = self.repo / compare_tools.VIBE_AGENT_FILE
        agent.parent.mkdir(parents=True)
        agent.write_text(f'active_model = "{A_PINNED_MODEL}"\n', encoding="utf-8")
        for step in (
            ["init", "-q"],
            ["add", "-A"],
            [*A_COMMITTER, "commit", "-q", "-m", "a version"],
            ["tag", A_VERSION],
        ):
            subprocess.run(["git", "-C", str(self.repo), *step], check=True)
        patcher = mock.patch.object(compare_tools, "REPO", self.repo)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_vibe_run_without_a_recorded_one_takes_the_versions_agent_pin(
        self,
    ) -> None:
        self.assertEqual(root_model("vibe", A_VERSION, {}), A_PINNED_MODEL)

    def test_a_version_that_shows_no_pin_leaves_the_runners_own_model(self) -> None:
        self.assertIsNone(root_model("vibe", "v9.9.9", {}))


class Plan(unittest.TestCase):
    def test_the_newest_recorded_version_gives_the_estimate(self) -> None:
        runs = [a_run(version="v0.9.0", accounted_cost=9.0), a_run(version="v0.10.0")]

        self.assertEqual(typical_cells(runs), {CODEX: Typical(4.0, 60.0)})

    def test_a_local_dev_run_gives_no_estimate(self) -> None:
        runs = [a_run(version="dev-ffffffff", accounted_cost=9.0), a_run()]

        self.assertEqual(typical_cells(runs), {CODEX: Typical(4.0, 60.0)})

    def test_the_plan_totals_cost_time_and_judge(self) -> None:
        lines = plan_lines([CODEX, CODEX], {CODEX: Typical(4.0, 75.0)}, 1.0, {})

        self.assertEqual(
            lines[-1], "Total: 2 run(s), about $8 and 2h30m, then the judge, about $1"
        )

    def test_a_cell_without_a_record_is_named_as_such(self) -> None:
        lines = plan_lines([CODEX, VIBE], {CODEX: Typical(4.0, 60.0)}, 0.0, {})

        self.assertIn("1 without a record", lines[1])

    def test_the_plan_names_the_root_model_of_each_other_tool(self) -> None:
        lines = plan_lines([CODEX, VIBE, CLAUDE], {}, 0.0, {"vibe": A_PINNED_MODEL})

        self.assertIn(f"root model: {compare_tools.OWN_MODEL}", lines[0])
        self.assertIn(f"root model: {A_PINNED_MODEL}", lines[1])
        self.assertNotIn("root model", lines[2])


class StubRunner(Runner):
    """Records each command and lets the test stand in for the paid run."""

    def __init__(self, run: Any) -> None:
        super().__init__()
        self.commands: list[list[str]] = []
        self._run = run

    def __call__(self, command: list[str]) -> int:
        self.commands.append(command)
        self._run(command)
        return 0


class StopRequests(unittest.TestCase):
    """The real runner on a harmless child process."""

    WAITS = (
        "import signal, sys, time;"
        "signal.signal(signal.SIGINT, lambda *_: sys.exit(5));"
        "time.sleep(30)"
    )

    def test_one_request_lets_the_command_finish(self) -> None:
        runner = Runner()
        with mock.patch.object(compare_tools, "_tell"):
            runner.stop(signal.SIGINT, None)

        self.assertEqual(runner([sys.executable, "-c", "raise SystemExit(7)"]), 7)
        self.assertTrue(runner.stopping)

    def test_a_second_request_interrupts_the_command(self) -> None:
        runner = Runner()
        previous = signal.signal(signal.SIGALRM, runner.stop)
        self.addCleanup(signal.signal, signal.SIGALRM, previous)
        self.addCleanup(signal.setitimer, signal.ITIMER_REAL, 0)
        with mock.patch.object(compare_tools, "_tell"):
            signal.setitimer(signal.ITIMER_REAL, 0.5, 0.5)
            code = runner([sys.executable, "-c", self.WAITS])

        self.assertEqual(code, 5)


class RunCells(unittest.TestCase):
    def setUp(self) -> None:
        self.version = a_version_folder(self)

    def run_cells(
        self, *results: str | None, stop_in: int | None = None
    ) -> tuple[int, int]:
        """Run one cell per status, None recording no run; return the code and the launches."""

        def run(_command: list[str]) -> None:
            rep = len(runner.commands)
            if status := results[rep - 1]:
                self.version.add(CODEX, rep, status=status)
            runner.stopping = rep == stop_in

        runner = StubRunner(run)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = run_cells([CODEX] * len(results), self.version.path, {}, runner)
        return code, len(runner.commands)

    def test_a_stop_request_ends_the_comparison_after_the_run(self) -> None:
        outcome = self.run_cells("complete", "complete", stop_in=1)

        self.assertEqual(outcome, (compare_tools.STOPPED, 1))

    def test_a_tool_keeps_the_time_limit_of_its_recorded_runs(self) -> None:
        self.version.add(CODEX, 1, limit=60)
        runner = StubRunner(lambda _command: self.version.add(CODEX, 2))

        with redirect_stdout(io.StringIO()):
            run_cells([CODEX], self.version.path, {}, runner)

        self.assertEqual(runner.commands[0][-1], "60")

    def test_a_tool_keeps_the_root_model_of_its_recorded_runs(self) -> None:
        self.version.add(CODEX, 1, model=A_RECORDED_MODEL)
        runner = StubRunner(lambda _command: self.version.add(CODEX, 2))

        with redirect_stdout(io.StringIO()):
            run_cells([CODEX], self.version.path, {}, runner)

        named = runner.commands[0].index("--model")
        self.assertEqual(runner.commands[0][named + 1], A_RECORDED_MODEL)

    def test_every_owed_cell_is_launched_once(self) -> None:
        self.assertEqual(self.run_cells("complete", "complete"), (0, 2))

    def test_a_run_that_records_no_result_stops_the_comparison(self) -> None:
        self.assertEqual(self.run_cells("complete", None, "complete"), (1, 2))

    def test_a_run_cut_at_the_time_limit_does_not_stop_the_comparison(self) -> None:
        self.assertEqual(self.run_cells("timeout", "complete"), (0, 2))

    def test_a_broken_run_stops_the_comparison(self) -> None:
        for status in ("error", "agent-error"):
            with self.subTest(status=status):
                shutil.rmtree(self.version.path, ignore_errors=True)
                self.assertEqual(self.run_cells(status, "complete"), (1, 1))


class Main(unittest.TestCase):
    def setUp(self) -> None:
        self.version = a_version_folder(self)
        self.runner = StubRunner(self.run_one)
        self.commands = self.runner.commands
        self.recorded = [a_run()]
        self.local_base = A_BASE
        tasks = {
            A_TASK: SimpleNamespace(kind="feature"),
            A_REFUSAL: SimpleNamespace(kind="refusal"),
        }
        for name, value in {
            "RUNS_DIR": self.version.runs,
            "SCRATCH": self.version.runs / "scratch",
            "BENCH_LOCK": self.version.runs / "bench.lock",
            "load_config": lambda: None,
            "resolve_base": lambda _cfg, *, offline: (
                self.local_base if offline else A_BASE
            ),
            "load_tasks": lambda: tasks,
            "tagged_version": lambda label: SimpleNamespace(label=label),
        }.items():
            patcher = mock.patch.object(compare_tools, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        scan = mock.patch.object(
            compare_tools.run_records, "scan_runs", lambda: (self.recorded, [])
        )
        scan.start()
        self.addCleanup(scan.stop)
        for number in (signal.SIGINT, signal.SIGTERM):
            self.addCleanup(signal.signal, number, signal.getsignal(number))

    def run_one(self, command: list[str]) -> None:
        if "--task" in command:
            task = command[command.index("--task") + 1]
            self.version.add(Cell("codex", task), len(self.commands))

    def main(self, *options: str, answer: str = "") -> tuple[int, str]:
        argv = ["--version", A_VERSION, "--tool", "codex", "--reps", "1", *options]
        out = io.StringIO()
        with (
            redirect_stdout(out),
            redirect_stderr(out),
            mock.patch("builtins.input", lambda _prompt: answer),
        ):
            return compare_tools.main(argv, self.runner), out.getvalue()

    def test_the_judge_scores_after_the_last_run(self) -> None:
        self.assertEqual(self.main("--yes")[0], 0)

        self.assertEqual(len(self.commands), 3)
        self.assertIn("--judge-runs", self.commands[-1])

    def test_the_plan_starts_nothing(self) -> None:
        self.main("--plan")

        self.assertEqual(self.commands, [])

    def test_the_plan_prices_the_runs_that_still_owe_a_score(self) -> None:
        self.version.add(CODEX)
        self.version.add(Cell("codex", A_REFUSAL))
        scored = a_run(version="v0.0.9", judge_cost=0.5, judge_median={"tests": 4.0})
        self.recorded = [
            scored,
            a_run(),
            a_run(),
            a_run(judge_cost=0.5, judge_median={"tests": 4.0}),
            a_run(task=A_REFUSAL, task_kind="refusal"),
        ]

        _code, out = self.main("--plan")

        self.assertIn("then the judge, about $1", out)

    def test_no_answer_starts_nothing(self) -> None:
        self.main()

        self.assertEqual(self.commands, [])

    def test_a_yes_on_the_terminal_starts_the_runs(self) -> None:
        self.main(answer="y")

        self.assertEqual(len(self.commands), 3)

    def test_a_complete_version_goes_straight_to_the_judge(self) -> None:
        self.version.add(CODEX)
        self.version.add(Cell("codex", A_REFUSAL))

        self.main("--yes")

        self.assertEqual(len(self.commands), 1)
        self.assertIn("--judge-runs", self.commands[0])

    def test_an_interrupted_run_is_named_and_nothing_starts(self) -> None:
        folder = self.version.add(CODEX, status=None)

        code, out = self.main("--yes")

        self.assertEqual((code, self.commands), (2, []))
        self.assertIn(folder.name, out)

    def test_an_unknown_task_is_refused(self) -> None:
        self.assertEqual(self.main("--yes", "--task", "no-such-task")[0], 2)
        self.assertEqual(self.commands, [])

    def test_a_version_without_a_tag_is_refused(self) -> None:
        refused = mock.Mock(side_effect=RuntimeError(f"no tag {A_VERSION}"))
        with mock.patch.object(compare_tools, "tagged_version", refused):
            code, out = self.main("--yes")

        self.assertEqual((code, self.commands), (2, []))
        self.assertIn(f"no tag {A_VERSION}", out)

    def test_a_broken_run_on_record_needs_the_owners_word(self) -> None:
        self.version.add(CODEX, status="agent-error")

        self.assertEqual(self.main("--yes")[0], 2)
        self.assertEqual(self.commands, [])

        self.assertEqual(self.main("--yes", "--keep-broken")[0], 0)
        self.assertEqual(len(self.commands), 2)

    def test_a_bench_run_in_progress_keeps_the_comparison_from_starting(self) -> None:
        with (self.version.runs / "bench.lock").open("a") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            code, out = self.main("--yes")

        self.assertEqual((code, self.commands), (2, []))
        self.assertIn("in progress", out)

    def test_another_fixture_commit_than_the_recorded_runs_is_refused(self) -> None:
        self.version.add(CODEX, base=ANOTHER_BASE)

        code, out = self.main("--yes")

        self.assertEqual((code, self.commands), (2, []))
        self.assertIn(ANOTHER_BASE[:7], out)

    def test_recorded_runs_on_two_fixture_commits_are_refused_as_such(self) -> None:
        self.version.add(CODEX, 1, base=A_BASE)
        self.version.add(CODEX, 2, base=ANOTHER_BASE)

        code, out = self.main("--yes", "--reps", "3")

        self.assertEqual((code, self.commands), (2, []))
        self.assertIn("on more than one fixture commit", out)

    def test_a_first_run_needs_the_published_fixture_commit(self) -> None:
        self.local_base = ANOTHER_BASE

        self.assertEqual(self.main("--yes")[0], 2)
        self.assertEqual(self.commands, [])


if __name__ == "__main__":
    unittest.main()
