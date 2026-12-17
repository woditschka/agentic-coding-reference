#!/usr/bin/env bash
# Cut one lockstep harness version: stamp VERSION (+ its release date), run
# propagate-harness.sh (propagate + full battery), then create the release commit and
# the annotated v<VERSION> tag, and build the release's commit on the two local
# generated branches: marketplace with the tag mp-v<VERSION>, agent-team with
# the tag cp-v<VERSION>. Stops there — it never
# pushes; it prints the push command instead. The /release-version skill is the interactive
# front-end: it evaluates the semver bump and confirms with the user, then
# calls this with the agreed version.
#
#   harness/release-version.sh <new-version>     e.g. 0.1.14
#
# Guards: dotted-numeric format, strictly greater than harness/VERSION
# (forward-only), clean working tree (the release commit must hold only this
# run's bump and propagation), plugins unchanged since the recorded scan,
# notes waiting under the changelog's Unreleased heading. The first release of a minor line also moves
# harness/UPGRADE-FLOOR and trims the retired-paths manifest to it.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/.." && pwd)"
cd "$root"

# shellcheck source=harness/registry.sh
. "$here/registry.sh"

new="${1:?usage: release-version.sh <new-version>  (e.g. 0.1.14)}"

if ! grep -qE '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$' <<<"$new"; then
  echo "FAIL: '$new' is not a MAJOR.MINOR.PATCH semver (e.g. 0.1.14)" >&2; exit 1
fi

cur="$(read_stamp "$here/VERSION" release-version)"
if [ "$new" = "$cur" ] || [ "$(printf '%s\n%s\n' "$cur" "$new" | sort -V | tail -1)" != "$new" ]; then
  echo "FAIL: $new is not strictly greater than the current $cur (releases are forward-only)" >&2
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  echo "FAIL: working tree not clean — commit or stash first; the release commit holds only this run's bump and propagation" >&2
  exit 1
fi

# A plugin that changed after its recorded scan stops the cut: the figures and
# reasons each plugin ships are those of that scan. The check builds
# the plugins and hashes their files, the ones this script writes left out,
# and needs no scanner.
python3 "$here/package-marketplace.py" >&2
if ! python3 "$here/scan-record.py" --scanned >&2; then
  echo "FAIL: the plugins are not the ones the recorded scan read — run /scan-plugins, commit the record, then cut" >&2
  exit 1
fi

# The changelog section of this release is written before the cut, under
# its Unreleased heading: what the release means for a project, and what an
# upgrade asks of it. A cut without notes stops here, with the tree clean.
python3 "$here/changelog.py" pending || {
  echo "FAIL: CHANGELOG.md holds no notes for $new" >&2
  exit 1
}

note "release-version: $cur -> $new"

# The first release of a minor line moves the upgrade floor: a release
# upgrades an install of its own line or the line before, so the floor becomes
# the first release of the line this cut leaves. Resolved here, before any
# write, so a missing tag exits with the tree still clean.
floor_tag=""
if [ "${new%.*}" != "${cur%.*}" ]; then
  floor_tag="$(git tag --list "v${cur%.*}.*" | sort -V | head -n 1)"
  floor_date="$(git show "$floor_tag:harness/VERSION-DATE" 2>/dev/null | tr -d '[:space:]' || true)"
  if [ -z "$floor_tag" ] || [ -z "$floor_date" ]; then
    echo "FAIL: no dated v${cur%.*}.* tag found — the upgrade floor for $new cannot be set" >&2
    exit 1
  fi
fi

# Record this cycle's runtime retirements in the manifest before propagation
# packages it into the plugins — mechanical set arithmetic (the runtime the
# last tag produced minus what the tree produces now), no human memory.
# Idempotent: a cycle with no retirements appends nothing. Runs BEFORE the
# stamps so a failure here (malformed manifest, missing tag) exits with the
# tree still clean; the battery's retired-paths step re-verifies the
# coverage during propagate below.
python3 "$here/retired_paths.py" update "v$cur" "$new"

# With the floor moved, the manifest sections retired after a release older
# than it serve no supported install and leave.
if [ -n "$floor_tag" ]; then
  printf '%s %s\n' "$floor_date" "$floor_tag" > "$here/UPGRADE-FLOOR"
  python3 "$here/retired_paths.py" trim "$floor_tag"
  note "upgrade floor: $floor_tag ($floor_date)"
fi

# VERSION-DATE is the deterministic release date materialize stamps into every
# consumer's AGENTS.md; a wall-clock-at-materialize value would break the
# faithfulness battery.
printf '%s\n' "$new" > "$here/VERSION"
date -u +%Y-%m-%d > "$here/VERSION-DATE"

# The unreleased notes become this release's changelog section, headed by the
# version and the date a project will record; the battery holds the newest
# section to the stamps.
python3 "$here/changelog.py" release "$new" "$(cat "$here/VERSION-DATE")"

# The adoption guide's team-pinning example names the latest release, so a new
# adopter copy-pasting it never pins one version back. sed -i portability:
# BSD sed needs the empty suffix argument; GNU sed accepts it too.
guide="$here/../docs/adoption-guide.md"
sed -i '' -E "s/\"ref\": \"mp-v[0-9]+\.[0-9]+\.[0-9]+\"/\"ref\": \"mp-v$new\"/" "$guide" 2>/dev/null \
  || sed -i -E "s/\"ref\": \"mp-v[0-9]+\.[0-9]+\.[0-9]+\"/\"ref\": \"mp-v$new\"/" "$guide"

# The tree was clean at the guard above, so a battery failure reverts the stamp
# and its propagation wholesale — fix at source, then re-run the same version.
# checkout restores tracked files; clean removes files the propagation newly
# created (untracked, so provably this run's) in the materialization targets.
if ! "$here/propagate-harness.sh"; then
  echo "FAIL: propagate-harness failed — reverting the version stamp and its propagation (tree restored to clean)" >&2
  git checkout -- .
  git clean -qfd -- samples/
  exit 1
fi

git add -A
git commit -m "chore(release): v$new"
git tag -a "v$new" -m "harness v$new"

# The marketplace branch gets the release's plugins and the agent-team branch
# its installer, each as one commit and a slim tag built from the tag above. A
# failure here leaves the release commit and its tag in place: the build is
# repeatable by hand.
unbuilt=0
for branch in marketplace agent-team; do
  if ! "$here/release-branch.sh" build "$branch" "$new"; then
    echo "FAIL: the release is cut, the $branch branch is not built — fix, then run: harness/release-branch.sh build $branch $new" >&2
    unbuilt=1
  fi
done
[ "$unbuilt" -eq 0 ] || exit 1

echo
echo "Created: commit chore(release): v$new  +  tag v$new  +  branch marketplace, tag mp-v$new  +  branch agent-team, tag cp-v$new  (local, unpushed)"
echo "Next (run manually): scripts/push.sh"
