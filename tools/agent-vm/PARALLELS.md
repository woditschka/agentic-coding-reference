# claude-vm on Parallels Desktop

Tested with Parallels Desktop 27.1 on Apple silicon. `create` sets everything on this page. `check-protections` reads it back, except where a line says otherwise.

## Isolation

- These sharing switches are off: folders, profile, clipboard, cloud folders, applications, camera, smart card, location and SSH keys.
- "Isolate from Mac" is on. Parallels' description does not name it, so nothing can read it back. The switches above close the same doors one by one.
- Parallels Tools are not installed. They run as root in the VM and take orders from the Mac's side.
- The network uses Shared mode. The local network sees the Mac's address alone, and no other device can open a connection to the VM. A second card in Bridged mode is reported by `check-protections`. With Bridged mode alone, `claude-vm` finds no VM and stops after four minutes.
- Gamepad sharing cannot be turned off with `prlctl`.

`prlctl` reports success for settings it ignores. The tool therefore compares Parallels' own description with what it asked for.

## Size

| | Computed when `hosts.toml` leaves it out |
|---|---|
| Processors | All but two |
| Memory | Two thirds, and at least 8 GB stay with the Mac |
| Disk | Half of the free space, at most 256 GB. The file on the Mac grows with its use |

`update` changes processors and memory after a question. The disk keeps its size.

## Address

The VM's address can change. Every connection therefore looks it up by the VM's name, through `connect.py`. It connects only to addresses in Parallels' Shared network, `10.211.55.0/24`.

## Clock

The VM's clock stands still while the Mac sleeps. Its hardware clock keeps the Mac's time, so a small service in the VM sets the clock within about 10 seconds of waking. It works offline as well.

## Shutting down

A press of the VM's power button does not reach Ubuntu. `claude-vm stop --off` shuts the VM down from inside. `claude-vm stop` suspends it, which also frees its memory and needs no password.

## Snapshots

`create` saves one snapshot at its end. `update --all` saves one before it starts. It drops the one of the update before once the new state passed its tests. The VM is off while a snapshot is taken, so that a restored one lacks none of its last changes. Parallels' own window returns to either.
