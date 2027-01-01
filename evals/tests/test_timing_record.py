"""Unit suite for the timing record: the histogram, the fold of events into agent entries, and the schema."""

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

from pages import timing_histogram
from pages.timing_histogram import Sample, histogram_of, stored_histogram
from sessions import timing_record
from sessions.timing_events import (
    PARENT,
    Reading,
    Reports,
    Request,
    SessionSpan,
    Sources,
    TokenTotals,
    ToolCall,
)

FOUR_SECONDS = 4.0
BUCKET_ENDING_AT_FOUR = 3
SOME_TOKENS = TokenTotals(input=1000, cached_input=800, output=300)
SOME_SOURCES = Sources(seconds="chunks", tokens="summary", requests="journal")
EVERYTHING_REPORTED = Reports(failed_requests=True, failed_tool_calls=True)
NOTHING_REPORTED = Reports(failed_requests=False, failed_tool_calls=False)
START = 1_800_000_000.0
IMPLEMENTER = "feature-implementer"


def a_span(
    session: str = "s1", agent: str = IMPLEMENTER, **changes: object
) -> SessionSpan:
    span = SessionSpan(
        session=session,
        agent=agent,
        model="a-model",
        started_at=START,
        ended_at=START + 100,
        tokens=SOME_TOKENS,
    )
    return dataclasses.replace(span, **changes)  # type: ignore[arg-type]


def a_request(session: str = "s1", seconds: float = 2.0, **changes: object) -> Request:
    request = Request(
        session, START, START + seconds, output_tokens=100, reasoning_tokens=40
    )
    return dataclasses.replace(request, **changes)  # type: ignore[arg-type]


def a_reading(*events: object, reports: Reports = EVERYTHING_REPORTED) -> Reading:
    return Reading(
        "claude", "claude-transcript/1", SOME_SOURCES, reports, tuple(events)
    )  # type: ignore[arg-type]


def the_entry(*events: object, reports: Reports = EVERYTHING_REPORTED) -> dict:
    (entry,) = timing_record.timing_record(a_reading(*events, reports=reports))[
        "agents"
    ]
    return entry


class BucketBounds(unittest.TestCase):
    def test_a_duration_on_a_bound_falls_in_the_bucket_that_ends_there(self) -> None:
        self.assertEqual(
            timing_histogram.bucket_index(FOUR_SECONDS), BUCKET_ENDING_AT_FOUR
        )
        self.assertEqual(
            timing_histogram.upper_bound(BUCKET_ENDING_AT_FOUR), FOUR_SECONDS
        )

    def test_a_duration_just_past_a_bound_falls_in_the_next_bucket(self) -> None:
        self.assertEqual(
            timing_histogram.bucket_index(FOUR_SECONDS + 0.01),
            BUCKET_ENDING_AT_FOUR + 1,
        )

    def test_a_duration_of_zero_is_refused_with_its_value(self) -> None:
        with self.assertRaisesRegex(ValueError, "0.0 seconds"):
            timing_histogram.bucket_index(0.0)

    def test_a_duration_beyond_the_buckets_falls_in_the_nearest_one(self) -> None:
        self.assertEqual(
            (timing_histogram.bucket_index(1e-9), timing_histogram.bucket_index(1e12)),
            (timing_histogram.FIRST_BUCKET, timing_histogram.LAST_BUCKET),
        )


class RequestHistogram(unittest.TestCase):
    def test_requests_of_one_range_share_a_bucket_and_add_their_tokens(self) -> None:
        histogram = histogram_of([Sample(3.0, 50, 10), Sample(3.5, 70, 20)])
        (bucket,) = histogram.buckets
        self.assertEqual(
            (bucket.requests, bucket.output_tokens, bucket.reasoning_tokens),
            (2, 120, 30),
        )
        self.assertAlmostEqual(bucket.seconds, 6.5)

    def test_the_median_lies_within_the_bucket_that_holds_the_middle_request(
        self,
    ) -> None:
        histogram = histogram_of(
            [Sample(seconds, 1, 0) for seconds in (1.0, 3.0, 50.0)]
        )
        median = histogram.quantile(0.5)
        assert median is not None
        self.assertGreater(
            median, timing_histogram.upper_bound(BUCKET_ENDING_AT_FOUR - 1)
        )
        self.assertLessEqual(median, FOUR_SECONDS)

    def test_a_histogram_of_no_request_has_no_quantile(self) -> None:
        self.assertIsNone(histogram_of([]).quantile(0.5))

    def test_the_stored_form_reads_back_to_the_same_buckets(self) -> None:
        histogram = histogram_of([Sample(0.5, 5, 0), Sample(8.0, 9, 9)])
        self.assertEqual(stored_histogram(histogram.as_json()), histogram)


