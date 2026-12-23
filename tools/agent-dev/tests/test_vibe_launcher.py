#!/usr/bin/env python3
"""Tests for the vibe-dev command through the shipped scripts: the plan, the settings variables, the prepare step and the launch."""

import dataclasses
import os
import pathlib
import pty
import re
import select
import shutil
import subprocess
import sys
import termios
import time
import unittest

import agent_dev_profiles as p
from agent_dev_config import project_shadow_key

from tests.marks import parallel_safe
from tests.support import (
    LAUNCH_TIMEOUT_S,
    SOME_HOST_ID,
    SOME_MODEL_TAG,
    TOOLS_DIR,
    Tool,
    World,
    a_folder,
    a_model_server,
    a_tool_world,
    mount_rows,
    write_executable,
)

# Every test here writes only under its own temporary folder and reads the
# source checkout, so the battery runs this file's classes side by side.
suite_mark = parallel_safe

LAUNCHER = TOOLS_DIR / "vibe-dev"
POLICY = TOOLS_DIR / "vibe-dev.toml"
HIDDEN_ENTRY_POLL_S = 0.01

SOME_ALIAS = "mistral-5-flash"
SOME_HOST_KEY = "host-key-that-must-stay-on-the-host"
SOME_HELD_KEY = "held-key-for-every-project"
SOME_TYPED_KEY = "key-typed-at-the-prompt"
SOME_PROJECT_KEY = "key-of-this-project-alone"
KEY_SERVICE = "vibe-dev"
KEY_ACCOUNT = "mistral-api-key"
# The shipped policy without its [open-weight] table, which is its last table.
POLICY_WITHOUT_OW = POLICY.read_text().split("\n[open-weight]\n")[0] + "\n"
OW_TABLE = (
    f'\n[open-weight]\n[open-weight.models]\n"{SOME_ALIAS}" = "{SOME_MODEL_TAG}"\n'
)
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


