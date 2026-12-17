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

verb_check_dependencies() { make tidy-check deps-check; }

verb_check_format() { make fmt-check; }

verb_lint() { make vet lint; }

# All tests with their coverage, or the one named: TestX, or TestX/a_case. The
# name is matched as plain text. Go succeeds when no test has it, so the output
# has to show that the test ran.
verb_test() {
  if [ "$#" -eq 0 ]; then
    go test -cover ./...
    return
  fi
  local name="${1// /_}" pattern
  pattern="^$(printf '%s' "$name" | sed -e 's/[][\.*^$+?(){}|]/\\&/g' -e 's|/|$/^|g')\$"
  go test -v -run "$pattern" ./... 2>&1 | RAN="=== RUN   $name" awk '
    { print; fflush() }
    $0 == ENVIRON["RAN"] { ran = 1 }
    END { if (!ran) { print "stack.sh: no test of that name ran"; exit 1 } }'
}

verb_build() { make build; }

# The verbs below are no part of `verify`.

verb_apply_fixes() { make fmt lint-fix; }

verb_scan_vulnerabilities() { make security; }

verb_clean() { make clean; }
