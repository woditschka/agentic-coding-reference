#!/usr/bin/env python3
"""Tests for agent_dev: the verbs, how they bind a tool's profile to the policy file, and the refusals."""

import contextlib
import io
import json
import os
import pathlib
import stat
import subprocess
import sys
import tomllib
import unittest
from collections.abc import Callable

import agent_dev as cli
import agent_dev_config as c
import agent_dev_profiles as p

from tests.support import (
    A_LOGIN,
    ANOTHER_LOGIN,
    SOME_DOMAIN,
    SOME_MODEL_TAG,
    SOME_SUBNET,
    SOME_V6_SUBNET,
    SWAP_STEPS,
    TOOLS_DIR,
    Swap,
    a_folder,
    happened,
)

# A verb answers in well under a second; the limit turns a hang into a failure.
VERB_TIMEOUT_S = 20

OTHER_HOST = "example.org"
# A domain entry that covers Claude Code's host, api.anthropic.com.
VENDOR_DOMAIN = ".anthropic.com"
SOME_EXTRA_DOMAIN = "extra.example.com"
SOME_GATEWAY = "host.docker.internal"
UNKNOWN_TOOL = "nonesuch"
URL_NOT_A_DOMAIN = "https://extra.example.com"
# Well under the login file's size bound, and too deep for the JSON reader.
DEEPLY_NESTED_JSON = '{"a":' + "[" * 200_000 + "]" * 200_000 + "}"
BASIC_POLICY = f'[egress]\nallow = ["{SOME_DOMAIN}"]\n'
EMPTY_ALLOW_POLICY = "[egress]\nallow = []\n"
OW_POLICY = (
    BASIC_POLICY
    + '[open-weight]\npeer = "host"\n[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
)
# Two names on one target, the lower tier written first: alphabetical order
# and file order both put haiku ahead of opus, and the tier order does not.
TWO_TIERS_ONE_TARGET_POLICY = (
    BASIC_POLICY
    + '[open-weight]\nmodel = "claude-opus-5-6"\n[open-weight.models]\n'
    + f'"claude-haiku-4-5" = "{SOME_MODEL_TAG}"\n"claude-opus-5-6" = "{SOME_MODEL_TAG}"\n'
)
ALLOW_LIST_RULE = "http_access allow session allowed"
OPEN_MODE_RULE = "http_access allow session"
BAD_TOML = "this is = = not toml"


