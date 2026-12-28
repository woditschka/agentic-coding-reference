#!/usr/bin/env python3
"""Tests for the launcher's mount fence and cleanup verb, driven through the shipped script."""

import json
import os
import pathlib
import re
import shutil
import subprocess
import unittest

from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe
from tests.support import (
    DEAD_PID,
    LAUNCH_TIMEOUT_S,
    LIVE_PID,
    SOME_HOST_ID,
    TOOLS_DIR,
    Tool,
    World,
    a_model_server,
    a_tool_world,
    assert_mount_refused,
    engine_stub,
    ps_stub,
    write_executable,
)

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

COMMAND = "claude-dev"

LIVE_CONTAINER = "claude-dev-live"
STALE_CONTAINER = "claude-dev-stale"
FOREIGN_CONTAINER = "claude-dev-foreign"
GIT_CONFIG_NAMES = ("config", "ignore", "attributes")
GIT_CREDENTIAL_STORE = "credentials"
SOME_HOST_CONTENT = "the operator's own"
# Every python file a --ow launch of Claude Code runs on the host.
HOST_HELPERS = ("agent_dev.py", "claude_dev_scrub.py", "open_weight_preflight.py")
NEUTRAL_DIRECTORY = "/"
IMAGE_LABEL = "label=claude-dev.image"
LAUNCHER_LABEL = "label=claude-dev.launcher"
POLICY_WITH_A_DOMAIN = '[egress]\nallow = ["api.anthropic.com", ".github.com"]\n'
HOST_UNDER_THE_DOMAIN = "api.github.com"
THIS_RUN_ONLY = "this run only"
VALUE_OPTIONS = ("--rw", "--ro", "--allow")
V4_SUBNET = "172.30.0.0/16"
V6_SUBNET = "fd00:1::/64"


def operator_tmpfs(path: pathlib.Path) -> str:
    """Return a pattern for a tmpfs at the path with the operator as its owner."""
    owner = f"uid={os.getuid()},gid={os.getgid()}"
    return rf"--tmpfs {re.escape(str(path))}:\S*mode=700,{owner}( |$)"


def docker_stub(*, unlabeled: tuple[str, ...] = ()) -> str:
    """Log every call; answer ps with a dead launcher's container, a live one's and another install's."""
    # `image inspect -f <template> <tag>` prints the shared label's value: empty
    # for a tag named as unlabeled.
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        'if [ "$1" = ps ]; then\n'
        f'  grep -q "^rm -f {STALE_CONTAINER}$" "$DOCKER_LOG" ||'
        f" printf '{STALE_CONTAINER}\\t{SOME_HOST_ID}:{DEAD_PID}\\n'\n"
        f"  printf '{LIVE_CONTAINER}\\t{SOME_HOST_ID}:{LIVE_PID}\\n'\n"
        f"  printf '{FOREIGN_CONTAINER}\\totherhost:{DEAD_PID}\\n'\n"
        "fi\n"
        'if [ "$1" = image ] && [ "$2" = inspect ]; then\n'
        f'  case " {" ".join(unlabeled)} " in *" $5 "*) echo;; *) echo 1;; esac\n'
        "fi\n"
        "exit 0\n"
    )


def earlier_plugin_data(world: World, tool: Tool) -> pathlib.Path:
    """Write plugin data where versions up to v0.7.3 kept it, inside the project's shadow."""
    key = project_shadow_key(str(world.project))
    folder = tool.data / "state" / "claude-state" / key / "plugins-data"
    folder.mkdir(parents=True)
    (folder / "state.json").write_text("{}")
    return folder


