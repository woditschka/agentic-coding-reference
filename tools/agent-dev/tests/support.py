"""The world the suites that drive the shipped command scripts share: its folders, its engine and its calls."""

import http.server
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from collections.abc import Sequence
from typing import NamedTuple

from agent_dev_profiles import PROFILES

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
LAUNCH_TIMEOUT_S = 60
SOME_HOST_ID = "testhost"
SOME_SUBNET = "172.30.0.0/16"
SOME_V6_SUBNET = "fd00:1::/64"
SOME_DOMAIN = "api.anthropic.com"
SOME_RW = "/a"
SOME_RO = "/b"
SOME_OPUS_PIN = "claude-opus-5-6"
SOME_SONNET_PIN = "claude-sonnet-5-6"
SOME_MODEL_TAG = "glm-5.3:cloud"
SOME_OTHER_MODEL_TAG = "glm-5.3-flash:cloud"
A_LOGIN = '{"tokens": {"refresh_token": "first-login-value"}}'
ANOTHER_LOGIN = '{"tokens": {"refresh_token": "second-login-value"}}'
LIVE_PID = 4242
DEAD_PID = 99999
COMMANDS = tuple(profile.command for profile in PROFILES.values())
# Every code file an install places beside the engine.
ENGINE_FILES = (
    "agent-dev",
    "host_path.sh",
    "agent_dev.py",
    "agent_dev_config.py",
    "agent_dev_profiles.py",
    "open_weight_preflight.py",
    "claude_dev_scrub.py",
    "ide_preflight.py",
    "Dockerfile",
)


def home_var(command: str) -> str:
    """Return the data-dir variable a command reads: the upper-cased command plus _HOME."""
    return command.upper().replace("-", "_") + "_HOME"


def write_executable(path: pathlib.Path, script: str) -> None:
    path.write_text(script)
    path.chmod(0o755)


def ps_stub(*, usable: bool = True) -> str:
    """Report every PID but one as alive, independent of the sandbox's process view."""
    if not usable:
        return "#!/usr/bin/env bash\nexit 127\n"
    return (
        "#!/usr/bin/env bash\n"
        f'[ "$1" = -p ] && [ "$2" = {DEAD_PID} ] && exit 1\n'
        "exit 0\n"
    )


class ModelListing(http.server.BaseHTTPRequestHandler):
    """A model server's answer to every read: one cloud model."""

    body = json.dumps({"models": [{"name": "glm-5.3:cloud"}]}).encode()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *_):
        pass


def engine_stub() -> str:
    """Accept every call; answer the subnet read so the launch reaches the session."""
    return (
        "#!/usr/bin/env bash\n"
        'printf \'%s\\n\' "$*" >> "$DOCKER_LOG"\n'
        '[ "$1" = context ] && exit 1\n'
        # The replica is discarded with the run directory, so keep a copy.
        'for a in "$@"; do case "$a" in */replica.json:*) cp "${a%%:*}" "$DOCKER_LOG.replica";; esac; done\n'
        'if [ "$1" = network ] && [ "$2" = inspect ] && [ "$3" = -f ] && [[ "$4" == *Subnet* ]]; then\n'
        "  echo 172.30.0.0/16\n"
        "fi\n"
        "exit 0\n"
    )


def mount_rows(result) -> dict[str, str]:
    """Map each destination row of the mount table to its note."""
    table = {}
    for line in result.stdout.splitlines():
        parts = line.split(None, 2)
        if len(parts) == 3 and parts[0] in ("rw", "ro"):
            table[parts[1]] = parts[2]
    return table


def assert_refused(test: unittest.TestCase, result, *needles: str) -> None:
    test.assertNotEqual(result.returncode, 0, result.stdout)
    for needle in needles:
        test.assertIn(needle, result.stderr)


def assert_mount_refused(test: unittest.TestCase, result, *needles: str) -> None:
    assert_refused(test, result, "may not mount", *needles)


