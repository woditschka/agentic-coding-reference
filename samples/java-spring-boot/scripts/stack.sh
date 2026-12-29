#!/usr/bin/env bash
# Project-owned: what each verb of scripts/agent-team/build-tool.sh runs here.
#
# Agents run the checks as scripts/agent-team/build-tool.sh <verb>, and the
# script calls the functions below. Change one when this project's build differs.
#
# Contract:
#   - One function per verb, named verb_<verb> with underscores for dashes.
#   - Return 0 on success, non-zero on failure.
#   - Only verb_apply_fixes changes source files. Reviewers run the others.
#   - A verb that does not apply returns 0, with a comment that says why.
#   - Define functions only. build-tool.sh sources this file.

# Gradle's file watching can miss an edit and answer for the old source, so
# Gradle looks at the files each time. A build that formats its source before it
# compiles needs `-x <format task>` here: a check never rewrites.
gradle() { ./gradlew --no-watch-fs "$@"; }

# Every dependency of the root project resolves. Gradle reports one that does not
# and still succeeds, so the report is read, and shown only then. A build with
# subprojects adds theirs: `gradle -q dependencies :app:dependencies`.
verb_check_dependencies() {
  local report
  report="$(gradle -q dependencies)" || return 1
  if grep -q ' FAILED$' <<<"$report"; then
    printf '%s\n' "$report" >&2
    return 1
  fi
}

verb_check_format() { gradle checkJavaFormat; }

# Every static check the build wires into `check`.
verb_lint() { gradle check -x test; }

# All tests, or the one named: BookTests, BookTests.aTest, or aTest alone.
# Gradle matches a bare method name only behind a class wildcard.
verb_test() {
  local name="${1:-}"
  case "$name" in
    *.*) ;;
    [[:lower:]]*) name="*.$name" ;;
  esac
  gradle test ${name:+--tests "$name"}
}

verb_build() { gradle build; }

# The verbs below are no part of `verify`.

verb_apply_fixes() { gradle formatJava; }

# Bind this once the build has a scanner:
# verb_scan_vulnerabilities() { gradle dependencyCheckAnalyze; }

verb_clean() { gradle clean; }
