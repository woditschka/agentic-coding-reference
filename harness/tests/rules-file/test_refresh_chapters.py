#!/usr/bin/env python3
"""Pin the chapter algebra, stamp upsert, and apply contract of refresh-chapters.py."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Run as a standalone script, sys.path[0] is this rules-file/ subdir; the
# shared loader lives one level up in tests/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _loader import ROOT, load

_SCRIPT = ROOT / "rules-file/refresh-chapters.py"

rc = load("refresh_chapters", "rules-file/refresh-chapters.py")

MEMORY_HEADING = "## Memory"
SCRATCH_HEADING = "## Scratch Directory"
SOURCE_CHAPTERS = (MEMORY_HEADING, SCRATCH_HEADING)
FENCED_HEADING = "## Not A Chapter"

NEW_MEMORY_DOCTRINE = "Managed memory doctrine, v2."
NEW_SCRATCH_DOCTRINE = "Managed scratch doctrine, v2."
OLD_MEMORY_DOCTRINE = "Old memory doctrine."
OLD_SCRATCH_DOCTRINE = "Old scratch doctrine."
PROJECT_PROSE = "Project prose."
PROJECT_HEADING = "## Build Commands"
FENCED_COMMAND = "make test"

STALE_DATE = "2026-01-01"
NEW_DATE = "2026-07-05"
SYMLINK_BOUND = 10
NOT_STAMPED = "date not stamped (no VERSION-DATE)"
FIRST_CONTACT = "--first-contact"

SOURCE = f"""{MEMORY_HEADING}

{NEW_MEMORY_DOCTRINE}

{SCRATCH_HEADING}

{NEW_SCRATCH_DOCTRINE}

```text
{FENCED_HEADING}
```
"""

TARGET = f"""# AGENTS.md

{PROJECT_PROSE}

{MEMORY_HEADING}

{OLD_MEMORY_DOCTRINE}

{PROJECT_HEADING}

```bash
{FENCED_COMMAND}
{MEMORY_HEADING}
```

{SCRATCH_HEADING}