def a_folder(test: unittest.TestCase) -> pathlib.Path:
    """Return an empty folder by its physical path; it is removed after the test."""
    tmp = tempfile.TemporaryDirectory()
    test.addCleanup(tmp.cleanup)
    return pathlib.Path(tmp.name).resolve()


def a_model_server(test: unittest.TestCase) -> int:
    """Start a model server that lists one cloud model, and return its port."""
    server = http.server.HTTPServer(("127.0.0.1", 0), ModelListing)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    return server.server_address[1]


class World:
    """A home, a project and a folder of stand-in tools that comes first on the path."""

    def __init__(self, folder: pathlib.Path) -> None:
        self.tmp = folder
        self.home = folder / "home"
        self.project = folder / "project"
        self.stubs = folder / "stubs"
        self.log = folder / "docker.log"
        for d in (self.home, self.project, self.stubs):
            d.mkdir()

    def env(self, **overrides: str) -> dict[str, str]:
        """Return what a normal host sets, and no more: a variable set here hides a script that needs it."""
        return {
            "PATH": f"{self.stubs}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "DOCKER_LOG": str(self.log),
            **overrides,
        }

    def run(
        self,
        script: pathlib.Path,
        *args: str,
        env: dict[str, str],
        cwd: pathlib.Path | str | None = None,
    ):
        return subprocess.run(
            [str(script), *args],
            cwd=str(cwd or self.project),
            env=env,
            # Never the caller's terminal, at which a verb could ask.
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def run_recorded(self, script: pathlib.Path, *args: str, **kwargs):
        """Run a script and return its result with the text the stand-in engine recorded."""
        # One run, one record: a second run in the same test starts clean.
        self.log.unlink(missing_ok=True)
        result = self.run(script, *args, **kwargs)
        return result, self.log.read_text() if self.log.exists() else ""

    def put_engine_on_path(self) -> None:
        """Stand in for the container engine and for the host's process list."""
        write_executable(self.stubs / "ps", ps_stub())
        write_executable(self.stubs / "docker", engine_stub())


class Tool:
    """One command run from the source checkout, whose data dir alone is relocated."""

    def __init__(self, world: World, command: str) -> None:
        self.world = world
        self.script = TOOLS_DIR / command
        self.command = command
        self.data = world.tmp / "data"
        self.data.mkdir()

    def env(self, **overrides: str) -> dict[str, str]:
        return self.world.env(**{home_var(self.command): str(self.data), **overrides})

    def run(self, *args: str, cwd: pathlib.Path | None = None, **env: str):
        return self.world.run(self.script, *args, cwd=cwd, env=self.env(**env))

    def access(self, *flags: str, cwd: pathlib.Path | None = None):
        return self.run("access", *flags, cwd=cwd)

    def launch(self, *flags: str, cwd: pathlib.Path | None = None, **env: str):
        """Run one launch and return its result with the text the engine recorded."""
        return self.world.run_recorded(
            self.script, *flags, cwd=cwd, env=self.env(**env)
        )

    def write_policy(self, text: str) -> None:
        (self.data / f"{self.command}.toml").write_text(text)

    def name_the_host(self) -> None:
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")


class Commands:
    """Every command side by side: one data dir per tool, each outside the others."""

    def __init__(self, world: World) -> None:
        self.world = world
        self.bin = world.tmp / "bin"
        self.data = {command: world.tmp / f"data-{command}" for command in COMMANDS}
        for d in (self.bin, *self.data.values()):
            d.mkdir()

    def env(self, **overrides: str) -> dict[str, str]:
        homes = {home_var(c): str(d) for c, d in self.data.items()}
        return self.world.env(**{"TMPDIR": str(self.world.tmp), **homes, **overrides})

    def run(
        self,
        script: pathlib.Path,
        *args: str,
        cwd: pathlib.Path | str | None = None,
        env: dict[str, str] | None = None,
    ):
        return self.world.run(
            script, *args, cwd=cwd, env=self.env() if env is None else env
        )

    def access(self, command: str, *flags: str, **kwargs):
        """Run a command's `access` verb from the source checkout."""
        return self.run(TOOLS_DIR / command, "access", *flags, **kwargs)

    def launch(self, command: str, *flags: str):
        """Run one launch and return its result with the engine calls it made."""
        result, record = self.world.run_recorded(
            TOOLS_DIR / command, *flags, env=self.env()
        )
        return result, record.splitlines()

    def install(self, command: str) -> pathlib.Path:
        """Lay a command out as install.sh does: the script in bin, the code in its data dir."""
        for name in ENGINE_FILES:
            shutil.copy(TOOLS_DIR / name, self.data[command] / name)
        shutil.copy(
            TOOLS_DIR / f"{command}.toml", self.data[command] / f"{command}.toml"
        )
        shutil.copy(TOOLS_DIR / command, self.bin / command)
        return self.bin / command

    def at_default_homes(self) -> None:
        """Move each tool's data dir to ~/.config/<command>, where an unrelocated one lives."""
        for command in list(self.data):
            target = self.world.home / ".config" / command
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(self.data[command]), str(target))
            self.data[command] = target


