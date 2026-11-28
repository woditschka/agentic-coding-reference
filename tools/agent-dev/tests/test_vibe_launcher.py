#!/usr/bin/env python3
"""Tests for the vibe-dev command through the shipped scripts: the plan, the settings variables, the prepare step and the launch."""

import http.server
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest

import agent_dev_profiles as p
from agent_dev_config import project_shadow_key

from tests.test_launcher import _Listing, ps_stub, write_executable

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
LAUNCHER = TOOLS_DIR / "vibe-dev"
POLICY = TOOLS_DIR / "vibe-dev.toml"
LAUNCH_TIMEOUT_S = 60

SOME_HOST_ID = "testhost"
SOME_ALIAS = "mistral-large-4-0"
SOME_TAG = "glm-5.3:cloud"
SOME_HOST_KEY = "host-key-that-must-stay-on-the-host"
# The shipped policy without its [open-weight] table, which is its last table.
POLICY_WITHOUT_OW = POLICY.read_text().split("\n[open-weight]\n")[0] + "\n"
OW_TABLE = f'\n[open-weight]\n[open-weight.models]\n"{SOME_ALIAS}" = "{SOME_TAG}"\n'
DISCARDED = "private shadow, discarded on exit"
READ_ONLY = "shared from host - read only"
READ_WRITE = "shared from host"
# What the session exports on every launch, and what --ow adds.
PLAIN_VARIABLES = {
    "VIBE_ENABLE_UPDATE_CHECKS": "false",
    "VIBE_EXPERIMENTS__ENABLE": "false",
}
# The separators the stub engine writes between arguments and between calls.
ARG_END = "\x1f"
CALL_END = "\x1e"
# Prints the environment and the working directory of the process the prepare
# step ends in, one NUL-terminated record each.
ENV_PROBE = (
    "import os, sys\n"
    "for k, v in os.environ.items():\n"
    "    sys.stdout.write(k + '=' + v + '\\0')\n"
)


# Prints the working directory and the two arguments after $0.
ECHO_ARGS = 'pwd -P; echo "$1|$2"'
ARGS = ("x", "a b", "*")


def project_key(path: pathlib.Path) -> str:
    """Return the per-project shadow key the launcher derives from the physical path."""
    return project_shadow_key(str(path))


def argv_stub() -> str:
    """Accept every call and record its exact arguments; answer the subnet read."""
    # The settings variable carries line feeds, so a record that joined the
    # arguments with spaces could not be split back into calls.
    return (
        "#!/usr/bin/env bash\n"
        "{ printf '%s\\037' \"$@\"; printf '\\036'; } >> \"$DOCKER_LOG\"\n"
        '[ "$1" = context ] && exit 1\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


def prepare_shells() -> list[str]:
    """Name the shells the prepare step is driven with: the host's sh, and dash when present."""
    # The session's sh is dash (Debian); the host's may be another shell.
    return ["sh", *(["dash"] if shutil.which("dash") else [])]


def mktemp_stub() -> str:
    """Create an untemplated directory under TMPDIR; pass every other call through."""
    # The build verb asks for `mktemp -d` with no template. macOS then picks
    # the per-user temp directory whatever TMPDIR says, outside the fixture.
    return (
        "#!/bin/sh\n"
        'PATH="${PATH#*:}"\n'
        'if [ "$#" = 1 ] && [ "$1" = -d ]; then exec mktemp -d "$TMPDIR/ctx.XXXXXX"; fi\n'
        'exec mktemp "$@"\n'
    )


def run_prepare(
    home: pathlib.Path, cwd: pathlib.Path, document: str | None, shell: str = "sh"
) -> subprocess.CompletedProcess[str]:
    """Run the profile's prepare step as the session does, ending in an environment probe."""
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home)}
    if document is not None:
        env[p.VIBE_SETTINGS_ENV] = document
    return subprocess.run(
        [shell, "-c", p.VIBE.prepare, "sh", sys.executable, "-I", "-c", ENV_PROBE],
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=LAUNCH_TIMEOUT_S,
        check=False,
    )


def probed_environment(result: subprocess.CompletedProcess[str]) -> dict[str, str]:
    """Read the probe's records back into a mapping."""
    records = [r for r in result.stdout.split("\0") if r]
    return dict(record.split("=", 1) for record in records)


