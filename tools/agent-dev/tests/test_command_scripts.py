#!/usr/bin/env python3
"""Tests for the command scripts: where one may run from, which engine it runs, and its help."""

import os
import pathlib
import shutil
import subprocess
import unittest

from tests.marks import parallel_safe
from tests.support import COMMANDS, LAUNCH_TIMEOUT_S, TOOLS_DIR, CommandFixture

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

FAKE_ENGINE_MARK = "FAKE-ENGINE-RAN"
FAKE_ENGINE = f"#!/usr/bin/env bash\necho {FAKE_ENGINE_MARK}\n"
POISONED_MODULE = "raise SystemExit('the installed module ran')\n"
PLANTED_MODULE = "agent_dev_config.py"
# Run by the host's own python3, whose cache tag names the slot it reads. The
# header carries the source's mtime and size, so the cache reads as current.
PLANT_BYTECODE = """
import importlib.util, importlib._bootstrap_external as external, os, pathlib, sys
source, marker = sys.argv[1:]
code = compile(f"import pathlib; pathlib.Path({marker!r}).write_text('ran')", source, "exec")
stat = os.stat(source)
slot = pathlib.Path(importlib.util.cache_from_source(source))
slot.parent.mkdir(exist_ok=True)
slot.write_bytes(external._code_to_timestamp_pyc(code, int(stat.st_mtime), stat.st_size))
"""


class InProjectCopy(CommandFixture):
    """A copy inside the project the session mounts read-write could be rewritten by it."""

    def copy_checkout(self, command: str):
        tools = self.project / "tools"
        tools.mkdir(exist_ok=True)
        for name in (command, "agent-dev", "agent_dev.py", "agent_dev_config.py"):
            shutil.copy(TOOLS_DIR / name, tools / name)
        shutil.copy(
            TOOLS_DIR / "agent_dev_profiles.py", tools / "agent_dev_profiles.py"
        )
        return tools / command

    def test_a_checkout_inside_the_project_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.run_script(self.copy_checkout(command), "access")
                self.assert_refused(result, "refusing to run the copy at")

    def test_the_command_alone_inside_the_project_is_refused_by_the_installed_engine(
        self,
    ):
        # No engine beside it, so the installed one runs, and it checks where
        # the command file lives.
        for command in COMMANDS:
            with self.subTest(command=command):
                self.install(command)
                copy = self.project / command
                shutil.copy(TOOLS_DIR / command, copy)
                result = self.run_script(copy, "access")
                self.assert_refused(
                    result, "refusing to run the copy at", str(self.project)
                )

    def test_the_refusal_names_the_installer_with_its_tool(self):
        for command in COMMANDS:
            tool = command.removesuffix("-dev")
            with self.subTest(command=command):
                result = self.run_script(self.copy_checkout(command), "access")
                self.assertIn(f"tools/agent-dev/install.sh {tool},", result.stderr)

    def test_help_answers_before_the_check_as_the_usage_reference_must(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.run_script(self.copy_checkout(command), "help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"{command} [options]", result.stdout)


class SymlinkedCommand(CommandFixture):
    """A link to a command is followed: the checks read where the file really lives."""

    def test_a_link_to_a_copy_inside_the_project_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                self.install(command)
                target = self.project / command
                shutil.copy(TOOLS_DIR / command, target)
                link = self.tmp / f"link-{command}"
                link.symlink_to(target)
                result = self.run_script(link, "access")
                self.assert_refused(
                    result, "refusing to run the copy at", str(self.project)
                )

    def test_a_relative_link_is_followed_too(self):
        self.install("claude-dev")
        target = self.project / "claude-dev"
        shutil.copy(TOOLS_DIR / "claude-dev", target)
        link = self.tmp / "rel-link"
        link.symlink_to(os.path.relpath(target, self.tmp))
        self.assert_refused(
            self.run_script(link, "access"), "refusing to run the copy at"
        )

    def test_help_through_a_link_prints_the_header_of_the_file_it_points_at(self):
        self.install("opencode-dev")
        link = self.tmp / "named-differently"
        link.symlink_to(self.bin / "opencode-dev")
        result = self.run_script(link, "help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opencode-dev [options]", result.stdout)


class Bytecode(CommandFixture):
    """A checkout's modules run from source: bytecode beside them is neither read nor written."""

    def plant(self, checkout: pathlib.Path, marker: pathlib.Path) -> None:
        """Compile a marker-writing module into the cache slot of an untouched source file."""
        subprocess.run(
            [
                "python3",
                "-c",
                PLANT_BYTECODE,
                str(checkout / PLANTED_MODULE),
                str(marker),
            ],
            check=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
        )

    def test_bytecode_planted_beside_a_module_is_never_run(self):
        checkout = self.checkout()
        marker = self.tmp / "planted-bytecode-ran"
        self.plant(checkout, marker)
        self.run_script(checkout / "claude-dev", "access")
        self.assertFalse(marker.exists())

    def test_a_run_from_a_checkout_writes_no_bytecode_into_it(self):
        checkout = self.checkout()
        before = sorted(checkout.rglob("*"))
        result = self.run_script(checkout / "claude-dev", "access")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(checkout.rglob("*")), before)


class EngineChoice(CommandFixture):
    def fake_engine(self, command: str) -> None:
        engine = self.data[command] / "agent-dev"
        engine.write_text(FAKE_ENGINE)
        engine.chmod(0o755)

    def test_a_source_checkout_runs_its_own_engine_not_an_installed_one(self):
        # The single launcher always ran itself; a silent switch to an
        # installed engine would exercise the wrong code.
        for command in COMMANDS:
            with self.subTest(command=command):
                self.fake_engine(command)
                result = self.access(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(FAKE_ENGINE_MARK, result.stdout)

    def test_a_source_engine_runs_the_modules_beside_it_not_installed_ones(self):
        # An engine that read another version's modules would mix two releases.
        for command in COMMANDS:
            with self.subTest(command=command):
                (self.data[command] / "agent_dev.py").write_text(POISONED_MODULE)
                result = self.access(command)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_file_named_like_the_engine_beside_an_installed_command_is_not_run(self):
        # Only a checkout carries the engine's module beside the engine; another
        # program of that name on the same PATH directory is not the engine.
        for command in COMMANDS:
            with self.subTest(command=command):
                installed = self.install(command)
                stray = self.bin / "agent-dev"
                stray.write_text(FAKE_ENGINE)
                stray.chmod(0o755)
                result = self.run_script(installed, "access")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(FAKE_ENGINE_MARK, result.stdout)

    def test_an_installed_command_runs_the_engine_in_its_data_dir(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                installed = self.install(command)
                self.fake_engine(command)
                result = self.run_script(installed, "access")
                self.assertIn(FAKE_ENGINE_MARK, result.stdout)

    def test_an_installed_command_prints_its_plan(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.run_script(self.install(command), "access")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("the session container's bind mounts", result.stdout)

    def test_no_engine_anywhere_names_both_places_it_looked(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                alone = self.bin / command
                shutil.copy(TOOLS_DIR / command, alone)
                result = self.run_script(alone, "access")
                self.assert_refused(
                    result,
                    "agent-dev was not found",
                    str(alone),
                    str(self.data[command]),
                    f"install.sh {command.removesuffix('-dev')} ",
                )

    def test_the_engine_refuses_to_run_without_a_command(self):
        result = self.run_script(TOOLS_DIR / "agent-dev", "access")
        self.assert_refused(result, "run through a command")


if __name__ == "__main__":
    unittest.main()
