#!/bin/sh
# Build and check the marketplace branch: the plugins of one release, alone.
#
#   harness/marketplace-branch.sh build <version>         # commit and slim tag
#   harness/marketplace-branch.sh check                   # the battery's step
#   harness/marketplace-branch.sh verify <commit> <ref>   # the pre-push hook's rule
#
# The branch `marketplace` holds what a plugin user installs and nothing else
# of the reference: the release's .claude-plugin/ and plugins/, the LICENSE,
# a README.md rendered from harness/marketplace/branch-readme.md, and a
# .gitignore copied from harness/marketplace/branch-gitignore. A release
# whose tag lacks that file carries no .gitignore. Each release adds one
# commit and one tag, mp-v<version>.
#
# Every tree is read from the release tag v<version> through git plumbing,
# never from the working tree. The same tag therefore gives the same tree in
# build, in check and in verify, which is what lets the two checks hold the
# branch to a release. A release cut before the README template existed
# cannot carry the branch.
#
# build runs from harness/release-version.sh after the tag exists, and by
# hand for a release that has none yet. It pushes nothing: scripts/push.sh
# pushes the branch and its tag with the release.
set -eu

BRANCH="marketplace"
README_TEMPLATE="harness/marketplace/branch-readme.md"
IGNORE_SOURCE="harness/marketplace/branch-gitignore"

cd "$(git rev-parse --show-toplevel)"

die() {
  echo "marketplace-branch: $1" >&2
  exit 1
}

usage() {
  echo "usage: harness/marketplace-branch.sh build <version> | check | verify <commit> <ref>" >&2
  exit 2
}

# A version reaches git commands and a sed expression: digits and dots only.
is_version() {
  printf '%s\n' "$1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'
}

# Print the hash of the branch tree for one release.
tree_of() {
  tag="v$1"
  git rev-parse -q --verify "refs/tags/$tag^{commit}" >/dev/null ||
    die "no release tag $tag"
  git cat-file -e "$tag:$README_TEMPLATE" 2>/dev/null ||
    die "$tag predates the marketplace branch"
  # A template under TMPDIR: a bare mktemp leaves it on macOS, and a sandbox
  # that grants TMPDIR alone refuses the file.
  index="$(mktemp "${TMPDIR:-/tmp}/marketplace-index.XXXXXX")"
  # git reads an index file or creates one; an empty file is neither.
  rm -f "$index"
  tree="$(
    GIT_INDEX_FILE="$index"
    export GIT_INDEX_FILE
    git read-tree --empty
    git read-tree --prefix=.claude-plugin/ "$tag:.claude-plugin"
    git read-tree --prefix=plugins/ "$tag:plugins"
    license="$(git rev-parse --verify "$tag:LICENSE")"
    readme="$(
      git show "$tag:$README_TEMPLATE" |
        sed "s/{{VERSION}}/$1/g" |
        git hash-object -w --stdin
    )"
    git update-index --add \
      --cacheinfo "100644,$license,LICENSE" \
      --cacheinfo "100644,$readme,README.md"
    # The commits of releases cut before the file keep their trees unchanged.
    if ignores="$(git rev-parse -q --verify "$tag:$IGNORE_SOURCE")"; then
      git update-index --add --cacheinfo "100644,$ignores,.gitignore"
    fi
    git write-tree
  )" || {
    rm -f "$index"
    die "cannot build the tree of $tag"
  }
  rm -f "$index"
  printf '%s\n' "$tree"
}

# Print the release a branch commit states in its subject, or nothing.
release_of() {
  git log -1 --format=%s "$1" | sed -n 's/^marketplace v\([0-9][0-9.]*\)$/\1/p'
}

branch_tip() {
  git rev-parse -q --verify "refs/heads/$BRANCH^{commit}" || true
}

# The remote a plain `git push` of the checked-out branch would use, the one
# scripts/push.sh pushes to.
push_remote() {
  current="$(git symbolic-ref --quiet --short HEAD || true)"
  { [ -n "$current" ] && git config "branch.$current.pushRemote"; } ||
    git config remote.pushDefault ||
    { [ -n "$current" ] && git config "branch.$current.remote"; } ||
    echo origin
}

# True when the first version is older than the second. Both are versions.
older() {
  [ "$1" != "$2" ] &&
    [ "$(printf '%s\n%s\n' "$1" "$2" | sort -t. -k1,1n -k2,2n -k3,3n | head -n 1)" = "$1" ]
}

