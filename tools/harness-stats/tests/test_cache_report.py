#!/usr/bin/env python3
"""Tests for cache-report.sh: what it counts as a turn, and when it reports at all."""

import re
import subprocess
import unittest

from tests.support import SOME_SESSION_ID, a_session, an_assistant_record

# One call written as three records, then a second call that reads the cache.
A_WRITING_CALL = [
    an_assistant_record(
        "req-write",
        input_tokens=100,
        cache_creation_input_tokens=1000,
        output_tokens=10,
    )
] * 3
A_READING_CALL = an_assistant_record(
    "req-read", input_tokens=100, cache_read_input_tokens=1000, output_tokens=10
)
TWO_CALLS = (*A_WRITING_CALL, A_READING_CALL)
A_CALL_WITH_NO_NUMBER = {
    "type": "assistant",
    "requestId": "req-text",
    "message": {"usage": {"input_tokens": "many"}},
}
# A one-hour write of 1000 tokens with no 5-minute key: priced once, at 2.0x,
# the cache costs twice the plain input and the saving is -100%.
AN_HOUR_WRITE_ALONE = {
    "type": "assistant",
    "requestId": "req-hour",
    "message": {
        "usage": {
            "cache_creation_input_tokens": 1000,
            "cache_creation": {"ephemeral_1h_input_tokens": 1000},
        }
    },
}
PRICED_ONCE = "Net savings vs no-cache: -100%"
TWO_TURNS_ROW = re.compile(r"^\s+main\s+1\s+2\.0\s", re.MULTILINE)
INPUT_THEN_OUTPUT = "▲2.2k ▼20"
HALF_READ_FROM_CACHE = "Hit ratio:  45%"
# More calls than one command-line argument holds on Linux or macOS.
MANY_CALLS = 30_000
COMMA_RADIX_LOCALE = "de_DE.UTF-8"
INSTALLED_LOCALES = subprocess.run(
    ["locale", "-a"], capture_output=True, text=True, check=False
).stdout.split()


class Turns(unittest.TestCase):
    def setUp(self):
        self.session = a_session(self)

    def test_the_records_of_one_call_count_as_one_turn(self):
        self.session.write(*TWO_CALLS)
        result = self.session.report(SOME_SESSION_ID)
        self.assertRegex(result.stdout, TWO_TURNS_ROW)

    def test_input_carries_the_up_arrow_and_output_the_down_arrow(self):
        self.session.write(*TWO_CALLS)
        result = self.session.report(SOME_SESSION_ID)
        self.assertIn(INPUT_THEN_OUTPUT, result.stdout)


class Report(unittest.TestCase):
    def setUp(self):
        self.session = a_session(self)

    def test_a_session_of_many_calls_is_reported(self):
        self.session.write(
            *(
                an_assistant_record(f"req-{call}", input_tokens=1, output_tokens=1)
                for call in range(MANY_CALLS)
            )
        )
        result = self.session.report(SOME_SESSION_ID)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("▲30.0k", result.stdout)

    def test_figures_that_cannot_be_computed_end_the_run_with_an_error(self):
        self.session.write(*TWO_CALLS)
        result = self.session.report(
            SOME_SESSION_ID, PATH=self.session.with_jq_failing_on("create_5m")
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("could not be computed", result.stderr)
        self.assertNotIn("Hit ratio", result.stdout)

    def test_a_count_that_is_no_number_reads_as_zero(self):
        self.session.write(*TWO_CALLS, A_CALL_WITH_NO_NUMBER)
        result = self.session.report(SOME_SESSION_ID)
        self.assertIn(INPUT_THEN_OUTPUT, result.stdout)

    def test_an_hour_write_without_a_five_minute_key_is_priced_once(self):
        self.session.write(AN_HOUR_WRITE_ALONE)
        result = self.session.report(SOME_SESSION_ID)
        self.assertIn(PRICED_ONCE, result.stdout)

    @unittest.skipUnless(
        COMMA_RADIX_LOCALE in INSTALLED_LOCALES,
        f"the locale {COMMA_RADIX_LOCALE} is not installed on this machine",
    )
    def test_a_comma_radix_locale_in_lc_all_keeps_the_percentages(self):
        self.session.write(*TWO_CALLS)
        result = self.session.report(SOME_SESSION_ID, LC_ALL=COMMA_RADIX_LOCALE)
        self.assertIn(HALF_READ_FROM_CACHE, result.stdout)

    def test_the_sessions_are_read_from_the_folder_claude_config_dir_names(self):
        elsewhere = self.session.home / "elsewhere"
        self.session.write(*TWO_CALLS, config=elsewhere)
        result = self.session.report("--list", CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertIn(SOME_SESSION_ID, result.stdout)


if __name__ == "__main__":
    unittest.main()
