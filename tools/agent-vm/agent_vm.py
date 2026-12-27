#!/usr/bin/env python3
"""claude-vm: run Claude Code on a copy of the current project inside a virtual machine."""

import argparse
import contextlib
import difflib
import json
import os
import shutil
import signal
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import agent_vm_config as config
import agent_vm_parallels as parallels
import agent_vm_ssh as ssh
import agent_vm_state as state
import fetch
import project_state as ps
import project_sync as sync
from agent_vm_show import Narrator, StepError, confirmed, printable

PROVISION_FIRST = ("files", "clock", "system", "accounts", "dns", "proxy", "firewall")
RECORD = ("record",)  # says that all of it is installed and tested
SETTINGS = ("files", "clock", "accounts", "proxy", "firewall")
VERSIONS = "versions.env"
CLAUDE_RUNS = "pgrep -u dev -x claude; [ $? -le 1 ]"  # 1: none was found
SNAPSHOT_BASE = "claude-vm base"
SNAPSHOT_UPDATE = "claude-vm before update"
RESTART_S = 300
KEPT_LOGS = 20
GIB = 1 << 30
MAC_ADDRESS = '"${SSH_CLIENT%% *}"'
EPILOG = """Without a command, claude-vm mirrors the current project to the VM, runs Claude
there, and brings the result back when Claude ends. If that fails, `claude-vm fetch`
repeats it."""


@dataclass(slots=True)
class Tool:
    """One command run against one machine."""

    paths: state.Paths
    machines: config.Machines
    machine: config.Machine
    show: Narrator
    admin: ssh.Admin = field(init=False)
    session: ssh.Session = field(init=False)
    vm: parallels.Vm | None = field(init=False)

    def __post_init__(self) -> None:
        """Bind the accounts and the VM of the machine."""
        name, file = self.machine.name, self.paths.ssh_config
        self.admin = ssh.Admin(file, f"{name}-admin", self.show.line)
        self.session = ssh.Session(file, name)
        self.vm = None
        if self.machine.kind == config.PARALLELS:
            self.vm = parallels.Vm(self.machine.vm, self.show.action)

    @property
    def command(self) -> str:
        """Return how a person names this machine on the command line."""
        name = self.machine.name
        return "claude-vm" + (f" --on {name}" if name != self.machines.default else "")

    @property
    def folder(self) -> Path:
        """Return the machine's folder on the Mac."""
        return self.paths.machine(self.machine.name)

    def record(self) -> state.Record:
        """Return the machine's record, refusing a machine create has not finished."""
        held = state.Record.read(self.folder)
        if held is None or not held.is_ready:
            raise StepError(
                f"{self.machine.name} is not set up. "
                f"Run: claude-vm create {self.machine.name}"
            )
        return held

    def reach(self) -> None:
        """Start the machine when it is a VM that is off, and stop on a foreign one."""
        self.own_record()
        if self.vm is not None:
            self.vm.start(self.admin.answers)

    def own_record(self) -> state.Record:
        """Return the record, refusing a VM of the same name that create did not build."""
        held = self.record()
        if self.vm is not None and self.vm.identity() != held.vm_id:
            raise StepError(f"the VM {self.machine.vm} is not the one create built.")
        # An address changed in hosts.toml counts from the next command on.
        state.write_ssh_files(self.paths, self.machines)
        return held


# --- create ------------------------------------------------------------------


def wanted_size(machine: config.Machine, say: Callable[[str], None]) -> parallels.Size:
    """Take the size from the machines file and compute what it leaves open."""
    given = (machine.cpus, machine.memory_gb, machine.disk_gb)
    if all(value is not None for value in given):
        size = parallels.Size(*(int(value or 0) for value in given))
    else:
        proposed = parallels.proposed_size(*parallels.mac_capacity())
        size = parallels.Size(
            machine.cpus or proposed.cpus,
            machine.memory_gb or proposed.memory_gb,
            machine.disk_gb or proposed.disk_gb,
        )
    say(
        f"The VM gets {size.cpus} processors, {size.memory_gb} GB memory "
        f"and up to {size.disk_gb} GB disk"
    )
    return size