def mktemp_stub(folder: pathlib.Path) -> str:
    """Create an untemplated directory in the folder; pass every other call through."""
    # The build verb asks for `mktemp -d` with no template. macOS then picks
    # the per-user temp directory whatever TMPDIR says, outside the fixture.
    return (
        "#!/bin/sh\n"
        'PATH="${PATH#*:}"\n'
        f'if [ "$#" = 1 ] && [ "$1" = -d ]; then exec mktemp -d "{folder}/ctx.XXXXXX"; fi\n'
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


class KeyStores:
    """The places a Mistral key can sit on the host: the Keychain, a key file and each project's shadow."""

    def __init__(self, tool: Tool) -> None:
        self.tool = tool
        self.shadows = tool.data / "state" / "vibe-state"
        # Every run finds this `security` first: an empty Keychain of the
        # fixture's own, never the user's.
        self.keychain_item = tool.world.tmp / "keychain-item"
        self.security_log = tool.world.tmp / "security.log"
        write_executable(
            tool.world.stubs / "security",
            security_stub(self.keychain_item, self.security_log),
        )

    def hold_in_keychain(self, key: str = SOME_HELD_KEY) -> None:
        self.keychain_item.write_text(f"{key}\n")

    def hold_in_file(self, key: str = SOME_HELD_KEY) -> pathlib.Path:
        path = self.tool.data / "auth" / KEY_ACCOUNT
        path.parent.mkdir(mode=0o700)
        path.write_text(f"{key}\n")
        path.chmod(0o600)
        return path

    def project_shadow(self) -> pathlib.Path:
        return self.shadows / project_key(self.tool.world.project)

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
        shadow = self.shadows / name
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        return shadow / ".env"

    def security_calls(self) -> list[list[str]]:
        text = self.security_log.read_text() if self.security_log.exists() else ""
        return [c.split(ARG_END)[:-1] for c in text.split(CALL_END) if c.strip()]


@dataclasses.dataclass(frozen=True)
class Prompt:
    """A question the key verb asks, by the end of its text."""

    end: bytes
    hidden: bool = False


KEY_PROMPT = Prompt(b"API key: ", hidden=True)
REMOVE_PROMPT = Prompt(b"[y/N] ")


def answer_key_verb(
    test: unittest.TestCase, tool: Tool, prompt: Prompt, typed: str, **env: str
) -> tuple[int, str]:
    """Run the key verb on a pseudo-terminal, type one line at its prompt, return status and stderr.

    A hidden prompt is answered once the terminal's echo is off.
    """
    try:
        master, slave = pty.openpty()
    except OSError as error:
        test.skipTest(f"no pseudo-terminal to type at: {error}")
    test.addCleanup(os.close, master)
    process = subprocess.Popen(
        [str(LAUNCHER), "key"],
        cwd=str(tool.world.project),
        env=tool.env(**env),
        stdin=slave,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    test.addCleanup(process.stderr.close)
    test.addCleanup(process.kill)
    os.close(slave)
    asked = b""
    while not asked.endswith(prompt.end):
        ready, _, _ = select.select([process.stderr], [], [], LAUNCH_TIMEOUT_S)
        test.assertTrue(ready, f"no prompt within the timeout: {asked!r}")
        chunk = os.read(process.stderr.fileno(), 1024)
        test.assertTrue(chunk, f"the command ended before its prompt: {asked!r}")
        asked += chunk
    if prompt.hidden:
        wait_for_hidden_entry(test, master, process)
    os.write(master, f"{typed}\n".encode())
    try:
        _, rest = process.communicate(timeout=LAUNCH_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        test.fail(f"the command did not end after the typed line: {asked!r}")
    return process.returncode, asked.decode() + rest.decode()


def wait_for_hidden_entry(
    test: unittest.TestCase, master: int, process: subprocess.Popen
) -> None:
    """Return once the command reads its hidden entry: the terminal's echo is off.

    The shell prints its prompt, then turns the echo off, and that switch
    discards what was typed before it. A line typed on the prompt alone is
    lost whenever it arrives between the two.
    """
    deadline = time.monotonic() + LAUNCH_TIMEOUT_S
    while termios.tcgetattr(master)[3] & termios.ECHO:
        test.assertIsNone(process.poll(), "the command ended at its prompt")
        test.assertLess(time.monotonic(), deadline, "the prompt never hid its entry")
        time.sleep(HIDDEN_ENTRY_POLL_S)


def a_vibe_host(test: unittest.TestCase) -> tuple[World, Tool, KeyStores]:
    """Return a host with Vibe and agents homes, the command under its shipped policy, and its empty key stores."""
    world, tool = a_tool_world(test, "vibe-dev")
    vibe = world.home / ".vibe"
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
    agents = world.home / ".agents"
    (agents / "skills").mkdir(parents=True)
    (agents / "notes").mkdir()
    tool.write_policy(POLICY.read_text())
    return world, tool, KeyStores(tool)


def write_ow_policy(tool: Tool, ow_table: str) -> None:
    """Install the shipped policy with this [open-weight] table in its place."""
    tool.write_policy(POLICY_WITHOUT_OW + ow_table)


class Plan(unittest.TestCase):
    def setUp(self):
        self.world, self.tool, _ = a_vibe_host(self)

    def test_the_vibe_home_is_a_private_shadow_for_this_project_alone(self):
        note = mount_rows(self.tool.access())["~/.vibe"]
        self.assertTrue(note.startswith("private shadow <-"), note)
        self.assertTrue(note.endswith(project_key(self.world.project)), note)

    def test_under_ow_the_vibe_home_is_a_different_shadow(self):
        plain = mount_rows(self.tool.access())["~/.vibe"]
        open_weight = mount_rows(self.tool.access("--ow"))["~/.vibe"]
        self.assertNotEqual(plain, open_weight)
        self.assertTrue(
            open_weight.endswith(project_key(self.world.project) + ".ow"), open_weight
        )

    def test_the_agents_home_is_discarded_with_the_session(self):
        self.assertEqual(mount_rows(self.tool.access())["~/.agents"], DISCARDED)

    def test_every_named_share_the_host_has_crosses_read_only(self):
        rows = mount_rows(self.tool.access())
        shared = [f"~/.vibe/{name}" for name in p.VIBE.roots[0].share_ro]
        self.assertEqual(len(shared), 8)
        for path in (*shared, "~/.agents/skills"):
            with self.subTest(path=path):
                self.assertEqual(rows[path], READ_ONLY)

    def test_a_share_the_host_lacks_is_not_mounted(self):
        shutil.rmtree(self.world.home / ".vibe" / "plugins")
        (self.world.home / ".vibe" / "skills.toml").unlink()
        rows = mount_rows(self.tool.access())
        self.assertNotIn("~/.vibe/plugins", rows)
        self.assertNotIn("~/.vibe/skills.toml", rows)

    def test_nothing_under_either_root_is_shared_read_write(self):
        # The session store holds every project's sessions, so no part of it
        # crosses; the project directory is the one writable share.
        rows = mount_rows(self.tool.access())
        writable = [path for path, note in rows.items() if note == READ_WRITE]
        self.assertEqual(writable, [str(self.world.project)])

    def test_the_key_the_trust_file_the_config_and_the_history_never_cross(self):
        rows = mount_rows(self.tool.access())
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
        self.assertNotIn("~/.agents/notes", mount_rows(self.tool.access()))

    def test_no_separate_credential_directory_exists(self):
        result = self.tool.access()
        self.assertNotIn("credentials (private", result.stdout)
        self.assertFalse((self.tool.data / "auth").exists())

    def test_only_the_per_project_vibe_shadow_persists_under_the_data_dir(self):
        self.tool.access()
        state = self.tool.data / "state"
        self.assertEqual([path.name for path in state.iterdir()], ["vibe-state"])
        self.assertEqual(
            [path.name for path in (state / "vibe-state").iterdir()],
            [project_key(self.world.project)],
        )

    def test_the_default_allow_list_reaches_the_api_and_no_optional_host(self):
        out = self.tool.access().stdout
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
        self.tool.write_policy(text)
        err = self.tool.access().stderr
        self.assertIn("api.mistral.ai is not on the allow-list", err)
        self.assertIn("--allow api.mistral.ai", err)


class FirstRun(unittest.TestCase):
    """A session with no key anywhere is told how to store one for every project."""

    def setUp(self):
        _, self.tool, self.keys = a_vibe_host(self)

    def test_a_launch_with_no_key_stored_prints_the_key_hint(self):
        result = self.tool.access()
        self.assertIn("no Mistral key is stored", result.stderr)
        self.assertIn("vibe-dev key", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_a_held_key_prints_no_hint(self):
        self.keys.hold_in_keychain()
        self.assertNotIn("no Mistral key is stored", self.tool.access().stderr)

    def test_a_session_on_a_peer_prints_no_hint_and_plans_no_key(self):
        self.keys.hold_in_keychain()
        result = self.tool.access("--ow")
        self.assertNotIn("key is stored", result.stderr)
        self.assertNotIn("\nkey:", result.stdout)


class KeyPlan(unittest.TestCase):
    """The plan names the key the next session runs with, and never reads it."""

    def setUp(self):
        self.world, self.tool, self.keys = a_vibe_host(self)

    def test_a_keychain_item_is_named_by_service_and_account(self):
        self.keys.hold_in_keychain()
        result = self.tool.access()
        self.assertIn("read from the macOS Keychain", result.stdout)
        self.assertIn(f"service {KEY_SERVICE}, account {KEY_ACCOUNT}", result.stdout)
        self.assertIn("passed as MISTRAL_API_KEY; never mounted", result.stdout)

    def test_the_plan_asks_for_the_items_attributes_and_never_its_value(self):
        self.keys.hold_in_keychain()
        result = self.tool.access()
        calls = self.keys.security_calls()
        self.assertTrue(calls)
        for call in calls:
            self.assertNotIn("-w", call)
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)

    def test_a_key_file_serves_where_the_keychain_holds_none(self):
        self.keys.hold_in_file()
        result = self.tool.access()
        self.assertIn(
            str(self.tool.data / "auth" / KEY_ACCOUNT),
            result.stdout,
        )
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)

    def test_a_key_file_others_can_read_is_refused_and_named(self):
        path = self.keys.hold_in_file()
        path.chmod(0o644)
        result = self.tool.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertNotIn("passed as MISTRAL_API_KEY", result.stdout)

    def test_a_key_file_with_an_access_control_list_is_refused(self):
        path = self.keys.hold_in_file()
        # `ls` marks a file that carries a list with a `+` after its mode.
        write_executable(
            self.world.stubs / "ls",
            f"#!/bin/sh\necho '-rw-------+ 1 owner staff 27 Jan  1 00:00 {path}'\n",
        )
        result = self.tool.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_a_list_behind_the_extended_attribute_mark_is_refused(self):
        path = self.keys.hold_in_file()
        # macOS prints `@` for a file with extended attributes, list or not;
        # the long listing then carries one numbered line per entry.
        write_executable(
            self.world.stubs / "ls",
            f"#!/bin/sh\necho '-rw-------@ 1 owner staff 27 Jan  1 00:00 {path}'\n"
            "echo ' 0: group:everyone allow read'\n",
        )
        result = self.tool.access()
        self.assertIn("readable by others and is not used", result.stderr)
        self.assertIn("key: none stored", result.stdout)

    def test_the_keychain_outranks_the_key_file(self):
        self.keys.hold_in_keychain()
        self.keys.hold_in_file("another-key")
        self.assertIn("read from the macOS Keychain", self.tool.access().stdout)

    def test_a_projects_own_key_keeps_the_held_key_out(self):
        self.keys.hold_in_keychain()
        shadow = self.keys.project_shadow()
        shadow.mkdir(parents=True)
        for line in (
            f"MISTRAL_API_KEY='{SOME_PROJECT_KEY}'",
            f'export MISTRAL_API_KEY="{SOME_PROJECT_KEY}"',
            f"MISTRAL_API_KEY = {SOME_PROJECT_KEY}",
        ):
            with self.subTest(line=line):
                (shadow / ".env").write_text(f"{line}\n")
                result = self.tool.access()
                self.assertIn("key: this project's own", result.stdout)
                self.assertNotIn("Keychain", result.stdout)

    def test_an_empty_key_line_in_the_project_shadow_is_no_project_key(self):
        self.keys.hold_in_keychain()
        shadow = self.keys.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text("MISTRAL_API_KEY=\nHTTPS_PROXY=http://x\n")
        self.assertIn("read from the macOS Keychain", self.tool.access().stdout)

    def test_a_comment_or_a_reference_to_a_variable_is_no_project_key(self):
        self.keys.hold_in_keychain()
        for line in ("MISTRAL_API_KEY= # none", "MISTRAL_API_KEY=${MISTRAL_API_KEY}"):
            with self.subTest(line=line):
                self.keys.hold_in_project(f"{line}\n")
                self.assertIn("read from the macOS Keychain", self.tool.access().stdout)

    def test_the_hosts_own_vibe_key_file_is_never_the_source(self):
        # The fixture's ~/.vibe/.env holds a key; only the stores above count.
        result = self.tool.access()
        self.assertIn("key: none stored", result.stdout)


class KeyVerb(unittest.TestCase):
    """`vibe-dev key` stores one key for every project and `key --forget` removes it."""

    def setUp(self):
        self.world, self.tool, self.keys = a_vibe_host(self)

    def test_the_keychain_takes_the_key_with_the_value_asked_for_last(self):
        result = self.tool.run("key")
        self.assertEqual(result.returncode, 0, result.stderr)
        (call,) = [
            c for c in self.keys.security_calls() if c[0] == "add-generic-password"
        ]
        self.assertEqual(
            call,
            ["add-generic-password", "-U", "-s", KEY_SERVICE, "-a", KEY_ACCOUNT, "-w"],
        )
        self.assertIn("macOS Keychain", result.stderr)

    def test_storing_in_the_keychain_removes_an_older_key_file(self):
        path = self.keys.hold_in_file()
        self.tool.run("key")
        self.assertFalse(path.exists())

    def test_forget_removes_the_item_and_the_file_and_leaves_a_projects_key(self):
        self.keys.hold_in_keychain()
        path = self.keys.hold_in_file()
        shadow = self.keys.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        result = self.tool.run("key", "--forget")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.keys.keychain_item.exists())
        self.assertFalse(path.exists())
        self.assertTrue((shadow / ".env").exists())

    def test_forget_says_so_when_the_keychain_keeps_the_item(self):
        self.keys.hold_in_keychain()
        stub = self.world.stubs / "security"
        stub.write_text(stub.read_text().replace('rm -f "$item"; exit 0', "exit 1"))
        result = self.tool.run("key", "--forget")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("the key was not removed", result.stderr)

    def test_an_argument_is_refused_by_name(self):
        result = self.tool.run("key", SOME_HELD_KEY)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("key takes no argument but --forget", result.stderr)
        self.assertNotIn(SOME_HELD_KEY, result.stdout + result.stderr)
        self.assertFalse(self.keys.keychain_item.exists())

    def test_without_a_keychain_a_typed_key_lands_in_an_owner_only_file(self):
        no_keychain = path_without("security", self.world.tmp / "farm")
        status, stderr = answer_key_verb(
            self, self.tool, KEY_PROMPT, SOME_TYPED_KEY, PATH=no_keychain
        )
        self.assertEqual(status, 0, stderr)
        path = self.tool.data / "auth" / KEY_ACCOUNT
        self.assertEqual(path.read_text(), f"{SOME_TYPED_KEY}\n")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        self.assertNotIn(SOME_TYPED_KEY, stderr)

    def test_without_a_keychain_and_without_a_terminal_nothing_is_stored(self):
        env = self.tool.env()
        env["PATH"] = path_without("security", self.world.tmp / "farm")
        result = subprocess.run(
            [str(LAUNCHER), "key"],
            cwd=str(self.world.project),
            env=env,
            input=f"{SOME_TYPED_KEY}\n",
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("from a terminal", result.stderr)
        self.assertFalse((self.tool.data / "auth").exists())


class ProjectKeys(unittest.TestCase):
    """A key a project holds itself keeps the held key out; the launcher names it and removes it on request."""

    def setUp(self):
        self.world, self.tool, self.keys = a_vibe_host(self)

    def test_storing_a_key_names_each_project_that_holds_its_own(self):
        self.keys.hold_in_project()
        self.keys.hold_in_another_project("another-0123456789abcdef")
        result = self.tool.run("key")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(project_key(self.world.project), result.stderr)
        self.assertIn("another-0123456789abcdef", result.stderr)
        self.assertIn("key --forget-project", result.stderr)

    def test_storing_a_key_without_a_terminal_removes_no_project_key(self):
        path = self.keys.hold_in_project()
        self.tool.run("key")
        self.assertIn(SOME_PROJECT_KEY, path.read_text())

    def test_storing_a_key_says_nothing_of_projects_when_none_holds_its_own(self):
        self.keys.hold_in_project("MISTRAL_API_KEY=\n")
        result = self.tool.run("key")
        self.assertNotIn("key of their own", result.stderr)

    def test_a_shadow_of_a_session_on_a_peer_is_not_named(self):
        self.keys.hold_in_another_project("another-0123456789abcdef.ow")
        result = self.tool.run("key")
        self.assertNotIn("another-0123456789abcdef", result.stderr)

    def test_a_yes_at_the_prompt_removes_every_projects_own_key(self):
        own = self.keys.hold_in_project()
        other = self.keys.hold_in_another_project()
        status, stderr = answer_key_verb(self, self.tool, REMOVE_PROMPT, "y")
        self.assertEqual(status, 0, stderr)
        self.assertFalse(own.exists())
        self.assertFalse(other.exists())
        self.assertIn("the project keys are removed", stderr)

    def test_any_other_answer_keeps_every_projects_own_key(self):
        own = self.keys.hold_in_project()
        status, stderr = answer_key_verb(self, self.tool, REMOVE_PROMPT, "")
        self.assertEqual(status, 0, stderr)
        self.assertIn(SOME_PROJECT_KEY, own.read_text())
        self.assertIn("the project keys stay", stderr)

    def test_no_output_carries_a_projects_key(self):
        self.keys.hold_in_project()
        result = self.tool.run("key")
        self.assertNotIn(SOME_PROJECT_KEY, result.stdout + result.stderr)

    def test_forget_project_removes_this_projects_key_and_keeps_the_other_lines(self):
        for line in (
            f"MISTRAL_API_KEY='{SOME_PROJECT_KEY}'",
            f'export MISTRAL_API_KEY="{SOME_PROJECT_KEY}"',
            f"MISTRAL_API_KEY = {SOME_PROJECT_KEY}",
        ):
            with self.subTest(line=line):
                path = self.keys.hold_in_project(
                    f"HTTPS_PROXY=http://x\n{line}\nNO_PROXY=y\n"
                )
                result = self.tool.run("key", "--forget-project")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(path.read_text(), "HTTPS_PROXY=http://x\nNO_PROXY=y\n")
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_forget_project_removes_a_file_that_held_the_key_alone(self):
        path = self.keys.hold_in_project()
        self.tool.run("key", "--forget-project")
        self.assertFalse(path.exists())
        self.assertEqual([f.name for f in path.parent.iterdir()], [])

    def test_forget_project_leaves_the_held_key_and_another_projects_key(self):
        self.keys.hold_in_keychain()
        self.keys.hold_in_project()
        other = self.keys.hold_in_another_project()
        result = self.tool.run("key", "--forget-project")
        self.assertTrue(self.keys.keychain_item.exists())
        self.assertIn(SOME_PROJECT_KEY, other.read_text())
        self.assertIn("uses the key held for every project", result.stderr)

    def test_forget_project_names_the_key_verb_when_no_key_is_held(self):
        self.keys.hold_in_project()
        result = self.tool.run("key", "--forget-project")
        self.assertIn("Run 'vibe-dev key'", result.stderr)

    def test_forget_project_in_a_project_without_a_key_removes_nothing(self):
        other = self.keys.hold_in_another_project()
        result = self.tool.run("key", "--forget-project")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("holds no Mistral key of its own", result.stderr)
        self.assertTrue(other.exists())

    def link_in_shadow(self) -> pathlib.Path:
        """Plant a link at the shadow's key file, to a file outside it that names a key."""
        target = self.world.tmp / "outside.env"
        target.write_text(f"MISTRAL_API_KEY={SOME_HOST_KEY}\nOTHER=1\n")
        shadow = self.keys.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").symlink_to(target)
        return target

    def test_a_link_in_the_shadow_is_no_project_key(self):
        self.keys.hold_in_keychain()
        self.link_in_shadow()
        self.assertIn("read from the macOS Keychain", self.tool.access().stdout)
        self.assertNotIn(project_key(self.world.project), self.tool.run("key").stderr)

    def test_forget_project_never_reads_or_writes_through_a_link(self):
        target = self.link_in_shadow()
        result = self.tool.run("key", "--forget-project")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("holds no Mistral key of its own", result.stderr)
        self.assertEqual(
            target.read_text(), f"MISTRAL_API_KEY={SOME_HOST_KEY}\nOTHER=1\n"
        )

    def test_forget_project_creates_nothing_in_the_shadow_but_the_kept_lines(self):
        path = self.keys.hold_in_project(
            f"KEPT=1\nMISTRAL_API_KEY={SOME_PROJECT_KEY}\n"
        )
        self.tool.run("key", "--forget-project")
        self.assertEqual([f.name for f in path.parent.iterdir()], [".env"])
        self.assertEqual(path.read_text(), "KEPT=1\n")

    def test_forget_project_leaves_no_work_directory_behind(self):
        self.keys.hold_in_project()
        self.tool.run("key", "--forget-project")
        self.assertEqual(list(self.tool.data.glob("key-edit.*")), [])

    def test_a_launch_says_so_when_a_projects_key_wins_over_a_held_one(self):
        self.keys.hold_in_keychain()
        self.keys.hold_in_project()
        result = self.tool.access()
        self.assertIn("this project's own Mistral key is used", result.stderr)
        self.assertIn("key --forget-project", result.stderr)

    def test_a_projects_key_with_no_held_key_prints_no_notice(self):
        self.keys.hold_in_project()
        self.assertNotIn("is used, not the one", self.tool.access().stderr)

    def test_after_forget_project_the_plan_names_the_held_key(self):
        self.keys.hold_in_keychain()
        self.keys.hold_in_project()
        self.tool.run("key", "--forget-project")
        self.assertIn("read from the macOS Keychain", self.tool.access().stdout)


class OwPlan(unittest.TestCase):
    def setUp(self):
        _, self.tool, _ = a_vibe_host(self)

    def test_the_plan_names_the_chat_path_and_the_map(self):
        write_ow_policy(self.tool, OW_TABLE)
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("proxy:3129 -> host.docker.internal:11434", result.stdout)
        self.assertIn("allow  POST /v1/chat/completions", result.stdout)
        self.assertIn(
            f"model  {SOME_MODEL_TAG} <- {SOME_ALIAS} (session)", result.stdout
        )

    def test_the_shipped_policy_enables_the_flag_with_its_one_pin_mapped(self):
        result = self.tool.access("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            f"model  {SOME_MODEL_TAG} <- {SOME_ALIAS} (session)", result.stdout
        )
        self.assertEqual(result.stdout.count("model  "), 1, result.stdout)

    def test_the_flag_refuses_by_name_without_a_table(self):
        write_ow_policy(self.tool, "")
        result = self.tool.access("--ow")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("[open-weight] table", result.stderr)
        self.assertIn("vibe-dev.toml", result.stderr)

    def test_a_telemetry_table_is_accepted(self):
        self.tool.write_policy(
            POLICY_WITHOUT_OW.replace("enabled = false", "enabled = true")
        )
        self.assertEqual(self.tool.access().returncode, 0)


class Fences(unittest.TestCase):
    def setUp(self):
        self.world, self.tool, _ = a_vibe_host(self)

    def test_the_ide_bridge_is_not_offered(self):
        result = self.tool.access("--ide")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--ide is not offered by vibe-dev", result.stderr)

    def test_a_project_inside_the_vibe_home_is_refused(self):
        result = self.tool.run("access", cwd=self.world.home / ".vibe" / "skills")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not inside ~/.vibe", result.stderr)

    def test_the_vibe_home_is_refused_as_a_writable_mount(self):
        result = self.tool.access("--rw", str(self.world.home / ".vibe"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("~/.vibe decides how vibe runs", result.stderr)

    def test_the_agents_home_is_refused_as_a_writable_mount_and_shared_read_only(self):
        agents = str(self.world.home / ".agents")
        result = self.tool.access("--rw", agents)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("~/.agents decides how vibe runs", result.stderr)
        self.assertEqual(
            self.tool.access(
                "--ro", str(self.world.home / ".agents" / "notes")
            ).returncode,
            0,
        )

    def test_a_project_inside_the_agents_home_is_refused(self):
        result = self.tool.run("access", cwd=self.world.home / ".agents" / "notes")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not inside ~/.agents", result.stderr)

    def test_the_data_dir_is_refused_in_both_directions(self):
        for target, needle in (
            (self.tool.data, "may not mount"),
            (self.world.tmp, "it contains"),
        ):
            with self.subTest(target=target.name):
                result = self.tool.access("--rw", str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(needle, result.stderr)


class Help(unittest.TestCase):
    def setUp(self):
        _, self.tool, _ = a_vibe_host(self)

    def test_help_is_the_commands_own_usage_and_needs_no_config(self):
        self.tool.write_policy("not = = toml")
        result = self.tool.run("help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("vibe-dev [options]", result.stdout)
        self.assertIn("vibe-dev --setup", result.stdout)
        self.assertNotIn("--ide", result.stdout)

    def test_help_says_the_classifier_is_no_sandbox(self):
        out = " ".join(self.tool.run("help").stdout.split())
        self.assertIn("smart-approve` is a classifier, not a sandbox", out)
        self.assertIn("The container and the proxy are the confinement", out)

    def test_help_says_trust_is_vibes_own_prompt_and_names_the_headless_flag(self):
        out = " ".join(self.tool.run("help").stdout.split())
        self.assertIn("The launcher trusts no folder", out)
        self.assertIn("--trust", out)


class VibeSession:
    """Launches of the command driven to the session exec, with a model server to reach."""

    def __init__(self, tool: Tool, peer_port: int) -> None:
        self.tool = tool
        self.peer_port = peer_port

    def launch(self, *flags: str, policy: str | None = None, **env_extra: str):
        """Run one launch; return the result and every docker call as an argument list."""
        self.tool.write_policy(
            (policy or POLICY_WITHOUT_OW)
            + f'\n[open-weight]\npeer = "127.0.0.1"\nport = {self.peer_port}\n'
            f'[open-weight.models]\n"{SOME_ALIAS}" = "{SOME_MODEL_TAG}"\n'
        )
        result, text = self.tool.launch(*flags, **env_extra)
        calls = [
            call.split(ARG_END)[:-1] for call in text.split(CALL_END) if call.strip()
        ]
        return result, calls


def a_launch_world(
    test: unittest.TestCase,
) -> tuple[World, Tool, KeyStores, VibeSession]:
    """Return a Vibe host with an engine that records its arguments, and the command's launches."""
    world, tool, keys = a_vibe_host(test)
    tool.name_the_host()
    world.put_engine_on_path()
    write_executable(world.stubs / "docker", argv_stub())
    write_executable(world.stubs / "mktemp", mktemp_stub(world.tmp))
    return world, tool, keys, VibeSession(tool, a_model_server(test))


def session_run(calls: list[list[str]]) -> list[str]:
    return next(c for c in calls if c[:2] == ["run", "--rm"])


def session_exec(calls: list[list[str]]) -> list[str]:
    return next(c for c in calls if c[:2] == ["exec", "-i"])


def environment(run: list[str]) -> dict[str, str]:
    """Map each `-e NAME=value` of the session's docker run."""
    pairs = [run[i + 1] for i, arg in enumerate(run[:-1]) if arg == "-e"]
    return dict(pair.split("=", 1) for pair in pairs if "=" in pair)


def settings_document(calls: list[list[str]]) -> dict[str, str]:
    """Read the settings variable of a launch as the mapping its lines spell."""
    text = environment(session_run(calls))[p.VIBE_SETTINGS_ENV]
    return dict(line.split("=", 1) for line in text.splitlines())


def volumes(run: list[str]) -> list[str]:
    return [run[i + 1] for i, arg in enumerate(run[:-1]) if arg == "-v"]


class Launch(unittest.TestCase):
    """What a launch passes to the engine and the session."""

    def setUp(self):
        self.world, self.tool, _, self.session = a_launch_world(self)

    def test_the_session_command_runs_the_prepare_step_then_vibe(self):
        # sh -c '<prepare>' sh vibe: the placeholder keeps $0 off the binary,
        # so the prepare step's `exec "$@"` still names it.
        result, calls = self.session.launch("--continue")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            session_exec(calls)[3:],
            ["sh", "-c", p.VIBE.prepare, "sh", "vibe", "--continue"],
        )

    def test_no_approval_policy_is_injected_and_a_passed_one_reaches_vibe(self):
        _, calls = self.session.launch()
        self.assertEqual(session_exec(calls)[-2:], ["sh", "vibe"])
        _, calls = self.session.launch("--auto-approve")
        self.assertEqual(session_exec(calls)[-2:], ["vibe", "--auto-approve"])

    def test_the_settings_variable_declares_two_lookups_and_mouse_capture_off_and_nothing_else(
        self,
    ):
        _, calls = self.session.launch()
        self.assertEqual(settings_document(calls), PLAIN_VARIABLES)

    def test_the_session_gets_https_proxy_variables_only(self):
        _, calls = self.session.launch()
        env = environment(session_run(calls))
        self.assertEqual(env["HTTPS_PROXY"], "http://proxy:3128")
        self.assertEqual(env["https_proxy"], "http://proxy:3128")
        self.assertNotIn("HTTP_PROXY", env)
        self.assertNotIn("http_proxy", env)

    def test_telemetry_is_declared_off_unless_the_policy_lifts_it(self):
        _, calls = self.session.launch()
        env = environment(session_run(calls))
        self.assertEqual(env["VIBE_ENABLE_TELEMETRY"], "false")
        lifted = POLICY_WITHOUT_OW.replace("enabled = false", "enabled = true")
        _, calls = self.session.launch(policy=lifted)
        self.assertNotIn("VIBE_ENABLE_TELEMETRY", environment(session_run(calls)))

    def test_a_key_in_the_launchers_environment_reaches_no_docker_call(self):
        _, calls = self.session.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertTrue(calls)
        for call in calls:
            for arg in call:
                self.assertNotIn(SOME_HOST_KEY, arg)
                self.assertNotIn("MISTRAL_API_KEY", arg)

    def test_no_host_file_of_the_vibe_home_is_mounted_writable(self):
        _, calls = self.session.launch()
        host_vibe = str(self.world.home / ".vibe") + "/"
        from_host = [v for v in volumes(session_run(calls)) if v.startswith(host_vibe)]
        self.assertTrue(from_host)
        self.assertEqual([v for v in from_host if not v.endswith(":ro")], [])

    def test_the_vibe_shadow_is_keyed_by_project_and_separate_under_ow(self):
        key = project_key(self.world.project)
        _, plain = self.session.launch()
        _, open_weight = self.session.launch("--ow")
        target = f":{self.world.home}/.vibe"
        self.assertIn(
            f"{self.tool.data}/state/vibe-state/{key}{target}",
            volumes(session_run(plain)),
        )
        self.assertIn(
            f"{self.tool.data}/state/vibe-state/{key}.ow{target}",
            volumes(session_run(open_weight)),
        )
        self.assertNotIn(
            f"{self.tool.data}/state/vibe-state/{key}{target}",
            volumes(session_run(open_weight)),
        )

    def test_the_agents_shadow_is_mounted_from_the_run_directory(self):
        _, calls = self.session.launch()
        pattern = (
            rf"{re.escape(str(self.tool.data))}/run/{SOME_HOST_ID}\.[0-9]+\.[A-Za-z0-9]+"
            rf"/state/vibe-agents:{re.escape(str(self.world.home))}/\.agents"
        )
        self.assertTrue(
            [v for v in volumes(session_run(calls)) if re.fullmatch(pattern, v)]
        )

    def test_under_ow_the_peer_is_the_provider_and_stays_off_the_forward_port(self):
        result, calls = self.session.launch("--ow")
        self.assertEqual(result.returncode, 0, result.stderr)
        document = settings_document(calls)
        self.assertIn('"api_base":"http://proxy:3129/v1"', document["VIBE_PROVIDERS"])
        self.assertIn(f'"name":"{SOME_MODEL_TAG}"', document["VIBE_MODELS"])
        self.assertEqual(document["VIBE_ACTIVE_MODEL"], SOME_ALIAS)
        env = environment(session_run(calls))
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
        _, calls = self.session.launch("--ow")
        text = environment(session_run(calls))[p.VIBE_SETTINGS_ENV]
        snippet = session_exec(calls)[5]
        scratch = self.world.tmp / "session-home"
        scratch.mkdir()
        result = subprocess.run(
            ["sh", "-c", snippet, "sh", sys.executable, "-I", "-c", ENV_PROBE],
            cwd=str(self.world.project),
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
        self.assertEqual(exported, settings_document(calls))
        self.assertFalse((scratch / ".vibe").exists())

    def test_the_launch_writes_no_trust_file_into_the_project_shadow(self):
        # Vibe's own prompt decides; a launcher-written file would let a
        # repository's hooks run before anyone answered.
        self.session.launch()
        shadow = (
            self.tool.data / "state" / "vibe-state" / project_key(self.world.project)
        )
        self.assertFalse((shadow / "trusted_folders.toml").exists())

    def test_a_passed_trust_flag_reaches_vibe_and_none_is_injected(self):
        _, calls = self.session.launch()
        self.assertNotIn("--trust", session_exec(calls))
        _, calls = self.session.launch("-p", "hi", "--trust")
        self.assertEqual(session_exec(calls)[-4:], ["vibe", "-p", "hi", "--trust"])

    def test_a_build_installs_the_major_line_unless_the_variable_names_a_release(
        self,
    ):
        _, calls = self.session.launch("build")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn(f"VIBE_VERSION={p.VIBE_MAJOR}", build)
        _, calls = self.session.launch("build", VIBE_DEV_VIBE_VERSION="9.8.7")
        build = next(c for c in calls if c[0] == "build")
        self.assertIn("VIBE_VERSION=9.8.7", build)
        self.assertNotIn(f"VIBE_VERSION={p.VIBE_MAJOR}", build)

    def test_the_run_directory_is_removed_after_the_launch(self):
        self.session.launch()
        run_dir = self.tool.data / "run"
        self.assertEqual(list(run_dir.rglob("*")) if run_dir.exists() else [], [])


class PrepareStep(unittest.TestCase):
    """The snippet the session runs before vibe, driven with the host's sh and with dash when present."""

    def setUp(self):
        folder = a_folder(self)
        self.home = folder / "home"
        self.project = folder / "project"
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


class HeldKeyLaunch(unittest.TestCase):
    """The held key reaches the tool in the environment of one call, and nothing else carries it."""

    def setUp(self):
        self.world, _, self.keys, self.session = a_launch_world(self)
        write_executable(self.world.stubs / "docker", key_seeing_stub())
        self.keys_seen = pathlib.Path(f"{self.world.log}.keys")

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
        return self.session.launch(*flags, policy=policy, **env_extra)

    def test_the_session_exec_names_the_variable_and_its_environment_holds_the_key(
        self,
    ):
        self.keys.hold_in_keychain()
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        tool = session_exec(calls)
        self.assertEqual(tool[1:4], ["-i", "-e", "MISTRAL_API_KEY"])
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_the_key_sits_in_no_argument_and_in_no_other_calls_environment(self):
        self.keys.hold_in_keychain()
        _, calls = self.launch()
        for call in calls:
            for arg in call:
                self.assertNotIn(SOME_HELD_KEY, arg)
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_key_file_reaches_the_tool_the_same_way(self):
        self.keys.hold_in_file()
        _, calls = self.launch()
        self.assertIn("MISTRAL_API_KEY", session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_a_session_on_a_peer_gets_no_key(self):
        self.keys.hold_in_keychain()
        _, calls = self.launch("--ow")
        self.assertNotIn("MISTRAL_API_KEY", session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), "")
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_projects_own_key_keeps_the_held_key_out_of_the_session(self):
        self.keys.hold_in_keychain()
        shadow = self.keys.project_shadow()
        shadow.mkdir(parents=True)
        (shadow / ".env").write_text(f"MISTRAL_API_KEY={SOME_PROJECT_KEY}\n")
        _, calls = self.launch()
        self.assertNotIn("MISTRAL_API_KEY", session_exec(calls))
        self.assertEqual(self.key_at_tool_start(), "")
        self.assertEqual(self.keys_elsewhere(), [])

    def test_a_host_variable_is_not_forwarded_when_no_key_is_stored(self):
        _, calls = self.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertNotIn("MISTRAL_API_KEY", session_exec(calls))

    def test_a_stored_key_outranks_a_host_variable(self):
        self.keys.hold_in_keychain()
        self.launch(MISTRAL_API_KEY=SOME_HOST_KEY)
        self.assertEqual(self.key_at_tool_start(), SOME_HELD_KEY)

    def test_an_unreadable_item_starts_the_session_without_a_key_and_says_so(self):
        self.keys.keychain_item.write_text("")
        result, calls = self.launch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("MISTRAL_API_KEY", session_exec(calls))
        self.assertIn("could not be read", result.stderr)


if __name__ == "__main__":
    unittest.main()
