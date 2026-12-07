#!/usr/bin/env bash
# Install the harness engine sliver into the consuming project.
#
#   bash <plugin>/setup.sh [target-project-dir] [--fresh]   # default: $PWD
#
# Run this after installing an agent-team plugin from the marketplace,
# and AGAIN after every plugin update: the plugin cache advances on update,
# but the project-side engines and managed chapters advance only here.
# The plugin (skills, agents, hooks) lives in the tool's read-only plugin cache;
# its skills invoke deterministic engines by PROJECT-relative paths —
# scripts/agent-team/handoff.py, scripts/agent-team/doctor.py,
# schemas/scratch/…. Those engines must
# live in the project, not the cache, so the references resolve. This script
# copies them — bundled in the plugin under _engine/ — into the project, then
# ensures the gitignore block present so they stay untracked (the marketplace
# channel keeps the harness runtime out of git, like the manifest channel). The
# gitignore refresh is ensure-present and re-runs on every upgrade, so a newly
# added runtime path reaches an already-installed project.
#
# Self-locating via $0: it copies its own sibling _engine/ payload, so it needs
# no environment variable. The plugin's materialize skill runs it with the plugin
# root expanded; or run it by hand from the project root.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
fresh=""
target_arg=""
for arg in "$@"; do
  case "$arg" in
    --fresh) fresh="--fresh" ;;
    *) target_arg="$arg" ;;
  esac
done
target_arg="${target_arg:-$PWD}"
target="$(cd "$target_arg" && pwd)"
src="$here/_engine"
[ -d "$src" ] || { echo "setup: bundled engine payload not found at $src" >&2; exit 1; }

# The engines and this script's helpers need Python 3.11 or later. An older
# python3, or none, stops here with what was found, before the first write.
command -v python3 >/dev/null 2>&1 || {
  echo "setup: needs Python 3.11 or later, found no python3 on the PATH. Install Python 3.11 or later and put it first on the PATH. Nothing was installed." >&2
  exit 1
}
python3 -c 'import sys; raise SystemExit(sys.version_info < (3, 11))' || {
  found="$(python3 -c 'import sys; print(sys.version.split()[0] + " at " + sys.executable)' 2>/dev/null || echo "a python3 that does not run")"
  echo "setup: needs Python 3.11 or later, found $found. Install Python 3.11 or later and put it first on the PATH. Nothing was installed." >&2
  exit 1
}

# The upgrade window: this release upgrades an install of its own minor line
# or the line before, named by the bundled UPGRADE-FLOOR. The project's rules
# file carries the release date of its installed harness. An older install
# stops here, before the first write, with exit 3; --fresh installs over it
# and migrates nothing. The plugin's materialize skill makes that offer.
# shellcheck disable=SC2086  # the flag is one word or nothing
python3 -I -B "$here/upgrade_floor.py" check "$target" "$here/UPGRADE-FLOOR" $fresh || {
  rc=$?
  [ "$rc" -eq 3 ] || echo "setup: the upgrade-window check failed; nothing was installed" >&2
  exit "$rc"
}

# Channel sanity: this script is the marketplace channel's installer. A
# layout.toml declaring another channel means a later /materialize would
# install the full runtime beside the plugin's namespaced surfaces (skills,
# agents, and hooks all loaded twice). The declaration is
# project-owned and setup never edits it. A project that declares another
# channel stops here, before the first write, with the line to change.
layout="$target/scripts/layout.toml"
if [ -f "$layout" ]; then
  # Scope to the [harness] table (first sed range), so a 'channel' key in a
  # project-owned table cannot satisfy or confuse the check. Tolerate
  # whitespace, single or double quotes, and a trailing comment; the trailing
  # .* also keeps any bytes after the value out of the echo below.
  declared="$(sed -n '/^\[harness\]/,/^\[/p' "$layout" \
    | sed -n "s/^[[:space:]]*channel[[:space:]]*=[[:space:]]*[\"']\([a-z]*\)[\"'].*/\1/p" \
    | head -n 1)"
  if [ "${declared:-}" != "marketplace" ]; then
    echo "setup: $layout declares channel = \"${declared:-<unset>}\" — this is a marketplace install." >&2
    echo "       A project on that channel installs from a clone of the reference. To move it to the plugin, follow the channel switch in the adoption guide, then run the plugin's materialize skill." >&2
    echo "       Nothing was installed." >&2
    exit 1
  fi
fi