class MountFence(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = a_tool_world(self, COMMAND)

    def test_a_rw_source_inside_the_data_dir_is_refused(self):
        inside = self.tool.data / "auth"
        inside.mkdir()
        assert_mount_refused(self, self.tool.access("--rw", str(inside)))

    def test_a_rw_source_containing_the_data_dir_is_refused(self):
        outer = self.world.tmp / "outer"
        nested = outer / "claude-dev-home"
        nested.mkdir(parents=True)
        self.tool.data = nested
        result = self.tool.access("--rw", str(outer))
        assert_mount_refused(self, result, "it contains", str(nested))

    def test_a_ro_source_containing_the_data_dir_is_refused(self):
        outer = self.world.tmp / "outer"
        nested = outer / "claude-dev-home"
        nested.mkdir(parents=True)
        self.tool.data = nested
        result = self.tool.access("--ro", str(outer))
        assert_mount_refused(self, result, "it contains", str(nested))

    def test_a_rw_source_containing_home_claude_is_refused(self):
        # The data dir stays outside the nest, so only the ~/.claude rule fires.
        nest = self.world.tmp / "nest"
        self.world.home = nest / "home"
        self.world.home.mkdir(parents=True)
        result = self.tool.access("--rw", str(nest))
        assert_mount_refused(
            self, result, "it contains", str(self.world.home / ".claude")
        )

    def test_a_ro_source_containing_home_claude_is_shareable(self):
        # The ~/.claude fence is write-only: read-only sharing of behavior
        # config is the documented mechanism.
        nest = self.world.tmp / "nest"
        self.world.home = nest / "home"
        self.world.home.mkdir(parents=True)
        result = self.tool.access("--ro", str(nest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(nest.name, result.stdout)

    def test_a_policy_mount_whose_name_ends_in_an_equals_sign_keeps_it(self):
        extra = self.world.tmp / "data="
        extra.mkdir()
        self.tool.write_policy(
            f'[mounts]\nro = ["{extra}"]\n[egress]\nallow = ["api.anthropic.com"]\n'
        )
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(
            result.stdout, rf"ro  {re.escape(str(extra))} +operator policy"
        )

    def test_open_egress_is_one_flag_for_this_run(self):
        result = self.tool.access("--open-egress")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("egress: open", result.stdout)

    def test_the_allowlist_flag_overrides_a_policy_of_open_egress(self):
        self.tool.write_policy(
            '[egress]\nmode = "open"\nallow = ["api.anthropic.com"]\n'
        )
        self.assertIn("egress: open", self.tool.access().stdout)
        result = self.tool.access("--allowlist-egress")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("egress: allow-list", result.stdout)

    def test_the_plan_marks_only_the_rows_this_run_added(self):
        # A per-run host the policy's domain entry covers leaves the list.
        self.tool.write_policy(POLICY_WITH_A_DOMAIN)
        result = self.tool.access("--allow", HOST_UNDER_THE_DOMAIN)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(THIS_RUN_ONLY, result.stdout)

    def test_an_option_without_its_value_is_refused_by_name(self):
        for option in VALUE_OPTIONS:
            with self.subTest(option=option):
                result = self.tool.access(option)
                self.assertEqual(result.returncode, 1)
                self.assertIn(f"{option} needs a value", result.stderr)

    def test_a_symlink_planted_as_a_shadow_parent_is_unlinked_not_followed(self):
        # The session writes its shadow. A link it leaves where the launcher
        # creates <shadow>/projects/<key> would aim that at a host directory.
        shadow = (
            self.tool.data
            / "state"
            / "claude-state"
            / project_shadow_key(str(self.world.project))
        )
        shadow.mkdir(parents=True)
        outside = self.world.tmp / "outside"
        outside.mkdir()
        project_key = re.sub(r"[^a-zA-Z0-9]", "-", str(self.world.project))
        (outside / project_key).write_text("a host file")
        (shadow / "projects").symlink_to(outside)
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((outside / project_key).read_text(), "a host file")
        self.assertFalse((shadow / "projects").is_symlink())

    def test_a_regular_file_planted_as_a_shadow_parent_is_replaced_by_a_directory(
        self,
    ):
        # Left in place, the file would stop every later launch of the project.
        shadow = (
            self.tool.data
            / "state"
            / "claude-state"
            / project_shadow_key(str(self.world.project))
        )
        shadow.mkdir(parents=True)
        (shadow / "projects").write_text("not a directory")
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((shadow / "projects").is_dir())

    def test_the_filesystem_root_is_refused_as_a_rw_source(self):
        assert_mount_refused(self, self.tool.access("--rw", "/"), "filesystem root")

    def test_a_plain_extra_ro_source_is_listed(self):
        extra = self.world.tmp / "shared-assets"
        extra.mkdir()
        result = self.tool.access("--ro", str(extra))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(extra.name, result.stdout)

    def test_the_plugins_data_overlay_is_rw_and_private(self):
        # Plugin hooks need Claude Code's plugins/data mkdir to succeed, so the
        # overlay is writable and shadow-backed, never a host share.
        (self.world.home / ".claude" / "plugins").mkdir(parents=True)
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = next(
            line for line in result.stdout.splitlines() if "plugins/data" in line
        )
        self.assertTrue(row.startswith("rw"), row)
        self.assertIn("private plugin state", row)
        # Inside the shadow, a session could put a link at the next one's mount.
        self.assertIn("/state/claude-state-overlays/", row)

    def test_the_plan_leaves_an_earlier_versions_plugin_data_where_it_is(self):
        (self.world.home / ".claude" / "plugins").mkdir(parents=True)
        earlier = earlier_plugin_data(self.world, self.tool)
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(earlier.exists())

    def test_no_plugins_dir_means_no_overlay(self):
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("plugins/data", result.stdout)

    def test_a_missing_host_plugins_data_dir_is_planned_and_not_created(self):
        (self.world.home / ".claude" / "plugins").mkdir(parents=True)
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("plugins/data", result.stdout)
        self.assertFalse((self.world.home / ".claude" / "plugins" / "data").exists())


class OwFlag(unittest.TestCase):
    """--ow through the access verb: the plan it prints and the refusal without a table."""

    def setUp(self):
        _, self.tool = a_tool_world(self, COMMAND)

    def write_config(self, ow_table: str) -> None:
        self.tool.write_policy('[egress]\nallow = ["api.anthropic.com"]\n' + ow_table)

    def test_without_a_table_the_flag_refuses_by_name(self):
        self.write_config("")
        result = self.tool.access("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[open-weight] table", result.stderr)
        self.assertIn("claude-dev.toml", result.stderr)

    def test_the_plan_names_the_reverse_port_the_shape_and_the_map(self):
        self.write_config(
            '[open-weight]\n[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        self.assertIn("proxy:3129 -> host.docker.internal:11434", out)
        self.assertIn("allow  POST /v1/messages", out)
        self.assertIn("model  glm-5.3:cloud <- claude-opus-5-6 (session)", out)
        self.assertIn("the stored login is not mounted", out)
        # The credential directory is not in the mount table under --ow.
        self.assertNotIn("credentials (private", out)

    def test_a_lan_peer_is_named_and_flagged_as_leaving_the_machine(self):
        self.write_config(
            '[open-weight]\npeer = "192.168.1.123"\n'
            '[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-> 192.168.1.123:11434", result.stdout)
        self.assertIn("leave it in plain HTTP", result.stdout)

    def test_without_the_flag_a_valid_table_changes_nothing(self):
        self.write_config(
            '[open-weight]\n[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("open_weight:", result.stdout)
        self.assertIn("credentials (private", result.stdout)

    def test_without_the_flag_an_invalid_table_still_refuses_by_name(self):
        # The file is read whole on every launch: a defect is never left
        # looking like policy, flag or not.
        self.write_config("[open-weight]\n")
        result = self.tool.access()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("open-weight.models", result.stderr)


class ClaudeSession:
    """Launches of the command driven to the session exec, with a model server to reach."""

    def __init__(self, tool: Tool, peer_port: int) -> None:
        self.tool = tool
        self.peer_port = peer_port

    def launch(self, *flags: str, cwd: pathlib.Path | None = None, **env: str):
        self.tool.write_policy(
            '[egress]\nallow = ["api.anthropic.com"]\n'
            f'[open-weight]\npeer = "host"\nport = {self.peer_port}\n'
            '[open-weight.models]\n"claude-opus-5-6" = "glm-5.3:cloud"\n'
        )
        result, record = self.tool.launch(*flags, cwd=cwd, **env)
        return result, record.splitlines()


def a_launch_world(test: unittest.TestCase) -> tuple[World, Tool, ClaudeSession]:
    """Return a world with a stub engine, the command in it, and its launches."""
    world, tool = a_tool_world(test, COMMAND)
    tool.name_the_host()
    world.put_engine_on_path()
    return world, tool, ClaudeSession(tool, a_model_server(test))


class OwLaunch(unittest.TestCase):
    """What a session receives with a model server, and without one."""

    def setUp(self):
        _, self.tool, self.session = a_launch_world(self)

    def test_the_session_gets_the_settings_document_and_no_credential(self):
        result, calls = self.session.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        session_exec = next(
            c for c in calls if c.startswith("exec -i ") and " claude " in c
        )
        self.assertIn('"ANTHROPIC_BASE_URL":"http://proxy:3129"', session_exec)
        self.assertIn(
            '"modelOverrides":{"claude-opus-5-6":"glm-5.3:cloud"}', session_exec
        )
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn(str(self.tool.data / "auth"), session_run)
        self.assertIn("CLAUDE_SECURESTORAGE_CONFIG_DIR=", session_run)
        self.assertIn("NO_PROXY=localhost,127.0.0.1,proxy", session_run)
        self.assertIn(
            f"model server: this machine, port {self.session.peer_port};",
            result.stderr,
        )
        self.assertIn("--ow glm-5.3:cloud <- claude-opus-5-6 (session)", result.stderr)
        self.assertIn('"model":"claude-opus-5-6"', session_exec)

    def test_without_the_flag_the_credential_mount_and_proxy_bypass_are_as_before(self):
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"{self.tool.data}/auth:{self.tool.data}/auth", session_run)
        self.assertIn("NO_PROXY=localhost,127.0.0.1 ", session_run)
        session_exec = next(
            c for c in calls if c.startswith("exec -i ") and " claude " in c
        )
        self.assertNotIn("modelOverrides", session_exec)


def lingering_engine_stub() -> str:
    """The engine stub, with a session container that survives its removal."""
    listed = (
        'if [ "$1" = ps ] && [ "$2" = -aq ] && [[ "$*" != *-proxy* ]]; then\n'
        "  echo 0123456789ab\n"
        "fi\n"
    )
    return engine_stub().replace("exit 0\n", listed + "exit 0\n")


def silent_engine_stub() -> str:
    """The engine stub, with an engine that fails when asked for the session container."""
    failing = 'if [ "$1" = ps ] && [ "$2" = -aq ] && [[ "$*" != *-proxy* ]]; then exit 1; fi\n'
    return engine_stub().replace("exit 0\n", failing + "exit 0\n")


def logging_engine_stub() -> str:
    """Print two access records for the proxy's log, one with an escape character."""
    records = (
        'if [ "$1" = logs ]; then\n'
        "  printf '%s\\n' \"T1 TCP_TUNNEL/200 CONNECT api.anthropic.com:443\"\n"
        "  printf 'T2 TCP_DENIED/403 CONNECT bad\\033[2J.example:443\\n'\n"
        "fi\n"
    )
    return engine_stub().replace("exit 0\n", records + "exit 0\n")


class SessionAccessRecords(unittest.TestCase):
    """The exit path saves the proxy's access records, and also to a file the caller names."""

    RECORDS = (
        "T1 TCP_TUNNEL/200 CONNECT api.anthropic.com:443\n"
        "T2 TCP_DENIED/403 CONNECT bad[2J.example:443\n"
    )

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)
        write_executable(self.world.stubs / "docker", logging_engine_stub())

    def test_the_records_land_in_the_file_the_caller_names_and_in_the_fixed_one(self):
        own = self.world.home / "session-egress.log"
        result, _ = self.session.launch(AGENT_DEV_EGRESS_FILE=str(own))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(own.read_text(encoding="ascii"), self.RECORDS)
        fixed = self.tool.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)

    def test_no_named_file_leaves_the_fixed_one_alone_to_hold_the_records(self):
        result, _ = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        fixed = self.tool.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)

    def test_a_named_file_that_cannot_be_written_keeps_the_fixed_one_and_the_exit(self):
        own = self.world.home / "no-such-folder" / "session-egress.log"
        result, _ = self.session.launch(AGENT_DEV_EGRESS_FILE=str(own))
        self.assertEqual(result.returncode, 0, result.stderr)
        fixed = self.tool.data / "last-egress.log"
        self.assertEqual(fixed.read_text(encoding="ascii"), self.RECORDS)


class SessionContainerLeft(unittest.TestCase):
    """The exit path states the fate of the session container: to a person on stderr, to a caller in the file it names."""

    NOTICE = "was not removed, so it may still run and write to the project"

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)

    def run_directories(self) -> list[pathlib.Path]:
        """Return the run directories that stay: a session may write in one until its container is gone."""
        return list((self.tool.data / "run").iterdir())

    def launch_reporting(self):
        report = self.world.home / "launcher-exit"
        result, calls = self.session.launch(AGENT_DEV_EXIT_FILE=str(report))
        word = report.read_text(encoding="ascii") if report.exists() else None
        return result, calls, word

    def test_a_removed_session_container_is_reported_as_removed(self):
        result, _, word = self.launch_reporting()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(self.NOTICE, result.stderr)
        self.assertEqual(word, "removed\n")
        self.assertEqual(self.run_directories(), [])

    def test_a_session_container_still_listed_after_removal_is_reported_as_left(self):
        write_executable(self.world.stubs / "docker", lingering_engine_stub())

        result, calls, word = self.launch_reporting()

        self.assertIn(self.NOTICE, result.stderr)
        self.assertIn("claude-dev cleanup", result.stderr)
        self.assertEqual(word, "left\n")
        self.assertEqual(len(self.run_directories()), 1)
        listed = [c for c in calls if c.startswith("ps -aq --filter name=^/")]
        self.assertTrue(listed and all(c.endswith("$") for c in listed), calls)

    def test_an_engine_that_does_not_answer_counts_as_left(self):
        write_executable(self.world.stubs / "docker", silent_engine_stub())

        result, _, word = self.launch_reporting()

        self.assertIn(self.NOTICE, result.stderr)
        self.assertEqual(word, "left\n")

    def test_no_file_is_written_unless_a_caller_names_one(self):
        result, _ = self.session.launch()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.world.home.glob("launcher-exit")), [])


