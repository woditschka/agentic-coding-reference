#!/usr/bin/env bash
# Install or update the harness-stats tooling into ~/.claude/, or into
# CLAUDE_CONFIG_DIR when that names Claude Code's folder. This directory is
# the source of truth; the install-harness-statusline skill is the interactive
# front-end (drift table -> user approval -> apply).
#
#   tools/harness-stats/install.sh check   # report per-target drift, change nothing
#   tools/harness-stats/install.sh apply   # copy files, merge settings, smoke-test
#
# apply needs jq (for the settings.json merge). Claude Code must be restarted
# afterward: settings.json and skills are read at startup.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
mode="${1:?usage: install.sh check|apply}"
dst="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
# Claude Code hands statusLine.command to a shell, so a path with a space or
# another character a shell may read is stored in single quotes, the form
# every sh takes. A plain path is stored as it is.
statusline_cmd="$dst/harness-statusline.sh"
case "$statusline_cmd" in
  *[!A-Za-z0-9_./-]*) statusline_cmd="'$(printf '%s' "$statusline_cmd" | sed "s/'/'\\\\''/g")'" ;;
esac

pairs=(
  "harness-statusline.sh|$dst/harness-statusline.sh"
  "accounting.py|$dst/accounting.py"
  "cache-report.sh|$dst/cache-report.sh"
  "skills/cache-report/SKILL.md|$dst/skills/cache-report/SKILL.md"
)

# Renamed artifacts (old name|successor) whose pre-rename copies may linger in
# ~/.claude: check reports them, apply moves each aside under the suffix
# .retired. A file of that name may be the user's own, so none is deleted.
retired=(
  "cc_accounting.py|accounting.py"
  "statusline.sh|harness-statusline.sh"
)

file_status() { # <src> <target>
  [ -f "$2" ] || { echo "missing"; return; }
  if diff -q "$1" "$2" >/dev/null 2>&1; then
    echo "identical"
  else
    echo "drift ($( (diff "$1" "$2" || true) | grep -c '^[<>]') lines)"
  fi
}

settings_status() {
  local f="$dst/settings.json" want="$statusline_cmd" cmd
  [ -f "$f" ] || { echo "missing (no settings.json)"; return; }
  command -v jq >/dev/null 2>&1 || { echo "unknown (jq not installed)"; return; }
  cmd="$(jq -r '.statusLine.command // empty' "$f" 2>/dev/null || true)"
  if [ "$cmd" = "$want" ]; then echo "identical"
  elif [ -z "$cmd" ]; then echo "missing (no statusLine key)"
  else echo "drift (command is $cmd)"
  fi
}

case "$mode" in
check)
  for p in "${pairs[@]}"; do
    src="$here/${p%%|*}"; tgt="${p#*|}"
    printf '%-60s %s\n' "$tgt" "$(file_status "$src" "$tgt")"
  done
  for r in "${retired[@]}"; do
    old="${r%%|*}"
    if [ -f "$dst/$old" ]; then
      printf '%-60s %s\n' "$dst/$old" "retired (apply moves it to $old.retired; now ${r#*|})"
    fi
  done
  printf '%-60s %s\n' "$dst/settings.json statusLine" "$(settings_status)"
  ;;

