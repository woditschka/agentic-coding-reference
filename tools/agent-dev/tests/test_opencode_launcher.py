#!/usr/bin/env python3
"""Tests for the opencode-dev command through the shipped scripts: the plan, the state lifetimes and the launch."""

import os
import pathlib
import re
import unittest

from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe
from tests.support import (
    SOME_HOST_ID,
    TOOLS_DIR,
    Tool,
    World,
    a_model_server,
    a_tool_world,
    assert_mount_refused,
    mount_rows,
)

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

POLICY = TOOLS_DIR / "opencode-dev.toml"

# The shipped policy without its [open-weight] table, which is its last table.
POLICY_WITHOUT_OW = POLICY.read_text().split("\n[open-weight]\n")[0] + "\n"
OW_TABLE = (
    '\n[open-weight]\nmodel = "claude-opus-5.6"\n'
    '[open-weight.models]\n"claude-opus-5.6" = "glm-5.3:cloud"\n'
    '"claude-sonnet-5.6" = "glm-5.3-flash:cloud"\n'
)
RUN_SHADOWS = ("opencode-config", "opencode-state", "opencode-cache", "opencode-claude")
DISCARDED = "private shadow, discarded on exit"


def project_key(path: pathlib.Path) -> str:
    """Return the per-project shadow key the launcher derives from the physical path."""
    return project_shadow_key(str(path))


def an_opencode_host(test: unittest.TestCase) -> tuple[World, Tool]:
    """Return a host with OpenCode and Claude Code homes, and the command under its shipped policy."""
    world, tool = a_tool_world(test, "opencode-dev")
    config = world.home / ".config" / "opencode"
    (config / "agents").mkdir(parents=True)
    (config / "AGENTS.md").write_text("rules")
    (config / "opencode.json").write_text("{}")
    claude = world.home / ".claude"
    (claude / "skills").mkdir(parents=True)
    (claude / "CLAUDE.md").write_text("rules")
    (claude / "settings.json").write_text("{}")
    (claude / "projects").mkdir()
    share = world.home / ".local" / "share" / "opencode"
    share.mkdir(parents=True)
    (share / "auth.json").write_text("{}")
    tool.write_policy(POLICY.read_text())
    return world, tool


def write_ow_policy(tool: Tool, ow_table: str) -> None:
    """Install the shipped policy with this [open-weight] table in its place."""
    tool.write_policy(POLICY_WITHOUT_OW + ow_table)


