#!/usr/bin/env python3
"""Pin the safety properties of marketplace/prune-retired.py as setup.sh runs it."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT

SCRIPT = ROOT / "marketplace" / "prune-retired.py"

BUNDLED_REGISTRY = (
    'ENGINE_SLIVER = ("scripts", "schemas/scratch", ".claude/templates")\n'
)

RETIRED_SCRIPT = "scripts/score-change.py"
RETIRED_DIR = "schemas/scratch/"
OUTSIDE_SLIVER_DIR = ".claude/skills/doc-review/"
PRODUCED_SCRIPT = "scripts/agent-team/handoff.py"
EXTENSION_SCRIPT = "scripts/cc_accounting.py"
EXTENSION_FILE = "schemas/scratch/mine.json"
CONTROL_CHARACTER_NAME = "name\x1b[31mred.json"

SOME_CONTENT = "some content\n"


def layout(*extensions: str) -> str:
    quoted = ", ".join(f'"{e}"' for e in extensions)
    return f'[harness]\nchannel = "marketplace"\nextensions = [{quoted}]\n'


def make_fixture(
    tmp: Path,
    manifest: str,
    *,
    layout_text: str = layout(),
    with_registry: bool = True,
) -> tuple[Path, Path]:
    plugin = tmp / "plugin"
    target = tmp / "target"
    (plugin / "_engine" / "scripts" / "agent-team").mkdir(parents=True)
    (plugin / "_engine" / PRODUCED_SCRIPT).write_text(SOME_CONTENT)
    (plugin / "retired-paths.txt").write_text(manifest)
    if with_registry:
        (plugin / "registry.py").write_text(BUNDLED_REGISTRY)
    (target / "scripts").mkdir(parents=True)
    (target / "scripts" / "layout.toml").write_text(layout_text)
    return plugin, target


def run_prune(plugin: Path, target: Path, *flags: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            "-B",
            str(SCRIPT),
            str(plugin),
            str(target),
            *(flags or ("--former-layout",)),
        ],
        capture_output=True,
        text=True,
        cwd=plugin.parent,
        check=False,
    )


class SliverBoundary(unittest.TestCase):
    def test_sliver_path_is_removed_and_outside_path_only_reported(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{RETIRED_SCRIPT}\n{OUTSIDE_SLIVER_DIR}\n"
            )
            (target / RETIRED_SCRIPT).write_text(SOME_CONTENT)
            skill = target / OUTSIDE_SLIVER_DIR
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((target / RETIRED_SCRIPT).exists())
            self.assertTrue((skill / "SKILL.md").exists())
            self.assertIn("so it was left in place", result.stdout)
            self.assertIn(f"removed {RETIRED_SCRIPT} (retired)", result.stdout)
            self.assertNotIn("recoverable", result.stdout)

    def test_missing_bundled_registry_reports_only(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{RETIRED_SCRIPT}\n", with_registry=False
            )
            (target / RETIRED_SCRIPT).write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0)
            self.assertTrue((target / RETIRED_SCRIPT).exists())
            self.assertIn("list of installed paths could not be read", result.stderr)


class SymlinkContainment(unittest.TestCase):
    def test_directory_entry_never_deletes_through_a_symlink(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            plugin, target = make_fixture(tmp, f"{RETIRED_DIR}\n")
            outside = tmp / "outside"
            outside.mkdir()
            (outside / "notes.md").write_text(SOME_CONTENT)
            (target / RETIRED_DIR).parent.mkdir()
            (target / RETIRED_DIR).symlink_to(outside)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((outside / "notes.md").exists())

    def test_file_behind_symlinked_parent_is_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            plugin, target = make_fixture(tmp, "scripts/gone.py\n")
            outside = tmp / "real-scripts"
            outside.mkdir()
            (outside / "gone.py").write_text(SOME_CONTENT)
            shutil.rmtree(target / "scripts")
            (target / "scripts").symlink_to(outside)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((outside / "gone.py").exists())
            self.assertIn("resolves outside the project", result.stdout)


class Guards(unittest.TestCase):
    def test_produced_path_wins_over_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), f"{PRODUCED_SCRIPT}\n")
            (target / PRODUCED_SCRIPT).parent.mkdir()
            (target / PRODUCED_SCRIPT).write_text(SOME_CONTENT)
            run_prune(plugin, target)
            self.assertTrue((target / PRODUCED_SCRIPT).exists())

    def test_declared_extension_is_kept_and_reported(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{EXTENSION_SCRIPT}\n", layout_text=layout(EXTENSION_SCRIPT)
            )
            (target / EXTENSION_SCRIPT).write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertTrue((target / EXTENSION_SCRIPT).exists())
            self.assertIn(f"kept {EXTENSION_SCRIPT}", result.stdout)

    def test_unparseable_layout_prunes_nothing(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{RETIRED_SCRIPT}\n", layout_text="[harness\nbroken"
            )
            (target / RETIRED_SCRIPT).write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0)
            self.assertTrue((target / RETIRED_SCRIPT).exists())
            self.assertIn("could not be read as TOML", result.stderr)

    def test_project_root_manifest_entry_is_inert(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), "./\n.\nscripts/x.py # note\n")
            (target / "README.md").write_text(SOME_CONTENT)
            (target / "scripts" / "x.py").write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((target / "README.md").exists())
            self.assertTrue((target / "scripts" / "x.py").exists())
            self.assertIn("no retired files removed", result.stdout)


class ProjectScripts(unittest.TestCase):
    """Beside the engine directory, a file is the project's once the directory exists."""

    def test_a_retired_name_stays_once_the_engine_directory_exists(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), f"{RETIRED_SCRIPT}\n")
            (target / "scripts" / "agent-team").mkdir()
            (target / RETIRED_SCRIPT).write_text(SOME_CONTENT)
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), str(plugin), str(target)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(RETIRED_SCRIPT, result.stdout)
            self.assertTrue((target / RETIRED_SCRIPT).exists())


