#!/usr/bin/env python3
"""Tests for the host fences: what a project or a mount may be, read through links and `..`."""

import itertools
import os
import pathlib
import subprocess
import unittest

from agent_dev_profiles import PROFILES

from tests.marks import parallel_safe
from tests.support import COMMANDS, TOOLS_DIR, a_command_world, assert_refused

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


class ProjectFences(unittest.TestCase):
    """The project mounts read-write, so one that is, or contains, a host-run path hands it over."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_a_project_containing_a_data_dir_is_refused_for_both_tools(self):
        self.commands.at_default_homes()
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(command, cwd=self.world.home / ".config")
                assert_refused(self, result, "does not contain")

    def test_a_project_inside_a_data_dir_is_refused_be_it_the_tools_own_or_anothers(
        self,
    ):
        for owner in ("claude-dev", "opencode-dev"):
            with self.subTest(owner=owner):
                result = self.commands.access(
                    "claude-dev", cwd=self.commands.data[owner]
                )
                assert_refused(self, result, "not inside")

    def test_a_project_that_is_or_contains_the_installed_commands_is_refused(self):
        bin_dir = self.world.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        for command in COMMANDS:
            with self.subTest(command=command):
                assert_refused(
                    self,
                    self.commands.access(command, cwd=bin_dir),
                    "not inside ~/.local/bin",
                )
                assert_refused(
                    self,
                    self.commands.access(command, cwd=self.world.home / ".local"),
                    "does not contain ~/.local/bin",
                )

    def test_the_filesystem_root_is_not_a_project(self):
        # bash 3.2 may put a here-document's temp file in the working
        # directory; where / is not writable the launcher stops before the guard.
        probe = subprocess.run(
            ["bash", "-c", "cat <<EOF >/dev/null\nx\nEOF"],
            cwd="/",
            env=self.commands.env(),
            capture_output=True,
            check=False,
        )
        if probe.returncode != 0 or probe.stderr:
            self.skipTest(
                "this environment cannot create here-document temp files in /"
            )
        for command in COMMANDS:
            with self.subTest(command=command):
                assert_refused(
                    self, self.commands.access(command, cwd="/"), "filesystem root"
                )

    def test_a_project_containing_only_absent_paths_is_accepted(self):
        # Nothing absent is handed over, so the containing rule asks for existence.
        parent = self.world.home / ".config"
        parent.mkdir()
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(
                    self.commands.access(command, cwd=parent).returncode, 0
                )


class DataDirFences(unittest.TestCase):
    """No session mounts any tool's data dir: it holds host-run code, the login and all state."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_the_other_tools_data_dir_is_refused_read_write_and_read_only(self):
        for command in COMMANDS:
            other = next(c for c in COMMANDS if c != command)
            (self.commands.data[other] / "auth").mkdir(exist_ok=True)
            for flag in ("--rw", "--ro"):
                for target in (
                    self.commands.data[other],
                    self.commands.data[other] / "auth",
                ):
                    with self.subTest(command=command, flag=flag, target=target.name):
                        assert_refused(
                            self,
                            self.commands.access(command, flag, str(target)),
                            f"the data directory of {other}",
                        )

    def test_a_path_containing_the_other_tools_data_dir_is_refused(self):
        result = self.commands.access("opencode-dev", "--ro", str(self.world.tmp))
        assert_refused(self, result, "it contains")

    def test_the_default_location_is_fenced_when_the_variable_points_elsewhere(self):
        default = self.world.home / ".config" / "opencode-dev"
        default.mkdir(parents=True)
        for target in (default, self.commands.data["opencode-dev"]):
            with self.subTest(target=target):
                assert_refused(
                    self,
                    self.commands.access("claude-dev", "--rw", str(target)),
                    "opencode-dev",
                )

    def test_the_default_location_is_fenced_when_no_variable_is_set(self):
        default = self.world.home / ".config" / "claude-dev"
        default.mkdir(parents=True)
        env = self.commands.env()
        del env["CLAUDE_DEV_HOME"]
        result = self.commands.access("opencode-dev", "--ro", str(default), env=env)
        assert_refused(self, result, "the data directory of claude-dev")

    def test_every_other_tools_data_dir_is_refused_not_only_the_first(self):
        for command in COMMANDS:
            for other in (c for c in COMMANDS if c != command):
                with self.subTest(command=command, other=other):
                    assert_refused(
                        self,
                        self.commands.access(
                            command, "--ro", str(self.commands.data[other])
                        ),
                        f"the data directory of {other}",
                    )


