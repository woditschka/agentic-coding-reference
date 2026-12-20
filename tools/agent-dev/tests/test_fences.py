#!/usr/bin/env python3
"""Tests for the host fences: what a project or a mount may be, read through links and `..`."""

import os
import pathlib
import subprocess
import unittest

from agent_dev_profiles import PROFILES

from tests.marks import parallel_safe
from tests.support import COMMANDS, TOOLS_DIR, CommandFixture

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

HOLDS_COMMANDS = "holds the commands that run on the host"
# ".claude.json" with a long s (U+017F), which some filesystems open as "s".
FOLDED_CONFIG_NAME = ".claude.j\u017fon"
# Each command's own state roots, home-relative: the session mounts a shadow there.
OWN_ROOTS = {
    profile.command: {root.path for root in profile.roots}
    for profile in PROFILES.values()
}


class ProjectFences(CommandFixture):
    """The project mounts read-write, so one that is, or contains, a host-run path hands it over."""

    def test_a_project_containing_a_data_dir_is_refused_for_both_tools(self):
        self.at_default_homes()
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, cwd=self.home / ".config")
                self.assert_refused(result, "does not contain")

    def test_a_project_inside_the_other_tools_data_dir_is_refused(self):
        result = self.access("claude-dev", cwd=self.data["opencode-dev"])
        self.assert_refused(result, "not inside")

    def test_a_project_inside_another_tools_protected_path_is_refused(self):
        config = self.home / ".config" / "opencode"
        config.mkdir(parents=True)
        result = self.access("claude-dev", cwd=config)
        self.assert_refused(result, "not inside ~/.config/opencode")

    def test_a_project_inside_the_vibe_home_is_refused_by_every_tool(self):
        inside = self.home / ".vibe" / "skills"
        inside.mkdir(parents=True)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, cwd=inside), "not inside ~/.vibe"
                )

    def test_a_project_inside_the_agents_home_is_refused_by_every_tool(self):
        inside = self.home / ".agents" / "skills"
        inside.mkdir(parents=True)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, cwd=inside), "not inside ~/.agents"
                )

    def test_a_project_that_is_or_contains_the_installed_commands_is_refused(self):
        bin_dir = self.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, cwd=bin_dir), "not inside ~/.local/bin"
                )
                self.assert_refused(
                    self.access(command, cwd=self.home / ".local"),
                    "does not contain ~/.local/bin",
                )

    def test_the_filesystem_root_is_not_a_project(self):
        # bash 3.2 may put a here-document's temp file in the working
        # directory; where / is not writable the launcher stops before the guard.
        probe = subprocess.run(
            ["bash", "-c", "cat <<EOF >/dev/null\nx\nEOF"],
            cwd="/",
            env=self.env(),
            capture_output=True,
            check=False,
        )
        if probe.returncode != 0 or probe.stderr:
            self.skipTest(
                "this environment cannot create here-document temp files in /"
            )
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(self.access(command, cwd="/"), "filesystem root")

    def test_a_project_containing_only_absent_paths_is_accepted(self):
        # Nothing absent is handed over, so the containing rule asks for existence.
        parent = self.home / ".config"
        parent.mkdir()
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(self.access(command, cwd=parent).returncode, 0)


class DataDirFences(CommandFixture):
    """No session mounts any tool's data dir: it holds host-run code, the login and all state."""

    def test_the_other_tools_data_dir_is_refused_read_write_and_read_only(self):
        for command in COMMANDS:
            other = next(c for c in COMMANDS if c != command)
            (self.data[other] / "auth").mkdir(exist_ok=True)
            for flag in ("--rw", "--ro"):
                for target in (self.data[other], self.data[other] / "auth"):
                    with self.subTest(command=command, flag=flag, target=target.name):
                        self.assert_refused(
                            self.access(command, flag, str(target)),
                            f"the data directory of {other}",
                        )

    def test_a_path_containing_the_other_tools_data_dir_is_refused(self):
        result = self.access("opencode-dev", "--ro", str(self.tmp))
        self.assert_refused(result, "it contains")

    def test_the_default_location_is_fenced_when_the_variable_points_elsewhere(self):
        default = self.home / ".config" / "opencode-dev"
        default.mkdir(parents=True)
        for target in (default, self.data["opencode-dev"]):
            with self.subTest(target=target):
                self.assert_refused(
                    self.access("claude-dev", "--rw", str(target)), "opencode-dev"
                )

    def test_the_default_location_is_fenced_when_no_variable_is_set(self):
        default = self.home / ".config" / "claude-dev"
        default.mkdir(parents=True)
        env = self.env()
        del env["CLAUDE_DEV_HOME"]
        result = self.access("opencode-dev", "--ro", str(default), env=env)
        self.assert_refused(result, "the data directory of claude-dev")

    def test_every_other_tools_data_dir_is_refused_not_only_the_first(self):
        for command in COMMANDS:
            for other in (c for c in COMMANDS if c != command):
                with self.subTest(command=command, other=other):
                    self.assert_refused(
                        self.access(command, "--ro", str(self.data[other])),
                        f"the data directory of {other}",
                    )


