#!/bin/sh
# Build and check the two generated branches: one commit per release each.
#
#   harness/release-branch.sh build <branch> <version>  # commit and slim tag
#   harness/release-branch.sh check <branch>            # the battery's step
#   harness/release-branch.sh verify <commit> <ref>     # the pre-push hook's rule
#   harness/release-branch.sh export <branch> <folder> [<tree-ish>]  # the tree a commit would ship
#
# Each branch holds what one kind of user installs and nothing else of the
# reference:
#
#   marketplace  mp-v<version>  the release's .claude-plugin/ and plugins/, the
#                               LICENSE, a .gitignore, and the scanner
#                               baseline of the whole branch where the
#                               release's packager writes one. A release up to
#                               v0.6.6 holds the plugins in its tag; a later
#                               one builds them with its own packager. A
#                               release whose tag lacks
#                               harness/marketplace/branch-gitignore carries
#                               no .gitignore.
#   agent-team   cp-v<version>  the installer and the sources it reads, as
#                               harness/agent-team-branch/branch-paths.txt
#                               lists them, and the scanner baseline of the
#                               whole branch where the release holds
#                               harness/render-branch-baseline.py, printed by
#                               it for those files and the README.md.
#
# Both carry a README.md rendered from the branch's template. Each release
# adds one commit and one tag to each branch.
#
# Every tree comes from the release tag v<version>, never from the working
# tree: read through git plumbing, or built from the tag's own source. The same tag therefore gives the same tree in
# build, in check and in verify, which is what lets the two checks hold a
# branch to a release. A release cut before a branch's README template existed
# cannot carry that branch.
#
# build runs from harness/release-version.sh after the tag exists, and by
# hand for a release that has none yet. It pushes nothing: scripts/push.sh
# pushes the branches and their tags with the release.
#
# export writes the tree a release cut at HEAD would give the branch into a
# folder that does not exist yet, built the same way from the commit HEAD
# names, or from the tree-ish given. A scan before the cut reads that folder.
# It moves no ref. A relative folder is read from the caller's directory.
set -eu
CALLED_FROM="$PWD"

IGNORE_SOURCE="harness/marketplace/branch-gitignore"
PATHS_SOURCE="harness/agent-team-branch/branch-paths.txt"
BASELINE_RENDERER="harness/render-branch-baseline.py"
ROOT_BASELINE=".skillspector-baseline.yaml"

cd "$(git rev-parse --show-toplevel)"

die() {
  echo "release-branch: $1" >&2
  exit 1
}

usage() {
  echo "usage: harness/release-branch.sh build <branch> <version> | check <branch> | verify <commit> <ref> | export <branch> <folder> [<tree-ish>]" >&2
  exit 2
}

# Set what differs between the two branches.
select_branch() {
  BRANCH="$1"
  case "$BRANCH" in
    marketplace)
      TAG_PREFIX="mp-v"
      README_TEMPLATE="harness/marketplace/branch-readme.md"
      HOLDS="the plugins"
      ;;
    agent-team)
      TAG_PREFIX="cp-v"
      README_TEMPLATE="harness/agent-team-branch/branch-readme.md"
      HOLDS="the installer"
      ;;
    *) die "'$BRANCH' is no generated branch; name marketplace or agent-team" ;;
  esac
}

# A version reaches git commands and a sed expression: digits and dots only.
is_version() {
  printf '%s\n' "$1" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$'
}

# Build the plugins of release tag $1 with the packager of that release, and
# add them to the index. The source lies in a scratch folder.
add_built_plugins() {
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/release-plugins.XXXXXX")" || return 1
  # The user's own git settings change neither content nor modes, in the
  # archive or in the index, and no ignore rule drops a file.
  mkdir "$scratch/source" "$scratch/built" &&
    git -c core.autocrlf=false -c core.eol=lf -c core.attributesFile=/dev/null \
      -c tar.umask=0022 archive -o "$scratch/source.tar" "$1" harness LICENSE &&
    tar -xf "$scratch/source.tar" -C "$scratch/source" &&
    python3 -B "$scratch/source/harness/package-marketplace.py" "$scratch/built" >/dev/null &&
    git -c core.autocrlf=false -c core.fileMode=true -c core.attributesFile=/dev/null \
      --work-tree="$scratch/built" add -f -- .claude-plugin plugins &&
    # The baseline of the whole branch, where the release's packager writes one.
    { [ ! -f "$scratch/built/$ROOT_BASELINE" ] ||
      git -c core.autocrlf=false -c core.fileMode=true -c core.attributesFile=/dev/null \
        --work-tree="$scratch/built" add -f -- "$ROOT_BASELINE"; }
  added=$?
  rm -rf "$scratch"
  return "$added"
}

