"""Unit suite for the Vibe runner's pure helpers: the entry text, the workspace
rewrites, the command line, the ledger and session readings, and the token usage."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import run_eval
import run_vibe
from run_eval import ERA_ENTRY_PROMPT
from run_vibe import (
    MAX_LEDGER_BYTES,
    SESSION_STORE,
    Caps,
    Deadline,
    cost_usd,
    declare_copy_with_vibe,
    oversized,
    read_ledger,
    read_session,
    read_usage,
    root_session_id,
    run_session,
    session_prompt,
    track_runtime,
    vibe_argv,
    vibe_entry_prompt,
)
from trial_registry import TRIALS

from tests.folders import a_folder

A_LAYOUT = """[harness]
# The channel that installed the runtime.
channel = "marketplace"
tools = ["claude"]

[paths]
src = "src"
"""


class EntryText(unittest.TestCase):
    def test_the_vibe_form_keeps_every_routing_sentence_of_the_bench(self):
        routing = ERA_ENTRY_PROMPT.split(". ", 1)[1]

        self.assertTrue(vibe_entry_prompt("AGENTS.md").endswith(routing))

    def test_the_vibe_form_names_the_rules_file_and_no_plugin(self):
        entry = vibe_entry_prompt("AGENTS.md")

        self.assertIn("(AGENTS.md)", entry)
        self.assertNotIn("plugin", entry)

    def test_a_trial_is_not_sent_to_the_teams_coordinator(self):
        prompt = session_prompt("Fix the pager.", TRIALS["agent-generalist"])

        self.assertIn("(AGENTS.md)", prompt)
        self.assertNotIn("pipeline", prompt)
        self.assertTrue(prompt.endswith("Fix the pager."))

    def test_a_trial_to_be_recorded_is_refused(self):
        args = SimpleNamespace(trial="agent-generalist", version="v0.8.1")

        with self.assertRaisesRegex(RuntimeError, "stays local"):
            run_vibe.named_trial(args)

    def test_the_entry_text_comes_before_the_frozen_prompt(self):
        self.assertEqual(
            session_prompt("Fix the pager."),
            vibe_entry_prompt("AGENTS.md") + "\n\nFix the pager.",
        )


class TrialRoute(unittest.TestCase):
    def test_the_answer_comes_from_the_engine_the_session_could_not_change(self):
        workdir = a_folder(self) / "work"
        engine = workdir / "scripts" / "agent-team" / "route.py"

        def install(_workdir, _model):
            engine.parent.mkdir(parents=True)
            engine.write_text("as installed", encoding="utf-8")
            return "a-build"

        trial = SimpleNamespace(
            name="a-trial", engine="route.py", apply_to_project=install
        )
        run_vibe.install_trial(trial, workdir, workdir.parent / "run.log", "a-model")
        engine.write_text("as the session left it", encoding="utf-8")

        with mock.patch.object(run_vibe, "route_answer") as asked:
            asked.side_effect = lambda _workdir, path: (path.read_text(), "a-rule")
            answer = run_vibe.trial_route(trial, workdir)

        self.assertEqual(answer["decision"], "as installed")


class LayoutRewrite(unittest.TestCase):
    def test_the_layout_declares_the_copy_channel_and_the_vibe_surface(self):
        harness = tomllib.loads(declare_copy_with_vibe(A_LAYOUT))["harness"]

        self.assertEqual(harness, {"channel": "copy", "tools": ["claude", "vibe"]})

    def test_every_other_line_is_kept(self):
        rewritten = declare_copy_with_vibe(A_LAYOUT)

        self.assertIn("# The channel that installed the runtime.", rewritten)
        self.assertEqual(tomllib.loads(rewritten)["paths"], {"src": "src"})

    def test_a_layout_without_a_tools_line_is_refused(self):
        with self.assertRaises(RuntimeError):
            declare_copy_with_vibe(A_LAYOUT.replace('tools = ["claude"]\n', ""))


class IgnoreFile(unittest.TestCase):
    BLOCK = "# Ledger\n.scratch/\n\n# Harness runtime — not committed.\n.claude/agents/*\nschemas/scratch/*\n"

    def test_the_runtime_lines_are_dropped_and_every_other_line_is_kept(self):
        text = "build/\n.scratch/\n.claude/agents/*\n!.claude/agents/mine.md\nschemas/scratch/*\n"

        self.assertEqual(
            track_runtime(text, self.BLOCK),
            "build/\n.scratch/\n!.claude/agents/mine.md\n",
        )

    def test_a_file_without_runtime_lines_is_unchanged(self):
        self.assertEqual(
            track_runtime("build/\n.scratch/", self.BLOCK), "build/\n.scratch/"
        )

    def test_the_shipped_block_names_the_runtime_lines(self):
        shipped = (run_vibe.REPO / run_vibe.RUNTIME_IGNORE_BLOCK).read_text(
            encoding="utf-8"
        )

        self.assertEqual(
            track_runtime(".scratch/\n.claude/agents/*\n", shipped), ".scratch/\n"
        )

    def test_the_engine_lines_of_either_form_are_dropped(self):
        for line in ("scripts/agent-team/*", "scripts/agent-team/handoff.py"):
            with self.subTest(line=line):
                self.assertEqual(
                    track_runtime(f"{line}\nscripts/mine.log\n", self.BLOCK),
                    "scripts/mine.log\n",
                )

    def test_a_block_without_a_runtime_section_is_refused(self):
        with self.assertRaises(RuntimeError):
            track_runtime("build/\n", "# Ledger\n.scratch/\n")


class CommandLine(unittest.TestCase):
    def test_the_caps_reach_vibe_dev_and_the_prompt_comes_last(self):
        argv = vibe_argv("Fix the pager.", Caps(250, 20.0, 60))

        self.assertEqual(argv[0], "vibe-dev")
        self.assertEqual(argv[argv.index("--max-turns") + 1], "250")
        self.assertEqual(argv[argv.index("--max-price") + 1], "20")
        self.assertEqual(argv[argv.index("--time-limit") + 1], "3600")
        self.assertEqual(argv[-2:], ["-p", "Fix the pager."])

    def test_the_root_runs_the_pinned_model_unless_another_is_named(self):
        pinned = vibe_argv("Fix the pager.", Caps(250, 20.0, 60))
        named = vibe_argv("Fix the pager.", Caps(250, 20.0, 60), "another-model")

        self.assertEqual(pinned[pinned.index("--model") + 1], run_vibe.ROOT_MODEL)
        self.assertEqual(named[named.index("--model") + 1], "another-model")
        self.assertIn(run_vibe.ROOT_MODEL, run_vibe.PRICES)

    def test_the_pinned_model_is_priced_as_the_scaffolded_config_prices_it(self):
        # Vibe's --max-price cap reads the config and the estimate this table.
        config = tomllib.loads(
            (run_vibe.REPO / "harness/init/core/.vibe/config.toml").read_text(
                encoding="utf-8"
            )
        )
        (entry,) = (
            model for model in config["models"] if model["alias"] == run_vibe.ROOT_MODEL
        )
        self.assertEqual(
            run_vibe.Price(
                entry["input_price"], entry["cached_input_price"], entry["output_price"]
            ),
            run_vibe.PRICES[run_vibe.ROOT_MODEL],
        )


class Readings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.file = Path(self.dir.name) / "lines.jsonl"

    def write(self, *records):
        self.file.write_text(
            "".join(json.dumps(record) + "\n" for record in records),
            encoding="utf-8",
        )
        return self.file

    def test_a_ledger_that_opens_with_a_recorded_decision_is_routed_first(self):
        reading = read_ledger(
            self.write(
                {"type": "intake-decision"},
                {"type": "route-decision", "start": "abc1234"},
                {"type": "dispatch-start"},
            )
        )

        self.assertTrue(reading.routed_first)
        self.assertTrue(reading.start_recorded)
        self.assertEqual(reading.records, 3)

    def test_a_dispatch_before_any_decision_is_not_routed_first(self):
        reading = read_ledger(
            self.write(
                {"type": "intake-decision"},
                {"type": "dispatch-start"},
                {"type": "route-decision"},
            )
        )

        self.assertFalse(reading.routed_first)
        self.assertFalse(reading.start_recorded)

    def test_each_review_plan_reads_as_risk_scope_roster_size_and_fail_closed(self):
        reading = read_ledger(
            self.write(
                {
                    "type": "review-plan",
                    "risk": "high",
                    "scope": "full-diff",
                    "roster": ["a", "b", "c", "d"],
                    "rationale": "review input not provable; full battery (fail-closed)",
                },
                {"type": "review-feedback", "verdict": "approved"},
                {"type": "review-feedback", "verdict": "blocked"},
            )
        )

        self.assertEqual(reading.review_plans, ("high full-diff 4 fail-closed",))
        self.assertEqual((reading.approvals, reading.blocks), (1, 1))

    def test_a_missing_ledger_reads_as_empty(self):
        reading = read_ledger(Path(self.dir.name) / "absent.jsonl")

        self.assertEqual(reading.records, 0)
        self.assertFalse(reading.routed_first)

    def test_a_line_that_is_not_json_is_skipped(self):
        self.file.write_text('not json\n{"type": "route-decision"}\n', encoding="utf-8")

        self.assertEqual(read_ledger(self.file).records, 1)

    def test_each_agent_start_is_listed_in_order(self):
        reading = read_session(
            self.write(
                {"detail": {"toolName": "agents.spawn", "agentName": "doc-reviewer"}},
                {"detail": {"toolName": "agents.spawn", "agentName": "doc-reviewer-2"}},
            )
        )

        self.assertEqual(reading.spawned, ("doc-reviewer", "doc-reviewer-2"))

    def test_the_last_routing_decision_names_how_the_slice_closed(self):
        reading = read_ledger(
            self.write(
                {"type": "route-decision", "rule": "grade"},
                {"type": "route-decision", "rule": "feature-complete"},
                {"type": "grader-verdict"},
            )
        )

        self.assertEqual(reading.closing_rule, "feature-complete")

    def test_a_deeply_nested_line_is_skipped(self):
        self.file.write_text(
            "[" * 200_000 + "\n" + json.dumps({"type": "route-decision"}) + "\n",
            encoding="utf-8",
        )

        self.assertEqual(read_ledger(self.file).records, 1)

    def test_a_file_past_the_bound_is_reported_as_oversized(self):
        self.file.write_bytes(b" " * (MAX_LEDGER_BYTES + 1))

        self.assertTrue(oversized(self.file))
        self.assertFalse(oversized(Path(self.dir.name) / "absent.jsonl"))

    def test_a_message_to_an_agent_and_a_guard_denial_are_counted_apart(self):
        reading = read_session(
            self.write(
                {"detail": {"toolName": "agents.send_message"}},
                {
                    "type": "notice",
                    "message": "Denied tool 'send_message' (strict)",
                    "detail": {"hookName": "sendmessage-continue-only"},
                },
            )
        )

        self.assertEqual((reading.messages, reading.denied_messages), (1, 1))


ROOT = "0704ed82-8dd6"


def a_summary(root, tokens):
    counted, cached, written = tokens
    return {
        "entry": {
            "session": {
                "rootSessionId": root,
                "tokenUsage": {
                    "inputTokens": counted,
                    "cachedInputTokens": cached,
                    "outputTokens": written,
                },
            }
        }
    }


class TokenUsage(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.state = Path(self.dir.name)
        self.store = self.state / "work-abc" / SESSION_STORE

    def plant(self, session, summary, model="mistral-large-4-0"):
        folder = self.store / session
        folder.mkdir(parents=True)
        (folder / "listing-summary.json").write_text(
            json.dumps(summary), encoding="utf-8"
        )
        if session == ROOT:
            (folder / "meta.json").write_text(
                json.dumps({"config": {"active_model": model}}), encoding="utf-8"
            )

    def test_the_root_and_its_subagents_are_summed(self):
        self.plant(ROOT, a_summary(ROOT, (1_000_000, 900_000, 10_000)))
        self.plant("child-1", a_summary(ROOT, (500_000, 400_000, 5_000)))

        usage = read_usage(self.state, ROOT)

        self.assertEqual(
            (usage.sessions, usage.input_tokens, usage.cached_input_tokens),
            (2, 1_500_000, 1_300_000),
        )
        self.assertEqual(usage.output_tokens, 15_000)
        self.assertEqual(usage.model, "mistral-large-4-0")

    def test_cached_input_is_priced_apart_from_fresh_input(self):
        # 100k fresh at $0.70, 900k cached at $0.07, 10k output at $2.10, per million.
        self.assertEqual(
            cost_usd("mistral-large-4-0", (1_000_000, 900_000, 10_000)), 0.154
        )

    def test_cached_input_past_the_input_count_has_no_cost(self):
        self.assertIsNone(cost_usd("mistral-large-4-0", (100, 900, 0)))

    def test_a_model_the_table_lacks_has_tokens_and_no_cost(self):
        self.plant(ROOT, a_summary(ROOT, (10, 0, 1)), model="another-model")

        usage = read_usage(self.state, ROOT)

        self.assertEqual(usage.input_tokens, 10)
        self.assertIsNone(usage.cost_usd)

    def test_a_store_without_the_root_session_yields_no_usage(self):
        self.assertIsNone(read_usage(self.state, ROOT))

    def test_one_unreadable_summary_yields_no_usage_instead_of_a_partial_sum(self):
        self.plant(ROOT, a_summary(ROOT, (10, 0, 1)))
        self.plant("child-1", {"entry": {"session": {"rootSessionId": ROOT}}})

        self.assertIsNone(read_usage(self.state, ROOT))

    def test_a_session_without_a_summary_yields_no_usage_instead_of_a_partial_sum(self):
        self.plant(ROOT, a_summary(ROOT, (10, 0, 1)))
        (self.store / "child-1").mkdir()

        self.assertIsNone(read_usage(self.state, ROOT))

    def test_a_token_count_beyond_any_session_yields_no_usage(self):
        self.plant(ROOT, a_summary(ROOT, (10**400, 0, 1)))

        self.assertIsNone(read_usage(self.state, ROOT))

    def test_a_session_of_another_root_yields_no_usage(self):
        self.plant(ROOT, a_summary(ROOT, (10, 0, 1)))
        self.plant("child-1", a_summary("another-root", (10, 0, 1)))

        self.assertIsNone(read_usage(self.state, ROOT))

    def test_the_root_session_id_is_the_first_events(self):
        stream = self.state / "session.jsonl"
        stream.write_text(
            json.dumps({"sessionId": ROOT}) + "\n" + json.dumps({"sessionId": "x"}),
            encoding="utf-8",
        )

        self.assertEqual(root_session_id(stream), ROOT)

    def test_a_session_id_that_is_no_plain_id_is_refused(self):
        stream = self.state / "session.jsonl"
        stream.write_text(json.dumps({"sessionId": "../../etc"}), encoding="utf-8")

        self.assertIsNone(root_session_id(stream))


# A stand-in for the launcher: it starts a child of its own, records the
# child's pid, and outlives the session's time limit.
A_SESSION_WITH_A_CHILD = (
    "import subprocess, sys, time\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
    "open('child.pid', 'w').write(str(child.pid))\n"
    "time.sleep(60)\n"
)
A_SESSION_DEAF_TO_TERM = (
    "import signal, time\n"
    "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
    "time.sleep(60)\n"
)
# A stand-in whose child ignores the first signal while it ends itself.
A_SESSION_WITH_A_DEAF_CHILD = (
    "import subprocess, sys, time\n"
    "deaf = 'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'\n"
    "child = subprocess.Popen([sys.executable, '-c', deaf])\n"
    "open('child.pid', 'w').write(str(child.pid))\n"
    "time.sleep(60)\n"
)
A_SHORT_LIMIT_S = 2.0
A_SHORT_GRACE_S = 1.0
A_MOMENT_FOR_THE_EXIT_S = 0.5


def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


# What the launcher's exit path does, at the start of a stand-in session.
THE_LAUNCHER_REPORTS = (
    "import os; open(os.environ['AGENT_DEV_EXIT_FILE'], 'w').write('{word}\\n'); "
)


class SessionTimeout(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.work = Path(self.td.name)

    def run_script(self, script: str, reports: bool = True):
        """Run a script as the session; by default it first reports as a launcher that removed its container."""
        if reports:
            script = THE_LAUNCHER_REPORTS.format(word="removed") + script
        return run_session(
            [sys.executable, "-c", script],
            self.work,
            self.work,
            Deadline(A_SHORT_LIMIT_S, A_SHORT_GRACE_S),
        )

    def test_a_group_of_exited_members_is_signalled_without_an_error(self):
        exited = subprocess.Popen(
            [sys.executable, "-c", "pass"], start_new_session=True
        )
        self.addCleanup(exited.wait)
        # Not waited for: the group holds one exited member.
        time.sleep(A_MOMENT_FOR_THE_EXIT_S)

        run_eval.signal_group(exited.pid, signal.SIGKILL)

    def test_a_timed_out_session_takes_its_child_with_it(self):
        result = self.run_script(A_SESSION_WITH_A_CHILD)
        child = int((self.work / "child.pid").read_text(encoding="utf-8"))
        deadline = time.monotonic() + 5
        while is_alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertEqual((result["status"], result["stopped"]), ("timeout", True))
        self.assertFalse(is_alive(child))

    def child_is_gone(self) -> bool:
        child = int((self.work / "child.pid").read_text(encoding="utf-8"))
        deadline = time.monotonic() + 5
        while is_alive(child) and time.monotonic() < deadline:
            time.sleep(0.05)
        return not is_alive(child)

    def test_a_child_that_ignores_the_first_signal_does_not_outlive_the_session(self):
        result = self.run_script(A_SESSION_WITH_A_DEAF_CHILD)
        self.assertEqual((result["status"], result["stopped"]), ("timeout", True))
        self.assertTrue(self.child_is_gone())

    def test_an_interrupted_runner_takes_the_session_with_it(self):
        real_wait = subprocess.Popen.wait
        interrupted = []

        def interrupted_once(proc, timeout=None):
            if interrupted:
                return real_wait(proc, timeout=timeout)
            interrupted.append(True)
            pid_file = self.work / "child.pid"
            deadline = time.monotonic() + 5
            while not pid_file.exists() and time.monotonic() < deadline:
                time.sleep(0.05)
            time.sleep(0.2)
            raise KeyboardInterrupt

        with (
            mock.patch.object(subprocess.Popen, "wait", interrupted_once),
            self.assertRaises(KeyboardInterrupt),
        ):
            self.run_script(A_SESSION_WITH_A_CHILD)
        self.assertTrue(self.child_is_gone())

    def test_a_session_that_ignores_the_first_signal_is_killed_and_reported(self):
        result = self.run_script(A_SESSION_DEAF_TO_TERM)
        self.assertEqual((result["status"], result["stopped"]), ("timeout", False))

    def test_a_session_whose_launcher_reports_the_container_left_is_not_stopped(self):
        result = self.run_script(THE_LAUNCHER_REPORTS.format(word="left"))

        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["stopped"])

    def test_a_session_whose_launcher_left_no_report_is_not_stopped(self):
        # A launcher killed from outside runs no exit path.
        result = self.run_script("print('done')", reports=False)

        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["stopped"])

    def test_text_on_the_sessions_error_stream_does_not_decide(self):
        said = "the session container x was not removed, so it may still run"
        result = self.run_script(f"import sys; print({said!r}, file=sys.stderr)")

        self.assertTrue(result["stopped"])

    def test_the_session_is_named_a_file_of_its_own_for_its_access_records(self):
        self.run_script(
            "import os; open(os.environ['AGENT_DEV_EGRESS_FILE'], 'w').write('x')"
        )

        self.assertEqual(
            (self.work / run_vibe.EGRESS_FILE).read_text(encoding="utf-8"), "x"
        )

    def test_access_records_of_an_earlier_session_are_removed_first(self):
        (self.work / run_vibe.EGRESS_FILE).write_text("earlier\n", encoding="utf-8")

        self.run_script("print('done')")

        self.assertFalse((self.work / run_vibe.EGRESS_FILE).exists())

    def test_a_report_from_an_earlier_session_is_not_read(self):
        (self.work / run_vibe.EXIT_FILE).write_text("removed\n", encoding="ascii")

        result = self.run_script("print('done')", reports=False)

        self.assertFalse(result["stopped"])

    def test_a_session_that_ends_in_time_is_completed(self):
        result = self.run_script("print('done')")
        self.assertEqual(
            (result["status"], result["exit"], result["stopped"]),
            ("completed", 0, True),
        )


if __name__ == "__main__":
    unittest.main()