def run_cli(*argv: str) -> tuple[int, str, str]:
    """Run one verb in process, returning its status, stdout and stderr."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = cli.main(list(argv))
    return status, out.getvalue(), err.getvalue()


def claude(*argv: str) -> tuple[int, str, str]:
    return run_cli("--tool", "claude", *argv)


def a_policy(folder: pathlib.Path, text: str) -> str:
    """Write a policy file into the folder and return its path as an argument."""
    path = folder / "policy.toml"
    path.write_text(text)
    return str(path)


class Profile(unittest.TestCase):
    def test_the_profile_verb_prints_the_shell_view_and_needs_no_config(self):
        status, out, _ = claude("profile")
        self.assertEqual(status, 0)
        self.assertEqual(out, p.shell_profile(p.CLAUDE))


class RenameOnto(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def test_the_file_replaces_a_link_at_the_target_and_not_what_it_names(self):
        source, target, named = (self.folder / n for n in ("new", "link", "named"))
        source.write_text("new")
        named.write_text("kept")
        target.symlink_to(named)
        status, _, _ = claude("rename-onto", str(source), str(target))
        self.assertEqual(status, 0)
        self.assertFalse(target.is_symlink())
        self.assertEqual(target.read_text(), "new")
        self.assertEqual(named.read_text(), "kept")
        self.assertFalse(source.exists())

    def test_a_directory_at_the_target_is_refused_in_one_line(self):
        source, target = self.folder / "new", self.folder / "a-directory"
        source.write_text("new")
        target.mkdir()
        status, _, err = claude("rename-onto", str(source), str(target))
        self.assertEqual(status, 1)
        self.assertEqual(len(err.splitlines()), 1)
        self.assertEqual(list(target.iterdir()), [])
        self.assertTrue(source.exists())


class SessionSettings(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def test_the_verb_prints_the_profiles_document(self):
        status, out, _ = claude("session-settings", a_policy(self.folder, BASIC_POLICY))
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(out), p.SANDBOX_OFF)

    def test_ow_without_a_table_is_refused_with_the_commands_name(self):
        status, out, err = claude(
            "session-settings", a_policy(self.folder, BASIC_POLICY), "--ow"
        )
        self.assertEqual(status, 1)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith(f"{p.CLAUDE.command}: "), err)


class SquidConf(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def conf(self, policy: str, *extra: str) -> tuple[int, str, str]:
        return claude(
            "squid-conf", a_policy(self.folder, policy), "--subnet", SOME_SUBNET, *extra
        )

    def test_each_given_subnet_lands_in_the_client_acl(self):
        _, out, _ = self.conf(BASIC_POLICY, "--subnet", SOME_V6_SUBNET)
        self.assertIn(f"acl session src {SOME_SUBNET} {SOME_V6_SUBNET}\n", out)

    def test_the_proxy_is_named_for_the_command_by_default(self):
        _, out, _ = self.conf(BASIC_POLICY)
        self.assertIn(f"visible_hostname {p.CLAUDE.command}-proxy", out)
        self.assertIn(f"# generated by {p.CLAUDE.command} for {p.CLAUDE.command}", out)
        self.assertIn(f'"/etc/{p.CLAUDE.command}/allowlist.txt"', out)

    def test_an_explicit_label_names_the_session(self):
        _, out, _ = self.conf(BASIC_POLICY, "--label", "claude-dev-7-8")
        self.assertIn("for claude-dev-7-8", out)

    def test_an_empty_allow_list_names_the_profiles_mandatory_host(self):
        status, _, err = self.conf(EMPTY_ALLOW_POLICY)
        self.assertEqual(status, 1)
        self.assertIn(p.CLAUDE.mandatory_host, err)

    def test_the_reverse_port_admits_the_profiles_path_shape(self):
        status, out, err = self.conf(OW_POLICY, "--ow", "--host-gateway", SOME_GATEWAY)
        self.assertEqual(status, 0, err)
        self.assertIn(
            f"acl ow_paths urlpath_regex {p.CLAUDE.inference_path_regex}", out
        )

    def test_a_per_run_mode_overrides_the_files(self):
        # The file's mode is the default; --open-egress applies to one launch.
        status, out, err = self.conf(BASIC_POLICY, "--mode", "open")
        self.assertEqual(status, 0, err)
        self.assertIn(OPEN_MODE_RULE, out.splitlines())
        self.assertNotIn(ALLOW_LIST_RULE, out.splitlines())

    def test_the_per_run_allow_entries_reach_the_allow_list_verb_last(self):
        status, out, _ = claude(
            "allowlist",
            a_policy(self.folder, BASIC_POLICY),
            "--allow",
            SOME_EXTRA_DOMAIN,
        )
        self.assertEqual(status, 0)
        self.assertEqual(out.splitlines(), [SOME_DOMAIN, SOME_EXTRA_DOMAIN])

    def test_a_host_a_per_run_domain_covers_leaves_the_allow_list(self):
        # squid refuses a host listed beside a domain entry that covers it.
        status, out, _ = claude(
            "allowlist",
            a_policy(self.folder, BASIC_POLICY),
            "--allow",
            f".{SOME_DOMAIN}",
        )
        self.assertEqual(status, 0)
        self.assertEqual(out.splitlines(), [f".{SOME_DOMAIN}"])


class VendorHostWarning(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def allowlist(self, allowed: str, *flags: str) -> str:
        """Return what the allow-list verb reports for a policy of one entry."""
        policy = a_policy(self.folder, f'[egress]\nallow = ["{allowed}"]\n')
        _, _, err = claude("allowlist", policy, *flags)
        return err

    def test_a_list_without_the_vendors_host_is_warned_about_by_name(self):
        self.assertIn(
            f"{p.CLAUDE.mandatory_host} is not on the allow-list",
            self.allowlist(OTHER_HOST),
        )

    def test_a_domain_entry_that_covers_the_vendors_host_is_enough(self):
        self.assertEqual(self.allowlist(VENDOR_DOMAIN), "")

    def test_an_open_weight_session_needs_no_vendor_host(self):
        self.assertEqual(self.allowlist(OTHER_HOST, "--ow"), "")


class Settings(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def test_the_settings_verb_is_the_engines_shell_view(self):
        status, out, _ = claude("settings", a_policy(self.folder, BASIC_POLICY))
        self.assertEqual(status, 0)
        self.assertIn(f"PROXY_PORT={c.PROXY_PORT}", out.splitlines())

    def test_names_sharing_a_target_list_in_the_profiles_tier_order(self):
        _, out, _ = claude(
            "settings", a_policy(self.folder, TWO_TIERS_ONE_TARGET_POLICY)
        )
        self.assertIn(
            f"OW_TARGET={SOME_MODEL_TAG} <- claude-opus-5-6 (session), claude-haiku-4-5",
            out.splitlines(),
        )


class Refusals(unittest.TestCase):
    def setUp(self):
        self.folder = a_folder(self)

    def test_a_telemetry_table_is_refused_for_opencode_and_read_for_claude(self):
        path = a_policy(self.folder, BASIC_POLICY + "[telemetry]\nenabled = true\n")
        status, _, err = run_cli("--tool", "opencode", "settings", path)
        self.assertEqual(status, 1)
        self.assertTrue(err.startswith("opencode-dev: "), err)
        self.assertIn("[telemetry]", err)
        status, out, _ = claude("settings", path)
        self.assertEqual(status, 0)
        self.assertIn("TELEMETRY=1", out.splitlines())

    def test_a_telemetry_table_is_read_for_a_tool_that_declares_it_in_its_settings(
        self,
    ):
        # Codex has no telemetry variable, so the env declaration alone would
        # make the reader refuse the table that lifts the settings keys.
        path = a_policy(self.folder, BASIC_POLICY + "[telemetry]\nenabled = true\n")
        status, out, err = run_cli("--tool", "codex", "session-settings", path)
        self.assertEqual(status, 0, err)
        self.assertNotIn("analytics", tomllib.loads(out))

    def test_an_open_weight_table_is_refused_for_a_tool_with_no_request_shape(self):
        # The table would validate and read as policy while --ow stays refused.
        path = a_policy(self.folder, OW_POLICY)
        status, out, err = run_cli("--tool", "codex", "settings", path)
        self.assertEqual(status, 1)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith(f"{p.CODEX.command}: {path} has an "), err)
        self.assertIn("[open-weight]", err)
        self.assertEqual(claude("settings", path)[0], 0)

    def test_an_unknown_tool_is_refused_before_anything_is_read(self):
        status, out, err = run_cli("--tool", UNKNOWN_TOOL, "profile")
        self.assertEqual(status, 1)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("agent-dev: "), err)
        self.assertIn(UNKNOWN_TOOL, err)

    def test_a_config_that_will_not_parse_is_refused_naming_the_file(self):
        path = a_policy(self.folder, BAD_TOML)
        status, _, err = claude("settings", path)
        self.assertEqual(status, 1)
        self.assertIn(path, err)

    def test_an_allow_list_that_names_no_host_is_refused_before_a_plan_is_printed(
        self,
    ):
        # The launcher's access verb reads the list and never renders the rules.
        status, out, err = claude(
            "allowlist", a_policy(self.folder, EMPTY_ALLOW_POLICY)
        )
        self.assertEqual(status, 1)
        self.assertEqual(out, "")
        self.assertIn(p.CLAUDE.mandatory_host, err)

    def test_a_per_run_allow_entry_that_is_not_a_domain_is_refused_naming_the_flag(
        self,
    ):
        # squid ignores a malformed entry, which would then read as allowed.
        status, out, err = claude(
            "allowlist",
            a_policy(self.folder, BASIC_POLICY),
            "--allow",
            URL_NOT_A_DOMAIN,
        )
        self.assertEqual(status, 1)
        self.assertEqual(out, "")
        self.assertIn("--allow", err)
        self.assertIn(URL_NOT_A_DOMAIN, err)


class Logins:
    """The login held for every project, the project's own place for one, and a file no launch may touch."""

    def __init__(self, folder: pathlib.Path) -> None:
        self.shared = folder / "auth" / "auth.json"
        self.link = folder / "shadow" / "auth.json"
        self.outside = folder / "outside.json"
        self.shared.parent.mkdir()
        self.link.parent.mkdir()
        self.outside.write_text(ANOTHER_LOGIN)

    def at_the_start(self) -> list[str]:
        return cli.link_login(self.shared, self.link, "start")

    def at_the_exit(self) -> list[str]:
        return cli.link_login(self.shared, self.link, "exit")

    def in_a_session(self) -> "Logins":
        """Hold one login for every project, reached through the project's link."""
        self.shared.write_text(A_LOGIN)
        self.link.symlink_to(self.shared)
        return self

    def written_in_place_of_the_link(self, text: str) -> None:
        self.link.unlink()
        self.link.write_text(text)


