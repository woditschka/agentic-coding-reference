#!/usr/bin/env bash
# Install the harness engine sliver into the consuming project.
#
#   bash <plugin>/setup.sh [target-project-dir] [--fresh] [--preview]   # default: $PWD
#
# --preview runs the checks below, names each copied engine file that differs
# from the plugin and would be replaced, names each entry in scripts/agent-team/
# or schemas/scratch/ the plugin does not list and setup would leave, names each
# file of an older release setup would delete, and stops before the first write. It starts no file of the project. Every python3 call runs isolated (-I) and writes no bytecode (-B).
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
usage="usage: bash <plugin>/setup.sh [project-dir] [--fresh] [--preview]"
fresh=""
preview=""
target_arg=""
for arg in "$@"; do
  case "$arg" in
    --fresh) fresh="--fresh" ;;
    --preview) preview=1 ;;
    -*)
      shown="$(printf '%s' "$arg" | LC_ALL=C tr -cd '[:print:]')"
      echo "setup: $shown is not an option of setup.sh, so nothing was installed. Run it again with the options the usage line names." >&2
      echo "$usage" >&2
      exit 2
      ;;
    *) target_arg="$arg" ;;
  esac
done
target_arg="${target_arg:-$PWD}"
if [ ! -d "$target_arg" ]; then
  shown="$(printf '%s' "$target_arg" | LC_ALL=C tr -cd '[:print:]')"
  echo "setup: the project folder $shown does not exist, so nothing was installed. Run it again with the folder of an existing project." >&2
  echo "$usage" >&2
  exit 2
fi
target="$(cd "$target_arg" && pwd)"
src="$here/_engine"
[ -d "$src" ] || {
  echo "setup: the plugin's engine files are not at $src, so nothing was installed. Reinstall the plugin, then run /agent-team:materialize again." >&2
  exit 1
}

# The engines and this script's helpers need Python 3.11 or later. An older
# python3, or none, stops here with what was found, before the first write.
command -v python3 >/dev/null 2>&1 || {
  echo "setup: needs Python 3.11 or later, found no python3 on the PATH. Install Python 3.11 or later and put it first on the PATH. Nothing was installed." >&2
  exit 1
}
python3 -I -B -c 'import sys; raise SystemExit(sys.version_info < (3, 11))' || {
  found="$(python3 -I -B -c 'import sys; print(sys.version.split()[0] + " at " + sys.executable)' 2>/dev/null || echo "a python3 that does not run")"
  echo "setup: needs Python 3.11 or later, found $found. Install Python 3.11 or later and put it first on the PATH. Nothing was installed." >&2
  exit 1
}

# The upgrade window: the bundled UPGRADE-FLOOR names the oldest release an
# upgrade starts from. The project's rules file carries the release date of its
# installed harness. An older install stops here, before the first write, with
# exit 3; --fresh installs over it. The plugin's materialize skill makes that
# offer.
# shellcheck disable=SC2086  # the flag is one word or nothing
python3 -I -B "$here/upgrade_floor.py" check "$target" "$here/UPGRADE-FLOOR" $fresh || {
  rc=$?
  [ "$rc" -eq 3 ] || echo "setup: the check of the project's installed harness release did not finish, so nothing was installed. Reinstall the plugin, then run /agent-team:materialize again." >&2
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
  # Read as TOML, so every spelling of the [harness] table and its key gives
  # the value the engines read. A value that is no plain word prints as
  # nothing, which keeps its bytes out of the echo below. A declared extension
  # is a file of the project, and the copy would replace one at a path the
  # plugin ships, so such an entry stops the install here as well.
  if ! declared="$(python3 -I -B - "$layout" "$src" <<'PY'
import os, sys, tomllib
def printable(text):
    return "".join(ch if ch.isprintable() else "?" for ch in text)
def shipped(entry):
    inside = isinstance(entry, str) and entry.strip("/.") and ".." not in entry.split("/")
    return inside and not os.path.isabs(entry) and os.path.lexists(os.path.join(engines, entry))
layout, engines = sys.argv[1:3]
again = "then run /agent-team:materialize again."
try:
    with open(layout, "rb") as held:
        harness = tomllib.load(held).get("harness")
except (OSError, ValueError, RecursionError) as exc:
    sys.exit(f"setup: {printable(layout)} could not be read as TOML ({printable(str(exc))}), so the channel it declares is not known and nothing was installed. Correct the file, {again}")
harness = harness if isinstance(harness, dict) else {}
channel, extensions = harness.get("channel"), harness.get("extensions")
collide = [entry for entry in extensions if shipped(entry)] if isinstance(extensions, list) else []
if channel == "marketplace" and collide:
    sys.exit(f"setup: the plugin ships a file at {len(collide)} path(s) that {printable(layout)} lists under [harness] extensions, so nothing was installed: {printable(', '.join(collide))}. Move the files of the project to another name and change the entry, or remove the entry to take the files of the plugin, {again}")
plain = isinstance(channel, str) and channel.isascii() and channel.isalpha()
print(channel if plain else "")
PY
)"; then
    exit 1
  fi
  if [ "${declared:-}" != "marketplace" ]; then
    echo "setup: $layout declares channel = \"${declared:-<unset>}\", and this plugin installs the marketplace channel, so nothing was installed. To keep that channel, run /materialize from a clone of the reference. To move to the plugin, follow the channel switch in the adoption guide, then run /agent-team:materialize again." >&2
    exit 1
  fi
