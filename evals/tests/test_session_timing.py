"""Unit suite for the timing adapters: each tool's session records read as timing events."""

import datetime
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from sessions import session_records, vibe_sessions, vibe_watch
from sessions.claude_sessions import claude_reading
from sessions.codex_sessions import codex_reading
from sessions.timing_events import PARENT, UNNAMED, Request, SessionSpan, ToolCall
from sessions.vibe_sessions import WatchedRequest, vibe_reading
from sessions.vibe_watch import JournalWatch

from tests.folders import a_folder

START = datetime.datetime(2026, 12, 19, 4, 0, 0, tzinfo=datetime.UTC)
START_MS = int(START.timestamp() * 1000)
ROOT = "11111111-2222-3333-4444-555555555555"
CHILD = "child-aaaaaaaaaaaaaaaaaaaaaaaa"
REVIEWER = "doc-reviewer"
# A JSON value that is no string, where a record states a name.
NO_NAME: list[str] = ["a", "list"]
BUILD = "scripts/agent-team/build-tool.sh test"


def at(seconds: float) -> str:
    return (START + datetime.timedelta(seconds=seconds)).isoformat()


def write_lines(path: Path, records: list[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    return path


def spans(reading: Any) -> list[SessionSpan]:
    return [event for event in reading.events if isinstance(event, SessionSpan)]


def requests(reading: Any) -> list[Request]:
    return [event for event in reading.events if isinstance(event, Request)]


def tool_calls(reading: Any) -> list[ToolCall]:
    return [event for event in reading.events if isinstance(event, ToolCall)]


class SessionRecordFiles(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = a_folder(self)

    def test_a_missing_file_yields_no_line(self) -> None:
        self.assertEqual(
            list(session_records.object_lines(self.folder / "none.jsonl")), []
        )

    def test_a_truncated_last_line_is_skipped_and_the_lines_before_it_kept(
        self,
    ) -> None:
        path = self.folder / "cut.jsonl"
        path.write_text('{"kept": 1}\n{"cut": ', encoding="utf-8")
        self.assertEqual(list(session_records.object_lines(path)), [{"kept": 1}])

    def test_a_deeply_nested_line_is_skipped(self) -> None:
        path = self.folder / "nested.jsonl"
        path.write_text("[" * 100_000 + "\n" + '{"kept": 1}\n', encoding="utf-8")
        self.assertEqual(list(session_records.object_lines(path)), [{"kept": 1}])

    def test_a_link_under_a_record_files_name_is_not_read(self) -> None:
        target = write_lines(self.folder / "target.jsonl", [{"kept": 1}])
        link = self.folder / "link.jsonl"
        link.symlink_to(target)
        self.assertEqual(list(session_records.object_lines(link)), [])

    def test_a_file_past_the_bound_is_not_read(self) -> None:
        path = write_lines(self.folder / "big.json", [{"kept": 1}])
        self.assertEqual(session_records.json_file(path), {"kept": 1})
        self.assertIsNone(
            session_records.json_file(path, max_bytes=path.stat().st_size - 1)
        )

    def test_a_pipe_under_a_record_files_name_is_not_opened(self) -> None:
        pipe = self.folder / "pipe.jsonl"
        os.mkfifo(pipe)
        self.assertEqual(list(session_records.object_lines(pipe)), [])

    def test_a_time_beyond_any_run_is_no_clock_reading(self) -> None:
        self.assertIsNone(session_records.clock_seconds("0001-01-01T00:00:00+23:59"))
        self.assertIsNone(session_records.clock_seconds("9999-12-31T23:59:59-23:59"))
        self.assertIsNone(session_records.clock_milliseconds(10**400))
        self.assertIsNone(session_records.clock_milliseconds(True))
        self.assertEqual(session_records.clock_milliseconds(START_MS), START_MS)

    def test_a_time_without_an_offset_is_no_clock_reading(self) -> None:
        self.assertIsNone(session_records.clock_seconds("2026-12-19T04:00:00"))
        self.assertEqual(session_records.clock_seconds(at(0)), START.timestamp())


def a_claude_request(request: str, start: float, source: str = "sdk") -> dict[str, Any]:
    return {
        "type": "api-request",
        "id": request,
        "timestamp": at(start),
        "querySource": source,
        "params": {"model": "claude-opus-5-5"},
    }


def a_claude_response(request: str, end: float, **parts: Any) -> dict[str, Any]:
    usage = {
        "input_tokens": 10,
        "cache_creation_input_tokens": 90,
        "cache_read_input_tokens": 900,
        "output_tokens": parts.get("output", 50),
        "output_tokens_details": {"thinking_tokens": parts.get("thinking", 20)},
    }
    return {
        "type": "assistant",
        "requestRef": request,
        "timestamp": at(end),
        "isApiErrorMessage": parts.get("api_error", False),
        "message": {"usage": usage, "content": parts.get("content", [])},
    }


def a_claude_result(use: str, end: float, *, is_error: bool = False) -> dict[str, Any]:
    block = {"type": "tool_result", "tool_use_id": use, "is_error": is_error}
    return {"type": "user", "timestamp": at(end), "message": {"content": [block]}}


def a_tool_use(use: str, name: str, **tool_input: str) -> dict[str, Any]:
    return {"type": "tool_use", "id": use, "name": name, "input": tool_input}


class ClaudeTranscript(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = a_folder(self)

    def read(self, records: list[dict[str, Any]], name: str = "root.jsonl") -> Any:
        return claude_reading([write_lines(self.folder / name, records)])

    def test_a_request_runs_from_its_request_entry_to_its_last_response_entry(
        self,
    ) -> None:
        reading = self.read(
            [
                a_claude_request("r1", 0),
                a_claude_response("r1", 2, output=10, thinking=5),
                a_claude_response("r1", 3, output=50, thinking=20),
            ]
        )
        (request,) = requests(reading)
        self.assertEqual(request.ended_at - request.started_at, 3)
        self.assertEqual((request.output_tokens, request.reasoning_tokens), (50, 20))

    def test_the_session_counts_cached_and_written_input_as_input(self) -> None:
        reading = self.read([a_claude_request("r1", 0), a_claude_response("r1", 2)])
        (span,) = spans(reading)
        self.assertEqual(span.tokens, (10 + 90 + 900, 900, 50))
        self.assertEqual((span.agent, span.model), (PARENT, "claude-opus-5-5"))

    def test_an_agent_transcript_takes_the_role_its_requests_name(self) -> None:
        source = f"agent:custom:agent-team:{REVIEWER}"
        reading = self.read(
            [a_claude_request("r1", 0, source), a_claude_response("r1", 1)],
            name="agent-abc.jsonl",
        )
        self.assertEqual(spans(reading)[0].agent, REVIEWER)

    def test_an_agent_transcript_that_names_no_role_is_marked_unknown(self) -> None:
        reading = self.read(
            [a_claude_request("r1", 0, "Not A Role"), a_claude_response("r1", 1)],
            name="agent-abc.jsonl",
        )
        self.assertEqual(spans(reading)[0].agent, UNNAMED)

    def test_a_tool_call_runs_from_its_use_to_its_result_and_takes_its_class(
        self,
    ) -> None:
        uses = [
            a_tool_use("t1", "Bash", command=BUILD),
            a_tool_use("t2", "Agent", subagent_type=REVIEWER),
            a_tool_use(
                "t3", "Bash", command="python3 scripts/agent-team/handoff.py route"
            ),
            a_tool_use("t4", "Read", file_path="README.md"),
        ]
        reading = self.read(
            [
                a_claude_request("r1", 0),
                a_claude_response("r1", 1, content=uses),
                a_claude_result("t1", 31),
                a_claude_result("t2", 61),
                a_claude_result("t3", 2),
                a_claude_result("t4", 2, is_error=True),
            ]
        )
        by_class = {call.tool_class: call for call in tool_calls(reading)}
        self.assertEqual(
            set(by_class), {"build_test", "child_wait", "handoff", "other_tools"}
        )
        self.assertEqual(
            by_class["build_test"].ended_at - by_class["build_test"].started_at, 30
        )
        self.assertTrue(by_class["other_tools"].failed)
        self.assertFalse(by_class["build_test"].failed)

    def test_a_request_with_no_response_and_an_api_error_both_count_as_failed(
        self,
    ) -> None:
        reading = self.read(
            [
                a_claude_request("unanswered", 0),
                a_claude_request("refused", 1),
                a_claude_response("refused", 2, api_error=True, output=0),
            ]
        )
        self.assertEqual(
            [request.failed for request in requests(reading)], [True, True]
        )

    def test_a_transcript_with_no_request_yields_no_session(self) -> None:
        self.assertEqual(self.read([{"type": "user", "timestamp": at(0)}]).events, ())

    def test_an_empty_transcript_yields_no_session(self) -> None:
        self.assertEqual(self.read([]).events, ())


class NamesOfAnotherForm(unittest.TestCase):
    """A record that states a list where a name belongs is read, and the name is no known one."""

    def setUp(self) -> None:
        self.folder = a_folder(self)

    def test_a_claude_tool_call_without_a_name_is_another_tool(self) -> None:
        call = {"type": "tool_use", "id": "u1", "name": NO_NAME, "input": {}}
        records = [
            a_claude_request("r1", 0),
            a_claude_response("r1", 2, content=[call]),
            a_claude_result("u1", 3),
        ]

        reading = claude_reading([write_lines(self.folder / "root.jsonl", records)])

        self.assertEqual(
            [call.tool_class for call in tool_calls(reading)], ["other_tools"]
        )

    def test_a_codex_record_and_tool_call_without_a_name_are_read(self) -> None:
        records = [
            a_codex_meta("t1"),
            {"type": NO_NAME, "timestamp": at(1), "payload": {}},
            a_codex_item("function_call", "c1", 2, name=NO_NAME),
            a_codex_item("function_call_output", "c1", 3),
            a_codex_usage("t1", 4),
        ]

        reading = codex_reading([write_lines(self.folder / "rollout-a.jsonl", records)])

        self.assertEqual(
            [call.tool_class for call in tool_calls(reading)], ["other_tools"]
        )

    def test_a_vibe_entry_and_tool_call_without_a_name_are_read(self) -> None:
        entries = [
            a_turn(an_action(1), 0),
            {"type": NO_NAME, "createdAt": START_MS},
            an_effect("file_system.bash", 1_000, 2_000)
            | {"detail": {"toolName": NO_NAME}},
        ]
        session = self.folder / ROOT
        (session / "chunks").mkdir(parents=True)
        (session / "chunks" / "a.json").write_text(
            json.dumps(entries), encoding="utf-8"
        )
        (session / "listing-summary.json").write_text(
            json.dumps(a_summary(ROOT)), encoding="utf-8"
        )

        reading = vibe_reading(self.folder, ROOT)

        self.assertEqual(
            [call.tool_class for call in tool_calls(reading)], ["other_tools"]
        )


def a_codex_meta(thread: str, role: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"id": thread, "thread_source": "user"}
    if role:
        payload.update(thread_source="subagent", agent_role=role)
    return {"type": "session_meta", "timestamp": at(0), "payload": payload}


def a_codex_item(kind: str, call: str, when: float, **fields: Any) -> dict[str, Any]:
    inherited = fields.pop("inherited", False)
    return {
        "type": "response_item",
        "timestamp": at(when),
        "payload": {"type": kind, "call_id": call, **fields},
        "metadata": {"inherited_user_message": inherited},
    }


def a_codex_turn(when: float) -> dict[str, Any]:
    return {
        "type": "event_msg",
        "timestamp": at(when),
        "payload": {"type": "task_started"},
    }


def a_codex_usage(thread: str, when: float, output: int = 40) -> dict[str, Any]:
    usage = {
        "input_tokens": 1000,
        "cached_input_tokens": 900,
        "output_tokens": output,
        "reasoning_output_tokens": 7,
    }
    payload = {"thread_id": thread, "model": "gpt-6.3-astra", "usage": usage}
    return {"type": "token_usage_record", "timestamp": at(when), "payload": payload}


class CodexThreadFile(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = a_folder(self)

    def read(self, records: list[dict[str, Any]]) -> Any:
        return codex_reading([write_lines(self.folder / "rollout-a.jsonl", records)])

    def test_a_request_starts_at_the_latest_input_before_its_usage_record(self) -> None:
        reading = self.read(
            [
                a_codex_meta("t1"),
                a_codex_turn(1),
                a_codex_usage("t1", 4),
                a_codex_item("function_call", "c1", 4, name="exec", input="ls"),
                a_codex_item("function_call_output", "c1", 6),
                a_codex_usage("t1", 9),
            ]
        )
        durations = [r.ended_at - r.started_at for r in requests(reading)]
        self.assertEqual(durations, [3, 3])
        (span,) = spans(reading)
        self.assertEqual(span.tokens, (2000, 1800, 80))
        self.assertEqual((span.agent, span.model), (PARENT, "gpt-6.3-astra"))

    def test_an_agents_thread_takes_the_role_its_record_states(self) -> None:
        reading = self.read(
            [a_codex_meta("t2", REVIEWER), a_codex_turn(1), a_codex_usage("t2", 2)]
        )
        self.assertEqual(spans(reading)[0].agent, REVIEWER)

    def test_the_history_an_agent_inherited_from_its_parent_is_skipped(self) -> None:
        reading = self.read(
            [
                a_codex_meta("t2", REVIEWER),
                a_codex_item(
                    "function_call", "old", 0, name="exec", input=BUILD, inherited=True
                ),
                a_codex_item("function_call_output", "old", 0, inherited=True),
                a_codex_turn(1),
                a_codex_usage("t2", 2),
            ]
        )
        self.assertEqual(tool_calls(reading), [])

    def test_a_usage_record_of_another_thread_is_no_request_of_this_one(self) -> None:
        reading = self.read(
            [
                a_codex_meta("t1"),
                a_codex_turn(1),
                a_codex_usage("other", 2),
                a_codex_usage("t1", 3),
            ]
        )
        self.assertEqual(len(requests(reading)), 1)

    def test_a_wait_for_an_agent_and_a_build_command_take_their_class(self) -> None:
        reading = self.read(
            [
                a_codex_meta("t1"),
                a_codex_turn(1),
                a_codex_item("function_call", "w", 1, name="wait_agent"),
                a_codex_item("function_call_output", "w", 41),
                a_codex_item(
                    "custom_tool_call", "b", 41, name="exec", input=f'run("{BUILD}")'
                ),
                a_codex_item("custom_tool_call_output", "b", 51),
                a_codex_usage("t1", 52),
            ]
        )
        seconds = {c.tool_class: c.ended_at - c.started_at for c in tool_calls(reading)}
        self.assertEqual(seconds, {"child_wait": 40, "build_test": 10})

    def test_a_poll_of_a_running_command_counts_as_build_time_after_a_build_started(
        self,
    ) -> None:
        define_poll = 'store("poll","async id=>tools.write_stdin({session_id:id})")'
        poll = 'await eval(load("poll"))(7)'
        reading = self.read(
            [
                a_codex_meta("t1"),
                a_codex_turn(1),
                a_codex_item(
                    "custom_tool_call", "p0", 1, name="exec", input=define_poll
                ),
                a_codex_item("custom_tool_call_output", "p0", 2),
                a_codex_item(
                    "custom_tool_call", "b", 2, name="exec", input=f'run("{BUILD}")'
                ),
                a_codex_item("custom_tool_call_output", "b", 3),
                a_codex_item("custom_tool_call", "p1", 3, name="exec", input=poll),
                a_codex_item("custom_tool_call_output", "p1", 33),
                a_codex_usage("t1", 34),
            ]
        )
        classes = [call.tool_class for call in tool_calls(reading)]
        self.assertEqual(classes, ["other_tools", "build_test", "build_test"])

    def test_a_thread_file_with_no_request_yields_no_session(self) -> None:
        self.assertEqual(self.read([a_codex_meta("t1"), a_codex_turn(1)]).events, ())


def a_summary(root: str, preview: str = "", definition: str = "") -> dict[str, Any]:
    usage = {"inputTokens": 9000, "cachedInputTokens": 8000, "outputTokens": 500}
    session = {"rootSessionId": root, "tokenUsage": usage, "preview": preview}
    metadata = {"subagent_template_digest": definition}
    return {"entry": {"session": session, "metadata": metadata}}


def an_effect(name: str, start_ms: int, end_ms: int, **detail: Any) -> dict[str, Any]:
    succeeded = detail.pop("success", True)
    status = detail.pop("process", None)
    output = {"structured_content": {"processId": "process-1", "status": status}}
    return {
        "type": "effect",
        "id": f"effect-{name}-{start_ms}",
        "createdAt": START_MS + start_ms,
        "updatedAt": START_MS + end_ms,
        "detail": {"toolName": name, **detail},
        "state": {
            "display": {"success": succeeded},
            "output": output if status else {},
        },
    }


def a_turn(action: str, at_ms: int) -> dict[str, Any]:
    stamp = START_MS + at_ms
    return {
        "type": "message",
        "role": "assistant",
        "id": f"assistant-{action}",
        "createdAt": stamp,
        "updatedAt": stamp,
    }


def an_action(number: int) -> str:
    return f"00000000-0000-0000-0000-{number:012d}"


def a_journal_request(
    action: str, start_ms: int, end_ms: int, **usage: int
) -> list[dict[str, Any]]:
    """The journal records of one request: a clock reading, the intent, the result, and its delivery."""
    stated = {
        "output_tokens": usage.get("output", 200),
        "reasoning_tokens": usage.get("reasoning", 150),
    }
    return [
        {
            "type": "core_input",
            "payload": {
                "input": {
                    "determinism": {"time_unix_ms": START_MS + start_ms},
                    "command": {},
                }
            },
        },
        {
            "type": "action_intent",
            "payload": {"action_id": action, "kind": "completion"},
        },
        {
            "type": "action_result",
            "payload": {"action_id": action, "result": {"result": {"usage": stated}}},
        },
        {
            "type": "core_input",
            "payload": {
                "input": {
                    "determinism": {"time_unix_ms": START_MS + end_ms},
                    "command": {"action_id": action},
                }
            },
        },
    ]


class VibeStore(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = a_folder(self)

    def session(self, name: str, entries: list[dict[str, Any]], **stated: str) -> Path:
        folder = self.folder / name
        (folder / "chunks").mkdir(parents=True)
        (folder / "chunks" / "a.json").write_text(json.dumps(entries), encoding="utf-8")
        (folder / "listing-summary.json").write_text(
            json.dumps(a_summary(ROOT, **stated)), encoding="utf-8"
        )
        return folder

    def root_session(self, *entries: dict[str, Any]) -> Path:
        folder = self.session(ROOT, [a_turn(an_action(1), 0), *entries])
        meta = {"config": {"active_model": "mistral-5-flash"}}
        (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return folder

    def test_a_sessions_wait_for_the_model_is_its_span_less_its_tool_calls(
        self,
    ) -> None:
        self.root_session(
            an_effect("file_system.bash", 10_000, 40_000, input={"command": BUILD}),
            an_effect("file_system.bash", 30_000, 50_000, input={"command": "ls"}),
            a_turn(an_action(2), 100_000),
        )
        (span,) = spans(vibe_reading(self.folder, ROOT))
        self.assertEqual(span.model_seconds, 100 - 40)
        self.assertEqual(span.requests, 2)
        self.assertEqual(span.tokens, (9000, 8000, 500))
        self.assertEqual((span.agent, span.model), (PARENT, "mistral-5-flash"))

    def test_a_started_session_takes_the_agent_its_spawn_call_names(self) -> None:
        spawn = an_effect(
            "agents.spawn", 0, 100, childSessionId=CHILD, input={"agent": REVIEWER}
        )
        self.root_session(spawn)
        self.session(CHILD, [a_turn(an_action(3), 500)])
        agents = {
            span.session: span.agent for span in spans(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(agents, {ROOT: PARENT, CHILD: REVIEWER})

    def test_a_wait_a_build_and_a_refused_call_take_their_class_and_result(
        self,
    ) -> None:
        self.root_session(
            an_effect("self.wait", 0, 9_000),
            an_effect("file_system.bash", 9_000, 12_000, input={"command": BUILD}),
            an_effect("skill.read", 12_000, 12_001, success=False),
        )
        calls = {
            call.tool_class: call
            for call in tool_calls(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(set(calls), {"child_wait", "build_test", "other_tools"})
        self.assertTrue(calls["other_tools"].failed)

    def test_a_wait_counts_as_build_time_while_a_background_build_runs(self) -> None:
        self.root_session()
        self.session(
            CHILD,
            [
                an_effect(
                    "process.start",
                    1_000,
                    1_500,
                    input={"command": BUILD},
                    process="running",
                ),
                an_effect("self.wait", 2_000, 62_000),
                an_effect("process.output", 62_000, 82_000, process="completed"),
                an_effect("self.wait", 90_000, 390_000),
            ],
        )
        calls = [
            c for c in tool_calls(vibe_reading(self.folder, ROOT)) if c.session == CHILD
        ]
        self.assertEqual(
            [call.tool_class for call in calls],
            ["build_test", "build_test", "build_test", "child_wait"],
        )

    def test_a_read_of_a_background_process_that_is_no_build_is_another_tool_call(
        self,
    ) -> None:
        self.root_session(
            an_effect(
                "process.start",
                1_000,
                1_500,
                input={"command": "sleep 5"},
                process="running",
            ),
            an_effect("process.output", 2_000, 7_000, process="completed"),
        )
        classes = {
            call.tool_class for call in tool_calls(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(classes, {"other_tools"})

    def test_a_wait_that_returns_early_ends_the_background_build(self) -> None:
        self.root_session()
        self.session(
            CHILD,
            [
                an_effect(
                    "process.start",
                    1_000,
                    1_500,
                    input={"command": BUILD},
                    process="running",
                ),
                an_effect("self.wait", 2_000, 15_000, input={"timeout_ms": 300_000}),
                an_effect("self.wait", 20_000, 320_000, input={"timeout_ms": 300_000}),
            ],
        )
        calls = [
            c for c in tool_calls(vibe_reading(self.folder, ROOT)) if c.session == CHILD
        ]
        self.assertEqual(
            [call.tool_class for call in calls],
            ["build_test", "build_test", "child_wait"],
        )

    def test_a_session_whose_start_call_never_settled_is_named_by_its_task(
        self,
    ) -> None:
        task = "You are dispatched on slice REQ-VIS-003\n\nas the reviewer of its documents."
        self.root_session(
            an_effect("agents.spawn", 0, 100, input={"agent": REVIEWER, "task": task})
        )
        self.session(
            CHILD,
            [a_turn(an_action(3), 500)],
            preview=task.replace("\n", " ")[:60] + "…",
        )
        agents = {
            span.session: span.agent for span in spans(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(agents[CHILD], REVIEWER)

    def test_a_session_whose_start_call_never_settled_runs_the_agent_of_its_definition(
        self,
    ) -> None:
        task = "You are dispatched as a reviewer on slice REQ-VIS-003, round 2."
        first_round = "child-cccccccccccccccccccccccc"
        self.root_session(
            an_effect(
                "agents.spawn",
                0,
                100,
                childSessionId=first_round,
                input={"agent": REVIEWER},
            ),
            an_effect(
                "agents.spawn", 200, 300, input={"agent": REVIEWER, "task": task}
            ),
            an_effect(
                "agents.spawn", 200, 301, input={"agent": "test-reviewer", "task": task}
            ),
        )
        self.session(
            first_round,
            [a_turn(an_action(3), 150)],
            definition="digest-of-the-reviewer",
        )
        self.session(
            CHILD,
            [a_turn(an_action(4), 500)],
            preview=task,
            definition="digest-of-the-reviewer",
        )
        agents = {
            span.session: span.agent for span in spans(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(agents[CHILD], REVIEWER)

    def test_a_task_two_agents_share_names_no_session(self) -> None:
        task = "You are dispatched on slice REQ-VIS-003 for the second review round."
        self.root_session(
            an_effect("agents.spawn", 0, 100, input={"agent": REVIEWER, "task": task}),
            an_effect(
                "agents.spawn", 200, 300, input={"agent": "test-reviewer", "task": task}
            ),
        )
        self.session(CHILD, [a_turn(an_action(3), 500)], preview=task[:60])
        agents = {
            span.session: span.agent for span in spans(vibe_reading(self.folder, ROOT))
        }
        self.assertEqual(agents[CHILD], UNNAMED)

    def test_a_tool_call_with_times_no_run_has_is_left_out_or_ends_as_it_starts(
        self,
    ) -> None:
        beyond = an_effect("file_system.bash", 0, 0)
        beyond["createdAt"] = 10**400
        backwards = an_effect("file_system.bash", 9_000, 1_000)
        worded = {**an_effect("file_system.bash", 5_000, 0), "updatedAt": "later"}
        self.root_session(beyond, backwards, worded)
        durations = [
            c.ended_at - c.started_at
            for c in tool_calls(vibe_reading(self.folder, ROOT))
        ]
        self.assertEqual(durations, [0.0, 0.0])

    def test_a_store_with_more_chunk_files_than_any_run_is_refused(self) -> None:
        self.root_session()
        (self.folder / ROOT / "chunks" / "b.json").write_text("[]", encoding="utf-8")
        with (
            mock.patch.object(vibe_sessions, "MAX_CHUNK_FILES", 1),
            self.assertRaisesRegex(ValueError, "more than 1 chunk files"),
        ):
            vibe_reading(self.folder, ROOT)

    def test_a_link_under_a_sessions_name_is_no_session(self) -> None:
        self.root_session()
        elsewhere = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, elsewhere)
        (elsewhere / "chunks").mkdir()
        (elsewhere / "chunks" / "a.json").write_text(
            json.dumps([a_turn(an_action(8), 0)]), encoding="utf-8"
        )
        (elsewhere / "listing-summary.json").write_text(
            json.dumps(a_summary(ROOT)), encoding="utf-8"
        )
        (self.folder / CHILD).symlink_to(elsewhere)
        self.assertEqual(
            [span.session for span in spans(vibe_reading(self.folder, ROOT))], [ROOT]
        )

    def test_a_session_counts_the_requests_its_journal_shows_beyond_its_turns(
        self,
    ) -> None:
        folder = self.root_session()
        records = [
            record
            for number in (1, 2, 3)
            for record in a_journal_request(
                an_action(number), number * 1_000, number * 1_000 + 500
            )
        ]
        write_lines(folder / "journal" / "0000000000000010.jsonl", records)
        (span,) = spans(vibe_reading(self.folder, ROOT))
        self.assertEqual(span.requests, 3)

    def test_failed_requests_are_stated_only_when_a_watch_kept_every_request(
        self,
    ) -> None:
        folder = self.root_session()
        write_lines(
            folder / "journal" / "0000000000000010.jsonl",
            a_journal_request(an_action(1), 0, 500),
        )
        watch = self.folder / "watched.jsonl"
        watch.write_text(
            WatchedRequest(
                ROOT, an_action(1), START_MS, START_MS + 500, 200, 150, False
            ).as_line(),
            encoding="utf-8",
        )
        self.assertFalse(vibe_reading(self.folder, ROOT).reports.failed_requests)
        self.assertTrue(vibe_reading(self.folder, ROOT, watch).reports.failed_requests)

    def test_a_request_the_journal_still_holds_is_read_with_its_tokens(self) -> None:
        folder = self.root_session()
        write_lines(
            folder / "journal" / "0000000000000010.jsonl",
            a_journal_request(an_action(1), 1_000, 4_500),
        )
        reading = vibe_reading(self.folder, ROOT)
        (request,) = requests(reading)
        self.assertEqual(request.ended_at - request.started_at, 3.5)
        self.assertEqual((request.output_tokens, request.reasoning_tokens), (200, 150))
        self.assertEqual(reading.sources.requests, "journal")

    def test_a_watched_request_fills_in_one_the_journal_no_longer_holds(self) -> None:
        folder = self.root_session()
        write_lines(
            folder / "journal" / "0000000000000020.jsonl",
            a_journal_request(an_action(2), 5_000, 6_000),
        )
        trimmed = WatchedRequest(
            ROOT, an_action(1), START_MS, START_MS + 2_000, 300, 100, False
        )
        kept_twice = WatchedRequest(
            ROOT, an_action(2), START_MS + 5_000, START_MS + 6_000, 200, 150, False
        )
        watch = self.folder / "watched.jsonl"
        watch.write_text(trimmed.as_line() + kept_twice.as_line(), encoding="utf-8")
        reading = vibe_reading(self.folder, ROOT, watch)
        self.assertEqual(sorted(r.output_tokens for r in requests(reading)), [200, 300])
        self.assertEqual(reading.sources.requests, "journal-watch")

    def test_a_session_of_another_root_is_left_out(self) -> None:
        self.root_session()
        other = self.session(
            "child-bbbbbbbbbbbbbbbbbbbbbbbb", [a_turn(an_action(9), 0)]
        )
        (other / "listing-summary.json").write_text(
            json.dumps(a_summary("another-root")), encoding="utf-8"
        )
        self.assertEqual(
            [span.session for span in spans(vibe_reading(self.folder, ROOT))], [ROOT]
        )

    def test_a_watch_line_of_another_shape_is_no_request(self) -> None:
        self.assertIsNone(vibe_sessions.watched_request({"session": ROOT}))
        self.assertIsNone(
            vibe_sessions.watched_request(
                {
                    **WatchedRequest(ROOT, "a", 1, 2, 3, 4, False)._asdict(),
                    "ended_ms": "2",
                }
            )
        )


class RunningJournal(unittest.TestCase):
    """A store with one session's journal folder, and a watch polled by the test."""

    def setUp(self) -> None:
        self.folder = a_folder(self)
        self.store = self.folder / "store"
        self.journal = self.store / ROOT / "journal"
        self.journal.mkdir(parents=True)
        self.out = self.folder / "watched.jsonl"
        self.watch = JournalWatch(lambda: self.store, self.out)

    def kept(self) -> list[str]:
        requests = (
            vibe_sessions.watched_request(line)
            for line in session_records.object_lines(self.out)
        )
        return [request.action for request in requests if request]

    def test_a_request_that_ends_in_a_file_removed_since_the_last_poll_is_kept(
        self,
    ) -> None:
        records = a_journal_request(an_action(1), 0, 2_000)
        path = write_lines(self.journal / "0000000000000010.jsonl", records[:-1])
        self.watch.poll()
        with path.open("a", encoding="utf-8") as journal:
            journal.write(json.dumps(records[-1]) + "\n")
        path.unlink()

        self.watch.poll()

        self.assertEqual(self.kept(), [an_action(1)])

    def test_a_line_that_ends_in_a_later_poll_is_read_whole(self) -> None:
        lines = "".join(
            json.dumps(record) + "\n"
            for record in a_journal_request(an_action(1), 0, 2_000)
        )
        path = self.journal / "0000000000000010.jsonl"
        path.write_text(lines[:-40], encoding="utf-8")
        self.watch.poll()
        with path.open("a", encoding="utf-8") as journal:
            journal.write(lines[-40:])

        self.watch.poll()

        self.assertEqual(self.kept(), [an_action(1)])

    def test_a_line_longer_than_any_journal_line_is_dropped_and_the_next_request_kept(
        self,
    ) -> None:
        records = [
            {"type": "core_input", "padding": "x" * 500},
            *a_journal_request(an_action(1), 0, 2_000),
        ]
        write_lines(self.journal / "0000000000000010.jsonl", records)

        with mock.patch.object(vibe_watch, "MAX_LINE_BYTES", 400):
            self.watch.poll()

        self.assertEqual(self.kept(), [an_action(1)])

    def test_a_link_and_a_pipe_in_a_journal_folder_are_not_read(self) -> None:
        target = write_lines(
            self.folder / "outside.jsonl", a_journal_request(an_action(1), 0, 1_000)
        )
        (self.journal / "0000000000000010.jsonl").symlink_to(target)
        os.mkfifo(self.journal / "0000000000000020.jsonl")

        self.watch.poll()

        self.assertFalse(self.out.exists())

    def test_a_journal_folder_that_is_a_link_is_not_read(self) -> None:
        outside = self.folder / "outside"
        write_lines(
            outside / "0000000000000010.jsonl",
            a_journal_request(an_action(1), 0, 1_000),
        )
        (self.store / CHILD).mkdir()
        (self.store / CHILD / "journal").symlink_to(outside)

        self.watch.poll()

        self.assertFalse(self.out.exists())

    def test_a_watch_that_breaks_removes_the_file_it_wrote_and_the_session_goes_on(
        self,
    ) -> None:
        write_lines(
            self.journal / "0000000000000010.jsonl",
            a_journal_request(an_action(10), 0, 1_000),
        )

        with (
            mock.patch.object(vibe_watch, "MAX_FOLLOWED_FILES", 1),
            JournalWatch(lambda: self.store, self.out) as watch,
        ):
            watch.poll()
            written = self.out.exists()
            write_lines(
                self.journal / "0000000000000020.jsonl",
                a_journal_request(an_action(20), 0, 1_000),
            )

        self.assertTrue(written)
        self.assertFalse(self.out.exists())

    def test_a_session_that_ends_is_polled_once_more(self) -> None:
        write_lines(
            self.journal / "0000000000000010.jsonl",
            a_journal_request(an_action(1), 0, 1_000),
        )

        with JournalWatch(lambda: self.store, self.out):
            pass

        self.assertEqual(self.kept(), [an_action(1)])

    def test_a_run_whose_store_never_appears_writes_no_file(self) -> None:
        with JournalWatch(lambda: None, self.out):
            pass
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
