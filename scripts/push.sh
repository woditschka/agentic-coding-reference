#!/bin/sh
# Push the current branch and its release tags: evaluate, ask, then execute.
#
#   scripts/push.sh           # list what the remote lacks, ask, gate, push
#   scripts/push.sh --yes     # the same without the question, for unattended use
#
# Evaluate: one short connection reads what the remote holds. The list is the
# branch's commits the remote lacks, plus every release tag (v*) on the branch
# that the remote lacks. A remote branch holding commits this clone does not
# build on stops the run before the battery starts. The remote is the one a
# plain `git push` of the branch would use.
#
# The marketplace branch travels with a release. When the local branch
# `marketplace` or one of its tags (mp-v*) is ahead of the remote, both join
# the list and the push. harness/marketplace-branch.sh builds them.
#
# Ask: the list is shown and one answer starts the rest. Without a terminal
# the script pushes nothing unless --yes is given.
#
# Execute: the full battery runs first (harness/verify-harness.py --strict),
# with no connection open. A green run records the committed tree's hash in
# .battery-pass at the repo root; a tree already recorded is not run again.
# Branch and tags then land in one atomic push. The pre-push hook
# (.githooks/pre-push) reads the same record, so it passes this push at once
# and refuses a bare `git push` of a tree with no record.
#
# The record is a note this checkout leaves for itself, not proof: any process
# that can write the checkout can write it. The server-side workflow
# (.github/workflows/checks.yml) is the attestation that a push passed.
#
# The battery runs here whether or not the clone has core.hooksPath set. A
# tree with pending changes is refused: the record names a committed tree.
set -eu

usage() {
  echo "usage: scripts/push.sh [--yes]" >&2
  exit 2
}

confirmed=0
case "${1-}" in
  "") ;;
  --yes) confirmed=1 ;;
  *) usage ;;
esac
[ $# -le 1 ] || usage

cd "$(git rev-parse --show-toplevel)"

refuse_pending_changes() {
  if [ -n "$(git status --porcelain)" ]; then
    echo "push: $1" >&2
    git status --short >&2
    exit 1
  fi
}

refuse_pending_changes "the tree has pending changes; commit or stash them, then run again"

# --- evaluate ---------------------------------------------------------------

if ! branch="$(git symbolic-ref --quiet --short HEAD)"; then
  echo "push: HEAD is detached; check out the branch to push" >&2
  exit 1
fi
# The remote a plain `git push` of this branch would use.
remote="$(
  git config "branch.$branch.pushRemote" ||
    git config remote.pushDefault ||
    git config "branch.$branch.remote" ||
    echo origin
)"
# A name opening with a dash would reach git as an option.
case "$remote" in
  -*)
    echo "push: the remote name '$remote' opens with a dash; nothing was pushed" >&2
    exit 1
    ;;
esac
if ! git config "remote.$remote.url" >/dev/null; then
  echo "push: this clone has no remote named '$remote'; set the branch's remote, then run again" >&2
  exit 1
fi
head="$(git rev-parse HEAD)"

marketplace="marketplace"
remote_refs="$(git ls-remote "$remote" "refs/heads/$branch" 'refs/tags/v*' \
  "refs/heads/$marketplace" 'refs/tags/mp-v*')"

# Print the hash the remote holds for one ref, or nothing.
remote_hash() {
  printf '%s\n' "$remote_refs" | awk -v ref="$1" '$2 == ref { print $1 }'
}

# Run one git listing command over the commits to push. A branch new to the
# remote lists what none of the remote's known branches holds.
over_new_commits() {
  if [ -n "$remote_head" ]; then
    git --no-pager "$@" "$remote_head..$head"
  else
    git --no-pager "$@" "$head" --not "--remotes=$remote"
  fi
}

remote_head="$(remote_hash "refs/heads/$branch")"
if [ -z "$remote_head" ]; then
  push_branch=1
elif [ "$remote_head" = "$head" ]; then
  push_branch=0
elif git merge-base --is-ancestor "$remote_head" "$head" 2>/dev/null; then
  push_branch=1
else
  echo "push: $remote/$branch holds commits this clone does not build on;" >&2
  echo "      fetch and integrate them, then run again" >&2
  exit 1
fi

# A tag the remote already holds is never moved, so only the name is compared.
tags="$(
  git tag --list 'v*' --merged "$head" | while read -r tag; do
    [ -n "$(remote_hash "refs/tags/$tag")" ] || printf '%s ' "$tag"
  done
)"