fi

# A gate verb the manifest requires but the project's [gate].verbs lacks: the
# build-pass schema enumerates its verbs from that list, so the implementer
# cannot record the check and it drops out of the ledger unseen. The doctor
# fails on it; this warning reaches the consumer at install time, before the
# first slice runs without it. layout.toml is project-owned, so setup never
# edits it. The check is advisory: a file it cannot read, the plugin's
# manifest above all, reports why and the install goes on; the doctor owns
# the failure. A layout that is no TOML stopped the install above.
if [ -f "$layout" ] && [ -f "$src/scripts/agent-team/doctor-expectations.toml" ]; then
  if missing="$(python3 -I -B - "$layout" "$src/scripts/agent-team/doctor-expectations.toml" 2>&1 <<'PY'
import sys, warnings
warnings.simplefilter("ignore")
def printable(text):
    return "".join(ch if ch.isprintable() else "?" for ch in text)
try:
    import tomllib
    layout, manifest = (tomllib.load(open(p, "rb")) for p in sys.argv[1:3])
    gate = layout.get("gate")
    required = manifest.get("gate", {}).get("required_verbs", [])
    if isinstance(gate, dict) and isinstance(gate.get("verbs"), list):
        declared = {v for v in gate["verbs"] if isinstance(v, str)}
        print(" ".join(printable(str(v)) for v in required if v not in declared))
except Exception as exc:  # noqa: BLE001 — one line reaches the consumer, the doctor owns the verdict
    print(printable(str(exc)) or "no detail", file=sys.stderr)
    sys.exit(1)
PY
)"; then
    if [ -n "${missing:-}" ]; then
      echo "setup: the gate verbs $missing are required but absent from [gate].verbs in $layout, so the handoff log cannot record those checks; the install goes on. Add them to [gate].verbs in that file; the doctor fails until they are there." >&2
    fi
  else
    echo "setup: $layout could not be read (${missing:-no detail}), so its gate verbs were not checked; the install goes on. Run the plugin's doctor skill to see the problem in that file." >&2
  fi
fi

# Every file setup writes must land inside the project: the engine files, and
# the two project files it refreshes in place, .gitignore and AGENTS.md. A
# symlinked directory or file on one of those paths, such as a .claude that
# points elsewhere, would carry the write outside the tree the operator
# named, so the install stops before the first write.
if ! escaped="$( { (cd "$src" && find . -type f ! -name '.gitignore-block' -print0) \
    && printf '%s\0' .gitignore AGENTS.md; } \
  | python3 -I -B -c '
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
    echo "setup: the paths setup writes under $target could not be checked, because python3 or find failed, so nothing was installed. Run /agent-team:materialize again once the error above is resolved." >&2
    exit 1
  fi
  echo "setup: $escaped sits behind a broken symlink, or one that leads out of $target, so nothing was installed. Replace that symlink with a real directory or file, then run /agent-team:materialize again." >&2
  exit 1
fi

# Plan the rules-file migration before the first write. A project with two
# authored rules files, or a legacy file the migration cannot fold, stops here
# with nothing installed; the rename itself runs below, beside the chapter
# refresh.
migrate="$here/rules-file/migrate-rules-file.py"
if [ -f "$migrate" ]; then
  python3 -I -B "$migrate" "$target" --plan >/dev/null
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

# The preview names an edited copy before the install replaces it, so the
# edit can be copied aside, and names the files in scripts/agent-team/ and
# schemas/scratch/ the install leaves in place. The names come from the plugin's checksum list.
if [ -n "$preview" ]; then
  python3 -I -B "$here/hooks/engine_copies.py" "$here" "$target"
  # shellcheck disable=SC2086  # the flag is one word or nothing
  python3 -I -B "$here/prune-retired.py" "$here" "$target" --dry-run $former_layout |
    sed -n '/^prune: would remove /p'
  exit
fi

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
# reads scripts/ as the former layout. For the same reason the prune runs
# before the copy creates the engine directory: a copy that stops halfway
# leaves no former engine for a later run to pass over.
if [ -f "$here/prune-retired.py" ] && [ -f "$here/retired-paths.txt" ]; then
  # shellcheck disable=SC2086  # the flag is one word or nothing
  if ! python3 -I -B "$here/prune-retired.py" "$here" "$target" $former_layout; then
    echo "setup: the files earlier releases left behind were not removed, as the error above says; the install goes on. Remove them by running python3 -I -B '$here/prune-retired.py' '$here' '$target' $former_layout" >&2
  fi
fi

