# claude-vm Confines a Session by Account in a Virtual Machine

**Status:** Accepted

## Context

`claude-dev` runs a session in a container beside the Mac's own work ([2026-07-16](2026-07-16-confined-agent-tools.md)). The project folder is mounted live, and the container shares a kernel with Docker's other workloads. The owner wants a stricter place that serves as the main working machine, with Claude and the builds inside it. An IDE is attached to watch the work.

An IDE backend and a build daemon are long-lived and run project code. A container started per session does not hold them.

The 2026-07-16 record rejected two shapes this design resembles.

- **A filter inside the workload (its options 3 and 5).** The agent held, or shared a namespace with, the right to change the rules.
- **A filter at the engine VM (its option 4).** It constrained every workload on that VM.

Neither reason holds in a VM that serves one trust level. The session account there has no way to root, and the kernel filters by account.

A trial on 2026-12-25 built three VMs from nothing on Parallels Desktop 27.1. It is the evidence for the statements below. Four of its findings shaped the design:

- **The network came up before the firewall.** Ubuntu's initramfs took an address one second after power-on. With a broken rules file, the session account reached the internet although the network service had stayed off.
- **Ubuntu's AppArmor profile for bubblewrap blocked Claude Code's sandbox.** Every sandboxed command failed until the documented profile replaced it.
- **`prlctl` reported success for settings it ignored**, among them a disk resize.
- **`claude-dev`'s squid rule order looks a refused name up.** The address rules precede the allow-list, so a refused name still leaves as a DNS query.

## Options Considered

1. **Harden `claude-dev` further.** Rejected: the live project mount and the per-session lifetime are its design, and both suit short sessions.
2. **Filter on the Mac or in Parallels.** Rejected: Parallels offers no allow-list by name, and a rule on the Mac binds the tool to one hypervisor.
3. **A separate gateway VM.** Rejected: it doubles the machines to build and update. It is the next step if a kernel flaw in the guest becomes the expected attack.
4. **Transparent redirection in place of proxy variables.** Rejected: Claude Code's sandbox has its own network and sets its own proxy variables, so both mechanisms would be needed.
5. **A shared folder or rsync for the project.** Rejected: a share is a live path to the Mac, and rsync carries `.git/hooks` and ignored secrets.
6. **One VM, two accounts, a filter by account, and git as the only path for files** (chosen).

## Decision

**A session runs as an account without any way to root, in a VM whose kernel lets that account reach the proxy alone.** `claude-dev` stays as it is, for short sessions.

**Accounts.** `dev` runs Claude, builds and the IDE backend. `sysadmin` provisions. Each has its own SSH key, and no agent is forwarded. `dev` can execute no setuid program, and programs with strong capabilities are closed to it. Root executes nothing `dev` can write.

**Network.** nftables drops all output except that of named system accounts and replies, and all input except SSH. Squid listens on loopback and admits CONNECT to port 443 for listed names. The name check precedes the address check. The network service requires the firewall, a failed firewall turns every card off, and the initramfs carries no network. The VM uses Parallels' Shared mode, so the local network sees the Mac alone.

**Second layer.** Claude Code's sandbox stays on through managed settings, with its own list of the same hosts. Project hooks stay allowed, because the harness ships its own.

**Configuration.** Two files on the Mac, under `~/.config/claude-vm/`, are the only place to edit.

- `hosts.toml` names each machine, its type (`parallels` or `ssh`) and, optionally, its size.
- `claude-vm.toml` holds the policy. The next session and `update` show a change, ask, and install it as root in the VM.

Policy is never derived from `~/.claude/settings.json`. `create` and `update` copy named personal settings to `dev`: never a login, a permission, a sandbox rule or `env`.

**Commands.**

| Command | Effect |
|---|---|
| `claude-vm` | Mirror the current folder, run Claude, sync back on exit |
| `claude-vm fetch`, `undo` | Sync back by hand; put the folder back to before the last sync |
| `create`, `delete`, `cleanup` | Build a machine; delete only a VM that `create` made; remove the image, logs and half-built VMs |
| `update`, `update --all` | The tools and the settings; with `--all` also Ubuntu, after a snapshot of a Parallels VM |
| `stop` | Suspend the VM, or shut it down with `--off` |
| `blocked`, `check-protections` | List what the proxy refused; run the live tests |