class ResolvedMounts(unittest.TestCase):
    """A fence reads physical paths: a link or a trailing `..` must not walk around it."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        self.commands.at_default_homes()
        (self.world.home / ".config" / "git").mkdir()

    def test_a_trailing_dot_dot_is_resolved_before_the_fence_reads_it(self):
        # ~/.config/git/.. is ~/.config, which contains both data dirs.
        for command in COMMANDS:
            for flag in ("--rw", "--ro"):
                with self.subTest(command=command, flag=flag):
                    result = self.commands.access(
                        command, flag, str(self.world.home / ".config/git/..")
                    )
                    assert_refused(self, result, "may not mount", "it contains")

    def test_a_link_as_the_last_component_is_followed(self):
        for command in COMMANDS:
            link = self.world.tmp / f"link-{command}"
            link.symlink_to(self.commands.data[command])
            for flag in ("--rw", "--ro"):
                with self.subTest(command=command, flag=flag):
                    assert_refused(
                        self,
                        self.commands.access(command, flag, str(link)),
                        "may not mount",
                    )

    def test_a_link_to_a_protected_host_path_is_followed(self):
        target = self.world.home / ".claude"
        target.mkdir()
        link = self.world.tmp / "claude-link"
        link.symlink_to(target)
        for command in COMMANDS:
            with self.subTest(command=command):
                assert_refused(
                    self,
                    self.commands.access(command, "--rw", str(link)),
                    "~/.claude decides how",
                )

    def test_a_link_to_the_installed_commands_is_followed(self):
        bin_dir = self.world.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        link = self.world.tmp / "bin-link"
        link.symlink_to(bin_dir)
        for command in COMMANDS:
            with self.subTest(command=command):
                assert_refused(
                    self,
                    self.commands.access(command, "--rw", str(link)),
                    HOLDS_COMMANDS,
                )

    def test_a_mount_that_passes_is_listed_by_its_physical_path(self):
        target = self.world.tmp / "assets"
        target.mkdir()
        link = self.world.tmp / "assets-link"
        link.symlink_to(target)
        result = self.commands.access("claude-dev", "--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ro  {target}", result.stdout)
        self.assertNotIn("assets-link", result.stdout)


class LinkedFile(unittest.TestCase):
    """A link to a file is seen where the link names it; the checks judge its target."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def link_to(self, target: pathlib.Path) -> pathlib.Path:
        link = self.world.tmp / "statusline.sh"
        link.symlink_to(target)
        return link

    def test_the_session_sees_the_file_at_the_links_own_path(self):
        real = self.world.tmp / "dotfiles" / "statusline-real.sh"
        real.parent.mkdir()
        real.write_text("#!/bin/sh\n")
        link = self.link_to(real)
        result = self.commands.access("claude-dev", "--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"ro  {link}", result.stdout)
        self.assertNotIn("statusline-real.sh", result.stdout)

    def test_a_link_into_a_data_dir_is_refused_by_its_target(self):
        inside = self.commands.data["claude-dev"] / "host-id"
        inside.write_text("x\n")
        link = self.link_to(inside)
        for command in COMMANDS:
            with self.subTest(command=command):
                assert_refused(
                    self,
                    self.commands.access(command, "--ro", str(link)),
                    "may not mount",
                )


def folds_letter_case(directory: pathlib.Path) -> bool:
    """Tell whether the filesystem holding a directory opens a name in another letter case."""
    probe = directory / "CaseProbe"
    probe.mkdir()
    try:
        return (directory / "caseprobe").exists()
    finally:
        probe.rmdir()


class LetterCasing(unittest.TestCase):
    """Where the filesystem folds letter case, another spelling names the same path."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        if not folds_letter_case(self.world.tmp):
            self.skipTest("this filesystem distinguishes letter case")
        (self.world.home / ".claude").mkdir()

    def test_a_protected_path_spelled_in_another_case_is_refused_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".CLAUDE")
                )
                assert_refused(self, result, "may not mount", "~/.claude")

    def test_a_data_dir_spelled_in_another_case_is_refused(self):
        data = self.commands.data["claude-dev"]
        other_spelling = data.parent / data.name.upper()
        result = self.commands.access("opencode-dev", "--ro", str(other_spelling))
        assert_refused(self, result, "the data directory of claude-dev")

    def test_a_project_entered_in_another_case_is_still_the_protected_path(self):
        # A shell hands its own spelling of the directory down as PWD.
        typed = self.world.home / ".CLAUDE"
        result = self.commands.access(
            "claude-dev", cwd=typed, env=self.commands.env(PWD=str(typed))
        )
        assert_refused(self, result, "not inside ~/.claude")

    def test_a_protected_file_spelled_in_another_case_is_refused_writable(self):
        (self.world.home / ".claude.json").write_text("{}")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".CLAUDE.JSON")
                )
                assert_refused(self, result, "may not mount", "~/.claude.json")

    def test_a_file_is_listed_by_the_name_its_directory_holds(self):
        (self.world.tmp / "Notes.txt").write_text("x\n")
        result = self.commands.access(
            "claude-dev", "--ro", str(self.world.tmp / "NOTES.TXT")
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Notes.txt", result.stdout)
        self.assertNotIn("NOTES.TXT", result.stdout)


class ConfigFile(unittest.TestCase):
    """Claude Code's own config file decides how it runs on the host, like its config directory."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_no_command_mounts_it_writable(self):
        (self.world.home / ".claude.json").write_text("{}")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".claude.json")
                )
                assert_refused(self, result, "may not mount", "~/.claude.json")


