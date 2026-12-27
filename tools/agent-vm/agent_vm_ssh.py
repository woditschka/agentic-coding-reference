#!/usr/bin/env python3
"""Every connection to a machine: the one module that starts ssh.

A connection reads only this tool's own SSH file: no agent, no other key, no unknown host.
"""

import getpass
import re
import shlex
import subprocess
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

import project_state as ps
from agent_vm_show import StepError, printable

GUEST_LIB = "/usr/local/lib/claude-vm"
# Without -P the helper finds its module beside itself, in a folder of root.
GUEST_PYTHON = "/usr/bin/python3 -E -s -B"
# The answer line plus the largest pack the sync accepts.
MAX_REPLY_BYTES = (2 << 30) + (2 << 20)
MAX_TEXT_BYTES = 1 << 20
CHUNK = 1 << 16
STAGED = re.compile(r"/home/sysadmin/\.claude-vm\.[A-Za-z0-9]{8}")
CONNECTION_LOST = 255
PASSWORD_TRIES = 3
SESSION = "exec bash -lc 'cd \"$1\" && exec claude' claude-vm "


def _options(*, terminal: bool = False) -> list[str]:
    return [
        "-t" if terminal else "-T",
        "-o",
        "ClearAllForwardings=yes",
        "-o",
        "ConnectTimeout=15",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=4",
        "-o",
        "BatchMode=yes",
    ]


def _limited_copy(source: IO[bytes], out: IO[bytes], limit: int) -> bool:
    """Copy a reply, or report that it passed the limit."""
    size = 0
    while chunk := source.read(CHUNK):
        size += len(chunk)
        if size > limit:
            return False
        out.write(chunk)
    return True


class _ErrorTail:
    """Collect the last part of a program's error output while it runs."""

    def __init__(self, source: IO[bytes]) -> None:
        self._source, self._tail = source, b""
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self) -> None:
        while chunk := self._source.read1(CHUNK):  # type: ignore[attr-defined]
            self._tail = (self._tail + chunk)[-CHUNK:]

    def text(self) -> str:
        """Return the last line, reduced to printable ASCII."""
        self._thread.join()
        return ps.last_line(self._tail).removeprefix("claude-vm: ")