{OLD_SCRATCH_DOCTRINE}
"""


def stamp(date: str) -> str:
    return f"<!-- harness: {date} -->"


class ChapterAlgebra(unittest.TestCase):
    def test_titles_are_fence_aware(self):
        self.assertEqual(rc.chapter_titles(SOURCE.splitlines()), list(SOURCE_CHAPTERS))

    def test_heading_present_ignores_fenced_mentions(self):
        lines = TARGET.splitlines()
        self.assertTrue(rc.heading_present(lines, MEMORY_HEADING))
        self.assertFalse(rc.heading_present(lines, "## Absent"))
        real = lines.index(MEMORY_HEADING)
        without = lines[:real] + lines[real + 1 :]
        self.assertFalse(rc.heading_present(without, MEMORY_HEADING))

    def test_extract_trims_trailing_blanks_and_keeps_fences(self):
        chapter = rc.extract_chapter(SOURCE.splitlines(), SCRATCH_HEADING)
        self.assertEqual(chapter[0], SCRATCH_HEADING)
        self.assertEqual(chapter[-1], "```")
        self.assertIn(FENCED_HEADING, chapter)

    def test_replace_swaps_only_the_named_chapter(self):
        out = rc.replace_chapter(
            TARGET.splitlines(),
            [MEMORY_HEADING, "", NEW_MEMORY_DOCTRINE],
            MEMORY_HEADING,
        )
        text = "\n".join(out)
        self.assertIn(NEW_MEMORY_DOCTRINE, text)
        self.assertNotIn(OLD_MEMORY_DOCTRINE, text)
        self.assertIn(OLD_SCRATCH_DOCTRINE, text)
        self.assertIn(FENCED_COMMAND, text)
        self.assertIn(PROJECT_PROSE, text)

    def test_replace_keeps_single_blank_before_next_heading(self):
        out = rc.replace_chapter(
            TARGET.splitlines(), [MEMORY_HEADING, "", "New."], MEMORY_HEADING
        )
        i = out.index("New.")
        self.assertEqual(out[i + 1], "")
        self.assertEqual(out[i + 2], PROJECT_HEADING)

    def test_replacing_the_last_chapter_keeps_it_last(self):
        out = rc.replace_chapter(
            TARGET.splitlines(),
            [SCRATCH_HEADING, "", "New scratch."],
            SCRATCH_HEADING,
        )
        self.assertEqual(out[-1], "New scratch.")

    def test_a_backtick_line_inside_a_tilde_block_closes_no_block(self):
        target = [MEMORY_HEADING, "~~~", "```", "~~~", PROJECT_HEADING, PROJECT_PROSE]
        out = rc.replace_chapter(target, [MEMORY_HEADING, "New."], MEMORY_HEADING)
        self.assertEqual(
            out, [MEMORY_HEADING, "New.", "", PROJECT_HEADING, PROJECT_PROSE]
        )

    def test_a_shorter_run_inside_a_longer_block_closes_no_block(self):
        target = [MEMORY_HEADING, "````", "```", PROJECT_HEADING, "````", "after"]
        self.assertEqual(rc.chapter_titles(target), [MEMORY_HEADING])

    def test_a_heading_after_a_closed_tilde_block_is_a_chapter(self):
        target = ["~~~", MEMORY_HEADING, "~~~", PROJECT_HEADING]
        self.assertEqual(rc.chapter_titles(target), [PROJECT_HEADING])
        self.assertFalse(rc.heading_present(target, MEMORY_HEADING))

    def test_a_block_left_open_in_the_replaced_chapter_is_refused(self):
        target = [MEMORY_HEADING, "```", "left open", PROJECT_HEADING, PROJECT_PROSE]
        with self.assertRaises(rc.RefreshError) as refused:
            rc.replace_chapter(target, [MEMORY_HEADING, "New."], MEMORY_HEADING)
        self.assertIn(MEMORY_HEADING, str(refused.exception))


class StampUpsert(unittest.TestCase):
    def test_stamp_prepends_and_replaces(self):
        out = rc.stamp_date([stamp(STALE_DATE), "# AGENTS.md"], NEW_DATE)
        self.assertEqual(out[0], stamp(NEW_DATE))
        self.assertEqual(out.count(stamp(NEW_DATE)), 1)
        self.assertNotIn(stamp(STALE_DATE), out)

    def test_stamp_removes_indented_stale_stamp(self):
        out = rc.stamp_date([f"  {stamp(STALE_DATE)}", "# X"], NEW_DATE)
        self.assertEqual(out, [stamp(NEW_DATE), "# X"])


class ApplyContract(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        self.source = self.root / "rules-file" / "managed-chapters.md"
        self.source.parent.mkdir()
        self.source.write_text(SOURCE, encoding="utf-8")
        self.claude = self.root / "AGENTS.md"
        self.claude.write_text(TARGET, encoding="utf-8")

    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(_SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_rules_file_symlink_that_leaves_the_project_is_refused_unwritten(self):
        project = self.root / "project"
        project.mkdir()
        outside = self.root / "outside.md"
        outside.write_text(TARGET, encoding="utf-8")
        (project / "AGENTS.md").symlink_to(outside)
        result = self.run_script(str(project / "AGENTS.md"), str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("resolves outside the project", result.stderr)
        self.assertEqual(outside.read_text(encoding="utf-8"), TARGET)

    def test_a_rules_file_symlink_inside_the_project_updates_the_backing_file(self):
        backing = self.root / "RULES.md"
        self.claude.rename(backing)
        self.claude.symlink_to("RULES.md")
        self.assertEqual(
            self.run_script(str(self.claude), str(self.root)).returncode, 0
        )
        self.assertTrue(self.claude.is_symlink())
        self.assertNotEqual(backing.read_text(encoding="utf-8"), TARGET)

    def test_the_refresh_keeps_the_rules_file_mode(self):
        self.claude.chmod(0o644)
        self.run_script(str(self.claude), str(self.root))
        self.assertEqual(self.claude.stat().st_mode & 0o777, 0o644)

    def test_refresh_reports_and_replaces(self):
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            result.stdout.strip(), f"{len(SOURCE_CHAPTERS)} refreshed, {NOT_STAMPED}"
        )
        text = self.claude.read_text(encoding="utf-8")
        self.assertIn(NEW_MEMORY_DOCTRINE, text)
        self.assertIn(NEW_SCRATCH_DOCTRINE, text)

    def test_version_date_is_read_from_root_and_stamped(self):
        (self.root / "VERSION-DATE").write_text(f"{NEW_DATE}\n", encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertIn(f", date {NEW_DATE} stamped", result.stdout)
        first = self.claude.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(first, stamp(NEW_DATE))

    def test_refresh_is_idempotent(self):
        self.run_script(str(self.claude), str(self.root))
        once = self.claude.read_text(encoding="utf-8")
        self.run_script(str(self.claude), str(self.root))
        self.assertEqual(self.claude.read_text(encoding="utf-8"), once)

    def test_absent_chapter_is_reported_and_left_for_init(self):
        self.claude.write_text(f"# P\n\n{MEMORY_HEADING}\n\nold\n", encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(
            result.stdout.strip(),
            f"1 refreshed, 1 absent: {SCRATCH_HEADING}, {NOT_STAMPED}",
        )

    def test_a_block_left_open_in_a_managed_chapter_leaves_the_file_unwritten(self):
        self.claude.write_text(
            f"{MEMORY_HEADING}\n\n```\nleft open\n\n{PROJECT_HEADING}\n\n{PROJECT_PROSE}\n",
            encoding="utf-8",
        )
        before = self.claude.read_text(encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(MEMORY_HEADING, result.stderr)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), before)

    def test_duplicate_source_heading_fails_before_any_write(self):
        self.source.write_text(
            f"{MEMORY_HEADING}\n\nfirst\n\n{MEMORY_HEADING}\n\ndup\n", encoding="utf-8"
        )
        before = self.claude.read_text(encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate", result.stderr)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), before)

    def test_a_crlf_target_is_refreshed_and_keeps_its_line_ending(self):
        self.claude.write_bytes(b"# P\r\n## Memory\r\nold\r\n\r\n## Ours\r\nkept\r\n")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 0)
        self.assertIn("1 refreshed", result.stdout)
        after = self.claude.read_bytes()
        self.assertNotIn(b"old", after)
        self.assertIn(b"## Ours\r\nkept\r\n", after)
        self.assertEqual(after.count(b"\n"), after.count(b"\r\n"))
        self.assertNotIn(b"\r\r", after)

    def test_a_byte_order_mark_stays_first_and_one_stamp_remains(self):
        self.claude.write_bytes(
            "\ufeff<!-- harness: 2025-01-01 -->\r\n# P\r\n## Memory\r\nold\r\n".encode()
        )
        self.run_script(str(self.claude), str(self.root), "2026-01-01")
        after = self.claude.read_bytes().decode("utf-8")
        self.assertTrue(after.startswith("\ufeff<!-- harness: 2026-01-01 -->\r\n"))
        self.assertEqual(after.count("<!-- harness:"), 1)
        self.assertEqual(after.count("\ufeff"), 1)

    def test_a_mixed_ending_file_keeps_each_line_ending(self):
        self.claude.write_bytes(b"# P\n## Memory\nold\n\n## Ours\nmine\r\nlone\rcr\n")
        self.run_script(str(self.claude), str(self.root))
        after = self.claude.read_bytes()
        self.assertNotIn(b"old", after)
        self.assertIn(b"## Ours\nmine\r\nlone\rcr\n", after)

    def test_a_line_separator_inside_a_line_breaks_no_line(self):
        self.claude.write_bytes(
            "# P\n## Memory\nold\n\n## Ours\na\u2028b\x0cc\n".encode()
        )
        self.run_script(str(self.claude), str(self.root))
        self.assertIn("a\u2028b\x0cc\n", self.claude.read_bytes().decode("utf-8"))

    def test_a_second_refresh_changes_no_byte(self):
        for ending in (b"\n", b"\r\n"):
            with self.subTest(ending=ending):
                self.claude.write_bytes(b"# P\n## Memory\nold\n".replace(b"\n", ending))
                self.run_script(str(self.claude), str(self.root))
                first = self.claude.read_bytes()
                self.run_script(str(self.claude), str(self.root))
                self.assertEqual(self.claude.read_bytes(), first)

    def test_source_not_starting_with_heading_fails(self):
        self.source.write_text(f"prose first\n\n{MEMORY_HEADING}\n", encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("must start with a '## ' heading", result.stderr)

    def test_symlinked_target_updates_backing_file_and_stays_a_link(self):
        real = self.root / "real-AGENTS.md"
        self.claude.replace(real)
        self.claude.symlink_to(real.name)
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 0)
        self.assertTrue(self.claude.is_symlink())
        self.assertIn(NEW_MEMORY_DOCTRINE, real.read_text(encoding="utf-8"))

    def test_symlink_cycle_fails_loud_instead_of_hanging(self):
        # Unit-level: the CLI's existence check refuses a cyclic target first,
        # so the bound is reachable only on the write path.
        a = self.root / "a.md"
        b = self.root / "b.md"
        a.symlink_to(b.name)
        b.symlink_to(a.name)
        with self.assertRaises(SystemExit) as ctx:
            rc.resolve_symlink(a)
        self.assertIn("symlink chain", str(ctx.exception))
        self.assertIn(str(a), str(ctx.exception))

    def test_symlink_chain_within_bound_still_resolves(self):
        real = self.root / "real-AGENTS.md"
        self.claude.replace(real)
        prev = real
        for i in range(SYMLINK_BOUND):
            link = self.root / f"link{i}.md"
            link.symlink_to(prev.name)
            prev = link
        result = self.run_script(str(prev), str(self.root))
        self.assertEqual(result.returncode, 0)
        self.assertIn(NEW_MEMORY_DOCTRINE, real.read_text(encoding="utf-8"))

    def test_first_contact_keeps_a_chapter_the_project_wrote_after_the_harness_one(
        self,
    ):
        result = self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        self.assertEqual(result.returncode, 0)
        lines = self.claude.read_text(encoding="utf-8").splitlines()
        new = lines.index(NEW_MEMORY_DOCTRINE)
        kept = lines.index(f"{MEMORY_HEADING} (project)")
        self.assertEqual(lines.index(MEMORY_HEADING) + 2, new)
        self.assertEqual(new + 2, kept)
        self.assertEqual(lines[kept + 2], OLD_MEMORY_DOCTRINE)
        self.assertLess(kept, lines.index(PROJECT_HEADING))
        self.assertIn(f"kept: {MEMORY_HEADING} (project)", result.stdout)
        self.assertIn(f"{SCRATCH_HEADING} (project)", result.stdout)

    def test_first_contact_keeps_no_chapter_of_a_stamped_file(self):
        self.claude.write_text(f"{stamp(STALE_DATE)}\n{TARGET}", encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        text = self.claude.read_text(encoding="utf-8")
        self.assertNotIn("(project)", text)
        self.assertNotIn(OLD_MEMORY_DOCTRINE, text)
        self.assertNotIn("kept", result.stdout)

    def test_first_contact_keeps_no_empty_chapter_and_none_equal_to_the_source(self):
        self.claude.write_text(
            f"# P\n\n{MEMORY_HEADING}\n\n{SCRATCH_HEADING}\n\n"
            f"{NEW_SCRATCH_DOCTRINE}\n\n```text\n{FENCED_HEADING}\n```\n",
            encoding="utf-8",
        )
        result = self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        self.assertNotIn("(project)", self.claude.read_text(encoding="utf-8"))
        self.assertNotIn("kept", result.stdout)

    def test_first_contact_keeps_no_second_copy_beside_a_kept_chapter(self):
        self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        once = self.claude.read_text(encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), once)
        self.assertNotIn("kept", result.stdout)

    def test_first_contact_keeps_text_written_beside_a_kept_chapter_under_a_numbered_heading(
        self,
    ):
        self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        once = self.claude.read_text(encoding="utf-8")
        self.claude.write_text(
            once.replace(NEW_MEMORY_DOCTRINE, "Written since."), encoding="utf-8"
        )
        result = self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        text = self.claude.read_text(encoding="utf-8")
        self.assertIn(f"{MEMORY_HEADING} (project 2)\n\nWritten since.", text)
        self.assertIn(f"{MEMORY_HEADING} (project)\n\n{OLD_MEMORY_DOCTRINE}", text)
        self.assertIn(NEW_MEMORY_DOCTRINE, text)
        self.assertIn(f"kept: {MEMORY_HEADING} (project 2)", result.stdout)

    def test_first_contact_keeps_a_chapter_below_a_byte_order_mark(self):
        self.claude.write_bytes(("\ufeff" + TARGET).encode("utf-8"))
        self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        raw = self.claude.read_bytes().decode("utf-8")
        self.assertTrue(raw.startswith("\ufeff"))
        self.assertEqual(raw.count("\ufeff"), 1)
        self.assertIn(f"{MEMORY_HEADING} (project)\n\n{OLD_MEMORY_DOCTRINE}", raw)

    def test_first_contact_keeps_each_line_ending_of_a_file_that_mixes_them(self):
        mixed = TARGET.replace(
            f"{OLD_MEMORY_DOCTRINE}\n", f"{OLD_MEMORY_DOCTRINE}\r\n"
        ).replace(f"{PROJECT_PROSE}\n", f"{PROJECT_PROSE}\r\n")
        self.claude.write_bytes(mixed.encode("utf-8"))
        self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        raw = self.claude.read_bytes().decode("utf-8")
        self.assertIn(f"{MEMORY_HEADING} (project)\n\n{OLD_MEMORY_DOCTRINE}\r\n", raw)
        self.assertIn(f"{PROJECT_PROSE}\r\n", raw)
        self.assertEqual(raw.count("\r\n"), 2)

    def test_a_heading_inside_an_html_comment_is_no_chapter(self):
        self.claude.write_text(
            f"# P\n\n<!--\n{MEMORY_HEADING}\nold notes\n-->\n\nKept prose.\n\n"
            f"{PROJECT_HEADING}\n\nBuild.\n",
            encoding="utf-8",
        )
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.claude.read_text(encoding="utf-8")
        self.assertIn(f"<!--\n{MEMORY_HEADING}\nold notes\n-->\n\nKept prose.", text)
        self.assertIn(f"absent: {MEMORY_HEADING}", result.stdout)

    def test_a_chapter_ends_at_the_heading_below_a_comment_it_holds(self):
        self.claude.write_text(
            f"{MEMORY_HEADING}\n\n<!--\n## Hidden\n-->\n\nOld.\n\n"
            f"{PROJECT_HEADING}\n\nBuild.\n",
            encoding="utf-8",
        )
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.claude.read_text(encoding="utf-8")
        self.assertNotIn("## Hidden", text)
        self.assertIn(f"{PROJECT_HEADING}\n\nBuild.", text)

    def test_a_comment_left_open_in_a_managed_chapter_stops_the_refresh(self):
        before = f"{MEMORY_HEADING}\n\n<!-- a note\n\n{PROJECT_HEADING}\n\nBuild.\n"
        self.claude.write_text(before, encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("comment that never closes", result.stderr)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), before)

    def test_a_comment_left_open_above_a_managed_chapter_stops_the_refresh(self):
        before = f"# Rules\n\n<!-- a note\n\n{MEMORY_HEADING}\n\nOld.\n"
        self.claude.write_text(before, encoding="utf-8")
        result = self.run_script(str(self.claude), str(self.root))
        self.assertEqual(result.returncode, 1)
        self.assertIn("comment that never closes holds the line", result.stderr)
        self.assertEqual(self.claude.read_text(encoding="utf-8"), before)

    def test_a_refresh_without_the_option_keeps_no_chapter(self):
        result = self.run_script(str(self.claude), str(self.root))
        self.assertNotIn("(project)", self.claude.read_text(encoding="utf-8"))
        self.assertNotIn("kept", result.stdout)

    def test_first_contact_keeps_a_crlf_chapter_with_its_line_ending(self):
        self.claude.write_bytes(TARGET.replace("\n", "\r\n").encode("utf-8"))
        self.run_script(str(self.claude), str(self.root), FIRST_CONTACT)
        raw = self.claude.read_bytes().decode("utf-8")
        self.assertIn(f"{MEMORY_HEADING} (project)\r\n\r\n{OLD_MEMORY_DOCTRINE}", raw)
        self.assertEqual(raw.count("\r\n"), raw.count("\n"))

    def test_missing_target_and_missing_source_fail(self):
        self.assertEqual(
            self.run_script(str(self.root / "no.md"), str(self.root)).returncode, 1
        )
        result = self.run_script(str(self.claude), str(self.root / "nowhere"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing chapter source", result.stderr)


if __name__ == "__main__":
    unittest.main()
