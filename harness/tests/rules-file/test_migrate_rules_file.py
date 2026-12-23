#!/usr/bin/env python3
"""Pin the rules-file migration, and hold its import test to the doctor's and the guard hook's."""

import itertools
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

# Run as a standalone script, sys.path[0] is this rules-file/ subdir; the
# shared loader lives one level up in tests/.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _loader import ROOT, load
from folders import a_folder

_SCRIPT = ROOT / "rules-file/migrate-rules-file.py"

migrate = load("migrate_rules_file", "rules-file/migrate-rules-file.py")
doctor = load("doctor", "core/scripts/agent-team/doctor.py")
guard = load("rules_file_guard", "core/.claude/hooks/rules-file-guard.py")
registry = load("registry", "registry.py")

AUTHORED = "# Widget\n\nProject rules.\n"
THE_IMPORT = "@AGENTS.md\n"
SOME_MODE = 0o640
SOME_MTIME = 1_600_000_000


def run_script(*argv):
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *[str(a) for a in argv]],
        capture_output=True,
        text=True,
        check=False,
    )


class ScratchProject:
    """An empty project folder, in a holder that shows what is written beside it."""

    def __init__(self, top: Path) -> None:
        self.holder = top
        self.target = top / "project"
        self.target.mkdir()

    def plant(self, rel, content=AUTHORED):
        path = self.target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def snapshot(self):
        """Return every file and link of the holder with what it holds."""
        return {
            path.relative_to(self.holder).as_posix(): (
                str(path.readlink()) if path.is_symlink() else path.read_bytes()
            )
            for path in self.holder.rglob("*")
            if path.is_symlink() or path.is_file()
        }


def an_empty_project(test: unittest.TestCase) -> ScratchProject:
    return ScratchProject(a_folder(test))


def assert_refused(test, project, fragment):
    before = project.snapshot()
    result = run_script(project.target)
    test.assertEqual(result.returncode, 1, result.stdout)
    test.assertIn(fragment, result.stderr)
    test.assertEqual(project.snapshot(), before)


class Rename(unittest.TestCase):
    def setUp(self):
        self.project = an_empty_project(self)

    def test_a_legacy_file_becomes_the_rules_file_byte_for_byte(self):
        legacy = self.project.plant("CLAUDE.md", "# Widget\r\n\r\ncafé\r\n")
        legacy.chmod(SOME_MODE)
        os.utime(legacy, (SOME_MTIME, SOME_MTIME))
        before = legacy.read_bytes()
        result = run_script(self.project.target)
        rules = self.project.target / "AGENTS.md"
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "CLAUDE.md → AGENTS.md (renamed; content unchanged)", result.stdout
        )
        self.assertFalse(legacy.exists())
        self.assertEqual(rules.read_bytes(), before)
        self.assertEqual(rules.stat().st_mode & 0o777, SOME_MODE)
        self.assertEqual(int(rules.stat().st_mtime), SOME_MTIME)

    def test_an_unreadable_legacy_file_is_still_renamed(self):
        legacy = self.project.plant("CLAUDE.md")
        legacy.chmod(0)
        self.addCleanup(lambda: (self.project.target / "AGENTS.md").chmod(0o644))
        self.assertEqual(run_script(self.project.target).returncode, 0)
        self.assertTrue((self.project.target / "AGENTS.md").exists())

    def test_a_legacy_file_under_the_claude_directory_moves_to_the_root(self):
        self.project.plant(".claude/CLAUDE.md")
        result = run_script(self.project.target)
        self.assertIn("moved to the project root", result.stdout)
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )
        self.assertFalse((self.project.target / ".claude/CLAUDE.md").exists())

    def test_a_rules_file_symlink_onto_the_legacy_file_becomes_the_file(self):
        self.project.plant("CLAUDE.md")
        (self.project.target / "AGENTS.md").symlink_to("CLAUDE.md")
        self.assertEqual(run_script(self.project.target).returncode, 0)
        self.assertFalse((self.project.target / "AGENTS.md").is_symlink())
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )

    def test_the_plan_prints_the_same_lines_and_writes_nothing(self):
        self.project.plant("CLAUDE.md")
        before = self.project.snapshot()
        planned = run_script(self.project.target, "--plan")
        self.assertEqual(self.project.snapshot(), before)
        self.assertEqual(planned.stdout, run_script(self.project.target).stdout)


