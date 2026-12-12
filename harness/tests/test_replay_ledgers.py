#!/usr/bin/env python3
"""The ledger replay: every prefix in path order, and a tree replayed against itself yields no difference."""

import contextlib
import io
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _loader import ROOT, load

REPO = ROOT.parent

replay = load("replay_ledgers", "replay-ledgers.py")
differential = load("differential", "differential.py")

USAGE_EXIT = 2
A_WAIT_S = 5
# The trees a replay with a stand-in for the per-ledger call never reads.
SOME_TREES = differential.Trees(REPO, REPO)
A_LINE = '{"type": "prd-entry", "req_id": "REQ-A-001", "author": "product-requirements-expert"}'
ANOTHER_LINE = '{"type": "design-block", "req_id": "REQ-A-001", "verdict": "covered"}'


def a_runs_directory(tmp):
    runs = Path(tmp) / "runs"
    for version, name in (
        ("v0.4.1", "b-task"),
        ("v0.4.1", "a-task"),
        ("v0.3.0", "z-task"),
    ):
        folder = runs / version / name
        folder.mkdir(parents=True)
        (folder / "handoff.jsonl").write_text(A_LINE + "\n", encoding="utf-8")
    return runs


def a_tree_that_answers_otherwise(tmp):
    """Build a baseline tree whose handoff command prints one fixed line for every command."""
    tree = Path(tmp) / "other-tree"
    engines = differential.engine_source(REPO).relative_to(REPO)
    (tree / engines).mkdir(parents=True)
    (tree / engines / differential.HANDOFF).write_text(
        'print("another answer")\n', encoding="utf-8"
    )
    (tree / differential.SAMPLE).mkdir(parents=True)
    return tree


class NamedLedgers(io.StringIO):
    """A stand-in for stderr that tells when two ledgers have been named as replayed."""

    def __init__(self):
        super().__init__()
        self.both_others = threading.Event()

    def write(self, text):
        written = super().write(text)
        if self.getvalue().count("replayed ") == 2:
            self.both_others.set()
        return written


def a_difference(label):
    outcome = differential.Outcome(0, "", "")
    return differential.Difference(label, outcome, outcome)