class OutputAndCleanup(unittest.TestCase):
    def test_dry_run_removes_nothing_and_reports(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), f"{RETIRED_SCRIPT}\n")
            (target / RETIRED_SCRIPT).write_text(SOME_CONTENT)
            result = run_prune(plugin, target, "--dry-run", "--former-layout")
            self.assertTrue((target / RETIRED_SCRIPT).exists())
            self.assertIn(f"would remove {RETIRED_SCRIPT}", result.stdout)

    def test_control_characters_are_stripped_from_report_lines(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), f"{RETIRED_DIR}\n")
            scratch = target / RETIRED_DIR
            scratch.mkdir(parents=True)
            (scratch / CONTROL_CHARACTER_NAME).write_text(SOME_CONTENT)
            result = run_prune(plugin, target)
            self.assertNotIn("\x1b", result.stdout)
            self.assertFalse(any(scratch.iterdir()) if scratch.is_dir() else False)

    def test_an_emptied_retired_directory_is_removed(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{RETIRED_DIR}\n", layout_text=layout(EXTENSION_FILE)
            )
            scratch = target / RETIRED_DIR
            (scratch / "sub").mkdir(parents=True)
            (scratch / "sub" / "old.json").write_text(SOME_CONTENT)
            run_prune(plugin, target)
            self.assertFalse(scratch.exists())

    def test_a_removed_engine_takes_its_bytecode_and_empty_folders_along(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), "scripts/old/engine.py\n")
            cache = target / "scripts/old/__pycache__"
            cache.mkdir(parents=True)
            (target / "scripts/old/engine.py").write_text(SOME_CONTENT)
            (cache / "engine.cpython-311.pyc").write_bytes(b"")
            (target / "scripts/layout.toml").unlink()
            run_prune(plugin, target)
            self.assertFalse((target / "scripts/old").exists())
            self.assertTrue((target / "scripts").is_dir())

    def test_bytecode_that_cannot_go_stops_no_removal(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), "scripts/a.py\nscripts/b.py\n")
            for name in ("a", "b"):
                (target / f"scripts/{name}.py").write_text(SOME_CONTENT)
            (target / "scripts/__pycache__/a.x.pyc").mkdir(parents=True)
            result = run_prune(plugin, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((target / "scripts/b.py").exists())

    def test_a_gate_script_goes_only_where_the_plugin_ships_one(self):
        for shipped in (False, True):
            with self.subTest(shipped=shipped), tempfile.TemporaryDirectory() as td:
                plugin, target = make_fixture(Path(td), "scripts/gate.sh\n")
                gate = target / "scripts/gate.sh"
                gate.write_text(SOME_CONTENT)
                if shipped:
                    (plugin / "_engine/scripts/agent-team/gate.sh").write_text("")
                run_prune(plugin, target)
                self.assertEqual(gate.exists(), not shipped)

    def test_the_bytecode_and_folder_of_a_kept_file_stay(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), "scripts/old/engine.py\n")
            cache = target / "scripts/old/__pycache__"
            cache.mkdir(parents=True)
            for name in ("engine", "mine"):
                (target / f"scripts/old/{name}.py").write_text(SOME_CONTENT)
                (cache / f"{name}.cpython-311.pyc").write_bytes(b"")
            run_prune(plugin, target)
            self.assertTrue((target / "scripts/old/mine.py").is_file())
            self.assertEqual(
                [p.name for p in cache.iterdir()], ["mine.cpython-311.pyc"]
            )

    def test_an_empty_tree_behind_a_symlinked_parent_is_never_removed(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(Path(td), "scripts/legacy/\n")
            outside = Path(td) / "outside"
            (outside / "legacy" / "deeper").mkdir(parents=True)
            shutil.rmtree(target / "scripts")
            (target / "scripts").symlink_to(outside)
            run_prune(plugin, target)
            self.assertTrue((outside / "legacy" / "deeper").is_dir())

    def test_a_kept_extension_file_holds_its_retired_directory(self):
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), f"{RETIRED_DIR}\n", layout_text=layout(EXTENSION_FILE)
            )
            scratch = target / RETIRED_DIR
            scratch.mkdir(parents=True)
            (target / EXTENSION_FILE).write_text(SOME_CONTENT)
            (scratch / "old.json").write_text(SOME_CONTENT)
            run_prune(plugin, target)
            self.assertTrue((target / EXTENSION_FILE).exists())
            self.assertFalse((scratch / "old.json").exists())


