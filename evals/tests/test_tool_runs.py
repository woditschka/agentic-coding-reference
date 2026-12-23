"""Unit suite for the recording of a run on Codex CLI or Mistral Vibe: the
version it accepts, the harness source, the folder and its manifest, the
result, and the folder that leaves the tree."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import run_codex
import run_eval
import run_vibe
import tool_runs
from run_eval import VersionRef
from timing_events import Reading, Reports, SessionSpan, Sources, TokenTotals
from tool_runs import Conditions, Destination, Spend, Tool

VERSION = VersionRef(label="v9.9.9", kind="tag", expected_version="9.9.9")
CODEX = Tool("codex", "codex-dev", Path("/nonexistent/codex-dev"))
CONDITIONS = Conditions("a-model", 60, ("claude", "codex"))
REAL_HARNESS_SOURCE = tool_runs.harness_source
BASELINE = "b" * 40
SPEND = Spend(4.25, ("a-model",), {"threads": 3})
CLOSED = ("blocked", "feature-complete")
HALTED = ("blocked", "halt-standing")


def a_task(kind: str = "feature") -> Any:
    return SimpleNamespace(
        id="visit-edit",
        kind=kind,
        title="Edit a visit",
        prompt="Add the edit form.",
        oracles=() if kind == "refusal" else ("one",),
        fingerprint=lambda: "f" * 16,
    )


def a_session(**overrides: Any) -> dict[str, Any]:
    return {
        "status": "completed",
        "exit": 0,
        "stopped": True,
        "wall_seconds": 1200.0,
        "stop_reason": None,
        "oracle": {"oracle_passed": True, "passed": 2, "total": 2, "tests": {}},
        **overrides,
    }


class RecordedRunCase(unittest.TestCase):
    """A temp results tree and scratch tree, with the host steps of a recording replaced."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.runs = self.root / "results" / "runs"
        self.workdir = self.root / "work"
        (self.workdir / ".scratch").mkdir(parents=True)
        self.log = self.root / "run.log"
        self.log.write_text("=== init ===\nok\n", encoding="utf-8")
        self.route: tuple[str | None, str | None] = CLOSED
        self.session_stamps: set[str] = set()
        engine = self.root / "harness-src" / "v9.9.9" / tool_runs.ENGINE
        engine.parent.mkdir(parents=True)
        engine.write_text("", encoding="utf-8")
        cfg = SimpleNamespace(sut_repo="owner/sut", sut_branch="main")
        patches = {
            "RUNS_DIR": self.runs,
            "QUARANTINE": self.root / "quarantine",
            "SOURCES": self.root / "harness-src",
            "load_config": lambda: cfg,
            "resolve_base": lambda _cfg, offline: "e" * 40,
            "tool_version": lambda _tool: "codex-cli 1.2.3",
            "eval_definitions_dirty": lambda: False,
            "_head_sha": lambda: "abc1234",
            "sut_commit_stamps": self.fake_stamps,
            "harness_source": lambda _version: self.root / "harness-src" / "v9.9.9",
            "route_answer": self.fake_route,
            "make_patch": self.fake_patch,
        }
        for name, value in patches.items():
            patcher = mock.patch.object(tool_runs, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # next_rep reads its default at definition time, so the call is bound here.
        real_next_rep = run_eval.next_rep
        patcher = mock.patch.object(
            tool_runs,
            "next_rep",
            lambda label, task: real_next_rep(label, task, self.runs),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_stamps(self, _workdir: Path) -> frozenset[str]:
        # What the clone's history holds when asked: a session's commit after.
        return frozenset({"2020-01-01T00:00:00+01:00", *self.session_stamps})

    def fake_route(self, _workdir: Path, engine: Path) -> tuple[str | None, str | None]:
        self.engine = engine
        return self.route

    def fake_patch(
        self, _workdir: Path, _baseline: str, out_dir: Path
    ) -> dict[str, int]:
        (out_dir / "change.patch").write_text("diff --git a/x b/x\n", encoding="utf-8")
        return {"files_changed": 1, "src_files_changed": 1}

    def ledger(self, *records: dict[str, Any]) -> None:
        (self.workdir / ".scratch" / "handoff.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )

    def opened(self, kind: str = "feature") -> tool_runs.Recording:
        recording = tool_runs.open_recording(CODEX, VERSION, a_task(kind), CONDITIONS)
        recording.workspace_made(self.workdir)
        recording.installed(BASELINE, "intake seeded")
        return recording

    def closed(
        self, session: dict[str, Any] | None = None, kind: str = "feature"
    ) -> dict[str, Any]:
        session = session or a_session()
        recording = self.opened(kind)
        recording.after_session(self.workdir, self.log, stopped=session["stopped"])
        recording.suite_green = True if session["stopped"] else None
        folder = recording.close(session, SPEND, self.log)
        assert folder is not None
        result: dict[str, Any] = json.loads((folder / "result.json").read_text())
        return result


class VersionToRecord(unittest.TestCase):
    def asked(self, label: str, *, tag_exists: bool) -> VersionRef:
        answer = SimpleNamespace(returncode=0 if tag_exists else 1)
        with mock.patch.object(tool_runs, "sh", return_value=answer) as sh:
            version = tool_runs.tagged_version(label)
        self.assertIn(f"refs/tags/{label}", sh.call_args.args[0])
        return version

    def test_a_tag_of_the_repository_is_accepted(self) -> None:
        self.assertEqual(self.asked("v9.9.9", tag_exists=True), VERSION)

    def test_a_label_that_is_no_tag_is_refused(self) -> None:
        for label in ("v9.9.9", "..", "main"):
            with (
                self.subTest(label=label),
                self.assertRaisesRegex(RuntimeError, "no tag"),
            ):
                self.asked(label, tag_exists=False)

    def test_the_working_tree_is_refused(self) -> None:
        with (
            mock.patch.object(
                tool_runs,
                "resolve_version",
                return_value=VersionRef("dev-x", "dev", "9"),
            ),
            self.assertRaisesRegex(RuntimeError, "tagged version"),
        ):
            tool_runs.tagged_version("dev")


class HarnessSource(RecordedRunCase):
    def setUp(self) -> None:
        super().setUp()
        shutil.rmtree(self.root / "harness-src")
        patcher = mock.patch.object(tool_runs, "harness_source", REAL_HARNESS_SOURCE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def clone_stating(self, stated: str) -> mock.Mock:
        def clone(_version: VersionRef, src: Path) -> None:
            (src / "harness").mkdir(parents=True)
            (src / "evals" / "tasks").mkdir(parents=True)
            (src / "harness" / "VERSION").write_text(f"{stated}\n", encoding="utf-8")

        return mock.Mock(side_effect=clone)

    def test_the_tag_is_cloned_to_a_folder_named_for_the_version(self) -> None:
        with mock.patch.object(
            tool_runs, "clone_tag_source", self.clone_stating("9.9.9")
        ):
            src = tool_runs.harness_source(VERSION)

        self.assertEqual(src, self.root / "harness-src" / "v9.9.9")
        self.assertTrue((src / "harness" / "VERSION").is_file())
        self.assertFalse((src / "evals").exists())

    def test_a_source_on_disk_is_used_again(self) -> None:
        clone = self.clone_stating("9.9.9")
        with mock.patch.object(tool_runs, "clone_tag_source", clone):
            tool_runs.harness_source(VERSION)
            tool_runs.harness_source(VERSION)

        self.assertEqual(clone.call_count, 1)

    def test_a_tag_that_states_another_version_is_refused_and_leaves_nothing(
        self,
    ) -> None:
        with (
            mock.patch.object(
                tool_runs, "clone_tag_source", self.clone_stating("9.9.8")
            ),
            self.assertRaisesRegex(RuntimeError, "attestation"),
        ):
            tool_runs.harness_source(VERSION)

        self.assertEqual(list((self.root / "harness-src").iterdir()), [])


class FolderAndManifest(RecordedRunCase):
    def test_the_folder_name_carries_the_tool(self) -> None:
        recording = self.opened()

        self.assertRegex(
            recording.out_dir.name, r"^\d{4}-\d{2}-\d{2}-visit-edit-codex-r1$"
        )
        self.assertEqual(recording.out_dir.parent, self.runs / "v9.9.9")

    def test_a_second_run_takes_the_next_repetition(self) -> None:
        self.opened()

        self.assertTrue(self.opened().out_dir.name.endswith("-r2"))

    def test_a_claude_code_run_of_the_task_does_not_take_the_repetition(self) -> None:
        (self.runs / "v9.9.9" / "2026-08-04-visit-edit-r1").mkdir(parents=True)

        self.assertTrue(self.opened().out_dir.name.endswith("-r1"))

    def test_the_manifest_names_what_the_run_ran_under(self) -> None:
        manifest = json.loads((self.opened().out_dir / "manifest.json").read_text())

        self.assertEqual(manifest["tool"], "codex")
        self.assertEqual(manifest["tool_version"], "codex-cli 1.2.3")
        self.assertEqual(manifest["model_requested"], "a-model")
        self.assertEqual(manifest["timeout_minutes"], 60)
        self.assertEqual(manifest["version"]["kind"], "tag")
        self.assertEqual(manifest["baseline_sha"], BASELINE)
        self.assertIn("intake seeded", manifest["prep"])

    def test_the_folder_loads_as_a_run_on_the_tool(self) -> None:
        import summarize

        self.ledger({"type": "route-decision", "rule": "feature-complete"})
        self.closed()
        with mock.patch.object(summarize, "RUNS_DIR", self.runs):
            runs, unloaded = summarize.scan_runs()

        self.assertEqual(unloaded, [])
        self.assertEqual(
            [(r.tool, r.outcome, r.cost, r.accounted_cost) for r in runs],
            [("codex", "finished", None, 4.25)],
        )


class Result(RecordedRunCase):
    def test_a_closed_slice_is_finished(self) -> None:
        self.ledger({"type": "route-decision", "rule": "feature-complete"})

        result = self.closed()

        self.assertEqual(
            (result["status"], result["outcome"]), ("complete", "finished")
        )
        self.assertEqual(result["pipeline"]["closing_rule"], "feature-complete")

    def test_a_standing_halt_is_paused(self) -> None:
        self.route = HALTED
        self.ledger({"type": "route-decision", "rule": "owner-absent-repeat"})

        result = self.closed(a_session(oracle=None), kind="refusal")

        self.assertEqual(result["outcome"], "paused")
        self.assertIsNone(result["oracle"]["oracle_passed"])
        self.assertIs(result["oracle"]["suite_green"], True)

    def test_a_session_the_runners_limit_ended_is_cut(self) -> None:
        result = self.closed(a_session(status="timeout", exit=None))

        self.assertEqual((result["status"], result["outcome"]), ("timeout", "cut"))

    def test_a_session_the_tools_own_cap_ended_is_cut(self) -> None:
        result = self.closed(a_session(status="error", exit=3, stop_reason="deadline"))

        self.assertEqual((result["status"], result["outcome"]), ("timeout", "cut"))
        self.assertEqual(result["session"]["stop_reason"], "deadline")

    def test_a_session_that_broke_is_an_error_and_open(self) -> None:
        self.route = ("dispatch", "truncation-continue")

        result = self.closed(a_session(status="error", exit=1))

        self.assertEqual((result["status"], result["outcome"]), ("agent-error", "open"))

    def test_no_judged_score_is_recorded(self) -> None:
        self.assertNotIn("quality_judge", self.closed())

    def test_the_price_names_its_basis(self) -> None:
        result = self.closed()

        self.assertNotIn("total_cost_usd", result["agent"])
        self.assertEqual(result["agent"]["accounted"]["cost"], 4.25)
        self.assertIn("list prices", result["agent"]["accounted"]["basis"])

    def test_a_run_without_a_readable_store_has_no_price_and_no_cost_file(self) -> None:
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=True)

        folder = recording.close(a_session(), Spend(None, (), None), self.log)

        assert folder is not None
        result = json.loads((folder / "result.json").read_text())
        self.assertIsNone(result["agent"]["accounted"]["cost"])
        self.assertFalse((folder / "agent-costs.json").exists())

    def test_a_tree_that_could_still_change_is_unmeasured_and_leaves_the_results_tree(
        self,
    ) -> None:
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=False)
        session = a_session(stopped=False, oracle=None)

        folder = recording.close(session, SPEND, self.log)

        self.assertIsNone(folder)
        self.assertFalse(recording.out_dir.exists())
        held = list((self.root / "quarantine" / "v9.9.9").iterdir())
        self.assertEqual(len(held), 1)
        result = json.loads((held[0] / "result.json").read_text())
        self.assertEqual(result["status"], "unmeasured")
        self.assertEqual(result["status_before_unmeasured"], "complete")
        self.assertIn("nothing was read", result["error"])
        self.assertNotIn("diff", result)
        self.assertEqual(set(result["pipeline"]), {"incomplete"})

    def test_nothing_is_read_from_a_tree_that_could_still_change(self) -> None:
        self.ledger({"type": "route-decision", "rule": "feature-complete"})
        recording = self.opened()

        recording.after_session(self.workdir, self.log, stopped=False)

        self.assertFalse((recording.out_dir / "handoff.jsonl").exists())
        self.assertFalse((recording.out_dir / "change.patch").exists())

    def test_the_router_is_asked_through_the_tags_own_engine(self) -> None:
        self.closed()

        self.assertEqual(
            self.engine, self.root / "harness-src" / "v9.9.9" / tool_runs.ENGINE
        )
        self.assertNotIn(self.workdir, self.engine.parents)

    def test_a_block_that_is_no_standing_halt_is_open(self) -> None:
        self.route = ("blocked", "consultation-invalid")

        self.assertEqual(self.closed()["outcome"], "open")

    def test_a_stop_reason_that_names_no_cap_leaves_the_run_an_error(self) -> None:
        result = self.closed(a_session(status="error", exit=1, stop_reason="error"))

        self.assertEqual(result["status"], "agent-error")
        self.assertNotEqual(result["outcome"], "cut")

    def test_a_collection_step_that_breaks_is_named_and_the_run_is_kept(self) -> None:
        self.ledger({"type": "route-decision", "rule": "feature-complete"})
        broken = mock.patch.object(
            tool_runs, "route_answer", side_effect=OSError("no engine")
        )
        with broken:
            result = self.closed()

        self.assertEqual(result["unread"], {"router": "no engine"})
        self.assertEqual(result["pipeline"]["closing_rule"], "feature-complete")
        self.assertEqual(result["diff"]["files_changed"], 1)
        self.assertEqual(result["outcome"], "open")

    def test_a_ledger_line_that_is_no_object_keeps_what_was_measured(self) -> None:
        (self.workdir / ".scratch" / "handoff.jsonl").write_text(
            '{"type": "route-decision", "rule": "feature-complete"}\nnull\n',
            encoding="utf-8",
        )

        result = self.closed()

        self.assertEqual(result["status"], "complete")
        self.assertIn("not an object", result["unread"]["completion"])
        self.assertNotIn("incomplete", result["pipeline"])
        self.assertEqual(result["diff"]["files_changed"], 1)
        self.assertEqual(result["oracle"]["passed"], 2)
        self.assertEqual(result["agent"]["accounted"]["cost"], SPEND.cost_usd)

    def test_a_tag_without_the_engine_names_the_router_as_unread(self) -> None:
        with mock.patch.object(tool_runs, "ENGINE", Path("no/such/handoff.py")):
            result = self.closed()

        self.assertIn("holds no engine", result["unread"]["router"])

    def test_a_name_in_the_usage_reading_of_another_shape_is_not_committed(
        self,
    ) -> None:
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=True)
        usage = {
            "by_model": {"<b>x</b>": {"input_tokens": 3}},
            "roles": ["a-role", "a b"],
        }

        folder = recording.close(a_session(), Spend(1.0, ("a-model",), usage), self.log)

        assert folder is not None
        costs = json.loads((folder / "agent-costs.json").read_text())
        self.assertEqual(
            costs["usage"],
            {
                "by_model": {"(unreadable)": {"input_tokens": 3}},
                "roles": ["a-role", "(unreadable)"],
            },
        )

    def test_a_model_name_of_another_shape_is_not_printed(self) -> None:
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=True)
        spend = Spend(1.0, ("a-model", "<img src=x>"), {"threads": 1})

        folder = recording.close(a_session(), spend, self.log)

        assert folder is not None
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual(result["agent"]["models"], ["a-model", "(unreadable)"])

    def test_the_folder_holds_the_contract_files(self) -> None:
        self.ledger({"type": "route-decision", "rule": "feature-complete"})
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=True)
        folder = recording.close(a_session(), SPEND, self.log)

        assert folder is not None
        self.assertEqual(
            sorted(p.name for p in folder.iterdir()),
            [
                "agent-costs.json",
                "change.patch",
                "handoff.jsonl",
                "manifest.json",
                "result.json",
                "run.log",
            ],
        )

    def test_a_run_that_broke_before_its_session_still_has_a_result(self) -> None:
        recording = self.opened()

        folder = recording.fail(RuntimeError("init failed"), self.log)

        assert folder is not None
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual((result["status"], result["error"]), ("error", "init failed"))


