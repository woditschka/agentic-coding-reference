"""Unit suite for the Codex runner's pure helpers: the workspace's tool list,
the command line, the session reading, and the token usage with its price."""

import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

import run_codex
from run_codex import (
    PRICES,
    ROOT_MODEL,
    SHORT_CONTEXT_TOKENS,
    TOOLS,
    Caps,
    Tokens,
    agent_thread_ids,
    codex_argv,
    cost_usd,
    read_session,
    read_thread,
    read_usage,
    root_thread_id,
    run_task,
)
from run_vibe import Setup, declare_copy_with_tools
from tool_runs import Destination

from tests.folders import a_folder

ROOT = "01a26b79-d537-7041-a4fe-701deb027b98"
CHILD = "01a26b79-f7d5-7ae1-a440-d9bd99188a53"
OTHER_ROOT = "01a26b77-ef3a-7c30-b01a-2d6fadf75401"
ASTRA, SOL = "gpt-6.3-astra", "gpt-6.2-sol"

A_LAYOUT = """[harness]
channel = "marketplace"
tools = ["claude"]
"""


def a_meta(thread, session=ROOT, **more):
    return {
        "type": "session_meta",
        "payload": {"id": thread, "session_id": session, **more},
    }


def usage_of(input_tokens, cached, output):
    return {
        "input_tokens": input_tokens,
        "cached_input_tokens": cached,
        "cache_write_input_tokens": 0,
        "output_tokens": output,
        "reasoning_output_tokens": 0,
    }


def a_request(thread, model, *counts):
    payload = {
        "thread_id": thread,
        "model": model,
        "usage": usage_of(*counts),
    }
    return {"type": "token_usage_record", "payload": payload}


def a_total(input_tokens, cached, output):
    info = {"total_token_usage": usage_of(input_tokens, cached, output)}
    return {"type": "event_msg", "payload": {"type": "token_count", "info": info}}


def a_thread(thread, model, *counts, **meta):
    """The records of a thread that made one request."""
    return (
        a_meta(thread, **meta),
        a_request(thread, model, *counts),
        a_total(*counts),
    )


class LayoutRewrite(unittest.TestCase):
    def test_the_layout_declares_the_copy_channel_and_the_codex_surface(self):
        harness = tomllib.loads(declare_copy_with_tools(A_LAYOUT, TOOLS))["harness"]

        self.assertEqual(harness, {"channel": "copy", "tools": ["claude", "codex"]})


class CommandLine(unittest.TestCase):
    def test_the_session_is_a_headless_exec_and_the_prompt_comes_last(self):
        argv = codex_argv("Fix the pager.", ROOT_MODEL)

        self.assertEqual(argv[0], "codex-dev")
        self.assertEqual(argv[-1], "Fix the pager.")
        self.assertIn("--json", argv)

    def test_no_prompt_waits_for_an_answer(self):
        argv = codex_argv("Fix the pager.", ROOT_MODEL)

        self.assertEqual(argv[argv.index("--ask-for-approval") + 1], "never")

    def test_the_approval_setting_comes_before_the_exec_word(self):
        argv = codex_argv("Fix the pager.", ROOT_MODEL)

        self.assertLess(argv.index("--ask-for-approval"), argv.index("exec"))

    def test_the_project_files_and_its_hooks_are_trusted_for_the_run(self):
        argv = codex_argv("Fix the pager.", ROOT_MODEL)

        self.assertIn("--trust", argv)
        self.assertIn("--dangerously-bypass-hook-trust", argv)

    def test_the_root_is_pinned_to_the_higher_tier_of_the_agent_heads(self):
        argv = codex_argv("Fix the pager.", ROOT_MODEL)

        self.assertEqual(argv[argv.index("--model") + 1], ASTRA)
        self.assertIn(ROOT_MODEL, PRICES)

    def test_a_named_model_reaches_codex(self):
        argv = codex_argv("Fix the pager.", SOL)

        self.assertEqual(argv[argv.index("--model") + 1], SOL)


class CodexStore:
    """The state folder in which Codex CLI keeps one file per thread."""

    def __init__(self, root):
        self.root = root
        self.day = root / "work-abc" / "sessions" / "2026" / "12" / "13"

    def plant(self, thread, *records, name=None):
        self.day.mkdir(parents=True, exist_ok=True)
        path = self.day / (name or f"rollout-2026-12-13T10-00-00-{thread}.jsonl")
        path.write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )
        return path