@dataclass(frozen=True, slots=True)
class Session:
    """The session account of one machine: the sync's guest and the terminal."""

    config: Path
    host: str

    def exchange(
        self, command: str, source: IO[bytes] | None, out: IO[bytes], limit: int
    ) -> None:
        """Run a command with raw input and output, ending it when it sends too much."""
        with subprocess.Popen(
            ["ssh", "-F", str(self.config), *_options(), self.host, command],
            stdin=source if source is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as process:
            if process.stdout is None or process.stderr is None:
                raise StepError("the connection has no output.")
            errors = _ErrorTail(process.stderr)
            fits = _limited_copy(process.stdout, out, limit)
            if not fits:
                process.kill()
            code = process.wait()
        if not fits:
            raise ps.StateError("the VM sent more than a project can hold.")
        if code:
            raise ps.StateError(errors.text() or f"the connection ended with {code}.")

    def _helper(self, *args: str) -> str:
        return f"{GUEST_PYTHON} {GUEST_LIB}/project_copy.py {shlex.join(args)}"

    def ask(self, verb: str, folder: str, out: IO[bytes]) -> None:
        """Run one verb of the project helper that only answers."""
        command = self._helper(*verb.split(), folder)
        self.exchange(command, None, out, MAX_REPLY_BYTES)

    def give(self, folder: str, source: IO[bytes], out: IO[bytes]) -> None:
        """Send a request with its pack to the project helper."""
        self.exchange(self._helper("take-in", folder), source, out, MAX_TEXT_BYTES)

    def overview(self, out: IO[bytes]) -> None:
        """Ask which projects the VM holds."""
        self.exchange(self._helper("overview"), None, out, MAX_TEXT_BYTES)

    def take_settings(self, source: IO[bytes], out: IO[bytes]) -> None:
        """Send the personal Claude settings."""
        self.exchange(self._helper("take-settings"), source, out, MAX_TEXT_BYTES)

    def run_claude(self, folder: str) -> int:
        """Run Claude in a project on this terminal and return its exit status."""
        command = SESSION + shlex.quote(f"work/{folder}")
        return subprocess.run(
            [
                "ssh",
                "-F",
                str(self.config),
                *_options(terminal=True),
                self.host,
                command,
            ],
            check=False,
        ).returncode


def _ask_password(host: str) -> str:
    return getpass.getpass(f"  Administrator password of {host}: ")


@dataclass(slots=True)
class Admin:
    """The administrator account of one machine. The password is asked once and never stored."""

    config: Path
    host: str
    on_line: Callable[[str], None]
    ask: Callable[[str], str] = _ask_password
    _password: str | None = field(default=None, repr=False)

    def plain(self, command: str, source: IO[bytes] | None = None) -> str:
        """Run a command without root's rights and return its output."""
        done = subprocess.run(
            ["ssh", "-F", str(self.config), *_options(), self.host, command],
            stdin=source if source is not None else subprocess.DEVNULL,
            capture_output=True,
            check=False,
        )
        if done.returncode:
            raise StepError(ps.last_line(done.stderr) or "the connection failed.")
        return done.stdout[:MAX_TEXT_BYTES].decode("utf-8", "replace")

    def answers(self) -> bool:
        """Tell whether the machine takes a new connection."""
        try:
            self.plain("true")
        except StepError:
            return False
        return True

    def stage(self, bundle: IO[bytes]) -> str:
        """Put the files of one run into a private folder of the administrator."""
        # Uploaded without root first: the password and the files never share
        # one stream, whether or not sudo asks.
        folder = self.plain(
            "umask 077; rm -rf ~/.claude-vm.????????; "
            'd=$(mktemp -d "$HOME/.claude-vm.XXXXXXXX") && tar -x -C "$d" && echo "$d"',
            bundle,
        ).strip()
        if STAGED.fullmatch(folder) is None:
            raise StepError("the machine named an unexpected folder for the files.")
        return folder

    def root(self, args: Sequence[str]) -> int:
        """Run one program as root, passing each output line on. Returns its exit status."""
        password = self._sudo_password()
        command = "sudo -S -p '' " if password else "sudo -n "
        with subprocess.Popen(
            [
                "ssh",
                "-F",
                str(self.config),
                *_options(),
                self.host,
                command + shlex.join(args) + " 2>&1",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        ) as process:
            if process.stdin is None or process.stdout is None:
                raise StepError("the connection has no streams.")
            process.stdin.write(f"{password}\n".encode() if password else b"")
            process.stdin.close()
            while line := process.stdout.readline(CHUNK):
                self.on_line(line.decode("utf-8", "replace"))
        return process.returncode

    def must(self, args: Sequence[str]) -> None:
        """Run one program as root and stop the command when it fails."""
        code = self.root(args)
        if code == CONNECTION_LOST:
            raise StepError("the connection to the machine ended.")
        if code:
            raise StepError(f"the machine stopped at the last action, status {code}.")

    def set_password(self) -> int:
        """Let the operator type the administrator's password straight into the machine."""
        return subprocess.run(
            [
                "ssh",
                "-F",
                str(self.config),
                *_options(terminal=True),
                self.host,
                "sudo -n passwd sysadmin",
            ],
            check=False,
        ).returncode

    def has_password(self) -> bool:
        """Tell whether sudo asks for a password already."""
        return self._sudo_password() is not None

    def _sudo_password(self) -> str | None:
        """Return the password sudo needs, or None while it asks for none."""
        if self._password is not None:
            return self._password
        try:
            self.plain("sudo -n true")
        except StepError as exc:
            if "password" not in str(exc) and "interactive" not in str(exc):
                raise
        else:
            return None
        for _ in range(PASSWORD_TRIES):
            password = self.ask(printable(self.host))
            if password and "\n" not in password and self._opens_sudo(password):
                self._password = password
                return password
        raise StepError("sudo refused the administrator's password.")

    def _opens_sudo(self, password: str) -> bool:
        """Try a password once, so a mistyped one fails here and not in a later step."""
        done = subprocess.run(
            [
                "ssh",
                "-F",
                str(self.config),
                *_options(),
                self.host,
                "sudo -S -p '' true",
            ],
            input=f"{password}\n".encode(),
            capture_output=True,
            check=False,
        )
        if done.returncode == CONNECTION_LOST:
            raise StepError(ps.last_line(done.stderr) or "the connection failed.")
        if done.returncode:
            self.on_line("NOTE sudo refused this password.")
            return False
        return True


def make_key(path: Path, comment: str) -> None:
    """Create a key pair unless it exists."""
    if not path.exists():
        done = subprocess.run(
            [
                "ssh-keygen",
                "-q",
                "-t",
                "ed25519",
                "-N",
                "",
                "-C",
                comment,
                "-f",
                str(path),
            ],
            check=False,
        )
        if done.returncode:
            raise StepError(f"ssh-keygen could not write {path}.")


def host_key(host: str, port: int) -> str:
    """Ask a machine for its host key without trusting it yet."""
    done = subprocess.run(
        ["ssh-keyscan", "-T", "10", "-t", "ed25519", "-p", str(port), host],
        capture_output=True,
        check=False,
    )
    for line in done.stdout.decode("ascii", "replace").splitlines():
        found = re.search(r"\s(ssh-ed25519 [A-Za-z0-9+/=]{40,100})$", line)
        if found is not None:
            return found[1]
    raise StepError(f"{host} offers no ed25519 host key on port {port}.")


def fingerprint(key: str) -> str:
    """Return the short form of a host key that people compare."""
    done = subprocess.run(
        ["ssh-keygen", "-l", "-f", "-"],
        input=f"{key}\n".encode(),
        capture_output=True,
        check=False,
    )
    if done.returncode:
        raise StepError("the machine's host key is not a valid key.")
    return printable(done.stdout.decode().split()[1])