Each command states an action before it starts, and what it waits for. `create` needs no input except the administrator's password. The first session asks for the Claude login.

**Sync.** Files travel through git over SSH, and the Mac opens every connection. Each side records its folder as one commit whose ID depends on the content alone, so both name one state alike. The Mac treats every answer as hostile. It checks each object, and git runs there without hooks or content filters.

- Ignored files stay behind. The Mac remembers by name what was ignored or marked at any start. It travels only with the content its owner staged or committed. A later edit stays until it is staged as well. Git's history cannot tell whose act it holds, so nothing else releases a name but the owner's word for all of them.
- The Mac also remembers every set of ignore rules it had. A new file that any of them covers stays, until the owner stages it or gives the rules up. A file of that kind that a commit from the VM brings is named when it arrives, because its later content travels while git tracks it. A path that only a commit from the VM names is no tracked file: what lies there on the Mac counts as new.
- The VM may name only what it sent or was sent. A commit built on other data of the Mac's repository is refused, because the next start would send that data.
- A repository whose settings include another file is refused, and so is one whose git data points into another repository.
- The Mac notes a state before it sends it. When the answer is lost, the next start recognizes the state as its own.
- The VM says whether it still knows the last common state. A VM that went back to a snapshot replaces nothing on the Mac.
- The way back applies itself only when the Mac's folder is unchanged since the start, and it keeps the earlier state on a ref. Otherwise the folder stays untouched and the command says why.
- A change that fails halfway is put back. A repository nested in the project is never replaced, because no state holds its content.
- `undo` works only while the folder is what the last sync left.

The IDE is for watching; an edit made there after the session ended travels with the next sync.

**Push.** The VM holds no GitHub credential. The Mac gives the final word: `scripts/push.sh` runs the battery there and pushes.

**Implementation language.** The tool is stdlib Python under `tools/agent-vm/`. It shares the policy reader and the squid emitter with `tools/agent-dev/`. Tool versions are read from `claude-dev`'s Dockerfile; Go is the newest stable release, as there.

## Consequences

Positive:

- The Mac's files, IDE and Docker are out of the session's reach. A session's worst case is the VM and the synced project.
- The IDE, Gradle, Maven, npm and Go work through the proxy. The owner used IntelliJ IDEA over Gateway with Claude in it.
- A VM is built and tested in about 15 minutes without input. The tests include one boot with a broken firewall.
- Eleven rounds of independent review before the first release found more than 150 defects, most of them in the sync. Each fix in the sync has a test. The fixes in the root scripts are proven on a VM. The README names the limits that stay.

Negative:

- **Synced work reaches the Mac without a question.** The battery then runs code on the Mac that a session wrote. The change list on the way back and the owner's reading of it are the only guard. `claude-dev` carries the same exposure.
- **A kernel flaw in the guest ends the confinement of the network.** The Mac then still stands behind the hypervisor.
- **Projects inside one VM are not separated from each other.** Work of another trust level needs another VM.
- **An allowed host remains a way out.** The proxy sees names, never content.
- **The Claude login lies in `dev`'s home**, readable by project code that runs outside the sandbox.
- **Java programs that open their own connections stay offline inside Claude's sandbox**, whose proxy asks for a login they do not send.
- Two thirds of the Mac's memory go to a running VM. Two VMs of that size do not fit on a 24 GB Mac.

Not tested: JetBrains Toolbox as the client in place of Gateway, which JetBrains plans to retire; a host other than Parallels; Maven 3.9.

## Implementation

- `tools/agent-vm/`: the command, its modules, the guest files, the default policy, the installer, `README.md`, `PARALLELS.md` and `tests/`.
- `tools/agent-dev/agent_dev_config.py`: the name check moves before the address check, as a separate fix that lands first.
- `harness/confinement-policy.toml`: the kind `sanctioned_ssh`, which admits `ssh` in one named module, and an entry for each file.
- `docs/project-history.md`: the milestone.

## References

- [Confined Agent Tools](2026-07-16-confined-agent-tools.md) — the container this stands beside, and the rejected shapes answered above.
- [A Push Runs the Battery Before It Connects](2026-12-05-a-push-runs-the-battery-before-it-connects.md) — the push rule that stays unchanged.
- [The Python Core](2026-07-06-the-python-core.md) — why the tool is tested Python and not shell.