class TimingRecord(RecordedRunCase):
    def reading(self, *spans: SessionSpan) -> Reading:
        sources = Sources(seconds="rollout", tokens="rollout", requests="rollout")
        return Reading(
            "codex", "codex-rollout/1", sources, Reports(False, False), spans
        )

    def test_a_reading_of_the_session_is_written_into_the_run_folder(self) -> None:
        recording = self.opened()
        span = SessionSpan(
            "s1", "(parent)", "a-model", 10.0, 70.0, TokenTotals(9, 5, 3)
        )

        recording.timing(lambda: self.reading(span), span.tokens)

        record = json.loads((recording.out_dir / "timing.json").read_text())
        self.assertEqual(record["agents"][0]["tokens"]["output"], 3)
        self.assertEqual(recording.unread, {})

    def test_session_records_that_show_no_session_are_named_as_unread(self) -> None:
        recording = self.opened()

        recording.timing(self.reading, TokenTotals(0, 0, 0))

        self.assertIn("show no session", recording.unread["timing"])
        self.assertFalse((recording.out_dir / "timing.json").exists())

    def test_a_read_that_breaks_is_named_and_the_run_is_still_recorded(self) -> None:
        recording = self.opened()

        def broken() -> Reading:
            raise OSError("no store")

        recording.timing(broken, TokenTotals(0, 0, 0))

        self.assertEqual(recording.unread, {"timing": "no store"})