def _make_keys(tool: Tool) -> None:
    tool.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    for name in ("dev", "admin"):
        ssh.make_key(tool.folder / name, f"{tool.machine.name}-{name}")


def _build_vm(tool: Tool, vm: parallels.Vm) -> None:
    """Build the VM from Ubuntu's image up to its first answer over SSH."""
    if vm.described() is not None:
        raise StepError(
            f"Parallels already has a VM named {tool.machine.vm}, so nothing was changed. "
            "Choose another name in hosts.toml."
        )
    size = wanted_size(tool.machine, tool.show.action)
    image = parallels.image(tool.paths.images, tool.show.action)
    tool.show.action("Creating two SSH keys and the installer's answers")
    _make_keys(tool)
    key = (tool.folder / "admin.pub").read_text("utf-8").strip()
    template = (tool.paths.lib / "installer-answers.yaml").read_text("utf-8")
    answers = template.replace("@NAME@", tool.machine.name).replace("@KEY@", key)
    disc = tool.folder / "answers.iso"
    with tempfile.TemporaryDirectory() as seed:
        (Path(seed) / "meta-data").write_text("", "utf-8")
        (Path(seed) / "user-data").write_text(answers, "utf-8")
        parallels.answer_disc(Path(seed), disc)
    tool.show.action("Creating the VM, sharing nothing with the Mac")
    held = state.Record(tool.folder)
    vm.create(size, lambda vm_id: _own(held, vm_id))
    vm.install(image, disc)
    disc.unlink()
    held.finish("installed")


def _own(held: state.Record, vm_id: str) -> None:
    """Record the VM as this tool's own as soon as it exists."""
    held.vm_id = vm_id
    held.write()


def _first_contact(tool: Tool, held: state.Record) -> None:
    """Record the machine's host key. A VM of this Mac is asked over the Mac's own network."""
    machine = tool.machine
    if tool.vm is not None:
        tool.vm.start(lambda: _host_key_of(tool) != "")
        held.host_key = _host_key_of(tool)
    else:
        held.host_key = ssh.host_key(machine.address, machine.port)
        tool.show.say(f"  Its host key: {ssh.fingerprint(held.host_key)}")
        if not confirmed("  Is this the machine's key?"):
            raise StepError("the host key was not confirmed.")
    held.write()
    state.write_ssh_files(tool.paths, tool.machines)
    tool.admin.plain("true")
    held.finish("reached")


def _host_key_of(tool: Tool) -> str:
    address = tool.vm.address() if tool.vm is not None else None
    if address is None:
        return ""
    try:
        return ssh.host_key(address, config.SSH_PORT)
    except StepError:
        return ""


def _introduce(tool: Tool) -> None:
    """Prepare a machine that is no VM of this Mac: its administrator accepts the key."""
    _make_keys(tool)
    key = (tool.folder / "admin.pub").read_text("utf-8").strip()
    tool.show.say(
        "  The machine needs Ubuntu 26.04 and an account sysadmin with sudo.\n"
        "  This line belongs into its /home/sysadmin/.ssh/authorized_keys:\n"
        f"  {key}"
    )
    if not confirmed("  Is it there?"):
        raise StepError("the key is not on the machine yet.")
    state.Record(tool.folder).finish("installed")


def _steps(*, tools: bool, ubuntu: bool = False) -> tuple[tuple[str, ...], ...]:
    """Name the setup steps that bring a machine to this computer's files."""
    # The firewall steps belong to every run that replaces the tool's files.
    then = [
        "keep_firewall",
        # Claude's step renews the signing keys Ubuntu's update needs.
        *(["claude"] if tools else []),
        *(["system"] if ubuntu else []),
        "rules",
        *(["toolchains"] if tools else []),
        "harden",
    ]
    return SETTINGS, tuple(then)


def provision(tool: Tool, *groups: tuple[str, ...]) -> None:
    """Run groups of setup steps, each group over a connection of its own."""
    files = state.bundle_files(tool.paths, tool.machine.name)
    with tempfile.TemporaryFile() as bundle:
        state.write_tar(files, bundle)
        folder = tool.admin.stage(bundle)
    try:
        for group in groups:
            tool.admin.must(["bash", f"{folder}/provision.sh", *group])
    finally:
        # The next run removes what a lost connection leaves here.
        with contextlib.suppress(StepError):
            tool.admin.plain("rm -rf ~/.claude-vm.????????")