class SameFile(unittest.TestCase):
    """A fence compares the file itself, since a spelling is not the only name a file has."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        self.config_file = self.world.home / ".claude.json"
        self.config_file.write_text("{}")

    def test_a_hard_link_to_the_protected_file_is_refused_writable(self):
        alias = self.world.tmp / "alias.json"
        os.link(self.config_file, alias)
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(command, "--rw", str(alias))
                assert_refused(self, result, "may not mount", "~/.claude.json")

    def test_a_hard_link_to_the_protected_file_is_shareable_read_only(self):
        alias = self.world.tmp / "alias.json"
        os.link(self.config_file, alias)
        result = self.commands.access("claude-dev", "--ro", str(alias))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_spelling_the_filesystem_folds_beyond_letter_case_is_refused_writable(
        self,
    ):
        folded = self.world.home / FOLDED_CONFIG_NAME
        if not folded.exists():
            self.skipTest("this filesystem does not fold the long s onto s")
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(command, "--rw", str(folded))
                assert_refused(self, result, "may not mount", "~/.claude.json")


class StateRootParents(unittest.TestCase):
    """A state root's parent directory is the session's own tmpfs; no mount lands on it."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_a_mount_at_a_nested_roots_parent_is_refused(self):
        cache = self.world.home / ".cache"
        cache.mkdir()
        result = self.commands.access("opencode-dev", "--rw", str(cache))
        assert_refused(self, result, "may not mount", "own directories under it")

    def test_a_tool_without_a_nested_root_takes_the_same_mount(self):
        cache = self.world.home / ".cache"
        cache.mkdir()
        result = self.commands.access("claude-dev", "--rw", str(cache))
        self.assertEqual(result.returncode, 0, result.stderr)