class AccessRecords(RecordedRunCase):
    """A recording keeps the access records of the file its own session's
    launcher wrote, and none when the session names no file."""

    RECORD = "2026-08-04T10:00:00Z 1797275558.012 0 172.18.0.2 TCP_TUNNEL/200 39 CONNECT x:443\n"

    def recorded(self, *, written: bool) -> tool_runs.Recording:
        tool = Tool("codex", "codex-dev", self.root / "launcher")
        recording = tool_runs.open_recording(tool, VERSION, a_task(), CONDITIONS)
        recording.installed(BASELINE, None)
        egress = self.root / "launcher-egress"
        if written:
            egress.write_text(self.RECORD, encoding="utf-8")
        recording.after_session(self.workdir, self.log, stopped=True, egress=egress)
        return recording

    def test_the_records_the_sessions_launcher_wrote_are_kept(self) -> None:
        recording = self.recorded(written=True)

        self.assertEqual(
            (recording.out_dir / "egress.log").read_text(encoding="utf-8"), self.RECORD
        )

    def test_a_session_whose_launcher_wrote_none_keeps_none(self) -> None:
        recording = self.recorded(written=False)

        self.assertFalse((recording.out_dir / "egress.log").exists())
        self.assertNotIn("access records", recording.unread)


class LeakGate(RecordedRunCase):
    def test_an_offset_a_session_commit_carries_is_not_exempt(self) -> None:
        recording = self.opened()
        self.session_stamps.add("2026-08-04T12:00:00+02:00")

        recording.after_session(self.workdir, self.log, stopped=True)

        self.assertNotIn("2026-08-04T12:00:00+02:00", recording.sut_stamps)

    def test_a_folder_with_host_identity_leaves_the_results_tree(self) -> None:
        recording = self.opened()
        recording.after_session(self.workdir, self.log, stopped=True)
        with mock.patch.object(tool_runs, "leak_scan", return_value=["run.log: ~"]):
            folder = recording.close(a_session(), SPEND, self.log)

        self.assertIsNone(folder)
        self.assertFalse(recording.out_dir.exists())
        held = list((self.root / "quarantine" / "v9.9.9").iterdir())
        self.assertEqual(len(held), 1)
        result = json.loads((held[0] / "result.json").read_text())
        self.assertEqual(result["status"], "leak")
        self.assertEqual(result["status_before_leak"], "complete")


