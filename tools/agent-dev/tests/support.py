"""The world the suites that drive the shipped command scripts share: its folders, its engine and its calls."""

import http.server
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import threading
import unittest

from agent_dev_profiles import PROFILES

TOOLS_DIR = pathlib.Path(__file__).resolve().parent.parent
LAUNCH_TIMEOUT_S = 60
SOME_HOST_ID = "testhost"
LIVE_PID = 4242
DEAD_PID = 99999
COMMANDS = tuple(profile.command for profile in PROFILES.values())
# Every code file an install places beside the engine.
ENGINE_FILES = (
    "agent-dev",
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


class WorldCase(unittest.TestCase):
    """A home, a project and a folder of stand-in tools that comes first on the path."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.project = self.tmp / "project"
        self.stubs = self.tmp / "stubs"
        self.log = self.tmp / "docker.log"
        for d in (self.home, self.project, self.stubs):
            d.mkdir()

    def data_dirs(self) -> dict[str, pathlib.Path]:
        """Map each command whose data dir the environment names to that dir."""
        raise NotImplementedError

    def env(self, **overrides: str) -> dict[str, str]:
        """Return what a normal host sets, and no more: a variable set here hides a script that needs it."""
        return {
            "PATH": f"{self.stubs}:{os.environ.get('PATH', '/usr/bin:/bin')}",
            "HOME": str(self.home),
            "DOCKER_LOG": str(self.log),
            **{home_var(c): str(d) for c, d in self.data_dirs().items()},
            **overrides,
        }

    def run_script(
        self,
        script: pathlib.Path,
        *args: str,
        cwd: pathlib.Path | None = None,
        env: dict[str, str] | None = None,
    ):
        return subprocess.run(
            [str(script), *args],
            cwd=str(cwd or self.project),
            env=env if env is not None else self.env(),
            # Never the caller's terminal, at which a verb could ask.
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=LAUNCH_TIMEOUT_S,
            check=False,
        )

    def assert_refused(self, result, *needles: str):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        for needle in needles:
            self.assertIn(needle, result.stderr)

    def assert_mount_refused(self, result, *needles: str):
        self.assert_refused(result, "may not mount", *needles)

    def put_engine_on_path(self) -> None:
        """Stand in for the container engine and for the host's process list."""
        write_executable(self.stubs / "ps", ps_stub())
        write_executable(self.stubs / "docker", engine_stub())

    def run_recorded(self, script: pathlib.Path, *args: str, **kwargs):
        """Run a script and return its result with the text the stand-in engine recorded."""
        # One run, one record: a second run in the same test starts clean.
        self.log.unlink(missing_ok=True)
        result = self.run_script(script, *args, **kwargs)
        return result, self.log.read_text() if self.log.exists() else ""


class OneToolCase(WorldCase):
    """The world of one command, whose data dir alone is relocated."""

    COMMAND: str

    def setUp(self):
        super().setUp()
        self.data = self.tmp / "data"
        self.data.mkdir()

    def data_dirs(self) -> dict[str, pathlib.Path]:
        return {self.COMMAND: self.data}

    def run_command(self, *args: str, cwd: pathlib.Path | None = None, **env: str):
        return self.run_script(
            TOOLS_DIR / self.COMMAND, *args, cwd=cwd, env=self.env(**env)
        )

    def access(self, *flags: str):
        return self.run_command("access", *flags)

    def put_launch_world_up(self) -> None:
        """Give the install its host id, an engine and a model server to reach."""
        self.name_the_host()
        self.put_engine_on_path()
        server = http.server.HTTPServer(("127.0.0.1", 0), ModelListing)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.peer_port = server.server_address[1]

    def name_the_host(self) -> None:
        (self.data / "host-id").write_text(f"{SOME_HOST_ID}\n")

    def run_launch(self, *flags: str, cwd: pathlib.Path | None = None, **env: str):
        """Run one launch and return its result with the text the engine recorded."""
        return self.run_recorded(
            TOOLS_DIR / self.COMMAND, *flags, cwd=cwd, env=self.env(**env)
        )


class CommandCase(WorldCase):
    """The world of every command: one data dir per tool, each outside the others."""

    def setUp(self):
        super().setUp()
        self.bin = self.tmp / "bin"
        self.data = {command: self.tmp / f"data-{command}" for command in COMMANDS}
        for d in (self.bin, *self.data.values()):
            d.mkdir()

    def data_dirs(self) -> dict[str, pathlib.Path]:
        return self.data

    def env(self, **overrides: str) -> dict[str, str]:
        return super().env(**{"TMPDIR": str(self.tmp), **overrides})

    def access(self, command: str, *flags: str, **kwargs):
        """Run a command's `access` verb from the source checkout."""
        return self.run_script(TOOLS_DIR / command, "access", *flags, **kwargs)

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
            target = self.home / ".config" / command
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(self.data[command]), str(target))
            self.data[command] = target

    def checkout(self) -> pathlib.Path:
        """Lay out a source checkout outside the project: every command beside the engine."""
        checkout = self.tmp / "checkout"
        checkout.mkdir()
        names = [*ENGINE_FILES, "install.sh"]
        for command in COMMANDS:
            names += [command, f"{command}.toml"]
        for name in names:
            shutil.copy(TOOLS_DIR / name, checkout / name)
        return checkout


class StubLaunchCase(CommandCase):
    """A launch driven to the session exec against a stub engine that records every call."""

    def setUp(self):
        super().setUp()
        self.put_engine_on_path()

    def launch(self, command: str, *flags: str, script: pathlib.Path | None = None):
        """Run one launch and return its result with the engine calls it made."""
        result, record = self.run_recorded(script or TOOLS_DIR / command, *flags)
        return result, record.splitlines()
