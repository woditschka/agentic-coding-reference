#!/usr/bin/env python3
"""Tests for the codex-dev command through the shipped scripts: the plan, the refusals and the launch."""

import os
import pathlib
import re
import tomllib
import unittest

import agent_dev_config as c
import agent_dev_profiles as p
from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe
from tests.support import (
    TOOLS_DIR,
    Tool,
    World,
    a_tool_world,
    assert_refused,
    mount_rows,
    write_executable,
)

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

COMMAND = "codex-dev"
POLICY = TOOLS_DIR / "codex-dev.toml"
SETTINGS_ROW = "/etc/codex/config.toml"
A_LOGIN = '{"tokens": {"refresh_token": "first-login-value"}}'
ANOTHER_LOGIN = '{"tokens": {"refresh_token": "second-login-value"}}'
REFUSED = "not a regular JSON file of at most 1 MiB"
DISCARDED = "private shadow, discarded on exit"
SHARED_READ_ONLY = "shared from host - read only"
TELEMETRY_ON = re.sub(r"(?m)^enabled = false$", "enabled = true", POLICY.read_text())
OW_TABLE = (
    '\n[open-weight]\n[open-weight.models]\n"gpt-6.3-astra" = "qwen3-coder:30b"\n'
)
POLICY_WITHOUT_CHATGPT = '[egress]\nallow = ["auth.openai.com"]\n'
SOME_HOST_KEY = "sk-host-key-that-must-not-cross"
SANDBOX_DEFAULT = "--sandbox danger-full-access"
APPROVAL_DEFAULT = "--ask-for-approval on-request"
DEFAULT_POSTURE = f"{SANDBOX_DEFAULT} {APPROVAL_DEFAULT}"
# One argument list per spelling that chooses a sandbox mode.
SANDBOX_ARGUMENTS = (
    ("-s", "workspace-write"),
    ("-sread-only",),
    ("--sandbox", "read-only"),
    ("--sandbox=read-only",),
)
# One argument list per spelling that chooses an approval policy.
APPROVAL_ARGUMENTS = (
    ("-a", "never"),
    ("-anever",),
    ("--ask-for-approval", "never"),
    ("--ask-for-approval=never",),
)
# The flags that set the sandbox mode and the approval policy together.
BYPASS_FLAGS = (
    "--approve-for-me",
    "--not-so-yolo",
    "--dangerously-bypass-approvals-and-sandbox",
    "--yolo",
)


def settings_stub() -> str:
    """Accept every call, answer the subnet read, and keep the mounted settings file."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        # The file is discarded with the run directory, so keep a copy and its listing.
        # What the session would do to its files, when a test supplies it.
        'if [ "$1" = exec ] && [ -x "$DOCKER_LOG.act" ]; then "$DOCKER_LOG.act"; fi\n'
        'for a in "$@"; do case "$a" in */session-settings:*)\n'
        '  cp "${a%%:*}" "$DOCKER_LOG.settings"; ls -l "${a%%:*}" > "$DOCKER_LOG.listing";; esac; done\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


def a_codex_host(test: unittest.TestCase) -> tuple[World, Tool]:
    """Return a host with a Codex home: one shareable name, two written directories, a login and a session store."""
    world, tool = a_tool_world(test, COMMAND)
    codex = world.home / ".codex"
    (codex / "skills").mkdir(parents=True)
    (codex / "rules").mkdir()
    (codex / "sessions").mkdir()
    (codex / "AGENTS.md").write_text("rules")
    (codex / "auth.json").write_text("{}")
    (codex / "config.toml").write_text("")
    (world.home / ".agents" / "skills").mkdir(parents=True)
    return world, tool


def codex_shadow(world: World, tool: Tool) -> pathlib.Path:
    """Return the folder that stands for ~/.codex in a session of the world's project."""
    key = project_shadow_key(str(world.project))
    return tool.data / "state" / "codex-state" / key


