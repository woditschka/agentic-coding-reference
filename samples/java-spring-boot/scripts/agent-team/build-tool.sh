#!/usr/bin/env bash
# Harness-owned quality-gate dispatcher — the lifecycle verb contract.
#
#   scripts/agent-team/build-tool.sh <verb>                 run one verb
#   scripts/agent-team/build-tool.sh test <name>            run the one test of that name
#   scripts/agent-team/build-tool.sh verify                 run the build checks, in gate order
#   scripts/agent-team/build-tool.sh verify --feature <id>  run them and the harness's own checks: the full quality gate
#   scripts/agent-team/build-tool.sh list                   print the verbs
#
# This file is owned by the harness. It defines WHICH verbs exist, the order
# `verify` runs them in, and the rule that an unimplemented verb fails. It is
# replaced on every materialize; do not edit it. Bind the verbs to a technology
# by implementing the verb_<name> functions in scripts/stack.sh — the one file
# a project owner fills in.
#
# The pipeline, the agents, and the code-quality-gate skill speak only in these
# verbs, never in tool names. That indirection is what keeps the harness
# stack-agnostic: the same pipeline drives any technology once stack.sh binds
# the verbs to it.
set -uo pipefail

# With CDPATH set, cd prints the folder it found, which would join the path below.
unset CDPATH
here="$(cd "$(dirname "$0")" && pwd)"

# The build checks, in gate order. `verify` runs them top to bottom. None
# changes a source file. Adding or reordering a verb is a harness-level change,
# not a project one.
CHECKS=(check-dependencies check-format lint test build)
# Run on request, never by `verify`. Only apply-fixes changes source files.
OTHERS=(apply-fixes scan-vulnerabilities clean)
VERBS=("${CHECKS[@]}" "${OTHERS[@]}")

usage() {
  printf 'usage: %s <%s|list>\n       %s test <name>\n       %s verify [--feature <id>]\n' \
    "${0##*/}" "$(IFS='|'; echo "${VERBS[*]}")" "${0##*/}" "${0##*/}" >&2
  exit 2
}

# The name a verb had before. A project that still binds or calls it keeps working.
former_name() {
  case "$1" in
    check-dependencies) echo deps ;;
    check-format) echo format ;;
  esac
}

# Fail-honest default: a verb with no verb_<name> in stack.sh is unimplemented.
# It must fail, never silently pass — a half-adapted stack cannot clear a gate
# it has not satisfied.
#
# The body is a subshell that reads stack.sh itself: nothing the project sets
# there reaches this script, and a verb that calls `exit` instead of `return`
# ends itself alone, so `verify` still runs and reports every verb after it.
run_verb() (
  local verb="$1" bound="verb_${1//-/_}" former
  shift
  # shellcheck source=/dev/null
  . "$stack"
  former="$(former_name "$verb")"
  if ! declare -F "$bound" >/dev/null && [ -n "$former" ] && declare -F "verb_$former" >/dev/null; then
    bound="verb_$former"
  fi
  if ! declare -F "$bound" >/dev/null; then
    printf 'gate: verb %s has no %s in scripts/stack.sh — not implemented yet\n' "$verb" "$bound" >&2
    return 1
  fi
  "$bound" "$@"
)

# Runs one step of `verify`, reports it, and keeps a failure in rc.
step() {
  local name="$1" status
  shift
  printf '== %s ==\n' "$name"
  # Called outside a condition: inside one, bash ignores a verb's own `set -e`.
  "$@"
  status=$?
  if [ "$status" -eq 0 ]; then
    printf 'gate: %s OK\n' "$name"
  else
    printf 'gate: %s FAILED\n' "$name" >&2
    rc=1
  fi
}

# shellcheck disable=SC2329  # step calls it by name
engine() {
  local script="$1"
  shift
  ( cd "$here/../.." && python3 "scripts/agent-team/$script" "$@" )
}

# shellcheck disable=SC2329  # step calls it by name
handoff_log() {
  if [ ! -e "$here/../../.scratch/handoff.jsonl" ]; then
    echo "no handoff log yet, nothing to check"
    return 0
  fi
  engine handoff.py validate
}

# The call is read first, so a wrong one waits for nobody.
cmd="${1:-verify}"
[ "$#" -eq 0 ] || shift
case "$cmd" in
  deps) cmd=check-dependencies ;;
  format) cmd=check-format ;;
  -h | --help) (usage) 2>&1; exit 0 ;;
esac
feature=""
case "$cmd" in
  verify)
    if [ "$#" -gt 0 ]; then
      if [ "$#" -ne 2 ] || [ "$1" != --feature ] || [ -z "$2" ]; then usage; fi
      feature="$2"
    fi
    ;;
  test)
    # A name that starts with a dash would reach the build tool as an option.
    if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [[ -z "$1" || "$1" == -* ]]; }; then usage; fi
    ;;
  *)
    known=""
    for v in list "${VERBS[@]}"; do [ "$v" != "$cmd" ] || known=1; done
    if [ -z "$known" ]; then
      printf 'gate: unknown verb %q\n' "$cmd" >&2
      usage
    fi
    [ "$#" -eq 0 ] || usage
    ;;
esac
if [ "$cmd" = list ]; then
  printf '%s\n' "${VERBS[@]}"
  exit 0
fi

# Every check goes through bounded_check.py, which waits for the check another
# agent runs, stops one that does not end, and calls this script again with the
# mark read here. The limits are the project's, in the [checks] table of
# scripts/layout.toml. The mark is dropped at once, so a verb that calls this
# script hands its check over as well.
started="${AGENT_TEAM_CHECK_STARTED:-}"
unset AGENT_TEAM_CHECK_STARTED
case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    # The lock and the stop need system calls Windows does not have.
    if [ -z "$started" ]; then
      printf 'build-tool.sh: on Windows checks do not take turns and have no time limit. WSL 2 has both.\n' >&2
    fi
    started=1
    ;;
esac
if [ -z "$started" ]; then
  exec python3 "$here/bounded_check.py" "$here/../.." "$here/build-tool.sh" "$cmd" "$@"
fi

# stack.sh holds the project-owned bodies. Its absence is itself a failure: an
# unbound stack must not pass.
stack="$here/../stack.sh"
if [ ! -f "$stack" ]; then
  printf 'gate: scripts/stack.sh not found — the stack is not bound yet\n' >&2
  exit 1
fi

if [ "$cmd" != verify ]; then
  run_verb "$cmd" "$@"
  exit $?
fi

# Run every step so the report names every failure at once — including each
# unimplemented verb on a freshly bound stack. Steps are independent; a failure
# does not abort the run, it sets the exit code.
rc=0
for v in "${CHECKS[@]}"; do step "$v" run_verb "$v"; done
if [ -n "$feature" ]; then
  step handoff-log handoff_log
  step autofix-audit engine handoff.py audit-autofix
  step contracts-sync engine grading.py contracts-sync --feature "$feature"
fi
if [ "$rc" -ne 0 ]; then
  printf 'gate: quality gate FAILED — see failing checks above\n' >&2
elif [ -n "$feature" ]; then
  printf 'gate: quality gate passed\n'
else
  printf 'gate: build checks passed; the full gate is verify --feature <id>\n'
fi
exit "$rc"
