"""Unit suite for the run page's timing section."""

import unittest
from typing import Any

from pages.timing_page import ABSENT, HEADING, SHAPE_SCALE, SHAPE_TICKS, timing_section
from sessions.timing_events import (
    Reading,
    Reports,
    Request,
    SessionSpan,
    Sources,
    TokenTotals,
    ToolCall,
)
from sessions.timing_record import timing_record

START = 1_800_000_000.0
SOURCES = Sources(seconds="chunks", tokens="summary", requests="journal")
OUTPUT_TOKENS = 1000
EVERYTHING_REPORTED = Reports(failed_requests=True, failed_tool_calls=True)


def a_record(
    *requests: Request, reports: Reports = EVERYTHING_REPORTED
) -> dict[str, Any]:
    span = SessionSpan(
        "s1",
        "doc-reviewer",
        "a-model",
        START,
        START + 600,
        TokenTotals(9000, 8000, OUTPUT_TOKENS),
    )
    build = ToolCall("s1", "build_test", START, START + 95)
    return timing_record(
        Reading("vibe", "vibe-store/1", SOURCES, reports, (span, build, *requests))
    )


def a_request(seconds: float, output: int, reasoning: int = 0) -> Request:
    return Request("s1", START, START + seconds, output, reasoning)


def the_row(record: dict[str, Any]) -> list[str]:
    lines = timing_section(record)
    (row,) = [line for line in lines if line.startswith("| `")]
    return [cell.strip() for cell in row.strip("|").split("|")]


class TimingSection(unittest.TestCase):
    def test_a_role_is_one_row_with_its_seconds_by_kind(self) -> None:
        row = the_row(a_record(a_request(3.0, OUTPUT_TOKENS, 250)))
        self.assertEqual(row[:5], ["`doc-reviewer`", "1", "1", "3.0s", "1m 35s"])
        self.assertEqual(row[8:11], ["1,000", "100%", "25%"])

    def test_the_percentiles_lie_in_the_range_of_the_requests(self) -> None:
        short, long = [a_request(3.0, 100)] * 5, [a_request(3.5, 100)] * 5
        row = the_row(a_record(*short, *long))
        self.assertEqual(row[11:13], ["3.4s", "3.9s"])

    def test_a_role_with_fewer_timed_requests_than_ten_states_no_percentile(
        self,
    ) -> None:
        row = the_row(a_record(*[a_request(3.0, OUTPUT_TOKENS // 9)] * 9))
        self.assertEqual(row[11:14], [ABSENT, ABSENT, "`······█············`"])

    def test_a_duration_that_rounds_to_a_minute_is_shown_as_one(self) -> None:
        row = the_row(a_record(a_request(59.96, OUTPUT_TOKENS)))
        self.assertEqual(row[3], "1m 0s")

    def test_the_model_column_is_described_as_the_tool_measures_it(self) -> None:
        (intro,) = [line for line in timing_section(a_record()) if "**Model**" in line]
        self.assertIn("a session's span less its tool calls", intro)

    def test_a_role_whose_timed_requests_carry_too_few_tokens_states_no_percentile(
        self,
    ) -> None:
        row = the_row(a_record(a_request(3.0, OUTPUT_TOKENS // 2)))
        self.assertEqual(row[9:14], ["50%", ABSENT, ABSENT, ABSENT, ABSENT])

    def test_a_failure_count_the_tool_does_not_state_is_marked_absent(self) -> None:
        row = the_row(
            a_record(a_request(3.0, OUTPUT_TOKENS), reports=Reports(False, False))
        )
        self.assertEqual(row[14:], [ABSENT, ABSENT])

    def test_a_duration_that_rounds_to_ten_seconds_shows_no_tenths(self) -> None:
        row = the_row(a_record(a_request(9.96, OUTPUT_TOKENS)))
        self.assertEqual(row[3], "10s")

    def test_the_shape_marks_each_duration_range_by_its_share_of_the_largest(
        self,
    ) -> None:
        three_short = [a_request(0.9, 100)] * 3
        row = the_row(a_record(*three_short, a_request(100.0, 700)))
        self.assertEqual(row[13], "`··█·············▃··`")

    def test_the_drawn_column_is_headed_by_its_unit_and_range(self) -> None:
        section = timing_section(a_record(a_request(3.0, OUTPUT_TOKENS)))
        self.assertTrue(
            any(
                "| histogram<br>0.35 to 256 s<br>`··1······10····100·`"
                "<br>`··│······│······│··` |" in line
                for line in section
            )
        )

    def test_each_scale_label_has_its_middle_or_left_of_middle_digit_over_its_tick(
        self,
    ) -> None:
        for seconds in (1.0, 10.0, 100.0):
            row = the_row(a_record(a_request(seconds, OUTPUT_TOKENS)))
            drawn = row[13].strip("`").index("█")
            label = f"{seconds:g}"
            start = drawn - (len(label) - 1) // 2
            self.assertEqual(SHAPE_SCALE[start : start + len(label)], label, seconds)
            self.assertEqual(SHAPE_SCALE[drawn], label[(len(label) - 1) // 2], seconds)
            self.assertEqual(SHAPE_TICKS[drawn], "│", seconds)
        self.assertEqual(SHAPE_TICKS.count("│"), 3)

    def test_the_label_line_holds_a_dot_wherever_it_holds_no_label(self) -> None:
        # A run of spaces collapses in a viewer, and the labels leave their ticks.
        self.assertEqual(set(SHAPE_SCALE) - set("01"), {"·"})

    def test_the_histogram_column_is_aligned_left_in_the_delimiter_row(self) -> None:
        section = timing_section(a_record(a_request(3.0, OUTPUT_TOKENS)))
        delimiters = next(line for line in section if line.startswith("|:---"))
        self.assertEqual(delimiters.strip("|").split("|")[13], ":---")

    def test_the_scale_is_as_wide_as_the_marks(self) -> None:
        row = the_row(a_record(a_request(3.0, OUTPUT_TOKENS)))
        self.assertEqual(len(SHAPE_SCALE), len(row[13].strip("`")))
        self.assertEqual(len(SHAPE_TICKS), len(row[13].strip("`")))

    def test_a_request_beyond_the_drawn_ranges_is_drawn_in_the_last(self) -> None:
        row = the_row(a_record(a_request(4000.0, OUTPUT_TOKENS)))
        self.assertEqual(row[13], "`" + "·" * 18 + "█`")

    def test_a_record_that_breaks_its_schema_renders_nothing(self) -> None:
        record = a_record(a_request(3.0, OUTPUT_TOKENS))
        record["agents"][0]["agent"] = "| a cell | of its own"
        self.assertEqual(timing_section(record), [])

    def test_a_folder_without_a_record_renders_nothing(self) -> None:
        self.assertEqual(timing_section(None), [])

    def test_the_section_opens_with_its_heading(self) -> None:
        self.assertEqual(timing_section(a_record())[1], HEADING)


if __name__ == "__main__":
    unittest.main()