class Plan(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = a_codex_host(self)

    def test_the_codex_home_is_a_private_shadow_for_this_project_alone(self):
        note = mount_rows(self.tool.access())["~/.codex"]
        self.assertTrue(note.startswith("private shadow <-"), note)
        self.assertTrue(
            note.endswith(project_shadow_key(str(self.world.project))), note
        )

    def test_the_agents_home_is_discarded_with_the_session(self):
        self.assertEqual(mount_rows(self.tool.access())["~/.agents"], DISCARDED)

    def test_host_config_is_shared_read_only_and_only_what_exists(self):
        table = mount_rows(self.tool.access())
        for path in ("~/.codex/AGENTS.md", "~/.agents/skills"):
            with self.subTest(path=path):
                self.assertEqual(table[path], SHARED_READ_ONLY)
        self.assertNotIn("~/.codex/themes", table)
        self.assertNotIn("~/.codex/hooks.json", table)

    def test_the_hosts_login_config_and_sessions_are_never_mounted(self):
        # A mounted auth.json would hand the host's login to the session, and
        # a refresh inside would replace the token the host holds.
        table = mount_rows(self.tool.access())
        for name in ("auth.json", "config.toml", "sessions"):
            with self.subTest(name=name):
                self.assertNotIn(f"~/.codex/{name}", table)

    def test_the_settings_document_is_planned_as_a_read_only_mount(self):
        # Without the row, `access` would hide the one mount outside the home.
        result = self.tool.access()
        self.assertIn(SETTINGS_ROW, mount_rows(result))
        self.assertIn(
            "the launcher's settings for codex", mount_rows(result)[SETTINGS_ROW]
        )
        self.assertRegex(result.stdout, rf"(?m)^ro\s+{re.escape(SETTINGS_ROW)}\s")

    def test_the_login_directory_is_planned_and_no_key_is_held(self):
        # Without the row, `access` would hide the one mount every project shares.
        result = self.tool.access()
        self.assertIn("credentials (private", result.stdout)
        self.assertNotIn("\nkey: ", result.stdout)

    def test_the_plan_moves_no_login(self):
        # `access` launches nothing, so a project's own login stays where it is.
        codex_shadow(self.world, self.tool).mkdir(parents=True)
        (codex_shadow(self.world, self.tool) / "auth.json").write_text(A_LOGIN)
        result = self.tool.access()
        self.assertFalse(
            (codex_shadow(self.world, self.tool) / "auth.json").is_symlink()
        )
        self.assertFalse((self.tool.data / "auth" / "auth.json").exists())
        self.assertNotIn("first run", result.stderr)

    def test_the_plan_creates_no_link(self):
        self.tool.access()
        self.assertFalse(
            (codex_shadow(self.world, self.tool) / "auth.json").is_symlink()
        )

    def test_the_default_allow_list_reaches_the_backend_and_the_login_host_only(self):
        out = self.tool.access().stdout
        self.assertIn("allow  chatgpt.com\n", out)
        self.assertIn("allow  auth.openai.com\n", out)
        for optional in ("api.openai.com", "ab.chatgpt.com", "sentry.io"):
            with self.subTest(host=optional):
                self.assertNotIn(optional, out)

    def test_a_list_without_the_backend_warns_by_name(self):
        self.tool.write_policy(POLICY_WITHOUT_CHATGPT)
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("chatgpt.com is not on the allow-list", result.stderr)


class FirstRun(unittest.TestCase):
    """One login serves every project, so the hint reads the shared file alone."""

    def setUp(self):
        _, self.tool = a_codex_host(self)

    def test_no_stored_login_names_the_device_login_both_hosts_and_the_file(self):
        result = self.tool.access()
        self.assertIn("this is the first run, and no login is stored", result.stderr)
        self.assertIn("codex-dev login --device-auth", result.stderr)
        self.assertIn("chatgpt.com and auth.openai.com", result.stderr)
        self.assertIn("/auth/auth.json", result.stderr)

    def test_a_stored_login_prints_no_hint_in_a_project_that_never_ran(self):
        # A hint per project would send the operator to sign in again.
        store = self.tool.data / "auth"
        store.mkdir()
        (store / "auth.json").write_text(A_LOGIN)
        self.assertNotIn("first run", self.tool.access().stderr)


class Refusals(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = a_codex_host(self)

    def test_the_open_weight_flag_is_refused_and_says_what_to_do(self):
        # The shared message names a table the shipped policy "documents";
        # codex-dev ships none, so that advice would lead nowhere.
        for flag in ("--ow", "--open-weight"):
            with self.subTest(flag=flag):
                result = self.tool.access(flag)
                assert_refused(
                    self,
                    result,
                    "codex-dev: --ow is not offered by codex-dev",
                    "nothing was started",
                    "Start codex-dev without --ow",
                )
                self.assertNotIn("[open-weight] table", result.stderr)

    def test_an_open_weight_table_is_refused_by_name(self):
        # An accepted table would read as policy while the flag stays refused.
        self.tool.write_policy(POLICY.read_text() + OW_TABLE)
        result = self.tool.access()
        assert_refused(self, result, "codex-dev: ", "[open-weight] table", "Remove it")

    def test_the_shipped_policy_carries_no_open_weight_table(self):
        self.assertIsNone(c.load(POLICY, str(self.world.home)).open_weight)

    def test_a_telemetry_table_is_read(self):
        # The reader refuses the table for a tool with no env declaration;
        # Codex's switch is in the settings document.
        self.tool.write_policy(TELEMETRY_ON)
        self.assertEqual(self.tool.access().returncode, 0)

    def test_the_ide_bridge_is_not_offered(self):
        assert_refused(
            self, self.tool.access("--ide"), "--ide is not offered by codex-dev"
        )

    def test_a_project_inside_the_codex_home_is_refused(self):
        result = self.tool.access(cwd=self.world.home / ".codex" / "skills")
        assert_refused(self, result, "not inside ~/.codex")

    def test_a_writable_mount_of_the_codex_home_is_refused_by_every_command(self):
        # A session that could write ~/.codex/hooks.json would run on the host.
        target = str(self.world.home / ".codex" / "skills")
        for profile in p.PROFILES.values():
            with self.subTest(command=profile.command):
                result = self.world.run(
                    TOOLS_DIR / profile.command,
                    "access",
                    "--rw",
                    target,
                    env=self.tool.env(),
                )
                assert_refused(
                    self, result, "may not mount", "decides how codex runs on the host"
                )


class Help(unittest.TestCase):
    def setUp(self):
        _, self.tool = a_codex_host(self)

    def test_help_is_the_commands_own_usage_and_needs_no_config(self):
        self.tool.write_policy("not = = toml")
        result = self.tool.run("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for phrase in (
            "codex-dev [options]",
            "codex-dev login --device-auth",
            "--no-alt-screen",
            "< /dev/null",
            "0.177.3",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, result.stdout)

    def test_help_names_every_flag_that_replaces_the_default_posture(self):
        result = self.tool.run("help")
        patterns = {
            pattern
            for choice in p.CODEX.permission_default
            for pattern in choice.overrides
        }
        for pattern in sorted(patterns):
            flag = pattern.removesuffix("=*").removesuffix("*")
            with self.subTest(flag=flag):
                self.assertRegex(
                    result.stdout, rf"(?<![\w-]){re.escape(flag)}(?![\w-])"
                )


class Launch(unittest.TestCase):
    """A launch driven to the session exec against a stub engine that keeps the settings file."""

    def setUp(self):
        self.world, self.tool = a_tool_world(self, COMMAND)
        self.world.put_engine_on_path()
        write_executable(self.world.stubs / "docker", settings_stub())

    def start(self, *flags: str):
        result, record = self.tool.launch(*flags)
        return result, record.splitlines()

    def session_run(self, calls: list[str]) -> str:
        return next(call for call in calls if call.startswith("run --rm"))

    def session_exec(self, calls: list[str]) -> str:
        return next(call for call in calls if call.startswith("exec -i "))

    def mounted_settings(self) -> dict:
        return tomllib.loads(pathlib.Path(f"{self.world.log}.settings").read_text())

    def test_the_session_starts_codex_without_the_daemon_under_the_default_posture(
        self,
    ):
        result, calls = self.start()
        self.assertEqual(result.returncode, 0, result.stderr)
        exec_call = self.session_exec(calls)
        self.assertIn(f" sh -c {p.CODEX_PREPARE} sh codex {DEFAULT_POSTURE}", exec_call)

    def test_passed_arguments_follow_the_default_posture(self):
        _, calls = self.start("exec", "--json", "say ok")
        self.assertTrue(
            self.session_exec(calls).endswith(
                f" sh codex {DEFAULT_POSTURE} exec --json say ok"
            )
        )

    def codex_argv(self, *arguments: str) -> str:
        """Return what follows `codex` in the session exec of one launch."""
        _, calls = self.start(*arguments)
        exec_call = self.session_exec(calls)
        self.assertIn(p.CODEX_PREPARE, exec_call)
        return exec_call.split(" sh codex ", 1)[1]

    def test_a_passed_sandbox_mode_keeps_the_approval_default(self):
        # A dropped approval default would start Codex under its own policy.
        for arguments in SANDBOX_ARGUMENTS:
            with self.subTest(arguments=arguments):
                self.assertEqual(
                    self.codex_argv(*arguments),
                    f"{APPROVAL_DEFAULT} {' '.join(arguments)}",
                )

    def test_a_passed_approval_policy_keeps_the_sandbox_default(self):
        # A dropped sandbox default would start bubblewrap, which the
        # container's flags refuse a user namespace.
        for arguments in APPROVAL_ARGUMENTS:
            with self.subTest(arguments=arguments):
                self.assertEqual(
                    self.codex_argv(*arguments),
                    f"{SANDBOX_DEFAULT} {' '.join(arguments)}",
                )

    def test_a_passed_mode_and_policy_replace_both_defaults(self):
        self.assertEqual(
            self.codex_argv("-s", "read-only", "-a", "never", "exec", "say ok"),
            "-s read-only -a never exec say ok",
        )

    def test_each_bypass_flag_replaces_both_defaults(self):
        # Codex refuses --approve-for-me beside --sandbox, so an injection
        # that stayed would end the session at startup.
        for flag in BYPASS_FLAGS:
            with self.subTest(flag=flag):
                self.assertEqual(self.codex_argv(flag), flag)

    def test_an_option_after_the_end_of_options_replaces_nothing(self):
        # A leading `--` is the launcher's; a later one reaches Codex, and
        # what follows it is a command or a prompt, never an option.
        for arguments in (
            ("--", "sandbox", "--", "ls", "-a", "-s"),
            ("exec", "--", "--", "--yolo"),
        ):
            with self.subTest(arguments=arguments):
                self.assertTrue(
                    self.codex_argv(*arguments).startswith(f"{DEFAULT_POSTURE} "),
                )

    def test_a_separator_after_a_tool_argument_reaches_codex(self):
        # `exec -- <prompt>`: a prompt that starts like an option stays a prompt.
        self.assertEqual(
            self.codex_argv("exec", "--", "-s is my prompt"),
            f"{DEFAULT_POSTURE} exec -- -s is my prompt",
        )

    def test_the_settings_reach_the_session_as_one_read_only_file(self):
        result, calls = self.start()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = self.session_run(calls)
        self.assertRegex(
            run,
            rf" -v {re.escape(str(self.tool.data))}/run/[^ :]+/session-settings"
            rf":{re.escape(SETTINGS_ROW)}:ro ",
        )
        self.assertEqual(
            self.mounted_settings(),
            tomllib.loads(p.codex_session_settings(c.Config(), open_weight=False)),
        )
        self.assertNotIn("approvals_reviewer", run + self.session_exec(calls))

    def test_the_settings_file_is_readable_by_its_owner_alone(self):
        self.start()
        listing = pathlib.Path(f"{self.world.log}.listing").read_text()
        self.assertTrue(listing.startswith("-rw-------"), listing)

    def test_the_telemetry_table_lifts_the_declaration_in_the_mounted_file(self):
        self.tool.write_policy(TELEMETRY_ON)
        self.start()
        settings = self.mounted_settings()
        self.assertNotIn("analytics", settings)
        self.assertNotIn("feedback", settings)
        self.assertEqual(settings["check_for_update_on_startup"], False)

    def test_the_session_gets_https_proxy_variables_only(self):
        # reqwest sends a plain-HTTP request to HTTP_PROXY, and the forward
        # port refuses plaintext.
        _, calls = self.start()
        run = self.session_run(calls)
        self.assertIn("-e HTTPS_PROXY=http://proxy:3128", run)
        self.assertIn("-e https_proxy=http://proxy:3128", run)
        self.assertNotIn("-e HTTP_PROXY=", run)
        self.assertNotIn("-e http_proxy=", run)

    def test_a_host_api_key_never_crosses(self):
        result, log = self.tool.launch(
            OPENAI_API_KEY=SOME_HOST_KEY, CODEX_API_KEY=SOME_HOST_KEY
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("exec ", log)
        self.assertNotIn(SOME_HOST_KEY, log)
        self.assertNotIn("OPENAI_API_KEY", log)
        self.assertNotIn("CODEX_API_KEY", log)

    def test_the_shadows_are_keyed_by_project_and_by_run(self):
        _, calls = self.start()
        run = self.session_run(calls)
        key = project_shadow_key(str(self.world.project))
        self.assertIn(f"/state/codex-state/{key}:{self.world.home}/.codex ", run)
        self.assertRegex(
            run,
            rf"{re.escape(str(self.tool.data))}/run/[^ :]+/state/codex-agents:",
        )

    def test_the_run_directory_is_removed_after_the_launch(self):
        self.start()
        run_dir = self.tool.data / "run"
        self.assertEqual(list(run_dir.rglob("*")) if run_dir.exists() else [], [])

    def test_an_open_weight_launch_creates_nothing_on_the_engine(self):
        result, calls = self.start("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--ow is not offered by codex-dev", result.stderr)
        self.assertFalse(
            [call for call in calls if call.startswith(("run", "network"))]
        )


class SharedLogin(unittest.TestCase):
    """One login file in the launcher's data, reached from every project's shadow by a link."""

    def setUp(self):
        self.world, self.tool = a_tool_world(self, COMMAND)
        self.world.put_engine_on_path()
        write_executable(self.world.stubs / "docker", settings_stub())
        self.store = pathlib.Path(os.path.realpath(self.tool.data)) / "auth"
        self.shared = self.store / "auth.json"
        self.outside = self.world.tmp / "outside.json"
        self.outside.write_text(ANOTHER_LOGIN)

    def link(self, project: pathlib.Path | None = None) -> pathlib.Path:
        key = project_shadow_key(str(project or self.world.project))
        return self.tool.data / "state" / "codex-state" / key / "auth.json"

    def store_login(self, text: str = A_LOGIN) -> None:
        self.store.mkdir(exist_ok=True)
        self.shared.write_text(text)

    def project_login(self, text: str = A_LOGIN) -> None:
        self.link().parent.mkdir(parents=True, exist_ok=True)
        self.link().write_text(text)

    def session_does(self, script: str) -> None:
        """Make the stub session run one shell script against the host paths."""
        write_executable(
            pathlib.Path(f"{self.world.log}.act"),
            f"#!/bin/sh\nLINK='{self.link()}'\nSHARED='{self.shared}'\n"
            f"OUTSIDE='{self.outside}'\n{script}\n",
        )

    def start(self, *flags: str):
        result, record = self.tool.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result, record.splitlines()

    def assert_nothing_read_is_printed(self, result) -> None:
        for value in ("first-login-value", "second-login-value"):
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_a_launch_links_the_shadow_to_the_shared_file_and_mounts_its_directory(
        self,
    ):
        _, calls = self.start()
        self.assertEqual(self.link().readlink(), self.shared)
        session_run = next(call for call in calls if call.startswith("run --rm"))
        self.assertIn(f" -v {self.store}:{self.store} ", session_run)

    def test_a_projects_own_login_becomes_the_shared_one_when_none_exists(self):
        # The owner's case: signed in under one login per project.
        self.project_login()
        result, _ = self.start()
        self.assertEqual(self.shared.read_text(), A_LOGIN)
        self.assertEqual(self.shared.stat().st_mode & 0o777, 0o600)
        self.assertTrue(self.link().is_symlink())
        self.assertIn("now the one login for every project", result.stderr)
        self.assert_nothing_read_is_printed(result)

    def test_a_second_project_reads_the_login_the_first_one_holds(self):
        self.project_login()
        self.start()
        first = self.link()
        self.world.project = self.world.tmp / "second-project"
        self.world.project.mkdir()
        result, _ = self.start()
        self.assertNotEqual(self.link(), first)
        self.assertEqual(self.link().read_text(), A_LOGIN)
        self.assertEqual(first.read_text(), A_LOGIN)
        self.assertNotIn("first run", result.stderr)

    def test_a_stale_project_login_loses_to_the_shared_one(self):
        self.store_login(A_LOGIN)
        self.project_login(ANOTHER_LOGIN)
        os.utime(self.link(), (0, 0))
        result, _ = self.start()
        self.assertEqual(self.shared.read_text(), A_LOGIN)
        self.assertEqual(self.link().readlink(), self.shared)
        self.assertIn("The project's copy is removed", result.stderr)

    def test_a_newer_project_login_becomes_the_shared_one(self):
        # A launcher killed before its exit phase leaves the session's new
        # login in the shadow; discarding it would undo the sign-in.
        self.store_login(A_LOGIN)
        os.utime(self.shared, (0, 0))
        self.project_login(ANOTHER_LOGIN)
        result, _ = self.start()
        self.assertEqual(self.shared.read_text(), ANOTHER_LOGIN)
        self.assertEqual(self.link().readlink(), self.shared)
        self.assertIn("newer than the one held for every project", result.stderr)
        self.assert_nothing_read_is_printed(result)

    def test_a_link_that_points_elsewhere_is_replaced_and_its_target_left_alone(self):
        self.store_login()
        self.link().parent.mkdir(parents=True)
        self.link().symlink_to(self.outside)
        result, _ = self.start()
        self.assertEqual(self.link().readlink(), self.shared)
        self.assertEqual(self.shared.read_text(), A_LOGIN)
        self.assertEqual(self.outside.read_text(), ANOTHER_LOGIN)
        self.assertIn(REFUSED, result.stderr)

    def test_a_directory_at_the_shared_path_is_cleared_whatever_modes_it_holds(self):
        # A directory the launcher could not remove would end every later launch.
        plant = (
            'rm -f "$SHARED" && mkdir -p "$SHARED/locked/inner" && '
            'chmod 000 "$SHARED/locked"'
        )
        for phase in ("start", "exit"):
            with self.subTest(phase=phase):
                if phase == "start":
                    self.store.mkdir(exist_ok=True)
                    (self.shared / "locked" / "inner").mkdir(parents=True)
                    (self.shared / "locked").chmod(0)
                else:
                    self.store_login()
                    self.session_does(plant)
                result, _ = self.start()
                self.assertFalse(self.shared.exists())
                self.assertIn(REFUSED, result.stderr)
                pathlib.Path(f"{self.world.log}.act").unlink(missing_ok=True)

    def test_a_sign_out_in_one_project_leaves_the_other_with_a_link_and_the_hint(self):
        self.store_login()
        self.start()
        first = self.link()
        self.world.project = self.world.tmp / "second-project"
        self.world.project.mkdir()
        self.session_does('rm "$LINK"')
        self.start()
        self.assertFalse(self.shared.exists())
        self.assertEqual(first.readlink(), self.shared)
        self.world.project = self.world.tmp / "project"
        pathlib.Path(f"{self.world.log}.act").unlink()
        result, _ = self.start()
        self.assertIn("this is the first run, and no login is stored", result.stderr)

    def test_the_sign_out_message_promises_no_revocation(self):
        # A session still open elsewhere writes the file back at its refresh.
        self.store_login()
        self.session_does('rm "$LINK"')
        result, _ = self.start()
        self.assertIn("may not succeed", result.stderr)
        self.assertIn("may write the login back", result.stderr)

    def test_a_refused_open_weight_launch_creates_no_link(self):
        result, _ = self.tool.launch("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.link().is_symlink())
        self.assertFalse(self.store.exists())

    def test_a_refresh_written_beside_the_shared_file_is_what_every_project_reads(
        self,
    ):
        # Codex replaces the link's target by a rename in the target's directory.
        self.store_login()
        self.session_does(
            f'printf \'%s\' \'{ANOTHER_LOGIN}\' > "$SHARED.new" && mv "$SHARED.new" "$SHARED"'
        )
        result, _ = self.start()
        self.assertEqual(self.link().read_text(), ANOTHER_LOGIN)
        self.assertEqual(result.stderr.count("login"), 0, result.stderr)

    def test_a_login_the_session_wrote_in_place_of_the_link_is_taken_over(self):
        # Sign-out then sign-in inside one session leaves a file, not a link.
        self.store_login()
        self.session_does(f"rm \"$LINK\" && printf '%s' '{ANOTHER_LOGIN}' > \"$LINK\"")
        result, _ = self.start()
        self.assertEqual(self.shared.read_text(), ANOTHER_LOGIN)
        self.assertEqual(self.shared.stat().st_mode & 0o777, 0o600)
        self.assertIn("the session wrote a new login", result.stderr)
        self.assert_nothing_read_is_printed(result)

    def test_a_sign_out_inside_removes_the_login_of_every_project(self):
        # Codex removes the link and revokes the token, so the target is dead.
        self.store_login()
        self.session_does('rm "$LINK"')
        result, _ = self.start()
        self.assertFalse(self.shared.exists())
        self.assertIn("the session signed out", result.stderr)
        self.assertIn("codex-dev login --device-auth", result.stderr)

    def test_a_file_the_session_left_that_is_no_plain_login_is_refused(self):
        left = {
            "a link to a file outside": 'rm "$LINK" && ln -s "$OUTSIDE" "$LINK"',
            "a file larger than the bound": (
                'rm "$LINK" && { printf \'{"a": "\'; head -c 1048576 /dev/zero | tr \'\\0\' x;'
                ' printf \'"}\'; } > "$LINK"'
            ),
            "text that is no JSON": 'rm "$LINK" && printf "not json" > "$LINK"',
            "a JSON list": 'rm "$LINK" && printf "[1]" > "$LINK"',
            "a second name for a file": 'rm "$LINK" && ln "$OUTSIDE" "$LINK"',
            "a directory": 'rm "$LINK" && mkdir "$LINK"',
        }
        for shape, script in left.items():
            with self.subTest(shape=shape):
                self.store_login()
                self.session_does(script)
                result, _ = self.start()
                self.assertEqual(self.shared.read_text(), A_LOGIN)
                self.assertFalse(self.link().exists() and not self.link().is_symlink())
                self.assertEqual(self.outside.read_text(), ANOTHER_LOGIN)
                self.assertIn(REFUSED, result.stderr)
                self.assert_nothing_read_is_printed(result)

    def test_a_shared_file_that_is_no_plain_login_is_removed_when_the_session_ends(
        self,
    ):
        # Every session writes the shared directory, so its content is untrusted.
        left = {
            "a link to a file outside": 'rm -f "$SHARED" && ln -s "$OUTSIDE" "$SHARED"',
            "text that is no JSON": 'printf "not json" > "$SHARED"',
        }
        for shape, script in left.items():
            with self.subTest(shape=shape):
                self.store_login()
                self.session_does(script)
                result, _ = self.start()
                self.assertFalse(self.shared.exists() or self.shared.is_symlink())
                self.assertEqual(self.outside.read_text(), ANOTHER_LOGIN)
                self.assertIn(REFUSED, result.stderr)

    def test_a_shared_link_found_at_the_start_is_removed_and_the_hint_printed(self):
        # A launcher killed before its exit phase leaves the check to the next start.
        self.store.mkdir()
        self.shared.symlink_to(self.outside)
        result, _ = self.start()
        self.assertFalse(self.shared.is_symlink())
        self.assertEqual(self.outside.read_text(), ANOTHER_LOGIN)
        self.assertIn(REFUSED, result.stderr)
        self.assertIn("this is the first run", result.stderr)

    def test_neither_cleanup_form_removes_the_login(self):
        self.store_login()
        for flags in (("cleanup",), ("cleanup", "--all")):
            with self.subTest(flags=flags):
                self.tool.launch(*flags)
                self.assertEqual(self.shared.read_text(), A_LOGIN)


if __name__ == "__main__":
    unittest.main()
