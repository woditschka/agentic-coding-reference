#!/usr/bin/env python3
"""Tests for the vibe-dev command through the shipped scripts: the plan, the settings variables, the prepare step and the launch."""

import http.server
import os
import pathlib
import pty
import re
import select
import shutil
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unittest

import agent_dev_profiles as p
from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe
from tests.test_launcher import _Listing, ps_stub, write_executable

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
LAUNCHER = TOOLS_DIR / "vibe-dev"
POLICY = TOOLS_DIR / "vibe-dev.toml"
LAUNCH_TIMEOUT_S = 60
HIDDEN_ENTRY_POLL_S = 0.01

SOME_HOST_ID = "testhost"
SOME_ALIAS = "mistral-5-flash"
SOME_TAG = "glm-5.3:cloud"
SOME_HOST_KEY = "host-key-that-must-stay-on-the-host"
SOME_HELD_KEY = "held-key-for-every-project"
SOME_TYPED_KEY = "key-typed-at-the-prompt"
SOME_PROJECT_KEY = "key-of-this-project-alone"
KEY_SERVICE = "vibe-dev"
KEY_ACCOUNT = "mistral-api-key"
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
    "VIBE_ENABLE_MOUSE_CAPTURE": "false",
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


def security_stub(item: pathlib.Path, log: pathlib.Path) -> str:
    """Stand in for the macOS `security` tool: one item, held in a file, and a record of each call."""
    # The real tool reads the user's own Keychain, which no test may touch.
    return (
        "#!/bin/sh\n"
        f"item='{item}'\n"
        f"{{ printf '%s\\037' \"$@\"; printf '\\036'; }} >> '{log}'\n"
        'case "$1" in\n'
        "  find-generic-password)\n"
        '    [ -f "$item" ] || exit 44\n'
        '    for a in "$@"; do [ "$a" = -w ] && { cat "$item"; exit 0; }; done\n'
        "    exit 0;;\n"
        f"  add-generic-password) printf '%s\\n' '{SOME_TYPED_KEY}' > \"$item\"; exit 0;;\n"
        '  delete-generic-password) rm -f "$item"; exit 0;;\n'
        "esac\n"
        "exit 1\n"
    )


def key_seeing_stub() -> str:
    """Record each call as argv_stub does, and the key variable each call's environment carries."""
    return argv_stub().replace(
        "exit 0\n",
        'printf \'%s=%s\\n\' "$1" "${MISTRAL_API_KEY-}" >> "$DOCKER_LOG.keys"\nexit 0\n',
    )


def path_without(command: str, farm: pathlib.Path) -> str:
    """Return PATH with the command hidden: its directories replaced by link farms that omit it."""
    entries = []
    for index, name in enumerate(os.environ.get("PATH", "/usr/bin:/bin").split(":")):
        directory = pathlib.Path(name)
        if not (directory / command).exists():
            entries.append(name)
            continue
        links = farm / str(index)
        links.mkdir(parents=True)
        for tool in directory.iterdir():
            if tool.name != command:
                (links / tool.name).symlink_to(tool)
        entries.append(str(links))
    return ":".join(entries)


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


