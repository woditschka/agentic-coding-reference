#!/usr/bin/env python3
"""Tests for the battery checks over code: names, inheritance, process limits, imports, annotations, and shell scripts."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from _loader import ROOT, load

sys.path.insert(0, str(ROOT))
from _battery_support import SOME_MYPY_PATH, run_check
from verify_harness import battery, suite_runner, text
from verify_harness.checks import lint, suites, sync

# A name that is generic in the type stubs alone: subscripting it raises.
STUB_ONLY_GENERIC = "argparse._SubParsersAction[argparse.ArgumentParser]"


class BinaryDetection(unittest.TestCase):
    def test_nul_byte_marks_binary(self):
        with tempfile.TemporaryDirectory() as td:
            binary = Path(td) / "img.png"
            binary.write_bytes(b"\x89PNG\0\0")
            doc = Path(td) / "doc.md"
            doc.write_text("plain text\n", encoding="utf-8")
            self.assertTrue(text.is_binary(binary))
            self.assertFalse(text.is_binary(doc))


class ScansStayOutOfSkippedTrees(unittest.TestCase):
    """A scan never enters a folder it skips, so the eval run copies cost no time."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for relpath in ("kept/a.md", "kept/deep/b.py", ".runs/copy/c.md", "top.py"):
            file = self.base / relpath
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("")

    def _names(self, paths):
        return sorted(path.relative_to(self.base).as_posix() for path in paths)

    def test_walk_yields_every_file_outside_a_pruned_folder(self):
        found = text.walk_files(self.base, lambda folder: folder.name == ".runs")
        self.assertEqual(self._names(found), ["kept/a.md", "kept/deep/b.py", "top.py"])

    def test_walk_never_lists_a_pruned_folder(self):
        entered = []
        real_walk = os.walk

        def recording_walk(base):
            for folder, dirnames, filenames in real_walk(base):
                entered.append(Path(folder).name)
                yield folder, dirnames, filenames

        with mock.patch.object(text.os, "walk", recording_walk):
            list(text.walk_files(self.base, lambda folder: folder.name == ".runs"))
        self.assertNotIn("copy", entered)

    def test_bandit_reads_the_python_files_and_every_folder_but_the_run_copies(self):
        (self.base / "notes.md").write_text("")
        targets = lint.bandit_eval_targets(self.base)
        self.assertEqual(self._names(Path(t) for t in targets), ["kept", "top.py"])

    def test_the_placeholder_gate_skips_git_the_repo_copies_and_bytecode(self):
        root = text.ROOT
        skipped = [
            root / ".git",
            root / "evals" / ".runs",
            root / ".claude" / "worktrees",
            root / "x" / "__pycache__",
        ]
        kept = [root / "evals", root / "samples" / ".git", root / "evals" / "results"]
        self.assertTrue(all(sync._outside_placeholder_scan(f) for f in skipped))
        self.assertFalse(any(sync._outside_placeholder_scan(f) for f in kept))


class ShellScriptsWaitForTheirChildren(unittest.TestCase):
    """A shell script starts no child that bash 3.2 never waits for."""

    def test_a_loop_or_an_argument_read_from_a_process_substitution_is_named(self):
        script = (
            "#!/bin/bash\n"
            "while read -r f; do :; done < <(find .)\n"
            "comm -12 <(sort a) <(sort b)\n"
            "tee >(wc -l)\n"
            "while read -r x; do n=${#x}; done < <(find .)\n"
            '[ "$#" -gt 0 ] && diff <(sort a) <(sort b)\n'
        )
        self.assertEqual(lint.process_substitutions(script), [2, 3, 4, 5, 6])

    def test_a_command_substitution_a_file_read_and_a_comment_are_not(self):
        script = (
            'while read -r f; do :; done <<< "$(find .)"\n'
            'text="$(<file)"\n'
            "# a note on < <(find .)\n"
            "[ 1 -lt 2 ] && (echo yes)\n"
        )
        self.assertEqual(lint.process_substitutions(script), [])


