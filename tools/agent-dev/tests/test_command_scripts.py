#!/usr/bin/env python3
"""Tests for the command scripts: where one may run from, which engine it runs, and its help."""

import os
import pathlib
import shutil
import subprocess
import unittest

from tests.marks import parallel_safe
from tests.support import (
    COMMANDS,
    LAUNCH_TIMEOUT_S,
    TOOLS_DIR,
    a_checkout,
    a_command_world,
    assert_refused,
)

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


class InProjectCopy(unittest.TestCase):
    """A copy inside the project the session mounts read-write could be rewritten by it."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def copy_checkout(self, command: str):
        tools = self.world.project / "tools"
        tools.mkdir(exist_ok=True)
        for name in (
            command,
            "agent-dev",
            "host_path.sh",
            "agent_dev.py",
            "agent_dev_config.py",
        ):
            shutil.copy(TOOLS_DIR / name, tools / name)
        shutil.copy(
            TOOLS_DIR / "agent_dev_profiles.py", tools / "agent_dev_profiles.py"
        )
        return tools / command

    def test_a_checkout_inside_the_project_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.run(self.copy_checkout(command), "access")
                assert_refused(self, result, "refusing to run the copy at")

    def test_the_command_alone_inside_the_project_is_refused_by_the_installed_engine(
        self,
    ):
        # No engine beside it, so the installed one runs, and it checks where
        # the command file lives.
        for command in COMMANDS:
            with self.subTest(command=command):
                self.commands.install(command)
                copy = self.world.project / command
                shutil.copy(TOOLS_DIR / command, copy)
                result = self.commands.run(copy, "access")
                assert_refused(
                    self, result, "refusing to run the copy at", str(self.world.project)
                )

    def test_the_refusal_names_the_installer_with_its_tool(self):
        for command in COMMANDS:
            tool = command.removesuffix("-dev")
            with self.subTest(command=command):
                result = self.commands.run(self.copy_checkout(command), "access")
                self.assertIn(f"tools/agent-dev/install.sh {tool},", result.stderr)

    def test_help_answers_before_the_check_as_the_usage_reference_must(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.run(self.copy_checkout(command), "help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(f"{command} [options]", result.stdout)


class SymlinkedCommand(unittest.TestCase):
    """A link to a command is followed: the checks read where the file really lives."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_a_link_to_a_copy_inside_the_project_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                self.commands.install(command)
                target = self.world.project / command
                shutil.copy(TOOLS_DIR / command, target)
                link = self.world.tmp / f"link-{command}"
                link.symlink_to(target)
                result = self.commands.run(link, "access")
                assert_refused(
                    self, result, "refusing to run the copy at", str(self.world.project)
                )

    def test_a_relative_link_is_followed_too(self):
        self.commands.install("claude-dev")
        target = self.world.project / "claude-dev"
        shutil.copy(TOOLS_DIR / "claude-dev", target)
        link = self.world.tmp / "rel-link"
        link.symlink_to(os.path.relpath(target, self.world.tmp))
        assert_refused(
            self, self.commands.run(link, "access"), "refusing to run the copy at"
        )

    def test_help_through_a_link_prints_the_header_of_the_file_it_points_at(self):
        self.commands.install("opencode-dev")
        link = self.world.tmp / "named-differently"
        link.symlink_to(self.commands.bin / "opencode-dev")
        result = self.commands.run(link, "help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opencode-dev [options]", result.stdout)


class Bytecode(unittest.TestCase):
    """A checkout's modules run from source: bytecode beside them is neither read nor written."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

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
        checkout = a_checkout(self.world.tmp)
        marker = self.world.tmp / "planted-bytecode-ran"
        self.plant(checkout, marker)
        self.commands.run(checkout / "claude-dev", "access")
        self.assertFalse(marker.exists())

    def test_a_run_from_a_checkout_writes_no_bytecode_into_it(self):
        checkout = a_checkout(self.world.tmp)
        before = sorted(checkout.rglob("*"))
        result = self.commands.run(checkout / "claude-dev", "access")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(checkout.rglob("*")), before)


class EngineChoice(unittest.TestCase):
    def setUp(self):
        _, self.commands = a_command_world(self)

    def fake_engine(self, command: str) -> None:
        engine = self.commands.data[command] / "agent-dev"
        engine.write_text(FAKE_ENGINE)
        engine.chmod(0o755)

    def test_a_source_checkout_runs_its_own_engine_not_an_installed_one(self):
        # The single launcher always ran itself; a silent switch to an
        # installed engine would exercise the wrong code.
        for command in COMMANDS:
            with self.subTest(command=command):
                self.fake_engine(command)
                result = self.commands.access(command)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(FAKE_ENGINE_MARK, result.stdout)

    def test_a_source_engine_runs_the_modules_beside_it_not_installed_ones(self):
        # An engine that read another version's modules would mix two releases.
        for command in COMMANDS:
            with self.subTest(command=command):
                (self.commands.data[command] / "agent_dev.py").write_text(
                    POISONED_MODULE
                )
                result = self.commands.access(command)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_file_named_like_the_engine_beside_an_installed_command_is_not_run(self):
        # Only a checkout carries the engine's module beside the engine; another
        # program of that name on the same PATH directory is not the engine.
        for command in COMMANDS:
            with self.subTest(command=command):
                installed = self.commands.install(command)
                stray = self.commands.bin / "agent-dev"
                stray.write_text(FAKE_ENGINE)
                stray.chmod(0o755)
                result = self.commands.run(installed, "access")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn(FAKE_ENGINE_MARK, result.stdout)

    def test_a_command_started_by_its_bare_name_is_refused(self):
        # The shell reports no folder for a bare name, and the working
        # directory, which is the project, must not stand in for it.
        installed = self.commands.install("claude-dev")
        project = self.commands.world.project
        (project / "agent-dev").write_text(FAKE_ENGINE)
        (project / "agent_dev.py").write_text("")
        env = self.commands.env()
        env["PATH"] = f"{installed.parent}:{env['PATH']}"

        result = subprocess.run(
            ["/bin/bash", installed.name, "help"],
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bare name", result.stderr)
        self.assertNotIn(FAKE_ENGINE_MARK, result.stdout)

    def test_an_installed_command_runs_the_engine_in_its_data_dir(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                installed = self.commands.install(command)
                self.fake_engine(command)
                result = self.commands.run(installed, "access")
                self.assertIn(FAKE_ENGINE_MARK, result.stdout)

    def test_an_installed_command_prints_its_plan(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.run(self.commands.install(command), "access")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("the session container's bind mounts", result.stdout)

    def test_no_engine_anywhere_names_both_places_it_looked(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                alone = self.commands.bin / command
                shutil.copy(TOOLS_DIR / command, alone)
                result = self.commands.run(alone, "access")
                assert_refused(
                    self,
                    result,
                    "agent-dev was not found",
                    str(alone),
                    str(self.commands.data[command]),
                    f"install.sh {command.removesuffix('-dev')} ",
                )

    def test_the_engine_refuses_to_run_without_a_command(self):
        result = self.commands.run(TOOLS_DIR / "agent-dev", "access")
        assert_refused(self, result, "run through a command")


if __name__ == "__main__":
    unittest.main()