HOST_FOLDER_MODE = 0o750
READ_AND_ENTER_ONLY = 0o500
SOME_HOST_CONTENT = "the operator's own"


def nest_directories(top: pathlib.Path, depth: int) -> None:
    """Build directories inside each other until no path can name the deepest."""
    top.mkdir()
    inside = os.open(top, os.O_RDONLY)
    for _ in range(depth):
        os.mkdir("d" * 200, dir_fd=inside)
        deeper = os.open("d" * 200, os.O_RDONLY, dir_fd=inside)
        os.close(inside)
        inside = deeper
    os.close(inside)


def some_logins(test: unittest.TestCase) -> Logins:
    return Logins(a_folder(test))


def shapes_that_are_no_login(outside: pathlib.Path) -> dict[str, Callable]:
    """Map each shape a session can leave to what writes it at a path."""
    return {
        "a link to a file outside": lambda path: path.symlink_to(outside),
        "a second name for a file": lambda path: path.hardlink_to(outside),
        "a directory": lambda path: path.mkdir(),
        "a file larger than the bound": lambda path: path.write_text(
            A_LOGIN + " " * cli.LOGIN_MAX_BYTES
        ),
        "text that is no JSON": lambda path: path.write_text("not json"),
        "a JSON list": lambda path: path.write_text("[1]"),
        "JSON nested too deeply": lambda path: path.write_text(DEEPLY_NESTED_JSON),
    }