class PermissionPosture(unittest.TestCase):
    """The launcher injects auto mode unless a passed-through flag names the posture."""

    def setUp(self):
        _, _, self.session = a_launch_world(self)

    def session_exec(self, *flags: str) -> str:
        result, calls = self.session.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return next(c for c in calls if c.startswith("exec -i ") and " claude " in c)

    def test_auto_mode_is_injected_by_default(self):
        self.assertIn(" claude --permission-mode auto --settings ", self.session_exec())

    def test_either_spelling_of_the_mode_flag_replaces_the_default(self):
        for flags in (("--permission-mode", "plan"), ("--permission-mode=plan",)):
            with self.subTest(flags=flags):
                call = self.session_exec(*flags)
                self.assertNotIn("--permission-mode auto", call)
                self.assertTrue(call.endswith(" ".join(flags)), call)

    def test_the_skip_flag_replaces_the_default(self):
        call = self.session_exec("--dangerously-skip-permissions")
        self.assertNotIn("--permission-mode auto", call)

    def test_a_flag_that_only_starts_like_one_keeps_the_default(self):
        # The skip flag is boolean, so an `=` form is not that flag; neither is
        # a longer name that begins with the mode flag's.
        for flag in ("--dangerously-skip-permissions=1", "--permission-modes"):
            with self.subTest(flag=flag):
                self.assertIn("--permission-mode auto", self.session_exec(flag))

    def test_a_flag_after_the_end_of_options_keeps_the_default(self):
        # After the tool's own `--` the argument is a prompt, not an option.
        call = self.session_exec("--", "-p", "--", "--dangerously-skip-permissions")
        self.assertIn(" claude --permission-mode auto --settings ", call)

    def test_a_separator_after_a_tool_argument_reaches_the_tool(self):
        # `-p -- <prompt>`: the `--` is Claude Code's, so the prompt stays a prompt.
        call = self.session_exec("-p", "--", "--dangerously-skip-permissions")
        self.assertIn(" claude --permission-mode auto --settings ", call)
        self.assertTrue(call.endswith(" -p -- --dangerously-skip-permissions"), call)

    def test_a_launcher_flag_after_a_passed_separator_is_the_tools(self):
        call = self.session_exec("-p", "--", "--open-egress")
        self.assertTrue(call.endswith(" -p -- --open-egress"), call)

    def test_a_leading_separator_is_the_launchers_and_is_not_passed(self):
        call = self.session_exec("--", "--ide", "x")
        self.assertTrue(call.endswith(" --ide x"), call)
        self.assertNotIn(" -- ", call)

    def test_the_settings_travel_on_the_command_line_and_no_file_is_mounted(self):
        # Only a profile that names a mount path gets the settings file.
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn("session-settings", session_run)

    def test_an_unrelated_flag_passes_through_beside_the_default(self):
        call = self.session_exec("--model", "x")
        self.assertIn("--permission-mode auto", call)
        self.assertTrue(call.endswith("--model x"), call)


