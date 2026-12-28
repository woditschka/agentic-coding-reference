#!/bin/bash
# install.sh — install one agent-dev command centrally. Each tool installs on
# its own: installing one command never touches another.
#   install.sh <tool> check         show drift between the repo copies and the installed targets
#   install.sh <tool> apply         install/update the targets (default when no mode is given)
#   install.sh <tool> update        apply, then rebuild every layer of the tool's image from a
#                                   freshly pulled Debian (<command> update --all)
#   install.sh <tool> reset-config  restore the shipped policy file (keeps the old one as .bak,
#                                   or as .bak.<date> beside an earlier .bak)
# <tool> is claude (the claude-dev command), opencode (the opencode-dev command),
# vibe (the vibe-dev command) or codex (the codex-dev command). all runs check, apply
# or update for the four in turn: a failure in one does not stop the next, and the
# exit is non-zero when any failed. The images share one base stage: all update
# hands every command the same base stamp, so the first build makes the base and the
# others stand on it. Ctrl-C ends the whole run. reset-config takes one tool at a
# time. update starts the installed command, which refuses a directory that contains
# its own files: run it from a clone, not from the home folder.
#   command -> ~/.local/bin/<command>             (override: BIN=/usr/local/bin, may need sudo)
#   data    -> ~/.config/<command>/{agent-dev, host_path.sh, agent_dev.py, agent_dev_config.py,
#                                   agent_dev_profiles.py, Dockerfile, open_weight_preflight.py,
#                                   <command>.toml, and the tool's own helpers}
#             (override: <COMMAND>_HOME, e.g. CLAUDE_DEV_HOME)
#
# The policy file is the operator's: an existing <command>.toml is never overwritten by
# apply. agent_dev.py parses that policy and the tool's profile and generates the proxy's
# rules; open_weight_preflight.py checks the [open-weight] model map against the peer
# before a --ow launch. claude-dev adds claude_dev_scrub.py, which builds the
# container-private ~/.claude.json replica, and ide_preflight.py, the IDE-oracle
# preflight. opencode-dev, vibe-dev and codex-dev add no helper of their own.
#
# Everything installed here runs on the host, and check mode runs this checkout's
# agent_dev.py to read the installed policy. Install from a checkout whose
# tools/agent-dev no confined session has written.
#
# No migration path: this installs the current tool and removes the files an
# earlier version of it installed. Coming
# from the claude-pod predecessor, carry its data dir (saved login, container
# state) by hand ONCE, before installing, or the cost is a fresh /login:
#     mv ~/.config/claude-pod ~/.config/claude-dev
#     rm -f ~/.local/bin/claude-pod
set -euo pipefail
# A relative `cd` below must never follow the caller's CDPATH.
unset CDPATH
# The PATH as the first installer of a run found it, for the note on BIN.
INSTALL_CALLER_PATH="${INSTALL_CALLER_PATH:-${PATH:-}}"; export INSTALL_CALLER_PATH
# PATH is cleaned before the first program is looked up; host_path.sh says why.
case "$0" in */*) host_path="${0%/*}/host_path.sh";; *) host_path=./host_path.sh;; esac
[ -f "$host_path" ] || { printf '%s\n' "install.sh: host_path.sh is missing beside $0, so nothing was installed. Run install.sh from a complete clone of the reference." >&2; exit 1; }
# shellcheck source=tools/agent-dev/host_path.sh
. "$host_path"
case "$0" in */*) SRC="$(cd "${0%/*}" && /bin/pwd -P)";; *) SRC="$(/bin/pwd -P)";; esac
unset host_path
BIN="${BIN:-$HOME/.local/bin}"
TOOL="${1:-}"
MODE="${2:-apply}"
usage(){
  echo "usage: install.sh <claude|opencode|vibe|codex> [check|apply|update|reset-config]" >&2
  echo "       install.sh all [check|apply|update]" >&2
  exit 2
}

if [ "$TOOL" = all ]; then
  case "$MODE" in check|apply|update) ;; *) usage;; esac
  failed=()
  # Docker answers Ctrl-C with an ordinary exit, which the loop would read as one
  # tool's failure and go on to the next build.
  trap 'echo "install.sh: $MODE stopped at $t-dev; the commands after it are unchanged." >&2; exit 130' INT
  AGENT_DEV_BASE_STAMP="$(date +%s)"; export AGENT_DEV_BASE_STAMP
  for t in claude opencode vibe codex; do
    echo "== $t-dev: $MODE"
    "$SRC/install.sh" "$t" "$MODE" || failed+=("$t-dev")
  done
  if [ ${#failed[@]} -gt 0 ]; then
    echo "install.sh: $MODE failed for: ${failed[*]}. The error is under each command's heading above." >&2
    exit 1
  fi
  exit 0
fi

# Files every command's install carries: the engine, its modules and the image.
engine=(agent-dev host_path.sh agent_dev.py agent_dev_config.py agent_dev_profiles.py Dockerfile open_weight_preflight.py)
case "$TOOL" in
  claude)
    CMD=claude-dev
    tool_files=(claude_dev_scrub.py ide_preflight.py)
    retired_files=(claude_dev_config.py);;
  opencode)
    CMD=opencode-dev
    tool_files=()
    retired_files=();;
  vibe)
    CMD=vibe-dev
    tool_files=()
    retired_files=();;
  codex)
    CMD=codex-dev
    tool_files=()
    retired_files=();;
  *) usage;;
esac
# The data dir's override variable is the command's name, upper-cased with
# underscores and _HOME appended (claude-dev -> CLAUDE_DEV_HOME).
HOME_VAR="$(printf '%s' "$CMD" | tr 'a-z-' 'A-Z_')_HOME"
DATA="${!HOME_VAR:-$HOME/.config/$CMD}"
# check reads the policy from the filesystem root, so a relative data dir is
# resolved against the directory the installer was started in.
case "$DATA" in /*) ;; *) DATA="$PWD/$DATA";; esac
POLICY="$CMD.toml"

# Files whose content this tool owns: apply always overwrites them.
managed=("${engine[@]}" ${tool_files[@]+"${tool_files[@]}"})
# Files an earlier version installed and nothing reads any more: check reports
# them, apply removes them.
retired=(${retired_files[@]+"${retired_files[@]}"})

status(){ # <repo-copy> <installed-target>
  if [ ! -e "$2" ]; then echo "missing"
  elif cmp -s "$1" "$2"; then echo "identical"
  else echo "drift ($(diff "$1" "$2" | grep -c '^[<>]') lines)"; fi
}

# The statusline lives in ~/.claude, which is not shared wholesale — so a
# config this script CREATES shares exactly the harness-stats files present
# at that moment. Written into the [mounts] ro array as the file is generated;
# an existing config is never rewritten. Claude Code's tree only: another
# tool's policy starts from the shipped file unchanged.
write_config(){ # <dest>
  local found=() f
  if [ "$TOOL" = claude ]; then
    for f in harness-statusline.sh accounting.py cache-report.sh; do
      [ -f "$HOME/.claude/$f" ] && found+=("  \"\$HOME/.claude/$f\",")
    done
  fi
  if [ ${#found[@]} -eq 0 ]; then
    install -m 0644 "$SRC/$POLICY" "$1"
    return 0
  fi
  # Replace the empty `ro = []` with the discovered entries; only that one line
  # changes. The entries pass via the ENVIRONMENT, not `awk -v`: a -v value may
  # not contain a newline, and BWK awk (macOS) refuses one — which once aborted
  # after `>` had truncated the target, leaving a zero-byte policy. Write to a
  # temp beside the destination (same filesystem, atomic mv), so a failure can
  # never leave a partial config either.
  local tmp="$1.tmp.$$"
  if ! entries="$(printf '%s\n' "${found[@]}")" awk '
    /^ro = \[\]$/ && !seen {
      print "# Written by install.sh: the harness-stats files found in ~/.claude"
      print "# at install time. ~/.claude is not shared wholesale, so the"
      print "# statusline needs these entries to work inside."
      print "ro = ["
      print ENVIRON["entries"]
      print "]"
      seen = 1
      next
    }
    { print }
  ' "$SRC/$POLICY" > "$tmp"; then
    rm -f "$tmp"; echo "could not generate $1" >&2; return 1
  fi
  mv "$tmp" "$1"
  chmod 644 "$1"
}

case "$MODE" in
  check)
    printf '%-46s %s\n' "$BIN/$CMD" "$(status "$SRC/$CMD" "$BIN/$CMD")"
    for f in "${managed[@]}"; do
      printf '%-46s %s\n' "$DATA/$f" "$(status "$SRC/$f" "$DATA/$f")"
    done
    for f in ${retired[@]+"${retired[@]}"}; do
      [ -e "$DATA/$f" ] && printf '%-46s %s\n' "$DATA/$f" "retired (removed on apply)"
    done
    s="$(status "$SRC/$POLICY" "$DATA/$POLICY")"
    case "$s" in
      missing) printf '%-46s %s\n' "$DATA/$POLICY" "missing (installed on apply)";;
      *)       printf '%-46s %s\n' "$DATA/$POLICY" "$s (kept on apply — operator policy; reset-config replaces it)";;
    esac
    # An installed config apply would KEEP but the launcher refuses (an unknown
    # table, a typo) ends every launch, and apply's smoke test cannot see it:
    # `help` answers before the policy is read. Say so here.
    # Check changes nothing: the reader runs from the filesystem root, writes
    # no bytecode, and reads none from beside the checkout's modules.
    if [ -f "$DATA/$POLICY" ] && ! err="$(cd / && python3 -E -s -B -X pycache_prefix="$DATA/pycache" "$SRC/agent_dev.py" --tool "$TOOL" settings "$DATA/$POLICY" 2>&1 >/dev/null)"; then
      printf '%-46s %s\n' "$DATA/$POLICY" "REFUSED by this version — fix it before apply, or reset-config"
      printf '%-46s %s\n' "" "${err#"$CMD": }"
    fi
    : # check reports; a clean report is a zero exit, not the last test's verdict
    ;;
  apply|update)
    mkdir -p "$BIN" "$DATA"
    install -m 0755 "$SRC/$CMD" "$BIN/$CMD"
    for f in "${managed[@]}"; do
      case "$f" in agent-dev) install -m 0755 "$SRC/$f" "$DATA/$f";; *) install -m 0644 "$SRC/$f" "$DATA/$f";; esac
    done
    for f in ${retired[@]+"${retired[@]}"}; do
      [ -e "$DATA/$f" ] && { rm -f "$DATA/$f"; echo "removed retired: $DATA/$f"; }
    done
    if [ -f "$DATA/$POLICY" ]; then
      echo "kept existing: $DATA/$POLICY"
    else
      write_config "$DATA/$POLICY"
    fi
    "$BIN/$CMD" help >/dev/null || { echo "install.sh: $BIN/$CMD help did not run, so the install is not confirmed. Run it by hand for the error." >&2; exit 1; }
    echo "installed command: $BIN/$CMD"
    echo "installed data:    $DATA/{$(IFS=,; echo "${managed[*]}"),$POLICY}"
    case ":$INSTALL_CALLER_PATH:" in *":$BIN:"*) ;; *) echo "install.sh: $BIN is not on PATH, so '$CMD' runs only by its full path. Add $BIN to PATH.";; esac
    if [ "$MODE" = update ]; then "$BIN/$CMD" update --all; fi
    ;;
  reset-config)
    mkdir -p "$DATA"
    # A policy that equals the restored text holds no edit, and copying it
    # would replace the backup of the operator's own.
    write_config "$DATA/$POLICY.new"
    # An earlier backup of other content is never replaced either: the
    # policy then goes beside it under a dated name. A failed copy ends the
    # run before the policy is touched.
    if [ -f "$DATA/$POLICY" ] && ! cmp -s "$DATA/$POLICY.new" "$DATA/$POLICY"; then
      backup="$DATA/$POLICY.bak"
      if [ -e "$backup" ] && ! cmp -s "$DATA/$POLICY" "$backup"; then
        backup="$backup.$(date +%Y%m%d%H%M%S)"
      fi
      cp "$DATA/$POLICY" "$backup"
      echo "kept old: $backup"
    fi
    mv "$DATA/$POLICY.new" "$DATA/$POLICY"
    echo "restored: $DATA/$POLICY"
    ;;
  *) usage;;
esac