# A gate verb the manifest requires but the project's [gate].verbs lacks: the
# build-pass schema enumerates its verbs from that list, so the implementer
# cannot record the check and it drops out of the ledger unseen. The doctor
# fails on it; this warning reaches the consumer at install time, before the
# first slice runs without it. layout.toml is project-owned, so setup never
# edits it. The check is advisory: a layout the parser rejects, or a python3
# without tomllib, reports why and the install goes on; the doctor owns the
# failure. python3 is already required by the chapter refresh below.
if [ -f "$layout" ] && [ -f "$src/scripts/agent-team/doctor-expectations.toml" ]; then
  if missing="$(python3 -I - "$layout" "$src/scripts/agent-team/doctor-expectations.toml" 2>&1 <<'PY'
import sys, warnings
warnings.simplefilter("ignore")
try:
    import tomllib
    layout, manifest = (tomllib.load(open(p, "rb")) for p in sys.argv[1:3])
    gate = layout.get("gate")
    required = manifest.get("gate", {}).get("required_verbs", [])
    if isinstance(gate, dict) and isinstance(gate.get("verbs"), list):
        declared = {v for v in gate["verbs"] if isinstance(v, str)}
        print(" ".join(str(v) for v in required if v not in declared))
except Exception as exc:  # noqa: BLE001 — one line reaches the consumer, the doctor owns the verdict
    print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
    sys.exit(1)
PY
)"; then
    if [ -n "${missing:-}" ]; then
      echo "WARNING: $layout [gate].verbs lacks: $missing" >&2
      echo "         The gate skill runs these checks, but a build-pass cannot record an undeclared verb, so they drop out of the ledger unseen." >&2
      echo "         Add the verb(s) to [gate].verbs; the doctor fails until they are present." >&2
    fi
  else
    echo "WARNING: gate-vocabulary check skipped — the doctor reports the layout: ${missing:-no detail}" >&2
  fi
fi

# Every file setup writes must land inside the project: the engine files, and
# the two project files it refreshes in place, .gitignore and AGENTS.md. A
# symlinked directory or file on one of those paths, such as a .claude that
# points elsewhere, would carry the write outside the tree the operator
# named, so the install stops before the first write.
if ! escaped="$( { (cd "$src" && find . -type f ! -name '.gitignore-block' -print0) \
    && printf '%s\0' .gitignore AGENTS.md; } \
  | python3 -I -c '
import os, sys
target = os.path.realpath(sys.argv[1])
for rel in sys.stdin.buffer.read().decode("utf-8", "surrogateescape").split("\0"):
    if not rel:
        continue
    rel = os.path.normpath(rel)
    path, broken = target, False
    for part in rel.split(os.sep):
        path = os.path.join(path, part)
        broken = broken or (os.path.islink(path) and not os.path.exists(path))
    dest = os.path.realpath(os.path.join(target, rel))
    if broken or os.path.commonpath([target, dest]) != target:
        print(rel)
        sys.exit(1)
' "$target")"; then
  if [ -z "$escaped" ]; then
    echo "setup: could not check the engine destinations under $target (python3 or find failed); nothing was installed" >&2
    exit 1
  fi
  echo "setup: $escaped sits behind a broken symlink, or one that leaves $target — replace the symlink with a real directory or file; nothing was installed" >&2
  exit 1
fi

# Plan the rules-file migration before the first write. A project with two
# authored rules files, or a legacy file the migration cannot fold, stops here
# with nothing installed; the rename itself runs below, beside the chapter
# refresh.
migrate="$here/rules-file/migrate-rules-file.py"
if [ -f "$migrate" ]; then
  python3 "$migrate" "$target" --plan >/dev/null
fi

# Until the engine directory exists, scripts/ is the namespace an older
# install wrote its engines into. Read before the copy creates it: the pruner
# removes a retired engine beside the directory on this run alone. The former
# router marks such an install, and every released router names the ledger
# path. A project that never had one, or whose scripts/handoff.py is its own,
# keeps every file under scripts/, whatever its name.
former_layout=""
if [ ! -d "$target/scripts/agent-team" ] &&
  [ -f "$target/scripts/handoff.py" ] &&
  grep -q -F '.scratch/handoff.jsonl' "$target/scripts/handoff.py"; then
  former_layout="--former-layout"
fi

copied=0
while IFS= read -r -d '' f; do
  f="${f#./}"
  mkdir -p "$target/$(dirname "$f")"
  cp -p "$src/$f" "$target/$f"
  copied=$((copied + 1))
done < <(cd "$src" && find . -type f ! -name '.gitignore-block' -print0)

