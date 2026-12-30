"""Unit suite for the session a run drives: its command, its live ledger, its access records, and its end."""

import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    DETAIL_CHARS,
    LIVE_LINE_CHARS,
    LIVE_MAX_LINES_PER_POLL,
    MAX_LEDGER_BYTES,
    LedgerTail,
    agent_claude_args,
    format_ledger_record,
)

from tests.support import DEEPLY_NESTED_JSON, SOME_REQ_ID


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

    def test_a_record_flood_derives_a_tier_for_the_printed_records_alone(self) -> None:
        for _ in range(LIVE_MAX_LINES_PER_POLL + 10):
            self.append(
                '{"type": "dispatch-start", "author": "feature-implementer",'
                f' "req_id": "{SOME_REQ_ID}"}}\n'
            )

        with mock.patch.object(LedgerTail, "_tier_note", return_value="") as derived:
            self.tail.poll()

        self.assertEqual(derived.call_count, LIVE_MAX_LINES_PER_POLL)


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
    "    arm=SimpleNamespace(marketplace_src=work, plugin='a-plugin',\n"
    "        version=SimpleNamespace(trial=None)),\n"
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
            arm=SimpleNamespace(
                marketplace_src=self.work,
                plugin="a-plugin",
                version=SimpleNamespace(trial=None),
            ),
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


if __name__ == "__main__":
    unittest.main()
