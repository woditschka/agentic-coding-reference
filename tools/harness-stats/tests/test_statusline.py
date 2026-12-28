#!/usr/bin/env python3
"""Tests for harness-statusline.sh: the token cells without the accounting module, and damaged input."""

import json
import unittest

from tests.support import a_session, an_assistant_record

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
    "req-read",
    tools=4,
    input_tokens=100,
    cache_read_input_tokens=1000,
    cache_creation_input_tokens=400,
    output_tokens=10,
)
TWO_CALLS = (*A_WRITING_CALL, A_READING_CALL)
TOKENS_OF_TWO_CALLS = "▲3k ▼20"
A_HALF_WRITTEN_LINE = '{"type": "assist'
LAST_TURN_WRITE = "⊕400"
LAST_TURN_TOOLS = "⚒4"
CONTINUES_CELL = "⟳ 0"
TEAMS_ON = {"env": {"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"}}


class TokenCells(unittest.TestCase):
    def setUp(self):
        self.session = a_session(self)

    def test_without_the_accounting_module_a_call_still_counts_once(self):
        self.session.write(*TWO_CALLS)
        result = self.session.statusline(PATH=self.session.without_python())
        self.assertIn(TOKENS_OF_TWO_CALLS, result.stdout)


class LastTurnCells(unittest.TestCase):
    def setUp(self):
        self.session = a_session(self)

    def test_a_half_written_last_line_keeps_the_cells(self):
        self.session.write(*TWO_CALLS, A_HALF_WRITTEN_LINE)
        result = self.session.statusline()
        self.assertIn(LAST_TURN_WRITE, result.stdout)
        self.assertIn(LAST_TURN_TOOLS, result.stdout)


class AgentTeams(unittest.TestCase):
    def setUp(self):
        self.session = a_session(self)

    def test_the_user_settings_are_read_from_the_folder_claude_config_dir_names(self):
        elsewhere = self.session.home / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / "settings.json").write_text(json.dumps(TEAMS_ON))
        self.session.write(*TWO_CALLS)
        result = self.session.statusline(CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertIn(CONTINUES_CELL, result.stdout)


if __name__ == "__main__":
    unittest.main()
