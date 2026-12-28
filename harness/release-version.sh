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
# (forward-only), none of its three tags yet, clean working tree (the release commit must hold only this
# run's bump and propagation), plugins and branch trees unchanged since the recorded scan,
# notes waiting under the changelog's Unreleased heading. It never moves
# harness/UPGRADE-FLOOR: the oldest release an upgrade starts from is the owner's
# decision, made in a commit of its own.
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

# A tag of this version that a dropped cut left behind would stop this cut
# after its commit, where nothing reverts. The branch build continues the
# published branch where the local one is gone.
left=""
for tag in "v$new" "mp-v$new" "cp-v$new"; do
  if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then
    left="$left $tag"
  fi
done
if [ -n "$left" ]; then
  echo "FAIL: a dropped cut of $new left a tag behind ($left ), so nothing was cut — delete each tag, and each local branch marketplace or agent-team that holds a commit of $new, then cut: git tag -d$left; git branch -D marketplace agent-team" >&2
  exit 1
fi

# Untracked files are listed whatever status.showUntrackedFiles says: the
# release commit adds every one of them, and the revert below reads every
# untracked file as new since this guard.
if [ -n "$(git status --porcelain --untracked-files=all)" ]; then
  echo "FAIL: working tree not clean — commit or stash first; the release commit holds only this run's bump and propagation" >&2
  exit 1
fi

# A plugin or a generated branch that changed after its recorded scan stops
# the cut: the figures and reasons each one ships are those of that scan. The
# check builds the plugins and writes the tree each branch would get from
# this commit, hashes their files, and needs no scanner. A plugin's hash
# leaves out the files this script writes.
branches="$here/../.scratch/branches"
# Write the tree each branch would get from a commit or a tree, then compare
# the built plugins and both trees with the recorded digests.
as_scanned() {
  rm -rf "$branches"
  for branch in marketplace agent-team; do
    sh "$here/release-branch.sh" export "$branch" "$branches/$branch" "$1" >&2 || return 1
  done
  python3 "$here/scan-record.py" --scanned >&2
}
python3 "$here/package-marketplace.py" >&2
if ! as_scanned HEAD; then
  echo "FAIL: a branch tree was not built, or the plugins and branches are not the ones the recorded scan read; the lines above say which — fix what they name or run /scan-plugins, commit the record, then cut" >&2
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

# The guard above found no change and no untracked file that git does not
# ignore. A step that fails between here and the release commit therefore
# reverts the tree to the last commit. The checkout restores every tracked
# file, so an edit another session made to one during the cut is discarded:
# no other session writes in this tree during a cut. A file that is new and
# not ignored is removed only under samples/, which the propagation alone
# writes. Every other new file may be another session's draft, and is moved
# under .scratch/release-revert/ with its path kept. An ignored file is left
# as it is, this run's builds under .scratch included.
# Fix at source, then re-run the same version.
step="the first stamp"
revert() {
  status=$?
  trap - EXIT HUP INT TERM
  if [ "$status" -ne 0 ]; then
    aside=".scratch/release-revert/$(date -u +%Y%m%dT%H%M%SZ)"
    echo "FAIL: the cut stopped at $step — reverting: tracked files restored to the last commit, edits another session made during the cut included; new files under samples/ removed; every other new file moved under $aside/" >&2
    # A failed commit leaves the stamps staged; the reset returns them to
    # the working tree, where the checkout restores them.
    git reset -q
    git checkout -- .
    git ls-files --others --exclude-standard -z | while IFS= read -r -d '' path; do
      case "$path" in
        samples/*) rm -f -- "$path" ;;
        *)
          mkdir -p "$aside/$(dirname "$path")"
          mv -- "$path" "$aside/$path"
          echo "  moved: $path -> $aside/$path" >&2
          ;;
      esac
      # The folders this emptied go too; rmdir stops at one that holds a file.
      rmdir -p "$(dirname "$path")" 2>/dev/null || true
    done
  fi
  exit "$status"
}
trap revert EXIT
# A signal ends the cut through the same revert. The shell runs the trap once
# the step it waits for has ended, so the revert never races that step.
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

# Record this cycle's runtime retirements in the manifest before propagation
# packages it into the plugins — mechanical set arithmetic (the runtime the
# last tag produced minus what the tree produces now), no human memory.
# Idempotent: a cycle with no retirements appends nothing. The battery's
# retired-paths step re-verifies the coverage during propagate below.
step="the retired-paths manifest"
python3 "$here/retired_paths.py" update "v$cur" "$new"

# VERSION-DATE is the deterministic release date materialize stamps into every
# consumer's AGENTS.md; a wall-clock-at-materialize value would break the
# faithfulness battery.
step="the version stamps"
printf '%s\n' "$new" > "$here/VERSION"
date -u +%Y-%m-%d > "$here/VERSION-DATE"

# The unreleased notes become this release's changelog section, headed by the
# version and the date a project will record; the battery holds the newest
# section to the stamps.
step="the changelog section"
python3 "$here/changelog.py" release "$new" "$(cat "$here/VERSION-DATE")"

# The adoption guide's team-pinning example names the latest release, so a new
# adopter copy-pasting it never pins one version back. sed -i portability:
# BSD sed needs the empty suffix argument; GNU sed accepts it too.
step="the adoption guide's pin"
guide="$here/../docs/adoption-guide.md"
sed -i '' -E "s/\"ref\": \"mp-v[0-9]+\.[0-9]+\.[0-9]+\"/\"ref\": \"mp-v$new\"/" "$guide" 2>/dev/null \
  || sed -i -E "s/\"ref\": \"mp-v[0-9]+\.[0-9]+\.[0-9]+\"/\"ref\": \"mp-v$new\"/" "$guide"

step="propagate-harness"
"$here/propagate-harness.sh"

step="the release commit"
git add -A
# The propagation rendered every derived file again. The staged tree is what
# the release ships: it is held to the recorded scan once more, the stamps
# aside, so a file rendered here that the scan never read stops the cut.
step="the scan check of the stamped tree"
if ! as_scanned "$(git write-tree)"; then
  echo "FAIL: the cut changed a file the recorded scan read — the tree was not propagated before the scan; run harness/propagate-harness.sh, commit, /scan-plugins, then cut" >&2
  exit 1
fi
step="the release commit"
git commit -m "chore(release): v$new"
# The release is committed: nothing after it is this run's to revert.
trap - EXIT HUP INT TERM
git tag -a "v$new" -m "harness v$new" || {
  echo "FAIL: the release is committed, the tag v$new is not set and no branch is built — fix, then run: git tag -a v$new -m 'harness v$new' && harness/release-branch.sh build marketplace $new && harness/release-branch.sh build agent-team $new" >&2
  exit 1
}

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