class SessionStream(unittest.TestCase):
    def setUp(self):
        self.store = CodexStore(a_folder(self))

    def stream(self, *events):
        return self.store.plant("stream", *events, name="session.jsonl")

    def test_the_root_thread_id_is_the_start_events(self):
        stream = self.stream(
            {"type": "item.completed", "item": {"type": "error"}},
            {"type": "thread.started", "thread_id": ROOT},
        )

        self.assertEqual(root_thread_id(stream), ROOT)

    def test_a_thread_id_that_is_no_plain_id_is_refused(self):
        stream = self.stream({"type": "thread.started", "thread_id": "../../etc"})

        self.assertIsNone(root_thread_id(stream))

    def test_a_stream_without_a_start_event_names_no_thread(self):
        self.assertIsNone(root_thread_id(self.stream({"type": "turn.started"})))

    def test_each_agent_start_and_each_other_agent_call_is_counted(self):
        def collab(tool, receivers):
            item = {
                "type": "collab_tool_call",
                "tool": tool,
                "receiver_thread_ids": receivers,
            }
            return {"type": "item.completed", "item": item}

        stream = self.stream(
            collab("spawn_agent", [CHILD]),
            collab("spawn_agent", [OTHER_ROOT]),
            collab("wait", []),
            {
                "type": "item.started",
                "item": {"type": "collab_tool_call", "tool": "wait"},
            },
        )

        reading = read_session(stream)

        self.assertEqual(reading.spawned, 2)
        self.assertEqual(reading.agent_tools, {"spawn_agent": 2, "wait": 1})

    def test_turns_failed_turns_and_errors_are_counted_apart(self):
        stream = self.stream(
            {"type": "turn.completed", "usage": {}},
            {"type": "turn.failed", "error": {"message": "x"}},
            {"type": "error", "message": "x"},
            {"type": "item.completed", "item": {"type": "error", "message": "x"}},
        )

        reading = read_session(stream)

        self.assertEqual(
            (reading.turns, reading.failed_turns, reading.errors), (1, 1, 2)
        )

    def test_the_notice_the_runners_own_flag_causes_is_no_error(self):
        notice = "`--dangerously-bypass-hook-trust` is enabled."
        stream = self.stream(
            {"type": "item.completed", "item": {"type": "error", "message": notice}},
            {"type": "item.completed", "item": {"type": "error", "message": "x"}},
        )

        self.assertEqual(read_session(stream).errors, 1)

    def test_each_started_agents_thread_is_named(self):
        def spawn(receivers):
            item = {"tool": "spawn_agent", "receiver_thread_ids": receivers}
            return {"type": "item.completed", "item": item}

        stream = self.stream(
            spawn([CHILD]),
            spawn([OTHER_ROOT]),
            {
                "type": "item.completed",
                "item": {"tool": "wait", "receiver_thread_ids": ["x"]},
            },
        )

        self.assertEqual(agent_thread_ids(stream), {CHILD, OTHER_ROOT})

    def test_an_item_that_is_no_object_is_skipped(self):
        reading = read_session(self.stream({"type": "item.completed", "item": "x"}))

        self.assertEqual(reading.spawned, 0)