def personal(tool: Tool) -> None:
    """Copy the personal settings as the session account, then install the status line."""
    policy = config.load_policy(tool.paths.policy)
    tool.show.action("Copying CLAUDE.md, skills, agents, commands, model and theme")
    files = state.personal_files(
        Path.home(), copy_hooks=policy.copy_hooks, say=tool.show.say
    )
    with tempfile.TemporaryFile() as source, tempfile.TemporaryFile() as out:
        state.write_personal_tar(files, source)
        tool.session.take_settings(source, out)
    provision(tool, ("session",))


def checks(tool: Tool, verb: str) -> None:
    """Run the tests inside the VM and stop on a failed one."""
    before, passed = len(tool.show.failures), tool.show.passes
    tool.show.action("Trying to break each protection from the session account")
    mac = tool.admin.plain(f"echo {MAC_ADDRESS}").strip()
    script = f"{ssh.GUEST_LIB}/check.py"
    code = tool.admin.root(["/usr/bin/python3", "-I", script, verb, printable(mac)])
    failed = tool.show.failures[before:]
    if code or failed:
        raise StepError(f"{len(failed) or 'some'} checks failed.")
    tool.show.say(f"    {tool.show.passes - passed} checks passed")


def _boot_id(tool: Tool) -> str:
    return tool.admin.plain("cat /proc/sys/kernel/random/boot_id").strip()


def _power(tool: Tool, verb: str) -> None:
    """Give the order to restart or turn off; the connection may end before its answer."""
    code = tool.admin.root(["systemctl", verb])
    if code not in (0, ssh.CONNECTION_LOST):
        raise StepError(f"the machine refused to {verb}: status {code}.")


def restart(tool: Tool) -> None:
    """Restart the machine and wait until the new start answers."""
    before, end = _boot_id(tool), time.monotonic() + RESTART_S
    _power(tool, "reboot")
    while time.monotonic() < end:
        time.sleep(2)
        try:
            if _boot_id(tool) != before:
                return
        except StepError:
            continue
    raise StepError(f"the machine did not come back within {RESTART_S} seconds.")


def boot_test(tool: Tool) -> None:
    """Start once with a broken firewall and read what got out."""
    script = f"{ssh.GUEST_LIB}/boot-test.sh"
    tool.show.action("Starting once with a broken firewall: nothing may get out")
    tool.admin.must(["bash", script, "arm"])
    restart(tool)
    if tool.admin.root(["bash", script, "result"]):
        raise StepError("the machine is not offline when its firewall fails.")


def seal(tool: Tool) -> None:
    """Give the administrator a password and make sudo ask for it."""
    # A machine that was no fresh VM may have one; sudo asks for it already.
    if tool.admin.has_password():
        provision(tool, ("seal",))
        return
    tool.show.say(
        "  Choose the administrator's password. It goes straight to the machine.\n"
        "  Later, claude-vm asks for it before it changes or checks the VM."
    )
    if not sys.stdin.isatty() or tool.admin.set_password():
        raise StepError("no password was set, so sudo still asks for none.")
    provision(tool, ("seal",))


def _begin(tool: Tool) -> state.Record:
    """Install the machine unless an earlier run did, and return its record."""
    held = state.Record.read(tool.folder)
    if held is not None and held.is_ready:
        raise StepError(f"{tool.machine.name} is set up already.")
    if held is not None and "installed" not in held.done:
        raise StepError(
            f"an earlier create left a half-built {tool.machine.name}. "
            "Run: claude-vm cleanup"
        )
    if held is None:
        with tool.show.step("Create the machine and install Ubuntu"):
            if tool.vm is not None:
                _build_vm(tool, tool.vm)
            else:
                _introduce(tool)
        held = state.Record.read(tool.folder)
    if held is None:
        raise StepError("the machine left no record.")
    return held