class NamingRules(unittest.TestCase):
    """The naming rules of the testing brief that a scan can judge."""

    def problems_of(self, name, method="test_an_empty_ledger_is_refused"):
        source = f"class {name}(TestCase):\n    def {method}(self): ...\n"
        return lint.test_name_problems({"test_x.py": source})

    def test_a_noun_phrase_with_an_outcome_method_passes(self):
        for name in ("WriteGate", "AnswerFormat", "Testbed"):
            with self.subTest(name=name):
                self.assertEqual(self.problems_of(name), [])

    def test_an_acronym_that_opens_with_an_a_is_no_article(self):
        self.assertEqual(self.problems_of("ADRIndex"), [])

    def test_a_test_affix_at_either_end_is_named(self):
        for name in ("TestLedger", "LedgerTest", "LedgerTests"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.problems_of(name),
                    [f"test_x.py:1: class {name} carries a Test affix"],
                )

    def test_a_leading_article_is_named(self):
        for name in ("ALedger", "AnOldLedger", "TheLedger"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.problems_of(name),
                    [f"test_x.py:1: class {name} starts with an article"],
                )

    def test_a_case_class_that_carries_tests_is_named(self):
        self.assertEqual(
            self.problems_of("LedgerCase"),
            ["test_x.py:1: class LedgerCase is named a base and carries tests"],
        )

    def test_a_method_of_two_words_is_named_as_a_topic(self):
        self.assertEqual(
            self.problems_of("Ledger", method="test_empty_input"),
            ["test_x.py:2: Ledger.test_empty_input names a topic, not an outcome"],
        )


class SharedByInheritance(unittest.TestCase):
    """What a test class may inherit: unittest's own classes, and nothing of the project."""

    A_TEST = "    def test_a_line_is_read(self): ...\n"

    @staticmethod
    def refused(place, name, base):
        return (
            f"{place}: test class {name} inherits {base}; what tests share is "
            "a function or an object the test holds"
        )

    def test_the_frameworks_own_classes_pass(self):
        for base in ("TestCase", "unittest.TestCase", "IsolatedAsyncioTestCase"):
            with self.subTest(base=base):
                source = f"class Reading({base}):\n{self.A_TEST}"

                self.assertEqual(lint.test_name_problems({"test_x.py": source}), [])

    def test_a_project_base_is_refused_where_it_is_inherited(self):
        source = (
            "class LedgerCase(TestCase): ...\n"
            f"class Reading(LedgerCase):\n{self.A_TEST}"
        )

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:2", "Reading", "LedgerCase")],
        )

    def test_a_base_the_scan_cannot_find_is_refused_too(self):
        # A class re-exported through a package is found under no module.
        source = f"class Reading(shared.LedgerCase):\n{self.A_TEST}"

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:1", "Reading", "shared.LedgerCase")],
        )

    def test_an_inherited_test_is_refused_however_its_class_is_imported(self):
        # The class defines no test itself, so only its found base tells.
        for imported, base in (
            ("import tests.support", "tests.support.Reads"),
            ("import tests.support as s", "s.Reads"),
            ("from tests import support", "support.Reads"),
            ("from tests import Reads", "Reads"),
        ):
            with self.subTest(imported=imported):
                modules = {
                    "tests/support.py": f"class Reads(TestCase):\n{self.A_TEST}",
                    "tests/test_x.py": f"{imported}\nclass FileReading({base}): ...\n",
                }

                self.assertEqual(
                    lint.test_name_problems(modules),
                    [self.refused("tests/test_x.py:2", "FileReading", base)],
                )

    def test_a_project_class_under_the_frameworks_name_is_refused(self):
        modules = {
            "tests/support.py": "class LedgerCase(unittest.TestCase): ...\n",
            "tests/test_x.py": "from tests.support import LedgerCase as TestCase\n"
            f"class Reading(TestCase):\n{self.A_TEST}",
        }

        self.assertEqual(
            lint.test_name_problems(modules),
            [self.refused("tests/test_x.py:2", "Reading", "TestCase")],
        )

    def test_a_mixin_beside_the_framework_class_is_refused(self):
        source = f"class Reads:\n{self.A_TEST}class FileReading(Reads, TestCase): ...\n"

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:3", "FileReading", "Reads")],
        )

    def test_a_class_without_tests_that_extends_a_test_case_is_refused(self):
        modules = {
            "tests/support.py": "class LedgerCase(TestCase): ...\n",
            "tests/test_x.py": "from tests.support import LedgerCase\n"
            "class RouteCase(LedgerCase): ...\n",
        }

        self.assertEqual(
            lint.test_name_problems(modules),
            [self.refused("tests/test_x.py:2", "RouteCase", "LedgerCase")],
        )

    def test_a_fake_that_another_fake_inherits_is_no_test_class(self):
        source = "class FakeClock: ...\nclass StoppedClock(FakeClock): ...\n"

        self.assertEqual(lint.test_name_problems({"test_x.py": source}), [])

    def test_a_case_that_carries_tests_is_named(self):
        source = (
            "class ReadingCase(TestCase):\n    def test_a_line_is_read(self): ...\n"
        )

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            ["test_x.py:1: class ReadingCase is named a base and carries tests"],
        )