class ThreadFile(unittest.TestCase):
    def setUp(self):
        self.store = CodexStore(a_folder(self))

    def test_each_request_is_counted_under_its_model(self):
        path = self.store.plant(
            ROOT,
            a_meta(ROOT),
            a_request(ROOT, ASTRA, 100, 40, 10),
            a_request(ROOT, ASTRA, 200, 160, 20),
            a_total(300, 200, 30),
        )

        astra = read_thread(path).by_model[ASTRA]

        self.assertEqual(astra.requests, 2)
        self.assertEqual(astra.tokens, Tokens(300, 200, 0, 30, 0))

    def test_an_agents_file_keeps_its_own_identity_over_its_parents(self):
        path = self.store.plant(
            CHILD,
            a_meta(CHILD, agent_role="code-quality-reviewer", forked_from_id=ROOT),
            a_meta(ROOT),
            a_request(CHILD, SOL, 100, 0, 10),
            a_total(100, 0, 10),
        )

        thread = read_thread(path)

        self.assertEqual(thread.role, "code-quality-reviewer")
        self.assertEqual(list(thread.by_model), [SOL])

    def test_a_request_of_another_thread_is_not_this_threads(self):
        path = self.store.plant(
            CHILD,
            a_meta(CHILD),
            a_request(ROOT, ASTRA, 900, 0, 90),
            a_request(CHILD, SOL, 100, 0, 10),
            a_total(100, 0, 10),
        )

        self.assertEqual(list(read_thread(path).by_model), [SOL])

    def test_requests_that_do_not_add_up_to_the_stated_total_are_no_reading(self):
        path = self.store.plant(
            ROOT,
            a_meta(ROOT),
            a_request(ROOT, ASTRA, 100, 40, 10),
            a_total(300, 200, 30),
        )

        self.assertIsNone(read_thread(path))

    def test_a_count_record_without_a_total_keeps_the_earlier_one(self):
        empty = {"type": "event_msg", "payload": {"type": "token_count", "info": None}}
        path = self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 100, 40, 10), empty)

        self.assertEqual(read_thread(path).by_model[ASTRA].tokens.input, 100)

    def test_a_thread_that_made_no_request_used_nothing(self):
        path = self.store.plant(CHILD, a_meta(CHILD, agent_role="test-reviewer"))

        self.assertEqual(read_thread(path).by_model, {})

    def test_a_file_without_a_thread_record_is_no_thread(self):
        self.assertIsNone(read_thread(self.store.plant(ROOT, a_total(0, 0, 0))))

    def test_a_line_that_is_not_json_is_skipped(self):
        path = self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 100, 40, 10))
        with path.open("a", encoding="utf-8") as handle:
            handle.write('{"type": "event_msg", "payload": {"type": "token_count"\n')

        self.assertEqual(read_thread(path).by_model[ASTRA].tokens.input, 100)

    def test_a_request_count_that_is_no_whole_number_is_no_reading(self):
        for bad in (-1, 1.5, True, "7", 10**13):
            with self.subTest(bad=bad):
                path = self.store.plant(
                    ROOT,
                    a_meta(ROOT),
                    a_request(ROOT, ASTRA, bad, 0, 0),
                    a_total(0, 0, 0),
                )

                self.assertIsNone(read_thread(path))

    def test_cache_writes_and_reasoning_tokens_are_read_from_their_own_keys(self):
        usage = {
            **usage_of(100, 40, 10),
            "cache_write_input_tokens": 7,
            "reasoning_output_tokens": 3,
        }
        request = {
            "type": "token_usage_record",
            "payload": {"thread_id": ROOT, "model": ASTRA, "usage": usage},
        }
        total = {
            "type": "event_msg",
            "payload": {"type": "token_count", "info": {"total_token_usage": usage}},
        }
        path = self.store.plant(ROOT, a_meta(ROOT), request, total)

        self.assertEqual(
            read_thread(path).by_model[ASTRA].tokens, Tokens(100, 40, 7, 10, 3)
        )

    def test_a_count_that_equals_its_total_and_is_no_plain_count_is_no_reading(self):
        for bad in (True, 10**13):
            with self.subTest(bad=bad):
                path = self.store.plant(
                    ROOT,
                    a_meta(ROOT),
                    a_request(ROOT, ASTRA, bad, 0, 0),
                    a_total(bad, 0, 0),
                )

                self.assertIsNone(read_thread(path))

    def test_a_file_past_the_size_bound_is_no_reading(self):
        path = self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 100, 40, 10))

        with mock.patch.object(run_codex, "MAX_THREAD_FILE_BYTES", 10):
            self.assertIsNone(read_thread(path))

    def test_a_deeply_nested_line_is_skipped(self):
        path = self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 100, 40, 10))
        with path.open("a", encoding="utf-8") as handle:
            handle.write('{"type": "token_count", "payload": ' + "[" * 200_000 + "\n")

        self.assertEqual(read_thread(path).by_model[ASTRA].tokens.input, 100)

    def test_a_link_under_a_thread_files_name_is_not_followed(self):
        real = self.store.plant(
            ROOT, *a_thread(ROOT, ASTRA, 100, 40, 10), name="elsewhere"
        )
        link = self.store.day / f"rollout-2026-12-13T10-00-00-{ROOT}.jsonl"
        link.symlink_to(real)

        self.assertIsNone(read_thread(link))

    def test_a_pipe_under_a_thread_files_name_is_not_opened(self):
        self.store.day.mkdir(parents=True)
        pipe = self.store.day / f"rollout-2026-12-13T10-00-00-{ROOT}.jsonl"
        os.mkfifo(pipe)

        self.assertIsNone(read_thread(pipe))

    def test_an_empty_first_thread_record_is_not_replaced_by_the_parents(self):
        empty = {"type": "session_meta", "payload": {}}
        path = self.store.plant(CHILD, empty, a_meta(ROOT))

        self.assertIsNone(read_thread(path).thread_id)

    def test_a_request_that_names_no_model_is_no_reading(self):
        request = a_request(ROOT, ASTRA, 100, 0, 10)
        del request["payload"]["model"]
        path = self.store.plant(ROOT, a_meta(ROOT), request, a_total(100, 0, 10))

        self.assertIsNone(read_thread(path))


