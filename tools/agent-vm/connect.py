#!/usr/bin/env python3
"""Join an SSH connection to a Parallels VM found by its name.

SSH runs this as its ProxyCommand, also from an IDE with a minimal environment, so it
stands alone and runs on the Python of macOS.
"""

import ipaddress
import json
import os
import re
import selectors
import socket
import subprocess
import sys

# Parallels' Shared network. No other address is ever dialled.
SHARED = ipaddress.ip_network("10.211.55.0/24")
SSH_PORT = 22
TIMEOUT_S = 10
CHUNK = 1 << 16
USAGE_ARGS = 2


def shared_address(listing: str) -> "str | None":
    """Find the VM's address in the Shared network in prlctl's description."""
    network = json.loads(listing)[0].get("Network", {})
    for text in re.findall(r"\d+(?:\.\d+){3}", json.dumps(network)):
        try:
            address = ipaddress.ip_address(text)
        except ValueError:
            continue
        if address in SHARED:
            return str(address)
    return None


def _write_all(target: int, data: bytes) -> None:
    while data:
        data = data[os.write(target, data) :]


def relay(link: socket.socket, source: int, target: int) -> None:
    """Pass bytes both ways until the VM closes its side."""
    with selectors.DefaultSelector() as waiting:
        waiting.register(link, selectors.EVENT_READ)
        waiting.register(source, selectors.EVENT_READ)
        while True:
            for key, _ in waiting.select():
                if key.fileobj is link:
                    data = link.recv(CHUNK)
                    if not data:
                        return
                    _write_all(target, data)
                    continue
                data = os.read(source, CHUNK)
                if data:
                    link.sendall(data)
                else:
                    waiting.unregister(source)
                    link.shutdown(socket.SHUT_WR)


def main(argv: "list[str]") -> int:
    """Look the address up and join the connection."""
    if len(argv) != USAGE_ARGS:
        print("usage: connect.py <Parallels VM>", file=sys.stderr)
        return 2
    name = argv[1]
    try:
        found = subprocess.run(
            ["/usr/local/bin/prlctl", "list", "-i", "-j", name],
            capture_output=True,
            check=True,
            timeout=TIMEOUT_S,
        )
        address = shared_address(found.stdout.decode())
        if address is None:
            print(f"claude-vm: the VM {name} is not running.", file=sys.stderr)
            return 1
        with socket.create_connection((address, SSH_PORT), TIMEOUT_S) as link:
            link.settimeout(None)
            relay(link, sys.stdin.fileno(), sys.stdout.fileno())
    except (OSError, ValueError, LookupError, subprocess.SubprocessError) as exc:
        print(f"claude-vm: {name} cannot be reached: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
