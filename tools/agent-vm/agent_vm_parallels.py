#!/usr/bin/env python3
"""Build, measure, inspect and remove a VM in Parallels Desktop.

prlctl reports success for settings it ignores, so every change is read back.
"""

import json
import shutil
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import connect
import fetch
from agent_vm_show import StepError

GIB = 1 << 30
MB_PER_GB = 1024
IMAGE = "ubuntu-26.04.1-live-server-arm64.iso"
IMAGE_URL = f"https://cdimage.ubuntu.com/releases/26.04/release/{IMAGE}"
IMAGE_SHA256 = "af78753c94b924c85c4964c670692a853f7c80299a4064e317edad95462e3168"
IMAGE_LIMIT = 8 * GIB
SMALLEST_CORES, SMALLEST_MEMORY_GB, SMALLEST_FREE_GB = 6, 16, 128
CORES_FOR_MAC, MEMORY_FOR_MAC_GB = 2, 8
LARGEST_DISK_GB, DISK_STEP_GB = 256, 32
BOOT_S, INSTALL_START_S, INSTALL_S, STOP_S = 240, 480, 1800, 90
POLL_S, KEY_POLL_S = 2, 8
# The installer has begun to write once the disk file passes this size.
WRITING_MB = 100
# "yes" and Enter, as the scan codes of a US keyboard.
YES_ENTER = ("21", "18", "31", "28")
SWITCHES_OFF = (
    "shf-host",
    "shf-host-defined",
    "shf-guest",
    "shared-profile",
    "shared-cloud",
    "shared-clipboard",
    "sh-app-host-to-guest",
    "sh-app-guest-to-host",
    "smart-mount",
    "auto-share-camera",
    "auto-share-smart-card",
    "auto-share-gamepad",
    "share-host-location",
    "sync-ssh-ids",
)
# Where prlctl's description shows each door between the VM and the Mac, and
# the values that mean closed. A door it no longer describes counts as open.
DOORS = {
    "shared folders": ("Host Shared Folders", "enabled"),
    "folders defined on the Mac": ("Host defined sharing",),
    "shared profile": ("Shared Profile", "enabled"),
    "disk mounting": ("SmartMount", "enabled"),
    "shared clipboard": ("Miscellaneous Sharing", "Shared clipboard mode"),
    "shared cloud folders": ("Miscellaneous Sharing", "Shared cloud"),
    "camera": ("USB and Bluetooth", "Automatic sharing cameras"),
    "smart card": ("USB and Bluetooth", "Automatic sharing smart cards"),
    "location": ("Advanced", "Share host location"),
    "SSH keys of the Mac": ("Advanced", "Public SSH keys synchronization"),
}
CLOSED = (False, "off", "Off")
TOOLS_ABSENT = "not_installed"


@dataclass(frozen=True, slots=True)
class Size:
    """The hardware of a VM."""

    cpus: int
    memory_gb: int
    disk_gb: int


def _sysctl(name: str) -> int:
    done = subprocess.run(
        ["sysctl", "-n", name], capture_output=True, text=True, check=False
    )
    if done.returncode:
        raise StepError(f"macOS does not say its {name}.")
    return int(done.stdout)