class Links(unittest.TestCase):
    def setUp(self):
        self.project = an_empty_project(self)

    def test_a_legacy_symlink_onto_the_rules_file_is_removed(self):
        self.project.plant("AGENTS.md")
        (self.project.target / "CLAUDE.md").symlink_to("AGENTS.md")
        result = run_script(self.project.target)
        self.assertIn("CLAUDE.md symlink (removed)", result.stdout)
        self.assertFalse((self.project.target / "CLAUDE.md").is_symlink())
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )

    def test_a_nested_symlink_onto_the_legacy_file_is_removed_with_the_rename(self):
        self.project.plant("CLAUDE.md")
        (self.project.target / ".claude").mkdir()
        (self.project.target / ".claude/CLAUDE.md").symlink_to("../CLAUDE.md")
        self.assertEqual(run_script(self.project.target).returncode, 0)
        self.assertFalse((self.project.target / ".claude/CLAUDE.md").is_symlink())
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )

    def test_a_root_symlink_onto_the_nested_legacy_file_is_removed_with_the_rename(
        self,
    ):
        self.project.plant(".claude/CLAUDE.md")
        (self.project.target / "CLAUDE.md").symlink_to(".claude/CLAUDE.md")
        self.assertEqual(run_script(self.project.target).returncode, 0)
        self.assertFalse((self.project.target / "CLAUDE.md").is_symlink())
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )

    def test_a_symlink_to_another_file_is_refused(self):
        self.project.plant("elsewhere.md")
        (self.project.target / "CLAUDE.md").symlink_to("elsewhere.md")
        assert_refused(
            self,
            self.project,
            "leads neither to AGENTS.md nor to the legacy rules file",
        )

    def test_a_broken_symlink_is_refused(self):
        (self.project.target / "CLAUDE.md").symlink_to("gone.md")
        assert_refused(
            self, self.project, "CLAUDE.md is a symlink that leads to no file"
        )

    def test_a_symlinked_claude_directory_never_reaches_a_file_outside(self):
        outside = self.project.holder / "outside"
        outside.mkdir()
        (outside / "CLAUDE.md").write_text("the user's own rules\n", encoding="utf-8")
        (self.project.target / ".claude").symlink_to(outside)
        assert_refused(
            self, self.project, "is behind a symlink that leads out of the project"
        )


class Refusals(unittest.TestCase):
    def setUp(self):
        self.project = an_empty_project(self)

    def test_two_authored_rules_files_are_refused(self):
        self.project.plant("CLAUDE.md")
        self.project.plant("AGENTS.md", "# Other\n")
        assert_refused(self, self.project, "CLAUDE.md and AGENTS.md both carry content")

    def test_two_authored_legacy_files_are_refused(self):
        self.project.plant("CLAUDE.md")
        self.project.plant(".claude/CLAUDE.md", "# Other\n")
        assert_refused(
            self, self.project, "CLAUDE.md and .claude/CLAUDE.md both carry content"
        )

    def test_a_rules_file_that_is_a_directory_is_refused(self):
        self.project.plant("CLAUDE.md")
        (self.project.target / "AGENTS.md").mkdir()
        assert_refused(self, self.project, "AGENTS.md is not a regular file")

    def test_a_rules_file_that_appears_after_the_plan_is_never_replaced(self):
        legacy = self.project.plant("CLAUDE.md")
        planned = migrate.plan(self.project.target)
        late = self.project.plant("AGENTS.md", "# Late\n")
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.project.target, planned)
        self.assertEqual(late.read_text("utf-8"), "# Late\n")
        self.assertTrue(legacy.is_file())

    def test_a_link_replaced_by_a_file_after_the_plan_is_never_unlinked(self):
        self.project.plant("AGENTS.md")
        link = self.project.target / "CLAUDE.md"
        link.symlink_to("AGENTS.md")
        planned = migrate.plan(self.project.target)
        link.unlink()
        link.write_text("# Written since\n", encoding="utf-8")
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.project.target, planned)
        self.assertEqual(link.read_text("utf-8"), "# Written since\n")

    def test_a_directory_swapped_for_an_outside_link_after_the_plan_is_refused(self):
        self.project.plant(".claude/CLAUDE.md")
        planned = migrate.plan(self.project.target)
        outside = self.project.holder / "outside"
        outside.mkdir()
        (outside / "CLAUDE.md").write_text("the user's own rules\n", encoding="utf-8")
        shutil.rmtree(self.project.target / ".claude")
        (self.project.target / ".claude").symlink_to(outside)
        with self.assertRaises(migrate.MigrationError):
            migrate.migrate(self.project.target, planned)
        self.assertTrue((outside / "CLAUDE.md").is_file())

    def test_an_unwritable_project_is_refused_at_the_plan(self):
        self.project.plant("CLAUDE.md")
        self.project.target.chmod(0o555)
        self.addCleanup(self.project.target.chmod, 0o755)
        if os.access(self.project.target, os.W_OK):
            self.skipTest("the user writes through directory permissions")
        result = run_script(self.project.target, "--plan")
        self.assertEqual(result.returncode, 1)
        self.assertIn("is not writable", result.stderr)

    def test_a_missing_target_and_a_wrong_command_line_fail_loud(self):
        self.assertEqual(run_script(self.project.target / "missing").returncode, 1)
        self.assertEqual(run_script(self.project.target, "--force").returncode, 2)
        self.assertEqual(run_script("--plan").returncode, 2)
        self.assertEqual(run_script("--help").returncode, 2)
        self.assertEqual(run_script().returncode, 2)


