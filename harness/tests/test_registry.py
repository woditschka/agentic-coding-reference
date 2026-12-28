#!/usr/bin/env python3
"""Pin registry.read_harness_layout: tomllib grammar parity and fail-loud validation."""

import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path

from _loader import load

registry = load("registry", "registry.py")

DEFAULT_CHANNEL = "copy"
AN_ENGINE_FILE = "guard.py"
UNREADABLE_MODE = 0o000
READABLE_MODE = 0o644

MULTILINE_ARRAY_LAYOUT = """\
[harness]
channel = "manifest"
tools = [
  "claude",
  "copilot",  # a trailing comment tomllib accepts
]
extensions = [
  "scripts/deploy.sh",
  "docs/runbook.md",
]
"""
SINGLE_LINE_LAYOUT = (
    '[harness]\nchannel = "copy"\ntools = ["claude"]\nextensions = []\n'
)
EMPTY_CHANNEL_LAYOUT = '[harness]\nchannel = ""\n'
UNKNOWN_TOOL_LAYOUT = '[harness]\ntools = ["claude", "bogus-tool"]\n'
NON_STRING_EXTENSION_LAYOUT = "[harness]\nextensions = [123]\n"
CONTROL_CHARACTER_EXTENSION_LAYOUT = '[harness]\nextensions = ["\\u001b[2Jpwned"]\n'
TRAVERSING_EXTENSION_LAYOUT = '[harness]\nextensions = ["../outside"]\n'


def _target_with_layout(td, text):
    target = Path(td)
    (target / "scripts").mkdir()
    (target / "scripts" / "layout.toml").write_text(text, encoding="utf-8")
    return target


class ReaderGrammarParity(unittest.TestCase):
    """The reader accepts exactly what a raw tomllib parse of the same text accepts."""

    def _assert_parity(self, text):
        expected = tomllib.loads(text).get("harness", {})
        with tempfile.TemporaryDirectory() as td:
            layout = registry.read_harness_layout(_target_with_layout(td, text))
        self.assertEqual(layout.channel, expected.get("channel", DEFAULT_CHANNEL))
        self.assertEqual(layout.tools, expected.get("tools"))
        self.assertEqual(list(layout.extensions), expected.get("extensions", []))

    def test_multiline_arrays_match_the_doctor_grammar(self):
        self._assert_parity(MULTILINE_ARRAY_LAYOUT)

    def test_a_single_line_layout_matches_the_doctor_grammar(self):
        self._assert_parity(SINGLE_LINE_LAYOUT)

    def test_a_missing_file_reads_as_the_greenfield_default(self):
        with tempfile.TemporaryDirectory() as td:
            layout = registry.read_harness_layout(td)
        self.assertEqual(
            (layout.channel, layout.channel_declared, layout.tools, layout.extensions),
            (DEFAULT_CHANNEL, False, None, ()),
        )

    def test_the_suites_key_reads_as_declared_and_is_none_when_absent(self):
        declared = SINGLE_LINE_LAYOUT + 'suites = "committed"\n'
        with tempfile.TemporaryDirectory() as td:
            layout = registry.read_harness_layout(_target_with_layout(td, declared))
        self.assertEqual(layout.suites, "committed")
        with tempfile.TemporaryDirectory() as td:
            layout = registry.read_harness_layout(
                _target_with_layout(td, SINGLE_LINE_LAYOUT)
            )
        self.assertIsNone(layout.suites)

    def test_a_suites_value_outside_the_two_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            target = _target_with_layout(td, SINGLE_LINE_LAYOUT + 'suites = "no"\n')
            with self.assertRaises(registry.LayoutError):
                registry.read_harness_layout(target)

    def test_an_empty_channel_takes_the_default_without_counting_as_declared(self):
        with tempfile.TemporaryDirectory() as td:
            layout = registry.read_harness_layout(
                _target_with_layout(td, EMPTY_CHANNEL_LAYOUT)
            )
        self.assertEqual(layout.channel, DEFAULT_CHANNEL)
        self.assertFalse(layout.channel_declared)


