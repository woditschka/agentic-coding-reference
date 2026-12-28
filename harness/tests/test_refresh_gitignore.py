#!/usr/bin/env python3
"""The gitignore refresh: channel-aware ensure-present lines under a one-time header, and one line for the engine folder."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load
from folders import a_folder

_SCRIPT = ROOT / "refresh-gitignore.py"

rg = load("refresh_gitignore", "refresh-gitignore.py")

COPY = "copy"
ENGINES = "scripts/agent-team/"
MANIFEST = "manifest"
OFFCOPY_CHANNELS = (MANIFEST, "marketplace")
TEMPLATE = (
    "# Handoff ledger\n.scratch/\n\n"
    "# Operating-system metadata\n.DS_Store\n\n"
    "# Harness runtime\n.claude/skills/*\nscripts/agent-team/*\n"
)
COPY_LINES = [".scratch/", ".DS_Store"]
OFFCOPY_LINES = [
    ".scratch/",
    ".DS_Store",
    ".claude/skills/*",
    "scripts/agent-team/*",
]
CRLF_FILE = b"build/\r\ndist/\r\n"
LATIN_1_FILE = "# caf\u00e9\nbuild/\n".encode("latin-1")


class DesiredLines(unittest.TestCase):
    def test_the_copy_channel_ensures_every_line_above_the_runtime_section(self):
        self.assertEqual(rg.desired_lines(TEMPLATE, COPY), COPY_LINES)

    def test_a_block_without_a_runtime_section_is_ensured_whole_off_copy(self):
        suites = "# suites\nscripts/agent-team/tests/\n"
        self.assertEqual(
            rg.desired_lines(suites, "suites"), ["scripts/agent-team/tests/"]
        )

    def test_an_offcopy_channel_ensures_every_runtime_path(self):
        for channel in OFFCOPY_CHANNELS:
            with self.subTest(channel=channel):
                self.assertEqual(rg.desired_lines(TEMPLATE, channel), OFFCOPY_LINES)

    def test_comments_and_blanks_are_skipped(self):
        self.assertNotIn("# runtime", rg.desired_lines(TEMPLATE, MANIFEST))


class RefreshedText(unittest.TestCase):
    def test_an_empty_target_gains_the_header_and_every_line(self):
        out, added = rg.refreshed_text("", TEMPLATE, MANIFEST)
        self.assertEqual(added, len(OFFCOPY_LINES))
        self.assertIn(rg.HEADER, out)
        self.assertIn(".scratch/\n", out)
        self.assertTrue(out.endswith("scripts/agent-team/*\n"))

    def test_existing_lines_are_not_duplicated(self):
        first, _ = rg.refreshed_text("", TEMPLATE, MANIFEST)
        second, added = rg.refreshed_text(first, TEMPLATE, MANIFEST)
        self.assertEqual(added, 0)
        self.assertEqual(second, first)

    def test_the_header_is_added_once(self):
        first, _ = rg.refreshed_text("", TEMPLATE, COPY)
        second, added = rg.refreshed_text(first, TEMPLATE, MANIFEST)
        self.assertEqual(added, len(OFFCOPY_LINES) - len(COPY_LINES))
        self.assertEqual(second.count(rg.MARKER), 1)

    def test_project_lines_and_reincludes_are_kept_verbatim(self):
        project = "node_modules/\n!.claude/skills/my-extension/\n"
        out, _ = rg.refreshed_text(project, TEMPLATE, MANIFEST)
        added = {*OFFCOPY_LINES, *rg.HEADER.splitlines()}
        kept = [line for line in out.splitlines() if line not in added]
        self.assertEqual(kept, project.splitlines())

    def test_an_unterminated_final_line_is_not_corrupted(self):
        out, _ = rg.refreshed_text("node_modules/", TEMPLATE, COPY)
        self.assertIn("node_modules/\n", out)
        self.assertNotIn("node_modules/.scratch/", out)

    def test_the_newline_guard_holds_when_the_header_is_suppressed(self):
        # A target already carrying the marker suppresses the header, whose
        # leading newline otherwise masks the guard; only the guard keeps the
        # appended path off the unterminated final line.
        out, _ = rg.refreshed_text(
            "# my harness runtime notes\nmy-own/", TEMPLATE, MANIFEST
        )
        self.assertIn("my-own/\n", out)
        self.assertNotIn("my-own/.scratch/", out)
        self.assertNotIn(rg.HEADER, out)

    def test_a_target_line_extending_a_template_line_does_not_mask_it(self):
        out, added = rg.refreshed_text(".scratch/x\n", TEMPLATE, COPY)
        self.assertEqual(added, len(COPY_LINES))
        self.assertIn("\n.scratch/\n", out)

    def test_a_line_the_project_already_ignores_is_not_appended_again(self):
        project = "# OS\n.DS_Store\n.scratch/\n"
        out, added = rg.refreshed_text(project, TEMPLATE, COPY)
        self.assertEqual(added, 0)
        self.assertEqual(out, project)

    def test_a_line_the_template_dropped_is_never_removed(self):
        stale = rg.HEADER + "old/path.py\n"
        out, added = rg.refreshed_text(stale, TEMPLATE, COPY)
        self.assertIn("old/path.py\n", out)
        self.assertEqual(added, len(COPY_LINES))


class OneEngineLine(unittest.TestCase):
    """The lines a release up to v0.6.6 wrote for each engine file become the folder's one."""

    LISTED = (
        "build/\n"
        "schemas/scratch/*\n"
        "scripts/agent-team/handoff.py\n"
        "scripts/agent-team/handoff/view.py\n"
        "scripts/agent-team/tests/test_handoff.py\n"
        "!.claude/skills/my-extension/\n"
        "scripts/my-tool.log\n"
    )

    def test_the_folder_line_takes_the_place_of_the_listed_files(self):
        out, replaced = rg.with_one_engine_line(self.LISTED)
        self.assertEqual(replaced, 3)
        self.assertEqual(
            out,
            "build/\nschemas/scratch/*\nscripts/agent-team/*\n"
            "!.claude/skills/my-extension/\nscripts/my-tool.log\n",
        )

    def test_a_second_run_changes_nothing(self):
        once, _ = rg.with_one_engine_line(self.LISTED)
        self.assertEqual(rg.with_one_engine_line(once), (once, 0))

    def test_listed_files_beside_the_folder_line_leave_one_line(self):
        text = "scripts/agent-team/*\nscripts/agent-team/handoff.py"
        self.assertEqual(rg.with_one_engine_line(text), ("scripts/agent-team/*\n", 1))

    def test_the_folder_line_keeps_its_place_below_a_suites_line(self):
        text = (
            "scripts/agent-team/tests/\n# Harness runtime\n"
            "scripts/agent-team/handoff.py\n"
        )
        self.assertEqual(
            rg.with_one_engine_line(text),
            (
                "scripts/agent-team/tests/\n# Harness runtime\nscripts/agent-team/*\n",
                1,
            ),
        )

    def test_what_git_ignores_of_the_projects_own_stays_the_same(self):
        listed = "scripts/agent-team/handoff.py\n"
        cases = {
            "a path below a re-included folder": (
                listed + "!scripts/agent-team/mine/\nscripts/agent-team/mine/cache/\n",
                {
                    f"{ENGINES}mine/a.py": False,
                    f"{ENGINES}mine/cache/b": True,
                    f"{ENGINES}handoff.py": True,
                },
            ),
            "a nested re-include": (
                "scripts/agent-team/*\n!scripts/agent-team/handoff/\n"
                "scripts/agent-team/handoff/*\n!scripts/agent-team/handoff/mine.py\n",
                {
                    f"{ENGINES}handoff/mine.py": False,
                    f"{ENGINES}handoff/text.py": True,
                },
            ),
            "a re-include above the listed files": (
                "!scripts/agent-team/mine.py\n" + listed,
                {
                    f"{ENGINES}mine.py": False,
                    f"{ENGINES}handoff.py": True,
                    f"{ENGINES}gate.py": True,
                },
            ),
            "a re-include alone": (
                "!/scripts/agent-team/mine.py",
                {f"{ENGINES}mine.py": False, f"{ENGINES}handoff.py": True},
            ),
            "a re-include in a folder whose line the file lacks": (
                "!.claude/skills/mine/\n",
                {
                    ".claude/skills/mine/SKILL.md": False,
                    ".claude/skills/other/SKILL.md": True,
                },
            ),
        }
        for name, (text, ignored) in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as td:
                subprocess.run(["git", "init", "-q", td], check=True)
                migrated, _ = rg.with_one_engine_line(text)
                out, _ = rg.refreshed_text(migrated, TEMPLATE, MANIFEST)
                (Path(td) / ".gitignore").write_text(out, encoding="utf-8")
                for path, expected in ignored.items():
                    answer = subprocess.run(
                        ["git", "-C", td, "check-ignore", "-q", path],
                        check=False,
                    )
                    self.assertEqual(answer.returncode == 0, expected, path)

    def test_a_file_without_engine_lines_is_untouched(self):
        self.assertEqual(rg.with_one_engine_line("build/"), ("build/", 0))