SHAPES_THAT_ARE_NO_LOGIN = tuple(shapes_that_are_no_login(pathlib.Path()))


class LoginAtTheStart(unittest.TestCase):
    """Before the session: the project's path becomes a link to the one login."""

    def test_without_any_login_the_link_waits_for_the_first_one(self):
        logins = some_logins(self)

        self.assertEqual(logins.at_the_start(), [])

        self.assertEqual(logins.link.readlink(), logins.shared)
        self.assertFalse(logins.shared.exists())

    def test_a_projects_own_login_becomes_the_shared_one_when_none_exists(self):
        logins = some_logins(self)
        logins.link.write_text(A_LOGIN)

        self.assertEqual(logins.at_the_start(), ["adopted"])

        self.assertEqual(logins.shared.read_text(), A_LOGIN)
        self.assertEqual(stat.S_IMODE(logins.shared.stat().st_mode), 0o600)
        self.assertEqual(logins.link.readlink(), logins.shared)

    def test_a_stale_project_login_loses_to_the_shared_one(self):
        logins = some_logins(self)
        logins.shared.write_text(A_LOGIN)
        logins.link.write_text(ANOTHER_LOGIN)
        os.utime(logins.link, (0, 0))

        self.assertEqual(logins.at_the_start(), ["project-replaced"])

        self.assertEqual(logins.shared.read_text(), A_LOGIN)
        self.assertEqual(logins.link.readlink(), logins.shared)

    def test_a_newer_project_login_becomes_the_shared_one(self):
        # A launcher killed before its exit phase leaves the session's new
        # login in the shadow; discarding it would undo the sign-in.
        logins = some_logins(self)
        logins.shared.write_text(A_LOGIN)
        os.utime(logins.shared, (0, 0))
        logins.link.write_text(ANOTHER_LOGIN)

        self.assertEqual(logins.at_the_start(), ["project-newer"])

        self.assertEqual(logins.shared.read_text(), ANOTHER_LOGIN)
        self.assertEqual(logins.link.readlink(), logins.shared)

    def test_a_project_file_that_is_no_plain_login_is_replaced_by_the_link(self):
        for shape in SHAPES_THAT_ARE_NO_LOGIN:
            with self.subTest(shape=shape):
                logins = some_logins(self)
                logins.shared.write_text(A_LOGIN)
                shapes_that_are_no_login(logins.outside)[shape](logins.link)

                self.assertEqual(logins.at_the_start(), ["project-refused"])

                self.assertEqual(logins.link.readlink(), logins.shared)
                self.assertEqual(logins.shared.read_text(), A_LOGIN)
                self.assertEqual(logins.outside.read_text(), ANOTHER_LOGIN)

    def test_a_shared_file_that_is_no_plain_login_is_removed(self):
        for shape in SHAPES_THAT_ARE_NO_LOGIN:
            with self.subTest(shape=shape):
                logins = some_logins(self)
                shapes_that_are_no_login(logins.outside)[shape](logins.shared)

                self.assertEqual(logins.at_the_start(), ["shared-refused"])

                self.assertFalse(os.path.lexists(logins.shared))
                self.assertEqual(logins.outside.read_text(), ANOTHER_LOGIN)


