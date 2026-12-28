#!/usr/bin/env python3
"""Tests for install.sh: per-tool installs, the policy file's protection, and retired files."""

import os
import pathlib
import shutil
import subprocess
import sys
import unittest

from agent_dev_profiles import PROFILES

from tests.support import a_folder

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
INSTALLER = TOOLS_DIR / "install.sh"
TIMEOUT_S = 60
EDITED_POLICY = "# edited\n"
AN_EARLIER_BACKUP = "# older\n"
ENGINE_FILES = (
    "agent-dev",
    "host_path.sh",
    "agent_dev.py",
    "agent_dev_config.py",
    "agent_dev_profiles.py",
    "Dockerfile",
    "open_weight_preflight.py",
)
# command -> (tool argument, files only that tool installs, files a tool once installed)
TOOLS = {
    "claude-dev": (
        "claude",
        ("claude_dev_scrub.py", "ide_preflight.py"),
        ("claude_dev_config.py",),
    ),
    "opencode-dev": ("opencode", (), ()),
    "vibe-dev": ("vibe", (), ()),
    "codex-dev": ("codex", (), ()),
}


class Host:
    """A home to install into: the commands in bin, each tool's data dir under ~/.config."""

    def __init__(self, home: pathlib.Path) -> None:
        self.home = home
        self.bin = home / "bin"

    def env(self, **overrides: str) -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "BIN": str(self.bin),
            **overrides,
        }

    def run_installer(
        self,
        *args: str,
        installer: pathlib.Path = INSTALLER,
        cwd: pathlib.Path | None = None,
        **env: str,
    ):
        return subprocess.run(
            [str(installer), *args],
            cwd=cwd,
            env=self.env(**env),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )

    def data(self, command: str) -> pathlib.Path:
        return self.home / ".config" / command

    def checkout(self) -> pathlib.Path:
        """Copy the shipped files to a checkout that holds no bytecode yet."""
        checkout = self.home / "checkout"
        shutil.copytree(
            TOOLS_DIR,
            checkout,
            ignore=shutil.ignore_patterns("__pycache__", ".*_cache", "tests"),
        )
        return checkout


class Apply(unittest.TestCase):
    def setUp(self):
        self.host = Host(a_folder(self))

    def test_each_tool_installs_its_command_its_engine_and_its_own_files(self):
        for command, (tool, own, _) in TOOLS.items():
            with self.subTest(command=command):
                result = self.host.run_installer(tool, "apply")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((self.host.bin / command).is_file())
                for name in (*ENGINE_FILES, *own, f"{command}.toml"):
                    self.assertTrue((self.host.data(command) / name).is_file(), name)

    def test_the_engine_is_executable_and_the_modules_are_not(self):
        self.host.run_installer("claude", "apply")
        self.assertTrue(os.access(self.host.data("claude-dev") / "agent-dev", os.X_OK))
        self.assertFalse(
            os.access(self.host.data("claude-dev") / "agent_dev.py", os.X_OK)
        )

    def test_installing_one_tool_leaves_the_other_untouched(self):
        self.host.run_installer("claude", "apply")
        self.host.run_installer("opencode", "apply")
        self.assertFalse((self.host.data("claude-dev") / "opencode-dev.toml").exists())
        self.assertFalse(
            (self.host.data("opencode-dev") / "claude_dev_scrub.py").exists()
        )
        self.assertFalse((self.host.data("opencode-dev") / "ide_preflight.py").exists())

    def test_an_installed_command_answers_help(self):
        self.host.run_installer("opencode", "apply")
        result = subprocess.run(
            [str(self.host.bin / "opencode-dev"), "help"],
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(self.host.home),
            },
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opencode-dev [options]", result.stdout)

    def test_an_existing_policy_file_is_kept(self):
        self.host.run_installer("opencode", "apply")
        policy = self.host.data("opencode-dev") / "opencode-dev.toml"
        policy.write_text("# the operator's own\n")
        result = self.host.run_installer("opencode", "apply")
        self.assertIn("kept existing", result.stdout)
        self.assertEqual(policy.read_text(), "# the operator's own\n")

    def test_retired_files_an_earlier_version_installed_are_removed(self):
        for command, (tool, _, retired) in TOOLS.items():
            with self.subTest(command=command):
                self.host.data(command).mkdir(parents=True)
                for name in retired:
                    (self.host.data(command) / name).write_text("old")
                result = self.host.run_installer(tool, "apply")
                self.assertEqual(result.returncode, 0, result.stderr)
                for name in retired:
                    self.assertFalse((self.host.data(command) / name).exists(), name)
                    self.assertIn(
                        f"removed retired: {self.host.data(command) / name}",
                        result.stdout,
                    )