def create(tool: Tool, _args: argparse.Namespace) -> None:
    """Set a machine up from nothing, or go on behind the last finished stage."""
    held = _begin(tool)
    for stage, title, act in STAGES:
        if stage in held.done:
            continue
        with tool.show.step(title):
            if stage == "reached":
                _first_contact(tool, held)
            else:
                if tool.vm is not None:
                    tool.vm.start(tool.admin.answers)
                act(tool)
        held.finish(stage)
    if tool.vm is not None:
        with tool.show.step("Save the finished state as a snapshot"):
            _snapshot(tool, tool.vm, SNAPSHOT_BASE, "as create left it")
    held.finish(state.READY)
    _next_steps(tool)


def _refuse_session(tool: Tool) -> None:
    if tool.admin.plain(CLAUDE_RUNS).strip():
        raise StepError("Claude is running in the VM. End the session first.")


def _shut_down(tool: Tool, vm: parallels.Vm) -> None:
    if vm.state() != "stopped":
        # A suspended VM can hold a session too, so it is woken first.
        vm.start(tool.admin.answers)
        _refuse_session(tool)
        vm.shut_down(lambda: _power(tool, "poweroff"))


def _snapshot(tool: Tool, vm: parallels.Vm, name: str, why: str) -> None:
    """Save the VM while it is off, then start it again."""
    # A running VM still holds its last changes in memory. A snapshot taken
    # then can come back without them, the closed sudo among them.
    _shut_down(tool, vm)
    vm.snapshot(name, why)
    vm.start(tool.admin.answers)


def _close_network(tool: Tool) -> None:
    provision(tool, PROVISION_FIRST, ("keep_firewall",))
    checks(tool, "network")


def _test_new_machine(tool: Tool) -> None:
    checks(tool, "before-seal")
    provision(tool, RECORD)


STAGES: tuple[tuple[str, str, Callable[[Tool], None]], ...] = (
    ("reached", "Start Ubuntu and connect", lambda _tool: None),
    ("closed", "Set up the accounts and close the network", _close_network),
    (
        "tools",
        "Install Claude Code and the build tools",
        # The files again: they may have changed since an earlier try.
        lambda tool: provision(tool, *_steps(tools=True)),
    ),
    ("personal", "Bring the personal settings and the status line", personal),
    ("boot", "Restart with a broken firewall, then repair it", boot_test),
    ("tested", "Test everything", _test_new_machine),
    ("sealed", "Set the administrator's password", seal),
)


def _next_steps(tool: Tool) -> None:
    name = tool.machine.name
    tool.show.say(
        f"\n{name} is ready.\n"
        f"  Work:      cd into a git project and run: {tool.command}\n"
        "             The first start asks for the Claude login.\n"
        f"  IDE:       this line, first in ~/.ssh/config, gives it the host {name}:\n"
        f'             Include "{tool.paths.ssh_config}"'
    )


# --- check-protections, blocked, update, stop ---------------------------------


def _check_doors(tool: Tool, vm: parallels.Vm) -> None:
    """Look at the VM from the Mac's side and offer to close what is open."""
    found = parallels.open_doors(vm.must_exist())
    if found:
        tool.show.say(f"    FAIL open to the Mac: {', '.join(found)}")
        if not confirmed("  Close it now?"):
            raise StepError("the VM is not isolated from the Mac.")
        vm.isolate()
    tool.show.say("    PASS the VM shares nothing with the Mac")
    size = parallels.described_size(vm.must_exist())
    wants = tool.machine
    if size is None:
        return
    for word, wanted, real in (
        ("processors", wants.cpus, size.cpus),
        ("GB memory", wants.memory_gb, size.memory_gb),
        ("GB disk", wants.disk_gb, size.disk_gb),
    ):
        if wanted is not None and wanted != real:
            tool.show.say(f"    NOTE hosts.toml asks for {wanted} {word}, not {real}")


def _installed_id(tool: Tool) -> str:
    return tool.admin.plain(
        f"cat {ssh.GUEST_LIB}/{state.BUNDLE_ID} 2>/dev/null || true"
    ).strip()


def _wanted_id(tool: Tool) -> str:
    files = state.bundle_files(tool.paths, tool.machine.name)
    return files[state.BUNDLE_ID].decode().strip()


