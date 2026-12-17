#!/usr/bin/env bash
# Project-owned quality-gate verb bindings — THE file to fill in.
#
# Bind each lifecycle verb to the project's technology by implementing its
# function below. The harness-owned dispatcher (scripts/agent-team/gate.sh) calls these;
# nothing else in the harness names the project's build tools. Run
# `scripts/agent-team/gate.sh verify` to execute the build checks, or
# `scripts/agent-team/gate.sh <verb>` for one verb.
#
# Contract:
#   - One function per verb, named verb_<verb> with underscores for dashes.
#   - Return 0 on success, non-zero on failure. The dispatcher fails the gate on
#     any non-zero verb.
#   - Only verb_apply_fixes changes source files. Reviewers run the others.
#   - `gate.sh test <name>` hands the name to verb_test as $1. Translate it into
#     the form the build tool takes; without a name, run every test.
#   - A verb that genuinely does not apply to this stack: make it an explicit
#     `return 0` no-op with a one-line comment saying why. An unfilled verb is a
#     real gate failure by design; a deliberate no-op is a recorded decision.
#   - Define functions only. Do not run commands at the top level of this file;
#     gate.sh sources it.
#
# Until a verb is implemented it prints "not implemented yet" and fails, so a
# half-bound stack cannot pass the gate.
#
# Example (illustrative — replace with the real commands for this stack):
#   verb_test()  { npm test ${1:+-- -t "$1"}; }
#   verb_build() { npm run build; }

# The umbrella builds nothing itself: every verb runs in each present member,
# the contract member first so the two consumers read its published stubs.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
members=("$here/../bookstore-api" "$here/../bookstore-backend" "$here/../bookstore-web")

# Run one command in every present member; fail when a member fails, and fail
# when no member ran at all, so a bare umbrella never passes a verb vacuously.
each_member() {
  local rc=0 ran=0 m
  for m in "${members[@]}"; do
    if [ ! -d "$m/.git" ]; then
      printf 'stack.sh: %s absent, skipped\n' "${m##*/}" >&2
      continue
    fi
    printf '== %s ==\n' "${m##*/}"
    ran=1
    (cd "$m" && "$@") || rc=1
  done
  if [ "$ran" -eq 0 ]; then
    printf 'stack.sh: no member is checked out beside the umbrella\n' >&2
    return 1
  fi
  return $rc
}

# Gradle's file watching can miss an edit and answer for the old source, seen on
# macOS in a temporary folder. Without it Gradle looks at the files each time.
gradle_run() { ./gradlew -q --no-watch-fs "$@"; }

# The contract member has no Spring plugin and no formatter; a verb that is
# Spring-only passes it through. A member's own build formats its source first.
# A check must not, so spotlessApply is left out of it.
gradle_if_spring() {
  grep -q "org.springframework.boot" build.gradle || return 0
  gradle_run "$@" -x spotlessApply
}

format_if_spring() {
  grep -q "org.springframework.boot" build.gradle || return 0
  gradle_run spotlessApply
}

# Run one test, named as Class or Class.method, in each member that has it.
run_named_test() {
  local rc=0 found=0 m
  for m in "${members[@]}"; do
    [ -n "$(find "$m/src/test" -name "${1%%.*}.java" 2>/dev/null)" ] || continue
    found=1
    (cd "$m" && gradle_if_spring test --tests "$1") || rc=1
  done
  if [ "$found" -eq 0 ]; then
    printf 'stack.sh: no member has a test %s\n' "$1" >&2
    return 1
  fi
  return $rc
}

verb_check_dependencies() { each_member gradle_run dependencies --configuration runtimeClasspath; }
verb_check_format() { each_member gradle_if_spring spotlessCheck; }
verb_lint() { each_member gradle_if_spring compileTestJava; }
verb_test() {
  if [ "$#" -gt 0 ]; then
    run_named_test "$1"
  else
    each_member gradle_if_spring test
  fi
}
verb_build() {
  (cd "${members[0]}" && gradle_run publishToMavenLocal) || return 1
  each_member gradle_if_spring build
}
verb_apply_fixes() { each_member format_if_spring; }
verb_clean() { each_member gradle_run clean; }
# verb_scan_vulnerabilities is not bound: the members have no scanner.