class Plan(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = an_opencode_host(self)

    def test_config_state_cache_and_claude_are_discarded_with_the_session(self):
        rows = mount_rows(self.tool.access())
        for path in (
            "~/.config/opencode",
            "~/.local/state/opencode",
            "~/.cache/opencode",
            "~/.claude",
        ):
            with self.subTest(path=path):
                self.assertEqual(rows[path], DISCARDED)

    def test_the_data_directory_is_a_private_shadow_for_this_project_alone(self):
        rows = mount_rows(self.tool.access())
        note = rows["~/.local/share/opencode"]
        self.assertTrue(note.startswith("private shadow <-"), note)
        self.assertTrue(note.endswith(project_key(self.world.project)), note)

    def test_under_ow_the_data_directory_is_a_different_shadow(self):
        write_ow_policy(self.tool, OW_TABLE)
        plain = mount_rows(self.tool.access())["~/.local/share/opencode"]
        open_weight = mount_rows(self.tool.access("--ow"))["~/.local/share/opencode"]
        self.assertNotEqual(plain, open_weight)
        self.assertTrue(
            open_weight.endswith(project_key(self.world.project) + ".ow"),
            open_weight,
        )

    def test_host_config_is_shared_read_only_and_only_what_exists(self):
        rows = mount_rows(self.tool.access())
        for path in (
            "~/.config/opencode/AGENTS.md",
            "~/.config/opencode/agents",
            "~/.config/opencode/opencode.json",
            "~/.claude/CLAUDE.md",
            "~/.claude/skills",
        ):
            with self.subTest(path=path):
                self.assertEqual(rows[path], "shared from host - read only")
        self.assertNotIn("~/.config/opencode/plugins", rows)

    def test_nothing_else_of_the_claude_tree_crosses(self):
        rows = mount_rows(self.tool.access())
        self.assertNotIn("~/.claude/settings.json", rows)
        self.assertNotIn("~/.claude/projects", rows)

    def test_the_hosts_own_credential_file_is_never_mounted(self):
        rows = mount_rows(self.tool.access())
        self.assertFalse([p for p in rows if p.endswith("auth.json")])

    def test_no_separate_credential_directory_exists(self):
        result = self.tool.access()
        self.assertNotIn("credentials (private", result.stdout)
        self.assertFalse((self.tool.data / "auth").exists())

    def test_only_the_per_project_data_shadow_persists_under_the_data_dir(self):
        self.tool.access()
        state = self.tool.data / "state"
        self.assertEqual([p.name for p in state.iterdir()], ["opencode-data"])
        self.assertEqual(
            [p.name for p in (state / "opencode-data").iterdir()],
            [project_key(self.world.project)],
        )

    def test_per_run_shadows_are_gone_when_the_command_exits(self):
        self.tool.access()
        run_dir = self.tool.data / "run"
        leftovers = list(run_dir.rglob("*")) if run_dir.exists() else []
        self.assertEqual(leftovers, [])

    def test_the_state_directory_is_owner_only(self):
        self.tool.access()
        mode = (self.tool.data / "state").stat().st_mode & 0o777
        self.assertEqual(mode, 0o700)

    def test_the_default_allow_list_reaches_the_catalog_and_names_no_provider(self):
        out = self.tool.access().stdout
        self.assertIn("allow  models.opencode.ai", out)
        self.assertNotIn("allow  api.anthropic.com", out)

    def test_the_share_origin_is_not_on_the_default_allow_list(self):
        # opencode.ai accepts authenticated uploads from the session.
        self.assertNotIn("allow  opencode.ai\n", self.tool.access().stdout)


class FirstRun(unittest.TestCase):
    """The login lives in the project's data shadow, so each project starts without one."""

    def setUp(self):
        self.world, self.tool = an_opencode_host(self)

    def test_an_empty_project_shadow_prints_the_login_and_allow_list_hint(self):
        result = self.tool.access()
        self.assertIn("first run in this project", result.stderr)
        self.assertIn("/connect", result.stderr)
        self.assertIn("allow-list", result.stderr)

    def test_a_project_with_state_prints_no_hint(self):
        self.tool.access()
        shadow = (
            self.tool.data / "state" / "opencode-data" / project_key(self.world.project)
        )
        (shadow / "auth.json").write_text("{}")
        self.assertNotIn("first run", self.tool.access().stderr)

    def test_a_session_on_a_peer_prints_no_login_hint(self):
        self.assertNotIn("first run", self.tool.access("--ow").stderr)


class ProjectShadowKeys(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = an_opencode_host(self)

    def test_paths_a_character_replacing_key_would_merge_get_separate_shadows(self):
        # /x/a-b and /x/a/b both became -x-a-b under the old key, sharing a login.
        flat = self.world.tmp / "a-b"
        nested = self.world.tmp / "a" / "b"
        flat.mkdir()
        nested.mkdir(parents=True)
        notes = {
            mount_rows(self.tool.run("access", cwd=cwd))["~/.local/share/opencode"]
            for cwd in (flat, nested)
        }
        self.assertEqual(len(notes), 2)


class OwPlan(unittest.TestCase):
    def setUp(self):
        _, self.tool = an_opencode_host(self)

    def test_the_plan_names_the_chat_path_and_the_map(self):
        write_ow_policy(self.tool, OW_TABLE)
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("proxy:3129 -> host.docker.internal:11434", result.stdout)
        self.assertIn("allow  POST /v1/chat/completions", result.stdout)
        self.assertIn(
            "model  glm-5.3:cloud <- claude-opus-5.6 (session)", result.stdout
        )

    def test_the_shipped_policy_enables_the_flag_on_ollama_with_the_glm_map(self):
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("proxy:3129 -> host.docker.internal:11434", result.stdout)
        self.assertIn(
            "model  glm-5.3:cloud <- claude-opus-5.6 (session)", result.stdout
        )
        self.assertIn("model  glm-5.3-flash:cloud <- claude-sonnet-5.6", result.stdout)

    def test_a_cloud_tag_is_named_as_leaving_through_the_peer(self):
        result = self.tool.access("--ow")
        self.assertIn("a cloud tag is served by the peer's vendor", result.stdout)

    def test_a_local_map_carries_no_cloud_note(self):
        write_ow_policy(
            self.tool,
            '\n[open-weight]\n[open-weight.models]\n"claude-opus-5.6" = "qwen3-coder:30b"\n',
        )
        self.assertNotIn("cloud tag", self.tool.access("--ow").stdout)

    def test_the_flag_refuses_by_name_without_a_table(self):
        write_ow_policy(self.tool, "")
        result = self.tool.access("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[open-weight] table", result.stderr)
        self.assertIn("opencode-dev.toml", result.stderr)

    def test_a_telemetry_table_is_refused_by_name(self):
        self.tool.write_policy(POLICY.read_text() + "\n[telemetry]\nenabled = true\n")
        result = self.tool.access()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[telemetry]", result.stderr)


class Fences(unittest.TestCase):
    def setUp(self):
        self.world, self.tool = an_opencode_host(self)

    def test_the_ide_bridge_is_not_offered(self):
        result = self.tool.access("--ide")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--ide is not offered by opencode-dev", result.stderr)

    def test_a_project_inside_a_protected_path_is_refused(self):
        inside = self.world.home / ".config" / "opencode" / "agents"
        result = self.tool.run("access", cwd=inside)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not inside ~/.config/opencode", result.stderr)

    def test_the_data_dir_is_refused_in_both_directions(self):
        assert_mount_refused(self, self.tool.access("--rw", str(self.tool.data)))
        assert_mount_refused(
            self, self.tool.access("--rw", str(self.world.tmp)), "it contains"
        )


class Help(unittest.TestCase):
    def setUp(self):
        _, self.tool = an_opencode_host(self)

    def test_help_is_the_commands_own_usage_and_needs_no_config(self):
        self.tool.write_policy("not = = toml")
        result = self.tool.run("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opencode-dev [options]", result.stdout)
        self.assertIn("/connect", result.stdout)
        self.assertNotIn("--ide", result.stdout)
        self.assertNotIn("claude", result.stdout.lower())


class Launch(unittest.TestCase):
    """A launch driven to the session exec against a stub engine and a local listing."""

    def setUp(self):
        self.world, self.tool = an_opencode_host(self)
        self.tool.name_the_host()
        self.world.put_engine_on_path()
        self.peer_port = a_model_server(self)

    def launch(self, *flags: str):
        write_ow_policy(
            self.tool,
            f'\n[open-weight]\npeer = "127.0.0.1"\nport = {self.peer_port}\n'
            '[open-weight.models]\n"claude-opus-5.6" = "glm-5.3:cloud"\n',
        )
        result, record = self.tool.launch(*flags)
        return result, record.splitlines()

    def session_run(self, calls: list[str]) -> str:
        return next(c for c in calls if c.startswith("run --rm"))

    def session_exec(self, calls: list[str]) -> str:
        return next(c for c in calls if c.startswith("exec -i "))

    def test_the_session_command_runs_the_prepare_step_then_opencode(self):
        # sh -c '<prepare>' sh opencode: the placeholder keeps $0 off the
        # binary, so the prepare step's `exec "$@"` still names it.
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        exec_call = self.session_exec(calls)
        self.assertIn(" sh -c ", exec_call)
        self.assertIn('exec "$@" sh opencode', exec_call)
        self.assertIn("opencode service set disabled true", exec_call)

    def test_the_session_gets_https_proxy_variables_only(self):
        _, calls = self.launch()
        run = self.session_run(calls)
        self.assertIn("-e HTTPS_PROXY=http://proxy:3128", run)
        self.assertIn("-e https_proxy=http://proxy:3128", run)
        self.assertNotIn("-e HTTP_PROXY=", run)
        self.assertNotIn("-e http_proxy=", run)

    def test_the_settings_document_is_an_environment_variable_not_an_argument(self):
        _, calls = self.launch()
        self.assertIn("-e OPENCODE_CONFIG_CONTENT={", self.session_run(calls))
        self.assertNotIn("--settings", self.session_exec(calls))

    def test_no_permission_mode_is_injected(self):
        _, calls = self.launch()
        self.assertNotIn("--permission-mode", self.session_exec(calls))

    def test_no_telemetry_variable_is_declared(self):
        _, calls = self.launch()
        self.assertNotIn("DISABLE_TELEMETRY", self.session_run(calls))

    def test_no_credential_variable_or_mount_is_added(self):
        _, calls = self.launch()
        run = self.session_run(calls)
        self.assertNotIn("SECURESTORAGE", run)
        self.assertNotIn(f"{self.tool.data}/auth", run)

    def test_the_per_run_shadows_are_mounted_from_the_run_directory(self):
        _, calls = self.launch()
        run = self.session_run(calls)
        for shadow in RUN_SHADOWS:
            with self.subTest(shadow=shadow):
                self.assertRegex(
                    run,
                    rf"{re.escape(str(self.tool.data))}/run/{SOME_HOST_ID}\.[0-9]+\.[A-Za-z0-9]+/state/{shadow}:",
                )

    def test_the_data_shadow_is_keyed_by_project_and_separate_under_ow(self):
        key = project_key(self.world.project)
        _, plain = self.launch()
        _, open_weight = self.launch("--ow")
        self.assertIn(f"/state/opencode-data/{key}:", self.session_run(plain))
        self.assertIn(f"/state/opencode-data/{key}.ow:", self.session_run(open_weight))
        self.assertNotIn(f"/state/opencode-data/{key}:", self.session_run(open_weight))

    def test_under_ow_the_peer_is_the_provider(self):
        result, calls = self.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        run = self.session_run(calls)
        self.assertIn('"baseURL":"http://proxy:3129/v1"', run)
        self.assertIn('"modelID":"glm-5.3:cloud"', run)
        self.assertIn("NO_PROXY=localhost,127.0.0.1,proxy", run)
        self.assertIn(
            "inference requests only (POST /v1/chat/completions)", result.stderr
        )
        self.assertIn(
            "a data shadow apart from the one that holds this project's provider login",
            result.stderr,
        )

    def test_the_parents_of_each_nested_root_are_operator_owned_tmpfs(self):
        # The engine would create ~/.cache and ~/.local root-owned inside the
        # home tmpfs, and the Go build cache beside ~/.cache/opencode would fail.
        _, calls = self.launch()
        run = self.session_run(calls)
        owner = f"uid={os.getuid()},gid={os.getgid()}"
        for parent in (".config", ".local", ".local/share", ".local/state", ".cache"):
            with self.subTest(parent=parent):
                self.assertRegex(
                    run,
                    rf"--tmpfs {re.escape(str(self.world.home / parent))}:\S*mode=700,{owner}( |$)",
                )

    def test_a_launch_on_cloud_tags_says_prompts_leave_through_the_peer(self):
        result, _ = self.launch("--ow")
        self.assertIn("--ow note: a cloud tag", result.stderr)

    def test_the_run_directory_is_removed_after_the_launch(self):
        self.launch()
        run_dir = self.tool.data / "run"
        self.assertEqual(list(run_dir.rglob("*")) if run_dir.exists() else [], [])


if __name__ == "__main__":
    unittest.main()