def proposed_size(cores: int, memory_gb: int, free_gb: int) -> Size:
    """Size the main working machine and leave the Mac enough to live on."""
    if (
        cores < SMALLEST_CORES
        or memory_gb < SMALLEST_MEMORY_GB
        or free_gb < SMALLEST_FREE_GB
    ):
        raise StepError(
            f"this Mac has {cores} cores, {memory_gb} GB memory and {free_gb} GB free. "
            f"A VM as the working machine needs {SMALLEST_CORES}, {SMALLEST_MEMORY_GB} "
            f"and {SMALLEST_FREE_GB}. A smaller one can be set in hosts.toml."
        )
    return Size(
        max(4, cores - CORES_FOR_MAC),
        min(memory_gb - MEMORY_FOR_MAC_GB, memory_gb * 2 // 3),
        min(LARGEST_DISK_GB, free_gb // 2 // DISK_STEP_GB * DISK_STEP_GB),
    )


def mac_capacity() -> tuple[int, int, int]:
    """Return the Mac's cores, memory and free disk space in GB."""
    free = shutil.disk_usage(Path.home()).free // GIB
    return _sysctl("hw.ncpu"), _sysctl("hw.memsize") // GIB, free


def _at(description: object, path: tuple[str, ...]) -> object:
    for key in path:
        if not isinstance(description, dict):
            return None
        description = description.get(key)
    return description


def open_doors(description: dict[str, object]) -> list[str]:
    """Name everything the VM shares with the Mac."""
    found = [
        name for name, path in DOORS.items() if _at(description, path) not in CLOSED
    ]
    apps = _at(description, ("Shared Applications",))
    # Parallels leaves the two application switches out when they are off.
    if not isinstance(apps, dict) or any(
        value not in CLOSED for key, value in apps.items() if "sharing" in key
    ):
        found.append("shared applications")
    if _at(description, ("GuestTools", "state")) != TOOLS_ABSENT:
        found.append("Parallels Tools inside the VM")
    hardware = description.get("Hardware")
    cards = [
        _at(card, ("type",))
        for name, card in (hardware if isinstance(hardware, dict) else {}).items()
        if name.startswith("net")
    ]
    if cards != ["shared"]:
        found.append(f"network cards {cards!a} in place of one in Shared mode")
    return found


def described_size(description: dict[str, object]) -> Size | None:
    """Read the hardware back out of prlctl's description."""
    memory = _at(description, ("Hardware", "memory", "size"))
    disk = _at(description, ("Hardware", "hdd0", "size"))
    cpus = _at(description, ("Hardware", "cpu", "cpus"))
    try:
        return Size(
            int(str(cpus)),
            int(str(memory).removesuffix("Mb")) // MB_PER_GB,
            int(str(disk).removesuffix("Mb")) // MB_PER_GB,
        )
    except ValueError:
        return None


def _bare_id(value: object) -> str:
    """Write a VM's ID the one way it is compared."""
    return str(value).strip("{}").casefold()


@dataclass(frozen=True, slots=True)
class Vm:
    """One VM of Parallels, named by its name or its ID."""

    name: str
    say: Callable[[str], None]

    def _prlctl(self, verb: str, *args: str) -> str:
        return self._answer(verb, self.name, *args)

    def _answer(self, verb: str, *args: str) -> str:
        done = subprocess.run(
            ["prlctl", verb, *args], capture_output=True, text=True, check=False
        )
        if done.returncode:
            reason = (done.stderr or done.stdout).strip().splitlines() or ["no reason"]
            raise StepError(f"Parallels refused to {verb} {self.name}: {reason[-1]}")
        return done.stdout

    def described(self) -> dict[str, object] | None:
        """Return Parallels' description, or None when Parallels lists no such VM."""
        # A failing command says nothing about the VM: only a list without the
        # name does.
        every = json.loads(self._answer("list", "-a", "-j"))
        wanted = _bare_id(self.name)
        if not any(
            wanted in (str(vm.get("name")).casefold(), _bare_id(vm.get("uuid")))
            for vm in every
        ):
            return None
        listed = json.loads(self._answer("list", "-i", "-j", self.name))
        found = listed[0] if listed else None
        return found if isinstance(found, dict) else None

    def must_exist(self) -> dict[str, object]:
        """Return the description of a VM that has to be there."""
        found = self.described()
        if found is None:
            raise StepError(f"Parallels has no VM named {self.name}.")
        return found

    def identity(self) -> str:
        """Return the ID Parallels gave the VM, which survives a rename."""
        return str(self.must_exist()["ID"])

    def state(self) -> str:
        """Return running, stopped, suspended or another state of Parallels."""
        return str(self.must_exist().get("State"))

    def create(self, size: Size, own: Callable[[str], None]) -> None:
        """Create an empty VM that shares nothing with the Mac, and read it back."""
        # Asked again: the download before this took a while.
        if self.described() is not None:
            raise StepError(f"Parallels has a VM named {self.name} by now.")
        try:
            self._prlctl("create", "--distribution", "ubuntu")
        except StepError:
            raise
        except BaseException:
            # A VM made before a Ctrl-C would belong to nobody.
            if self.described() is not None:
                own(self.identity())
            raise
        own(self.identity())
        self._prlctl("set", "--device-del", "hdd0", "--destroy-image")
        self._prlctl(
            "set",
            "--device-add",
            "hdd",
            "--type",
            "expand",
            "--size",
            str(size.disk_gb * MB_PER_GB),
            "--iface",
            "sata",
            "--position",
            "0",
        )
        self._prlctl("set", "--device-bootorder", "hdd0 cdrom0")
        self._prlctl("set", "--device-del", "sound0")
        self.resize(size)
        self.isolate()
        found = described_size(self.must_exist())
        if found != size:
            raise StepError(f"Parallels did not apply the size: it reports {found}.")

    def resize(self, size: Size) -> None:
        """Set processors and memory. The VM has to be off."""
        self._prlctl("set", "--cpus", str(size.cpus))
        self._prlctl("set", "--memsize", str(size.memory_gb * MB_PER_GB))

    def isolate(self) -> None:
        """Close every door to the Mac, and read back that each is closed."""
        for name in SWITCHES_OFF:
            self._prlctl("set", f"--{name}", "off")
        self._prlctl("set", "--isolate-vm", "on")
        left = open_doors(self.must_exist())
        if left:
            raise StepError(f"still open after closing: {', '.join(left)}.")

    def install(self, image: Path, answers: Path) -> None:
        """Run Ubuntu's installer from start to power-off without a question."""
        self._prlctl(
            "set", "--device-set", "cdrom0", "--image", str(image), "--connect"
        )
        self._prlctl(
            "set", "--device-add", "cdrom", "--image", str(answers), "--connect"
        )
        for drive in ("cdrom0", "cdrom1"):
            if _at(self.must_exist(), ("Hardware", drive, "state")) == "disconnected":
                raise StepError(f"Parallels left the disc drive {drive} disconnected.")
        self._prlctl("start")
        self.say("Starting Ubuntu's installer")
        self._wait(lambda: self.address() is not None, BOOT_S, "the installer's start")
        self.say("Answering the installer's one question")
        self._wait(
            self._answered, INSTALL_START_S, "the installer to write", KEY_POLL_S
        )
        self.say("Installing Ubuntu, until the VM turns itself off")
        self._wait(lambda: self.state() == "stopped", INSTALL_S, "the installation")
        self._prlctl("set", "--device-set", "cdrom0", "--disconnect")
        self._prlctl("set", "--device-del", "cdrom1")

    def _answered(self) -> bool:
        """Type yes until the installer has begun to write."""
        # A key typed too early is lost, and one typed later is ignored.
        if self._disk_mb() > WRITING_MB:
            return True
        for code in YES_ENTER:
            self._prlctl("send-key-event", "--scancode", code)
        return False

    def _disk_mb(self) -> int:
        home = Path(str(self.must_exist().get("Home", "")))
        files = (p for p in home.glob("*.hdd/**/*") if p.is_file())
        return sum(p.stat().st_blocks * 512 for p in files) // (1 << 20)

    def disk_use_gb(self) -> int:
        """Return how much of the Mac's disk the VM takes."""
        return self._disk_mb() // MB_PER_GB

    def _wait(
        self,
        ready: Callable[[], bool],
        limit_s: int,
        what: str,
        poll_s: float = POLL_S,
    ) -> None:
        end = time.monotonic() + limit_s
        while not ready():
            if time.monotonic() > end:
                raise StepError(f"waited {limit_s} seconds for {what} without success.")
            time.sleep(poll_s)

    def address(self) -> str | None:
        """Return the VM's address in the Shared network."""
        return connect.shared_address(json.dumps([self.must_exist()]))

    def start(self, answers: Callable[[], bool]) -> None:
        """Start the VM unless it runs, and wait until it takes a connection."""
        if self.state() != "running":
            self.say(f"Starting the VM {self.name}")
            self._prlctl("resume" if self.state() == "suspended" else "start")
        self._wait(lambda: self.address() is not None and answers(), BOOT_S, "the VM")

    def shut_down(self, power_off: Callable[[], object]) -> None:
        """Let the VM turn itself off, and wait until it has."""
        # Parallels accepts a press of the VM's power button without passing it
        # on, so the order has to come from inside.
        if self.state() == "stopped":
            return
        self.say(f"Shutting the VM {self.name} down")
        power_off()
        self._wait(lambda: self.state() == "stopped", STOP_S, "the shutdown")

    def suspend(self) -> None:
        """Save the VM's memory to disk and free it on the Mac."""
        self.say(f"Suspending the VM {self.name}")
        self._prlctl("suspend")
        self._wait(
            lambda: self.state() == "suspended", STOP_S, "the VM to be suspended"
        )

    def turn_off(self) -> None:
        """Turn the VM off at once, for a VM that is about to be deleted."""
        if self.state() != "stopped":
            self._prlctl("stop", "--kill")

    def snapshot(self, name: str, why: str) -> None:
        """Save the VM's present state under a name."""
        self._prlctl("snapshot", "--name", name, "--description", why)

    def snapshots(self) -> dict[str, str]:
        """Return the IDs of the VM's snapshots with their names."""
        listed = self._prlctl("snapshot-list", "--json").strip()
        found = json.loads(listed) if listed else {}
        return {str(k): str(v.get("name", "")) for k, v in found.items()}

    def drop_snapshot(self, snapshot: str) -> None:
        """Delete one snapshot and keep the states around it."""
        self._prlctl("snapshot-delete", "--id", snapshot)

    def delete(self) -> None:
        """Delete the VM with its disk and snapshots, and read back that it is gone."""
        self._prlctl("delete")
        if self.described() is not None:
            raise StepError(f"Parallels still lists {self.name}.")


def image(folder: Path, say: Callable[[str], None]) -> Path:
    """Return the verified Ubuntu image, downloading it when it is missing."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / IMAGE
    if target.exists():
        say("Checking the stored Ubuntu image")
        if fetch.file_digest(target) == IMAGE_SHA256:
            return target
        target.unlink()
    say("Downloading the Ubuntu image, about 3 GB")
    fetch.verified(IMAGE_URL, target, IMAGE_SHA256, IMAGE_LIMIT)
    return target


def answer_disc(folder: Path, target: Path) -> None:
    """Pack the installer's answers as the disc it looks for."""
    target.unlink(missing_ok=True)
    done = subprocess.run(
        [
            "hdiutil",
            "makehybrid",
            "-quiet",
            "-iso",
            "-joliet",
            "-default-volume-name",
            "CIDATA",
            "-o",
            str(target),
            str(folder),
        ],
        check=False,
    )
    if done.returncode:
        raise StepError("the disc with the installer's answers could not be written.")