class VibeLauncher(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.data = self.tmp / "data"
        self.project = self.tmp / "project"
        for d in (self.home, self.data, self.project):
            d.mkdir(parents=True)
        vibe = self.home / ".vibe"
        for name in ("agents", "hooks", "plugins", "prompts", "skills", "logs/session"):
            (vibe / name).mkdir(parents=True)
        for name in (
            "AGENTS.md",
            "hooks.toml",
            "skills.toml",
            "config.toml",
            "vibehistory",
        ):
            (vibe / name).write_text("")
        (vibe / ".env").write_text(f"MISTRAL_API_KEY={SOME_HOST_KEY}\n")
        (vibe / "trusted_folders.toml").write_text(
            'trusted = ["/somewhere/else"]\nuntrusted = []\n'
        )
        agents = self.home / ".agents"
        (agents / "skills").mkdir(parents=True)
        (agents / "notes").mkdir()
        self.write_policy()

    def write_policy(self, ow_table: str | None = None) -> None:
        """Install the shipped policy, or the shipped policy with this [open-weight] table in its place."""
        text = POLICY.read_text() if ow_table is None else POLICY_WITHOUT_OW + ow_table
        (self.data / "vibe-dev.toml").write_text(text)

    def env(self) -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self.home),
            "VIBE_DEV_HOME": str(self.data),
            "TMPDIR": str(self.tmp),
            # The sibling tools' data dirs are fenced too; keep them outside
            # every path a test mounts.
            "CLAUDE_DEV_HOME": str(self.tmp / "claude-data"),
            "OPENCODE_DEV_HOME": str(self.tmp / "opencode-data"),
        }

    def run_command(self, *args: str, cwd: pathlib.Path | None = None):
        return subprocess.run(
            [str(LAUNCHER), *args],
            cwd=str(cwd or self.project),
            env=self.env(),
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def access(self, *flags: str):
        return self.run_command("access", *flags)

    def rows(self, result) -> dict[str, str]:
        """Map each destination row of the mount table to its note."""
        table = {}
        for line in result.stdout.splitlines():
            parts = line.split(None, 2)
            if len(parts) == 3 and parts[0] in ("rw", "ro"):
                table[parts[1]] = parts[2]
        return table


class Plan(VibeLauncher):
    def test_the_vibe_home_is_a_private_shadow_for_this_project_alone(self):
        note = self.rows(self.access())["~/.vibe"]
        self.assertTrue(note.startswith("private shadow <-"), note)
        self.assertTrue(note.endswith(project_key(self.project)), note)

    def test_under_ow_the_vibe_home_is_a_different_shadow(self):
        plain = self.rows(self.access())["~/.vibe"]
        open_weight = self.rows(self.access("--ow"))["~/.vibe"]
        self.assertNotEqual(plain, open_weight)
        self.assertTrue(
            open_weight.endswith(project_key(self.project) + ".ow"), open_weight
        )

    def test_the_agents_home_is_discarded_with_the_session(self):
        self.assertEqual(self.rows(self.access())["~/.agents"], DISCARDED)

    def test_every_named_share_the_host_has_crosses_read_only(self):
        rows = self.rows(self.access())
        shared = [f"~/.vibe/{name}" for name in p.VIBE.roots[0].share_ro]
        self.assertEqual(len(shared), 8)
        for path in (*shared, "~/.agents/skills"):
            with self.subTest(path=path):
                self.assertEqual(rows[path], READ_ONLY)

    def test_a_share_the_host_lacks_is_not_mounted(self):
        shutil.rmtree(self.home / ".vibe" / "plugins")
        (self.home / ".vibe" / "skills.toml").unlink()
        rows = self.rows(self.access())
        self.assertNotIn("~/.vibe/plugins", rows)
        self.assertNotIn("~/.vibe/skills.toml", rows)

    def test_nothing_under_either_root_is_shared_read_write(self):
        # The session store holds every project's sessions, so no part of it
        # crosses; the project directory is the one writable share.
        rows = self.rows(self.access())
        writable = [path for path, note in rows.items() if note == READ_WRITE]
        self.assertEqual(writable, [str(self.project)])

    def test_the_key_the_trust_file_the_config_and_the_history_never_cross(self):
        rows = self.rows(self.access())
        for name in (
            ".env",
            "trusted_folders.toml",
            "config.toml",
            "vibehistory",
            "logs",
        ):
            with self.subTest(name=name):
                self.assertNotIn(f"~/.vibe/{name}", rows)

    def test_nothing_else_of_the_agents_home_crosses(self):
        self.assertNotIn("~/.agents/notes", self.rows(self.access()))

    def test_no_separate_credential_directory_exists(self):
        result = self.access()
        self.assertNotIn("credentials (private", result.stdout)
        self.assertFalse((self.data / "auth").exists())

    def test_only_the_per_project_vibe_shadow_persists_under_the_data_dir(self):
        self.access()
        state = self.data / "state"
        self.assertEqual([path.name for path in state.iterdir()], ["vibe-state"])
        self.assertEqual(
            [path.name for path in (state / "vibe-state").iterdir()],
            [project_key(self.project)],
        )

    def test_the_default_allow_list_reaches_the_api_and_no_optional_host(self):
        out = self.access().stdout
        self.assertIn("allow  api.mistral.ai\n", out)
        for optional in (
            "chat.mistral.ai",
            "console.mistral.ai",
            "experiments.mistral.services",
        ):
            with self.subTest(host=optional):
                self.assertNotIn(f"allow  {optional}\n", out)

    def test_a_policy_without_the_api_host_warns_by_name(self):
        text = POLICY.read_text().replace('"api.mistral.ai",', "")
        (self.data / "vibe-dev.toml").write_text(text)
        self.assertIn("api.mistral.ai is not on the allow-list", self.access().stderr)


class FirstRun(VibeLauncher):
    """The key lives in the project's ~/.vibe shadow, so each project starts without one."""

    def test_an_empty_project_shadow_prints_the_setup_hint(self):
        result = self.access()
        self.assertIn("first run in this project", result.stderr)
        self.assertIn("vibe-dev --setup", result.stderr)
        self.assertIn("no key is read from the host", result.stderr)

    def test_a_session_on_a_peer_prints_no_setup_hint(self):
        self.assertNotIn("first run", self.access("--ow").stderr)


class OwPlan(VibeLauncher):
    def test_the_plan_names_the_chat_path_and_the_map(self):
        self.write_policy(OW_TABLE)
        result = self.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("proxy:3129 -> host.docker.internal:11434", result.stdout)
        self.assertIn("allow  POST /v1/chat/completions", result.stdout)
        self.assertIn(f"model  {SOME_TAG} <- {SOME_ALIAS} (session)", result.stdout)

    def test_the_shipped_policy_enables_the_flag_with_its_one_pin_mapped(self):
        result = self.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"model  {SOME_TAG} <- {SOME_ALIAS} (session)", result.stdout)
        self.assertEqual(result.stdout.count("model  "), 1, result.stdout)

    def test_the_flag_refuses_by_name_without_a_table(self):
        self.write_policy("")
        result = self.access("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[open-weight] table", result.stderr)
        self.assertIn("vibe-dev.toml", result.stderr)

    def test_a_telemetry_table_is_accepted(self):
        (self.data / "vibe-dev.toml").write_text(
            POLICY_WITHOUT_OW.replace("enabled = false", "enabled = true")
        )
        self.assertEqual(self.access().returncode, 0)


