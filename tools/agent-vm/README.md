# claude-vm

`claude-vm` runs Claude Code on a copy of the current project inside a virtual machine. The Mac's files, its IDE and its Docker engine stay out of the session's reach. The container tool [`claude-dev`](../agent-dev/README.md) remains the choice for short sessions beside the Mac's own work.

The reasons behind the design are in [the decision record](../../docs/adr/2026-12-25-claude-vm-confines-by-account-in-a-virtual-machine.md). What is specific to Parallels Desktop is in [PARALLELS.md](PARALLELS.md).

## Setup

Needed: a Mac with Apple silicon, Parallels Desktop for Mac with its `prlctl` command, Python 3.11 or newer, and git. `create` states what the Mac has when it is too small.

```bash
tools/agent-vm/install.sh     # the command and its files
claude-vm create              # the VM, from nothing
```

`create` runs about 15 minutes and announces each action. It needs one input, at its end: the administrator's password for the VM. `update`, `check-protections`, `blocked` and `stop --off` ask for it later. A `create` that stopped goes on behind its last finished stage when it is run again. Only a stop during Ubuntu's own installation needs `claude-vm cleanup` first.

The Claude login is the one step left. The first `claude-vm` in a project asks for it inside the VM.

`tools/agent-vm/install.sh check` shows whether the installed files differ from the repository. The `/install-claude-vm` skill checks, asks, and then installs.

## Daily work

```bash
cd ~/work/some-project
claude-vm
```

1. The project's state goes to the VM: commits, uncommitted changes and new files. Ignored files stay on the Mac.
2. Claude runs in the VM, on this terminal.
3. When Claude ends, its result comes back into the folder.

The command shows what came back. Files that a tool on the Mac runs or obeys by itself come first: git hooks, workflows, build files, scripts, agent and editor settings. **They are worth reading before the next build, commit or push on the Mac.**

| Situation | What happens |
|---|---|
| Bringing back failed | The command says so, and the work stays in the VM. A half-made change of the folder is put back. `claude-vm fetch` repeats it |
| The folder on the Mac changed during the session | The folder stays as it is. The VM's version is kept in `<machine>/<branch>`, by default `claude-vm/<branch>`. A second one gets the ending `-2`. The command prints how to merge it |
| Both sides changed, and the Mac's version is to win | `claude-vm --use-local` keeps the VM's version aside and starts from the Mac's |
| The result is not wanted | `claude-vm undo` puts the folder back to before the last sync, as long as the folder still is what that sync left |
| An ignored file or a nested repository on the Mac is in the way | Nothing is replaced. The command names it, and `claude-vm fetch` works once it is moved away |
| The VM went back to an older snapshot | Its copy replaces nothing. `claude-vm --use-local` brings it up to date |
| The session rewrote commits the Mac already has, or a merge or rebase is unfinished | The folder stays as it is. The command says why, and where the VM's version is kept |
| The session changed the branch | The folder follows, and the command names both branches. `claude-vm undo` restores both |
| A folder became a git repository of its own in the VM | Nothing is taken over, because no sync carries its files. Removing its `.git` there, and `git rm --cached -f <folder>` if it was staged, lets the next sync bring them |
| The VM removed a nested repository | It stays on the Mac, and the command names it. `claude-vm undo` works once it is moved away |
| A commit from the VM names a file that is ignored on the Mac | Nothing is replaced while such a file lies there. One made later stays on the Mac, and the next start names it |
| The Mac was turned off during a sync | The state before lies in the reference that ends in `/taking`: `git for-each-ref refs/claude-vm/machine` |
| A file was ignored or marked `--skip-worktree` at an earlier start, and is neither now | It stays on the Mac, and the next start names it. That holds as well when a commit from the VM or an `undo` made git track it. What is staged or committed here travels, with that content. A later edit needs `git add` again. `claude-vm --send-unignored` lets all such files travel as they are |
| A new file is covered by an ignore rule the project had earlier | The same |
| An ignored file that travelled earlier differs on both sides | Each side keeps its own, and the command names it. The other changes arrive |
| Git's settings include another file: in the repository's own settings, by branch name, or from inside the project | The command refuses, because that file could name a program to run. It works once the include is gone and its settings stand in `~/.gitconfig` |
| A file was saved while a failing sync was put back | The saved version stays, and the command names it with the commit that holds the earlier one |
| A file was staged with other content than on disk | The staged version is kept in `refs/claude-vm/staged/` when the sync moves the branch |

Pushing stays on the Mac. The VM holds no credential for GitHub.

Not carried, and refused or named: shallow clones, partial checkouts, Git LFS and other content filters, repositories with SHA-256 objects, and a repository nested inside the project. A file git cannot read in the VM stays there, and the command names it. A `.git` that points at another repository is refused as well. Other branches with new commits, stashes and tags stay in the VM, and the command names them.

Only the branch that is checked out travels to the VM. A comparison with `main` there needs `main` to have been checked out once, and shows its state of that day. Claude starts at the repository's root, also when the command runs in a subfolder.

A sync carries up to 1,000,000 files and folders and 16 GB, and up to 2 GB of new packed data from the VM.

Two folders are refused: one that holds the personal git settings, such as a dotfiles repository, and one that is or contains the home folder. Git looks into a nested repository under that repository's own settings, so a nested repository from a stranger needs the same care as anywhere else on the Mac.