class SessionEnvironment(unittest.TestCase):
    def setUp(self):
        _, _, self.session = a_launch_world(self)

    def session_run(self, *flags: str) -> str:
        result, calls = self.session.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return next(c for c in calls if c.startswith("run --rm"))

    def test_claude_code_gets_both_proxy_variables_in_both_cases(self):
        run = self.session_run()
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
            with self.subTest(name=name):
                self.assertIn(f"-e {name}=http://proxy:3128", run)

    def test_no_nested_tmpfs_is_added_when_every_root_sits_at_home_level(self):
        self.assertEqual(self.session_run().count("--tmpfs "), 1)

    def test_a_launch_on_a_cloud_tag_says_prompts_leave_through_the_peer(self):
        result, _ = self.session.launch("--ow")
        self.assertIn("--ow note: a cloud tag", result.stderr)


DUAL_STACK_ENGINE = r'''#!/usr/bin/env python3
"""Stand in for an engine whose internal network has one subnet per address family."""
import os
import re
import shutil
import sys

SUBNETS = %(subnets)r
ACTION = re.compile(r"\{\{(.*?)\}\}")
# What each action a subnet template may hold prints for one subnet.
PRINTS = {
    ".Subnet": lambda subnet: subnet,
    "println .Subnet": lambda subnet: subnet + "\n",
    r'"\n"': lambda subnet: "\n",
}


def rendered(template):
    """Evaluate the template as the engine does: the range body once per subnet."""
    body = re.fullmatch(r"\{\{range \.IPAM\.Config\}\}(.*)\{\{end\}\}", template, re.S)
    if body is None:
        sys.exit(f"stub engine: no range over the subnets in {template!r}")
    out = []
    for subnet in SUBNETS:
        def one(action):
            name = action.group(1).strip()
            if name not in PRINTS:
                sys.exit(f"stub engine: unknown template action {name!r}")
            return PRINTS[name](subnet)
        out.append(ACTION.sub(one, body.group(1)))
    return "".join(out)


args = sys.argv[1:]
with open(os.environ["DOCKER_LOG"], "a", encoding="utf-8") as log:
    log.write(" ".join(args) + "\n")
if args[:1] == ["context"]:
    sys.exit(1)
for arg in args:
    if "/squid.conf:" in arg:
        shutil.copy(arg.split(":", 1)[0], os.environ["DOCKER_LOG"] + ".squid")
if args[:3] == ["network", "inspect", "-f"] and "Subnet" in args[3]:
    # The engine ends its output with one newline.
    sys.stdout.write(rendered(args[3]).rstrip("\n") + "\n")
'''