class VibeLauncherCase(unittest.TestCase):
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
        # Every run finds this `security` first: an empty Keychain of the
        # fixture's own, never the user's.
        self.stubs = self.tmp / "stubs"
        self.stubs.mkdir()
        self.keychain_item = self.tmp / "keychain-item"
        self.security_log = self.tmp / "security.log"
        write_executable(
            self.stubs / "security",
            security_stub(self.keychain_item, self.security_log),
        )
        self.write_policy()

    def hold_in_keychain(self, key: str = SOME_HELD_KEY) -> None:
        self.keychain_item.write_text(f"{key}\n")

    def hold_in_file(self, key: str = SOME_HELD_KEY) -> pathlib.Path:
        path = self.data / "auth" / KEY_ACCOUNT
        path.parent.mkdir(mode=0o700)
        path.write_text(f"{key}\n")
        path.chmod(0o600)
        return path

    def project_shadow(self) -> pathlib.Path:
        return self.data / "state" / "vibe-state" / project_key(self.project)

    def hold_in_project(
        self, text: str = f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n"
    ) -> pathlib.Path:
        """Write the key file of this project's own shadow and return its path."""
        shadow = self.project_shadow()
        shadow.mkdir(parents=True, exist_ok=True)
        (shadow / ".env").write_text(text)
        return shadow / ".env"

    def hold_in_another_project(self, name: str = "another-0123456789abcdef"):
        """Write a key file into the shadow of a project other than this one."""
        shadow = self.data / "state" / "vibe-state" / name
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        return shadow / ".env"

    def answer_at_prompt(
        self,
        prompt_end: bytes,
        typed: str,
        env: dict[str, str],
        *args: str,
        hidden: bool = False,
    ) -> tuple[int, str]:
        """Run the command on a pseudo-terminal, type one line at its prompt, return status and stderr.

        A hidden prompt is answered once the terminal's echo is off.
        """
        try:
            master, slave = pty.openpty()
        except OSError as error:
            self.skipTest(f"no pseudo-terminal to type at: {error}")
        self.addCleanup(os.close, master)
        process = subprocess.Popen(
            [str(LAUNCHER), *args],
            cwd=str(self.project),
            env=env,
            stdin=slave,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        self.addCleanup(process.stderr.close)
        self.addCleanup(process.kill)
        os.close(slave)
        prompt = b""
        while not prompt.endswith(prompt_end):
            ready, _, _ = select.select([process.stderr], [], [], LAUNCH_TIMEOUT_S)
            self.assertTrue(ready, f"no prompt within the timeout: {prompt!r}")
            chunk = os.read(process.stderr.fileno(), 1024)
            self.assertTrue(chunk, f"the command ended before its prompt: {prompt!r}")
            prompt += chunk
        if hidden:
            self.wait_for_hidden_entry(master, process)
        os.write(master, f"{typed}\n".encode())
        try:
            _, rest = process.communicate(timeout=LAUNCH_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            self.fail(f"the command did not end after the typed line: {prompt!r}")
        return process.returncode, prompt.decode() + rest.decode()

    def wait_for_hidden_entry(self, master: int, process: subprocess.Popen) -> None:
        """Return once the command reads its hidden entry: the terminal's echo is off.

        The shell prints its prompt, then turns the echo off, and that switch
        discards what was typed before it. A line typed on the prompt alone is
        lost whenever it arrives between the two.
        """
        deadline = time.monotonic() + LAUNCH_TIMEOUT_S
        while termios.tcgetattr(master)[3] & termios.ECHO:
            self.assertIsNone(process.poll(), "the command ended at its prompt")
            self.assertLess(
                time.monotonic(), deadline, "the prompt never hid its entry"
            )
            time.sleep(HIDDEN_ENTRY_POLL_S)

    def security_calls(self) -> list[list[str]]:
        text = self.security_log.read_text() if self.security_log.exists() else ""
        return [c.split(ARG_END)[:-1] for c in text.split(CALL_END) if c.strip()]

    def write_policy(self, ow_table: str | None = None) -> None:
        """Install the shipped policy, or the shipped policy with this [open-weight] table in its place."""
        text = POLICY.read_text() if ow_table is None else POLICY_WITHOUT_OW + ow_table
        (self.data / "vibe-dev.toml").write_text(text)

    def env(self) -> dict[str, str]:
        return {
            "PATH": f"{self.stubs}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "VIBE_DEV_HOME": str(self.data),
            "TMPDIR": str(self.tmp),
            # The sibling tools' data dirs are fenced too; keep them outside
            # every path a test mounts.
            "CLAUDE_DEV_HOME": str(self.tmp / "claude-data"),
            "OPENCODE_DEV_HOME": str(self.tmp / "opencode-data"),
        }

    def run_command(
        self, *args: str, cwd: pathlib.Path | None = None, **env_extra: str
    ):
        return subprocess.run(
            [str(LAUNCHER), *args],
            cwd=str(cwd or self.project),
            env={**self.env(), **env_extra},
            # Never the caller's terminal: the key verb asks at one when
            # projects hold keys of their own.
            stdin=subprocess.DEVNULL,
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


class Plan(VibeLauncherCase):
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
        err = self.access().stderr
        self.assertIn("api.mistral.ai is not on the allow-list", err)
        self.assertIn("--allow api.mistral.ai", err)


class FirstRun(VibeLauncherCase):
    """A session with no key anywhere is told how to store one for every project."""

    def test_a_launch_with_no_key_stored_prints_the_key_hint(self):
        result = self.access()
        self.assertIn("no Mistral key is stored", result.stderr)
        self.assertIn("vibe-dev key", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_a_held_key_prints_no_hint(self):
        self.hold_in_keychain()
        self.assertNotIn("no Mistral key is stored", self.access().stderr)

    def test_a_session_on_a_peer_prints_no_hint_and_plans_no_key(self):
        self.hold_in_keychain()
        result = self.access("--ow")
        self.assertNotIn("key is stored", result.stderr)
        self.assertNotIn("\nkey:", result.stdout)


class KeyPlan(VibeLauncherCase):
    """The plan names the key the next session runs with, and never reads it."""

    def test_a_keychain_item_is_named_by_service_and_account(self):
        self.hold_in_keychain()
        result = self.access()
        self.assertIn("read from the macOS Keychain", result.stdout)
        self.assertIn(f"service {KEY_SERVICE}, account {KEY_ACCOUNT}", result.stdout)
        self.assertIn("passed as MISTRAL_API_KEY; never mounted", result.stdout)

    def test_the_plan_asks_for_the_items_attributes_and_never_its_value(self):
        self.hold_in_keychain()
        result = self.access()
        calls = self.security_calls()
        self.assertTrue(calls)
        for call in calls:
            self.assertNotIn("-w", call)
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)

    def test_a_key_file_serves_where_the_keychain_holds_none(self):
        self.hold_in_file()
        result = self.access()
        self.assertIn(
            str(self.data / "auth" / KEY_ACCOUNT),
            result.stdout,
        )
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)

    def test_a_key_file_others_can_read_is_refused_and_named(self):
        path = self.hold_in_file()
        path.chmod(0o644)
        result = self.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertNotIn("passed as MISTRAL_API_KEY", result.stdout)

    def test_a_key_file_with_an_access_control_list_is_refused(self):
        path = self.hold_in_file()
        # `ls` marks a file that carries a list with a `+` after its mode.
        write_executable(
            self.stubs / "ls",
            f"#!/bin/sh\necho '-rw-------+ 1 owner staff 27 Jan  1 00:00 {path}'\n",
        )
        result = self.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_a_list_behind_the_extended_attribute_mark_is_refused(self):
        path = self.hold_in_file()
        # macOS prints `@` for a file with extended attributes, list or not;
        # the long listing then carries one numbered line per entry.
        write_executable(
            self.stubs / "ls",
            f"#!/bin/sh\necho '-rw-------@ 1 owner staff 27 Jan  1 00:00 {path}'\n"
            "echo ' 0: group:everyone allow read'\n",
        )
        result = self.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_the_keychain_outranks_the_key_file(self):
        self.hold_in_keychain()
        self.hold_in_file("another-key")
        self.assertIn("read from the macOS Keychain", self.access().stdout)

    def test_a_projects_own_key_keeps_the_held_key_out(self):
        self.hold_in_keychain()
        shadow = self.project_shadow()
        shadow.mkdir(parents=True)
        for line in (
            f"MISTRAL_API_KEY='{SOME_PROJECT_KEY}'",
            f'export MISTRAL_API_KEY="{SOME_PROJECT_KEY}"',
            f"MISTRAL_API_KEY = {SOME_PROJECT_KEY}",
        ):
            with self.subTest(line=line):
                (shadow / ".env").write_text(f"{line}\n")
                result = self.access()
                self.assertIn("key: this project's own", result.stdout)
                self.assertNotIn("Keychain", result.stdout)

    def test_an_empty_key_line_in_the_project_shadow_is_no_project_key(self):
        self.hold_in_keychain()
        shadow = self.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text("MISTRAL_API_KEY=\nHTTPS_PROXY=http://x\n")
        self.assertIn("read from the macOS Keychain", self.access().stdout)

    def test_a_comment_or_a_reference_to_a_variable_is_no_project_key(self):
        self.hold_in_keychain()
        for line in ("MISTRAL_API_KEY= # none", "MISTRAL_API_KEY=${MISTRAL_API_KEY}"):
            with self.subTest(line=line):
                self.hold_in_project(f"{line}\n")
                self.assertIn("read from the macOS Keychain", self.access().stdout)

    def test_the_hosts_own_vibe_key_file_is_never_the_source(self):
        # The fixture's ~/.vibe/.env holds a key; only the stores above count.
        result = self.access()
        self.assertIn("key: none stored", result.stdout)


class KeyVerb(VibeLauncherCase):
    """`vibe-dev key` stores one key for every project and `key --forget` removes it."""

    def test_the_keychain_takes_the_key_with_the_value_asked_for_last(self):
        result = self.run_command("key")
        self.assertEqual(result.returncode, 0, result.stderr)
        (call,) = [c for c in self.security_calls() if c[0] == "add-generic-password"]
        self.assertEqual(
            call,
            ["add-generic-password", "-U", "-s", KEY_SERVICE, "-a", KEY_ACCOUNT, "-w"],
        )
        self.assertIn("macOS Keychain", result.stderr)

    def test_storing_in_the_keychain_removes_an_older_key_file(self):
        path = self.hold_in_file()
        self.run_command("key")
        self.assertFalse(path.exists())

    def test_forget_removes_the_item_and_the_file_and_leaves_a_projects_key(self):
        self.hold_in_keychain()
        path = self.hold_in_file()
        shadow = self.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        result = self.run_command("key", "--forget")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.keychain_item.exists())
        self.assertFalse(path.exists())
        self.assertTrue((shadow / ".env").exists())

    def test_forget_says_so_when_the_keychain_keeps_the_item(self):
        self.hold_in_keychain()
        stub = self.stubs / "security"
        stub.write_text(stub.read_text().replace('rm -f "$item"; exit 0', "exit 1"))
        result = self.run_command("key", "--forget")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("the key was not removed", result.stderr)

    def test_an_argument_is_refused_by_name(self):
        result = self.run_command("key", SOME_HELD_KEY)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("key takes no argument but --forget", result.stderr)
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)
        self.assertFalse(self.keychain_item.exists())

    def test_without_a_keychain_a_typed_key_lands_in_an_owner_only_file(self):
        env = self.env()
        env["PATH"] = path_without("security", self.tmp / "farm")
        status, stderr = self.answer_at_prompt(
            b"API key: ", SOME_TYPED_KEY, env, "key", hidden=True
        )
        self.assertEqual(status, 0, stderr)
        path = self.data / "auth" / KEY_ACCOUNT
        self.assertEqual(path.read_text(), f"{SOME_TYPED_KEY}\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertNotIn(SOME_TYPED_KEY, stderr)

    def test_without_a_keychain_and_without_a_terminal_nothing_is_stored(self):
        env = self.env()
        env["PATH"] = path_without("security", self.tmp / "farm")
        result = subprocess.run(
            [str(LAUNCHER), "key"],
            cwd=str(self.project),
            env=env,
            input=f"{SOME_TYPED_KEY}\n",
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("from a terminal", result.stderr)
        self.assertFalse((self.data / "auth").exists())


class ProjectKeys(VibeLauncherCase):
    """A key a project holds itself keeps the held key out; the launcher names it and removes it on request."""

    REMOVE_PROMPT = b"[y/N] "

    def test_storing_a_key_names_each_project_that_holds_its_own(self):
        self.hold_in_project()
        self.hold_in_another_project("another-0123456789abcdef")
        result = self.run_command("key")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(project_key(self.project), result.stderr)
        self.assertIn("another-0123456789abcdef", result.stderr)
        self.assertIn("key --forget-project", result.stderr)

    def test_storing_a_key_without_a_terminal_removes_no_project_key(self):
        path = self.hold_in_project()
        self.run_command("key")
        self.assertIn(SOME_PROJECT_KEY, path.read_text())

    def test_storing_a_key_says_nothing_of_projects_when_none_holds_its_own(self):
        self.hold_in_project("MISTRAL_API_KEY=\n")
        result = self.run_command("key")
        self.assertNotIn("key of their own", result.stderr)

    def test_a_shadow_of_a_session_on_a_peer_is_not_named(self):
        self.hold_in_another_project("another-0123456789abcdef.ow")
        result = self.run_command("key")
        self.assertNotIn("another-0123456789abcdef", result.stderr)

    def test_a_yes_at_the_prompt_removes_every_projects_own_key(self):
        own = self.hold_in_project()
        other = self.hold_in_another_project()
        status, stderr = self.answer_at_prompt(
            self.REMOVE_PROMPT, "y", self.env(), "key"
        )
        self.assertEqual(status, 0, stderr)
        self.assertFalse(own.exists())
        self.assertFalse(other.exists())
        self.assertIn("the project keys are removed", stderr)

    def test_any_other_answer_keeps_every_projects_own_key(self):
        own = self.hold_in_project()
        status, stderr = self.answer_at_prompt(
            self.REMOVE_PROMPT, "", self.env(), "key"
        )
        self.assertEqual(status, 0, stderr)
        self.assertIn(SOME_PROJECT_KEY, own.read_text())
        self.assertIn("the project keys stay", stderr)

    def test_no_output_carries_a_projects_key(self):
        self.hold_in_project()
        result = self.run_command("key")
        self.assertNotIn(SOME_PROJECT_KEY, result.stdout + result.stderr)

    def test_forget_project_removes_this_projects_key_and_keeps_the_other_lines(self):
        for line in (
            f"MISTRAL_API_KEY='{SOME_PROJECT_KEY}'",
            f'export MISTRAL_API_KEY="{SOME_PROJECT_KEY}"',
            f"MISTRAL_API_KEY = {SOME_PROJECT_KEY}",
        ):
            with self.subTest(line=line):
                path = self.hold_in_project(
                    f"HTTPS_PROXY=http://x\n{line}\nNO_PROXY=y\n"
                )
                result = self.run_command("key", "--forget-project")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(path.read_text(), "HTTPS_PROXY=http://x\nNO_PROXY=y\n")
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_forget_project_removes_a_file_that_held_the_key_alone(self):
        path = self.hold_in_project()
        self.run_command("key", "--forget-project")
        self.assertFalse(path.exists())
        self.assertEqual([f.name for f in path.parent.iterdir()], [])

    def test_forget_project_leaves_the_held_key_and_another_projects_key(self):
        self.hold_in_keychain()
        self.hold_in_project()
        other = self.hold_in_another_project()
        result = self.run_command("key", "--forget-project")
        self.assertTrue(self.keychain_item.exists())
        self.assertIn(SOME_PROJECT_KEY, other.read_text())
        self.assertIn("uses the key held for every project", result.stderr)

    def test_forget_project_names_the_key_verb_when_no_key_is_held(self):
        self.hold_in_project()
        result = self.run_command("key", "--forget-project")
        self.assertIn("Run 'vibe-dev key'", result.stderr)

    def test_forget_project_in_a_project_without_a_key_removes_nothing(self):
        other = self.hold_in_another_project()
        result = self.run_command("key", "--forget-project")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("holds no Mistral key of its own", result.stderr)
        self.assertTrue(other.exists())

    def link_in_shadow(self) -> pathlib.Path:
        """Plant a link at the shadow's key file, to a file outside it that names a key."""
        target = self.tmp / "outside.env"
        target.write_text(f"MISTRAL_API_KEY={SOME_HOST_KEY}\nOTHER=1\n")
        shadow = self.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").symlink_to(target)
        return target

    def test_a_link_in_the_shadow_is_no_project_key(self):
        self.hold_in_keychain()
        self.link_in_shadow()
        self.assertIn("read from the macOS Keychain", self.access().stdout)
        self.assertNotIn(project_key(self.project), self.run_command("key").stderr)

    def test_forget_project_never_reads_or_writes_through_a_link(self):
        target = self.link_in_shadow()
        result = self.run_command("key", "--forget-project")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("holds no Mistral key of its own", result.stderr)
        self.assertEqual(
            target.read_text(), f"MISTRAL_API_KEY={SOME_HOST_KEY}\nOTHER=1\n"
        )

    def test_forget_project_creates_nothing_in_the_shadow_but_the_kept_lines(self):
        path = self.hold_in_project(f"KEPT=1\nMISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        self.run_command("key", "--forget-project")
        self.assertEqual([f.name for f in path.parent.iterdir()], [".env"])
        self.assertEqual(path.read_text(), "KEPT=1\n")

    def test_forget_project_leaves_no_work_directory_behind(self):
        self.hold_in_project()
        self.run_command("key", "--forget-project")
        self.assertEqual(list(self.data.glob("key-edit.*")), [])

    def test_a_launch_says_so_when_a_projects_key_wins_over_a_held_one(self):
        self.hold_in_keychain()
        self.hold_in_project()
        result = self.access()
        self.assertIn("this project's own Mistral key is used", result.stderr)
        self.assertIn("key --forget-project", result.stderr)

    def test_a_projects_key_with_no_held_key_prints_no_notice(self):
        self.hold_in_project()
        self.assertNotIn("is used, not the one", self.access().stderr)

    def test_after_forget_project_the_plan_names_the_held_key(self):
        self.hold_in_keychain()
        self.hold_in_project()
        self.run_command("key", "--forget-project")
        self.assertIn("read from the macOS Keychain", self.access().stdout)


class OwPlan(VibeLauncherCase):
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


class Fences(VibeLauncherCase):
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


class Help(VibeLauncherCase):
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


class LaunchCase(VibeLauncherCase):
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


class Launch(LaunchCase):
    """What a launch passes to the engine and the session."""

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

    def test_the_settings_variable_declares_two_lookups_and_mouse_capture_off_and_nothing_else(
        self,
    ):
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

    def test_a_build_installs_the_major_line_unless_the_variable_names_a_release(
        self,
    ):
        _, calls = self.launch("build")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn(f"VIBE_VERSION={p.VIBE_MAJOR}", build)
        _, calls = self.launch("build", VIBE_DEV_VIBE_VERSION="9.8.7")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn("VIBE_VERSION=9.8.7", build)
        self.assertNotIn(f"VIBE_VERSION={p.VIBE_MAJOR}", build)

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


class HeldKeyLaunch(LaunchCase):
    """The held key reaches the tool in the environment of one call, and nothing else carries it."""

    def setUp(self):
        super().setUp()
        write_executable(self.bin_dir / "docker", key_seeing_stub())
        self.keys_seen = pathlib.Path(f"{self.log}.keys")

    def seen(self) -> list[tuple[str, str]]:
        """Pair each docker call's verb with the key its environment carried."""
        lines = self.keys_seen.read_text().splitlines()
        return [tuple(line.split("=", 1)) for line in lines]

    def tool_start(self) -> int:
        """Index the call that starts the tool: the last exec, ahead of the cleanup calls."""
        return max(i for i, (verb, _) in enumerate(self.seen()) if verb == "exec")

    def key_at_tool_start(self) -> str:
        return self.seen()[self.tool_start()][1]

    def keys_elsewhere(self) -> list[str]:
        """List the keys every other docker call's environment carried."""
        start = self.tool_start()
        return [key for i, (_, key) in enumerate(self.seen()) if i != start and key]

    def launch(self, *flags: str, policy: str | None = None, **env_extra: str):
        self.keys_seen.unlink(missing_ok=True)
        return super().launch(*flags, policy=policy, **env_extra)

    def test_the_session_exec_names_the_variable_and_its_environment_holds_the_key(
        self,
    ):
        self.hold_in_keychain()
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        tool = self.session_exec(calls)
        self.assertEqual(tool[1:4], ["-i", "-e", "MISTRAL_API_KEY"])
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_the_key_sits_in_no_argument_and_in_no_other_calls_environment(self):
        self.hold_in_keychain()
        _, calls = self.launch()
        for call in calls:
            for arg in call:
                self.assertNotIn(SOME_HELD_KEY, arg)
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_key_file_reaches_the_tool_the_same_way(self):
        self.hold_in_file()
        _, calls = self.launch()
        self.assertIn("MISTRAL_API_KEY", self.session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_a_session_on_a_peer_gets_no_key(self):
        self.hold_in_keychain()
        _, calls = self.launch("--ow")
        self.assertNotIn("MISTRAL_API_KEY", self.session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), "")
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_projects_own_key_keeps_the_held_key_out_of_the_session(self):
        self.hold_in_keychain()
        shadow = self.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        _, calls = self.launch()
        self.assertNotIn("MISTRAL_API_KEY", self.session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), "")
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_host_variable_is_not_forwarded_when_no_key_is_stored(self):
        _, calls = self.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertNotIn("MISTRAL_API_KEY", self.session_exec(calls))

    def test_a_stored_key_outranks_a_host_variable(self):
        self.hold_in_keychain()
        self.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_an_unreadable_item_starts_the_session_without_a_key_and_says_so(self):
        self.keychain_item.write_text("")
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("MISTRAL_API_KEY", self.session_exec(calls))
        self.assertIn("could not be read", result.stderr)


if __name__ == "__main__":
    unittest.main()