class LoginAtTheExit(unittest.TestCase):
    """After the session: what it did to its login becomes the state of the one login."""

    def test_a_refresh_written_beside_the_shared_file_is_what_the_link_reads(self):
        # Codex replaces the link's target by a rename in the target's directory.
        logins = some_logins(self).in_a_session()
        refreshed = logins.shared.with_suffix(".new")
        refreshed.write_text(ANOTHER_LOGIN)
        refreshed.replace(logins.shared)

        self.assertEqual(logins.at_the_exit(), [])

        self.assertEqual(logins.link.read_text(), ANOTHER_LOGIN)

    def test_a_login_the_session_wrote_in_place_of_the_link_is_taken_over(self):
        # Sign-out then sign-in inside one session leaves a file, not a link.
        logins = some_logins(self).in_a_session()
        logins.written_in_place_of_the_link(ANOTHER_LOGIN)

        self.assertEqual(logins.at_the_exit(), ["returned"])

        self.assertEqual(logins.shared.read_text(), ANOTHER_LOGIN)
        self.assertEqual(stat.S_IMODE(logins.shared.stat().st_mode), 0o600)

    def test_a_sign_out_removes_the_login_held_for_every_project(self):
        # Codex removes the link and revokes the token, so the target is dead.
        logins = some_logins(self).in_a_session()
        logins.link.unlink()

        self.assertEqual(logins.at_the_exit(), ["signed-out"])

        self.assertFalse(logins.shared.exists())

    def test_a_second_session_closing_after_a_sign_out_keeps_a_login_made_since(self):
        logins = some_logins(self).in_a_session()
        logins.link.unlink()
        logins.at_the_exit()
        logins.shared.write_text(ANOTHER_LOGIN)

        self.assertEqual(logins.at_the_exit(), [])

        self.assertEqual(logins.shared.read_text(), ANOTHER_LOGIN)

    def test_a_sign_out_is_reported_from_a_folder_that_takes_no_link(self):
        logins = some_logins(self).in_a_session()
        logins.link.unlink()
        folder = logins.link.parent
        self.addCleanup(folder.chmod, 0o700)
        folder.chmod(READ_AND_ENTER_ONLY)

        self.assertEqual(logins.at_the_exit(), ["signed-out"])

    def test_a_project_folder_the_session_locked_is_no_sign_out(self):
        logins = some_logins(self).in_a_session()
        folder = logins.link.parent
        self.addCleanup(folder.chmod, 0o700)
        folder.chmod(0)

        with self.assertRaises(PermissionError):
            logins.at_the_exit()

        self.assertEqual(logins.shared.read_text(), A_LOGIN)

    def test_a_file_that_is_no_plain_login_is_removed_and_the_shared_one_kept(self):
        for shape in SHAPES_THAT_ARE_NO_LOGIN:
            with self.subTest(shape=shape):
                logins = some_logins(self).in_a_session()
                logins.link.unlink()
                shapes_that_are_no_login(logins.outside)[shape](logins.link)

                self.assertEqual(logins.at_the_exit(), ["project-refused"])

                self.assertTrue(logins.link.is_symlink())
                self.assertEqual(logins.shared.read_text(), A_LOGIN)
                self.assertEqual(logins.outside.read_text(), ANOTHER_LOGIN)

    def test_a_shared_file_that_is_no_plain_login_is_removed(self):
        # Every session writes the shared directory, so its content is untrusted.
        for shape in SHAPES_THAT_ARE_NO_LOGIN:
            with self.subTest(shape=shape):
                logins = some_logins(self).in_a_session()
                logins.shared.unlink()
                shapes_that_are_no_login(logins.outside)[shape](logins.shared)

                self.assertEqual(logins.at_the_exit(), ["shared-refused"])

                self.assertFalse(os.path.lexists(logins.shared))
                self.assertEqual(logins.outside.read_text(), ANOTHER_LOGIN)