class ResolvedMounts(CommandFixture):
    """A fence reads physical paths: a link or a trailing `..` must not walk around it."""

    def setUp(self):
        super().setUp()
        self.at_default_homes()
        (self.home / ".config" / "git").mkdir()

    def test_a_trailing_dot_dot_is_resolved_before_the_fence_reads_it(self):
        # ~/.config/git/.. is ~/.config, which contains both data dirs.
        for command in COMMANDS:
            for flag in ("--rw", "--ro"):
                with self.subTest(command=command, flag=flag):
                    result = self.access(
                        command, flag, str(self.home / ".config/git/..")
                    )
                    self.assert_refused(result, "may not mount", "it contains")

    def test_a_link_as_the_last_component_is_followed(self):
        for command in COMMANDS:
            link = self.tmp / f"link-{command}"
            link.symlink_to(self.data[command])
            for flag in ("--rw", "--ro"):
                with self.subTest(command=command, flag=flag):
                    self.assert_refused(
                        self.access(command, flag, str(link)), "may not mount"
                    )

    def test_a_link_to_a_protected_host_path_is_followed(self):
        target = self.home / ".claude"
        target.mkdir()
        link = self.tmp / "claude-link"
        link.symlink_to(target)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, "--rw", str(link)), "~/.claude decides how"
                )

    def test_a_link_to_the_installed_commands_is_followed(self):
        bin_dir = self.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        link = self.tmp / "bin-link"
        link.symlink_to(bin_dir)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, "--rw", str(link)), HOLDS_COMMANDS
                )

    def test_a_mount_that_passes_is_listed_by_its_physical_path(self):
        target = self.tmp / "assets"
        target.mkdir()
        link = self.tmp / "assets-link"
        link.symlink_to(target)
        result = self.access("claude-dev", "--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ro  {target}", result.stdout)
        self.assertNotIn("assets-link", result.stdout)


class LinkedFile(CommandFixture):
    """A link to a file is seen where the link names it; the checks judge its target."""

    def link_to(self, target: pathlib.Path) -> pathlib.Path:
        link = self.tmp / "statusline.sh"
        link.symlink_to(target)
        return link

    def test_the_session_sees_the_file_at_the_links_own_path(self):
        real = self.tmp / "dotfiles" / "statusline-real.sh"
        real.parent.mkdir()
        real.write_text("#!/bin/sh\n")
        link = self.link_to(real)
        result = self.access("claude-dev", "--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ro  {link}", result.stdout)
        self.assertNotIn("statusline-real.sh", result.stdout)

    def test_a_link_into_a_data_dir_is_refused_by_its_target(self):
        inside = self.data["claude-dev"] / "host-id"
        inside.write_text("x\n")
        link = self.link_to(inside)
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assert_refused(
                    self.access(command, "--ro", str(link)), "may not mount"
                )


def folds_letter_case(directory: pathlib.Path) -> bool:
    """Tell whether the filesystem holding a directory opens a name in another letter case."""
    probe = directory / "CaseProbe"
    probe.mkdir()
    try:
        return (directory / "caseprobe").exists()
    finally:
        probe.rmdir()


class LetterCase(CommandFixture):
    """Where the filesystem folds letter case, another spelling names the same path."""

    def setUp(self):
        super().setUp()
        if not folds_letter_case(self.tmp):
            self.skipTest("this filesystem distinguishes letter case")
        (self.home / ".claude").mkdir()

    def test_a_protected_path_spelled_in_another_case_is_refused_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".CLAUDE"))
                self.assert_refused(result, "may not mount", "~/.claude")

    def test_a_data_dir_spelled_in_another_case_is_refused(self):
        data = self.data["claude-dev"]
        other_spelling = data.parent / data.name.upper()
        result = self.access("opencode-dev", "--ro", str(other_spelling))
        self.assert_refused(result, "the data directory of claude-dev")

    def test_a_project_entered_in_another_case_is_still_the_protected_path(self):
        # A shell hands its own spelling of the directory down as PWD.
        typed = self.home / ".CLAUDE"
        result = self.access("claude-dev", cwd=typed, env=self.env(PWD=str(typed)))
        self.assert_refused(result, "not inside ~/.claude")

    def test_a_protected_file_spelled_in_another_case_is_refused_writable(self):
        (self.home / ".claude.json").write_text("{}")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".CLAUDE.JSON"))
                self.assert_refused(result, "may not mount", "~/.claude.json")

    def test_a_file_is_listed_by_the_name_its_directory_holds(self):
        (self.tmp / "Notes.txt").write_text("x\n")
        result = self.access("claude-dev", "--ro", str(self.tmp / "NOTES.TXT"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Notes.txt", result.stdout)
        self.assertNotIn("NOTES.TXT", result.stdout)


class ConfigFile(CommandFixture):
    """Claude Code's own config file decides how it runs on the host, like its config directory."""

    def test_no_command_mounts_it_writable(self):
        (self.home / ".claude.json").write_text("{}")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".claude.json"))
                self.assert_refused(result, "may not mount", "~/.claude.json")


