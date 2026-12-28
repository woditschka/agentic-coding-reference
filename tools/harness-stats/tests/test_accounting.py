#!/usr/bin/env python3
"""Tests for accounting.py: which release a model id names, and where the transcripts are."""

import os
import unittest
from unittest import mock

import accounting

A_DATED_FABLE_5 = "claude-fable-5-20260115"
A_DATED_FABLE_5_2 = "claude-fable-5-2-20261101"
SOME_CONFIG_DIR = "/some/config"


class ModelNeedles(unittest.TestCase):
    def test_a_date_after_the_major_version_is_not_read_as_a_minor_version(self):
        self.assertEqual(accounting._rate(A_DATED_FABLE_5), accounting.PRICE["fable"])
        self.assertEqual(
            accounting._read_mult(A_DATED_FABLE_5), accounting.CACHE_READ_MULT
        )

    def test_a_date_after_the_minor_version_keeps_the_release(self):
        self.assertEqual(
            accounting._rate(A_DATED_FABLE_5_2), accounting._rate("claude-fable-5-2")
        )


class ProjectsRoot(unittest.TestCase):
    def test_claude_config_dir_names_the_folder_the_projects_are_in(self):
        with mock.patch.dict(
            os.environ, {"CLAUDE_CONFIG_DIR": SOME_CONFIG_DIR}, clear=True
        ):
            self.assertEqual(
                accounting.default_projects_root(), f"{SOME_CONFIG_DIR}/projects"
            )


if __name__ == "__main__":
    unittest.main()