def blocked(tool: Tool, _args: argparse.Namespace) -> None:
    """List the hosts the proxy refused."""
    tool.reach()
    script = f"{ssh.GUEST_LIB}/check.py"
    tool.admin.must(["/usr/bin/python3", "-I", script, "refused"])


def check_protections(tool: Tool, args: argparse.Namespace) -> None:
    """Prove the protections and compare the machine with the configuration."""
    if args.all and not confirmed(
        "This restarts the machine and ends every session in it. Go on?"
    ):
        raise StepError("nothing was checked.")
    tool.reach()
    with tool.show.step("Check the machine"):
        if tool.vm is not None:
            _check_doors(tool, tool.vm)
        if args.all:
            boot_test(tool)
        checks(tool, "all")
        if _installed_id(tool) != _wanted_id(tool):
            tool.show.say(
                "    NOTE the VM differs from the files on this computer. "
                f"Run: {tool.command} update"
            )


def policy_changes(installed: str, wanted: str) -> list[str]:
    """Show how the policy file differs, in printable lines."""
    lines = difflib.unified_diff(
        installed.splitlines(),
        wanted.splitlines(),
        "in the VM",
        "on this computer",
        n=0,
    )
    return [printable(line.rstrip("\n")) for line in lines]


def _resize(tool: Tool, vm: parallels.Vm) -> None:
    """Bring processors and memory to the machines file, after a question."""
    now = parallels.described_size(vm.must_exist())
    if now is None:
        return
    wanted = parallels.Size(
        tool.machine.cpus or now.cpus,
        tool.machine.memory_gb or now.memory_gb,
        now.disk_gb,
    )
    if wanted == now:
        return
    tool.show.say(
        f"  Size: {now.cpus} processors and {now.memory_gb} GB now, "
        f"{wanted.cpus} and {wanted.memory_gb} GB in hosts.toml"
    )
    if confirmed("  Shut the VM down and change it?"):
        _shut_down(tool, vm)
        vm.resize(wanted)
        if parallels.described_size(vm.must_exist()) != wanted:
            raise StepError("Parallels did not apply the size.")
        vm.start(tool.admin.answers)


def _show_policy_changes(tool: Tool) -> bool:
    """Show how the Mac's policy differs from the installed one. Returns whether it does."""
    installed = tool.admin.plain("cat /etc/claude-vm/claude-vm.toml")
    changed = policy_changes(installed, tool.paths.policy.read_text("utf-8"))
    for line in changed:
        tool.show.say(f"  {line}")
    return bool(changed)


def offer_update(tool: Tool) -> None:
    """Offer the update before a session when this computer holds other files."""
    installed = _installed_id(tool)
    if installed == _wanted_id(tool):
        return
    changed = _show_policy_changes(tool)
    if not installed:
        tool.show.say("The last update of the VM did not finish or failed a check.")
    elif changed:
        tool.show.say("The VM still has the settings before these changes.")
    else:
        tool.show.say("The VM's tools are older than claude-vm on this computer.")
    # An unfinished update may have stopped among the tools.
    tools = not installed or _tools_changed(tool)
    if confirmed(f"Update the VM now? It takes {'minutes' if tools else 'a minute'}."):
        _install(tool, tools=tools)
    elif installed:
        tool.show.say("The session starts with the VM's present settings.")
    else:
        # A tool or a host that is missing locks nobody out; an open door does.
        checks(tool, "protections")
        tool.show.say(f"The protections hold. To finish: {tool.command} update")


def _tools_changed(tool: Tool) -> bool:
    """Tell whether this computer asks for other tool versions than the VM has."""
    wanted = state.bundle_files(tool.paths, tool.machine.name)[VERSIONS].decode()
    installed = tool.admin.plain(f"cat {ssh.GUEST_LIB}/{VERSIONS} 2>/dev/null || true")
    return installed.split() != wanted.split()


def _install(tool: Tool, *, tools: bool = True, ubuntu: bool = False) -> None:
    """Install the settings, and the tools and Ubuntu's updates when asked, and test it all."""
    with tool.show.step("Update the VM"):
        provision(tool, *_steps(tools=tools, ubuntu=ubuntu))
    with tool.show.step("Bring the personal settings and the status line"):
        personal(tool)
    if ubuntu:
        # The new Ubuntu may start in another order, so the start is tested again.
        with tool.show.step("Restart with a broken firewall, then repair it"):
            boot_test(tool)
    with tool.show.step("Test everything"):
        checks(tool, "all")
        provision(tool, RECORD)