class ReaderFailsLoud(unittest.TestCase):
    """Every rejected declaration raises LayoutError instead of a silent default."""

    def _err(self, text):
        with (
            tempfile.TemporaryDirectory() as td,
            self.assertRaises(registry.LayoutError) as ctx,
        ):
            registry.read_harness_layout(_target_with_layout(td, text))
        return str(ctx.exception)

    def test_a_file_that_is_no_toml_is_refused(self):
        self.assertIn("is not valid TOML", self._err("[harness\n"))

    def test_a_harness_key_that_is_no_table_is_refused(self):
        self.assertIn("is not a table", self._err('harness = "copy"\n'))

    def test_a_channel_outside_the_known_ones_is_refused(self):
        msg = self._err('[harness]\nchannel = "carrier-pigeon"\n')
        self.assertIn("channel 'carrier-pigeon' is not one of", msg)

    def test_a_tools_value_that_names_no_tool_is_refused(self):
        for tools in ("[]", '"claude"', "[1]"):
            with self.subTest(tools=tools):
                msg = self._err(f"[harness]\ntools = {tools}\n")
                self.assertIn("tools is not a non-empty list of strings", msg)

    def test_an_unknown_tool_is_named_in_the_error(self):
        msg = self._err(UNKNOWN_TOOL_LAYOUT)
        self.assertIn("unknown tool(s) bogus-tool", msg)

    def test_an_unknown_tool_name_reaches_the_message_as_plain_bounded_text(self):
        name = "to\x1b[31mol\u202e\nnext line" + "x" * 5_000
        msg = self._err(f"[harness]\ntools = [{json.dumps(name)}]\n")
        self.assertIn("unknown tool(s) to[31molnext line", msg)
        for ch in ("\x1b", "\u202e", "\n"):
            self.assertNotIn(ch, msg)
        self.assertLess(len(msg), 1_000)

    def test_a_long_list_of_unknown_tools_is_named_in_part_with_its_count(self):
        names = [f"tool-{n:03}" for n in range(300)]
        msg = self._err(f"[harness]\ntools = {json.dumps(names)}\n")
        self.assertIn("tool-000", msg)
        self.assertNotIn("tool-299", msg)
        self.assertIn(f"and {300 - registry.NAMES_SHOWN} more", msg)

    def test_a_folder_name_reaches_the_message_as_plain_text(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td) / "pro\x1b[31mject\u202e\nnext line"
            folder.mkdir()
            target = _target_with_layout(folder, UNKNOWN_TOOL_LAYOUT)
            with self.assertRaises(registry.LayoutError) as ctx:
                registry.read_harness_layout(target)
        msg = str(ctx.exception)
        self.assertIn("pro[31mjectnext line", msg)
        for ch in ("\x1b", "\u202e", "\n"):
            self.assertNotIn(ch, msg)

    def test_a_value_outside_a_closed_set_is_shown_to_a_bound(self):
        for key in ("channel", "suites"):
            with self.subTest(key=key):
                msg = self._err(f'[harness]\n{key} = "{"x" * 5_000}"\n')
                self.assertLess(len(msg), 1_000)

    def test_a_non_string_extension_entry_is_rejected(self):
        msg = self._err(NON_STRING_EXTENSION_LAYOUT)
        self.assertIn("[harness] extensions is not a list of strings", msg)

    def test_a_control_character_extension_is_rejected_and_kept_out_of_the_message(
        self,
    ):
        msg = self._err(CONTROL_CHARACTER_EXTENSION_LAYOUT)
        self.assertIn("unsafe characters", msg)
        self.assertNotIn("\x1b", msg)

    def test_a_traversing_extension_is_rejected(self):
        msg = self._err(TRAVERSING_EXTENSION_LAYOUT)
        self.assertIn("unsafe characters", msg)

    @unittest.skipIf(os.geteuid() == 0, "root reads through chmod 000")
    def test_an_unreadable_file_reports_unreadable(self):
        with tempfile.TemporaryDirectory() as td:
            target = _target_with_layout(td, SINGLE_LINE_LAYOUT)
            lt = target / "scripts" / "layout.toml"
            lt.chmod(UNREADABLE_MODE)
            try:
                with self.assertRaises(registry.LayoutError) as ctx:
                    registry.read_harness_layout(target)
            finally:
                lt.chmod(READABLE_MODE)
        self.assertIn("scripts/layout.toml could not be read", str(ctx.exception))


class UnsafeExtensionPath(unittest.TestCase):
    def test_plain_relative_paths_are_safe(self):
        for ok in ("scripts/deploy.sh", ".claude/skills/mine", "docs/x.md"):
            self.assertFalse(registry.unsafe_extension_path(ok), ok)

    def test_a_path_with_a_space_other_than_the_ascii_one_is_safe(self):
        for ok in ("docs/my\u00a0notes.md", "docs/\u30e1\u30e2\u3000a.md"):
            self.assertFalse(registry.unsafe_extension_path(ok), repr(ok))

    def test_empty_separator_padded_control_traversing_and_absolute_paths_are_unsafe(
        self,
    ):
        bad = ["", ".", "a,b", 'a"b', "a\\b", " padded ", "a\x1bb", "../up", "/abs"]
        bad += ["a\u202eb", "a\u2028b", "a\u200bb"]
        for p in bad:
            self.assertTrue(registry.unsafe_extension_path(p), repr(p))


class RuntimeFiles(unittest.TestCase):
    def test_a_file_the_operating_system_left_in_a_folder_is_no_runtime_file(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "hooks").mkdir()
            (Path(td) / "hooks" / AN_ENGINE_FILE).write_text("", encoding="utf-8")
            (Path(td) / "hooks" / ".DS_Store").write_bytes(b"\x00")

            listed = list(registry.runtime_files(Path(td)))

        self.assertEqual(listed, [f"hooks/{AN_ENGINE_FILE}"])


class StackDetection(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name)

    def _detect(self, *markers):
        for m in markers:
            (self.root / m).write_text("", encoding="utf-8")
        return registry.detect_stack(self.root)

    def test_each_single_marker_maps_to_its_stack(self):
        for marker, stack in (
            ("go.mod", "go"),
            ("build.gradle", "java-spring-boot"),
            ("build.gradle.kts", "java-spring-boot"),
            ("pom.xml", "java-spring-boot"),
        ):
            with self.subTest(marker=marker):
                d = self.root / marker
                d.write_text("", encoding="utf-8")
                self.assertEqual(registry.detect_stack(self.root), stack)
                d.unlink()

    def test_multi_marker_prefers_go(self):
        self.assertEqual(self._detect("go.mod", "pom.xml"), "go")

    def test_no_marker_falls_back_to_generic(self):
        self.assertEqual(self._detect(), "generic")


if __name__ == "__main__":
    unittest.main()