# The marketplace branch grows by one commit per release and is never rewound.
marketplace_head="$(git rev-parse -q --verify "refs/heads/$marketplace^{commit}" || true)"
push_marketplace=0
marketplace_tags=""
if [ -n "$marketplace_head" ] && [ "$branch" != "$marketplace" ]; then
  remote_marketplace="$(remote_hash "refs/heads/$marketplace")"
  # A local branch behind the published one has nothing to push.
  if [ -n "$remote_marketplace" ] && [ "$remote_marketplace" != "$marketplace_head" ] &&
    ! git cat-file -e "$remote_marketplace^{commit}" 2>/dev/null; then
    echo "push: $remote/$marketplace holds commits this clone has not fetched;" >&2
    echo "      run: git fetch $remote $marketplace, then run again" >&2
    exit 1
  fi
  behind=0
  if [ -n "$remote_marketplace" ] &&
    git merge-base --is-ancestor "$marketplace_head" "$remote_marketplace" 2>/dev/null; then
    behind=1
  fi
  if [ "$remote_marketplace" != "$marketplace_head" ] && [ "$behind" -eq 0 ]; then
    if [ -n "$remote_marketplace" ] &&
      ! git merge-base --is-ancestor "$remote_marketplace" "$marketplace_head" 2>/dev/null; then
      echo "push: $remote/$marketplace holds commits the local branch does not build on;" >&2
      echo "      delete the local branch and its unpushed mp-v tags" >&2
      echo "      (git branch -D $marketplace; git tag -d mp-v<version>), build the" >&2
      echo "      release again with harness/marketplace-branch.sh, then run again" >&2
      exit 1
    fi
    push_marketplace=1
  fi
  marketplace_tags="$(
    git tag --list 'mp-v*' --merged "$marketplace_head" | while read -r tag; do
      [ -n "$(remote_hash "refs/tags/$tag")" ] || printf '%s ' "$tag"
    done
  )"
  # Held here as the hook holds them, so a clone without the hook pushes no
  # other content under these names.
  if [ "$push_marketplace" -eq 1 ]; then
    sh harness/marketplace-branch.sh verify "$marketplace_head" "refs/heads/$marketplace" </dev/null || {
      echo "push: $marketplace is not the plugins of a release; nothing was pushed" >&2
      exit 1
    }
  fi
  for tag in $marketplace_tags; do
    sh harness/marketplace-branch.sh verify "$(git rev-parse "refs/tags/$tag^{commit}")" "refs/tags/$tag" </dev/null || {
      echo "push: tag $tag is not the plugins of a release; nothing was pushed" >&2
      exit 1
    }
  done
fi

if [ "$push_branch" -eq 0 ] && [ -z "$tags" ] &&
  [ "$push_marketplace" -eq 0 ] && [ -z "$marketplace_tags" ]; then
  echo "push: $remote holds $branch and every release tag on it; nothing to push"
  exit 0
fi

echo "push to $remote:"
if [ "$push_branch" -eq 1 ]; then
  echo "  branch $branch, $(over_new_commits rev-list --count) commit(s):"
  # A subject is free text: control bytes are dropped, so none can redraw
  # the list the question below is about.
  over_new_commits log --format='    %h %s' | LC_ALL=C tr -d '\000-\010\013-\037\177'
fi
for tag in $tags; do
  echo "  tag $tag"
done
if [ "$push_marketplace" -eq 1 ]; then
  echo "  branch $marketplace, the plugins alone:"
  if [ -n "$remote_marketplace" ]; then
    git --no-pager log --format='    %h %s' "$remote_marketplace..$marketplace_head"
  else
    git --no-pager log --format='    %h %s' "$marketplace_head"
  fi | LC_ALL=C tr -d '\000-\010\013-\037\177'
fi
for tag in $marketplace_tags; do
  echo "  tag $tag"
done

# --- ask --------------------------------------------------------------------

if [ "$confirmed" -eq 0 ]; then
  if [ ! -t 0 ]; then
    echo "push: no terminal to ask on, so nothing was pushed; --yes pushes the list unattended" >&2
    exit 1
  fi
  printf 'Run the battery, then push these? [y/N] '
  read -r answer
  case "$answer" in
    y | Y | yes) ;;
    *)
      echo "push: nothing was pushed"
      exit 1
      ;;
  esac
fi

# --- execute ----------------------------------------------------------------

record=".battery-pass"
# The record is written below. A commit that tracks the name, or a link under
# it, would turn that write into one on a file of the committer's choosing.
if [ -L "$record" ] || git ls-files --error-unmatch -- "$record" >/dev/null 2>&1; then
  echo "push: $record is tracked or a link; remove it, then run again" >&2
  exit 1
fi
tree="$(git rev-parse 'HEAD^{tree}')"
if [ -f "$record" ] && [ "$(cat "$record")" = "$tree" ]; then
  echo "push: the battery already passed on this tree"
else
  harness/verify-harness.py --strict </dev/null
  refuse_pending_changes "the battery left changes in the tree; nothing was pushed"
  # A commit made while the battery ran means it read a mix of two trees.
  if [ "$(git rev-parse HEAD)" != "$head" ]; then
    echo "push: HEAD moved while the battery ran; nothing was pushed, run again" >&2
    exit 1
  fi
  printf '%s\n' "$tree" > "$record"
fi

# The evaluated commit is pushed by hash, so the push is the list shown above.
set --
[ "$push_branch" -eq 0 ] || set -- "$head:refs/heads/$branch"
[ "$push_marketplace" -eq 0 ] || set -- "$@" "$marketplace_head:refs/heads/$marketplace"
for tag in $tags $marketplace_tags; do
  set -- "$@" "refs/tags/$tag"
done
exec git push --atomic "$remote" "$@"