def update(tool: Tool, args: argparse.Namespace) -> None:
    """Bring the settings over and update the tools; with --all also Ubuntu, behind a snapshot."""
    tool.own_record()
    if tool.vm is not None:
        # First: a VM that is too large for this computer does not start.
        _resize(tool, tool.vm)
    tool.reach()
    if args.all:
        _refuse_session(tool)
    if _show_policy_changes(tool) and not confirmed("  Install this policy?"):
        raise StepError("the VM keeps its present policy and tools.")
    old = []
    if args.all and tool.vm is not None:
        with tool.show.step("Save a snapshot to return to"):
            old = [k for k, v in tool.vm.snapshots().items() if v == SNAPSHOT_UPDATE]
            _snapshot(tool, tool.vm, SNAPSHOT_UPDATE, "claude-vm update --all")
    _install(tool, ubuntu=args.all)
    # Only now: after a failed update an older one may be the last that works.
    for snapshot in old:
        if tool.vm is not None:
            tool.vm.drop_snapshot(snapshot)


def stop(tool: Tool, args: argparse.Namespace) -> None:
    """Free the memory of a VM: suspend it, or with --off shut Ubuntu down."""
    tool.own_record()
    if tool.vm is None:
        raise StepError("only a VM of this computer can be stopped.")
    before = tool.vm.state()
    if before == "stopped" or (before == "suspended" and not args.off):
        tool.show.say(f"{tool.machine.name} is {before} already.")
        return
    if args.off:
        _shut_down(tool, tool.vm)
    else:
        # Wakes one that Parallels' window has paused, which cannot answer.
        tool.vm.start(tool.admin.answers)
        _refuse_session(tool)
        tool.vm.suspend()
    how = "shut down" if args.off else "suspended"
    tool.show.say(f"{tool.machine.name} is {how}. The next claude-vm starts it again.")


# --- delete, cleanup ---------------------------------------------------------


def _unfetched(tool: Tool) -> list[str]:
    """Ask the VM which projects hold work this side has not fetched."""
    with tempfile.TemporaryFile() as raw:
        tool.session.overview(raw)
        raw.seek(0)
        projects = sync.read_answer(raw).get("projects")
    if not isinstance(projects, list):
        raise StepError("the VM did not name its projects.")
    return [
        printable(str(p.get("name")))
        for p in projects
        if isinstance(p, dict) and p.get("held") is not True
    ]


def delete(tool: Tool, _args: argparse.Namespace) -> None:
    """Delete a VM create built, after showing what goes with it."""
    held, title = state.Record.read(tool.folder), tool.machine.vm
    if tool.vm is None or held is None or not held.vm_id:
        raise StepError("only a VM that `claude-vm create` built can be deleted.")
    if not sys.stdin.isatty():
        raise StepError("deleting needs a terminal to confirm on.")
    # By its ID: a VM renamed in Parallels is still there.
    vm = parallels.Vm(held.vm_id, tool.show.action)
    found = vm.described()
    if found is None:
        tool.show.say(f"Parallels no longer has {title}; its keys are still here.")
        if not confirmed("Delete the keys and the SSH entry?"):
            return
    else:
        title = str(found.get("Name"))
        _delete_vm(tool, vm, printable(title))
    _forget(tool)
    tool.show.say(f"{title}, its keys and its SSH entry are gone.")


def _delete_vm(tool: Tool, vm: parallels.Vm, title: str) -> None:
    held = state.Record.read(tool.folder)
    tool.show.say(f"{title} uses {vm.disk_use_gb()} GB, snapshots included.")
    if held is not None and held.is_ready:
        _show_unfetched(tool, vm)
    if input(f"Type {title} to delete it for good: ") != title:
        raise StepError("the name did not match, so nothing was deleted.")
    with tool.show.step(f"Delete {title}"):
        vm.turn_off()
        vm.delete()