copied=0
# The list is written first and read from an open handle. A loop that reads
# from a process substitution leaves a child bash 3.2 never waits for, and the
# child's end interrupts a later write. The list is opened and its name
# removed before anything is written, so nothing is left behind however the
# run ends.
names="$(mktemp "${TMPDIR:-/tmp}/agent-team-setup.XXXXXX")"
exec 3< "$names" 4> "$names"
rm -f "$names"
(cd "$src" && find . -type f ! -name '.gitignore-block' -print0) >&4
exec 4>&-
while IFS= read -r -d '' f <&3; do
  f="${f#./}"
  mkdir -p "$target/$(dirname "$f")"
  # cp writes through a link into the file it names; the link goes instead,
  # and the copy lands in its place.
  if [ -L "$target/$f" ]; then
    rm -f "$target/$f"
  fi
  cp -p "$src/$f" "$target/$f"
  copied=$((copied + 1))
done
exec 3<&-

# Keep the engines untracked — the marketplace channel's doctor invariant. The
# bundled refresh ensures every harness runtime path present: a fresh
# install gains the whole block, and a plugin UPGRADE that added a runtime path
# reaches an already-installed project (the append-once freeze this replaces did
# not). A project's own ignores are never touched. This is
# the marketplace equivalent of materialize.py's Tier-1 refresh on the copy
# channel; it re-runs on every setup, like the managed-chapters refresh below.
gi="$target/.gitignore"
if [ -f "$here/refresh-gitignore.py" ] && [ -f "$src/.gitignore-block" ]; then
  gi_status="$(python3 -I -B "$here/refresh-gitignore.py" "$gi" "$src/.gitignore-block" marketplace)"
  echo "$gi_status"
fi

echo "harness engines installed: $copied file(s) into $target, listed in .gitignore so git does not track them"

# The suites an earlier release installed. A plugin carries none, so they go
# from every folder the plugin fills.
engines="$target/scripts/agent-team"
if [ -d "$engines" ] && [ ! -L "$engines" ]; then
  # The suite directory goes whole, its helpers and caches included: a link
  # as the link, a directory as its entries first and then itself.
  find "$engines" -maxdepth 1 -type l -name tests -exec rm -f {} +
  if [ -d "$engines/tests" ]; then
    find "$engines/tests" ! -type d -exec rm -f {} +
    find "$engines/tests" -depth -type d -exec rmdir {} +
  fi
  # Only in the folders the plugin fills: a folder that is not the plugin's
  # stays as it is, as the preview says.
  (cd "$src/scripts/agent-team" && find . -type d -print0) |
    while IFS= read -r -d '' dir; do
      [ ! -d "$engines/$dir" ] ||
        find "$engines/$dir" -maxdepth 1 -type f -name 'test_*.py' -exec rm -f {} +
    done
  # The interpreter must see only the bytes this install laid down: a stale
  # __pycache__ artifact can stay import-valid across the mtime-preserving
  # copy. A linked cache is removed as the link, before the directories.
  find "$engines" -type l -name __pycache__ -exec rm -f {} +
  find "$engines" -type d -name __pycache__ -prune -exec rm -rf {} +
fi

# Install-time verification: every copied engine file matches the checksum
# the plugin bundles, scripts/agent-team/ and schemas/scratch/ hold nothing the
# list does not name, every engine module imports, and every engine command
# answers --help on this machine's python3. A file the list does not name stops
# the check before any engine starts, and setup leaves it in place for the
# project to move. A failure means a partial copy or a host the engines do not
# start on: fail loud now, not in the middle of a slice. The behaviour of the engines is tested at the source, before a release.
if ! python3 -I -B "$here/verify-install.py" "$here" "$target"; then
  echo "setup: the engines copied into $target failed the check above, so the install stopped before the AGENTS.md refresh. Take the step the check names, then run /agent-team:materialize again." >&2
  exit 1
fi

# Fold a legacy CLAUDE.md into AGENTS.md, the marketplace equivalent of
# materialize.py's rename on the copy channel. The plan above already refused
# a project it cannot fold. The report is captured first, so a failure exits
# through set -e and never hides behind the pipe.
if [ -f "$migrate" ]; then
  migrated="$(python3 -I -B "$migrate" "$target")"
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
# Every release stamps the file it refreshes. A chapter an unstamped file
# holds under a managed heading is therefore the project's own text, and the
# refresh keeps it beside the harness chapter.
if [ -f "$target/AGENTS.md" ] && [ -f "$here/rules-file/refresh-chapters.py" ]; then
  ch="$(python3 -I -B "$here/rules-file/refresh-chapters.py" "$target/AGENTS.md" "$here")"
  echo "managed chapters: $ch"
fi

if [ ! -f "$target/AGENTS.md" ]; then
  echo "next: the project has no AGENTS.md yet. Scaffold the project-owned files with /agent-team:init, then run /agent-team:materialize again."
fi
echo "upgrades: a plugin update changes the plugin alone; the project's engines and AGENTS.md chapters change when this script runs. Run /agent-team:materialize after every plugin update."