class TokenUsage(unittest.TestCase):
    def setUp(self):
        self.store = CodexStore(a_folder(self))

    def test_the_root_and_its_agents_are_summed_by_model(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000_000, 900_000, 10_000))
        self.store.plant(
            CHILD,
            *a_thread(CHILD, SOL, 100_000, 80_000, 5_000, agent_role="test-reviewer"),
        )
        self.store.plant(
            OTHER_ROOT,
            *a_thread(
                OTHER_ROOT, SOL, 100_000, 80_000, 5_000, agent_role="doc-reviewer"
            ),
        )

        usage = read_usage(self.store.root, ROOT)

        self.assertEqual(usage.threads, 3)
        self.assertEqual(usage.roles, ("doc-reviewer", "test-reviewer"))
        self.assertEqual(usage.by_model[ASTRA].requests, 1)
        self.assertEqual(usage.by_model[SOL].input_tokens, 200_000)
        self.assertEqual(usage.by_model[SOL].output_tokens, 10_000)

    def test_the_run_costs_the_sum_over_its_models(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 100_000, 0, 0))
        self.store.plant(CHILD, *a_thread(CHILD, SOL, 100_000, 0, 0))

        usage = read_usage(self.store.root, ROOT)

        self.assertEqual(
            usage.cost_usd,
            round((PRICES[ASTRA].short.input + PRICES[SOL].short.input) / 10, 4),
        )

    def test_a_request_past_the_short_context_bound_is_counted_and_priced_long(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000_000, 0, 0))

        astra = read_usage(self.store.root, ROOT).by_model[ASTRA]

        self.assertEqual(astra.long_context_requests, 1)
        self.assertEqual(astra.cost_usd, PRICES[ASTRA].long.input)

    def test_a_model_the_table_lacks_has_tokens_and_the_run_no_cost(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, *a_thread(CHILD, "gpt-9", 2_000, 0, 20))

        usage = read_usage(self.store.root, ROOT)

        self.assertEqual(usage.by_model["gpt-9"].input_tokens, 2_000)
        self.assertIsNone(usage.by_model["gpt-9"].cost_usd)
        self.assertIsNotNone(usage.by_model[ASTRA].cost_usd)
        self.assertIsNone(usage.cost_usd)

    def test_a_thread_that_made_no_request_is_counted_and_adds_nothing(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, a_meta(CHILD, agent_role="test-reviewer"))

        usage = read_usage(self.store.root, ROOT)

        self.assertEqual(usage.threads, 2)
        self.assertEqual(list(usage.by_model), [ASTRA])

    def test_two_requests_within_the_bound_are_not_priced_as_one_past_it(self):
        self.store.plant(
            ROOT,
            a_meta(ROOT),
            a_request(ROOT, ASTRA, 200_000, 0, 0),
            a_request(ROOT, ASTRA, 200_000, 0, 0),
            a_total(400_000, 0, 0),
        )

        astra = read_usage(self.store.root, ROOT).by_model[ASTRA]

        self.assertEqual(astra.long_context_requests, 0)
        self.assertEqual(astra.cost_usd, round(PRICES[ASTRA].short.input * 0.4, 4))

    def test_a_thread_stored_twice_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, *a_thread(CHILD, SOL, 1_000, 0, 10))
        self.store.plant(
            CHILD,
            *a_thread(CHILD, SOL, 1_000, 0, 10),
            name=f"rollout-2026-12-13T10-00-09-{CHILD}.jsonl",
        )

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_root_file_that_states_another_thread_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(CHILD, ASTRA, 1_000, 0, 10))

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_started_agent_without_a_thread_file_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))

        self.assertIsNone(read_usage(self.store.root, ROOT, frozenset({CHILD})))

    def test_every_started_agent_with_its_file_is_summed(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, *a_thread(CHILD, SOL, 1_000, 0, 10))

        self.assertEqual(
            read_usage(self.store.root, ROOT, frozenset({CHILD})).threads, 2
        )

    def test_a_store_past_the_size_bound_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, *a_thread(CHILD, SOL, 1_000, 0, 10))

        with mock.patch.object(run_codex, "MAX_STORE_BYTES", 500):
            self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_file_that_is_no_thread_file_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, *a_thread(CHILD, SOL, 1_000, 0, 10), name="notes.jsonl")

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_store_without_the_root_thread_yields_no_usage(self):
        self.store.plant(CHILD, *a_thread(CHILD, ASTRA, 1_000, 0, 10))

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_thread_of_another_root_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, a_meta(CHILD, session=OTHER_ROOT))

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_one_unreadable_thread_yields_no_usage_instead_of_a_partial_sum(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, a_total(0, 0, 0))

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_a_compressed_thread_file_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.plant(CHILD, name=f"rollout-2026-12-13T10-00-01-{CHILD}.jsonl.zst")

        self.assertIsNone(read_usage(self.store.root, ROOT))

    def test_the_root_thread_in_two_projects_yields_no_usage(self):
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))
        self.store.day = (
            self.store.root / "work-def" / "sessions" / "2026" / "12" / "13"
        )
        self.store.plant(ROOT, *a_thread(ROOT, ASTRA, 1_000, 0, 10))

        self.assertIsNone(read_usage(self.store.root, ROOT))