class StoredHistogramRelations(unittest.TestCase):
    def setUp(self) -> None:
        self.stored = histogram_of([Sample(1.0, 10, 4), Sample(9.0, 20, 5)]).as_json()

    def test_a_built_histogram_breaks_no_relation(self) -> None:
        self.assertEqual(timing_histogram.relation_errors(self.stored), [])

    def test_columns_of_unequal_length_are_named(self) -> None:
        self.stored["seconds"].append(1.0)
        self.assertEqual(
            timing_histogram.relation_errors(self.stored),
            ["the columns differ in length"],
        )

    def test_an_index_that_does_not_rise_is_named(self) -> None:
        self.stored["index"].reverse()
        self.assertIn(
            "the bucket indexes do not rise strictly",
            timing_histogram.relation_errors(self.stored),
        )

    def test_a_count_that_is_not_the_sum_of_its_buckets_is_named(self) -> None:
        self.stored["count"] += 1
        self.assertIn(
            "count is not the sum of the requests column",
            timing_histogram.relation_errors(self.stored),
        )

    def test_a_total_that_is_not_the_sum_of_the_bucket_seconds_is_named(self) -> None:
        self.stored["sum_seconds"] += 1
        self.assertIn(
            "sum_seconds is not the sum of the seconds column",
            timing_histogram.relation_errors(self.stored),
        )

    def test_a_bucket_with_more_reasoning_than_output_is_named(self) -> None:
        self.stored["reasoning_tokens"][0] = self.stored["output_tokens"][0] + 1
        self.assertIn(
            "a bucket holds more reasoning tokens than output tokens",
            timing_histogram.relation_errors(self.stored),
        )


class AgentEntry(unittest.TestCase):
    def test_two_sessions_of_one_role_fold_into_one_entry(self) -> None:
        later = a_span("s2", started_at=START + 200, ended_at=START + 260)
        entry = the_entry(a_span("s1"), later, a_request("s1"), a_request("s2"))
        self.assertEqual(entry["sessions"], 2)
        self.assertEqual(entry["requests"], 2)
        self.assertEqual(entry["tokens"]["output"], 2 * SOME_TOKENS.output)
        self.assertEqual(entry["started_at"], "2027-01-15T08:00:00Z")
        self.assertEqual(entry["ended_at"], "2027-01-15T08:04:20Z")

    def test_roles_are_listed_in_the_order_they_first_started(self) -> None:
        late = a_span("s2", "doc-reviewer", started_at=START + 50)
        record = timing_record.timing_record(a_reading(late, a_span("s1", PARENT)))
        self.assertEqual(
            [a["agent"] for a in record["agents"]], [PARENT, "doc-reviewer"]
        )

    def test_model_seconds_are_the_sum_of_the_request_durations(self) -> None:
        entry = the_entry(a_span(), a_request(seconds=2.0), a_request(seconds=5.5))
        self.assertEqual(entry["seconds"]["model"], 7.5)

    def test_a_figure_the_session_states_itself_replaces_the_requests_own(self) -> None:
        span = a_span(requests=9, model_seconds=70.0)
        entry = the_entry(span, a_request(seconds=2.0))
        self.assertEqual((entry["requests"], entry["seconds"]["model"]), (9, 70.0))

    def test_tool_calls_that_overlap_count_once_within_their_class(self) -> None:
        first = ToolCall("s1", "child_wait", START, START + 10)
        second = ToolCall("s1", "child_wait", START + 6, START + 16)
        build = ToolCall("s1", "build_test", START, START + 3)
        seconds = the_entry(a_span(), first, second, build)["seconds"]
        self.assertEqual((seconds["child_wait"], seconds["build_test"]), (16.0, 3.0))

    def test_a_failed_request_is_counted_and_left_out_of_the_durations(self) -> None:
        entry = the_entry(
            a_span(), a_request(), a_request(failed=True, output_tokens=0)
        )
        self.assertEqual((entry["requests"], entry["failed_requests"]), (2, 1))
        self.assertEqual(entry["request_seconds"]["count"], 1)

    def test_a_tool_call_that_ends_before_it_starts_counts_no_time(self) -> None:
        reversed_call = ToolCall("s1", "other_tools", START + 5, START + 3)
        self.assertEqual(
            the_entry(a_span(), reversed_call)["seconds"]["other_tools"], 0.0
        )

    def test_a_failed_tool_call_is_counted_in_its_class(self) -> None:
        failed = ToolCall("s1", "other_tools", START, START + 1, failed=True)
        counts = the_entry(a_span(), failed)["failed_tool_calls"]
        self.assertEqual(counts, {"build_test": 0, "handoff": 0, "other_tools": 1})

    def test_a_failure_the_tool_does_not_report_is_null_and_not_zero(self) -> None:
        entry = the_entry(a_span(), a_request(), reports=NOTHING_REPORTED)
        self.assertIsNone(entry["failed_requests"])
        self.assertEqual(set(entry["failed_tool_calls"].values()), {None})

    def test_coverage_is_the_share_of_the_output_tokens_the_requests_carry(
        self,
    ) -> None:
        entry = the_entry(a_span(), a_request(output_tokens=150))
        self.assertEqual(entry["quality"]["request_coverage"], 150 / SOME_TOKENS.output)
        self.assertEqual(entry["quality"]["sources"], SOME_SOURCES._asdict())

    def test_a_role_with_no_timed_request_has_no_histogram(self) -> None:
        self.assertIsNone(the_entry(a_span())["request_seconds"])

    def test_a_role_whose_sessions_name_two_models_names_none(self) -> None:
        entry = the_entry(a_span("s1"), a_span("s2", model="another-model"))
        self.assertIsNone(entry["model"])


