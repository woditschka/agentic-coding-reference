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
# Two generated branches travel with a release: `marketplace` with its tags
# mp-v*, and `agent-team` with its tags cp-v*. A local one that is ahead of
# the remote joins the list and the push, and so does a tag the remote lacks.
# harness/release-branch.sh builds them.
#
# Ask: the list is shown and one answer starts the rest. Without a terminal
# the script pushes nothing unless --yes is given.
#
# Execute: the full battery runs first (harness/verify-harness.py --strict),
# with no connection open. A green run records the committed tree's hash in
# .scratch/battery-pass; a tree already recorded is not run again.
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

# The option names every untracked file, whatever status.showUntrackedFiles
# says: the battery reads a file the committed tree lacks.
refuse_pending_changes() {
  if [ -n "$(git status --porcelain --untracked-files=all)" ]; then
    echo "push: $1" >&2
    git status --short --untracked-files=all >&2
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

remote_refs="$(git ls-remote "$remote" "refs/heads/$branch" 'refs/tags/v*' \
  refs/heads/marketplace 'refs/tags/mp-v*' \
  refs/heads/agent-team 'refs/tags/cp-v*')"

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

# Each tag is pushed as the object it names here, when the list is built.
tag_refspecs=""
for tag in $tags; do
  tag_refspecs="$tag_refspecs$(git rev-parse "refs/tags/$tag"):refs/tags/$tag "
done

# A generated branch grows by one commit per release and is never rewound.
# Append what the remote lacks of branch $1, with tags $2*, to three lists:
# the refspecs to push, the tags to push, and the lines that show both. $3 is
# the file that marks a release as one that carries the branch.
generated_refspecs=""
generated_tags=""
generated_list=""
evaluate_generated() {
  generated="$1"
  prefix="$2"
  marker="$3"
  generated_head="$(git rev-parse -q --verify "refs/heads/$generated^{commit}" || true)"
  if [ "$branch" = "$generated" ]; then
    return 0
  fi
  if [ -z "$generated_head" ]; then
    # A release goes out with its branches or not at all.
    for tag in $tags; do
      if git cat-file -e "$tag:$marker" 2>/dev/null; then
        echo "push: $tag has no local branch $generated; nothing was pushed" >&2
        echo "      run: harness/release-branch.sh build $generated ${tag#v}, then run again" >&2
        exit 1
      fi
    done
    return 0
  fi
  remote_generated="$(remote_hash "refs/heads/$generated")"
  # A local branch behind the published one has nothing to push.
  if [ -n "$remote_generated" ] && [ "$remote_generated" != "$generated_head" ] &&
    ! git cat-file -e "$remote_generated^{commit}" 2>/dev/null; then
    echo "push: $remote/$generated holds commits this clone has not fetched;" >&2
    echo "      run: git fetch $remote $generated, then run again" >&2
    exit 1
  fi
  behind=0
  if [ -n "$remote_generated" ] &&
    git merge-base --is-ancestor "$generated_head" "$remote_generated" 2>/dev/null; then
    behind=1
  fi
  if [ "$remote_generated" != "$generated_head" ] && [ "$behind" -eq 0 ]; then
    if [ -n "$remote_generated" ] &&
      ! git merge-base --is-ancestor "$remote_generated" "$generated_head" 2>/dev/null; then
      echo "push: $remote/$generated holds commits the local branch does not build on;" >&2
      echo "      delete the local branch and its unpushed $prefix tags" >&2
      echo "      (git branch -D $generated; git tag -d $prefix<version>), build the" >&2
      echo "      release again with harness/release-branch.sh, then run again" >&2
      exit 1
    fi
    # Held here as the hook holds them, so a clone without the hook pushes no
    # other content under these names.
    sh harness/release-branch.sh verify "$generated_head" "refs/heads/$generated" </dev/null || {
      echo "push: $generated is not the content of a release; nothing was pushed" >&2
      exit 1
    }
    generated_refspecs="$generated_refspecs$generated_head:refs/heads/$generated "
    # A subject is free text: control bytes are dropped here as below.
    generated_list="$generated_list  branch $generated, generated from the release:
$(
      if [ -n "$remote_generated" ]; then
        git --no-pager log --format='    %h %s' "$remote_generated..$generated_head"
      else
        git --no-pager log --format='    %h %s' "$generated_head"
      fi | LC_ALL=C tr -d '\000-\010\013-\037\177'
    )
"
  fi
  new_tags="$(
    git tag --list "$prefix*" --merged "$generated_head" | while read -r tag; do
      [ -n "$(remote_hash "refs/tags/$tag")" ] || printf '%s ' "$tag"
    done
  )"
  for tag in $new_tags; do
    sh harness/release-branch.sh verify "$(git rev-parse "refs/tags/$tag^{commit}")" "refs/tags/$tag" </dev/null || {
      echo "push: tag $tag is not the content of a release; nothing was pushed" >&2
      exit 1
    }
    generated_tags="$generated_tags$tag "
    tag_refspecs="$tag_refspecs$(git rev-parse "refs/tags/$tag"):refs/tags/$tag "
    generated_list="$generated_list  tag $tag
"
  done
}
evaluate_generated marketplace mp-v harness/marketplace/branch-readme.md
evaluate_generated agent-team cp-v harness/agent-team-branch/branch-readme.md

if [ "$push_branch" -eq 0 ] && [ -z "$tags" ] &&
  [ -z "$generated_refspecs" ] && [ -z "$generated_tags" ]; then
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
printf '%s' "$generated_list"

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

record=".scratch/battery-pass"
# The record is written below. A commit that tracks the name, or a link under
# it, would turn that write into one on a file of the committer's choosing.
if [ -L .scratch ] || [ -L "$record" ] || git ls-files --error-unmatch -- "$record" >/dev/null 2>&1; then
  echo "push: $record is tracked or a link; remove it, then run again" >&2
  exit 1
fi
tree="$(git rev-parse "$head^{tree}")"
if [ -f "$record" ] && [ "$(cat "$record")" = "$tree" ]; then
  echo "push: the battery already passed on this tree"
else
  harness/verify-harness.py --strict </dev/null
  refuse_pending_changes "the battery left changes in the tree; nothing was pushed"
fi
# The pass covers the listed commit only while it is the checked-out one: a
# battery that ran across a move of HEAD read a mix of two trees.
if [ "$(git rev-parse HEAD)" != "$head" ]; then
  echo "push: HEAD moved after the list was built; nothing was pushed, run again" >&2
  exit 1
fi
mkdir -p .scratch
printf '%s\n' "$tree" > "$record"

# Every branch and tag is pushed by the hash read when the list was built, so
# the push is the list shown above. push.followTags would add annotated tags
# the list never showed.
set --
[ "$push_branch" -eq 0 ] || set -- "$head:refs/heads/$branch"
for refspec in $generated_refspecs $tag_refspecs; do
  set -- "$@" "$refspec"
done
exec git push --atomic --no-follow-tags "$remote" "$@"
