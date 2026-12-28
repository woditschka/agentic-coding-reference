#!/usr/bin/env python3
"""Tests for install.sh: where it installs, and the statusLine entry it merges."""

import json
import os
import pathlib
import subprocess
import unittest

from tests.support import STATS_DIR, TIMEOUT_S, a_folder

INSTALLER = STATS_DIR / "install.sh"
# Each needs quoting that every sh reads: a space, a quote, a byte outside ASCII.
HOMES_A_SHELL_MISREADS = ("home dir", "o'home", "hömé")
SOME_SETTING = {"theme": "dark"}
A_STATUSLINE_REQUEST = "{}"


def apply(home: pathlib.Path, **env: str) -> subprocess.CompletedProcess[str]:
    """Run the installer's apply mode against a home that holds nothing else."""
    return subprocess.run(
        [str(INSTALLER), "apply"],
        cwd=home,
        env={
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(home),
            "XDG_CACHE_HOME": str(home / "cache"),
            **env,
        },
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )


class SettingsMerge(unittest.TestCase):
    def setUp(self):
        self.home = a_folder(self)

    def test_a_linked_settings_file_stays_a_link_and_its_target_takes_the_merge(self):
        dotfiles = self.home / "dotfiles" / "settings.json"
        dotfiles.parent.mkdir()
        dotfiles.write_text(json.dumps(SOME_SETTING))
        settings = self.home / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.symlink_to(dotfiles)
        result = apply(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(settings.is_symlink())
        self.assertIn("statusLine", json.loads(dotfiles.read_text()))

    def test_the_stored_command_runs_through_sh_from_a_home_a_shell_misreads(self):
        for name in HOMES_A_SHELL_MISREADS:
            with self.subTest(home=name):
                home = self.home / name
                home.mkdir()
                apply(home, LC_ALL="C")
                settings = json.loads((home / ".claude" / "settings.json").read_text())
                rendered = subprocess.run(
                    ["sh", "-c", settings["statusLine"]["command"]],
                    input=A_STATUSLINE_REQUEST,
                    env={
                        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                        "HOME": str(home),
                    },
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT_S,
                    check=False,
                )
                self.assertEqual(rendered.returncode, 0, rendered.stderr)


class Target(unittest.TestCase):
    def setUp(self):
        self.home = a_folder(self)

    def test_claude_config_dir_names_the_folder_installed_into(self):
        elsewhere = self.home / "elsewhere"
        result = apply(self.home, CLAUDE_CONFIG_DIR=str(elsewhere))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((elsewhere / "harness-statusline.sh").is_file())
        self.assertFalse((self.home / ".claude").exists())


if __name__ == "__main__":
    unittest.main()