# Add the plugins of release tag $1 to the index.
add_marketplace_paths() {
  if git cat-file -e "$1:plugins" 2>/dev/null; then
    git read-tree --prefix=.claude-plugin/ "$1:.claude-plugin" || return 1
    git read-tree --prefix=plugins/ "$1:plugins" || return 1
  else
    add_built_plugins "$1" || return 1
  fi
  add_path "$1" LICENSE LICENSE || return 1
  # The commits of releases cut before the file keep their trees unchanged.
  if git cat-file -e "$1:$IGNORE_SOURCE" 2>/dev/null; then
    add_path "$1" "$IGNORE_SOURCE" .gitignore
  fi
}

# Add each path the release's own list names to the index.
add_agent_team_paths() {
  listed="$(git show "$1:$PATHS_SOURCE")" || return 1
  # Read from a here-document, not a pipe: a failure inside must end the build.
  while read -r source target; do
    case "$source" in
      "" | "#"*) continue ;;
    esac
    add_path "$1" "$source" "$target" || return 1
  done <<EOF
$listed
EOF
}

# Print the scanner baseline for the files the index holds, with the renderer
# and the reasons of release tag $1, and add it to the index at the root. A
# release cut before the renderer keeps its tree unchanged. The files and the
# source lie in a scratch folder.
add_rendered_baseline() {
  git cat-file -e "$1:$BASELINE_RENDERER" 2>/dev/null || return 0
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/release-baseline.XXXXXX")" || return 1
  # Both folders are written from archives of trees, so neither the user's
  # own git settings nor a file of the working tree changes their content.
  mkdir "$scratch/source" "$scratch/branch" &&
    git -c core.autocrlf=false -c core.eol=lf -c core.attributesFile=/dev/null \
      -c tar.umask=0022 archive -o "$scratch/source.tar" "$1" harness &&
    tar -xf "$scratch/source.tar" -C "$scratch/source" &&
    held="$(git write-tree)" &&
    git -c core.autocrlf=false -c core.eol=lf -c core.attributesFile=/dev/null \
      -c tar.umask=0022 archive -o "$scratch/branch.tar" "$held" &&
    tar -xf "$scratch/branch.tar" -C "$scratch/branch" &&
    python3 -B "$scratch/source/$BASELINE_RENDERER" "$scratch/branch" \
      >"$scratch/baseline" &&
    rendered="$(git hash-object -w --no-filters "$scratch/baseline")" &&
    git update-index --add --cacheinfo "100644,$rendered,$ROOT_BASELINE"
  added=$?
  rm -rf "$scratch"
  return "$added"
}

# Add one file or folder of tag $1, at path $2, to the index as $3. The mode
# is the release's own, so a script stays executable.
add_path() {
  entry="$(git ls-tree "$1" -- "$2")"
  [ -n "$entry" ] || {
    echo "release-branch: $1 holds no $2" >&2
    return 1
  }
  # One entry reads "<mode> <type> <hash><tab><path>".
  mode="${entry%% *}"
  object="$(printf '%s\n' "$entry" | awk '{ print $3 }')"
  if [ "$mode" = 040000 ]; then
    git read-tree --prefix="$3/" "$object"
  else
    git update-index --add --cacheinfo "$mode,$object,$3"
  fi
}

# Add what the selected branch carries of release tag $1 to the index. Its own
# function: the stock macOS shell misreads a case inside a substitution.
add_branch_paths() {
  case "$BRANCH" in
    marketplace) add_marketplace_paths "$1" ;;
    agent-team) add_agent_team_paths "$1" ;;
  esac
}