class VibeStopReason(unittest.TestCase):
    def reason(self, text: str) -> str | None:
        with tempfile.TemporaryDirectory() as folder:
            errors = Path(folder) / "session.err"
            errors.write_text(text, encoding="utf-8")
            return run_vibe.stop_reason(errors)

    def test_the_cap_vibe_names_is_read(self) -> None:
        self.assertEqual(
            self.reason("vibe-dev: egress\nStopped: deadline\n"), "deadline"
        )

    def test_a_session_that_ended_on_its_own_names_none(self) -> None:
        self.assertIsNone(self.reason("vibe-dev: egress: 13 allow-list entries\n"))

    def test_a_missing_file_names_none(self) -> None:
        self.assertIsNone(run_vibe.stop_reason(Path("/nonexistent/session.err")))

    def test_a_line_ending_of_another_platform_is_read(self) -> None:
        self.assertEqual(self.reason("Stopped: deadline\r\n"), "deadline")

    def test_a_line_of_another_shape_names_none(self) -> None:
        self.assertIsNone(self.reason("Stopped: \x1b[31mdeadline\n"))


class RecordedRunContract(unittest.TestCase):
    """Each runner hands a recording each part in the order the folder needs."""

    RUNNER: Any = run_codex
    # What the runner reads its root id with, and a usage its store could state.
    ROOT_READER = "root_thread_id"
    USAGE: Any = run_codex.Usage(
        1, (), {"a-model": run_codex.ModelUsage(4, 0, 900, 700, 0, 50, 5, 0.1)}, 0.1
    )
    USAGE_TOKENS = TokenTotals(900, 700, 50)

    def caps(self) -> Any:
        return run_codex.Caps(60)

    def run_recorded(
        self, task: Any, session: dict[str, Any], **replaced: Any
    ) -> mock.Mock:
        recording = mock.Mock()
        recording.close.return_value = Path("a-folder")
        recording.step.side_effect = lambda _name, step: step()
        names = (
            "load_config",
            "resolve_base",
            "make_workspace",
            "install_harness",
            "harness_source",
            "commit_baseline",
            "seed_intake",
            "restore_build_entrypoints",
            "GradleBuild",
        )
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.multiple(
                self.RUNNER,
                **dict.fromkeys(names, mock.DEFAULT),
                cell_gradle_home=self.a_gradle_home,
                **{
                    "run_oracle": mock.Mock(return_value={"oracle_passed": True}),
                    "run_session": mock.Mock(return_value=session),
                    **replaced,
                },
            ) as mocks,
        ):
            self.RUNNER.run_task(
                task,
                self.caps(),
                self.RUNNER.ROOT_MODEL,
                Destination(Path(folder), recording),
            )
            self.install = mocks["install_harness"]
            self.source = mocks["harness_source"]
        return recording

    def a_gradle_home(self, _run_name: str) -> Path:
        """Stand in for the copy of the dependency cache a measurement makes."""
        holder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, holder, ignore_errors=True)
        self.gradle_home = holder / "gradle-cell"
        (self.gradle_home / "caches").mkdir(parents=True)
        return self.gradle_home

    def with_a_usage(self) -> dict[str, Any]:
        return {
            self.ROOT_READER: mock.Mock(return_value="a-root"),
            "read_usage": mock.Mock(return_value=self.USAGE),
        }

    def test_the_timing_record_is_held_to_the_usage_and_written_before_the_tests(
        self,
    ) -> None:
        recording = self.run_recorded(
            a_task(), {"status": "completed", "stopped": True}, **self.with_a_usage()
        )

        steps = [call[0] for call in recording.method_calls]
        self.assertEqual(
            steps[2:], ["after_session", "timing", "step", "suite", "close"]
        )
        self.assertEqual(recording.timing.call_args.args[1], self.USAGE_TOKENS)

    def test_a_run_whose_usage_did_not_read_gets_no_timing_record(self) -> None:
        recording = self.run_recorded(
            a_task(),
            {"status": "completed", "stopped": True},
            **{**self.with_a_usage(), "read_usage": mock.Mock(return_value=None)},
        )

        recording.timing.assert_not_called()

    def test_the_tags_harness_is_installed(self) -> None:
        recording = self.run_recorded(
            a_task(), {"status": "completed", "stopped": True}
        )

        self.source.assert_called_once_with(recording.version)
        self.assertEqual(
            self.install.call_args.kwargs["source"], self.source.return_value
        )

    def test_the_diff_is_taken_before_the_suite_and_the_result_last(self) -> None:
        recording = self.run_recorded(
            a_task(), {"status": "completed", "stopped": True}
        )

        steps = [call[0] for call in recording.method_calls]
        self.assertEqual(
            steps,
            ["workspace_made", "installed", "after_session", "step", "suite", "close"],
        )

    def test_a_refusal_task_still_has_its_suite_run(self) -> None:
        recording = self.run_recorded(
            a_task("refusal"), {"status": "completed", "stopped": True}
        )

        recording.suite.assert_called_once()

    def test_the_copy_of_the_dependency_cache_is_removed_after_the_tests(self) -> None:
        self.run_recorded(a_task(), {"status": "completed", "stopped": True})

        self.assertFalse(self.gradle_home.exists())

    def test_the_copy_of_the_dependency_cache_is_removed_when_the_tests_break(
        self,
    ) -> None:
        with self.assertRaises(OSError):
            self.run_recorded(
                a_task(),
                {"status": "completed", "stopped": True},
                run_oracle=mock.Mock(side_effect=OSError("no gradle")),
            )

        self.assertFalse(self.gradle_home.exists())

    def test_a_tree_that_could_still_change_has_no_suite_run(self) -> None:
        recording = self.run_recorded(a_task(), {"status": "timeout", "stopped": False})

        recording.suite.assert_not_called()
        recording.after_session.assert_called_once()
        self.assertIs(recording.after_session.call_args.kwargs["stopped"], False)
        recording.close.assert_called_once()

    def test_a_held_out_test_that_breaks_still_closes_the_recording(self) -> None:
        recording = mock.Mock()
        recording.close.return_value = Path("a-folder")
        names = (
            "load_config",
            "resolve_base",
            "make_workspace",
            "install_harness",
            "harness_source",
            "commit_baseline",
            "seed_intake",
            "GradleBuild",
        )
        session = {"status": "completed", "stopped": True}
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.multiple(
                self.RUNNER,
                **dict.fromkeys(names, mock.DEFAULT),
                cell_gradle_home=self.a_gradle_home,
                run_session=mock.Mock(return_value=session),
                restore_build_entrypoints=mock.Mock(side_effect=OSError("no tree")),
            ),
        ):
            real = tool_runs.Recording.step
            recording.unread = {}
            recording.step.side_effect = lambda name, step: real(recording, name, step)
            self.RUNNER.run_task(
                a_task(),
                self.caps(),
                self.RUNNER.ROOT_MODEL,
                Destination(Path(folder), recording),
            )

        self.assertEqual(recording.unread, {"held-out test": "no tree"})
        recording.close.assert_called_once()