class TakenDestinations(unittest.TestCase):
    """A path the session already mounts takes no second mount."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)

    def test_the_project_directory_is_refused_read_only(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(command, "--ro", ".")
                assert_refused(
                    self,
                    result,
                    "may not mount",
                    str(self.world.project),
                    "already mounts",
                )

    def test_one_path_given_read_only_and_writable_is_refused(self):
        shared = self.world.tmp / "shared"
        shared.mkdir()
        result = self.commands.access(
            "claude-dev", "--ro", str(shared), "--rw", str(shared)
        )
        assert_refused(self, result, "may not mount", str(shared), "already mounts")

    def test_an_escape_character_in_a_refused_path_is_printed_as_a_question_mark(
        self,
    ):
        shared = self.world.tmp / "sha\x1b[2Jred"
        shared.mkdir()
        result = self.commands.access(
            "claude-dev", "--ro", str(shared), "--rw", str(shared)
        )
        assert_refused(self, result, "may not mount", "sha?[2Jred", "already mounts")
        self.assertNotIn("\x1b", result.stderr)

    def test_a_two_byte_letter_in_a_refused_path_is_printed_as_written(self):
        shared = self.world.tmp / "M\u00fcller"
        shared.mkdir()
        result = self.commands.access(
            "claude-dev", "--ro", str(shared), "--rw", str(shared)
        )
        assert_refused(self, result, "may not mount", str(shared))

    def test_a_path_inside_the_project_is_still_a_mount(self):
        inside = self.world.project / "vendor"
        inside.mkdir()
        result = self.commands.access("claude-dev", "--ro", str(inside))
        self.assertEqual(result.returncode, 0, result.stderr)


class SymlinkedConfigDirectory(unittest.TestCase):
    """Dotfile managers link ~/.config elsewhere; the fences read through the link."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        # Unrelocated: each tool's data dir is ~/.config/<command>, behind the link.
        self.commands.data.clear()
        self.real = self.world.tmp / "real-config"
        for name in ("claude-dev", "opencode-dev", "vibe-dev", "opencode"):
            (self.real / name).mkdir(parents=True)
        (self.world.home / ".config").symlink_to(self.real)

    def test_the_other_tools_data_dir_is_refused_through_the_link(self):
        for flag in ("--rw", "--ro"):
            with self.subTest(flag=flag):
                result = self.commands.access(
                    "claude-dev",
                    flag,
                    str(self.world.home / ".config" / "opencode-dev"),
                )
                assert_refused(self, result, "the data directory of opencode-dev")

    def test_a_protected_path_is_refused_through_the_link_for_both_tools(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".config" / "opencode")
                )
                assert_refused(self, result, "decides how opencode runs")

    def test_a_project_inside_the_real_directory_is_refused(self):
        result = self.commands.access("claude-dev", cwd=self.real / "opencode-dev")
        assert_refused(self, result, "not inside")


# The programs the commands and the engine name before and after PATH is cleaned.
HOST_PROGRAMS = ("bash", "dirname", "python3")


def plant_programs(folder: pathlib.Path, ran: pathlib.Path) -> None:
    """Put stand-ins for the host's programs into the folder; each records its start and fails."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in HOST_PROGRAMS:
        planted = folder / name
        planted.write_text(f"#!/bin/sh\n: > '{ran}'\nexit 1\n")
        planted.chmod(0o755)


def access_with_path_first(commands, *entries: str, flags: tuple[str, ...] = ()):
    """Run `claude-dev access` with the entries ahead of the host's own PATH."""
    env = commands.env()
    env["PATH"] = ":".join((*entries, env["PATH"]))
    return commands.access("claude-dev", *flags, env=env)


def assert_only_the_hosts_programs_ran(
    test: unittest.TestCase, result, ran: pathlib.Path
) -> None:
    test.assertEqual(result.returncode, 0, result.stderr)
    test.assertFalse(ran.exists(), "a planted program was started")


