"""Unit suite for the command that writes and checks the timing records of recorded runs."""

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import record_timing
from pages import timing_page
from sessions.timing_events import TokenTotals

VERSION = "v9.9.9"
RUN = "2026-12-19-visit-edit-r1"
INPUT, CACHED, OUTPUT = 1000, 900, 50
STATED = TokenTotals(INPUT, CACHED, OUTPUT)
TRANSCRIPT = [
    {
        "type": "api-request",
        "id": "r1",
        "timestamp": "2026-12-19T04:00:00+00:00",
        "querySource": "sdk",
        "params": {"model": "claude-opus-5-5"},
    },
    {
        "type": "assistant",
        "requestRef": "r1",
        "timestamp": "2026-12-19T04:00:03+00:00",
        "message": {
            "usage": {
                "input_tokens": INPUT - CACHED,
                "cache_read_input_tokens": CACHED,
                "output_tokens": OUTPUT,
            }
        },
    },
]


def claude_costs(output: int = OUTPUT) -> dict[str, Any]:
    return {"total": {"total_input": INPUT, "cache_read": CACHED, "output": output}}


class CostRecordShapes(unittest.TestCase):
    def test_a_claude_code_record_states_its_totals_under_total(self) -> None:
        self.assertEqual(timing_page.cost_tokens(claude_costs()), STATED)

    def test_a_codex_record_sums_its_models(self) -> None:
        model = {
            "input_tokens": INPUT / 2,
            "cached_input_tokens": CACHED / 2,
            "output_tokens": OUTPUT / 2,
        }
        halves = {
            name: {key: int(value) for key, value in model.items()}
            for name in ("a", "b")
        }
        self.assertEqual(
            timing_page.cost_tokens({"usage": {"by_model": halves}}), STATED
        )

    def test_a_vibe_record_states_its_totals_under_usage(self) -> None:
        usage = {
            "input_tokens": INPUT,
            "cached_input_tokens": CACHED,
            "output_tokens": OUTPUT,
        }
        self.assertEqual(timing_page.cost_tokens({"usage": usage}), STATED)


class ScratchFolder(unittest.TestCase):
    def test_every_folder_whose_record_names_the_run_is_a_session_of_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp)
            for stamp, recorded in (
                ("a", None),
                ("b", RUN),
                ("c", "another-run"),
                ("d", RUN),
            ):
                (runs / stamp).mkdir()
                (runs / stamp / "vibe-run.json").write_text(
                    json.dumps({"recorded": recorded}), encoding="utf-8"
                )

            found = list(record_timing._scratch_folders(runs, "vibe-run.json", RUN))
            none = list(record_timing._scratch_folders(runs, "vibe-run.json", "no-run"))

        self.assertEqual((found, none), ([runs / "b", runs / "d"], []))


class RecordedRun(unittest.TestCase):
    """A temporary results tree and scratch tree holding one Claude Code run and its saved transcript."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = self.root / "runs" / VERSION / RUN
        self.folder.mkdir(parents=True)
        (self.folder / "manifest.json").write_text("{}", encoding="utf-8")
        (self.folder / "result.json").write_text("{}", encoding="utf-8")
        self.costs(claude_costs())
        transcripts = self.root / "scratch" / "transcripts" / VERSION / f"{RUN}-T040000"
        transcripts.mkdir(parents=True)
        (transcripts / "root.jsonl").write_text(
            "".join(json.dumps(entry) + "\n" for entry in TRANSCRIPT), encoding="utf-8"
        )
        for name, value in (
            ("SCRATCH", self.root / "scratch"),
            ("RUNS_DIR", self.root / "runs"),
        ):
            patch = mock.patch.object(record_timing, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def costs(self, costs: dict[str, Any]) -> None:
        (self.folder / "agent-costs.json").write_text(
            json.dumps(costs), encoding="utf-8"
        )

    def run_command(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = record_timing.main(list(argv))
        return code, out.getvalue()

    def test_a_run_whose_transcript_matches_its_cost_record_gets_its_timing_record(
        self,
    ) -> None:
        code, said = self.run_command("--version", VERSION)
        self.assertEqual(code, 0)
        self.assertIn(f"{VERSION}/{RUN}: written", said)
        record = json.loads((self.folder / "timing.json").read_text(encoding="utf-8"))
        self.assertEqual(timing_page.record_tokens(record), STATED)

    def test_a_transcript_of_other_tokens_than_the_cost_record_writes_nothing(
        self,
    ) -> None:
        self.costs(claude_costs(output=OUTPUT + 1))
        _code, said = self.run_command("--version", VERSION)
        self.assertIn("tokens differ from the cost record's", said)
        self.assertFalse((self.folder / "timing.json").exists())

    def test_a_run_with_no_session_records_on_the_machine_is_skipped_by_name(
        self,
    ) -> None:
        shutil.rmtree(self.root / "scratch")
        _code, said = self.run_command("--version", VERSION)
        self.assertIn(
            f"{RUN}: skipped: its session records are not on this machine", said
        )

    def test_a_record_that_exists_is_left_unless_forced(self) -> None:
        self.run_command("--version", VERSION)
        (self.folder / "timing.json").write_text("{}", encoding="utf-8")
        self.run_command("--version", VERSION)
        self.assertEqual(
            (self.folder / "timing.json").read_text(encoding="utf-8"), "{}"
        )
        self.run_command("--version", VERSION, "--force")
        self.assertNotEqual(
            (self.folder / "timing.json").read_text(encoding="utf-8"), "{}"
        )

    def test_the_check_passes_a_record_that_matches_its_schema_and_costs(self) -> None:
        self.run_command("--version", VERSION)
        code, said = self.run_command("--check")
        self.assertEqual(
            (code, said.strip()),
            (0, "record_timing.py: 1 timing record(s) match their schema and costs"),
        )

    def test_the_check_names_a_record_whose_tokens_left_its_cost_record(self) -> None:
        self.run_command("--version", VERSION)
        self.costs(claude_costs(output=OUTPUT + 1))
        code, said = self.run_command("--check")
        self.assertEqual(code, 1)
        self.assertIn(f"{VERSION}/{RUN}/timing.json: its token totals differ", said)

    def test_the_check_names_a_record_whose_cost_record_is_gone(self) -> None:
        self.run_command("--version", VERSION)
        (self.folder / "agent-costs.json").unlink()
        code, said = self.run_command("--check")
        self.assertEqual(code, 1)
        self.assertIn(
            f"{VERSION}/{RUN}/timing.json: no readable cost record stands beside it",
            said,
        )

    def test_the_check_names_a_record_that_breaks_its_schema(self) -> None:
        (self.folder / "timing.json").write_text(
            '{"schema": "another"}', encoding="utf-8"
        )
        code, said = self.run_command("--check")
        self.assertEqual(code, 1)
        self.assertIn("missing required field 'agents'", said)


if __name__ == "__main__":
    unittest.main()