# Retired-path pruning — the removal half of the upgrade. The bundled
# retired-paths.txt is the manifest of consumer-relative paths the
# harness once produced and no longer does; prune-retired.py removes those
# inside the engine-sliver namespaces this channel's installs own, and only
# reports the rest for hand removal. Guards: a path the current _engine still
# produces is never touched (reintroduction wins), a declared [harness]
# extension is kept and reported, a path resolving outside the project via a
# symlink is skipped, and an unparseable layout.toml prunes nothing. A pruner
# failure warns and continues — cleanup must never abort an install. The
# warning carries the command that prunes by hand, since a later run no longer
# reads scripts/ as the former layout.
if [ -f "$here/prune-retired.py" ] && [ -f "$here/retired-paths.txt" ]; then
  # shellcheck disable=SC2086  # the flag is one word or nothing
  if ! python3 -B "$here/prune-retired.py" "$here" "$target" $former_layout; then
    echo "WARNING: retired-path pruning failed — continuing; the retired files stay in place. Remove them with: python3 -B '$here/prune-retired.py' '$here' '$target' $former_layout" >&2
  fi
fi

# Keep the engines untracked — the marketplace channel's doctor invariant. The
# bundled refresh ensures every harness runtime path present, additively: a fresh
# install gains the whole block, and a plugin UPGRADE that added a runtime path
# reaches an already-installed project (the append-once freeze this replaces did
# not). Ensure-present only — a project's own ignores are never touched. This is
# the marketplace equivalent of materialize.py's Tier-1 refresh on the copy
# channel; it re-runs on every setup, like the managed-chapters refresh below.
gi="$target/.gitignore"
if [ -f "$here/refresh-gitignore.py" ] && [ -f "$src/.gitignore-block" ]; then
  gi_status="$(python3 "$here/refresh-gitignore.py" "$gi" "$src/.gitignore-block" marketplace)"
  echo "$gi_status"
fi

echo "harness engines installed: $copied file(s) into $target (gitignored, untracked)"

# The suites an earlier release installed. A plugin carries none, and
# everything under scripts/agent-team/ is the harness's own, so they go.
engines="$target/scripts/agent-team"
if [ -d "$engines" ] && [ ! -L "$engines" ]; then
  # The suite directory goes whole, its helpers and caches included: a link
  # as the link, a directory as its entries first and then itself.
  find "$engines" -maxdepth 1 -type l -name tests -exec rm -f {} +
  if [ -d "$engines/tests" ]; then
    find "$engines/tests" ! -type d -exec rm -f {} +
    find "$engines/tests" -depth -type d -exec rmdir {} +
  fi
  find "$engines" -type f -name 'test_*.py' -exec rm -f {} +
  # The interpreter must see only the bytes this install laid down: a stale
  # __pycache__ artifact can stay import-valid across the mtime-preserving
  # copy. A linked cache is removed as the link, before the directories.
  find "$engines" -type l -name __pycache__ -exec rm -f {} +
  find "$engines" -type d -name __pycache__ -prune -exec rm -rf {} +
fi

# Install-time verification: every copied engine file matches the checksum
# the plugin bundles, every engine module imports, and every engine command
# answers --help on this machine's python3. A failure means a partial copy or
# a host the engines do not start on: fail loud now, not in the middle of a
# slice. The behaviour of the engines is tested at the source, before a release.
if ! python3 -I -B "$here/verify-install.py" "$here" "$target"; then
  echo "setup: the installed engines are not healthy on this host" >&2
  exit 1
fi

# Fold a legacy CLAUDE.md into AGENTS.md, the marketplace equivalent of
# materialize.py's rename on the copy channel. The plan above already refused
# a project it cannot fold. The report is captured first, so a failure exits
# through set -e and never hides behind the pipe.
if [ -f "$migrate" ]; then
  migrated="$(python3 "$migrate" "$target")"
  if [ -n "$migrated" ]; then
    printf '%s\n' "$migrated" | sed 's/^/rules file: /'
  fi
fi

# Refresh the harness-managed chapters of AGENTS.md, if the project has one. The
# chapters (Agent Usage, Memory, Writing Standards, Scratch Directory,
# Documentation Updates) are harness-owned doctrine, identified by their heading
# — this is the marketplace equivalent of what materialize.py does on the copy
# channel. The bundled rules-file/ stays in the read-only plugin cache; only the
# project's AGENTS.md is written, and only its managed chapters. A project with
# no AGENTS.md yet is scaffolded by 'init' (below), which fills the chapters.
if [ -f "$target/AGENTS.md" ] && [ -f "$here/rules-file/refresh-chapters.py" ]; then
  ch="$(python3 "$here/rules-file/refresh-chapters.py" "$target/AGENTS.md" "$here")"
  echo "managed chapters: $ch"
fi

if [ ! -f "$target/AGENTS.md" ]; then
  echo "next: the project has no AGENTS.md yet. Scaffold the project-owned files with the plugin's init skill, then run the plugin's materialize skill again."
fi
echo "upgrades: after every 'plugin update', run the plugin's materialize skill — the update advances only the cached plugin surfaces; the project-side engines and chapters update here."
