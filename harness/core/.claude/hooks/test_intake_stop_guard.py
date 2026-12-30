#!/usr/bin/env python3
"""The stop guard: an owed dispatch is nudged once per ledger position, and all else allows."""

import importlib.util
import json
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

_HERE = Path(__file__).resolve().parent
_HOOK = _HERE / "intake-stop-guard.py"
_ROUTER = _HERE.parents[1] / "scripts" / "agent-team" / "handoff.py"
_SCHEMAS = _HERE.parents[1] / "schemas" / "scratch"
# The Vibe registration: the init skeleton in the harness source, the project's
# own file in a consumer.
_VIBE_HOOKS = (
    _HERE.parents[2] / "init" / "core" / ".vibe" / "hooks.toml",
    _HERE.parents[1] / ".vibe" / "hooks.toml",
)


def _load():
    spec = importlib.util.spec_from_file_location("intake_stop_guard", _HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook = _load()

ALLOW = (0, "", "")
BLOCK = 2
SOME_TIMEOUT = 30

BEFORE = "2026-01-01T10:00:00.000Z"
RECORDED = "2026-01-01T11:00:00+00:00"
AFTER = "2026-01-01T12:00:00.000Z"
A_RECORD = {"type": "prd-entry", "req_id": "REQ-A-001", "ts": RECORDED}
RECORDED_AT = datetime.fromisoformat(RECORDED)
WITHIN_THE_STALL_WINDOW = timedelta(minutes=9, seconds=59)
PAST_THE_STALL_WINDOW = timedelta(minutes=10, seconds=1)
KEPT_SESSIONS = 20
UNICODE_LINE_SEPARATORS = ("\u2028", "\u2029", "\x85")
A_DISPATCH = {
    "decision": "dispatch",
    "next": ["tdd-implementer", "code-reviewer"],
    "rule": "build-pass-review",
}


A_PROJECT_DIR = "/a/project"


class _Proc:
    def __init__(self, returncode=0, stdout=""):
        self.returncode = returncode
        self.stdout = stdout


def runner_for(decision=None, returncode=0, stdout=None, raises=None):
    def runner(*_args, **_kwargs):
        if raises is not None:
            raise raises
        if stdout is not None:
            return _Proc(returncode, stdout)
        return _Proc(returncode, json.dumps(decision or {}))

    return runner


def human_row(ts, **marks):
    return {"type": "user", "timestamp": ts, "message": {"content": "go on"}, **marks}


def queued_command_row(ts, **marks):
    """A message typed while a turn runs, in the shape this suite assumes."""
    attachment = {"type": "queued_command", "prompt": "wait", **marks}
    return {"type": "attachment", "timestamp": ts, "attachment": attachment}


def tool_result_row(ts):
    content = [{"type": "tool_result", "content": "ok"}]
    return {"type": "user", "timestamp": ts, "message": {"content": content}}


class _Project:
    """A temp project with a one-record ledger, a router stub and a transcript."""

    def __init__(self, rows=None):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.ledger = self.root / ".scratch" / "handoff.jsonl"
        self.state = self.root / ".scratch" / "stop-guard.json"
        self.transcript = self.root / "transcript.jsonl"
        self.ledger.parent.mkdir()
        self.ledger.write_text(json.dumps(A_RECORD) + "\n")
        (self.root / "scripts" / "agent-team").mkdir(parents=True)
        (self.root / "scripts" / "agent-team" / "handoff.py").write_text("# stub\n")
        rows = [human_row(BEFORE)] if rows is None else rows
        self.transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def stop(self, runner=None, now=None, **payload):
        payload = {"hook_event_name": "Stop", "session_id": "s1", **payload}
        payload.setdefault("transcript_path", str(self.transcript))
        runner = runner or runner_for(A_DISPATCH)
        clock = (lambda: now) if now else hook.utc_now
        return hook.decide(json.dumps(payload), str(self.root), runner, clock)

    def vibe(self, runner=None, now=None, **payload):
        payload = {"hook_event_name": "post_agent", "session_id": "s1", **payload}
        payload.setdefault("cwd", str(self.root))
        runner = runner or runner_for(A_DISPATCH)
        clock = (lambda: now) if now else hook.utc_now
        return hook.decide(json.dumps(payload), "", runner, clock)

    def codex(self, runner=None, now=None, **payload):
        payload = {
            "hook_event_name": "Stop",
            "session_id": "s1",
            "turn_id": "t1",
            "stop_hook_active": False,
            **payload,
        }
        payload.setdefault("cwd", str(self.root))
        runner = runner or runner_for(A_DISPATCH)
        clock = (lambda: now) if now else hook.utc_now
        with mock.patch.object(hook, "OWN_PROJECT", str(self.root)):
            return hook.decide(json.dumps(payload), "", runner, clock)

    def append_record(self, **fields):
        with self.ledger.open("a") as log:
            log.write(json.dumps({**A_RECORD, **fields}) + "\n")

    def scratch_files(self):
        return sorted(path.name for path in self.ledger.parent.iterdir())


class Nudges(unittest.TestCase):
    def test_an_owed_dispatch_with_no_later_human_message_blocks(self):
        with _Project() as proj:
            code, out, err = proj.stop()
        self.assertEqual((code, out), (BLOCK, ""))
        self.assertIn("tdd-implementer, code-reviewer", err)
        self.assertIn("build-pass-review", err)
        self.assertIn("Run the loop, or tell the human why not.", err)

    def test_the_same_ledger_position_blocks_once(self):
        with _Project() as proj:
            proj.stop()
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_grown_ledger_blocks_again(self):
        with _Project() as proj:
            proj.stop()
            proj.append_record()
            self.assertEqual(proj.stop()[0], BLOCK)

    def test_a_record_that_holds_a_unicode_line_separator_still_blocks(self):
        for separator in UNICODE_LINE_SEPARATORS:
            with self.subTest(separator=separator), _Project() as proj:
                record = {**A_RECORD, "notes": f"one{separator}two"}
                proj.ledger.write_text(
                    json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8"
                )
                self.assertEqual(proj.stop()[0], BLOCK)

    def test_a_continuation_after_a_stop_hook_blocks_at_a_grown_ledger(self):
        with _Project() as proj:
            proj.stop()
            proj.append_record()
            self.assertEqual(proj.stop(stop_hook_active=True)[0], BLOCK)

    def test_the_sixth_nudge_in_one_session_allows(self):
        with _Project() as proj:
            for _ in range(5):
                self.assertEqual(proj.stop()[0], BLOCK)
                proj.append_record()
            self.assertEqual(proj.stop(), ALLOW)

    def test_another_session_blocks_again_from_zero(self):
        with _Project() as proj:
            for _ in range(5):
                proj.stop()
                proj.append_record()
            self.assertEqual(proj.stop(session_id="s2")[0], BLOCK)
            self.assertEqual(json.loads(proj.state.read_text())["s2"]["nudges"], 1)
            self.assertEqual(proj.stop(session_id="s2"), ALLOW)

    def test_two_alternating_sessions_are_each_nudged_once_per_position(self):
        with _Project() as proj:
            codes = [proj.stop(session_id=sid)[0] for sid in ("s1", "s2") * 4]
        self.assertEqual(codes.count(BLOCK), 2)
        self.assertEqual(codes[:2], [BLOCK, BLOCK])

    def test_another_session_in_between_leaves_a_session_at_its_cap(self):
        with _Project() as proj:
            for _ in range(5):
                proj.stop()
                proj.stop(session_id="s2")
                proj.append_record()
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_damaged_state_file_counts_as_empty_and_is_rewritten(self):
        own = '{"s1": {"nudges": "x", "position": 1}}'
        for text in ("not json\n", "[]", "7", '{"s1": 3}', own, ""):
            with self.subTest(text=text), _Project() as proj:
                proj.state.write_text(text)
                self.assertEqual(proj.stop()[0], BLOCK)
                self.assertEqual(json.loads(proj.state.read_text())["s1"]["nudges"], 1)
                self.assertEqual(proj.stop(), ALLOW)

    def test_a_state_file_that_is_not_utf8_counts_as_empty(self):
        with _Project() as proj:
            proj.state.write_bytes(b"\xff\xfe")
            self.assertEqual(proj.stop()[0], BLOCK)

    def test_the_state_keeps_the_newest_twenty_sessions(self):
        with _Project() as proj:
            for number in range(KEPT_SESSIONS + 2):
                proj.stop(session_id=f"s{number}")
            proj.append_record()
            proj.stop(session_id="s2")
            kept = list(json.loads(proj.state.read_text()))
        self.assertEqual(len(kept), KEPT_SESSIONS)
        self.assertEqual((kept[0], kept[-1]), ("s3", "s2"))

    def test_a_nudge_leaves_only_the_ledger_and_the_state_behind(self):
        with _Project() as proj:
            proj.stop()
            proj.stop(session_id="s2")
            self.assertEqual(proj.scratch_files(), ["handoff.jsonl", "stop-guard.json"])

    def test_a_dispatch_start_older_than_the_stall_window_blocks(self):
        with _Project() as proj:
            proj.append_record(type="dispatch-start")
            now = RECORDED_AT + PAST_THE_STALL_WINDOW
            self.assertEqual(proj.stop(now=now)[0], BLOCK)

    def test_a_queued_command_from_a_machine_after_the_record_still_blocks(self):
        machine = {"kind": "task-notification"}
        rows = [human_row(BEFORE), queued_command_row(AFTER, origin=machine)]
        with _Project(rows) as proj:
            self.assertEqual(proj.stop()[0], BLOCK)

    def test_tool_results_and_injected_rows_after_the_record_still_block(self):
        rows = [
            human_row(BEFORE),
            tool_result_row(AFTER),
            human_row(AFTER, isMeta=True),
            human_row(AFTER, isSidechain=True),
            human_row(AFTER, origin={"kind": "task-notification"}),
            {"type": "assistant", "timestamp": AFTER, "message": {"content": "x"}},
        ]
        with _Project(rows) as proj:
            self.assertEqual(proj.stop()[0], BLOCK)


class StandsDown(unittest.TestCase):
    def test_a_payload_without_a_session_id_allows(self):
        with _Project() as proj:
            self.assertEqual(proj.stop(session_id=None), ALLOW)
            self.assertEqual(proj.stop(session_id=""), ALLOW)
            self.assertFalse(proj.state.exists())

    def test_a_human_message_after_the_latest_record_allows(self):
        with _Project([human_row(BEFORE), human_row(AFTER)]) as proj:
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_message_queued_mid_turn_after_the_record_allows(self):
        with _Project([human_row(BEFORE), queued_command_row(AFTER)]) as proj:
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_row_whose_origin_is_human_or_unnamed_allows(self):
        for origin in ({"kind": "human"}, {}, {"kind": None}):
            rows = [human_row(BEFORE), human_row(AFTER, origin=origin)]
            with self.subTest(origin=origin), _Project(rows) as proj:
                self.assertEqual(proj.stop(), ALLOW)

    def test_a_dispatch_in_flight_allows_and_counts_no_nudge(self):
        with _Project() as proj:
            proj.append_record(type="dispatch-start")
            now = RECORDED_AT + WITHIN_THE_STALL_WINDOW
            self.assertEqual(proj.stop(now=now), ALLOW)
            self.assertEqual(proj.vibe(now=now), ALLOW)
            self.assertFalse(proj.state.exists())

    def test_another_record_after_a_fresh_dispatch_start_still_blocks(self):
        with _Project() as proj:
            proj.append_record(type="dispatch-start")
            proj.append_record()
            now = RECORDED_AT + WITHIN_THE_STALL_WINDOW
            self.assertEqual(proj.stop(now=now)[0], BLOCK)

    def test_every_answer_but_a_dispatch_of_agents_allows(self):
        answers = (
            {"decision": "blocked", "rule": "dispatch-silent"},
            {"decision": "blocked", "rule": "halt-standing"},
            {"decision": "escalate", "rule": "feature-complete"},
            {"decision": "escalate", "rule": "human-question-pending"},
            {"decision": "escalate", "rule": "no-active-slice"},
            {"decision": "dispatch", "next": [], "rule": "build-pass-review"},
            {"decision": "dispatch", "rule": "build-pass-review"},
        )
        with _Project() as proj:
            for answer in answers:
                with self.subTest(answer=answer):
                    self.assertEqual(proj.stop(runner_for(answer)), ALLOW)


class FailsOpen(unittest.TestCase):
    def test_a_project_without_a_ledger_allows(self):
        with _Project() as proj:
            proj.ledger.unlink()
            self.assertEqual(proj.stop(), ALLOW)

    def test_an_empty_ledger_allows(self):
        with _Project() as proj:
            proj.ledger.write_text("")
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_latest_record_without_a_time_allows(self):
        with _Project() as proj:
            proj.ledger.write_text('{"type": "prd-entry"}\n')
            self.assertEqual(proj.stop(), ALLOW)

    def test_an_empty_project_dir_allows(self):
        payload = json.dumps({"hook_event_name": "Stop"})
        self.assertEqual(hook.decide(payload, "", runner_for(A_DISPATCH)), ALLOW)

    def test_a_missing_or_unreadable_transcript_allows(self):
        with _Project() as proj:
            self.assertEqual(proj.stop(transcript_path=None), ALLOW)
            self.assertEqual(proj.stop(transcript_path=str(proj.root / "no")), ALLOW)
            proj.transcript.write_bytes(b"\xff\xfe not utf-8\n")
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_transcript_of_non_json_lines_allows(self):
        with _Project() as proj:
            proj.transcript.write_text("not json\n")
            self.assertEqual(proj.stop(), ALLOW)

    def test_a_transcript_without_a_timed_human_message_allows(self):
        untimed = {"type": "user", "message": {"content": "go on"}}
        for rows in ([], [tool_result_row(BEFORE)], [untimed]):
            with self.subTest(rows=rows), _Project(rows) as proj:
                self.assertEqual(proj.stop(), ALLOW)

    def test_an_unwritable_state_file_allows(self):
        with _Project() as proj:
            proj.state.mkdir()
            self.assertEqual(proj.stop(), ALLOW)
            self.assertEqual(proj.scratch_files(), ["handoff.jsonl", "stop-guard.json"])

    def test_a_dispatch_start_without_a_readable_time_allows(self):
        with _Project() as proj:
            proj.append_record(type="dispatch-start", ts="2026-01-01T11:00:00")
            self.assertEqual(proj.stop(now=RECORDED_AT), ALLOW)

    def test_stdin_that_is_no_json_object_allows(self):
        with _Project() as proj:
            for text in ("not json", "[]", "null", ""):
                with self.subTest(text=text):
                    verdict = hook.decide(text, str(proj.root), runner_for(A_DISPATCH))
                    self.assertEqual(verdict, ALLOW)

    def test_a_failing_route_allows(self):
        timeout = subprocess.TimeoutExpired(cmd="route", timeout=SOME_TIMEOUT)
        runners = (
            runner_for(A_DISPATCH, returncode=1),
            runner_for(stdout="route exploded"),
            runner_for(stdout="[]"),
            runner_for(raises=timeout),
            runner_for(raises=OSError("no interpreter")),
        )
        with _Project() as proj:
            for runner in runners:
                self.assertEqual(proj.stop(runner), ALLOW)


class RouterStart(unittest.TestCase):
    def test_the_engine_starts_isolated_and_writes_no_bytecode(self):
        # -I keeps the PYTHON* variables and the user's site folder out of the
        # engine; the engine puts its own folder on the import path itself.
        script = Path("scripts/agent-team/handoff.py")

        with mock.patch.object(subprocess, "run") as run:
            hook.run_router(script, A_PROJECT_DIR)

        self.assertEqual(
            run.call_args.args, ([sys.executable, "-I", "-B", str(script), "route"],)
        )
        self.assertEqual(run.call_args.kwargs["cwd"], A_PROJECT_DIR)


class RouterOutput(unittest.TestCase):
    """The router's answer is the output of a project file: only names of the agent and rule form reach the session."""

    def test_a_name_outside_the_name_form_is_replaced_and_never_printed(self):
        answer = {
            "decision": "dispatch",
            "next": ["code-reviewer", "\x1b]0;title\x07other", "Upper_Case"],
            "rule": "build\x1b[2J-pass",
        }
        with _Project() as proj:
            code, out, err = proj.stop(runner_for(answer))
        self.assertEqual((code, out), (BLOCK, ""))
        self.assertIn(f"code-reviewer, {hook.UNNAMED}, {hook.UNNAMED}", err)
        self.assertIn(f"(rule {hook.UNNAMED})", err)
        for fragment in ("\x1b", "\x07", "title", "Upper_Case", "build"):
            self.assertNotIn(fragment, err)

    def test_the_longest_name_the_form_allows_is_printed(self):
        longest = "a" * 64
        answer = {"decision": "dispatch", "next": [longest, "b" * 65], "rule": "r"}
        with _Project() as proj:
            _, _, err = proj.stop(runner_for(answer))
        self.assertIn(f"{longest}, {hook.UNNAMED} (rule r)", err)


class StaysInTheProject(unittest.TestCase):
    """No write leaves the project, whatever links its scratch folder holds."""

    def test_a_scratch_folder_that_leads_out_of_the_project_is_not_written(self):
        with _Project() as proj, tempfile.TemporaryDirectory() as outside:
            elsewhere = Path(outside) / "scratch"
            shutil.move(proj.ledger.parent, elsewhere)
            (proj.root / ".scratch").symlink_to(elsewhere)
            self.assertEqual(proj.stop(), ALLOW)
            self.assertEqual([p.name for p in elsewhere.iterdir()], ["handoff.jsonl"])

    def test_a_ledger_that_leads_out_of_the_project_allows(self):
        with _Project() as proj, tempfile.TemporaryDirectory() as outside:
            elsewhere = Path(outside) / "handoff.jsonl"
            shutil.move(proj.ledger, elsewhere)
            proj.ledger.symlink_to(elsewhere)
            self.assertEqual(proj.stop(), ALLOW)
            self.assertEqual(proj.scratch_files(), ["handoff.jsonl"])


class SilentAgentReplay(unittest.TestCase):
    """The real router against an agent that returns no record, turn after turn."""

    def setUp(self):
        self.proj = _Project()
        self.addCleanup(self.proj.__exit__)
        schemas = self.proj.root / "schemas" / "scratch"
        schemas.mkdir(parents=True)
        for schema in _SCHEMAS.glob("*.schema.json"):
            (schemas / schema.name).write_text('{"type": "object"}')
        shim = (
            "import runpy\nimport sys\n\nsys.dont_write_bytecode = True\n"
            f"runpy.run_path({str(_ROUTER)!r}, run_name='__main__')\n"
        )
        (self.proj.root / "scripts" / "agent-team" / "handoff.py").write_text(shim)
        # The router works on a project, which its layout file marks.
        (self.proj.root / "scripts" / "layout.toml").write_text("")
        self.proj.ledger.write_text(
            json.dumps({**A_RECORD, "author": "product-requirements-expert"}) + "\n"
        )

    def route(self, *extra):
        proc = subprocess.run(
            [sys.executable, "-B", "scripts/agent-team/handoff.py", "route", *extra],
            cwd=self.proj.root,
            capture_output=True,
            text=True,
            timeout=SOME_TIMEOUT,
            check=True,
        )
        return json.loads(proc.stdout)

    def test_the_session_ends_on_the_dispatch_silent_halt(self):
        ceiling = 10
        nudged_positions = []
        for _ in range(ceiling):
            code, _, _ = self.proj.stop(hook.run_router)
            if code != BLOCK:
                break
            nudged_positions.append(len(self.proj.ledger.read_text().splitlines()))
            self.assertEqual(self.proj.stop(hook.run_router), ALLOW)
            self.route("--record")
        else:
            self.fail(f"the guard still blocked after {ceiling} turns")

        self.assertEqual(self.route()["rule"], "dispatch-silent")
        self.assertEqual(len(nudged_positions), len(set(nudged_positions)))
        self.assertGreater(len(nudged_positions), 1)
        self.assertLessEqual(len(nudged_positions), 5)


class Vibe(unittest.TestCase):
    def test_an_owed_dispatch_prints_the_deny_form(self):
        with _Project() as proj:
            code, out, err = proj.vibe()
        self.assertEqual((code, err), (0, ""))
        response = json.loads(out)
        self.assertEqual(response["decision"], "deny")
        self.assertIn("tdd-implementer, code-reviewer", response["reason"])

    def test_the_same_ledger_position_denies_once(self):
        with _Project() as proj:
            proj.vibe()
            self.assertEqual(proj.vibe(), ALLOW)

    def test_the_sixth_nudge_in_one_session_allows(self):
        with _Project() as proj:
            for _ in range(5):
                self.assertEqual(json.loads(proj.vibe()[1])["decision"], "deny")
                proj.append_record()
            self.assertEqual(proj.vibe(), ALLOW)

    def test_a_subagent_turn_allows(self):
        with _Project() as proj:
            self.assertEqual(proj.vibe(parent_session_id="parent"), ALLOW)

    def test_every_fail_open_case_prints_nothing_and_exits_zero(self):
        with _Project() as proj:
            self.assertEqual(proj.vibe(runner_for({"decision": "blocked"})), ALLOW)
            self.assertEqual(proj.vibe(runner_for(returncode=1)), ALLOW)
            self.assertEqual(proj.vibe(cwd=None), ALLOW)
            self.assertEqual(proj.vibe(cwd=str(proj.root / "absent")), ALLOW)
            proj.state.mkdir()
            self.assertEqual(proj.vibe(), ALLOW)


class Codex(unittest.TestCase):
    """A Stop payload that carries a turn id, as Codex CLI 0.177.3 sends it."""

    def test_an_owed_dispatch_prints_the_block_form(self):
        with _Project() as proj:
            code, out, err = proj.codex()
        self.assertEqual((code, err), (0, ""))
        response = json.loads(out)
        self.assertEqual(response["decision"], "block")
        self.assertIn("tdd-implementer, code-reviewer", response["reason"])

    def test_a_continued_turn_is_held_when_the_ledger_moved(self):
        # One turn chain spans a headless run: reading stop_hook_active
        # would cap the run at one nudge, where Claude Code gets five.
        with _Project() as proj:
            proj.codex()
            proj.append_record()
            out = proj.codex(stop_hook_active=True)[1]
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_a_session_is_nudged_five_times_and_no_more(self):
        with _Project() as proj:
            held = 0
            for _ in range(hook.MAX_NUDGES_PER_SESSION + 2):
                held += proj.codex(stop_hook_active=True) != ALLOW
                proj.append_record()
        self.assertEqual(held, hook.MAX_NUDGES_PER_SESSION)

    def test_a_session_started_below_the_project_root_is_held(self):
        # The payload's cwd is where the session started, not the project.
        with _Project() as proj:
            below = proj.root / "src"
            below.mkdir()
            out = proj.codex(cwd=str(below))[1]
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_the_same_ledger_position_blocks_once(self):
        with _Project() as proj:
            proj.codex()
            self.assertEqual(proj.codex(), ALLOW)

    def test_a_human_message_in_the_transcript_does_not_stand_the_guard_down(self):
        with _Project(rows=[human_row(AFTER)]) as proj:
            out = proj.codex(transcript_path=str(proj.transcript))[1]
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_every_fail_open_case_prints_nothing_and_exits_zero(self):
        with _Project() as proj:
            self.assertEqual(proj.codex(runner_for({"decision": "blocked"})), ALLOW)
            self.assertEqual(proj.codex(runner_for(returncode=1)), ALLOW)
            self.assertEqual(proj.codex(session_id=7), ALLOW)
            self.assertEqual(proj.codex(session_id=None), ALLOW)
            proj.state.mkdir()
            self.assertEqual(proj.codex(), ALLOW)

    def test_a_stop_payload_without_a_turn_id_is_read_as_claude_code(self):
        with _Project() as proj:
            code, out, _err = proj.stop(stop_hook_active=True)
        self.assertEqual((code, out), (BLOCK, ""))


class EndToEnd(unittest.TestCase):
    def run_hook(self, payload, project_dir):
        return subprocess.run(
            [sys.executable or "python3", str(_HOOK)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            env={"CLAUDE_PROJECT_DIR": project_dir},
            timeout=SOME_TIMEOUT,
            check=False,
        )

    def test_an_unset_project_dir_allows_silently(self):
        proc = self.run_hook({"hook_event_name": "Stop"}, "")
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), ALLOW)

    def test_each_tool_reads_its_own_form_of_the_nudge(self):
        stub = f"print({json.dumps(A_DISPATCH)!r})\n"
        with _Project() as proj:
            (proj.root / "scripts" / "agent-team" / "handoff.py").write_text(stub)
            stop = {"hook_event_name": "Stop", "session_id": "s1"}
            stop["transcript_path"] = str(proj.transcript)
            claude = self.run_hook(stop, str(proj.root))
            proj.append_record()
            post_agent = {"hook_event_name": "post_agent", "session_id": "s1"}
            post_agent["cwd"] = str(proj.root)
            vibe = self.run_hook(post_agent, "")
        self.assertEqual((claude.returncode, claude.stdout), (BLOCK, ""))
        self.assertIn("Run the loop", claude.stderr)
        self.assertEqual((vibe.returncode, vibe.stderr), (0, ""))
        self.assertEqual(json.loads(vibe.stdout)["decision"], "deny")

    def test_codex_reads_the_block_decision_on_stdout(self):
        stub = f"print({json.dumps(A_DISPATCH)!r})\n"
        with _Project() as proj:
            (proj.root / "scripts" / "agent-team" / "handoff.py").write_text(stub)
            installed = proj.root / ".claude" / "hooks" / _HOOK.name
            installed.parent.mkdir(parents=True)
            shutil.copy(_HOOK, installed)
            below = proj.root / "src"
            below.mkdir()
            stop = {"hook_event_name": "Stop", "session_id": "s1", "turn_id": "t1"}
            stop.update(cwd=str(below), stop_hook_active=False)
            codex = subprocess.run(
                [sys.executable or "python3", str(installed)],
                input=json.dumps(stop),
                capture_output=True,
                text=True,
                cwd=below,
                env={},
                timeout=SOME_TIMEOUT,
                check=False,
            )
        self.assertEqual((codex.returncode, codex.stderr), (0, ""))
        self.assertEqual(json.loads(codex.stdout)["decision"], "block")