def dual_stack_engine_stub() -> str:
    """Answer the subnet read as an engine does for a network with both address families."""
    # The stub evaluates the template it is given, so it prints what an
    # engine would for any spelling: two subnets as one word when the
    # template puts nothing between them.
    return DUAL_STACK_ENGINE % {"subnets": (V4_SUBNET, V6_SUBNET)}


class DualStackNetwork(unittest.TestCase):
    """An engine with IPv6 enabled gives the internal network two subnets."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)
        write_executable(self.world.stubs / "docker", dual_stack_engine_stub())

    def test_both_subnets_reach_the_proxys_client_acl(self):
        result, _ = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        conf = pathlib.Path(f"{self.world.log}.squid").read_text()
        self.assertIn(f"acl session src {V4_SUBNET} {V6_SUBNET}\n", conf)


class ProjectShadow(unittest.TestCase):
    """The private ~/.claude is one shadow per project, and another under --ow."""

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)

    def shadow(self, *flags: str, cwd: pathlib.Path | None = None) -> str:
        result, calls = self.session.launch(*flags, cwd=cwd)
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        return re.search(rf"-v (\S+):{re.escape(str(self.world.home))}/\.claude ", run)[
            1
        ]

    def test_two_projects_get_two_shadows_under_the_state_directory(self):
        other = self.world.tmp / "other-project"
        other.mkdir()
        first, second = self.shadow(), self.shadow(cwd=other)
        self.assertNotEqual(first, second)
        for shadow in (first, second):
            self.assertTrue(
                shadow.startswith(f"{self.tool.data}/state/claude-state/"), shadow
            )

    def test_one_project_keeps_its_shadow_across_launches(self):
        self.assertEqual(self.shadow(), self.shadow())

    def test_a_session_on_a_peer_gets_a_shadow_of_its_own(self):
        plain, on_peer = self.shadow(), self.shadow("--ow")
        self.assertEqual(on_peer, plain + ".ow")

    def test_a_new_project_is_not_announced_as_a_first_login(self):
        # The login lives in the relocated store, one for every project.
        (self.tool.data / "auth").mkdir()
        (self.tool.data / "auth" / ".credentials.json").write_text("{}")
        result, _ = self.session.launch()
        self.assertNotIn("first run", result.stderr)


class SessionTerminal(unittest.TestCase):
    """The session exec gets a terminal only when the launcher has one at both ends."""

    def setUp(self):
        self.world, self.tool, _ = a_launch_world(self)

    def exec_flags(
        self, *, stdout_is_a_terminal: bool, stdin_is_a_terminal: bool = True
    ) -> str:
        """Launch on the given ends and return the session exec's flags."""
        self.tool.write_policy('[egress]\nallow = ["api.anthropic.com"]\n')
        try:
            controller, terminal = os.openpty()
        except OSError as exc:
            self.skipTest(f"no pseudo-terminal can be opened here: {exc}")
        self.addCleanup(os.close, controller)
        self.addCleanup(os.close, terminal)
        result = subprocess.run(
            [str(TOOLS_DIR / COMMAND), "-p", "say ok"],
            cwd=str(self.world.project),
            env=self.tool.env(),
            stdin=terminal if stdin_is_a_terminal else subprocess.DEVNULL,
            stdout=terminal if stdout_is_a_terminal else subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.world.log.read_text().splitlines()
        call = next(c for c in calls if c.startswith("exec ") and " claude " in c)
        return call.split(" claude-dev-", 1)[0]

    def test_a_terminal_on_stdin_and_a_pipe_on_stdout_passes_no_stdin(self):
        # A pseudo-terminal would end each captured line in CR LF and merge
        # the tool's stderr into the captured stdout. An open stdin with no
        # terminal would keep a tool that reads it to the end waiting.
        self.assertEqual(self.exec_flags(stdout_is_a_terminal=False), "exec")

    def test_a_stdin_that_is_no_terminal_is_passed_on(self):
        for stdout_is_a_terminal in (False, True):
            with self.subTest(stdout_is_a_terminal=stdout_is_a_terminal):
                flags = self.exec_flags(
                    stdout_is_a_terminal=stdout_is_a_terminal,
                    stdin_is_a_terminal=False,
                )
                self.assertEqual(flags, "exec -i")

    def test_a_terminal_on_stdin_and_stdout_allocates_one(self):
        self.assertEqual(self.exec_flags(stdout_is_a_terminal=True), "exec -it")


class SharedProjectDirectory(unittest.TestCase):
    """The host directory Claude Code keeps for this project is the one the session writes."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)

    def test_a_two_byte_letter_keys_as_one_dash_in_a_single_byte_locale(self):
        # A locale-decoded path would read the letter's two bytes as two
        # characters. macOS decodes a path as UTF-8 under every locale, so
        # this holds there with or without the interpreter's UTF-8 mode.
        project = self.world.tmp / "M\u00fcller"
        project.mkdir()
        single_byte = "en_US.ISO8859-1"
        result, calls = self.session.launch(
            cwd=project, LANG=single_byte, LC_ALL=single_byte
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        key = re.sub(r"[^a-zA-Z0-9]", "-", str(project), flags=re.ASCII)
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"{self.world.home}/.claude/projects/{key}:", session_run)

    def test_a_two_byte_letter_in_the_path_keys_as_one_dash_in_the_c_locale(self):
        project = self.world.tmp / "M\u00fcller"
        project.mkdir()
        result, calls = self.session.launch(cwd=project, LANG="C", LC_ALL="C")
        self.assertEqual(result.returncode, 0, result.stderr)
        key = re.sub(r"[^a-zA-Z0-9]", "-", str(project), flags=re.ASCII)
        shared = f"{self.world.home}/.claude/projects/{key}"
        session_run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f" -v {shared}:{shared} ", session_run)


class Replica(unittest.TestCase):
    """The ~/.claude.json replica a session receives, with and without --ow."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)

    def replica(self, *flags: str) -> dict:
        (self.world.home / ".claude.json").write_text(
            json.dumps(
                {
                    "theme": "dark",
                    "primaryApiKey": "a-stored-key",
                    "mcpServers": {
                        "x": {"headers": {"Authorization": "a-token"}},
                        "ide": {"type": "sse", "url": "http://127.0.0.1:64342/sse"},
                    },
                    "projects": {
                        str(self.world.project): {
                            "hasTrustDialogAccepted": True,
                            "mcpServers": {"y": {"env": {"TOKEN": "another"}}},
                        }
                    },
                }
            )
        )
        result, _ = self.session.launch(*flags)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(pathlib.Path(f"{self.world.log}.replica").read_text())

    def test_a_session_on_a_peer_receives_no_stored_key_and_no_mcp_table(self):
        replica = self.replica("--ow")
        self.assertNotIn("a-stored-key", json.dumps(replica))
        self.assertNotIn("a-token", json.dumps(replica))
        self.assertNotIn("another", json.dumps(replica))
        self.assertEqual(list(replica["mcpServers"]), ["ide"])
        self.assertEqual(replica["theme"], "dark")
        self.assertTrue(
            replica["projects"][str(self.world.project)]["hasTrustDialogAccepted"]
        )

    def test_a_credentialed_session_receives_the_file_scrubbed_to_the_project_only(
        self,
    ):
        replica = self.replica()
        self.assertEqual(replica["primaryApiKey"], "a-stored-key")
        self.assertIn("mcpServers", replica["projects"][str(self.world.project)])


class GitConfiguration(unittest.TestCase):
    """Git's own configuration crosses read-only; a credential store beside it never does."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)

    def test_the_three_named_files_cross_and_a_credential_store_stays_on_the_host(
        self,
    ):
        git_dir = self.world.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        for name in (*GIT_CONFIG_NAMES, GIT_CREDENTIAL_STORE):
            (git_dir / name).write_text("")
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        for name in GIT_CONFIG_NAMES:
            with self.subTest(name=name):
                self.assertIn(f"-v {git_dir / name}:{git_dir / name}:ro ", run)
        self.assertNotIn(str(git_dir / GIT_CREDENTIAL_STORE), run)
        self.assertNotIn(f"-v {git_dir}:", run)

    def test_a_host_without_the_directory_gets_no_such_mount(self):
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn(".config/git", run)

    def test_the_parents_of_a_crossing_file_are_operator_owned_tmpfs(self):
        # The engine would create ~/.config owned by root inside the home
        # tmpfs, and no tool in the session could then write beside git's files.
        git_dir = self.world.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        (git_dir / "ignore").write_text("")
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        for parent in (".config", ".config/git"):
            with self.subTest(parent=parent):
                self.assertRegex(run, operator_tmpfs(self.world.home / parent))

    def test_a_parent_inside_an_operator_mount_gets_no_tmpfs(self):
        # The directory then comes from the host, with the host's owner.
        git_dir = self.world.home / ".config" / "git"
        git_dir.mkdir(parents=True)
        (git_dir / "ignore").write_text("")
        result, calls = self.session.launch("--ro", str(self.world.home / ".config"))
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertEqual(run.count("--tmpfs "), 1)


class DefaultDataDirectory(unittest.TestCase):
    """An unrelocated data dir sits under ~/.config, and the login is mounted from inside it."""

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)
        self.tool.data = self.world.home / ".config" / "claude-dev"
        self.tool.data.mkdir(parents=True)
        self.tool.name_the_host()

    def test_the_parents_of_the_login_directory_are_operator_owned_tmpfs(self):
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {self.tool.data}/auth:{self.tool.data}/auth ", run)
        for parent in (".config", ".config/claude-dev"):
            with self.subTest(parent=parent):
                self.assertRegex(run, operator_tmpfs(self.world.home / parent))

    def test_a_session_on_a_peer_mounts_no_login_and_gets_no_such_tmpfs(self):
        result, calls = self.session.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertNotIn(f"{self.tool.data}/auth", run)
        self.assertEqual(run.count("--tmpfs "), 1)


class OperatorHome(unittest.TestCase):
    """The host home is the operator's: a shared path is created when absent and never replaced."""

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)
        self.claude = self.world.home / ".claude"
        self.claude.mkdir()
        self.elsewhere = self.world.tmp / "dotfiles"
        self.elsewhere.mkdir()

    def test_a_linked_shared_file_stays_a_link_to_its_content(self):
        target = self.elsewhere / "history.jsonl"
        target.write_text(SOME_HOST_CONTENT)
        link = self.claude / "history.jsonl"
        link.symlink_to(target)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertEqual(target.read_text(), SOME_HOST_CONTENT)

    def test_a_linked_shared_directory_stays_a_link_to_its_content(self):
        target = self.elsewhere / "todos"
        target.mkdir()
        (target / "kept").write_text(SOME_HOST_CONTENT)
        link = self.claude / "todos"
        link.symlink_to(target)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertEqual((target / "kept").read_text(), SOME_HOST_CONTENT)

    def test_a_link_that_leads_nowhere_is_kept_and_named(self):
        link = self.claude / "todos"
        link.symlink_to(self.elsewhere / "absent")
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(link), result.stderr)
            self.assertTrue(link.is_symlink())
            self.assertFalse((self.elsewhere / "absent").exists())

    def test_a_file_where_a_directory_is_shared_is_kept_and_named(self):
        plans = self.claude / "plans"
        plans.write_text(SOME_HOST_CONTENT)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(plans), result.stderr)
            self.assertEqual(plans.read_text(), SOME_HOST_CONTENT)

    def test_a_directory_where_a_file_is_shared_is_kept_and_named(self):
        history = self.claude / "history.jsonl"
        history.mkdir()
        (history / "kept").write_text(SOME_HOST_CONTENT)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(history), result.stderr)
            self.assertEqual((history / "kept").read_text(), SOME_HOST_CONTENT)

    def test_a_root_that_is_a_link_leading_nowhere_is_kept_and_named(self):
        self.claude.rmdir()
        self.claude.symlink_to(self.elsewhere / "absent")
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not a directory", result.stderr)
            self.assertTrue(self.claude.is_symlink())
            self.assertFalse((self.elsewhere / "absent").exists())

    def test_a_root_that_is_a_file_is_kept_and_named(self):
        self.claude.rmdir()
        self.claude.write_text(SOME_HOST_CONTENT)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not a directory", result.stderr)
            self.assertEqual(self.claude.read_text(), SOME_HOST_CONTENT)

    @unittest.skipIf(os.geteuid() == 0, "root writes through a read-only mode")
    def test_an_absent_root_under_a_read_only_home_is_named(self):
        self.claude.rmdir()
        self.world.home.chmod(0o555)
        self.addCleanup(self.world.home.chmod, 0o755)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.world.home} is not writable", result.stderr)
            self.assertEqual(list(self.world.home.iterdir()), [])

    @unittest.skipIf(os.geteuid() == 0, "root writes through a read-only mode")
    def test_an_absent_shared_path_under_a_read_only_root_is_named(self):
        self.claude.chmod(0o555)
        self.addCleanup(self.claude.chmod, 0o755)
        for result in (self.tool.access(), self.session.launch()[0]):
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"{self.claude} is not writable", result.stderr)

    def test_a_refused_launch_starts_no_container(self):
        (self.claude / "plans").write_text(SOME_HOST_CONTENT)
        _, calls = self.session.launch()
        self.assertEqual([c for c in calls if c.startswith("run ")], [])

    def test_access_creates_nothing_in_the_home_directory(self):
        self.claude.rmdir()
        result = self.tool.access()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(list(self.world.home.iterdir()), [])

    def test_a_launch_creates_the_shared_paths_the_host_lacks(self):
        (self.claude / "plugins").mkdir()
        result, _ = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.claude / "todos").is_dir())
        self.assertTrue((self.claude / "history.jsonl").is_file())

    def test_a_launch_moves_an_earlier_versions_plugin_data_and_mounts_it(self):
        (self.claude / "plugins").mkdir()
        earlier = earlier_plugin_data(self.world, self.tool)
        result, calls = self.session.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(earlier.exists())
        (moved,) = (self.tool.data / "state" / "claude-state-overlays").glob("*/*")
        self.assertTrue((moved / "state.json").is_file())
        self.assertIn(f"{moved}:{self.claude}/plugins/data", "\n".join(calls))

    def test_a_launch_creates_the_overlays_mountpoint(self):
        (self.claude / "plugins").mkdir()
        self.session.launch()
        # The overlay's mountpoint lives beneath the read-only plugins share,
        # where the engine cannot create it.
        self.assertTrue((self.claude / "plugins" / "data").is_dir())


