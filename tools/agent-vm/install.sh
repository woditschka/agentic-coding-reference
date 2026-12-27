#!/usr/bin/env bash
# install.sh — install the claude-vm command on this Mac.
#   install.sh check         show drift between the repo copies and the installed files
#   install.sh apply         install or update (default)
#   install.sh reset-config  restore the shipped policy and machines files (keeps the old ones as .bak)
#   command -> ~/.local/bin/claude-vm       (override: BIN)
#   data    -> ~/.config/claude-vm/         (override: CLAUDE_VM_HOME)
#
# lib/ holds the tool: agent_vm.py, agent_vm_config.py, agent_vm_parallels.py, agent_vm_show.py, agent_vm_ssh.py,
# agent_vm_state.py, connect.py, project_state.py, project_sync.py, installer-answers.yaml and guest/. From
# tools/agent-dev come agent_dev_config.py and the Dockerfile, which names the tool versions, and from
# tools/harness-stats the status line. claude-vm.toml and hosts.toml belong to the operator: apply never replaces them.
#
# Everything here runs on the Mac, and as root in the VM. Install from a checkout whose tools/ no session has written.
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd -P)"
TOOLS="$(dirname "$SRC")"
BIN="${BIN:-$HOME/.local/bin}"
DATA="${CLAUDE_VM_HOME:-$HOME/.config/claude-vm}"
MODE="${1:-apply}"
modules=(agent_vm.py agent_vm_config.py agent_vm_parallels.py agent_vm_show.py agent_vm_ssh.py agent_vm_state.py
  connect.py project_state.py project_sync.py installer-answers.yaml)
stats=(install.sh harness-statusline.sh accounting.py cache-report.sh skills/cache-report/SKILL.md)
operator=(claude-vm.toml hosts.toml)

assemble(){ # <folder>: lay the library out as it is installed
  local f
  mkdir -p "$1/guest/units" "$1/harness-stats/skills/cache-report"
  for f in "${modules[@]}"; do cp "$SRC/$f" "$1/$f"; done
  cp "$TOOLS/agent-dev/agent_dev_config.py" "$TOOLS/agent-dev/Dockerfile" "$1/"
  # fetch.py serves both sides; the Mac imports it from beside the modules.
  cp "$SRC/guest/fetch.py" "$1/fetch.py"
  for f in "$SRC"/guest/*; do if [ -f "$f" ]; then cp "$f" "$1/guest/"; fi; done
  cp "$SRC"/guest/units/* "$1/guest/units/"
  for f in "${stats[@]}"; do cp "$TOOLS/harness-stats/$f" "$1/harness-stats/$f"; done
  chmod -R u=rwX,go= "$1"
}

status(){ # <repo copy> <installed>
  if [ ! -e "$2" ]; then echo missing; elif diff -rq "$1" "$2" >/dev/null; then echo identical; else echo drift; fi
}

work="$(mktemp -d "${TMPDIR:-/tmp}/claude-vm.XXXXXX")"
trap 'rm -rf "$work"' EXIT
case "$MODE" in
  check)
    assemble "$work/lib"
    printf '%-46s %s\n' "$BIN/claude-vm" "$(status "$SRC/claude-vm" "$BIN/claude-vm")"
    printf '%-46s %s\n' "$DATA/lib" "$(status "$work/lib" "$DATA/lib")"
    if [ -d "$DATA/lib" ]; then diff -rq "$work/lib" "$DATA/lib" | sed 's/^/    /' || true; fi
    for f in "${operator[@]}"; do printf '%-46s %s\n' "$DATA/$f" "$(status "$SRC/$f" "$DATA/$f") (kept on apply)"; done
    ;;
  apply)
    mkdir -p "$BIN" "$DATA"
    chmod 700 "$DATA"
    rm -rf "$DATA/lib.new"
    assemble "$DATA/lib.new"
    rm -rf "${DATA:?}/lib"
    mv "$DATA/lib.new" "$DATA/lib"
    install -m 0755 "$SRC/claude-vm" "$BIN/claude-vm"
    for f in "${operator[@]}"; do
      if [ -f "$DATA/$f" ]; then echo "kept existing: $DATA/$f"; else install -m 0600 "$SRC/$f" "$DATA/$f"; echo "installed: $DATA/$f"; fi
    done
    CLAUDE_VM_HOME="$DATA" "$BIN/claude-vm" --help >/dev/null || { echo "install.sh: claude-vm --help did not run, so the install is not confirmed. It needs Python 3.11." >&2; exit 1; }
    echo "installed: $BIN/claude-vm and $DATA/lib"
    case ":$PATH:" in *":$BIN:"*) ;; *) echo "install.sh: $BIN is not on PATH, so claude-vm runs only by its full path.";; esac
    ;;
  reset-config)
    mkdir -p "$DATA"
    for f in "${operator[@]}"; do
      if [ -f "$DATA/$f" ]; then cp "$DATA/$f" "$DATA/$f.bak"; fi
      install -m 0600 "$SRC/$f" "$DATA/$f"
      echo "restored: $DATA/$f"
    done
    ;;
  *) echo "usage: install.sh [check|apply|reset-config]" >&2; exit 2;;
esac
