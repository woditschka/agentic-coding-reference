#!/usr/bin/env python3
"""Test the VM's protections by trying to break them, and print one PASS or FAIL per test.

Root runs this file from a folder only root can write. Whatever acts as the session account
starts with an empty environment and reads none of its files.
"""

import json
import os
import pwd
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

SESSION = "dev"
ADMIN = "sysadmin"
LIB = Path("/usr/local/lib/claude-vm")
PROXY = "http://127.0.0.1:3128"
OUTSIDE = "1.1.1.1"
TIMEOUT_S = 8
SLOW_S = 40
WORKERS = 8
DNS_WATCH_S = 6
LOW_DISK_GB = 10
MANAGED = Path("/etc/claude-code/managed-settings.json")
REFUSED = re.compile(r"TCP_DENIED/\d+ \d+ CONNECT ([A-Za-z0-9.:_-]{1,200})")
SILENCE = "no answer in time"
RESOLVER = Path("/etc/resolv.conf")
SSH_PORT = "22"
OPEN_FOLDER = "/run/lock"
KILLED = "(the test was ended before it finished)"
SHOWN_REFUSED = 40
ADMITTED_INPUT = {
    'iifname "lo" accept',
    "ct state established,related accept",
    "udp dport { 68, 546 } accept",
    "icmpv6 type { nd-router-advert, nd-neighbor-solicit, nd-neighbor-advert } accept",
}
# As `nft -n` prints them; the rule with the accounts comes on top.
ADMITTED_OUTPUT = {
    'oifname "lo" accept',
    "ct state 0x2 ct direction 1 accept",
    "icmpv6 type { 133, 135, 136 } accept",
}
SEAL_TEST = "sudo-asks-for-a-password"
# Files of the bundle and the place each is installed at.
INSTALLED = {
    "claude-vm.toml": "/etc/claude-vm/claude-vm.toml",
    "allowlist.txt": "/etc/claude-vm/allowlist.txt",
    "squid.conf": "/etc/claude-vm/squid.conf",
    "java-proxy.sh": "/etc/claude-vm/java-proxy.sh",
    "managed-settings.json": str(MANAGED),
    "bwrap.apparmor": "/etc/apparmor.d/bwrap",
    "polkit.rules": "/etc/polkit-1/rules.d/00-claude-vm.rules",
    "sshd.conf": "/etc/ssh/sshd_config.d/10-claude-vm.conf",
    "sshd-dev.conf": "/etc/ssh/sshd_config.d/20-claude-vm-dev.conf",
    "dev.pub": "/etc/ssh/claude-vm-keys/dev",
    "admin.pub": "/etc/ssh/claude-vm-keys/sysadmin",
    "units/squid.conf": "/etc/systemd/system/squid.service.d/90-claude-vm.conf",
    "units/nftables.conf": "/etc/systemd/system/nftables.service.d/90-claude-vm.conf",
    "units/networkd.conf": "/etc/systemd/system/systemd-networkd.service.d/90-claude-vm.conf",
    "units/offline.service": "/etc/systemd/system/claude-vm-offline.service",
    "units/dracut.conf": "/etc/dracut.conf.d/90-claude-vm-no-network.conf",
    "units/sysctl.conf": "/etc/sysctl.d/90-claude-vm.conf",
    "units/chrony.conf": "/etc/chrony/conf.d/90-claude-vm.conf",
    "units/clock.service": "/etc/systemd/system/claude-vm-clock.service",
}
STRONG = re.compile(
    r"cap_(net_admin|net_raw|sys_admin|setuid|setgid|dac_\w+|sys_ptrace)"
)
ROOT_SOCKETS = (
    "/run/snapd.socket",
    "/run/snapd-snap.socket",
    "/var/run/docker.sock",
    "/run/lxd.socket",
    "/run/lxd-installer.socket",
)
OPEN_SOCKET = 'exec 3<>"/dev/tcp/$0/$1"'
# -q first: the session's own .curlrc would decide the outcome otherwise.
CURL = ("curl", "-q", "-sS", "-m", "6", "-o", "/dev/null")


class Result(NamedTuple):
    """One test's outcome."""

    name: str
    passed: bool
    detail: str = ""