# Print the hash of the branch tree for one release.
tree_of() {
  git rev-parse -q --verify "refs/tags/v$1^{commit}" >/dev/null ||
    die "no release tag v$1"
  tree_at "v$1" "$1"
}

# Print the hash of the branch tree built from commit $1, stated as version $2.
tree_at() {
  tag="$1"
  git cat-file -e "$tag:$README_TEMPLATE" 2>/dev/null ||
    die "$tag predates the $BRANCH branch"
  # A template under TMPDIR: a bare mktemp leaves it on macOS, and a sandbox
  # that grants TMPDIR alone refuses the file.
  index="$(mktemp "${TMPDIR:-/tmp}/release-index.XXXXXX")"
  # git reads an index file or creates one; an empty file is neither.
  rm -f "$index"
  tree="$(
    # Every step ends the build on failure: set -e is off inside a
    # substitution whose status is tested.
    GIT_INDEX_FILE="$index"
    export GIT_INDEX_FILE
    git read-tree --empty || exit 1
    add_branch_paths "$tag" || exit 1
    readme="$(
      git show "$tag:$README_TEMPLATE" |
        sed "s/{{VERSION}}/$2/g" |
        git hash-object -w --stdin
    )" || exit 1
    git update-index --add --cacheinfo "100644,$readme,README.md" || exit 1
    # Last, so the baseline is printed for every other file of the branch.
    if [ "$BRANCH" = agent-team ]; then
      add_rendered_baseline "$tag" || exit 1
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
  git log -1 --format=%s "$1" | sed -n "s/^$BRANCH v\([0-9][0-9.]*\)\$/\1/p"
}

# True when the message of commit $1 is the one build writes for release $2,
# and nothing more: a push publishes the whole message.
states_its_release() {
  [ "$(git log -1 --format=%B "$1")" = "$BRANCH v$2" ]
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
      die "$BRANCH does not build on $remote/$BRANCH; delete the local branch and its unpushed $TAG_PREFIX tags (git branch -D $BRANCH; git tag -d $TAG_PREFIX<version>), then build again"
    parent="$published"
  fi
  # A clone that never built the branch continues the published one.
  [ -n "$parent" ] || parent="$published"
  if [ -n "$parent" ]; then
    held="$(release_of "$parent")"
    is_version "$held" || die "commit $parent, the tip to build on, is no $BRANCH commit"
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
        git commit-tree "$tree" -p "$parent" -m "$BRANCH v$version")"
    else
      commit="$(GIT_AUTHOR_DATE="$when" GIT_COMMITTER_DATE="$when" \
        git commit-tree "$tree" -m "$BRANCH v$version")"
    fi
  fi
  # The tag is checked and made before the branch moves: a refusal changes
  # nothing, and a build that stops in between is completed by a second run.
  tagged="$(git rev-parse -q --verify "refs/tags/$TAG_PREFIX$version^{commit}" || true)"
  if [ -n "$tagged" ] && [ "$tagged" != "$commit" ]; then
    die "tag $TAG_PREFIX$version exists on another commit"
  fi
  [ -n "$tagged" ] || git tag -a "$TAG_PREFIX$version" -m "$BRANCH v$version" "$commit"
  git update-ref "refs/heads/$BRANCH" "$commit"
  echo "$BRANCH: the branch and tag $TAG_PREFIX$version hold $HOLDS of v$version"
}