class PyramidLimit(unittest.TestCase):
    """The most tests of a suite that may start a process."""

    LIMIT = 5

    def problem(self, starting, limits=None):
        outcome = suite_runner.Outcome(ran=9, listed=9, failures=(), starting=starting)
        limits = {"a suite": self.LIMIT} if limits is None else limits
        return suites.pyramid_problem("a suite", outcome, limits)

    def test_a_suite_at_its_limit_holds_it(self):
        self.assertIsNone(self.problem(self.LIMIT))

    def test_one_more_test_that_starts_a_process_breaks_it(self):
        self.assertIn(f"the limit is {self.LIMIT}", self.problem(self.LIMIT + 1))

    def test_a_suite_without_a_limit_is_refused(self):
        self.assertIn("has no limit", self.problem(0, limits={}))

    def test_a_run_without_a_count_is_refused(self):
        self.assertIn("printed no count", self.problem(None))


class NamingCheck(unittest.TestCase):
    def test_a_named_problem_fails_the_step(self):
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        suite = root / "evals" / "tests" / "test_x.py"
        suite.parent.mkdir(parents=True)
        suite.write_text(
            "class TestX:\n    def test_an_x_is_kept(self): ...\n", encoding="utf-8"
        )
        with (
            mock.patch.object(lint, "ROOT", root),
            mock.patch.object(text, "ROOT", root),
        ):
            failed, printed = run_check(lint.check_test_names)

        self.assertTrue(failed)
        self.assertIn(
            "evals/tests/test_x.py:1: class TestX carries a Test affix",
            printed,
        )


