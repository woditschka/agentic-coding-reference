#!/usr/bin/env bash
# Runs the real gate of each sample that has a build: Go, Java and the
# bookstore workspace. The generic sample binds no build by design, and
# test-generic-stack.sh covers its dispatcher.
#
#   1. The gate passes on the committed sample and leaves every file as it was.
#   2. With one badly formatted source file it fails, and does not repair the
#      file: a check reports, it never rewrites.
#
# Each sample runs in a copy, so no build output lands in this repository. The
# samples build beside one another. Needs go, golangci-lint, make and a JDK at
# the versions the samples name, and the network for what is not cached yet.
#
#   harness/tests/test-sample-builds.sh      # exits non-zero on any failure
set -uo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
samples="$(cd "$here/../../samples" && pwd)"
T="$(mktemp -d "${TMPDIR:-/tmp}/sample-builds.XXXXXX")"
trap 'rm -rf "$T"' EXIT
# A developer's own hook or signing key decides no commit made here.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null

copy() {
  # copy <sample>: its files, without build output, as a repository of their own
  mkdir -p "$T/$1"
  git -C "$samples/$1" ls-files -z --cached --others --exclude-standard \
    | (cd "$samples/$1" && tar --null -T - -cf -) | tar -C "$T/$1" -xf -
  git -C "$T/$1" init -q
  git -C "$T/$1" add -A 2>/dev/null
  git -C "$T/$1" -c user.name=sample -c user.email=sample@example.invalid commit -qm base
}

declared_gate() {
  python3 -c 'import sys, tomllib; print(tomllib.load(open(sys.argv[1], "rb"))["gate"]["command"])' \
    "$1/scripts/layout.toml"
}

check() {
  # check <name> <project> <source file> <gate command> <command that must see the bad format>
  local name="$1" project="$2" source="$3" gate="$4" strict="$5" repo before
  repo="$(cd "$(dirname "$source")" && git rev-parse --show-toplevel)" || return 1
  if ! (cd "$project" && bash -c "$gate") > "$T/$name.log" 2>&1; then
    echo "FAIL $name: the gate does not pass: $gate"
    tail -40 "$T/$name.log"
    return 1
  fi
  if [ -n "$(git -C "$repo" status --porcelain)" ]; then
    echo "FAIL $name: the gate changed files:"
    git -C "$repo" status --porcelain
    return 1
  fi
  echo "ok   $name: the gate passes and changes no file"
  printf '\n\n\n\n' >> "$source"
  before="$(cksum < "$source")"
  if (cd "$project" && bash -c "$strict") > "$T/$name.log" 2>&1; then
    echo "FAIL $name: a badly formatted file passes: $strict"
    return 1
  fi
  if [ "$(cksum < "$source")" != "$before" ]; then
    echo "FAIL $name: a check rewrote a source file: $strict"
    return 1
  fi
  echo "ok   $name: a badly formatted file fails and is left alone"
}

go_sample() {
  copy go || return 1
  local gate
  gate="$(declared_gate "$T/go")" || return 1
  check go "$T/go" "$T/go/main.go" "$gate" "$gate" || return 1
  named_go_tests || return 1
  prohibited_family_fails
}

# A module of a prohibited family fails the dependency check by its name. The
# module is a local folder, so the check reads no network.
prohibited_family_fails() {
  local module=sigs.k8s.io/yaml
  mkdir -p "$T/yaml"
  { printf 'module %s\n\n' "$module"; grep '^go ' "$T/go/go.mod"; } > "$T/yaml/go.mod"
  (cd "$T/go" && go mod edit -require="$module@v0.0.0" -replace="$module=$T/yaml") || return 1
  if (cd "$T/go" && make deps-check) > "$T/go.log" 2>&1; then
    echo "FAIL go: deps-check passes with $module required"
    return 1
  fi
  if ! grep -q -- "- $module\$" "$T/go.log"; then
    echo "FAIL go: deps-check does not name $module"
    tail -5 "$T/go.log"
    return 1
  fi
  echo "ok   go: a module of a prohibited family fails the dependency check"
}

# One test by its name: a red one fails, whatever signs its name has, and so
# does a name no test has.
named_go_tests() {
  cat > "$T/go/named_test.go" <<'GO'
package main

import "testing"

func TestNamed(t *testing.T) {
	t.Run("green (one)", func(t *testing.T) {})
	t.Run("a+b", func(t *testing.T) { t.Fatal("red") })
}

func TestNamedToo(t *testing.T) { t.Fatal("red") }
GO
  local name want got
  while IFS='|' read -r want name; do
    got=pass
    (cd "$T/go" && scripts/agent-team/build-tool.sh test "$name") > "$T/go.log" 2>&1 || got=fail
    if [ "$got" != "$want" ]; then
      echo "FAIL go: test '$name' gave $got, not $want"
      tail -5 "$T/go.log"
      return 1
    fi
  done <<'NAMES'
pass|TestNamed/green (one)
fail|TestNamed/a+b
fail|TestNamed/nosuch
fail|TestNam
fail|TestNamedToo
NAMES
  echo "ok   go: one test by its name passes, fails, or is reported missing"
}

java_sample() {
  copy java-spring-boot || return 1
  local gate source
  gate="$(declared_gate "$T/java-spring-boot")" || return 1
  source="$(find "$T/java-spring-boot/src/main/java" -name '*.java' | sort | head -1)"
  # Gradle's file watching can miss an edit in a temporary folder.
  GRADLE_OPTS="${GRADLE_OPTS:-} -Dorg.gradle.vfs.watch=false" \
    check java-spring-boot "$T/java-spring-boot" "$source" "$gate" "$gate" || return 1
  named_java_tests
}

# One test by its bare method name runs, and a name no test has fails.
named_java_tests() {
  local name want got
  while IFS='|' read -r want name; do
    got=pass
    (cd "$T/java-spring-boot" && scripts/agent-team/build-tool.sh test "$name") \
      > "$T/java.log" 2>&1 || got=fail
    if [ "$got" != "$want" ]; then
      echo "FAIL java-spring-boot: test '$name' gave $got, not $want"
      tail -5 "$T/java.log"
      return 1
    fi
  done <<'NAMES'
pass|verifyModularity
fail|noSuchTestMethod
NAMES
  echo "ok   java-spring-boot: one test by its method name passes or is reported missing"
}

bookstore() {
  "$samples/product-workspace/materialize-workspace.sh" "$T/ws" >/dev/null 2>&1 || {
    echo "FAIL bookstore: materialize-workspace.sh did not place the workspace"
    return 1
  }
  local gate source
  gate="$(declared_gate "$T/ws/bookstore")" || return 1
  source="$(find "$T/ws/bookstore-backend/src/main/java" -name '*.java' | sort | head -1)"
  # An empty local Maven repository: a contract an earlier build published on
  # this machine must not stand in for the one the gate publishes itself.
  GRADLE_OPTS="${GRADLE_OPTS:-} -Dmaven.repo.local=$T/m2" \
    check bookstore "$T/ws/bookstore" "$source" "$gate --feature REQ-BOOK-001" \
    "scripts/agent-team/build-tool.sh build"
}

jobs=()
names=(go_sample java_sample bookstore)
for name in "${names[@]}"; do
  "$name" > "$T/$name.result" 2>&1 &
  jobs+=("$!")
done
fail=0
for i in "${!names[@]}"; do
  wait "${jobs[$i]}" || fail=1
  cat "$T/${names[$i]}.result"
done

if [ "$fail" -eq 0 ]; then
  echo "PASS test-sample-builds"
else
  echo "FAIL test-sample-builds"
  exit 1
fi