class HostPath(unittest.TestCase):
    """The launcher finds its programs through PATH, so no PATH folder may be the session's to write."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        self.ran = self.world.tmp / "a-planted-program-ran"
        self.venv = self.world.project / ".venv" / "bin"

    def test_a_folder_inside_the_project_is_left_out(self):
        plant_programs(self.venv, self.ran)

        result = access_with_path_first(self.commands, str(self.venv))

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_the_project_itself_is_left_out(self):
        plant_programs(self.world.project, self.ran)

        result = access_with_path_first(self.commands, str(self.world.project))

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_relative_and_an_empty_entry_are_left_out(self):
        plant_programs(self.world.project, self.ran)
        plant_programs(self.venv, self.ran)
        for entry in ("", ".venv/bin"):
            with self.subTest(entry=entry):
                result = access_with_path_first(self.commands, entry)
                assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_link_into_the_project_is_left_out(self):
        plant_programs(self.venv, self.ran)
        link = self.world.tmp / "tools"
        link.symlink_to(self.venv)

        result = access_with_path_first(self.commands, str(link))

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_link_out_of_the_project_is_left_out(self):
        elsewhere = self.world.tmp / "elsewhere"
        plant_programs(elsewhere, self.ran)
        self.venv.parent.mkdir()
        self.venv.symlink_to(elsewhere)

        result = access_with_path_first(self.commands, str(self.venv))

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_link_that_passes_through_the_project_is_left_out(self):
        elsewhere = self.world.tmp / "elsewhere"
        plant_programs(elsewhere, self.ran)
        self.venv.parent.mkdir()
        self.venv.symlink_to(elsewhere)
        link = self.world.tmp / "tools"
        link.symlink_to(self.venv)

        result = access_with_path_first(self.commands, str(link))

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_path_holding_project_folders_alone_still_finds_the_hosts_programs(self):
        plant_programs(self.venv, self.ran)
        env = self.commands.env()
        env["PATH"] = str(self.venv)

        result = self.commands.run(TOOLS_DIR / "claude-dev", "help", env=env)

        assert_only_the_hosts_programs_ran(self, result, self.ran)

    def test_a_writable_mount_the_path_leads_through_is_refused(self):
        shared = self.world.tmp / "shared"
        (shared / "bin").mkdir(parents=True)
        (shared / "bin" / "tool").write_text("")
        (shared / "current").symlink_to(self.world.stubs)
        (self.world.tmp / "by-two-links").symlink_to(shared / "current")
        refused = {
            "the mount holds a PATH folder": (shared / "bin", shared),
            "the mount is a PATH folder": (shared / "bin", shared / "bin"),
            "the mount is a file in a PATH folder": (
                shared / "bin",
                shared / "bin/tool",
            ),
            "the mount holds a link the PATH names": (shared / "current", shared),
            "the mount holds a link a PATH link names": (
                self.world.tmp / "by-two-links",
                shared,
            ),
        }
        for name, (entry, mounted) in refused.items():
            with self.subTest(name=name):
                result = access_with_path_first(
                    self.commands, str(entry), flags=("--rw", str(mounted))
                )
                assert_refused(self, result, "no session was started", "the PATH")

    def test_a_read_only_mount_holding_a_path_folder_is_accepted(self):
        shared = self.world.tmp / "shared"
        (shared / "bin").mkdir(parents=True)

        result = access_with_path_first(
            self.commands, str(shared / "bin"), flags=("--ro", str(shared))
        )

        self.assertEqual(result.returncode, 0, result.stderr)


class ProtectedPaths(unittest.TestCase):
    """Every tool's host config is shareable read-only and never writable, from any command."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        self.claude = self.world.home / ".claude"
        self.opencode_config = self.world.home / ".config" / "opencode"
        self.vibe = self.world.home / ".vibe"
        self.agents = self.world.home / ".agents"
        self.codex = self.world.home / ".codex"
        self.paths = [
            self.claude,
            self.opencode_config,
            self.world.home / ".local" / "share" / "opencode",
            self.world.home / ".local" / "state" / "opencode",
            self.world.home / ".cache" / "opencode",
            self.vibe,
            self.agents,
            self.codex,
        ]
        for path in self.paths:
            (path / "inside").mkdir(parents=True)

    def each_path_with_a_command(self) -> list[tuple[str, pathlib.Path]]:
        # The engine has one rule for every tool, and each tool's list of paths
        # is held by the profile tests, so one command per path is enough.
        return list(zip(itertools.cycle(COMMANDS), self.paths, strict=False))

    def test_each_is_refused_as_a_writable_mount_with_what_it_holds(self):
        for command, path in self.each_path_with_a_command():
            for mounted in (path, path / "inside"):
                with self.subTest(command=command, mounted=str(mounted)):
                    result = self.commands.access(command, "--rw", str(mounted))
                    assert_refused(self, result, "decides how")

    def test_each_is_refused_as_a_project_with_what_it_holds(self):
        for command, path in self.each_path_with_a_command():
            for project in (path, path / "inside"):
                with self.subTest(command=command, project=str(project)):
                    result = self.commands.access(command, cwd=project)
                    assert_refused(
                        self,
                        result,
                        f"not inside ~/{path.relative_to(self.world.home)}",
                    )

    def test_a_writable_parent_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".config")
                )
                assert_refused(self, result, "it contains", "decides how opencode runs")

    def own(self, command: str, path: pathlib.Path) -> bool:
        return str(path.relative_to(self.world.home)) in OWN_ROOTS[command]

    def test_each_is_shareable_read_only_by_a_tool_that_keeps_no_state_there(self):
        for command in COMMANDS:
            for path in self.paths:
                if self.own(command, path):
                    continue
                with self.subTest(command=command, path=path.name):
                    self.assertEqual(
                        self.commands.access(command, "--ro", str(path)).returncode, 0
                    )

    def test_a_tools_own_state_root_is_refused_read_only_by_name(self):
        # The shadow already sits at that path, so the engine would be handed
        # two mounts at one destination.
        for command in COMMANDS:
            for path in self.paths:
                if not self.own(command, path):
                    continue
                with self.subTest(command=command, path=path.name):
                    result = self.commands.access(command, "--ro", str(path))
                    assert_refused(
                        self, result, "may not mount", str(path), "private shadow"
                    )

    def test_the_refusal_names_the_tool_whose_config_it_is(self):
        result = self.commands.access("claude-dev", "--rw", str(self.opencode_config))
        assert_refused(self, result, "~/.config/opencode decides how opencode runs")
        result = self.commands.access("opencode-dev", "--rw", str(self.claude))
        assert_refused(self, result, "~/.claude decides how opencode runs")
        result = self.commands.access("claude-dev", "--rw", str(self.vibe))
        assert_refused(self, result, "~/.vibe decides how vibe runs")
        # ~/.agents is no tool's own directory: vibe reads its skills from it.
        result = self.commands.access("opencode-dev", "--rw", str(self.agents))
        assert_refused(self, result, "~/.agents decides how vibe runs")