def a_checkout(folder: pathlib.Path) -> pathlib.Path:
    """Lay out a source checkout in the folder: every command beside the engine."""
    checkout = folder / "checkout"
    checkout.mkdir()
    names = [*ENGINE_FILES, "install.sh"]
    for command in COMMANDS:
        names += [command, f"{command}.toml"]
    for name in names:
        shutil.copy(TOOLS_DIR / name, checkout / name)
    return checkout


def a_tool_world(test: unittest.TestCase, command: str) -> tuple[World, Tool]:
    """Return a world and one command in it."""
    world = World(a_folder(test))
    return world, Tool(world, command)


def a_command_world(test: unittest.TestCase) -> tuple[World, Commands]:
    """Return a world and every command in it."""
    world = World(a_folder(test))
    return world, Commands(world)


# Runs the command with a hook that sees each file operation just before it
# happens, and at the chosen one that names the directory puts a link there.
# An absent one gets the link where it is about to be made.
SWAP_BEFORE_A_STEP = """
import os, sys
import agent_dev
directory, target, step = sys.argv[1], sys.argv[2], int(sys.argv[3])
seen = 0
def swap(event, args):
    global seen
    if seen >= step or not event.startswith(("os.", "open")):
        return
    if not any(os.path.basename(str(a)) == os.path.basename(directory) for a in args):
        return
    there = os.path.isdir(directory)
    if os.path.islink(directory) or not (there or event in ("open", "os.mkdir")):
        return
    seen += 1
    if seen == step:
        if there:
            os.rename(directory, directory + ".aside")
        os.symlink(target, directory)
        print("swapped", flush=True)
sys.addaudithook(swap)
sys.exit(agent_dev.main(sys.argv[4:]))
"""
# More operations than a removal has that name one directory.
SWAP_STEPS = 8
SWAP_TIMEOUT_S = 30


class Swap(NamedTuple):
    """A directory that becomes a link to the target just before one step of a verb."""

    directory: pathlib.Path
    target: pathlib.Path
    step: int


def happened(swap: Swap, argv: Sequence[str], stdin: str = "") -> bool:
    """Run one agent_dev.py verb with the swap; tell whether its step came."""
    # A process of its own: an audit hook cannot be taken out again.
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            SWAP_BEFORE_A_STEP,
            str(swap.directory),
            str(swap.target),
            str(swap.step),
            *argv,
        ],
        cwd=TOOLS_DIR,
        input=stdin,
        capture_output=True,
        text=True,
        timeout=SWAP_TIMEOUT_S,
        check=False,
    )
    if "Traceback" in result.stderr:
        raise AssertionError(result.stderr)
    return result.stdout.startswith("swapped")