class ProjectFile(unittest.TestCase):
    def setUp(self):
        folder = a_folder(self)
        self.target = folder / ".gitignore"
        self.block = folder / "block.txt"
        self.block.write_text(TEMPLATE, encoding="utf-8")
        self.said = io.StringIO()

    def refresh(self):
        with contextlib.redirect_stderr(self.said), contextlib.redirect_stdout(None):
            return rg.main(["", str(self.target), str(self.block), MANIFEST])

    def test_a_file_with_crlf_endings_keeps_them_on_every_line(self):
        self.target.write_bytes(CRLF_FILE)

        self.refresh()

        after = self.target.read_bytes()
        self.assertEqual(after.count(b"\n"), after.count(b"\r\n"))

    def test_a_file_that_is_not_utf8_is_named_and_left_unchanged(self):
        self.target.write_bytes(LATIN_1_FILE)

        code = self.refresh()

        self.assertEqual(code, rg.FAILURE_EXIT)
        self.assertIn(".gitignore is not UTF-8 text", self.said.getvalue())
        self.assertEqual(self.target.read_bytes(), LATIN_1_FILE)


class CommandLineContract(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(
            [sys.executable, str(_SCRIPT), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_gitignore_symlink_that_leaves_the_project_is_refused_unwritten(self):
        with tempfile.TemporaryDirectory() as td:
            project, outside = Path(td) / "project", Path(td) / "outside"
            project.mkdir()
            outside.mkdir()
            source = Path(td) / "block.txt"
            source.write_text(TEMPLATE, encoding="utf-8")
            for name, live in (("dangling", False), ("live", True)):
                with self.subTest(name=name):
                    victim = outside / name
                    if live:
                        victim.write_text("keep\n", encoding="utf-8")
                    link = project / ".gitignore"
                    link.unlink(missing_ok=True)
                    link.symlink_to(victim)
                    result = self.run_script(str(link), str(source), MANIFEST)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn(
                        "leads out of the project through one, so it was not changed",
                        result.stderr,
                    )
                    self.assertEqual(victim.exists(), live)
                    if live:
                        self.assertEqual(victim.read_text("utf-8"), "keep\n")

    def test_a_missing_target_is_created_and_the_count_reported(self):
        with tempfile.TemporaryDirectory() as td:
            template = Path(td) / "block.txt"
            template.write_text(TEMPLATE, encoding="utf-8")
            target = Path(td) / ".gitignore"
            result = self.run_script(str(target), str(template), MANIFEST)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(
                result.stdout.strip(),
                f"gitignore: {len(OFFCOPY_LINES)} path(s) added",
            )
            self.assertTrue(target.is_file())

    def test_an_install_off_the_copy_channel_migrates_the_listed_files(self):
        suites = "# suites\nscripts/agent-team/tests/\n"
        listed = "scripts/agent-team/handoff.py\nscripts/agent-team/handoff/view.py\n"
        cases = (
            (MANIFEST, TEMPLATE, False),
            ("marketplace", TEMPLATE, False),
            # The copy channel commits the engines and ignores its suites.
            (COPY, TEMPLATE, True),
            ("suites", suites, True),
        )
        for channel, block, kept in cases:
            with self.subTest(channel=channel), tempfile.TemporaryDirectory() as td:
                template, target = Path(td) / "block.txt", Path(td) / ".gitignore"
                template.write_text(block, encoding="utf-8")
                target.write_text(listed, encoding="utf-8")
                result = self.run_script(str(target), str(template), channel)
                self.assertEqual(result.returncode, 0)
                after = target.read_text(encoding="utf-8")
                self.assertEqual(listed in after, kept)
                self.assertEqual("scripts/agent-team/*\n" in after, not kept)
                self.assertEqual("replaces 2 line(s)" in result.stdout, not kept)

    def test_a_missing_block_source_fails_loud(self):
        with tempfile.TemporaryDirectory() as td:
            result = self.run_script(
                str(Path(td) / ".gitignore"), str(Path(td) / "no.txt"), COPY
            )
            self.assertEqual(result.returncode, rg.FAILURE_EXIT)
            self.assertIn("missing block source", result.stderr)

    def test_a_single_argument_is_a_usage_error(self):
        result = self.run_script("only-one-arg")
        self.assertEqual(result.returncode, rg.USAGE_EXIT)


if __name__ == "__main__":
    unittest.main()