class RecordSchema(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.folder))
        self.reading = a_reading(
            a_span(), a_request(), ToolCall("s1", "handoff", START, START + 1)
        )

    def test_a_built_record_passes_its_schema(self) -> None:
        self.assertEqual(
            timing_record.record_errors(timing_record.timing_record(self.reading)), []
        )

    def test_a_field_the_schema_does_not_name_is_reported(self) -> None:
        record = timing_record.timing_record(self.reading)
        record["agents"][0]["fit"] = {}
        (error,) = timing_record.record_errors(record)
        self.assertIn("unexpected field 'fit'", error)

    def test_a_record_without_an_agent_or_with_a_number_json_cannot_write_is_reported(
        self,
    ) -> None:
        empty = timing_record.timing_record(self.reading)
        empty["agents"] = []
        self.assertTrue(timing_record.record_errors(empty))
        unwritable = timing_record.timing_record(self.reading)
        unwritable["request_coverage"] = float("nan")
        self.assertTrue(timing_record.record_errors(unwritable))

    def test_a_histogram_that_breaks_a_relation_is_reported_with_its_role(self) -> None:
        record = timing_record.timing_record(self.reading)
        record["agents"][0]["request_seconds"]["count"] = 5
        (error,) = timing_record.record_errors(record)
        self.assertIn(f"{IMPLEMENTER}: request_seconds: count", error)

    def test_the_written_file_holds_the_record(self) -> None:
        path = timing_record.write_timing_record(self.folder, self.reading, SOME_TOKENS)
        self.assertEqual(path.name, "timing.json")
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8")),
            timing_record.timing_record(self.reading),
        )

    def test_a_reading_with_no_session_writes_nothing_and_says_so(self) -> None:
        with self.assertRaisesRegex(ValueError, "show no session"):
            timing_record.write_timing_record(self.folder, a_reading(), SOME_TOKENS)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_a_reading_of_other_tokens_than_the_run_states_writes_nothing(self) -> None:
        one_more = SOME_TOKENS._replace(output=SOME_TOKENS.output + 1)
        with self.assertRaisesRegex(ValueError, "other tokens than its cost record"):
            timing_record.write_timing_record(self.folder, self.reading, one_more)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_more_reasoning_than_output_over_a_role_is_reported(self) -> None:
        record = timing_record.timing_record(self.reading)
        tokens = record["agents"][0]["tokens"]
        tokens["reasoning_recorded"] = tokens["output_recorded"] + 1
        self.assertEqual(
            timing_record.record_errors(record),
            [f"{IMPLEMENTER}: more reasoning tokens than output tokens recorded"],
        )

    def test_a_record_that_breaks_its_schema_is_not_written(self) -> None:
        more_reasoning_than_output = a_request(output_tokens=10, reasoning_tokens=11)
        with self.assertRaisesRegex(ValueError, "breaks its schema"):
            timing_record.write_timing_record(
                self.folder,
                a_reading(a_span(), more_reasoning_than_output),
                SOME_TOKENS,
            )
        self.assertEqual(list(self.folder.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
