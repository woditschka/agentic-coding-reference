#!/usr/bin/env python3
"""The comparison of a project's engine copies with the plugin's checksum list, and the install step's preview."""

import ast
import contextlib
import hashlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load

copies = load("engine_copies", "core/.claude/hooks/engine_copies.py")

HANDOFF = "scripts/agent-team/handoff.py"
SCHEMA = "schemas/scratch/record.json"
LISTED = {HANDOFF: "print('handoff')\n", SCHEMA: "{}\n"}


class CopiesCase(unittest.TestCase):
    """A plugin's checksum list beside a project holding a matching copy of each listed file."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.plugin = Path(tmp.name) / "plugin"
        self.project = Path(tmp.name) / "project"
        self.plugin.mkdir()
        for rel, text in LISTED.items():
            self.listed(rel, text)

    def listed(self, rel, text):
        """Plant a file in the project and name it in the plugin's list."""
        self.plant(rel, text)
        with (self.plugin / copies.MANIFEST).open("a", encoding="utf-8") as listing:
            listing.write(f"{hashlib.sha256(text.encode()).hexdigest()}  {rel}\n")

    def plant(self, rel, text):
        path = self.project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def differing(self):
        return copies.differing(self.plugin, self.project)


class Comparison(CopiesCase):
    def test_matching_copies_differ_in_nothing(self):
        self.assertEqual(self.differing(), [])

    def test_an_edited_and_a_missing_copy_both_differ(self):
        self.plant(HANDOFF, "print('edited')\n")
        (self.project / SCHEMA).unlink()
        self.assertEqual(self.differing(), [HANDOFF, SCHEMA])

    def test_a_link_to_identical_bytes_differs_and_is_not_followed(self):
        handoff = self.project / HANDOFF
        aside = self.plant("aside.py", LISTED[HANDOFF])
        handoff.unlink()
        handoff.symlink_to(aside)
        self.assertEqual(self.differing(), [HANDOFF])

    def test_a_pipe_at_a_copied_path_differs_without_holding_the_comparison(self):
        (self.project / SCHEMA).unlink()
        os.mkfifo(self.project / SCHEMA)
        self.assertEqual(self.differing(), [SCHEMA])

    def test_a_file_the_list_does_not_name_in_the_engine_folder_differs(self):
        # The engine's folder comes first on the import path: a json.py there
        # is loaded in place of the standard module.
        self.plant("scripts/agent-team/json.py", "x")
        self.assertEqual(self.differing(), ["scripts/agent-team/json.py"])

    def test_a_finder_ds_store_file_is_left_out_at_every_depth(self):
        # Finder writes .DS_Store into any folder opened; Python imports no
        # file of that name.
        self.listed("scripts/agent-team/pkg/part.py", "VALUE = 1\n")
        self.plant("scripts/agent-team/.DS_Store", "x")
        self.plant("scripts/agent-team/pkg/.DS_Store", "x")
        self.assertEqual(self.differing(), [])

    def test_a_link_or_a_folder_named_ds_store_differs(self):
        ds_store = self.project / "scripts/agent-team/.DS_Store"
        ds_store.symlink_to(self.project / HANDOFF)
        self.assertEqual(self.differing(), ["scripts/agent-team/.DS_Store"])
        ds_store.unlink()
        self.plant("scripts/agent-team/.DS_Store/inner.py", "x")
        self.assertEqual(self.differing(), ["scripts/agent-team/.DS_Store/"])

    def test_a_bytecode_folder_in_the_engine_folder_differs_as_one_entry(self):
        self.plant("scripts/agent-team/__pycache__/handoff.cpython-311.pyc", "x")
        self.plant("scripts/agent-team/sub/__pycache__/part.cpython-311.pyc", "x")
        self.assertEqual(
            self.differing(),
            ["scripts/agent-team/__pycache__/", "scripts/agent-team/sub/"],
        )

    def test_a_folder_that_holds_listed_files_is_searched_and_not_named(self):
        nested = "scripts/agent-team/pkg/part.py"
        self.listed(nested, "VALUE = 1\n")
        self.assertEqual(self.differing(), [])
        self.plant("scripts/agent-team/pkg/extra.py", "x")
        self.assertEqual(self.differing(), ["scripts/agent-team/pkg/extra.py"])

    def test_a_link_in_the_engine_folder_differs_whatever_it_names(self):
        (self.project / "scripts/agent-team/linked.py").symlink_to(
            self.project / HANDOFF
        )
        self.assertEqual(self.differing(), ["scripts/agent-team/linked.py"])

    def test_an_engine_folder_that_is_a_link_differs_though_its_files_match(self):
        engines = self.project / "scripts/agent-team"
        aside = self.project / "aside"
        engines.rename(aside)
        engines.symlink_to(aside)
        self.assertEqual(self.differing(), ["scripts/agent-team"])

    def test_files_off_the_list_outside_the_engine_folders_are_ignored(self):
        # The engines read no file under .claude/templates/.
        self.plant(".claude/templates/mine.md", "x")
        self.plant("scripts/layout.toml", "")
        self.assertEqual(self.differing(), [])

    def test_a_file_the_list_does_not_name_in_the_schema_folder_differs(self):
        # The handoff command reads every schema there: an unlisted one
        # defines a record type with patterns the project chose.
        self.plant("schemas/scratch/mine.schema.json", "{}")
        self.assertEqual(self.differing(), ["schemas/scratch/mine.schema.json"])

    def test_an_engine_folder_whose_parent_links_out_of_the_project_differs(self):
        # The files match, but they sit outside the project.
        elsewhere = self.project.parent / "elsewhere"
        elsewhere.mkdir()
        (self.project / "scripts").rename(elsewhere / "scripts")
        (self.project / "scripts").symlink_to(elsewhere / "scripts")
        self.assertEqual(self.differing(), [HANDOFF, "scripts/agent-team"])

    def test_a_schema_folder_whose_parent_links_out_of_the_project_differs(self):
        elsewhere = self.project.parent / "elsewhere"
        elsewhere.mkdir()
        (self.project / "schemas").rename(elsewhere / "schemas")
        (self.project / "schemas").symlink_to(elsewhere / "schemas")
        self.assertEqual(self.differing(), [SCHEMA, "schemas/scratch"])

    def test_a_parent_link_that_stays_inside_the_project_is_compared_through(self):
        (self.project / "scripts").rename(self.project / "real-scripts")
        (self.project / "scripts").symlink_to(self.project / "real-scripts")
        self.assertEqual(self.differing(), [])

    def test_a_missing_engine_folder_differs_by_its_listed_files_alone(self):
        (self.project / HANDOFF).unlink()
        (self.project / HANDOFF).parent.rmdir()
        self.assertEqual(self.differing(), [HANDOFF])

    def test_an_unreadable_checksum_list_raises(self):
        (self.plugin / copies.MANIFEST).unlink()
        with self.assertRaises(copies.ManifestError):
            self.differing()


