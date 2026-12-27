#!/usr/bin/env python3
"""What claude-vm keeps on the Mac: keys, the record of each machine, the SSH file, and the bundle."""

import io
import json
import os
import shlex
import tarfile
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

import agent_vm_config as config
from agent_vm_show import StepError

BUNDLE_ID = "bundle-id"
STATS_FILES = (
    "install.sh",
    "harness-statusline.sh",
    "accounting.py",
    "cache-report.sh",
    "skills/cache-report/SKILL.md",
)
PERSONAL_FOLDERS = ("skills", "agents", "commands")
PERSONAL_KEYS = ("model", "theme")
SESSION_HOME = "/home/dev"
CHOSEN_SETTINGS = "claude-vm-settings.json"
MAX_PERSONAL_BYTES = 64 << 20
READY = "ready"


@dataclass(frozen=True, slots=True)
class Paths:
    """The tool's folder on the Mac and the folder its code was installed to."""

    home: Path
    lib: Path

    @property
    def hosts(self) -> Path:
        """Return the machines file."""
        return self.home / "hosts.toml"

    @property
    def policy(self) -> Path:
        """Return the policy file."""
        return self.home / "claude-vm.toml"

    @property
    def ssh_config(self) -> Path:
        """Return the SSH file with every machine."""
        return self.home / "ssh_config"

    @property
    def images(self) -> Path:
        """Return the folder of the Ubuntu image."""
        return self.home / "images"

    @property
    def logs(self) -> Path:
        """Return the folder of the logs."""
        return self.home / "logs"

    def machine(self, name: str) -> Path:
        """Return the folder with a machine's keys and record."""
        return self.home / "machines" / name


@dataclass(slots=True)
class Record:
    """What create did for one machine. Its absence means claude-vm does not own the machine."""

    folder: Path
    vm_id: str = ""
    host_key: str = ""
    done: list[str] = field(default_factory=list)

    @classmethod
    def read(cls, folder: Path) -> "Record | None":
        """Read a machine's record, or None when there is none."""
        try:
            held = json.loads((folder / "machine.json").read_text("utf-8"))
            return cls(folder, held["vm_id"], held["host_key"], list(held["done"]))
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StepError(
                f"{folder / 'machine.json'} cannot be read: {exc!r}"
            ) from exc

    def write(self) -> None:
        """Save the record in one step."""
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        held = {"vm_id": self.vm_id, "host_key": self.host_key, "done": self.done}
        _replace(self.folder / "machine.json", json.dumps(held, indent=2) + "\n")

    def finish(self, stage: str) -> None:
        """Note a stage as done, so a repeated create goes on behind it."""
        if stage not in self.done:
            self.done.append(stage)
        self.write()

    @property
    def is_ready(self) -> bool:
        """Tell whether create came to its end."""
        return READY in self.done


def _replace(path: Path, text: str) -> None:
    """Write a private file in one step: another program may read it at any moment."""
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as part:
        part.write(text)
    Path(part.name).replace(path)


def _quoted(path: Path) -> str:
    """Write a path for ssh_config, where a percent sign starts a token."""
    text = str(path)
    if '"' in text or "\n" in text:
        raise StepError(f"{text!r} cannot be written into an SSH file.")
    return '"' + text.replace("%", "%%") + '"'


def _host_block(paths: Paths, machine: config.Machine) -> str:
    folder = paths.machine(machine.name)
    if machine.kind == config.PARALLELS:
        relay = f"/usr/bin/python3 -I {shlex.quote(str(paths.lib / 'connect.py'))}"
        command = f"{relay} {shlex.quote(machine.vm)}".replace("%", "%%")
        way = f"  ProxyCommand {command}\n"
    else:
        way = f"  HostName {machine.address}\n  Port {machine.port}\n"
    name = machine.name
    return (
        f"Host {name} {name}-admin\n"
        f"  HostKeyAlias {name}\n{way}"
        "  StrictHostKeyChecking yes\n"
        "  UpdateHostKeys no\n"
        f"  UserKnownHostsFile {_quoted(folder / 'known_hosts')}\n"
        "  GlobalKnownHostsFile /dev/null\n"
        "  IdentitiesOnly yes\n"
        "  IdentityAgent none\n"
        "  PreferredAuthentications publickey\n"
        "  ForwardAgent no\n"
        "  ForwardX11 no\n"
        f"Host {name}\n  User dev\n  IdentityFile {_quoted(folder / 'dev')}\n"
        f"Host {name}-admin\n  User sysadmin\n"
        f"  IdentityFile {_quoted(folder / 'admin')}\n"
    )


def write_ssh_files(paths: Paths, machines: config.Machines) -> None:
    """Write the SSH file and the known host keys of every recorded machine."""
    blocks = ["# Written by claude-vm. A change here is lost.\n"]
    for machine in machines.entries.values():
        record = Record.read(paths.machine(machine.name))
        if record is None or not record.host_key:
            continue
        # JetBrains Gateway opens one connection with port 0 when a
        # ProxyCommand is set, and looks the key up under that name.
        known = "".join(
            f"{name} {record.host_key}\n"
            for name in (machine.name, f"[{machine.name}]:0")
        )
        _replace(paths.machine(machine.name) / "known_hosts", known)
        blocks.append(_host_block(paths, machine))
    _replace(paths.ssh_config, "\n".join(blocks))