class Fences(VibeLauncher):
    def test_the_ide_bridge_is_not_offered(self):
        result = self.access("--ide")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--ide is not offered by vibe-dev", result.stderr)

    def test_a_project_inside_the_vibe_home_is_refused(self):
        result = self.run_command("access", cwd=self.home / ".vibe" / "skills")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not inside ~/.vibe", result.stderr)

    def test_the_vibe_home_is_refused_as_a_writable_mount(self):
        result = self.access("--rw", str(self.home / ".vibe"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("~/.vibe decides how vibe runs", result.stderr)

    def test_the_agents_home_is_refused_as_a_writable_mount_and_shared_read_only(self):
        agents = str(self.home / ".agents")
        result = self.access("--rw", agents)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("~/.agents decides how vibe runs", result.stderr)
        self.assertEqual(
            self.access("--ro", str(self.home / ".agents" / "notes")).returncode, 0
        )

    def test_a_project_inside_the_agents_home_is_refused(self):
        result = self.run_command("access", cwd=self.home / ".agents" / "notes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not inside ~/.agents", result.stderr)

    def test_the_data_dir_is_refused_in_both_directions(self):
        for target, needle in ((self.data, "may not mount"), (self.tmp, "it contains")):
            with self.subTest(target=target.name):
                result = self.access("--rw", str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(needle, result.stderr)


class Help(VibeLauncher):
    def test_help_is_the_commands_own_usage_and_needs_no_config(self):
        (self.data / "vibe-dev.toml").write_text("not = = toml")
        result = self.run_command("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("vibe-dev [options]", result.stdout)
        self.assertIn("vibe-dev --setup", result.stdout)
        self.assertNotIn("--ide", result.stdout)

    def test_help_says_the_classifier_is_no_sandbox(self):
        out = " ".join(self.run_command("help").stdout.split())
        self.assertIn("smart-approve` is a classifier, not a sandbox", out)
        self.assertIn("The container and the proxy are the confinement", out)

    def test_help_says_trust_is_vibes_own_prompt_and_names_the_headless_flag(self):
        out = " ".join(self.run_command("help").stdout.split())
        self.assertIn("The launcher trusts no folder", out)
        self.assertIn("--trust", out)


class Launch(VibeLauncher):
    """A launch driven to the session exec against a stub engine and a local listing."""

    def setUp(self):
        super().setUp()
        self.bin_dir = self.tmp / "bin"
        self.bin_dir.mkdir()
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")
        self.log = self.tmp / "docker.log"
        write_executable(self.bin_dir / "ps", ps_stub())
        write_executable(self.bin_dir / "docker", argv_stub())
        write_executable(self.bin_dir / "mktemp", mktemp_stub())
        server = http.server.HTTPServer(("127.0.0.1", 0), _Listing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.peer_port = server.server_address[1]

    def launch(self, *flags: str, policy: str | None = None, **env_extra: str):
        """Run one launch; return the result and every docker call as an argument list."""
        (self.data / "vibe-dev.toml").write_text(
            (policy or POLICY_WITHOUT_OW)
            + f'\n[open-weight]\npeer = "127.0.0.1"\nport = {self.peer_port}\n'
            f'[open-weight.models]\n"{SOME_ALIAS}" = "{SOME_TAG}"\n'
        )
        env = self.env()
        env["PATH"] = f"{self.bin_dir}:{env['PATH']}"
        env["DOCKER_LOG"] = str(self.log)
        env.update(env_extra)
        self.log.unlink(missing_ok=True)
        result = subprocess.run(
            [str(LAUNCHER), *flags],
            cwd=str(self.project),
            env=env,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
            stdin=subprocess.DEVNULL,
        )
        text = self.log.read_text() if self.log.exists() else ""
        calls = [
            call.split(ARG_END)[:-1] for call in text.split(CALL_END) if call.strip()
        ]
        return result, calls

    def session_run(self, calls: list[list[str]]) -> list[str]:
        return next(c for c in calls if c[:2] == ["run", "--rm"])

    def session_exec(self, calls: list[list[str]]) -> list[str]:
        return next(c for c in calls if c[:2] == ["exec", "-i"])

    def environment(self, run: list[str]) -> dict[str, str]:
        """Map each `-e NAME=value` of the session's docker run."""
        pairs = [run[i + 1] for i, arg in enumerate(run[:-1]) if arg == "-e"]
        return dict(pair.split("=", 1) for pair in pairs if "=" in pair)

    def document(self, calls: list[list[str]]) -> dict[str, str]:
        """Read the settings variable of a launch as the mapping its lines spell."""
        text = self.environment(self.session_run(calls))[p.VIBE_SETTINGS_ENV]
        return dict(line.split("=", 1) for line in text.splitlines())

    def volumes(self, run: list[str]) -> list[str]:
        return [run[i + 1] for i, arg in enumerate(run[:-1]) if arg == "-v"]

    def test_the_session_command_runs_the_prepare_step_then_vibe(self):
        # sh -c '<prepare>' sh vibe: the placeholder keeps $0 off the binary,
        # so the prepare step's `exec "$@"` still names it.
        result, calls = self.launch("--continue")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.session_exec(calls)[3:],
            ["sh", "-c", p.VIBE.prepare, "sh", "vibe", "--continue"],
        )

    def test_no_approval_policy_is_injected_and_a_passed_one_reaches_vibe(self):
        _, calls = self.launch()
        self.assertEqual(self.session_exec(calls)[-2:], ["sh", "vibe"])
        _, calls = self.launch("--auto-approve")
        self.assertEqual(self.session_exec(calls)[-2:], ["vibe", "--auto-approve"])

    def test_the_settings_variable_declares_two_lookups_off_and_nothing_else(self):
        _, calls = self.launch()
        self.assertEqual(self.document(calls), PLAIN_VARIABLES)

    def test_the_session_gets_https_proxy_variables_only(self):
        _, calls = self.launch()
        env = self.environment(self.session_run(calls))
        self.assertEqual(env["HTTPS_PROXY"], "http://proxy:3128")
        self.assertEqual(env["https_proxy"], "http://proxy:3128")
        self.assertNotIn("HTTP_PROXY", env)
        self.assertNotIn("http_proxy", env)

    def test_telemetry_is_declared_off_unless_the_policy_lifts_it(self):
        _, calls = self.launch()
        env = self.environment(self.session_run(calls))
        self.assertEqual(env["VIBE_ENABLE_TELEMETRY"], "false")
        lifted = POLICY_WITHOUT_OW.replace("enabled = false", "enabled = true")
        _, calls = self.launch(policy=lifted)
        self.assertNotIn(
            "VIBE_ENABLE_TELEMETRY", self.environment(self.session_run(calls))
        )

    def test_a_key_in_the_launchers_environment_reaches_no_docker_call(self):
        _, calls = self.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertTrue(calls)
        for call in calls:
            for arg in call:
                self.assertNotIn(SOME_HOST_KEY, arg)
                self.assertNotIn("MISTRAL_API_KEY", arg)

    def test_no_host_file_of_the_vibe_home_is_mounted_writable(self):
        _, calls = self.launch()
        host_vibe = str(self.home / ".vibe") + "/"
        from_host = [
            v for v in self.volumes(self.session_run(calls)) if v.startswith(host_vibe)
        ]
        self.assertTrue(from_host)
        self.assertEqual([v for v in from_host if not v.endswith(":ro")], [])

    def test_the_vibe_shadow_is_keyed_by_project_and_separate_under_ow(self):
        key = project_key(self.project)
        _, plain = self.launch()
        _, open_weight = self.launch("--ow")
        target = f":{self.home}/.vibe"
        self.assertIn(
            f"{self.data}/state/vibe-state/{key}{target}",
            self.volumes(self.session_run(plain)),
        )
        self.assertIn(
            f"{self.data}/state/vibe-state/{key}.ow{target}",
            self.volumes(self.session_run(open_weight)),
        )
        self.assertNotIn(
            f"{self.data}/state/vibe-state/{key}{target}",
            self.volumes(self.session_run(open_weight)),
        )

    def test_the_agents_shadow_is_mounted_from_the_run_directory(self):
        _, calls = self.launch()
        pattern = (
            rf"{re.escape(str(self.data))}/run/{SOME_HOST_ID}\.[0-9]+\.[A-Za-z0-9]+"
            rf"/state/vibe-agents:{re.escape(str(self.home))}/\.agents"
        )
        self.assertTrue(
            [
                v
                for v in self.volumes(self.session_run(calls))
                if re.fullmatch(pattern, v)
            ]
        )

    def test_under_ow_the_peer_is_the_provider_and_stays_off_the_forward_port(self):
        result, calls = self.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        document = self.document(calls)
        self.assertIn('"api_base":"http://proxy:3129/v1"', document["VIBE_PROVIDERS"])
        self.assertIn(f'"name":"{SOME_TAG}"', document["VIBE_MODELS"])
        self.assertEqual(document["VIBE_ACTIVE_MODEL"], SOME_ALIAS)
        env = self.environment(self.session_run(calls))
        self.assertEqual(env["NO_PROXY"], "localhost,127.0.0.1,proxy")
        self.assertIn(
            "inference requests only (POST /v1/chat/completions)", result.stderr
        )
        self.assertIn(
            "a data shadow apart from the one that holds this project's Mistral login",
            result.stderr,
        )

    def test_the_prepare_step_exports_exactly_the_document_the_launch_delivers(self):
        # The two halves of the delivery, joined: the variable from the docker
        # run and the snippet from the docker exec, run as the session runs them.
        _, calls = self.launch("--ow")
        text = self.environment(self.session_run(calls))[p.VIBE_SETTINGS_ENV]
        snippet = self.session_exec(calls)[5]
        scratch = self.tmp / "session-home"
        scratch.mkdir()
        result = subprocess.run(
            ["sh", "-c", snippet, "sh", sys.executable, "-I", "-c", ENV_PROBE],
            cwd=str(self.project),
            env={
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": str(scratch),
                p.VIBE_SETTINGS_ENV: text,
            },
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        seen = probed_environment(result)
        exported = {k: v for k, v in seen.items() if k.startswith("VIBE_")}
        self.assertEqual(exported, self.document(calls))
        self.assertFalse((scratch / ".vibe").exists())

    def test_the_launch_writes_no_trust_file_into_the_project_shadow(self):
        # Vibe's own prompt decides; a launcher-written file would let a
        # repository's hooks run before anyone answered.
        self.launch()
        shadow = self.data / "state" / "vibe-state" / project_key(self.project)
        self.assertFalse((shadow / "trusted_folders.toml").exists())

    def test_a_passed_trust_flag_reaches_vibe_and_none_is_injected(self):
        _, calls = self.launch()
        self.assertNotIn("--trust", self.session_exec(calls))
        _, calls = self.launch("-p", "hi", "--trust")
        self.assertEqual(self.session_exec(calls)[-4:], ["vibe", "-p", "hi", "--trust"])

    def test_a_build_installs_the_pinned_release_unless_the_variable_names_another(
        self,
    ):
        _, calls = self.launch("build")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn(f"VIBE_VERSION={p.VIBE_VERSION}", build)
        _, calls = self.launch("build", VIBE_DEV_VIBE_VERSION="9.8.7")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn("VIBE_VERSION=9.8.7", build)
        self.assertNotIn(f"VIBE_VERSION={p.VIBE_VERSION}", build)

    def test_the_run_directory_is_removed_after_the_launch(self):
        self.launch()
        run_dir = self.data / "run"
        self.assertEqual(list(run_dir.rglob("*")) if run_dir.exists() else [], [])


class PrepareStep(unittest.TestCase):
    """The snippet the session runs before vibe, driven with the host's sh and with dash when present."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.project = self.tmp / "project"
        self.home.mkdir()
        self.project.mkdir()

    def prepared(self, document: str | None, shell: str):
        result = run_prepare(self.home, self.project, document, shell)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def test_each_line_is_exported_as_literal_text(self):
        # Spaces, quotes, a glob, a dollar sign, a command substitution and a
        # semicolon: none is expanded, split or run.
        value = '[{"a b":"*"}] $HOME $(touch pwned) `touch pwned`; touch pwned'
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                result = self.prepared(f"VIBE_A={value}\nVIBE_B=second=value", shell)
                seen = probed_environment(result)
                self.assertEqual(seen["VIBE_A"], value)
                self.assertEqual(seen["VIBE_B"], "second=value")
                self.assertFalse((self.project / "pwned").exists())

    def test_a_line_that_is_a_glob_matching_a_project_file_is_not_expanded(self):
        (self.project / "VIBE_A=from-a-file-name").write_text("")
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                seen = probed_environment(self.prepared("VIBE_A=*", shell))
                self.assertEqual(seen["VIBE_A"], "*")

    def test_the_settings_variable_itself_does_not_reach_vibe(self):
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                seen = probed_environment(self.prepared("VIBE_A=1", shell))
                self.assertNotIn(p.VIBE_SETTINGS_ENV, seen)

    def test_an_absent_document_still_starts_the_tool(self):
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                seen = probed_environment(self.prepared(None, shell))
                self.assertEqual(seen["HOME"], str(self.home))

    def test_the_step_writes_nothing_under_the_home_directory(self):
        # No trust file, and no ~/.vibe created on Vibe's behalf.
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                self.prepared("VIBE_A=1", shell)
                self.assertEqual(list(self.home.iterdir()), [])

    def test_the_tool_starts_in_the_launch_directory_with_its_arguments(self):
        for shell in prepare_shells():
            with self.subTest(interpreter=shell):
                result = subprocess.run(
                    [shell, "-c", p.VIBE.prepare, "sh", "sh", "-c", ECHO_ARGS, *ARGS],
                    cwd=str(self.project),
                    env={
                        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                        "HOME": str(self.home),
                    },
                    capture_output=True,
                    text=True,
                    timeout=LAUNCH_TIMEOUT_S,
                    check=False,
                )
                self.assertEqual(
                    result.stdout.splitlines(), [str(self.project), "a b|*"]
                )


if __name__ == "__main__":
    unittest.main()