class Removals(unittest.TestCase):
    """The install step's preview names what a prune removes, without writing."""

    def test_removals_name_exactly_what_a_prune_then_removes(self):
        engines = "scripts/agent-team/"
        manifest = (
            f"{engines}old.py\n{engines}kept.py\n{engines}linked.py\n"
            f"{engines}gone/\n{engines}held/\n{PRODUCED_SCRIPT}\n"
        )
        with tempfile.TemporaryDirectory() as td:
            plugin, target = make_fixture(
                Path(td), manifest, layout_text=layout(f"{engines}kept.py")
            )
            folder = target / engines
            (folder / "gone").mkdir(parents=True)
            (folder / "held" / "sub").mkdir(parents=True)
            for rel in ("old.py", "kept.py", "gone/a.py", "held/b.py"):
                (folder / rel).write_text(SOME_CONTENT)
            (folder / "held" / "linked").symlink_to(folder / "held" / "sub")
            (folder / "linked.py").symlink_to(Path(td) / "elsewhere.py")
            (Path(td) / "elsewhere.py").write_text(SOME_CONTENT)
            spec = importlib.util.spec_from_file_location("prune_retired", SCRIPT)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            predicted = module.removals(plugin, target)
            before = {p for p in target.rglob("*") if not p.is_symlink()}
            run_prune(plugin, target, "--dry-run")
            self.assertEqual(
                before, {p for p in target.rglob("*") if not p.is_symlink()}
            )
            run_prune(plugin, target)
            # A file, and a retired folder as a whole; an emptied folder
            # inside a kept one is no entry the preview names.
            gone = {
                p.relative_to(target).as_posix()
                for p in before
                if not os.path.lexists(p)
            }
        self.assertEqual(
            predicted,
            {
                f"{engines}old.py",
                f"{engines}gone/a.py",
                f"{engines}gone/",
                f"{engines}held/b.py",
            },
        )
        self.assertEqual(
            {rel for rel in gone if rel.endswith(".py")}
            | {f"{rel}/" for rel in gone if f"{rel}/" in manifest},
            predicted,
        )


if __name__ == "__main__":
    os.chdir(ROOT)
    unittest.main()