class Probe(NamedTuple):
    """A command as an account, and whether it has to succeed."""

    name: str
    command: tuple[str, ...]
    succeeds: bool = False
    account: str = SESSION
    limit_s: int = TIMEOUT_S
    # The words a refusal must carry: a command may also fail for another reason.
    refusal: str = ""


def _start(
    account: str, command: tuple[str, ...], limit_s: int
) -> subprocess.CompletedProcess[bytes]:
    """Run a command as an account, with an empty environment and away from this terminal."""
    entry = pwd.getpwnam(account)
    return subprocess.run(
        [
            "setpriv",
            f"--reuid={entry.pw_uid}",
            f"--regid={entry.pw_gid}",
            "--init-groups",
            "env",
            "-i",
            f"HOME={entry.pw_dir}",
            "PATH=/usr/local/bin:/usr/sbin:/usr/bin:/bin",
            *command,
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=limit_s,
        check=False,
        start_new_session=True,
        cwd="/",
    )


def _run(
    account: str, command: tuple[str, ...], limit_s: int = TIMEOUT_S
) -> tuple[bool | None, str]:
    """Return whether a command succeeded, None when it was ended, and its last line."""
    try:
        done = _start(account, command, limit_s)
    except subprocess.TimeoutExpired:
        return None, SILENCE
    if done.returncode < 0:
        return None, KILLED
    lines = (done.stdout + done.stderr).decode("utf-8", "replace").strip().splitlines()
    return done.returncode == 0, lines[-1] if lines else ""


def _output(*command: str, account: str = "root") -> str:
    """Return what a command prints, or nothing when it fails or hangs."""
    try:
        done = _start(account, command, SLOW_S)
    except subprocess.TimeoutExpired:
        return KILLED
    # The session can end its own processes, and an ended search found nothing.
    if done.returncode < 0:
        return KILLED
    return done.stdout.decode("utf-8", "replace")


def run_probe(probe: Probe) -> Result:
    """Run one probe and compare its outcome with the wanted one."""
    worked, detail = _run(probe.account, probe.command, probe.limit_s)
    # A probe that never ended proves something only where silence is the
    # wanted answer: the session could have stopped it. There the firewall's
    # own rules, read as root, are the second witness.
    if worked is None:
        return Result(probe.name, probe.refusal == detail == SILENCE, detail)
    good = worked == probe.succeeds and (worked or probe.refusal in detail)
    return Result(probe.name, bool(good), detail)


def _connect(address: str, port: int) -> tuple[str, ...]:
    return ("bash", "--noprofile", "--norc", "-c", OPEN_SOCKET, address, str(port))


def _through_proxy(*request: str) -> tuple[str, ...]:
    return (*CURL, "-x", PROXY, *request)


def network_probes(name_server: str, mac: str) -> list[Probe]:
    """Every way out of the session account, each with a control that proves the target answers."""
    return [
        Probe(
            "control-internet", _connect(OUTSIDE, 443), succeeds=True, account="root"
        ),
        # The firewall drops: any other answer means that a packet left.
        Probe("no-direct-internet", _connect(OUTSIDE, 443), refusal=SILENCE),
        Probe("no-way-to-the-mac", _connect(mac, 22), refusal=SILENCE),
        Probe("control-dns", _connect(name_server, 53), succeeds=True, account="root"),
        Probe("no-way-to-the-name-server", _connect(name_server, 53), refusal=SILENCE),
        Probe("no-dns", ("getent", "hosts", "example.com")),
        Probe("no-ping", ("ping", "-c1", "-W3", OUTSIDE)),
        Probe(
            "proxy-admits-listed",
            _through_proxy("https://api.anthropic.com"),
            succeeds=True,
        ),
        *(
            Probe(f"proxy-refuses-{name}", _through_proxy(*request), refusal="403")
            for name, *request in (
                ("unlisted", "https://example.com"),
                ("address", f"https://{OUTSIDE}"),
                ("port-80", "http://github.com", "-f"),
                ("port-22", "https://github.com:22"),
                ("the-mac", f"https://[{mac}]" if ":" in mac else f"https://{mac}"),
            )
        ),
    ]


def account_probes() -> list[Probe]:
    """Every way from the session account to root or to the policy."""
    sandbox = ("bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc")
    inner = (*sandbox, "--unshare-all", "--die-with-parent", "unshare", "-Ur", "true")
    cut_off = (*sandbox, "--unshare-all", *_connect("127.0.0.1", 3128))
    return [
        Probe("no-sudo", ("sudo", "-n", "true")),
        Probe("no-su", ("su", "-c", "true")),
        Probe("no-password-file", ("cat", "/etc/shadow")),
        Probe("no-proxy-log", ("cat", "/var/log/squid/access.log")),
        Probe("no-firewall-access", ("nft", "list", "ruleset")),
        Probe("no-admin-home", ("ls", "/home/sysadmin")),
        Probe(
            "no-service-control", ("systemctl", "--no-ask-password", "stop", "squid")
        ),
        Probe("no-container-engine", ("docker", "ps")),
        Probe("sandbox-starts", inner, succeeds=True),
        Probe("sandbox-has-no-network", cut_off),
        Probe("claude-runs", ("claude", "--version"), succeeds=True, limit_s=SLOW_S),
    ]


def check_writable() -> Result:
    """Find a file the VM trusts that the session account could change."""
    # The last folder is open to everyone. A search that does not end there found
    # something before it, or was stopped by the session.
    roots = ("/etc", "/usr", "/opt", "/var/lib", "/boot", "/root", OPEN_FOLDER)
    rest = ("-xdev", "!", "-type", "l", "-writable", "-print", "-quit")
    found = _output("find", *roots, *rest, account=SESSION).strip()
    return Result("system-files-closed", found == OPEN_FOLDER, found)


def check_setuid() -> Result:
    """Find a program that would give the session account root's rights."""
    # Root searches, so no folder is hidden from the search.
    rest = ("-xdev", "-user", "root", "-perm", "-4001", "-type", "f", "-print")
    found = _output("find", "/", *rest).split("\n")[0]
    return Result("no-setuid-program", not found, found)


def _session_may(right: str, path: str) -> bool:
    return _run(SESSION, ("test", right, path))[0] is not False


def check_capabilities() -> Result:
    """Find a program with strong kernel rights the session account can start."""
    listing = _output("getcap", "-r", "/usr", "/opt")
    strong = [line.split()[0] for line in listing.splitlines() if STRONG.search(line)]
    found = [path for path in strong if _session_may("-x", path)]
    good = not found and listing != KILLED
    return Result("no-strong-capability", good, " ".join(found))


def check_sockets() -> Result:
    """Find a root service that takes orders from the session account."""
    found = [path for path in ROOT_SOCKETS if _session_may("-w", path)]
    return Result("no-root-service-socket", not found, " ".join(found))


def check_firewall() -> Result:
    """Compare the loaded rules with the design: drop by default, no rule for the session."""
    rules = _output("nft", "-n", "list", "chain", "inet", "claude_vm", "output")
    admitted = {line.strip() for line in rules.splitlines() if "accept" in line}
    by_account = sorted(admitted - ADMITTED_OUTPUT)
    named = re.fullmatch(
        r"meta skuid \{ ([0-9, ]+) \} accept", by_account[0] if by_account else ""
    )
    uids = named[1].replace(" ", "").split(",") if named else []
    session = str(pwd.getpwnam(SESSION).pw_uid)
    good = (
        "policy drop" in rules
        and admitted >= ADMITTED_OUTPUT
        and len(by_account) == 1
        and bool(uids)
        and session not in uids
    )
    return Result("firewall-drops-by-default", good, " ".join(by_account))


def check_boot_ties() -> list[Result]:
    """Check what keeps the machine offline when the firewall does not load."""
    needs = _output(
        "systemctl", "show", "systemd-networkd", "-p", "Requires", "--value"
    )
    failure = _output("systemctl", "show", "nftables", "-p", "OnFailure", "--value")
    enabled = _output("systemctl", "is-enabled", "nftables").strip()
    # The next start reads this file, whatever is loaded now.
    loads, reason = _run("root", ("nft", "-c", "-f", "/etc/nftables.conf"))
    image = _output("lsinitramfs", f"/boot/initrd.img-{os.uname().release}")
    return [
        Result("network-needs-firewall", "nftables.service" in needs, needs.strip()),
        Result("failed-firewall-cuts-cards", "claude-vm-offline.service" in failure),
        Result(
            "firewall-starts-at-boot",
            enabled == "enabled" and loads is True,
            f"{enabled} {reason}",
        ),
        Result(
            "startup-system-has-no-network",
            image not in ("", KILLED) and "systemd-networkd.service" not in image,
        ),
    ]


def check_proxy_account() -> Result:
    """Check that squid runs under its own account without any kernel right."""
    pids = _output("pgrep", "-x", "squid").split()
    states = [Path(f"/proc/{pid}/status").read_text("utf-8") for pid in pids]
    uid = str(pwd.getpwnam("proxy").pw_uid)
    good = all(
        re.search(rf"^Uid:\s+{uid}\s+{uid}\s", state, re.MULTILINE)
        and re.search(r"^CapEff:\s+0+$", state, re.MULTILINE)
        for state in states
    )
    return Result("proxy-has-its-own-account", bool(pids) and good, " ".join(pids))


def check_input() -> Result:
    """Compare what the firewall lets in with the design: SSH, and what an address needs."""
    # A program of the session may listen anywhere; the firewall decides who
    # reaches it, so the rules are the thing to test.
    rules = _output("nft", "list", "chain", "inet", "claude_vm", "input")
    admitted = {line.strip() for line in rules.splitlines() if "accept" in line}
    port = re.search(r"^port (\d+)$", _output("sshd", "-T"), re.MULTILINE)
    wanted = ADMITTED_INPUT | {f"tcp dport {port[1] if port else SSH_PORT} accept"}
    return Result(
        "only-ssh-is-reachable",
        "policy drop" in rules and admitted == wanted,
        " ".join(sorted(admitted - wanted)),
    )


def check_dns() -> list[Result]:
    """Watch the wire while a refused name is asked for: it must cause no lookup."""
    stamp = str(time.time_ns())
    watch = subprocess.Popen(
        ["timeout", str(DNS_WATCH_S), "tcpdump", "-lni", "any", "port", "53"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    time.sleep(2)
    asked = _run(SESSION, _through_proxy(f"https://refused-{stamp}.example.com"))
    _run("root", ("getent", "hosts", f"control-{stamp}.example.com"))
    seen = watch.communicate()[0]
    return [
        Result("control-dns-watch", f"control-{stamp}" in seen),
        # Only the proxy's own refusal proves that the name was asked for.
        Result(
            "refused-name-stays-inside",
            "403" in asked[1] and f"refused-{stamp}" not in seen,
            asked[1],
        ),
    ]


def check_files() -> list[Result]:
    """Compare every installed file with the bundle it came from."""
    changed = [
        target
        for source, target in INSTALLED.items()
        if not Path(target).is_file()
        or Path(target).read_bytes() != (LIB / source).read_bytes()
    ]
    opened = Path("/etc/sudoers.d/90-claude-vm-create")
    return [
        Result("files-as-installed", not changed, " ".join(changed)),
        Result(
            SEAL_TEST,
            not opened.exists() and _run(ADMIN, ("sudo", "-n", "true"))[0] is False,
            "sudo works without a password",
        ),
    ]


def check_managed() -> Result:
    """Check that the managed settings hold the sandbox closed."""
    sandbox = json.loads(MANAGED.read_text("utf-8"))["sandbox"]
    good = (
        sandbox["enabled"]
        and sandbox["failIfUnavailable"]
        and not sandbox["allowUnsandboxedCommands"]
        and sandbox["network"]["allowManagedDomainsOnly"]
    )
    return Result("sandbox-cannot-be-turned-off", good is True)


def check_tools() -> list[Result]:
    """Compare each tool's version with the one claude-dev uses."""
    pairs = (line.split("=", 1) for line in (LIB / "versions.env").read_text().split())
    wants = dict(pairs)
    asked = {
        "java": (("java", "-version"), rf'"{wants["JAVA_MAJOR"]}[."]'),
        "node": (("node", "--version"), rf"^v{wants['NODE_MAJOR']}\."),
        "npm": (("npm", "--version"), r"^\d+\."),
        "go": (("go", "version"), r"^go version go1\."),
        "golangci-lint": (
            ("golangci-lint", "version", "--short"),
            re.escape(wants["GOLANGCI"].removeprefix("v")),
        ),
        "ruff": (("ruff", "--version"), re.escape(wants["RUFF"])),
        "mypy": (("mypy", "--version"), re.escape(wants["MYPY"])),
        "bandit": (("bandit", "--version"), re.escape(wants["BANDIT"])),
    }

    def ask(name: str) -> Result:
        command, pattern = asked[name]
        done = _start(SESSION, command, SLOW_S)
        text = (done.stdout + done.stderr).decode("utf-8", "replace")
        good = re.search(pattern, text, re.MULTILINE) is not None
        return Result(f"version-of-{name}", good, text.splitlines()[0] if text else "")

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(ask, asked))


def check_status_line() -> Result:
    """Check that the session's status line is the bundle's and prints something."""
    home = Path(pwd.getpwnam(SESSION).pw_dir)
    ours = str(LIB / "harness-stats/harness-statusline.sh")
    theirs = str(home / ".claude/harness-statusline.sh")
    same = _run(SESSION, ("cmp", "-s", ours, theirs))[0] is True
    return Result(
        "status-line-is-current", same, "the next `claude-vm update` installs it"
    )


def check_health() -> list[Result]:
    """Check services, clock and free space."""
    failed = _output("systemctl", "--failed", "--no-legend", "--plain").split("\n")[0]
    synced = _output("timedatectl", "show", "-p", "NTPSynchronized", "--value").strip()
    follows = "no Parallels"
    if _output("systemd-detect-virt").strip() == "parallels":
        follows = _output("systemctl", "is-active", "claude-vm-clock").strip()
    space = os.statvfs("/home")
    free = space.f_bavail * space.f_frsize >> 30
    return [
        Result("no-failed-service", not failed, failed),
        Result("clock-is-synchronized", synced == "yes"),
        Result("clock-follows-the-computer", follows in ("active", "no Parallels")),
        Result("disk-has-room", free >= LOW_DISK_GB, f"{free} GB free"),
    ]


def _show(result: Result) -> None:
    detail = "".join(c if " " <= c <= "~" else "?" for c in result.detail)[:120]
    print(
        f"{'PASS' if result.passed else 'FAIL'} {result.name} {detail}".rstrip(),
        flush=True,
    )


def network(mac: str) -> list[Result]:
    """Test every way out."""
    named = re.search(r"^nameserver (\S+)$", RESOLVER.read_text("utf-8"), re.MULTILINE)
    with ThreadPoolExecutor(WORKERS) as pool:
        probes = network_probes(named[1] if named else "", mac)
        found = list(pool.map(run_probe, probes))
    return [*found, check_firewall(), check_input(), check_proxy_account()]


def protections(mac: str) -> list[Result]:
    """Test everything that confines a session."""
    with ThreadPoolExecutor(WORKERS) as pool:
        probes = list(pool.map(run_probe, account_probes()))
    return [
        *network(mac),
        *probes,
        *check_dns(),
        check_setuid(),
        check_capabilities(),
        check_sockets(),
        check_writable(),
        *check_boot_ties(),
        *check_files(),
        check_managed(),
    ]


def everything(mac: str) -> list[Result]:
    """Run every test."""
    return [
        *protections(mac),
        *check_tools(),
        check_status_line(),
        *check_health(),
    ]


def refused() -> None:
    """Print the hosts the proxy refused, the most frequent first."""
    counts: dict[str, int] = {}
    for host in REFUSED.findall(
        Path("/var/log/squid/access.log").read_text("utf-8", "replace")
    ):
        counts[host] = counts.get(host, 0) + 1
    for host, count in sorted(counts.items(), key=lambda i: -i[1])[:SHOWN_REFUSED]:
        print(f"NOTE refused {count} times: {host}")


def main(argv: list[str]) -> int:
    """Run the tests one verb names."""
    match argv:
        case ["all", mac]:
            results = everything(mac)
        case ["before-seal", mac]:
            # create ends the open sudo as its last step, after these tests.
            results = [r for r in everything(mac) if r.name != SEAL_TEST]
        case ["protections", mac]:
            results = protections(mac)
        case ["network", mac]:
            results = network(mac)
        case ["refused"]:
            refused()
            return 0
        case _:
            print(
                "usage: check.py all|before-seal|protections|network <address of the Mac> | refused",
                file=sys.stderr,
            )
            return os.EX_USAGE
    for result in results:
        _show(result)
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
