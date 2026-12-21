#!/usr/bin/env python3
"""The scan account a plugin ships: its figures against the recorded scan, its hooks against the registered ones."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parent.parent
ROOT = HARNESS.parent
SCAN = json.loads(
    (HARNESS / "marketplace/scan-record.json").read_text(encoding="utf-8")
)
RECORD = SCAN["plugins"]
SECURITY = (HARNESS / "marketplace/plugin-security.md").read_text(encoding="utf-8")
README = (HARNESS / "marketplace/plugin-readme.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "docs/adoption-guide.md").read_text(encoding="utf-8")
ENGINE_DIR = "_engine/scripts/agent-team/"
BRANCH_READMES = {
    "marketplace": HARNESS / "marketplace/branch-readme.md",
    "agent-team": HARNESS / "agent-team-branch/branch-readme.md",
}
WORDS = ("none", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")


def number(word):
    """Return the count a figure states, as digits or as a word up to nine."""
    word = "none" if word == "no" else word.lower()
    return int(word) if word.isdigit() else WORDS.index(word)


def stated(pattern, text):
    found = re.search(pattern, text, re.DOTALL)
    if found is None:
        raise AssertionError(f"no figure stated as /{pattern}/")
    return tuple(number(word) for word in found.groups())


class StatedFigures(unittest.TestCase):
    def test_the_security_file_states_the_recorded_findings(self):
        totals = [sum(plugin["findings"].values()) for plugin in RECORD.values()]
        highs = {plugin["severities"].get("HIGH", 0) for plugin in RECORD.values()}
        lows = {plugin["severities"].get("LOW", 0) for plugin in RECORD.values()}

        figures = stated(
            r"reports (\d+) to (\d+) findings, depending on the stack: "
            r"(\d+) high, (\w+) low",
            SECURITY,
        )

        self.assertEqual(figures[:2], (min(totals), max(totals)))
        self.assertEqual({figures[2]}, highs)
        self.assertEqual({figures[3]}, lows)

    def test_the_security_file_names_every_recorded_severity(self):
        recorded = {s for plugin in RECORD.values() for s in plugin["severities"]}

        self.assertIn("the rest medium, none critical", SECURITY)
        self.assertEqual(recorded, {"HIGH", "MEDIUM", "LOW"})

    def test_the_scanner_version_is_the_recorded_one(self):
        for text in (SECURITY, GUIDE):
            found = re.search(r"NVIDIA SkillSpector (\d+\.\d+\.\d+)", text)
            self.assertIsNotNone(found, "no scanner version")
            self.assertEqual(found.group(1), SCAN["scanner"])

    def test_the_security_file_states_the_result_under_the_baseline(self):
        figures = stated(
            r"With the baseline applied (\w+) finding stays open and the score "
            r"is (\d+)",
            SECURITY,
        )

        for plugin in RECORD.values():
            self.assertEqual(
                figures, (sum(plugin["open"].values()), plugin["open_score"])
            )

    def test_the_guide_states_each_plugin_as_recorded(self):
        for name, plugin in RECORD.items():
            with self.subTest(plugin=name):
                row = re.search(
                    rf"\| `{re.escape(name)}` \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| "
                    r"(\w+) open, score (\d+), ([a-z ]+) \|",
                    GUIDE,
                )
                self.assertIsNotNone(row, "no table row")
                severities = plugin["severities"]

                self.assertEqual(
                    [number(cell) for cell in row.groups()[:6]],
                    [
                        sum(plugin["findings"].values()),
                        severities.get("CRITICAL", 0),
                        severities.get("HIGH", 0),
                        plugin["score"],
                        sum(plugin["open"].values()),
                        plugin["open_score"],
                    ],
                )
                self.assertEqual(
                    row.group(7), plugin["open_advice"].lower().replace("_", " ")
                )

    def test_the_files_read_in_part_are_counted_and_named(self):
        for name, plugin in RECORD.items():
            partial = plugin["partial_files"]
            with self.subTest(plugin=name):
                for text in (SECURITY, README, GUIDE):
                    others, go = stated(
                        r"(?:inspects|reads) (\w+) (?:of this plugin's )?files "
                        r"only in part \((\w+) in the Go plugin\)",
                        text,
                    )
                    self.assertEqual(
                        go if name == "agent-team-go" else others, len(partial)
                    )
                for path in partial:
                    self.assertIn(f"`{path.removeprefix(ENGINE_DIR)}`", SECURITY)


class BranchReadmes(unittest.TestCase):
    """Each generated branch's README states the result of a scan under its root baseline."""

    def test_both_branches_are_recorded(self):
        self.assertEqual(sorted(SCAN.get("branches", {})), sorted(BRANCH_READMES))

    def test_no_finding_stays_open_and_the_rating_is_the_recorded_one(self):
        for branch, template in BRANCH_READMES.items():
            with self.subTest(branch=branch):
                text = template.read_text(encoding="utf-8")
                recorded = SCAN["branches"][branch]

                self.assertIn("With the file applied no finding stays open", text)
                self.assertEqual(recorded["open"], {})
                self.assertIn(f'"{recorded["open_advice"].lower()}"', text)


class HookRoster(unittest.TestCase):
    """The baseline explains the hooks in one entry, so this account is what counts them."""

    def test_the_security_file_counts_the_registered_hooks(self):
        figures = stated(
            r"(\w+) hooks\. (\w+) run before a tool call.*? (\w+) run at session "
            r"start.*? (\w+) runs when the session stops",
            SECURITY,
        )
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        built = Path(holder.name)
        subprocess.run(
            [sys.executable, "-B", ROOT / "harness/package-marketplace.py", built],
            capture_output=True,
            check=True,
        )
        hooks_files = sorted(built.glob("plugins/*/hooks/hooks.json"))
        self.assertTrue(hooks_files, "no plugin registers a hook")
        for hooks_file in hooks_files:
            with self.subTest(plugin=hooks_file.parent.parent.name):
                registered = json.loads(hooks_file.read_text(encoding="utf-8"))["hooks"]
                scripts = {
                    event: {
                        hook["command"] for entry in entries for hook in entry["hooks"]
                    }
                    for event, entries in registered.items()
                }

                self.assertEqual(set(scripts), {"PreToolUse", "SessionStart", "Stop"})
                self.assertEqual(
                    figures,
                    (
                        sum(len(found) for found in scripts.values()),
                        len(scripts["PreToolUse"]),
                        len(scripts["SessionStart"]),
                        len(scripts["Stop"]),
                    ),
                )


if __name__ == "__main__":
    unittest.main()