class LoginPathInTheWay(unittest.TestCase):
    """What a session can leave at a login path to stop the next launch."""

    def verb(self, logins: Logins, phase: str) -> list[str]:
        return [
            "--tool",
            "codex",
            "login-link",
            "--phase",
            phase,
            str(logins.shared),
            str(logins.link),
        ]

    def assert_refused_in_time(self, logins: Logins, phase: str, event: str) -> None:
        # A subprocess with a time limit: an open that waited on a pipe's
        # writer would otherwise hang the suite instead of failing it.
        result = subprocess.run(
            [
                sys.executable,
                str(TOOLS_DIR / "agent_dev.py"),
                *self.verb(logins, phase),
            ],
            capture_output=True,
            text=True,
            timeout=VERB_TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split(), [event])

    def test_a_named_pipe_is_refused_without_waiting_for_a_writer(self):
        for phase in cli.LOGIN_PHASES:
            with self.subTest(phase=phase, path="the project's"):
                logins = some_logins(self)
                os.mkfifo(logins.link)
                self.assert_refused_in_time(logins, phase, "project-refused")
            with self.subTest(phase=phase, path="the shared one"):
                logins = some_logins(self).in_a_session()
                logins.shared.unlink()
                os.mkfifo(logins.shared)
                self.assert_refused_in_time(logins, phase, "shared-refused")

    def test_a_directory_is_removed_whatever_modes_it_holds(self):
        # A directory the launcher could not remove would end every later launch.
        for mode in (0o000, 0o500):
            with self.subTest(mode=oct(mode)):
                logins = some_logins(self)
                locked = logins.shared / "locked"
                (locked / "inner").mkdir(parents=True)
                (locked / "inner").chmod(mode)
                locked.chmod(mode)

                self.assertEqual(logins.at_the_start(), ["shared-refused"])

                self.assertFalse(logins.shared.exists())

    def test_a_link_to_a_folder_is_removed_and_the_folder_stays(self):
        for place in ("the login path", "inside a directory there"):
            with self.subTest(place=place):
                logins = some_logins(self)
                host_folder = a_folder(self)
                (host_folder / "kept").write_text(SOME_HOST_CONTENT)
                link = logins.shared
                if place != "the login path":
                    logins.shared.mkdir()
                    link = logins.shared / "link"
                link.symlink_to(host_folder)

                self.assertEqual(logins.at_the_start(), ["shared-refused"])

                self.assertFalse(logins.shared.is_symlink() or logins.shared.exists())
                self.assertEqual((host_folder / "kept").read_text(), SOME_HOST_CONTENT)

    def test_a_directory_nested_past_the_path_length_limit_is_removed(self):
        logins = some_logins(self)
        nest_directories(logins.shared, depth=30)

        self.assertEqual(logins.at_the_start(), ["shared-refused"])

        self.assertFalse(logins.shared.exists())

    def test_a_directory_swapped_for_a_link_during_the_removal_leaves_its_target_alone(
        self,
    ):
        # A session still running can change a directory at any moment, so the
        # swap is tried at each operation that names the directory.
        for swapped in ("the login path", "a directory in it"):
            reached = []
            for step in range(1, SWAP_STEPS + 1):
                with self.subTest(swapped=swapped, before_step=step):
                    logins = some_logins(self)
                    inside = logins.shared / "some-directory"
                    (inside / "inner").mkdir(parents=True)
                    inside.chmod(0)
                    directory = logins.shared if swapped == "the login path" else inside
                    host_folder = a_folder(self)
                    (host_folder / "kept").write_text(SOME_HOST_CONTENT)
                    host_folder.chmod(HOST_FOLDER_MODE)

                    if happened(
                        Swap(directory, host_folder, step), self.verb(logins, "start")
                    ):
                        reached.append(step)

                    self.assertEqual(
                        (host_folder / "kept").read_text(), SOME_HOST_CONTENT
                    )
                    self.assertEqual(
                        stat.S_IMODE(host_folder.stat().st_mode), HOST_FOLDER_MODE
                    )
            self.assertIn(1, reached)
            self.assertNotIn(SWAP_STEPS, reached, "a later step was never tried")

    def test_a_directory_that_cannot_be_removed_is_named_with_the_step(self):
        # A message without the path would leave every later launch refused
        # with nothing to act on.
        logins = some_logins(self)
        logins.shared.mkdir()
        original = cli._remove_tree
        self.addCleanup(setattr, cli, "_remove_tree", original)

        def refuse(_path: pathlib.Path) -> None:
            raise PermissionError(13, "Permission denied")

        cli._remove_tree = refuse
        status, _, err = run_cli(*self.verb(logins, "start"))
        self.assertEqual(status, 1)
        self.assertIn(str(logins.shared), err)
        self.assertIn("Close every other session of the tool, then", err)
        self.assertIn("rm -rf", err)


class ToolProjectKeyVerb(unittest.TestCase):
    """The tool's own project key is printed for a tool that keeps a project directory."""

    def test_the_claude_tool_prints_its_key(self):
        status, out, _ = run_cli("--tool", "claude", "tool-project-key", "/work/my.app")
        self.assertEqual((status, out), (0, "-work-my-app\n"))

    def test_a_tool_without_a_project_directory_is_refused(self):
        for tool in ("opencode", "vibe", "codex"):
            with self.subTest(tool=tool):
                status, out, err = run_cli("--tool", tool, "tool-project-key", "/w")
                self.assertNotEqual(status, 0)
                self.assertEqual(out, "")
                self.assertIn("keeps no directory per project", err)


if __name__ == "__main__":
    unittest.main()