def _show_unfetched(tool: Tool, vm: parallels.Vm) -> None:
    try:
        vm.start(tool.admin.answers)
        found = _unfetched(tool)
    except (StepError, ps.StateError) as exc:
        tool.show.say(f"Whether it holds unfetched work is unknown: {exc}")
        return
    if found:
        tool.show.say(f"Work this computer does not have, in: {', '.join(found)}")
        tool.show.say(
            f"`{tool.command} fetch` in each project's folder brings the branch in "
            "use back, and names what else stays."
        )
    else:
        tool.show.say("This computer has all work of its projects.")


def _forget(tool: Tool) -> None:
    shutil.rmtree(tool.folder)
    state.write_ssh_files(tool.paths, tool.machines)


def _half_built(tool: Tool) -> list[state.Record]:
    """List the VMs an unfinished create left behind."""
    # A machine reached over SSH has no ID and is not among them: its keys may be
    # the only way in, and create goes on there.
    folders = sorted((tool.paths.home / "machines").glob("*"))
    records = [state.Record.read(f) for f in folders]
    return [r for r in records if r is not None and r.vm_id and not r.is_ready]


def cleanup(tool: Tool, _args: argparse.Namespace) -> None:
    """Remove what create and the logs left behind, after one question."""
    files = [*tool.paths.images.glob("*"), *tool.paths.logs.glob("*.log")]
    files = [f for f in files if f != tool.show.log_path]
    halves = _half_built(tool)
    size = sum(f.stat().st_size for f in files) / GIB
    if not files and not halves:
        tool.show.say("There is nothing to clean up.")
        return
    tool.show.say(f"The Ubuntu image and {len(files)} files in all: {size:.1f} GB")
    for held in halves:
        tool.show.say(f"The half-built machine {held.folder.name}, with its keys")
    if not confirmed("Delete all of this?"):
        return
    for file in files:
        file.unlink()
    for held in halves:
        vm = parallels.Vm(held.vm_id, tool.show.action)
        if vm.described() is not None:
            vm.turn_off()
            vm.delete()
        shutil.rmtree(held.folder)
    state.write_ssh_files(tool.paths, tool.machines)
    tool.show.say("Done.")


# --- projects ----------------------------------------------------------------


def _project(tool: Tool) -> sync.Project:
    """Open the current project, refusing a folder that holds the keys to the VM."""
    project = sync.open_project(Path.cwd(), tool.machine.name)
    root = project.repo.root.resolve()
    for private in (Path.home(), tool.paths.home):
        if private.resolve().is_relative_to(root):
            raise ps.StateError(
                f"{root} contains {private}, so it is not copied into a VM."
            )
    return project


def work(tool: Tool, args: argparse.Namespace) -> int:
    """Mirror the project, run Claude, and bring the result back."""
    project = _project(tool)
    with sync.only_session(project):
        tool.reach()
        offer_update(tool)
        both = sync.Sync(project, tool.session, tool.show.say, tool.command)
        if args.send_unignored:
            both.agree_to_rules()
        tool.show.say(f"Mirroring {project.repo.root.name} to {tool.machine.name} ...")
        both.before_session(use_local=args.use_local)
        tool.show.say("Starting Claude in the VM ...")
        code = tool.session.run_claude(project.folder)
        tool.show.say("Claude ended. Bringing the result back ...")
        try:
            arrived = both.after_session()
        except (ps.StateError, StepError, OSError) as exc:
            tool.show.say(
                f"NOT BROUGHT BACK: {exc}\n"
                "The work is safe in the VM. "
                f"Repeat with: {tool.command} fetch"
            )
            return 1
    return code if arrived else 1


def fetch_back(tool: Tool, _args: argparse.Namespace) -> int:
    """Bring the VM's work into the folder by hand."""
    project = _project(tool)
    with sync.only_session(project):
        tool.reach()
        both = sync.Sync(project, tool.session, tool.show.say, tool.command)
        arrived = both.after_session()
    return 0 if arrived else 1


def undo(tool: Tool, _args: argparse.Namespace) -> None:
    """Bring the folder back to the state before the last sync from the VM."""
    project = _project(tool)
    with sync.only_session(project):
        sync.Sync(project, tool.session, tool.show.say, tool.command).undo()


