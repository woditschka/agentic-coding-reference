"""Unit suite for the Vibe runner's pure helpers: the entry text, the workspace
rewrites, the command line, the ledger and session readings, and the token usage."""

import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from run_eval import ERA_ENTRY_PROMPT
from run_vibe import (
    MAX_LEDGER_BYTES,
    SESSION_STORE,
    Caps,
    cost_usd,
    declare_copy_with_vibe,
    oversized,
    read_ledger,
    read_session,
    read_usage,
    root_session_id,
    session_prompt,
    vibe_argv,
    vibe_entry_prompt,
)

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

    def test_the_entry_text_comes_before_the_frozen_prompt(self):
        self.assertEqual(
            session_prompt("Fix the pager."),
            vibe_entry_prompt("AGENTS.md") + "\n\nFix the pager.",
        )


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


class CommandLine(unittest.TestCase):
    def test_the_caps_reach_vibe_dev_and_the_prompt_comes_last(self):
        argv = vibe_argv("Fix the pager.", Caps(250, 20.0, 60))

        self.assertEqual(argv[0], "vibe-dev")
        self.assertEqual(argv[argv.index("--max-turns") + 1], "250")
        self.assertEqual(argv[argv.index("--max-price") + 1], "20")
        self.assertEqual(argv[argv.index("--time-limit") + 1], "3600")
        self.assertEqual(argv[-2:], ["-p", "Fix the pager."])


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


if __name__ == "__main__":
    unittest.main()