def python_recorder(real_python: str) -> str:
    """Record the working directory of every host helper, then run it."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\t%s\\n\' "$(/bin/pwd -P)" "$*" >> "$PYTHON_LOG"\n'
        f'exec "{real_python}" "$@"\n'
    )


class HostHelpers(unittest.TestCase):
    """The host-side helpers run with the hostile project out of reach."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)

    def test_every_helper_runs_from_the_filesystem_root(self):
        python_log = self.world.tmp / "python.log"
        write_executable(
            self.world.stubs / "python3", python_recorder(shutil.which("python3"))
        )
        (self.world.home / ".claude.json").write_text("{}")
        result, _ = self.session.launch("--ow", PYTHON_LOG=str(python_log))
        self.assertEqual(result.returncode, 0, result.stderr)
        runs = [line.split("\t", 1) for line in python_log.read_text().splitlines()]
        for helper in HOST_HELPERS:
            with self.subTest(helper=helper):
                self.assertTrue(any(f"/{helper} " in argv for _, argv in runs), runs)
        self.assertEqual({cwd for cwd, _ in runs}, {NEUTRAL_DIRECTORY})


class LinkedPaths(unittest.TestCase):
    """What a launch mounts when a path is reached through a link."""

    def setUp(self):
        self.world, _, self.session = a_launch_world(self)

    def test_a_linked_file_mounts_its_target_at_the_links_own_path(self):
        real = self.world.tmp / "dotfiles" / "statusline-real.sh"
        real.parent.mkdir()
        real.write_text("#!/bin/sh\n")
        link = self.world.tmp / "statusline.sh"
        link.symlink_to(real)
        result, calls = self.session.launch("--ro", str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {real}:{link}:ro", run)

    def test_a_project_reached_through_a_link_is_named_at_launch(self):
        link = self.world.tmp / "project-link"
        link.symlink_to(self.world.project)
        result, calls = self.session.launch(cwd=link, PWD=str(link))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            f"the project directory is {self.world.project} (reached as {link})",
            result.stderr,
        )
        run = next(c for c in calls if c.startswith("run --rm"))
        self.assertIn(f"-v {self.world.project}:{self.world.project} ", run)

    def test_a_project_entered_directly_gets_no_such_line(self):
        result, _ = self.session.launch(PWD=str(self.world.project))
        self.assertNotIn("the project directory is", result.stderr)