def vibe_registration():
    """Return the stop-guard command of the first Vibe registration found, or None."""
    for path in _VIBE_HOOKS:
        if path.is_file():
            hooks = tomllib.loads(path.read_text()).get("hooks", [])
            commands = [h["command"] for h in hooks if h.get("name") == "stop-guard"]
            return commands[0] if commands else None
    return None


@unittest.skipUnless(vibe_registration(), "no Vibe stop-guard registration here")
class VibeRegistration(unittest.TestCase):
    def run_registered(self, cwd):
        payload = {"hook_event_name": "post_agent", "session_id": "s1", "cwd": str(cwd)}
        return subprocess.run(
            shlex.split(vibe_registration()),
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=SOME_TIMEOUT,
            check=False,
        )

    def test_a_directory_without_the_script_ends_the_turn_silently(self):
        with tempfile.TemporaryDirectory() as subdirectory:
            proc = self.run_registered(subdirectory)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), ALLOW)

    def test_the_project_root_runs_the_guard(self):
        stub = f"print({json.dumps(A_DISPATCH)!r})\n"
        with _Project() as proj:
            (proj.root / "scripts" / "agent-team" / "handoff.py").write_text(stub)
            hooks = proj.root / ".claude" / "hooks"
            hooks.mkdir(parents=True)
            shutil.copy(_HOOK, hooks / _HOOK.name)
            proc = self.run_registered(proj.root)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
        self.assertEqual(json.loads(proc.stdout)["decision"], "deny")


if __name__ == "__main__":
    unittest.main()
