#!/usr/bin/env python3
"""The upgrade floor: the floor file's grammar, the stamp read, and the verdict for each kind of project."""

import datetime
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load

upgrade_floor = load("upgrade_floor", "upgrade_floor.py")

_SCRIPT = ROOT / "upgrade_floor.py"
FLOOR_DATE = datetime.date(2026, 11, 26)
FLOOR = upgrade_floor.Floor(FLOOR_DATE, "v0.5.0")
FLOOR_TEXT = "2026-11-26 v0.5.0\n"
ON_THE_FLOOR = "<!-- harness: 2026-11-26 -->\n# Rules\n"
ABOVE_THE_FLOOR = "<!-- harness: 2026-12-05 -->\n# Rules\n"
BELOW_THE_FLOOR = "<!-- harness: 2026-11-25 -->\n# Rules\n"
UNSTAMPED = "# Rules\n"
NOT_A_DATE = "<!-- harness: 2026-13-45 -->\n# Rules\n"
CURRENT_ENGINE = "scripts/agent-team/handoff.py"
FORMER_ENGINE = "scripts/handoff.py"
MALFORMED_FLOORS = (
    "",
    "2026-11-26\n",
    "v0.5.0 2026-11-26\n",
    "2026-11-26 0.5.0\n",
    "2026-13-45 v0.5.0\n",
    "2026-11-26 v0.5.0\n2026-11-30 v0.6.0\n",
)


def plant(target, rel, content=""):
    path = target / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class ReadFloor(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "UPGRADE-FLOOR"

    def test_a_date_and_a_release_name_are_read(self):
        self.path.write_text(FLOOR_TEXT, encoding="utf-8")
        self.assertEqual(upgrade_floor.read_floor(self.path), FLOOR)

    def test_a_missing_file_is_an_error(self):
        with self.assertRaises(upgrade_floor.FloorError):
            upgrade_floor.read_floor(self.path)

    def test_a_malformed_file_is_an_error(self):
        for text in MALFORMED_FLOORS:
            with self.subTest(text=text):
                self.path.write_text(text, encoding="utf-8")
                with self.assertRaises(upgrade_floor.FloorError):
                    upgrade_floor.read_floor(self.path)

    def test_the_shipped_floor_file_parses(self):
        upgrade_floor.read_floor(ROOT / "UPGRADE-FLOOR")


class Check(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.target = Path(self.dir.name)

    def verdict(self, *, fresh=False):
        return upgrade_floor.check(self.target, FLOOR, fresh=fresh)

    def test_an_empty_project_proceeds(self):
        self.assertTrue(self.verdict().proceed)

    def test_a_runtime_without_a_rules_file_proceeds(self):
        plant(self.target, CURRENT_ENGINE)
        self.assertTrue(self.verdict().proceed)

    def test_an_unstamped_rules_file_without_a_runtime_proceeds(self):
        plant(self.target, "AGENTS.md", UNSTAMPED)
        self.assertTrue(self.verdict().proceed)

    def test_an_install_on_or_above_the_floor_proceeds(self):
        for content in (ON_THE_FLOOR, ABOVE_THE_FLOOR):
            with self.subTest(content=content):
                plant(self.target, "AGENTS.md", content)
                plant(self.target, CURRENT_ENGINE)
                self.assertTrue(self.verdict().proceed)

    def test_an_install_below_the_floor_stops_and_names_both_dates(self):
        plant(self.target, "AGENTS.md", BELOW_THE_FLOOR)
        verdict = self.verdict()
        self.assertFalse(verdict.proceed)
        shown = "\n".join(verdict.lines)
        self.assertIn("2026-11-25", shown)
        self.assertIn("v0.5.0 (2026-11-26)", shown)
        self.assertIn("--fresh", shown)

    def test_a_date_under_a_former_rules_file_name_is_read(self):
        for name in ("CLAUDE.md", ".claude/CLAUDE.md"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as td:
                target = Path(td)
                plant(target, name, BELOW_THE_FLOOR)
                verdict = upgrade_floor.check(target, FLOOR, fresh=False)
                self.assertFalse(verdict.proceed)
                self.assertIn(name, verdict.lines[0])

    def test_an_unreadable_date_beside_a_runtime_stops(self):
        for engine in (CURRENT_ENGINE, FORMER_ENGINE):
            for content in (UNSTAMPED, NOT_A_DATE):
                with (
                    self.subTest(engine=engine, content=content),
                    tempfile.TemporaryDirectory() as td,
                ):
                    target = Path(td)
                    plant(target, "AGENTS.md", content)
                    plant(target, engine)
                    verdict = upgrade_floor.check(target, FLOOR, fresh=False)
                    self.assertFalse(verdict.proceed)
                    self.assertIn("no harness date", verdict.lines[0])

    def test_fresh_proceeds_whatever_the_project_holds(self):
        plant(self.target, "AGENTS.md", BELOW_THE_FLOOR)
        plant(self.target, FORMER_ENGINE)
        self.assertTrue(self.verdict(fresh=True).proceed)

    def test_a_byte_order_mark_above_the_stamp_is_tolerated(self):
        plant(self.target, "AGENTS.md", "﻿" + BELOW_THE_FLOOR)
        self.assertFalse(self.verdict().proceed)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.target = Path(self.dir.name) / "project"
        self.target.mkdir()
        self.floor = Path(self.dir.name) / "UPGRADE-FLOOR"
        self.floor.write_text(FLOOR_TEXT, encoding="utf-8")

    def run_check(self, *extra):
        return subprocess.run(
            [sys.executable, str(_SCRIPT), "check", str(self.target), *extra],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_supported_project_exits_zero_and_prints_nothing(self):
        plant(self.target, "AGENTS.md", ABOVE_THE_FLOOR)
        result = self.run_check(str(self.floor))
        self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_an_older_project_exits_three_with_the_message(self):
        plant(self.target, "AGENTS.md", BELOW_THE_FLOOR)
        result = self.run_check(str(self.floor))
        self.assertEqual(result.returncode, upgrade_floor.OUTSIDE_WINDOW_EXIT)
        self.assertIn("upgrade-floor: AGENTS.md records", result.stderr)

    def test_fresh_exits_zero_for_an_older_project(self):
        plant(self.target, "AGENTS.md", BELOW_THE_FLOOR)
        result = self.run_check(str(self.floor), "--fresh")
        self.assertEqual(result.returncode, 0)

    def test_a_missing_floor_file_is_a_usage_error(self):
        result = self.run_check(str(self.floor) + ".absent")
        self.assertEqual(result.returncode, upgrade_floor.USAGE_EXIT)

    def test_a_wrong_shape_prints_the_usage(self):
        result = subprocess.run(
            [sys.executable, str(_SCRIPT), "check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, upgrade_floor.USAGE_EXIT)
        self.assertIn("usage:", result.stderr)


if __name__ == "__main__":
    unittest.main()