def run_main(arguments):
    """Run the replay over three one-line ledgers; return its exit code and what it printed."""
    out = io.StringIO()
    with (
        tempfile.TemporaryDirectory() as tmp,
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        runs = a_runs_directory(tmp)
        code = replay.main(["replay-ledgers.py", *arguments, "--ledgers", str(runs)])
    return code, out.getvalue()


class Prefixes(unittest.TestCase):
    def test_every_prefix_is_yielded_newline_terminated(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "handoff.jsonl"
            ledger.write_text(A_LINE + "\n" + ANOTHER_LINE, encoding="utf-8")

            self.assertEqual(
                list(replay.prefixes(ledger)),
                [
                    (1, (A_LINE + "\n").encode()),
                    (2, (A_LINE + "\n" + ANOTHER_LINE + "\n").encode()),
                ],
            )

    def test_an_empty_ledger_has_no_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "handoff.jsonl"
            ledger.write_bytes(b"")

            self.assertEqual(list(replay.prefixes(ledger)), [])


class Ledgers(unittest.TestCase):
    def test_run_folders_are_found_in_path_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs = a_runs_directory(tmp)

            found = [str(p.relative_to(runs)) for p in replay.ledgers(runs)]

            self.assertEqual(
                found,
                [
                    "v0.3.0/z-task/handoff.jsonl",
                    "v0.4.1/a-task/handoff.jsonl",
                    "v0.4.1/b-task/handoff.jsonl",
                ],
            )


class Replay(unittest.TestCase):
    def test_a_tree_against_itself_yields_no_difference(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "handoff.jsonl"
            ledger.write_text(A_LINE + "\n" + ANOTHER_LINE + "\n", encoding="utf-8")
            trees = differential.Trees(REPO, REPO)

            self.assertEqual(replay.replay_ledger(ledger, trees, Path(tmp)), [])

    def test_a_replay_told_the_run_has_ended_compares_nothing_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "handoff.jsonl"
            ledger.write_text(A_LINE + "\n", encoding="utf-8")
            trees = differential.Trees(a_tree_that_answers_otherwise(tmp), REPO)

            self.assertEqual(
                replay.replay_ledger(ledger, trees, Path(tmp), lambda: True), []
            )
            self.assertNotEqual(replay.replay_ledger(ledger, trees, Path(tmp)), [])

    def test_a_run_over_several_ledgers_counts_them_and_finds_no_difference(self):
        code, out = run_main(["--baseline", str(REPO)])

        self.assertEqual((code, out), (0, "3 ledgers, 0 differences\n"))

    def test_differences_print_in_the_ledgers_order_and_fail_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = a_tree_that_answers_otherwise(tmp)
            code, out = run_main(["--baseline", str(other)])

        lines = out.splitlines()
        named = [line.split()[1] for line in lines if line.startswith("DIFF ")]
        runs = [Path(name).parent.name for name in named]
        self.assertEqual(code, 1)
        self.assertEqual(
            runs, [run for run in ("z-task", "a-task", "b-task") for _ in range(4)]
        )
        self.assertEqual(lines[-1], "3 ledgers, 12 differences")

    def test_every_ledger_is_replayed_in_a_folder_of_its_own_under_its_runs_name(self):
        seen = {}

        def replay_one(ledger, _trees, folder, _run_ended):
            seen[ledger] = (folder, folder.is_dir())
            return []

        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            recorded = replay.ledgers(a_runs_directory(tmp))
            result = replay.replay_ledgers(recorded, SOME_TREES, replay_one)

        self.assertEqual(
            [ledger.task.label for ledger in result.finished],
            ["v0.3.0/z-task", "v0.4.1/a-task", "v0.4.1/b-task"],
        )
        self.assertCountEqual(seen, recorded)
        self.assertTrue(all(is_dir for _, is_dir in seen.values()))
        self.assertEqual(len({folder for folder, _ in seen.values()}), len(recorded))

    def test_differences_print_in_the_ledgers_order_whichever_finished_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorded = replay.ledgers(a_runs_directory(tmp))
            replayed = {ledger: threading.Event() for ledger in recorded}

            def replay_one(ledger, _trees, _folder, _run_ended):
                # Each ledger waits for the one after it, so they finish last first.
                at = recorded.index(ledger)
                if at + 1 < len(recorded):
                    replayed[recorded[at + 1]].wait(A_WAIT_S)
                replayed[ledger].set()
                return [a_difference(ledger.parent.name)]

            out = io.StringIO()
            with (
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                replay.replay_ledgers(recorded, SOME_TREES, replay_one)

        self.assertEqual(
            [line for line in out.getvalue().splitlines() if line.startswith("DIFF")],
            ["DIFF z-task", "DIFF a-task", "DIFF b-task"],
        )

    def test_a_ledger_that_cannot_be_replayed_still_leaves_the_others_differences(
        self,
    ):
        with tempfile.TemporaryDirectory() as tmp:
            recorded = replay.ledgers(a_runs_directory(tmp))
            named = NamedLedgers()

            def replay_one(ledger, _trees, _folder, _run_ended):
                if ledger is recorded[0]:
                    named.both_others.wait(A_WAIT_S)
                    raise OSError("unreadable")
                return [a_difference(ledger.parent.name)]

            out = io.StringIO()
            with (
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(named),
                self.assertRaises(OSError),
            ):
                replay.replay_ledgers(recorded, SOME_TREES, replay_one)

        self.assertEqual(
            [line for line in out.getvalue().splitlines() if line.startswith("DIFF")],
            ["DIFF a-task", "DIFF b-task"],
        )

    def test_a_tree_without_the_entry_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                replay.main(["replay-ledgers.py", "--baseline", tmp]), USAGE_EXIT
            )

    def test_an_empty_runs_directory_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = replay.main(
                ["replay-ledgers.py", "--baseline", str(REPO), "--ledgers", tmp]
            )

            self.assertEqual(code, USAGE_EXIT)


if __name__ == "__main__":
    unittest.main()
