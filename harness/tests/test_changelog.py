#!/usr/bin/env python3
"""The changelog's release headings: the check against the stamped release, and the stamp at a cut."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from _loader import load

changelog = load("changelog", "changelog.py")

A_VERSION = "0.6.1"
A_DATE = "2026-12-05"
NEXT_VERSION = "0.6.2"
NEXT_DATE = "2026-12-09"
WELL_FORMED = (
    "# Changelog\n"
    "\n"
    "## [Unreleased]\n"
    "\n"
    "- A change.\n"
    "\n"
    "**To upgrade:** run the command.\n"
    "\n"
    "## [0.6.1] - 2026-12-05\n"
    "\n"
    "- A note.\n"
    "  Its second line.\n"
    "\n"
    "**To upgrade:** run the command.\n"
    "\n"
    "## [0.6.0] - 2026-11-30\n"
    "\n"
    "<!-- A comment is no note. -->\n"
    "- A note below a comment.\n"
    "\n"
    "**To upgrade:** run the command.\n"
    "\n"
    "## [0.4.13] - 2026-11-04\n"
    "\n"
    "- A note from before the changelog.\n"
    "\n"
    "## [0.4.12] - 2026-10-30\n"
    "\n"
    "- Another.\n"
)
NOTHING_UNRELEASED = WELL_FORMED.replace(
    "- A change.\n\n**To upgrade:** run the command.\n\n", "", 1
)
A_COMMENT_ALONE_UNRELEASED = NOTHING_UNRELEASED.replace(
    "## [Unreleased]\n", "## [Unreleased]\n\n<!-- nothing yet -->\n", 1
)
A_RELEASE_WITHOUT_A_NOTE = WELL_FORMED.replace(
    "- A note below a comment.\n\n**To upgrade:** run the command.\n\n", "", 1
)


class Problems(unittest.TestCase):
    def problems(self, text, version=A_VERSION, date=A_DATE):
        return changelog.problems(text, version, date)

    def test_a_well_formed_changelog_has_none(self):
        self.assertEqual(self.problems(WELL_FORMED), [])

    def test_an_empty_unreleased_section_is_no_problem_between_releases(self):
        self.assertEqual(self.problems(NOTHING_UNRELEASED), [])

    def test_a_newest_section_that_is_not_the_stamped_release_is_one(self):
        found = self.problems(WELL_FORMED, NEXT_VERSION, NEXT_DATE)
        self.assertEqual(len(found), 1)
        self.assertIn(f"## [{NEXT_VERSION}] - {NEXT_DATE}", found[0])

    def test_a_missing_unreleased_heading_is_one(self):
        found = self.problems(WELL_FORMED.replace("## [Unreleased]\n", ""))
        self.assertTrue(any("Unreleased" in p for p in found))

    def test_a_release_listed_twice_or_out_of_order_is_one(self):
        twice = WELL_FORMED + "\n## [0.4.12] - 2026-10-30\n\n- Again.\n"
        swapped = WELL_FORMED.replace("[0.4.13] - 2026-11-04", "[0.4.11] - 2026-11-04")
        for text in (twice, swapped):
            with self.subTest(text=text[-60:]):
                self.assertTrue(any("newest first" in p for p in self.problems(text)))

    def test_versions_compare_as_numbers(self):
        text = WELL_FORMED.replace("[0.6.1] - 2026-12-05", "[0.10.0] - 2026-12-05")
        self.assertEqual(self.problems(text, "0.10.0", A_DATE), [])

    def test_a_date_that_rises_down_the_list_is_one(self):
        text = WELL_FORMED.replace("[0.4.12] - 2026-10-30", "[0.4.12] - 2026-11-29")
        self.assertTrue(any("dates" in p for p in self.problems(text)))

    def test_a_malformed_release_heading_is_one(self):
        text = WELL_FORMED.replace("## [0.6.0] - 2026-11-30", "## [0.6.0] 2026-11-30")
        self.assertTrue(any("malformed" in p for p in self.problems(text)))

    def test_a_heading_that_names_no_release_is_one(self):
        text = WELL_FORMED.replace("- A note.\n", "- A note.\n\n## Fixed\n\nProse.\n")
        self.assertIn("malformed release heading '## Fixed'", self.problems(text))

    def test_a_release_without_a_note_is_one(self):
        self.assertEqual(
            self.problems(A_RELEASE_WITHOUT_A_NOTE),
            ["## [0.6.0] - 2026-11-30: no note — a release says what changed"],
        )

    def test_a_sub_heading_in_a_release_is_one(self):
        text = WELL_FORMED.replace("- A note.\n", "### Changed\n\n- A note.\n")
        self.assertTrue(any("sub-heading" in p for p in self.problems(text)))

    def test_a_release_without_the_closing_upgrade_line_is_one(self):
        text = WELL_FORMED.replace(
            "  Its second line.\n\n**To upgrade:** run the command.\n",
            "  Its second line.\n",
        )
        found = self.problems(text)
        self.assertEqual(len(found), 1)
        self.assertIn("## [0.6.1] - 2026-12-05", found[0])

    def test_a_section_before_the_first_noted_release_owes_no_upgrade_line(self):
        self.assertEqual(self.problems(WELL_FORMED), [])
        text = WELL_FORMED.replace("- Another.\n", "Prose.\n")
        self.assertTrue(any("no list item" in p for p in self.problems(text)))

    def test_prose_above_the_upgrade_line_is_one(self):
        text = WELL_FORMED.replace("- A note.\n", "A paragraph.\n")
        self.assertTrue(any("no list item" in p for p in self.problems(text)))


class Stamp(unittest.TestCase):
    def test_the_notes_move_under_the_new_release_and_the_heading_stays(self):
        stamped = changelog.stamp(WELL_FORMED, NEXT_VERSION, NEXT_DATE)
        self.assertEqual(changelog.problems(stamped, NEXT_VERSION, NEXT_DATE), [])
        self.assertEqual(changelog.unreleased_notes(stamped), "")
        self.assertIn(
            f"## [{NEXT_VERSION}] - {NEXT_DATE}\n\n- A change.\n",
            stamped,
        )

    def test_a_cut_without_notes_is_refused(self):
        with self.assertRaises(changelog.ChangelogError) as caught:
            changelog.stamp(NOTHING_UNRELEASED, NEXT_VERSION, NEXT_DATE)
        self.assertIn("before the cut", str(caught.exception))

    def test_a_changelog_without_the_heading_is_refused(self):
        with self.assertRaises(changelog.ChangelogError):
            changelog.stamp("# Changelog\n", NEXT_VERSION, NEXT_DATE)

    def test_a_malformed_version_or_date_is_refused(self):
        for version, date in (("v0.6.2", NEXT_DATE), (NEXT_VERSION, "9 Dec")):
            with (
                self.subTest(version=version, date=date),
                self.assertRaises(changelog.ChangelogError),
            ):
                changelog.stamp(WELL_FORMED, version, date)


class Pending(unittest.TestCase):
    def run_pending(self, text):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "CHANGELOG.md"
            path.write_text(text, encoding="utf-8")
            with (
                mock.patch.object(changelog, "CHANGELOG", path),
                contextlib.redirect_stderr(io.StringIO()) as err,
            ):
                return changelog.main(["changelog.py", "pending"]), err.getvalue()

    def test_waiting_notes_exit_zero(self):
        self.assertEqual(self.run_pending(WELL_FORMED), (0, ""))

    def test_no_notes_exit_one_and_say_what_to_write(self):
        code, shown = self.run_pending(NOTHING_UNRELEASED)
        self.assertEqual(code, changelog.FAILURE_EXIT)
        self.assertIn("before the cut", shown)

    def test_a_comment_alone_is_no_waiting_note(self):
        code, _ = self.run_pending(A_COMMENT_ALONE_UNRELEASED)
        self.assertEqual(code, changelog.FAILURE_EXIT)

    def test_the_release_verb_writes_the_stamped_section(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "CHANGELOG.md"
            path.write_text(WELL_FORMED, encoding="utf-8")
            with (
                mock.patch.object(changelog, "CHANGELOG", path),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                code = changelog.main(
                    ["changelog.py", "release", NEXT_VERSION, NEXT_DATE]
                )
            self.assertEqual(code, 0)
            self.assertIn(
                f"## [{NEXT_VERSION}] - {NEXT_DATE}", path.read_text(encoding="utf-8")
            )


if __name__ == "__main__":
    unittest.main()