# --- the command line --------------------------------------------------------

COMMANDS: dict[str, tuple[Callable[[Tool, argparse.Namespace], int | None], str]] = {
    "fetch": (fetch_back, "bring the VM's work into the current folder"),
    "undo": (undo, "put the folder back to before the last sync"),
    "create": (create, "build a machine from nothing, or go on after a failure"),
    "update": (update, "update Claude Code, the build tools and the VM's settings"),
    "stop": (stop, "suspend the VM, which frees its memory"),
    "blocked": (blocked, "list the hosts the proxy refused"),
    "check-protections": (check_protections, "try to break each protection of the VM"),
    "delete": (delete, "delete a VM that create built"),
    "cleanup": (cleanup, "delete the Ubuntu image, logs and half-built VMs"),
}


def parser() -> argparse.ArgumentParser:
    """Describe the command line."""
    top = argparse.ArgumentParser(prog="claude-vm", epilog=EPILOG)
    top.add_argument("--on", metavar="MACHINE", help="a machine of hosts.toml")
    top.add_argument(
        "--use-local",
        action="store_true",
        help="when both sides changed: keep the VM's version aside, start from the folder here",
    )
    top.add_argument(
        "--send-unignored",
        action="store_true",
        help="also send new files that an earlier ignore rule covers",
    )
    verbs = top.add_subparsers(dest="command", metavar="COMMAND")
    for name, (_act, words) in COMMANDS.items():
        verb = verbs.add_parser(name, help=words)
        verb.add_argument("machine", nargs="?", help="a machine of hosts.toml")
        if name == "stop":
            verb.add_argument(
                "--off", action="store_true", help="shut Ubuntu down instead"
            )
        if name == "check-protections":
            verb.add_argument(
                "--all",
                action="store_true",
                help="every check: also restart the machine once with a broken firewall",
            )
        if name == "update":
            verb.add_argument(
                "--all", action="store_true", help="Ubuntu as well, behind a snapshot"
            )
    return top


def _log(paths: state.Paths, command: str) -> Narrator:
    paths.logs.mkdir(parents=True, exist_ok=True, mode=0o700)
    for old in sorted(paths.logs.glob("*.log"))[: -KEPT_LOGS + 1]:
        old.unlink()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    return Narrator(
        paths.logs / f"{stamp}-{command}.log", paths.home / "durations.json"
    )


def run(args: argparse.Namespace, paths: state.Paths) -> int:
    """Run one command."""
    machines = config.load_machines(paths.hosts)
    machine = machines.pick(getattr(args, "machine", None) or args.on)
    show = _log(paths, args.command or "work")
    tool = Tool(paths, machines, machine, show)
    act = COMMANDS[args.command][0] if args.command else work
    try:
        return act(tool, args) or 0
    finally:
        show.close()


ENDINGS = (signal.SIGINT, signal.SIGHUP, signal.SIGTERM)


def _stopped(*_signal: object) -> None:
    # The first one stops the command. The next must not end the restoring: a
    # closing terminal sends two, and Ctrl-C is easily pressed twice. The programs
    # started from here on ignore them too.
    for name in ENDINGS:
        signal.signal(name, signal.SIG_IGN)
    raise KeyboardInterrupt


def main(argv: list[str]) -> int:
    """Run the command line and report a refusal as one line."""
    # Closing the terminal ends a command like Ctrl-C: a half-made change of a
    # folder is put back.
    for name in ENDINGS:
        signal.signal(name, _stopped)
    args = parser().parse_args(argv)
    home = Path(os.environ.get("CLAUDE_VM_HOME") or Path.home() / ".config/claude-vm")
    paths = state.Paths(home, Path(__file__).resolve().parent)
    try:
        return run(args, paths)
    except (StepError, config.ConfigError, ps.StateError, fetch.FetchError) as exc:
        print(f"claude-vm: {exc}", file=sys.stderr)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"claude-vm: {printable(str(exc))}", file=sys.stderr)
    except EOFError:
        print("\nclaude-vm: no answer was given, so it stopped.", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nclaude-vm: stopped.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
