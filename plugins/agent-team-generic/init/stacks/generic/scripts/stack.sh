#!/usr/bin/env bash
# Project-owned quality-gate verb bindings — THE file to fill in.
#
# Bind each lifecycle verb to the project's technology by implementing its
# function below. The harness-owned dispatcher (scripts/agent-team/build-tool.sh) calls these;
# nothing else in the harness names the project's build tools. Run
# `scripts/agent-team/build-tool.sh verify` to execute the build checks, or
# `scripts/agent-team/build-tool.sh <verb>` for one verb.
#
# Contract:
#   - One function per verb, named verb_<verb> with underscores for dashes.
#   - Return 0 on success, non-zero on failure. The dispatcher fails the gate on
#     any non-zero verb.
#   - Only verb_apply_fixes changes source files. Reviewers run the others.
#   - `build-tool.sh test <name>` hands the name to verb_test as $1. Translate it into
#     the form the build tool takes; without a name, run every test.
#   - A verb that genuinely does not apply to this stack: make it an explicit
#     `return 0` no-op with a one-line comment saying why. An unfilled verb is a
#     real gate failure by design; a deliberate no-op is a recorded decision.
#   - Define functions only. Do not run commands at the top level of this file;
#     build-tool.sh sources it.
#
# Until a verb is implemented it prints "not implemented yet" and fails, so a
# half-bound stack cannot pass the gate.
#
# Example (illustrative — replace with the real commands for this stack):
#   verb_test()  { npm test ${1:+-- -t "$1"}; }
#   verb_build() { npm run build; }

_unimplemented() {
  # $1 = verb name. Prints the standard message and fails honestly.
  printf 'stack.sh: verb %q not implemented yet — edit scripts/stack.sh\n' "$1" >&2
  return 1
}

# Dependency hygiene: lockfile/manifest tidy, no prohibited or unused deps
# (check mode, do not rewrite — read-only reviewers run this verb).
verb_check_dependencies() { _unimplemented check-dependencies; }

# Formatting: assert the tree is formatted (check mode, do not rewrite).
verb_check_format() { _unimplemented check-format; }

# Lint and static analysis: run the project's linters and static checks.
verb_lint() { _unimplemented lint; }

# Tests: run the full test suite the gate requires green, or the one test named
# in $1.
verb_test() { _unimplemented test; }

# Build: compile or assemble the project's artifact.
verb_build() { _unimplemented build; }

# The three below are no part of `verify`.

# Fixes: write the formatting and the linter's safe fixes. The only verb that
# changes source files.
verb_apply_fixes() { _unimplemented apply-fixes; }

# Vulnerabilities: look the dependencies up in the advisory source.
verb_scan_vulnerabilities() { _unimplemented scan-vulnerabilities; }

# Clean: remove the build output.
verb_clean() { _unimplemented clean; }