class RunDirectories(unittest.TestCase):
    """A killed launcher leaves its run directory; the next launch of this install reaps it."""

    def setUp(self):
        self.world, self.tool, self.session = a_launch_world(self)

    def leftover(self, pid: int) -> pathlib.Path:
        path = self.tool.data / "run" / f"{SOME_HOST_ID}.{pid}.abc123"
        (path / "state" / "x").mkdir(parents=True)
        (path / "state" / "x" / "file").write_text("left behind")
        return path

    def test_a_dead_launchers_run_directory_is_removed(self):
        dead = self.leftover(DEAD_PID)
        self.session.launch()
        self.assertFalse(dead.exists())

    def test_a_read_only_leftover_is_still_removed(self):
        dead = self.leftover(DEAD_PID)
        (dead / "state" / "x").chmod(0o555)
        self.session.launch()
        self.assertFalse(dead.exists())

    def test_a_ps_that_cannot_run_keeps_every_run_directory(self):
        # A probe that cannot see this launcher cannot call another one dead.
        write_executable(self.world.stubs / "ps", ps_stub(usable=False))
        dead = self.leftover(DEAD_PID)
        self.session.launch()
        self.assertTrue(dead.exists())

    def test_an_engine_that_lists_no_containers_keeps_every_run_directory(self):
        write_executable(
            self.world.stubs / "docker",
            engine_stub().replace("exit 0\n", '[ "$1" = ps ] && exit 1\nexit 0\n'),
        )
        dead = self.leftover(DEAD_PID)
        self.session.launch()
        self.assertTrue(dead.exists())

    def test_a_run_directory_whose_container_is_still_there_is_kept(self):
        # The engine did not remove it, so its session may still write there.
        write_executable(
            self.world.stubs / "docker",
            engine_stub().replace(
                "exit 0\n",
                f'[ "$1" = ps ] && printf "some-session\\t{SOME_HOST_ID}:{DEAD_PID}\\n"\n'
                "exit 0\n",
            ),
        )
        held = self.leftover(DEAD_PID)
        self.session.launch()
        self.assertTrue(held.exists())

    def test_a_live_launchers_run_directory_is_kept(self):
        live = self.leftover(LIVE_PID)
        self.session.launch()
        self.assertTrue(live.exists())

    def test_another_installs_run_directory_is_kept(self):
        foreign = self.tool.data / "run" / f"otherhost.{DEAD_PID}.abc123"
        foreign.mkdir(parents=True)
        self.session.launch()
        self.assertTrue(foreign.exists())

    def test_this_launch_leaves_no_run_directory_behind(self):
        self.session.launch()
        self.assertEqual(list((self.tool.data / "run").iterdir()), [])


