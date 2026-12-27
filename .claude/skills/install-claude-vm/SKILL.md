---
name: install-claude-vm
description: >-
  Install or update the claude-vm tooling — the claude-vm command, its modules,
  the files it sets a virtual machine up with, and the default policy and
  machines files — from this repo's tools/agent-vm/ into ~/.local/bin and
  ~/.config/claude-vm. Thin front-end for tools/agent-vm/install.sh: run its
  check mode to show drift, apply only on the user's approval. Use when the
  user asks to install claude-vm, set up the virtual machine for Claude, or
  update that command. Examples: "install claude-vm", "install the vm",
  "update claude-vm".
compatibility: claude-code
metadata:
  version: "1.0"
---

# install-claude-vm

The mechanics live in `tools/agent-vm/install.sh`. The skill adds the approval gate: **never apply without the user's explicit OK.** It installs the `claude-vm` command only. The container commands (`claude-dev` and its siblings) install separately.

## Process

1. **Detect drift.** Run from the repo root:
   ```bash
   tools/agent-vm/install.sh check
   ```
   It prints `identical`, `drift` or `missing` for the command, for the folder `lib`, and for the two files the user owns: `claude-vm.toml` and `hosts.toml`.

2. **Show the result and get approval.** Offer the diff of a drifted file on request. If all four are `identical`, report that and stop. If only a user file differs, go to step 4.

   The installed files run on the Mac, and as root in the VM. When `tools/agent-vm`, `tools/agent-dev` or `tools/harness-stats` carries changes that are not committed, say so and name them before asking.

3. **Apply:**
   ```bash
   tools/agent-vm/install.sh apply
   ```
   It replaces the command and `lib`, keeps both user files, and starts `claude-vm --help` once. On a non-zero exit, report the exact output and do not declare success.

4. **Handle policy drift.** `apply` keeps an existing `claude-vm.toml`. When the shipped file differs, show the diff and offer to merge the additions. Edit the user's file only with approval. `install.sh reset-config` restores both shipped files and keeps the old ones as `.bak`. Offer it only when the user wants to discard their configuration.

5. **Report.** State what changed, then name the next step for the user to run in a terminal:
   - no VM yet: `claude-vm create`
   - an existing VM: `claude-vm update`, which brings the VM to the installed version. The next `claude-vm` offers the same, without the build tools when their versions did not change

## What this skill does NOT do

- **Build, change or delete a VM.** `create`, `update` and `delete` ask for a password or a confirmation, so the user runs them.
- **Log in.** The Claude login happens inside the VM, at the first start.
- **Edit the allow-list.** `[egress] allow` is the user's policy. Suggest an entry; never add one unasked.
- **Edit `~/.ssh/config`.** `create` prints the line an IDE needs.