class ShippedScriptScan(unittest.TestCase):
    """The stdlib-only scan reads its loose scripts from the packager and the branch list."""

    A_PACKAGER = (
        'BUNDLED_PRODUCER_MODULES = ("init.py", "registry.py")\n'
        'copy(HERE / "marketplace/prune-retired.py", plugin_dir / "prune-retired.py")\n'
        'copy(HERE / "rules-file/refresh.py", rules_file / "refresh.py")\n'
        'copy(HERE / "retired-paths.txt", plugin_dir / "retired-paths.txt")\n'
        'copy(elsewhere / "not-bundled.py", plugin_dir)\n'
        'HOOKS = (PluginHook(HERE / "marketplace/notice.py", "SessionStart"),)\n'
    )
    A_BRANCH_LIST = (
        "# The installer.\n"
        "LICENSE LICENSE\n"
        "harness/init.py harness/init.py\n"
        "harness/agent-team-branch/channels.txt harness/CHANNELS\n"
        "harness/core harness/core\n"
    )

    def test_the_packager_names_every_script_a_plugin_bundles(self):
        self.assertEqual(
            lint.bundled_script_names(self.A_PACKAGER),
            [
                "init.py",
                "marketplace/notice.py",
                "marketplace/prune-retired.py",
                "registry.py",
                "rules-file/refresh.py",
            ],
        )

    def test_each_bundled_script_is_held_under_the_folder_it_ships_to(self):
        self.assertEqual(
            lint.bundled_folders(self.A_PACKAGER),
            {
                "plugin_dir": [
                    "init.py",
                    "marketplace/prune-retired.py",
                    "registry.py",
                ],
                "rules_file": ["rules-file/refresh.py"],
                lint.PLUGIN_HOOKS_FOLDER: ["marketplace/notice.py"],
            },
        )

    def test_a_bundle_list_that_is_absent_or_in_another_form_is_refused(self):
        for source in (
            'copy(HERE / "tool.py", plugin_dir / "tool.py")\n',
            "BUNDLED_PRODUCER_MODULES = ()\n",
            'BUNDLED_PRODUCER_MODULES = ["init.py"]\n',
            'BUNDLED_PRODUCER_MODULES = ("init.py", A_NAME)\n',
            'BUNDLED_PRODUCER_MODULES = tuple(sorted(["init.py"]))\n',
        ):
            with self.subTest(source=source), self.assertRaises(lint.ScanSetError):
                lint.bundled_folders(source)

    def test_a_script_the_packager_names_outside_a_copy_is_refused(self):
        source = self.A_PACKAGER + 'LOOSE = HERE / "marketplace/loose.py"\n'
        with self.assertRaisesRegex(lint.ScanSetError, "marketplace/loose.py"):
            lint.bundled_folders(source)

    def test_a_branch_line_without_two_paths_is_refused(self):
        for line in ("harness/init.py", "harness/init.py harness/init.py extra"):
            with (
                self.subTest(line=line),
                self.assertRaisesRegex(lint.ScanSetError, "harness/init.py"),
            ):
                lint.branch_entries(f"LICENSE LICENSE\n{line}\n")

    def a_branch_tree(self, files):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for name, content in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(content, encoding="utf-8")
        return root

    def test_a_path_the_branch_list_names_that_is_absent_is_refused(self):
        root = self.a_branch_tree({"harness/tool.py": ""})
        listed = "harness/tool.py harness/tool.py\nharness/gone harness/gone\n"
        with self.assertRaisesRegex(lint.ScanSetError, "harness/gone"):
            lint.branch_scripts(root, listed)

    def test_the_check_fails_on_a_branch_list_that_names_an_absent_path(self):
        root = self.a_branch_tree({"paths.txt": "harness/gone harness/gone\n"})
        with mock.patch.object(lint, "BRANCH_PATHS", root / "paths.txt"):
            failed, printed = run_check(lint.check_stdlib_only, quick=True)
        self.assertTrue(failed)
        self.assertIn("harness/gone", printed)

    def test_the_branch_list_names_the_scripts_and_the_folders_it_carries(self):
        self.assertEqual(
            lint.branch_sources(self.A_BRANCH_LIST),
            [
                "LICENSE",
                "harness/init.py",
                "harness/agent-team-branch/channels.txt",
                "harness/core",
            ],
        )

    def test_the_real_scan_covers_the_installer_and_the_plugin_scripts(self):
        scanned = {path for path, _ in lint.shipped_scripts()}
        for name in (
            "init.py",
            "materialize.py",
            "own_changes.py",
            "refresh-gitignore.py",
            "marketplace/prune-retired.py",
            "marketplace/engines-notice.py",
        ):
            self.assertIn(ROOT / name, scanned, name)

    def test_an_import_of_a_module_that_does_not_ship_beside_the_script_is_a_hit(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "tool.py"
            script.write_text("import json\nimport yaml\nimport registry\n")
            hits = lint.script_import_hits([(script, {"registry"})])
            beside = lint.script_import_hits([(script, {"registry", "yaml"})])
        self.assertEqual(len(hits), 1)
        self.assertIn("imports 'yaml'", hits[0])
        self.assertEqual(beside, [])

    def test_a_module_of_the_same_folder_that_the_branch_leaves_out_is_a_hit(self):
        # The folder holds the module on main; the branch does not carry it.
        root = self.a_branch_tree(
            {
                "harness/tool.py": "import carried\nimport left_out\n",
                "harness/carried.py": "",
                "harness/left_out.py": "",
            }
        )
        listed = (
            "harness/tool.py harness/tool.py\nharness/carried.py harness/carried.py\n"
        )
        hits = lint.script_import_hits(lint.branch_scripts(root, listed))
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("tool.py:2: imports 'left_out'", hits[0])

    def test_a_module_the_branch_carries_in_another_folder_is_a_hit(self):
        root = self.a_branch_tree(
            {"harness/tool.py": "import other\n", "harness/sub/other.py": ""}
        )
        listed = "harness/tool.py harness/tool.py\nharness/sub/other.py lib/other.py\n"
        hits = lint.script_import_hits(lint.branch_scripts(root, listed))
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("imports 'other'", hits[0])

    def test_a_plugin_script_does_not_see_a_module_of_another_plugin_folder(self):
        places = dict(lint.shipped_scripts())
        self.assertNotIn("registry", places[ROOT / "rules-file/refresh-chapters.py"])
        self.assertIn("registry", places[ROOT / "init.py"])


class MypyScope(unittest.TestCase):
    """The mypy step reads its scope from the root pyproject and always checks the entries."""

    def test_scope_is_a_list_from_pyproject(self):
        self.assertIsInstance(lint._mypy_scope(), list)

    def test_an_empty_scope_still_checks_every_entry_module(self):
        import types
        import unittest.mock as mock

        b = battery.Battery(quick=False, strict=True)
        sink = io.StringIO()
        clean = types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with (
            mock.patch.object(lint.shutil, "which", return_value=SOME_MYPY_PATH),
            mock.patch.object(lint, "_mypy_scope", return_value=[]),
            mock.patch.object(lint.subprocess, "run", return_value=clean) as run,
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            lint.check_mypy(b)
        self.assertFalse(b.failed)
        # The first call is the presence probe; every entry module follows it.
        self.assertEqual(run.call_count, 1 + len(lint.ENTRY_MODULES))
        self.assertEqual(
            [c.args[0] for c in run.call_args_list],
            [["mypy", "--version"], *(["mypy", entry] for entry in lint.ENTRY_MODULES)],
        )


class ImportBoundaries(unittest.TestCase):
    """The import-boundary check passes engines that import as declared and names a forbidden edge by file and line."""

    def _run(self, here):
        import unittest.mock as mock

        # The check resolves each file before relative_to(ROOT), so an
        # unresolved macOS tempdir would fall outside the patched root.
        here = Path(here).resolve()
        with (
            mock.patch.object(lint, "HERE", here),
            mock.patch.object(text, "ROOT", here),
        ):
            return run_check(lint.check_import_boundaries, strict=True)

    def _copy_trees(self, root):
        # The gate fails on a table entry with no file, so both trees are copied.
        import shutil

        ignore = shutil.ignore_patterns("__pycache__")
        scripts = Path(root) / "core/scripts/agent-team"
        shutil.copytree(lint.HERE / "core/scripts/agent-team", scripts, ignore=ignore)
        shutil.copytree(
            lint.HERE / "verify_harness", Path(root) / "verify_harness", ignore=ignore
        )
        return scripts

    def test_engines_that_import_as_declared_pass(self):
        with tempfile.TemporaryDirectory() as td:
            self._copy_trees(td)
            failed, err = self._run(td)
            self.assertFalse(failed, err)

    def test_a_forbidden_edge_fails_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as td:
            scripts = self._copy_trees(td)
            routing = scripts / "handoff/routing.py"
            routing.write_text(
                "from .view import render_view\n" + routing.read_text(),
                encoding="utf-8",
            )
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("handoff/routing.py:1", err)
            self.assertIn("handoff.view", err)

    def test_an_undeclared_import_of_an_entry_script_fails(self):
        with tempfile.TemporaryDirectory() as td:
            scripts = self._copy_trees(td)
            ledger = scripts / "handoff/ledger.py"
            ledger.write_text(
                "import unpublished_range\n" + ledger.read_text(), encoding="utf-8"
            )
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("handoff/ledger.py:1", err)
            self.assertIn("unpublished_range", err)

    def test_bare_import_in_entry_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            scripts = self._copy_trees(td)
            entry = scripts / "handoff.py"
            entry.write_text("import handoff\n" + entry.read_text(), encoding="utf-8")
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("submodule-form", err)
            self.assertIn("resolves to the entry itself", err)

    def test_a_module_missing_from_the_table_fails(self):
        with tempfile.TemporaryDirectory() as td:
            self._copy_trees(td)
            scripts = Path(td) / "core/scripts/agent-team"
            (scripts / "newthing.py").write_text("x = 1\n", encoding="utf-8")
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("newthing.py", err)

    def test_a_leaf_importing_the_aggregator_fails_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as td:
            self._copy_trees(td)
            leaf = Path(td) / "verify_harness/text.py"
            leaf.write_text(
                "from verify_harness.battery import Battery\n" + leaf.read_text(),
                encoding="utf-8",
            )
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("verify_harness/text.py:1", err)
            self.assertIn("verify_harness.battery", err)


class AnnotationProbe(unittest.TestCase):
    """The probe imports a scripts tree and evaluates every annotation on this interpreter."""

    PROBE = ROOT / "verify_harness" / "probe_annotations.py"

    GUARDED_IMPORT = (
        "try:\n"
        "    from engine import Config\n"
        "except ImportError:\n"
        "    pass\n\n"
        "if TYPE_CHECKING:\n"
        "    from engine import Config\n\n\n"
    )

    def probe(self, source, *, by_path=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scripts = Path(tmp.name)
        (scripts / "entry.py").write_text(source, encoding="utf-8")
        (scripts / "engine").mkdir()
        (scripts / "engine" / "__init__.py").write_text(
            "class Config:\n    pass\n", encoding="utf-8"
        )
        entry = str(scripts / "entry.py")
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(self.PROBE),
                str(scripts),
                entry,
                *(["--by-path", entry] if by_path else []),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_stub_only_generic_in_a_signature_fails_the_probe(self):
        done = self.probe(
            "import argparse\n\n\n"
            "def build(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:\n"
            "    return None\n"
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("entry.py: TypeError", done.stdout)

    def test_a_stub_only_generic_fails_wherever_the_module_declares_it(self):
        probe = load("probe_annotations", "verify_harness/probe_annotations.py")
        # Python below 3.14 evaluates a module-level annotation at import, so
        # that case reaches the probe's own evaluation from 3.14 on alone.
        places = {
            "module level": f"import argparse\n\nparsers: {STUB_ONLY_GENERIC}\n",
            "property": (
                "import argparse\n\n\nclass Holder:\n    @property\n"
                f"    def parsers(self) -> {STUB_ONLY_GENERIC}:\n"
                "        raise NotImplementedError\n"
            ),
            "nested class": (
                "import argparse\n\n\nclass Holder:\n    class Inner:\n"
                f"        def build(self, sub: {STUB_ONLY_GENERIC}) -> None:\n"
                "            return None\n"
            ),
        }
        for index, (place, source) in enumerate(places.items()):
            with self.subTest(place=place), tempfile.TemporaryDirectory() as td:
                entry = Path(td) / "entry.py"
                entry.write_text(source, encoding="utf-8")
                with self.assertRaises(TypeError):
                    probe.evaluate(probe.load(Path(td), entry, f"declared_{index}"))

    def test_a_signature_that_evaluates_passes_the_probe(self):
        done = self.probe(
            "import re\n\n\n"
            "def build(pattern: re.Pattern[str]) -> list[str]:\n"
            "    return []\n"
        )

        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("1 annotated objects across 1 modules", done.stdout)

    def test_a_name_bound_only_under_a_guarded_import_fails_the_by_path_load(self):
        done = self.probe(
            "from typing import TYPE_CHECKING\n\n"
            + self.GUARDED_IMPORT
            + "def build(config: Config) -> None:\n    return None\n",
            by_path=True,
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("entry.py (loaded by path): NameError", done.stdout)

    def test_the_string_form_of_a_guarded_name_passes_the_by_path_load(self):
        done = self.probe(
            "from typing import TYPE_CHECKING\n\n"
            + self.GUARDED_IMPORT
            + 'def build(config: "Config") -> None:\n    return None\n',
            by_path=True,
        )

        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("1 of them loaded by path as well", done.stdout)


if __name__ == "__main__":
    unittest.main()