def _tree(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }


def bundle_files(paths: Paths, name: str) -> dict[str, bytes]:
    """Collect everything the VM needs: its scripts, the derived policy, the public keys."""
    policy = config.load_policy(paths.policy)
    derived = config.policy_files(
        policy,
        paths.policy.read_text("utf-8"),
        (paths.lib / "Dockerfile").read_text("utf-8"),
    )
    files = _tree(paths.lib / "guest")
    files["project_state.py"] = (paths.lib / "project_state.py").read_bytes()
    stats = paths.lib / "harness-stats"
    files |= {f"harness-stats/{f}": (stats / f).read_bytes() for f in STATS_FILES}
    files |= {path: text.encode() for path, text in derived.items()}
    folder = paths.machine(name)
    files |= {f"{k}.pub": (folder / f"{k}.pub").read_bytes() for k in ("dev", "admin")}
    listing = "".join(f"{config.digest(files[p])}  {p}\n" for p in sorted(files))
    files[BUNDLE_ID] = f"{config.digest(listing.encode())}\n".encode()
    return files


def _add(archive: tarfile.TarFile, path: str, content: bytes, mode: int) -> None:
    entry = tarfile.TarInfo(path)
    entry.size, entry.mode = len(content), mode
    archive.addfile(entry, io.BytesIO(content))


def write_tar(files: Mapping[str, bytes], out: IO[bytes]) -> None:
    """Pack files with no owner, date or link from the Mac."""
    with tarfile.open(fileobj=out, mode="w") as archive:
        for path, content in sorted(files.items()):
            _add(archive, path, content, 0o600)
    out.seek(0)


def _stays(path: Path, shared: list[Path], skipped: Callable[[Path], None]) -> bool:
    """Tell whether a path ends in one of the shared folders, naming one that does not."""
    # A link into a project would let a session in the VM choose what is read.
    if any(path.resolve().is_relative_to(root) for root in shared):
        return True
    skipped(path)
    return False


def _shared_files(
    top: Path, shared: list[Path], skipped: Callable[[Path], None]
) -> list[Path]:
    """Walk a folder, following a link only to where skills are shared."""

    def stays(path: Path) -> bool:
        return _stays(path, shared, skipped)

    found: list[Path] = []
    seen: set[Path] = set()
    if not top.is_dir() or not stays(top):
        return found
    for name, folders, names in os.walk(top, followlinks=True):
        folder = Path(name)
        real = folder.resolve()
        # A folder reached twice is a loop or a copy of one already taken.
        if real in seen:
            folders.clear()
            continue
        seen.add(real)
        folders[:] = [n for n in folders if n != ".git" and stays(folder / n)]
        files = (folder / file for file in sorted(names))
        found += [path for path in files if path.is_file() and stays(path)]
    return found


def personal_files(
    home: Path, *, copy_hooks: bool, say: Callable[[str], None]
) -> dict[str, tuple[bytes, int]]:
    """Collect the personal Claude settings that may travel: never a login or a permission."""
    claude = home / ".claude"
    shared = [(home / name).resolve() for name in (".claude", ".agents")]
    folders = (*PERSONAL_FOLDERS, "hooks") if copy_hooks else PERSONAL_FOLDERS

    def skipped(path: Path) -> None:
        say(f"  Not copied, a link out of ~/.claude: {str(path)!a}")

    own = claude / "CLAUDE.md"
    paths = [own] if own.is_file() and _stays(own, shared, skipped) else []
    for name in folders:
        paths += _shared_files(claude / name, shared, skipped)
    files, size = {}, 0
    for path in paths:
        content = path.read_bytes()
        size += len(content)
        if size > MAX_PERSONAL_BYTES:
            raise StepError("the personal Claude settings are larger than 64 MB.")
        mode = 0o700 if path.stat().st_mode & 0o100 else 0o600
        files[path.relative_to(claude).as_posix()] = (content, mode)
    chosen = _personal_settings(claude / "settings.json", home, copy_hooks=copy_hooks)
    files[CHOSEN_SETTINGS] = (chosen.encode(), 0o600)
    return files


def _personal_settings(source: Path, home: Path, *, copy_hooks: bool) -> str:
    """Pick the named keys out of the Mac's settings."""
    try:
        held = json.loads(source.read_text("utf-8"))
    except FileNotFoundError:
        held = {}
    except (OSError, ValueError) as exc:
        raise StepError(f"{source} cannot be read: {exc}") from exc
    keys = (*PERSONAL_KEYS, "hooks") if copy_hooks else PERSONAL_KEYS
    chosen = json.dumps({key: held[key] for key in keys if key in held})
    return chosen.replace(f"{home}/", f"{SESSION_HOME}/")


def write_personal_tar(files: Mapping[str, tuple[bytes, int]], out: IO[bytes]) -> None:
    """Pack the personal settings."""
    with tarfile.open(fileobj=out, mode="w") as archive:
        for path, (content, mode) in sorted(files.items()):
            _add(archive, path, content, mode)
    out.seek(0)