class SameFile(CommandFixture):
    """A fence compares the file itself, since a spelling is not the only name a file has."""

    def setUp(self):
        super().setUp()
        self.config_file = self.home / ".claude.json"
        self.config_file.write_text("{}")

    def test_a_hard_link_to_the_protected_file_is_refused_writable(self):
        alias = self.tmp / "alias.json"
        os.link(self.config_file, alias)
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(alias))
                self.assert_refused(result, "may not mount", "~/.claude.json")

    def test_a_hard_link_to_the_protected_file_is_shareable_read_only(self):
        alias = self.tmp / "alias.json"
        os.link(self.config_file, alias)
        result = self.access("claude-dev", "--ro", str(alias))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_spelling_the_filesystem_folds_beyond_letter_case_is_refused_writable(
        self,
    ):
        folded = self.home / FOLDED_CONFIG_NAME
        if not folded.exists():
            self.skipTest("this filesystem does not fold the long s onto s")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(folded))
                self.assert_refused(result, "may not mount", "~/.claude.json")


class StateRootParents(CommandFixture):
    """A state root's parent directory is the session's own tmpfs; no mount lands on it."""

    def test_a_mount_at_a_nested_roots_parent_is_refused(self):
        cache = self.home / ".cache"
        cache.mkdir()
        result = self.access("opencode-dev", "--rw", str(cache))
        self.assert_refused(result, "may not mount", "own directories under it")

    def test_a_tool_without_a_nested_root_takes_the_same_mount(self):
        cache = self.home / ".cache"
        cache.mkdir()
        result = self.access("claude-dev", "--rw", str(cache))
        self.assertEqual(result.returncode, 0, result.stderr)