class Imports(unittest.TestCase):
    def setUp(self):
        self.project = an_empty_project(self)

    def test_the_import_stub_is_kept_in_silence(self):
        self.project.plant("AGENTS.md")
        self.project.plant("CLAUDE.md", THE_IMPORT)
        before = self.project.snapshot()
        result = run_script(self.project.target)
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertEqual(self.project.snapshot(), before)

    def test_an_import_with_more_content_is_kept_and_reported(self):
        self.project.plant("AGENTS.md")
        self.project.plant("CLAUDE.md", "@./AGENTS.md\n\n## Claude Code\n\nExtras.\n")
        before = self.project.snapshot()
        result = run_script(self.project.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "CLAUDE.md imports AGENTS.md and holds more content", result.stdout
        )
        self.assertEqual(self.project.snapshot(), before)

    def test_a_stub_is_never_renamed_into_a_rules_file_importing_itself(self):
        self.project.plant("CLAUDE.md", "﻿" + THE_IMPORT)
        result = run_script(self.project.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("imports AGENTS.md, which does not exist", result.stdout)
        self.assertFalse((self.project.target / "AGENTS.md").exists())

    def test_an_import_only_file_under_the_claude_directory_is_refused(self):
        self.project.plant(".claude/CLAUDE.md", THE_IMPORT)
        assert_refused(self, self.project, "holds only an import of AGENTS.md")
        self.project.plant("AGENTS.md")
        assert_refused(self, self.project, "holds only an import of AGENTS.md")

    def test_a_nested_file_is_never_moved_into_a_rules_file_importing_itself(self):
        self.project.plant(".claude/CLAUDE.md", THE_IMPORT + AUTHORED)
        assert_refused(
            self,
            self.project,
            "would import itself after the rename, so nothing was renamed. Remove the import line",
        )

    def test_a_stub_beside_a_renamed_nested_file_reports_no_missing_rules_file(self):
        self.project.plant("CLAUDE.md", THE_IMPORT)
        self.project.plant(".claude/CLAUDE.md")
        result = run_script(self.project.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("does not exist", result.stdout)
        self.assertEqual(
            (self.project.target / "AGENTS.md").read_text("utf-8"), AUTHORED
        )

    def test_a_local_file_that_imports_the_rules_file_is_still_reported(self):
        self.project.plant("AGENTS.md")
        self.project.plant("CLAUDE.local.md", THE_IMPORT)
        self.assertIn(
            "CLAUDE.local.md exists, and Claude Code reads it",
            run_script(self.project.target).stdout,
        )

    def test_a_workspace_member_with_a_legacy_file_is_named_and_left(self):
        self.project.plant("AGENTS.md")
        self.project.plant(
            "scripts/layout.toml",
            "[workspace.members]\n"
            'api = { path = "../member-api" }\n'
            'web = { path = "../member-web" }\n'
            'gone = { path = "../member-absent" }\n',
        )
        api, web = (
            self.project.holder / "member-api",
            self.project.holder / "member-web",
        )
        api.mkdir()
        web.mkdir()
        (api / "CLAUDE.md").write_text("defers to the umbrella\n", encoding="utf-8")
        (web / "AGENTS.md").write_text("defers to the umbrella\n", encoding="utf-8")
        before = self.project.snapshot()
        result = run_script(self.project.target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("workspace member api (../member-api)", result.stdout)
        self.assertNotIn("member web", result.stdout)
        self.assertNotIn("member gone", result.stdout)
        self.assertEqual(self.project.snapshot(), before)

    def test_a_member_key_with_control_characters_is_shown_without_them(self):
        self.project.plant("AGENTS.md")
        self.project.plant(
            "scripts/layout.toml",
            '[workspace.members]\n"a\\nb\\u001b[2J" = { path = "../member-api" }\n',
        )
        (self.project.holder / "member-api").mkdir()
        (self.project.holder / "member-api" / "CLAUDE.md").write_text(
            "x\n", encoding="utf-8"
        )
        result = run_script(self.project.target)
        self.assertIn("workspace member a?b?[2J (../member-api)", result.stdout)
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def test_a_malformed_layout_never_stops_the_rename(self):
        for layout in ('workspace = "x"\n', "a = " + "[" * 100_000, "not toml ="):
            with self.subTest(layout=layout[:20]):
                self.project.plant("CLAUDE.md")
                self.project.plant("scripts/layout.toml", layout)
                result = run_script(self.project.target)
                self.assertEqual(result.returncode, 0, result.stderr[-300:])
                (self.project.target / "AGENTS.md").unlink()

    def test_a_member_that_is_the_project_itself_is_left_out(self):
        self.project.plant("CLAUDE.md")
        self.project.plant(
            "scripts/layout.toml", '[workspace.members]\nself = { path = "." }\n'
        )
        self.assertNotIn("workspace member", run_script(self.project.target).stdout)

    def test_the_title_and_the_briefs_that_keep_the_old_name_are_named(self):
        self.project.plant(
            "CLAUDE.md", "\n# CLAUDE.md\n\nRules, and a word on CLAUDE.md.\n"
        )
        self.project.plant("docs/testing-principles.md", "# T\n\nSee `CLAUDE.md`.\n")
        self.project.plant("docs/other.md", "# O\n\nNothing here.\n")
        before = (self.project.target / "docs" / "testing-principles.md").read_bytes()
        result = run_script(self.project.target)
        self.assertIn(
            "the old name is still written in the title of AGENTS.md, "
            "docs/testing-principles.md:3. Edit each mention.",
            result.stdout,
        )
        self.assertEqual(
            (self.project.target / "docs" / "testing-principles.md").read_bytes(),
            before,
        )

    def test_a_fenced_line_is_no_title_and_no_mention(self):
        self.project.plant("CLAUDE.md", "# Rules\n\n```\n# cat CLAUDE.md\n```\n")
        self.project.plant("docs/a.md", "```\nCLAUDE.md\n```\n")
        self.assertNotIn("old name", run_script(self.project.target).stdout)

    def test_more_mentions_than_are_shown_are_counted(self):
        self.project.plant("CLAUDE.md", "# Rules\n")
        self.project.plant("docs/a.md", "CLAUDE.md\n" * 9)
        self.assertIn(
            "docs/a.md:6 and 3 more. Edit each mention.",
            run_script(self.project.target).stdout,
        )

    def test_a_member_path_the_filesystem_cannot_name_is_left_out(self):
        self.project.plant("CLAUDE.md")
        self.project.plant(
            "scripts/layout.toml",
            '[workspace.members]\na = { path = "a\\u0000b" }\n',
        )
        result = run_script(self.project.target)
        self.assertEqual(result.returncode, 0, result.stderr[-300:])
        self.assertNotIn("workspace member", result.stdout)

    def test_a_layout_that_is_a_pipe_or_oversized_never_holds_the_rename(self):
        self.project.plant("CLAUDE.md")
        (self.project.target / "scripts").mkdir()
        os.mkfifo(self.project.target / "scripts" / "layout.toml")
        result = subprocess.run(
            [sys.executable, "-B", str(_SCRIPT), str(self.project.target)],
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-300:])

    def test_a_very_long_member_key_is_cut(self):
        self.project.plant("AGENTS.md")
        self.project.plant(
            "scripts/layout.toml",
            f'[workspace.members]\n{"k" * 5000} = {{ path = "../member-api" }}\n',
        )
        (self.project.holder / "member-api").mkdir()
        (self.project.holder / "member-api" / "CLAUDE.md").write_text(
            "x\n", encoding="utf-8"
        )
        self.assertLess(len(run_script(self.project.target).stdout), 600)

    def test_a_claude_md_above_the_project_is_named_with_the_stub_as_remedy(self):
        self.project.plant("CLAUDE.md")
        (self.project.holder / "CLAUDE.md").write_text("above\n", encoding="utf-8")
        result = run_script(self.project.target)
        self.assertIn("is in a folder above the project", result.stdout)
        self.assertIn("holding the one line @AGENTS.md", result.stdout)

    def test_a_project_with_the_stub_gets_no_note_about_a_file_above(self):
        self.project.plant("AGENTS.md")
        self.project.plant("CLAUDE.md", "@AGENTS.md\n")
        (self.project.holder / "CLAUDE.md").write_text("above\n", encoding="utf-8")
        self.assertNotIn("sits above", run_script(self.project.target).stdout)

    def test_a_project_that_already_migrated_gets_no_old_name_note(self):
        self.project.plant("AGENTS.md", "# CLAUDE.md\n")
        self.project.plant("docs/testing-principles.md", "See `CLAUDE.md`.\n")
        self.assertNotIn("old name", run_script(self.project.target).stdout)

    def test_a_local_rules_file_is_reported_and_left(self):
        self.project.plant("AGENTS.md")
        self.project.plant("CLAUDE.local.md", "mine\n")
        result = run_script(self.project.target)
        self.assertIn("CLAUDE.local.md exists, and Claude Code reads it", result.stdout)
        self.assertTrue((self.project.target / "CLAUDE.local.md").is_file())


# One body per row: whether it imports the rules file, and whether it is a
# stub holding nothing else. Each consumer-shipped copy must agree.
IMPORT_CASES = (
    ("@AGENTS.md\n", True, True),
    ("\n  @AGENTS.md  \n\n", True, True),
    ("﻿@AGENTS.md\n", True, True),
    ("@./AGENTS.md\n", True, True),
    ("@AGENTS.md\n\n## Claude Code\n\nExtras.\n", True, False),
    ("# Rules\n", False, False),
    ("See @AGENTS.md for the rules.\n", False, False),
    ("```\n@AGENTS.md\n```\n", False, False),
    ("", False, False),
    ("x" * 70_000 + "\n@AGENTS.md\n", False, False),
)


class CopiesAgree(unittest.TestCase):
    def setUp(self):
        self.project = an_empty_project(self)

    def test_the_three_shipped_copies_name_the_same_files(self):
        shadowing = (*migrate.LEGACY_RULES_FILES, migrate.LOCAL_RULES_FILE)
        self.assertEqual(migrate.RULES_FILE, registry.RULES_FILE)
        self.assertEqual(migrate.LEGACY_RULES_FILES, registry.LEGACY_RULES_FILES)
        self.assertEqual(doctor.SHADOWING_RULES_FILES, shadowing)
        self.assertEqual(guard.SHADOWING_RULES_FILES, shadowing)
        self.assertEqual(guard.LEGACY_RULES_FILES, registry.LEGACY_RULES_FILES)
        self.assertEqual({doctor.RULES_FILE, guard.RULES_FILE}, {registry.RULES_FILE})
        self.assertEqual(
            {doctor.RULES_FILE_IMPORTS, guard.RULES_FILE_IMPORTS},
            {migrate.RULES_FILE_IMPORTS},
        )
        self.assertEqual(doctor.LEGACY_RULES_FILES, registry.LEGACY_RULES_FILES)

    def test_the_doctor_and_the_guard_name_the_same_reader_and_settings_layers(self):
        self.assertEqual(doctor.RULES_FILE_PLUGINS, guard.RULES_FILE_PLUGINS)
        self.assertEqual(doctor.PROJECT_SETTINGS_FILES, guard.PROJECT_SETTINGS_FILES)

    def test_the_doctor_and_the_migration_find_the_same_members(self):
        self.project.plant("AGENTS.md")
        self.project.plant(
            "scripts/layout.toml",
            "[workspace.members]\n"
            'a = { path = "../member-a" }\n'
            'b = { path = "../member-b" }\n'
            'c = { path = "." }\n',
        )
        for name, rel in (("member-a", "CLAUDE.md"), ("member-b", ".claude/CLAUDE.md")):
            (self.project.holder / name / rel).parent.mkdir(parents=True)
            (self.project.holder / name / rel).write_text("x\n", encoding="utf-8")
        found = migrate.members_to_rename(self.project.target)
        self.assertEqual(found, doctor._members_to_rename(self.project.target))
        self.assertEqual(
            [legacy for _, _, legacy in found], ["CLAUDE.md", ".claude/CLAUDE.md"]
        )

    def test_the_three_shipped_copies_read_an_import_the_same_way(self):
        for body, imports, stub in IMPORT_CASES:
            with self.subTest(body=body[:24]):
                path = self.project.plant("CLAUDE.md", body)
                self.assertEqual(migrate.imports_rules_file(path), imports)
                self.assertEqual(doctor._imports_rules_file(path), imports)
                self.assertEqual(guard.imports_rules_file(path), imports)
                self.assertEqual(migrate.is_import_stub(path), stub)
                self.assertEqual(doctor._is_import_stub(path), stub)

    def test_the_doctor_fails_exactly_where_the_guard_speaks_or_copilot_double_reads(
        self,
    ):
        home = self.project.holder / "home"
        home.mkdir()
        self.project.plant("AGENTS.md")
        for name in guard.SHADOWING_RULES_FILES:
            for body, imports, _ in IMPORT_CASES:
                with self.subTest(name=name, body=body[:24]):
                    path = self.project.plant(name, body)
                    rows = doctor.check_rules_file_shadow(
                        self.project.target, home=home, ceiling=self.project.holder
                    )
                    failed = any(row.status == doctor.FAIL for row in rows)
                    spoke = bool(
                        guard.shadowing_files(
                            self.project.target, home, self.project.holder
                        )
                    )
                    self.assertEqual(failed, spoke)
                    root = name == guard.ROOT_LEGACY_RULES_FILE
                    self.assertEqual(spoke, not (root and imports))
                    path.unlink()

    def test_every_remedy_that_names_the_upgrade_is_one_the_upgrade_settles(self):
        # Every layout of the rules file and the three names Claude Code
        # reads in its place: absent, authored, import-only, import plus
        # content, or a link onto another of the four.
        home = self.project.holder / "home"
        home.mkdir()
        names = ("AGENTS.md", "CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
        bodies = {
            "file": AUTHORED,
            "stub": THE_IMPORT,
            "import+": THE_IMPORT + AUTHORED,
        }
        shapes = ("absent", *bodies, *(f"link:{n}" for n in names))

        def rows_of(project):
            return doctor.check_rules_file_shadow(
                project, home=home, ceiling=self.project.holder
            )

        def promised(rows):
            return [row.detail for row in rows if "the harness upgrade" in row.detail]

        for layout in itertools.product(shapes, repeat=len(names)):
            project = self.project.holder / "layout"
            shutil.rmtree(project, ignore_errors=True)
            (project / ".claude").mkdir(parents=True)
            for name, shape in zip(names, layout, strict=True):
                if shape in bodies:
                    (project / name).write_text(bodies[shape], encoding="utf-8")
                elif shape.startswith("link:") and shape != f"link:{name}":
                    (project / name).symlink_to(project / shape[5:])
            before = promised(rows_of(project))
            with self.subTest(layout=layout):
                # The upgrade never touches the local file, so no row about
                # it may send the user to the upgrade.
                self.assertFalse(
                    [d for d in before if d.startswith("CLAUDE.local.md")], before
                )
                if not before:
                    continue
                # A named upgrade acts or refuses aloud, never neither.
                try:
                    migration = migrate.plan(project)
                except migrate.MigrationError:
                    continue
                self.assertTrue(migration.rename or migration.drops, before)
                # And once it has acted, no row still asks for it.
                migrate.migrate(project, migration)
                self.assertEqual(promised(rows_of(project)), [])
                for note in migration.notes:
                    self.assertNotIn("broken symlink", note)

    def test_a_note_about_the_local_file_holds_after_the_rename(self):
        self.project.plant("CLAUDE.md")
        (self.project.target / "CLAUDE.local.md").symlink_to("AGENTS.md")
        result = run_script(self.project.target)
        self.assertIn("CLAUDE.local.md is a symlink", result.stdout)
        self.assertNotIn("broken", result.stdout)


if __name__ == "__main__":
    unittest.main()