build() {
  version="$1"
  is_version "$version" || die "'$version' is no MAJOR.MINOR.PATCH version"
  tree="$(tree_of "$version")"
  parent="$(branch_tip)"
  remote="$(push_remote)"
  published="$(git rev-parse -q --verify "refs/remotes/$remote/$BRANCH^{commit}" || true)"
  if [ -n "$parent" ] && [ -n "$published" ] &&
    ! git merge-base --is-ancestor "$published" "$parent"; then
    # A local branch behind the published one continues from the published one.
    # One built without it cannot be pushed, and a second build would only
    # find its own commit again.
    git merge-base --is-ancestor "$parent" "$published" ||
      die "$BRANCH does not build on $remote/$BRANCH; delete the local branch and its unpushed mp-v tags (git branch -D $BRANCH; git tag -d mp-v<version>), then build again"
    parent="$published"
  fi
  # A clone that never built the branch continues the published one.
  [ -n "$parent" ] || parent="$published"
  if [ -n "$parent" ]; then
    held="$(release_of "$parent")"
    is_version "$held" || die "commit $parent, the tip to build on, is no marketplace commit"
    # The branch grows by one release at a time and never goes back.
    if [ "$held" != "$version" ] && ! older "$held" "$version"; then
      die "$BRANCH is at v$held; v$version is older and is not built on top"
    fi
  fi
  if [ -n "$parent" ] && [ "$held" = "$version" ]; then
    [ "$(git rev-parse "$parent^{tree}")" = "$tree" ] ||
      die "$BRANCH already holds a commit for v$version with other content"
    commit="$parent"
  else
    # The release's own date: one maintainer's rebuild gives the same commit.
    when="$(git log -1 --format=%cI "v$version")"
    if [ -n "$parent" ]; then
      commit="$(GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" \
        git commit-tree "$tree" -p "$parent" -m "marketplace v$version")"
    else
      commit="$(GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" \
        git commit-tree "$tree" -m "marketplace v$version")"
    fi
  fi
  # The tag is checked and made before the branch moves: a refusal changes
  # nothing, and a build that stops in between is completed by a second run.
  tagged="$(git rev-parse -q --verify "refs/tags/mp-v$version^{commit}" || true)"
  if [ -n "$tagged" ] && [ "$tagged" != "$commit" ]; then
    die "tag mp-v$version exists on another commit"
  fi
  [ -n "$tagged" ] || git tag -a "mp-v$version" -m "marketplace v$version" "$commit"
  git update-ref "refs/heads/$BRANCH" "$commit"
  echo "marketplace: branch $BRANCH and tag mp-v$version hold the plugins of v$version"
}

# Hold one commit to the release its ref names. The release tag must lie in
# the checked-out history, the one the recorded battery pass covers.
verify() {
  commit="$1"
  ref="$2"
  case "$ref" in
    refs/tags/mp-v*) version="${ref#refs/tags/mp-v}" ;;
    "refs/heads/$BRANCH") version="$(release_of "$commit")" ;;
    *) die "$ref is no marketplace ref" ;;
  esac
  is_version "$version" || die "$ref names no release"
  git rev-parse -q --verify "refs/tags/v$version^{commit}" >/dev/null ||
    die "no release tag v$version"
  git merge-base --is-ancestor "v$version" HEAD 2>/dev/null ||
    die "v$version is not part of the checked-out history"
  [ "$(git rev-parse "$commit^{tree}")" = "$(tree_of "$version")" ] ||
    die "$ref does not hold the plugins of v$version"
  [ "$(release_of "$commit")" = "$version" ] ||
    die "the commit $ref names is no marketplace commit of v$version"
  # Every commit beneath is held the same way: a push publishes them all, and
  # one with other content would publish it beside the plugins.
  for beneath in $(git rev-list "$commit^@"); do
    earlier="$(release_of "$beneath")"
    is_version "$earlier" ||
      die "$ref carries a commit that is no marketplace commit"
    git rev-parse -q --verify "refs/tags/v$earlier^{commit}" >/dev/null ||
      die "$ref carries a commit for v$earlier, which is no release"
    [ "$(git rev-parse "$beneath^{tree}")" = "$(tree_of "$earlier")" ] ||
      die "$ref carries a commit that does not hold the plugins of v$earlier"
  done
}

check() {
  tip="$(branch_tip)"
  if [ -z "$tip" ]; then
    echo "marketplace: no local $BRANCH branch in this clone; nothing to compare"
    return 0
  fi
  verify "$tip" "refs/heads/$BRANCH"
  version="$(release_of "$tip")"
  latest="$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null || true)"
  if [ -n "$latest" ] && [ "$latest" != "v$version" ] &&
    git cat-file -e "$latest:$README_TEMPLATE" 2>/dev/null; then
    die "$BRANCH is at v$version and the latest release is $latest; run: harness/marketplace-branch.sh build ${latest#v}"
  fi
  tagged="$(git rev-parse -q --verify "refs/tags/mp-v$version^{commit}" || true)"
  [ "$tagged" = "$tip" ] || die "tag mp-v$version is not the tip of $BRANCH"
  echo "marketplace: $BRANCH holds the plugins of v$version"
}

case "${1-}" in
  build)
    [ $# -eq 2 ] || usage
    build "$2"
    ;;
  check)
    [ $# -eq 1 ] || usage
    check
    ;;
  verify)
    [ $# -eq 3 ] || usage
    verify "$2" "$3"
    ;;
  *) usage ;;
esac