class TakenDestinations(CommandFixture):
    """A path the session already mounts takes no second mount."""

    def test_the_project_directory_is_refused_read_only(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--ro", ".")
                self.assert_refused(
                    result, "may not mount", str(self.project), "already mounts"
                )

    def test_one_path_given_read_only_and_writable_is_refused(self):
        shared = self.tmp / "shared"
        shared.mkdir()
        result = self.access("claude-dev", "--ro", str(shared), "--rw", str(shared))
        self.assert_refused(result, "may not mount", str(shared), "already mounts")

    def test_an_escape_character_in_a_refused_path_is_printed_as_a_question_mark(
        self,
    ):
        shared = self.tmp / "sha\x1b[2Jred"
        shared.mkdir()
        result = self.access("claude-dev", "--ro", str(shared), "--rw", str(shared))
        self.assert_refused(result, "may not mount", "sha?[2Jred", "already mounts")
        self.assertNotIn("\x1b", result.stderr)

    def test_a_two_byte_letter_in_a_refused_path_is_printed_as_written(self):
        shared = self.tmp / "M\u00fcller"
        shared.mkdir()
        result = self.access("claude-dev", "--ro", str(shared), "--rw", str(shared))
        self.assert_refused(result, "may not mount", str(shared))

    def test_a_path_inside_the_project_is_still_a_mount(self):
        inside = self.project / "vendor"
        inside.mkdir()
        result = self.access("claude-dev", "--ro", str(inside))
        self.assertEqual(result.returncode, 0, result.stderr)


class SymlinkedConfigDirectory(CommandFixture):
    """Dotfile managers link ~/.config elsewhere; the fences read through the link."""

    def setUp(self):
        super().setUp()
        self.real = self.tmp / "real-config"
        for name in ("claude-dev", "opencode-dev", "vibe-dev", "opencode"):
            (self.real / name).mkdir(parents=True)
        (self.home / ".config").symlink_to(self.real)

    def env(self, **overrides: str) -> dict[str, str]:
        # Unrelocated: each tool's data dir is ~/.config/<command>, behind the link.
        env = super().env(**overrides)
        for command in COMMANDS:
            env.pop(command.upper().replace("-", "_") + "_HOME", None)
        return env

    def test_the_other_tools_data_dir_is_refused_through_the_link(self):
        for flag in ("--rw", "--ro"):
            with self.subTest(flag=flag):
                result = self.access(
                    "claude-dev", flag, str(self.home / ".config" / "opencode-dev")
                )
                self.assert_refused(result, "the data directory of opencode-dev")

    def test_a_protected_path_is_refused_through_the_link_for_both_tools(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(
                    command, "--rw", str(self.home / ".config" / "opencode")
                )
                self.assert_refused(result, "decides how opencode runs")

    def test_a_project_inside_the_real_directory_is_refused(self):
        result = self.access("claude-dev", cwd=self.real / "opencode-dev")
        self.assert_refused(result, "not inside")


class ProtectedPaths(CommandFixture):
    """Every tool's host config is shareable read-only and never writable, from either tool."""

    def setUp(self):
        super().setUp()
        self.claude = self.home / ".claude"
        self.opencode_config = self.home / ".config" / "opencode"
        self.vibe = self.home / ".vibe"
        self.agents = self.home / ".agents"
        self.paths = [
            self.claude,
            self.opencode_config,
            self.home / ".local" / "share" / "opencode",
            self.home / ".local" / "state" / "opencode",
            self.home / ".cache" / "opencode",
            self.vibe,
            self.agents,
        ]
        for path in self.paths:
            path.mkdir(parents=True)

    def test_each_is_refused_as_a_writable_mount_by_both_tools(self):
        for command in COMMANDS:
            for path in self.paths:
                with self.subTest(command=command, path=path.name):
                    self.assert_refused(
                        self.access(command, "--rw", str(path)), "decides how"
                    )

    def test_a_writable_parent_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".config"))
                self.assert_refused(result, "it contains", "decides how opencode runs")

    def own(self, command: str, path: pathlib.Path) -> bool:
        return str(path.relative_to(self.home)) in OWN_ROOTS[command]

    def test_each_is_shareable_read_only_by_a_tool_that_keeps_no_state_there(self):
        for command in COMMANDS:
            for path in self.paths:
                if self.own(command, path):
                    continue
                with self.subTest(command=command, path=path.name):
                    self.assertEqual(
                        self.access(command, "--ro", str(path)).returncode, 0
                    )

    def test_a_tools_own_state_root_is_refused_read_only_by_name(self):
        # The shadow already sits at that path, so the engine would be handed
        # two mounts at one destination.
        for command in COMMANDS:
            for path in self.paths:
                if not self.own(command, path):
                    continue
                with self.subTest(command=command, path=path.name):
                    result = self.access(command, "--ro", str(path))
                    self.assert_refused(
                        result, "may not mount", str(path), "private shadow"
                    )

    def test_the_refusal_names_the_tool_whose_config_it_is(self):
        result = self.access("claude-dev", "--rw", str(self.opencode_config))
        self.assert_refused(result, "~/.config/opencode decides how opencode runs")
        result = self.access("opencode-dev", "--rw", str(self.claude))
        self.assert_refused(result, "~/.claude decides how opencode runs")
        result = self.access("claude-dev", "--rw", str(self.vibe))
        self.assert_refused(result, "~/.vibe decides how vibe runs")
        # ~/.agents is no tool's own directory: vibe reads its skills from it.
        result = self.access("opencode-dev", "--rw", str(self.agents))
        self.assert_refused(result, "~/.agents decides how vibe runs")


class HostRunCode(CommandFixture):
    """What runs on the host is never writable from a session."""

    def setUp(self):
        super().setUp()
        (self.home / ".local" / "bin").mkdir(parents=True)

    def test_the_installed_commands_cannot_be_mounted_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".local" / "bin"))
                self.assert_refused(result, f"~/.local/bin {HOLDS_COMMANDS}")

    def test_a_writable_parent_of_the_installed_commands_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(self.home / ".local"))
                self.assert_refused(result, "it contains", HOLDS_COMMANDS)

    def test_the_installed_commands_are_shareable_read_only(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--ro", str(self.home / ".local" / "bin"))
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_checkout_the_engine_runs_from_cannot_be_mounted_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.access(command, "--rw", str(TOOLS_DIR))
                self.assert_refused(result, "engine and modules run on the host")
                result = self.access(command, "--rw", str(TOOLS_DIR.parent))
                self.assert_refused(result, "it contains")

    def test_a_checkout_the_engine_runs_from_is_shareable_read_only(self):
        result = self.access("claude-dev", "--ro", str(TOOLS_DIR))
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