class HostRunCode(unittest.TestCase):
    """What runs on the host is never writable from a session."""

    def setUp(self):
        self.world, self.commands = a_command_world(self)
        (self.world.home / ".local" / "bin").mkdir(parents=True)

    def test_the_installed_commands_cannot_be_mounted_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".local" / "bin")
                )
                assert_refused(self, result, f"~/.local/bin {HOLDS_COMMANDS}")

    def test_a_writable_parent_of_the_installed_commands_is_refused(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--rw", str(self.world.home / ".local")
                )
                assert_refused(self, result, "it contains", HOLDS_COMMANDS)

    def test_the_installed_commands_are_shareable_read_only(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(
                    command, "--ro", str(self.world.home / ".local" / "bin")
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_checkout_the_engine_runs_from_cannot_be_mounted_writable(self):
        for command in COMMANDS:
            with self.subTest(command=command):
                result = self.commands.access(command, "--rw", str(TOOLS_DIR))
                assert_refused(self, result, "engine and modules run on the host")
                result = self.commands.access(command, "--rw", str(TOOLS_DIR.parent))
                assert_refused(self, result, "it contains")

    def test_a_checkout_the_engine_runs_from_is_shareable_read_only(self):
        result = self.commands.access("claude-dev", "--ro", str(TOOLS_DIR))
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