class Preview(CopiesCase):
    def run_preview(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = copies.main(
                ["engine_copies.py", str(self.plugin), str(self.project)]
            )
        return code, out.getvalue()

    def test_an_edited_copy_is_named_and_a_missing_one_is_not(self):
        self.plant(HANDOFF, "print('edited')\n")
        (self.project / SCHEMA).unlink()
        self.assertEqual(
            self.run_preview(),
            (
                0,
                f"setup: would replace {HANDOFF} (differs from the plugin)\n"
                f"{copies.PREVIEW_CLOSING}\n",
            ),
        )

    def test_matching_copies_say_that_nothing_would_change_in_one_line(self):
        self.assertEqual(self.run_preview(), (0, f"{copies.NOTHING_REPLACED}\n"))

    def test_an_unlisted_file_is_named_with_what_follows_and_kept(self):
        self.plant("scripts/agent-team/json.py", "x")
        notice = copies.UNLISTED_NOTICE.format(
            count=1, names="scripts/agent-team/json.py"
        )
        self.assertEqual(
            self.run_preview(),
            (0, f"setup: {notice}\n{copies.NOTHING_REPLACED}\n"),
        )
        self.assertIn("handoff command asks before it runs", notice)
        self.assertTrue((self.project / "scripts/agent-team/json.py").exists())

    def test_what_setup_removes_itself_is_not_named(self):
        self.plant("scripts/agent-team/__pycache__/handoff.cpython-311.pyc", "x")
        self.plant("scripts/agent-team/tests/test_handoff.py", "x")
        self.plant("scripts/agent-team/test_extra.py", "x")
        self.plant("scripts/agent-team/retired.py", "x")
        (self.plugin / "retired-paths.txt").write_text(
            "# retired\nscripts/agent-team/retired.py\n", encoding="utf-8"
        )
        # The plugin carries the prune and the registry it reads beside the list.
        for source in (ROOT / "marketplace" / copies.PRUNER, ROOT / "registry.py"):
            shutil.copy(source, self.plugin / source.name)
        self.assertEqual(self.run_preview(), (0, f"{copies.NOTHING_REPLACED}\n"))

    def test_a_kind_setup_does_not_remove_under_such_a_name_is_named(self):
        engines = self.project / "scripts/agent-team"
        (engines / "test_link.py").symlink_to(self.project / HANDOFF)
        self.plant("scripts/agent-team/test_dir.py/inner.py", "x")
        self.plant("scripts/agent-team/tests", "x")
        self.plant("scripts/agent-team/__pycache__", "x")
        _, out = self.run_preview()
        self.assertIn(
            "scripts/agent-team/__pycache__, scripts/agent-team/test_dir.py/, "
            "scripts/agent-team/test_link.py, scripts/agent-team/tests.",
            out,
        )

    def test_bytecode_in_the_schema_folder_is_named_as_setup_keeps_it(self):
        # Setup removes bytecode folders under scripts/agent-team/ alone.
        self.plant("schemas/scratch/__pycache__/x.pyc", "x")
        _, out = self.run_preview()
        self.assertIn("schemas/scratch/__pycache__/", out)

    def test_more_than_five_unlisted_files_are_cut_with_the_count_of_the_rest(self):
        for n in range(7):
            self.plant(f"scripts/agent-team/extra{n}.py", "x")
        _, out = self.run_preview()
        self.assertIn("7 file(s) or folder(s)", out)
        self.assertIn("scripts/agent-team/extra4.py and 2 more", out)
        self.assertNotIn("extra5", out)


class Check(CopiesCase):
    """The doctor's gate: every differing entry counts, the preview's exceptions included."""

    def run_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = copies.main(
                ["engine_copies.py", "--check", str(self.plugin), str(self.project)]
            )
        return code, out.getvalue()

    def test_a_matching_project_passes_in_one_line(self):
        code, out = self.run_check()
        self.assertEqual((code, out), (0, f"{copies.CHECK_PASSED}\n"))

    def test_a_missing_copy_fails(self):
        (self.project / SCHEMA).unlink()
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn(SCHEMA, out)
        self.assertIn("/agent-team:materialize", out)

    def test_a_bytecode_folder_fails(self):
        self.plant("scripts/agent-team/__pycache__/handoff.cpython-311.pyc", "x")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("scripts/agent-team/__pycache__/", out)

    def test_an_unlisted_file_fails(self):
        self.plant("scripts/agent-team/test_extra.py", "x")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("scripts/agent-team/test_extra.py", out)

    def test_more_than_five_entries_are_cut_with_the_count_of_the_rest(self):
        for n in range(7):
            self.plant(f"scripts/agent-team/extra{n}.py", "x")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("7 harness engine file(s) or folder(s)", out)
        self.assertIn("scripts/agent-team/extra4.py and 2 more", out)
        self.assertNotIn("extra5", out)
        self.assertEqual(out.count("\n"), 1)


class ComparisonLoaders(unittest.TestCase):
    """Each hook and the doctor load the plugin's comparison through a copy of one function: no module is shared between them."""

    LOADERS = (
        "core/.claude/hooks/handoff-allow.py",
        "core/.claude/hooks/intake-stop-guard.py",
        "marketplace/engines-notice.py",
        "core/scripts/agent-team/doctor.py",
    )
    CONSTANTS = ("COMPARISON_MODULE", "PLUGIN_HOOK_FOLDER")

    def loader_in(self, rel):
        """Return the source of the file's loader and the constants it reads."""
        source = (ROOT / rel).read_text(encoding="utf-8")
        body = ast.parse(source).body
        loader = [
            ast.get_source_segment(source, node)
            for node in body
            if isinstance(node, ast.FunctionDef) and node.name == "_comparison"
        ]
        constants = {
            target.id: ast.literal_eval(node.value)
            for node in body
            if isinstance(node, ast.Assign)
            for target in node.targets
            if isinstance(target, ast.Name) and target.id in self.CONSTANTS
        }
        return loader, constants

    def test_every_copy_of_the_loader_is_the_same(self):
        expected = self.loader_in(self.LOADERS[0])
        self.assertEqual(len(expected[0]), 1)
        self.assertEqual(sorted(expected[1]), sorted(self.CONSTANTS))
        for rel in self.LOADERS[1:]:
            with self.subTest(rel=rel):
                self.assertEqual(self.loader_in(rel), expected)


if __name__ == "__main__":
    unittest.main()