class CleanupVerb(unittest.TestCase):
    """The cleanup verb against a stub docker and a stub ps, run from $HOME."""

    def setUp(self):
        self.world, self.tool = a_tool_world(self, COMMAND)
        self.tool.name_the_host()
        write_executable(self.world.stubs / "ps", ps_stub())

    def _run_cleanup(self, *flags: str, unlabeled: tuple[str, ...] = ()):
        write_executable(self.world.stubs / "docker", docker_stub(unlabeled=unlabeled))
        result, record = self.tool.launch("cleanup", *flags, cwd=self.world.home)
        return result, record.splitlines()

    def test_cleanup_reaps_dead_launchers_and_prunes_by_label_only(self):
        result, calls = self._run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cleanup done", result.stderr)
        self.assertIn(f"image prune -f --filter {IMAGE_LABEL}", calls)
        self.assertTrue(
            any(c.startswith(f"ps -a --filter {LAUNCHER_LABEL}") for c in calls),
            calls,
        )
        self.assertIn(f"rm -f {STALE_CONTAINER}", calls)
        self.assertNotIn(f"rm -f {LIVE_CONTAINER}", calls)
        self.assertNotIn(f"rm -f {FOREIGN_CONTAINER}", calls)
        unscoped = [c for c in calls if "prune" in c and IMAGE_LABEL not in c]
        self.assertEqual(unscoped, [])

    def test_cleanup_all_adds_one_engine_wide_prune_sparing_the_image(self):
        result, calls = self._run_cleanup("--all")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cleanup --all done", result.stderr)
        self.assertIn(f"image prune -f --filter {IMAGE_LABEL}", calls)
        system_prunes = [c for c in calls if c.startswith("system prune")]
        self.assertEqual(
            system_prunes,
            ["system prune -a -f --volumes --filter label!=agent-dev.image"],
            calls,
        )

    def test_cleanup_all_names_exactly_one_spare_filter(self):
        # Docker spares an image only when it carries every label the label!=
        # filters name, so a filter per tool would spare no image at all.
        result, calls = self._run_cleanup("--all")
        self.assertEqual(result.returncode, 0, result.stderr)
        prune = next(c for c in calls if c.startswith("system prune"))
        self.assertEqual(prune.count("label!="), 1, prune)

    def test_cleanup_all_refuses_while_any_tool_image_is_unlabeled(self):
        # An image without the shared label is not spared by label!=, so the
        # verb refuses rather than prune a tool's current image: its own, or
        # the other tool's, which the same engine-wide prune would take.
        for tool in ("claude-dev", "opencode-dev", "vibe-dev"):
            with self.subTest(tool=tool):
                result, calls = self._run_cleanup(
                    "--all", unlabeled=(f"{tool}:latest",)
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(
                    f"{tool}:latest lacks the agent-dev.image label", result.stderr
                )
                self.assertIn(f"Run '{tool} update'", result.stderr)
                self.assertEqual([c for c in calls if c.startswith("system prune")], [])

    def test_a_ps_that_cannot_run_reaps_no_container(self):
        write_executable(self.world.stubs / "ps", ps_stub(usable=False))
        result, calls = self._run_cleanup()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([c for c in calls if c.startswith("rm -f")], [])


if __name__ == "__main__":
    unittest.main()