## Commands

| Command | Effect |
|---|---|
| `claude-vm` | Mirror the project, run Claude, bring the result back |
| `claude-vm fetch` | Bring the result back by hand |
| `claude-vm undo` | Put the folder back to before the last sync |
| `claude-vm create` | Build the machine, or go on after a failure |
| `claude-vm update` | Update Claude Code, the build tools and the VM's settings, then test the protections |
| `claude-vm update --all` | Also update Ubuntu and test a start with a broken firewall. A Parallels VM gets a snapshot first. Refused while Claude runs there |
| `claude-vm stop` | Suspend the VM, which frees its memory. `--off` shuts Ubuntu down instead. Refused while Claude runs there |
| `claude-vm blocked` | List the hosts the proxy refused, for a download that fails |
| `claude-vm check-protections` | Try to break each protection. `create` and `update` do it by themselves |
| `claude-vm check-protections --all` | Also restart once with a broken firewall, after a question |
| `claude-vm delete` | Delete a VM that `create` built, after its name was typed |
| `claude-vm cleanup` | Delete the Ubuntu image, logs and half-built VMs, after one question |

`--on <machine>`, or a name behind a command, picks another machine of `hosts.toml`.

**Selection stays with the terminal.** A drag selects text as in any other window, and Cmd+C copies it. The VM sets `CLAUDE_CODE_DISABLE_MOUSE_CLICKS=1` for this, so clicks inside Claude do nothing, while the wheel still scrolls. Without it, Claude Code takes the drag and sends the text in a form macOS Terminal does not accept. No session has confirmed the effect.

## Configuration

Two files under `~/.config/claude-vm/` are the only place to edit. An unknown entry is refused by name.

- **`hosts.toml`** names the machines and, optionally, their size. Without a size, `create` computes one from the Mac.
- **`claude-vm.toml`** holds the allow-list. The next `claude-vm` shows a change and asks whether to run `claude-vm update`, which installs it as root in the VM. Without the update, the VM keeps its present settings. Squid's list and the list of Claude Code's sandbox both come from it.

`create` and `update` also copy from `~/.claude`: `CLAUDE.md`, skills, agents, commands, and the keys `model` and `theme`. Hooks travel only with `copy_hooks = true`. A login, permissions, sandbox rules and `env` never travel. Copying adds and replaces; it removes nothing in the VM.

The status line comes from [`tools/harness-stats`](../harness-stats/README.md). `create` and `update` install the version that `install.sh` copied, and `check-protections` compares it. After a `git pull`, `install.sh` runs first. The next `claude-vm` then offers the update.

The versions of Java, Node and the linters come from `claude-dev`'s Dockerfile. Go is the newest stable release, as there.

## An IDE on the VM

`create` prints an `Include` line that goes first in `~/.ssh/config`. With it, JetBrains Gateway finds the VM as the host `claude-vm`. Projects lie under `/home/dev/work`. The IDE does not start the VM. The IDE is meant for watching: an edit made there comes back with the next sync.

## What protects what

| Layer | What it holds |
|---|---|
| The virtual machine | The Mac's files, clipboard, IDE and devices are not reachable, except a gamepad ([Parallels](PARALLELS.md#isolation)). No folder is shared |
| The account `dev` | It runs Claude and all project code. It can start no program with root's rights |
| The firewall | Only named system accounts may send anything, and replies may leave. `dev` reaches this machine's own proxy alone |
| The proxy | HTTPS to listed names. An unlisted name is refused before it is looked up |
| Claude Code's sandbox | A second list of the same hosts, and no writing outside the project and the build caches |
| The start order | Without a loaded firewall the network stays off |
| The sync | The Mac opens every connection and checks every answer. `.git/hooks` never travels; a hook kept as a project file does. Of the git settings, the ignore rules and the author's name and email go to the VM, and none comes back |

## What remains open

- **Synced code runs on the Mac.** Building, testing or pushing there runs what the session wrote. The list of changes is the guard.
- **An allowed host is a way out.** The proxy sees names, never content. `github.com` is on the list for Gradle's wrapper.
- **The Claude login lies in the VM**, readable by project code that runs outside Claude's sandbox.
- **Projects in one VM can read each other.** Work of another trust level needs another machine in `hosts.toml`.
- **Java programs that open their own connections stay offline inside Claude's sandbox.** Its proxy asks for a login they do not send.
- **Claude's terminal output reaches the Mac's terminal unfiltered**, as in every SSH session.
- **A flaw in the VM's kernel ends its network rules.** The hypervisor then still protects the Mac.

Not tested: a machine other than a Parallels VM, JetBrains Toolbox in place of Gateway, Maven 3.9.

## Another machine over SSH

An entry with `type = "ssh"` names any machine with Ubuntu 26.04 and an account `sysadmin` that may use sudo. `claude-vm create <name>` makes the keys, says where the public one goes, shows the host key for comparison, and sets the machine up. SSH has to listen on one port there. The setup takes the machine over: only `sysadmin` and `dev` can log in afterwards. When sudo there already asks for a password, `create` keeps that password.

## Tests

```bash
cd tools/agent-vm && python3 -m unittest discover -s tests -t .
```

The suite plays whole syncs between two folders, and a VM under someone else's control. The protections inside the VM are proven by `claude-vm check-protections`, on the machine itself.