class Pricing(unittest.TestCase):
    def test_cached_input_and_cache_writes_are_priced_apart_from_fresh_input(self):
        request = Tokens(input=150_000, cached_input=50_000, cache_write=50_000)
        price = PRICES[ASTRA].short

        self.assertAlmostEqual(
            cost_usd(ASTRA, request),
            (price.input + price.cached_input + price.cache_write) / 20,
        )

    def test_reasoning_tokens_are_not_priced_on_top_of_the_output(self):
        request = Tokens(output=1_000_000, reasoning_output=600_000)

        self.assertEqual(cost_usd(SOL, request), PRICES[SOL].short.output)

    def test_a_request_past_the_bound_pays_the_long_rate_on_every_part(self):
        request = Tokens(input=300_000, output=1_000_000)
        price = PRICES[ASTRA].long

        self.assertAlmostEqual(
            cost_usd(ASTRA, request), price.input * 0.3 + price.output
        )

    def test_a_request_at_the_bound_is_priced_short(self):
        request = Tokens(input=SHORT_CONTEXT_TOKENS)

        self.assertAlmostEqual(cost_usd(SOL, request), PRICES[SOL].short.input * 0.272)

    def test_parts_that_exceed_the_input_have_no_price(self):
        self.assertIsNone(
            cost_usd(ASTRA, Tokens(input=100, cached_input=80, cache_write=30))
        )

    def test_a_model_the_table_lacks_has_no_price(self):
        self.assertIsNone(cost_usd("gpt-9", Tokens(input=100)))


class HeldOutOracles(unittest.TestCase):
    def run_with(self, session):
        task = mock.Mock(id="a-task", prompt="Fix the pager.", oracles=["one"])
        names = (
            "load_config",
            "resolve_base",
            "make_workspace",
            "install_harness",
            "commit_baseline",
            "seed_intake",
            "restore_build_entrypoints",
            "GradleBuild",
        )
        with (
            tempfile.TemporaryDirectory() as folder,
            mock.patch.multiple(
                run_codex,
                **dict.fromkeys(names, mock.DEFAULT),
                cell_gradle_home=lambda _name: Path(folder) / "gradle-cell",
                run_session=mock.Mock(return_value=session),
                run_oracle=mock.Mock(return_value={"oracle_passed": True}),
            ),
        ):
            return run_task(
                task, Caps(60), Setup(ROOT_MODEL), Destination(Path(folder))
            )

    def test_a_session_that_was_stopped_has_its_held_out_test_run(self):
        result = self.run_with({"status": "timeout", "stopped": True})

        self.assertEqual(result["oracle"], {"oracle_passed": True})

    def test_a_session_that_had_to_be_killed_has_no_held_out_test_run(self):
        result = self.run_with({"status": "timeout", "stopped": False})

        self.assertNotIn("oracle", result)


if __name__ == "__main__":
    unittest.main()