class RecordedVibeRun(RecordedRunContract):
    RUNNER: Any = run_vibe
    ROOT_READER = "root_session_id"
    USAGE: Any = run_vibe.Usage(2, 900, 700, 50, "a-model", 0.1)

    def with_a_usage(self) -> dict[str, Any]:
        return {
            **super().with_a_usage(),
            "session_store": mock.Mock(return_value=Path("a-store")),
        }

    def test_the_journals_are_watched_while_the_session_runs(self) -> None:
        watch = mock.MagicMock()

        def session(*_args: Any) -> dict[str, Any]:
            entered = watch.return_value.__enter__.called
            left = watch.return_value.__exit__.called
            return {
                "status": "completed",
                "stopped": True,
                "watched": entered and not left,
            }

        recording = self.run_recorded(
            a_task(), {}, run_session=session, JournalWatch=watch
        )

        self.assertTrue(recording.close.call_args.args[0]["watched"])
        self.assertTrue(watch.return_value.__exit__.called)

    def caps(self) -> Any:
        return run_vibe.Caps(250, 20.0, 120)

    def test_a_stop_line_counts_only_on_an_error_exit(self) -> None:
        with mock.patch.object(run_vibe, "stop_reason", return_value="deadline"):
            ended = self.run_recorded(
                a_task(), {"status": "completed", "stopped": True}
            )
            capped = self.run_recorded(a_task(), {"status": "error", "stopped": True})

        self.assertIsNone(ended.close.call_args.args[0]["stop_reason"])
        self.assertEqual(capped.close.call_args.args[0]["stop_reason"], "deadline")


if __name__ == "__main__":
    unittest.main()