# Hold one commit to the release its ref names. The release tag must lie in
# the checked-out history, the one the recorded battery pass covers.
verify() {
  commit="$1"
  ref="$2"
  case "$ref" in
    refs/tags/mp-v* | refs/heads/marketplace) select_branch marketplace ;;
    refs/tags/cp-v* | refs/heads/agent-team) select_branch agent-team ;;
    *) die "$ref is no ref of a generated branch" ;;
  esac
  case "$ref" in
    refs/tags/*) version="${ref#"refs/tags/$TAG_PREFIX"}" ;;
    *) version="$(release_of "$commit")" ;;
  esac
  is_version "$version" || die "$ref names no release"
  git rev-parse -q --verify "refs/tags/v$version^{commit}" >/dev/null ||
    die "no release tag v$version"
  git merge-base --is-ancestor "v$version" HEAD 2>/dev/null ||
    die "v$version is not part of the checked-out history"
  [ "$(git rev-parse "$commit^{tree}")" = "$(tree_of "$version")" ] ||
    die "$ref does not hold $HOLDS of v$version"
  states_its_release "$commit" "$version" ||
    die "the commit $ref names is no $BRANCH commit of v$version"
  # Every commit beneath is held the same way: a push publishes them all, and
  # one with other content would publish it beside the rest.
  for beneath in $(git rev-list "$commit^@"); do
    earlier="$(release_of "$beneath")"
    is_version "$earlier" ||
      die "$ref carries a commit that is no $BRANCH commit"
    git rev-parse -q --verify "refs/tags/v$earlier^{commit}" >/dev/null ||
      die "$ref carries a commit for v$earlier, which is no release"
    states_its_release "$beneath" "$earlier" ||
      die "$ref carries a commit whose message is not the one of v$earlier"
    [ "$(git rev-parse "$beneath^{tree}")" = "$(tree_of "$earlier")" ] ||
      die "$ref carries a commit that does not hold $HOLDS of v$earlier"
  done
}

check() {
  tip="$(branch_tip)"
  if [ -z "$tip" ]; then
    echo "$BRANCH: no local $BRANCH branch in this clone; nothing to compare"
    return 0
  fi
  verify "$tip" "refs/heads/$BRANCH"
  version="$(release_of "$tip")"
  latest="$(git describe --tags --abbrev=0 --match 'v*' 2>/dev/null || true)"
  if [ -n "$latest" ] && [ "$latest" != "v$version" ] &&
    git cat-file -e "$latest:$README_TEMPLATE" 2>/dev/null; then
    die "$BRANCH is at v$version and the latest release is $latest; run: harness/release-branch.sh build $BRANCH ${latest#v}"
  fi
  tagged="$(git rev-parse -q --verify "refs/tags/$TAG_PREFIX$version^{commit}" || true)"
  [ "$tagged" = "$tip" ] || die "tag $TAG_PREFIX$version is not the tip of $BRANCH"
  echo "$BRANCH: the branch holds $HOLDS of v$version"
}

# Write the branch tree of a commit or tree into a new folder.
export_tree() {
  case "$1" in
    /*) folder="$1" ;;
    *) folder="$CALLED_FROM/$1" ;;
  esac
  from="$2"
  [ ! -e "$folder" ] || die "$folder exists; name a folder that does not"
  version="$(git show "$from:harness/VERSION")" || die "$from holds no harness/VERSION"
  is_version "$version" || die "harness/VERSION at $from is no MAJOR.MINOR.PATCH version"
  tree="$(tree_at "$from" "$version")"
  mkdir -p "$folder" || die "cannot make $folder"
  # The archive is written first: a pipe would hide a failed git behind tar.
  # The user's own git settings change no content, as in the build.
  packed="$(mktemp "${TMPDIR:-/tmp}/release-export.XXXXXX")" || die "cannot make a temporary file"
  if git -c core.autocrlf=false -c core.eol=lf -c core.attributesFile=/dev/null \
    -c tar.umask=0022 archive -o "$packed" --format=tar "$tree" &&
    tar -xf "$packed" -C "$folder"; then
    rm -f "$packed"
  else
    rm -f "$packed"
    die "cannot write the tree to $folder"
  fi
  echo "$BRANCH: $folder holds what a release cut at $from would ship"
}

case "${1-}" in
  export)
    [ $# -eq 3 ] || [ $# -eq 4 ] || usage
    select_branch "$2"
    export_tree "$3" "${4-HEAD}"
    ;;
  build)
    [ $# -eq 3 ] || usage
    select_branch "$2"
    build "$3"
    ;;
  check)
    [ $# -eq 2 ] || usage
    select_branch "$2"
    check
    ;;
  verify)
    [ $# -eq 3 ] || usage
    verify "$2" "$3"
    ;;
  *) usage ;;
esac