apply)
  command -v jq >/dev/null 2>&1 || { echo "FAIL: jq is required for the settings.json merge" >&2; exit 1; }
  # Refuse before touching anything: a merge into unparseable JSON would die
  # mid-apply, leaving the files copied but settings.json unmerged.
  if [ -f "$dst/settings.json" ] && ! jq empty "$dst/settings.json" >/dev/null 2>&1; then
    echo "FAIL: $dst/settings.json is not valid JSON — fix it, then re-run (nothing installed)" >&2
    exit 1
  fi

  for p in "${pairs[@]}"; do
    src="$here/${p%%|*}"; tgt="${p#*|}"
    mkdir -p "$(dirname "$tgt")"
    cp "$src" "$tgt"
    case "$tgt" in *.sh | *.py) chmod +x "$tgt" ;; esac
    echo "installed $tgt"
  done

  # Sweep pre-rename copies so ~/.claude carries exactly one of each artifact.
  # The settings.json merge below repoints .statusLine.command at the new
  # statusline name.
  for r in "${retired[@]}"; do
    old="${r%%|*}"
    if [ -f "$dst/$old" ] && [ -e "$dst/$old.retired" ]; then
      echo "kept $dst/$old: $old.retired is taken (now ${r#*|})"
    elif [ -f "$dst/$old" ]; then
      mv "$dst/$old" "$dst/$old.retired"
      echo "moved retired $dst/$old to $old.retired (now ${r#*|})"
    fi
  done

  prev="$(jq -r '.statusLine.command // empty' "$dst/settings.json" 2>/dev/null || true)"
  if [ -n "$prev" ] && [ "$prev" != "$statusline_cmd" ]; then
    echo "note: replacing statusLine.command (was: $prev)"
  fi
  mkdir -p "$dst"
  # Absolute path in settings.json — "~" is unreliable across Claude Code versions.
  # The merge is built beside its target, so the move stays on one filesystem.
  tmp="$(mktemp "$dst/settings.json.XXXXXX")"
  trap 'rm -f "$tmp"' EXIT
  # Own only type and command; a user's padding (and any other statusLine key)
  # survives the merge. padding defaults to 1 when absent.
  if [ -f "$dst/settings.json" ]; then
    jq --arg cmd "$statusline_cmd" \
       '.statusLine = ((.statusLine // {}) + {type: "command", command: $cmd}) | .statusLine.padding //= 1' \
       "$dst/settings.json" > "$tmp"
  else
    jq -n --arg cmd "$statusline_cmd" \
       '{statusLine: {type: "command", command: $cmd, padding: 1}}' > "$tmp"
  fi
  # A settings.json that is a link into a dotfiles folder stays one: the
  # merge is written through it, and the linked file takes it.
  if [ -L "$dst/settings.json" ]; then
    cat "$tmp" > "$dst/settings.json"
  else
    mv "$tmp" "$dst/settings.json"
  fi
  echo "merged statusLine into $dst/settings.json"

  # Smoke tests — a failing install must not report success. Likely culprits on
  # failure: missing jq/awk, or a stat call that fell through GNU and BSD paths.
  # The name cache-report.sh resolve_project falls back to: every character
  # that is no ASCII letter or digit maps to '-'. Claude Code names a longer
  # path or one with a character outside the basic plane otherwise; the smoke
  # run then finds no transcript and runs on none.
  proj_dir="$dst/projects/$(pwd | sed 's![^a-zA-Z0-9]!-!g')"
  latest="$(ls -t "$proj_dir"/*.jsonl 2>/dev/null | head -1 || true)"
  sid="$(basename "${latest:-none}" .jsonl)"
  # jq builds the JSON — a working directory containing a quote or backslash
  # must not break the smoke payload.
  smoke_json="$(jq -n --arg cwd "$PWD" --arg sid "$sid" --arg tp "${latest:-}" \
    '{workspace: {current_dir: $cwd}, cwd: $cwd, session_id: $sid, transcript_path: $tp}')"
  # The stored command runs through a shell, as Claude Code runs it.
  if out="$(printf '%s' "$smoke_json" | sh -c "$statusline_cmd" 2>&1)" && [ -n "$out" ]; then
    echo "smoke: statusline OK"
  else
    echo "FAIL: statusline smoke test — output was: $out" >&2; exit 1
  fi
  # A fresh machine may have no transcripts yet — "No transcripts" is a healthy
  # empty state, not an install failure.
  crout="$("$dst/cache-report.sh" --list 2>&1 || true)"
  if grep -qE 'SESSION_ID|No transcripts' <<<"${crout%%$'\n'*}"; then
    echo "smoke: cache-report OK"
  else
    echo "FAIL: cache-report smoke test — output was: $crout" >&2; exit 1
  fi
  echo "done — restart Claude Code to load the statusline and the cache-report skill"
  ;;

*)
  echo "usage: install.sh check|apply" >&2; exit 1 ;;
esac