# The programs the installer names before and after PATH is cleaned.
HOST_PROGRAMS = ("bash", "dirname", "python3", "install", "cmp")


class WorkingFolderOnThePath(unittest.TestCase):
    """The installer runs on the host, so it starts no program from the folder it was started in."""

    def setUp(self):
        self.host = Host(a_folder(self))
        self.project = self.host.home / "project"
        self.ran = self.host.home / "a-planted-program-ran"
        planted = self.project / ".venv" / "bin"
        planted.mkdir(parents=True)
        for name in HOST_PROGRAMS:
            (planted / name).write_text(f"#!/bin/sh\n: > '{self.ran}'\nexit 1\n")
            (planted / name).chmod(0o755)
        self.path = f"{planted}:{self.host.env()['PATH']}"

    def test_apply_and_check_start_only_the_hosts_programs(self):
        applied = self.host.run_installer(
            "claude", "apply", cwd=self.project, PATH=self.path
        )
        checked = self.host.run_installer(
            "claude", "check", cwd=self.project, PATH=self.path
        )

        self.assertEqual((applied.returncode, checked.returncode), (0, 0))
        self.assertFalse(self.ran.exists(), "a planted program was started")


class Check(unittest.TestCase):
    def setUp(self):
        self.host = Host(a_folder(self))

    def test_a_fresh_home_reports_everything_missing(self):
        result = self.host.run_installer("claude", "check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("missing", result.stdout)
        self.assertNotIn("identical", result.stdout)

    def test_after_apply_every_managed_file_reads_identical(self):
        self.host.run_installer("opencode", "apply")
        out = self.host.run_installer("opencode", "check").stdout
        self.assertEqual(out.count("identical"), 9)
        self.assertNotIn("missing", out)

    def test_check_changes_nothing_and_reports_a_retired_file(self):
        # An installed policy makes check run the checkout's policy reader.
        checkout = self.host.checkout()
        self.host.data("claude-dev").mkdir(parents=True)
        stale = self.host.data("claude-dev") / "claude_dev_config.py"
        stale.write_text("old")
        shutil.copy(TOOLS_DIR / "claude-dev.toml", self.host.data("claude-dev"))
        before = sorted(self.host.home.rglob("*"))
        result = self.host.run_installer(
            "claude", "check", installer=checkout / "install.sh"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("retired (removed on apply)", result.stdout)
        self.assertNotIn("REFUSED", result.stdout)
        self.assertEqual(sorted(self.host.home.rglob("*")), before)

    def test_a_relative_data_directory_is_read_from_where_the_installer_ran(self):
        env = self.host.env(CLAUDE_DEV_HOME="cfg")
        for mode in ("apply", "check"):
            result = subprocess.run(
                [str(INSTALLER), "claude", mode],
                env=env,
                cwd=str(self.host.home),
                capture_output=True,
                text=True,
                timeout=TIMEOUT_S,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.host.home / "cfg" / "claude-dev.toml").is_file())
        self.assertNotIn("REFUSED", result.stdout)
        self.assertIn(f"{self.host.home}/cfg/claude-dev.toml", result.stdout)

    def test_a_policy_this_version_refuses_is_reported_before_apply(self):
        self.host.run_installer("claude", "apply")
        (self.host.data("claude-dev") / "claude-dev.toml").write_text(
            '[egress]\nallow = ["a.com"]\n[no-such-table]\nkey = 1\n'
        )
        out = self.host.run_installer("claude", "check").stdout
        self.assertIn("REFUSED by this version", out)
        self.assertIn("[no-such-table]", out)


class Update(unittest.TestCase):
    """The image rebuild, against a stub engine that records every call."""

    def setUp(self):
        self.host = Host(a_folder(self))
        self.log = self.host.home / "docker.log"
        self.host.bin.mkdir()
        # A launcher refuses to run from inside the project it would mount.
        self.project = self.host.home / "project"
        self.project.mkdir()

    def engine_env(self) -> dict[str, str]:
        path = os.environ.get("PATH", "/usr/bin:/bin")
        return self.host.env(PATH=f"{self.host.bin}:{path}")

    def update(self, tool: str, build_fails_for: str = "no-such-target"):
        docker = self.host.bin / "docker"
        docker.write_text(
            "#!/bin/sh\n"
            f'echo "$*" >> "{self.log}"\n'
            f'case "$*" in *"--target {build_fails_for} "*) exit 1;; esac\n'
            'case "$*" in *" --version") echo "tool 9.8.7";; '
            '*"image inspect"*) echo sha256:0123456789abcdef;; esac\n'
        )
        docker.chmod(0o755)
        return subprocess.run(
            [str(INSTALLER), tool, "update"],
            env=self.engine_env(),
            cwd=str(self.project),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )

    def built(self) -> list[str]:
        """Name the image target of each build call, in call order."""
        calls = self.log.read_text().splitlines()
        return [c.split("--target ")[1].split()[0] for c in calls if "--target " in c]

    def base_stamps(self) -> list[str]:
        """Return the base stamp of each build that pulls Debian, in call order."""
        return [
            c.split("BASE_STAMP=")[1].split()[0]
            for c in self.log.read_text().splitlines()
            if "--pull" in c
        ]

    def test_one_tool_is_installed_and_its_image_alone_rebuilt(self):
        result = self.update("opencode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.host.bin / "opencode-dev").is_file())
        self.assertEqual(self.built(), ["opencode"])
        self.assertEqual(len(self.base_stamps()), 1)
        self.assertNotEqual(self.base_stamps(), ["0"])

    def test_all_installs_every_command_and_rebuilds_every_image(self):
        result = self.update("all")
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in TOOLS:
            self.assertTrue((self.host.bin / command).is_file(), command)
        self.assertEqual(self.built(), [tool for tool, _, _ in TOOLS.values()])

    def test_all_hands_every_build_one_new_base_stamp(self):
        self.update("all")
        stamps = self.base_stamps()
        self.assertEqual(len(stamps), len(TOOLS))
        self.assertEqual(len(set(stamps)), 1)
        self.assertNotEqual(stamps[0], "0")

    def test_a_later_update_stays_on_the_recorded_base(self):
        self.update("opencode")
        stamp = self.base_stamps()[0]
        self.log.unlink()
        result = subprocess.run(
            [str(self.host.bin / "opencode-dev"), "update"],
            env=self.engine_env(),
            cwd=str(self.project),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"BASE_STAMP={stamp} ", self.log.read_text())
        self.assertEqual(self.base_stamps(), [])

    def test_a_rebuild_of_every_layer_replaces_the_recorded_base(self):
        stamp_file = self.host.data("opencode-dev") / "base-stamp"
        stamp_file.parent.mkdir(parents=True)
        for recorded in ("1", "not digits"):
            with self.subTest(recorded=recorded):
                self.log.unlink(missing_ok=True)
                stamp_file.write_text(f"{recorded}\n")
                result = self.update("opencode")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotEqual(self.base_stamps(), ["1"])
                self.assertEqual(stamp_file.read_text().split(), self.base_stamps())

    def test_an_interrupt_ends_the_run_for_every_tool(self):
        docker = self.host.bin / "docker"
        docker.write_text(
            "#!/bin/sh\n"
            f'echo "$*" >> "{self.log}"\n'
            "trap 'exit 1' INT\n"
            'case "$*" in *"--target "*) kill -INT 0; exit 1;; esac\n'
        )
        docker.chmod(0o755)
        # A background run of the suite inherits an ignored SIGINT, and bash
        # cannot trap a signal that was ignored when it started.
        restore = (
            "import os, signal, sys; "
            "signal.signal(signal.SIGINT, signal.SIG_DFL); "
            "os.execv(sys.argv[1], sys.argv[1:])"
        )
        result = subprocess.run(
            [sys.executable, "-c", restore, str(INSTALLER), "all", "update"],
            env=self.engine_env(),
            cwd=str(self.project),
            capture_output=True,
            text=True,
            timeout=TIMEOUT_S,
            check=False,
            start_new_session=True,
        )
        self.assertEqual(result.returncode, 130, result.stderr)
        self.assertEqual(self.built(), ["claude"])

    def test_the_first_base_step_reads_the_stamp(self):
        base = (TOOLS_DIR / "Dockerfile").read_text().split(" AS base\n")[1]
        before, first_run = base.split("\nRUN ", 1)
        self.assertIn("\nARG BASE_STAMP=", before)
        self.assertIn("${BASE_STAMP}", first_run.split("\n")[0])

    def test_a_failed_build_leaves_the_recorded_base_unchanged(self):
        self.update("opencode", build_fails_for="opencode")
        self.assertFalse((self.host.data("opencode-dev") / "base-stamp").exists())

    def test_each_image_is_reported_with_its_release_and_its_base(self):
        result = self.update("vibe")
        self.assertIn(
            "vibe-dev: image ready: vibe 9.8.7 "
            f"(newest launcher fact read on {PROFILES['vibe'].facts_version}), "
            "base 0123456789ab\n",
            result.stderr,
        )

    def test_a_failed_build_is_named_and_the_other_tools_still_update(self):
        result = self.update("all", build_fails_for="opencode")
        self.assertEqual(result.returncode, 1)
        self.assertIn("update failed for: opencode-dev.", result.stderr)
        self.assertEqual(self.built(), [tool for tool, _, _ in TOOLS.values()])


class All(unittest.TestCase):
    def setUp(self):
        self.host = Host(a_folder(self))

    def test_apply_then_check_covers_every_tool(self):
        self.assertEqual(self.host.run_installer("all", "apply").returncode, 0)
        result = self.host.run_installer("all", "check")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("missing", result.stdout)
        for command in TOOLS:
            self.assertIn(f"== {command}: check", result.stdout)


class ResetConfig(unittest.TestCase):
    def setUp(self):
        self.host = Host(a_folder(self))

    def test_the_old_policy_is_kept_as_bak_and_the_shipped_one_restored(self):
        self.host.run_installer("opencode", "apply")
        policy = self.host.data("opencode-dev") / "opencode-dev.toml"
        policy.write_text("# edited\n")
        result = self.host.run_installer("opencode", "reset-config")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(policy.with_suffix(".toml.bak").read_text(), "# edited\n")
        self.assertEqual(
            policy.read_text(), (TOOLS_DIR / "opencode-dev.toml").read_text()
        )

    def test_a_second_reset_keeps_the_backup_of_the_edited_policy(self):
        self.host.run_installer("opencode", "apply")
        policy = self.host.data("opencode-dev") / "opencode-dev.toml"
        policy.write_text(EDITED_POLICY)
        self.host.run_installer("opencode", "reset-config")
        result = self.host.run_installer("opencode", "reset-config")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(policy.with_suffix(".toml.bak").read_text(), EDITED_POLICY)

    def test_an_earlier_backup_stays_and_the_policy_is_kept_under_a_dated_name(self):
        self.host.run_installer("opencode", "apply")
        policy = self.host.data("opencode-dev") / "opencode-dev.toml"
        policy.write_text(EDITED_POLICY)
        backup = policy.with_suffix(".toml.bak")
        backup.write_text(AN_EARLIER_BACKUP)
        result = self.host.run_installer("opencode", "reset-config")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(backup.read_text(), AN_EARLIER_BACKUP)
        dated = [path.read_text() for path in policy.parent.glob("*.toml.bak.*")]
        self.assertEqual(dated, [EDITED_POLICY])


class Usage(unittest.TestCase):
    def setUp(self):
        self.host = Host(a_folder(self))

    def test_a_missing_or_unknown_tool_prints_usage_and_exits_two(self):
        for args in (
            (),
            ("nonesuch",),
            ("claude", "bogus-mode"),
            ("all", "reset-config"),
        ):
            with self.subTest(args=args):
                result = self.host.run_installer(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("usage: install.sh", result.stderr)


if __name__ == "__main__":
    unittest.main()
