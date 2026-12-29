#!/usr/bin/env bash
# Guards for the generic (technology-free) fallback stack:
#   1. init + materialize produce a complete, doctor-passing project.
#   2. The quality gate fails honestly before the verbs are bound (an
#      unimplemented verb fails; a missing stack.sh fails).
#   3. Once every verb is bound, the gate passes — it fails for the right
#      reason, not because the dispatcher is broken.
#   4. The materialized generic runtime carries NO language-specific token:
#      the stack must not depend on Go, Java, or any other technology.
#
#   harness/tests/test-generic-stack.sh      # exits non-zero on any failure
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
harness="$(cd "$here/.." && pwd)"
fail=0

T="$(mktemp -d "${TMPDIR:-/tmp}/generic-stack.XXXXXX")"
trap 'rm -rf "$T"' EXIT
# A developer's own hook or signing key decides no commit made here.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null

# --- 1. init + materialize ---
python3 "$harness/init.py" generic "$T" "Widget" "A service on an unsupported stack" "" "claude,copilot,opencode,vibe" >/dev/null
python3 "$harness/materialize.py" generic "$T" --no-verify >/dev/null

for f in scripts/agent-team/build-tool.sh scripts/stack.sh scripts/layout.toml AGENTS.md \
         .agents/skills/code-quality-gate/SKILL.md .claude/skills/code-quality-gate/SKILL.md docs/testing-principles.md; do
  if [ -f "$T/$f" ]; then echo "ok   present: $f"; else echo "FAIL missing: $f"; fail=1; fi
done

# --- 2. fail-honest before binding ---
if ( cd "$T" && ./scripts/agent-team/build-tool.sh verify >/dev/null 2>&1 ); then
  echo "FAIL stub gate passed — it must fail before the verbs are bound"; fail=1
else
  echo "ok   stub gate fails honestly (unbound verbs)"
fi
if ( cd "$T" && ./scripts/agent-team/build-tool.sh test >/dev/null 2>&1 ); then
  echo "FAIL stub verb 'test' passed — it must fail before binding"; fail=1
else
  echo "ok   stub verb fails honestly"
fi
# a missing stack.sh must also fail, never pass
mv "$T/scripts/stack.sh" "$T/scripts/stack.sh.bak"
if ( cd "$T" && ./scripts/agent-team/build-tool.sh verify >/dev/null 2>&1 ); then
  echo "FAIL gate passed with no stack.sh — an unbound stack must fail"; fail=1
else
  echo "ok   gate fails when stack.sh is absent"
fi
mv "$T/scripts/stack.sh.bak" "$T/scripts/stack.sh"

# --- 3. passes once every verb is bound ---
cat > "$T/scripts/stack.sh" <<'EOF'
#!/usr/bin/env bash
verb_check_dependencies() { return 0; }
verb_check_format() { return 0; }
verb_lint()   { return 0; }
verb_test()   { return 0; }
verb_build()  { return 0; }
EOF
if ( cd "$T" && ./scripts/agent-team/build-tool.sh verify >/dev/null 2>&1 ); then
  echo "ok   gate passes once every verb is bound"
else
  echo "FAIL gate failed with all verbs bound green — dispatcher is broken"; fail=1
fi

# --- 3b. a verb that calls `exit` (not `return`) cannot short-circuit verify ---
cat > "$T/scripts/stack.sh" <<'EOF'
#!/usr/bin/env bash
verb_check_dependencies() { return 0; }
verb_check_format() { return 0; }
verb_lint()   { exit 0; }   # bad author: exit instead of return
verb_test()   { false; }    # a real failure AFTER the exit-verb
verb_build()  { return 0; }
EOF
if out="$( cd "$T" && ./scripts/agent-team/build-tool.sh verify 2>&1 )"; then rc=0; else rc=$?; fi
if [ "$rc" -ne 0 ] && grep -q '== test ==' <<<"$out" && grep -q '== build ==' <<<"$out"; then
  echo "ok   a verb's stray exit is contained; verify runs every verb"
else
  echo "FAIL a verb's exit short-circuited verify (later verbs skipped or gate passed)"; printf '%s\n' "$out"; fail=1
fi

# --- 3c. build-tool.sh hands a check over once, from any spelling of its path, with
# or without a layout file, and a verb may call it again ---
cat > "$T/scripts/stack.sh" <<'EOF'
#!/usr/bin/env bash
verb_check_dependencies() { echo ran >> ran; }
verb_check_format() { return 0; }
verb_lint()   { scripts/agent-team/build-tool.sh check-dependencies; }
verb_test()   { sleep 600; }
verb_build()  { return 0; }
EOF
printf '\n[checks]\nmax_shutdown_seconds = 1\n[checks.max_duration_seconds]\ndefault = 20\ntest = 1\n' >> "$T/scripts/layout.toml"
ln -s "$T" "$T/linked"
( cd / && "$T/linked/scripts/agent-team/build-tool.sh" lint >/dev/null 2>&1 ) && rc=0 || rc=$?
if [ "$rc" -eq 0 ] && [ "$(wc -l < "$T/ran")" -eq 1 ]; then
  echo "ok   a verb that calls build-tool.sh runs once, through a linked path"
else
  echo "FAIL a nested build-tool.sh call did not run exactly once (exit $rc)"; fail=1
fi
( cd "$T" && ./scripts/agent-team/build-tool.sh test >/dev/null 2>&1 ) && rc=0 || rc=$?
if [ "$rc" -eq 124 ]; then
  echo "ok   a verb past its limit is stopped with exit 124"
else
  echo "FAIL a verb past its limit exited $rc, not 124"; fail=1
fi
mv "$T/scripts/layout.toml" "$T/layout.kept"
git -C "$T" init -q 2>/dev/null || true
( cd "$T" && ./scripts/agent-team/build-tool.sh check-dependencies >/dev/null 2>&1 ) && rc=0 || rc=$?
mv "$T/layout.kept" "$T/scripts/layout.toml"
if [ "$rc" -eq 0 ]; then
  echo "ok   a project without a layout file runs its checks"
else
  echo "FAIL build-tool.sh without a layout file exited $rc"; fail=1
fi
# On Windows the check runs without the runner, which cannot start there.
mkdir "$T/windows"
printf '#!/bin/sh\necho MINGW64_NT-10.0\n' > "$T/windows/uname"
printf '#!/bin/sh\nexit 99\n' > "$T/windows/python3"
chmod +x "$T/windows/uname" "$T/windows/python3"
rm -f "$T/ran"
out="$( cd "$T" && PATH="$T/windows:$PATH" ./scripts/agent-team/build-tool.sh check-dependencies 2>&1 )" && rc=0 || rc=$?
if [ "$rc" -eq 0 ] && [ -f "$T/ran" ] && grep -q 'on Windows checks do not take turns' <<<"$out"; then
  echo "ok   on Windows a check runs directly and says what it lacks"
else
  echo "FAIL the Windows fallback exited $rc: $out"; fail=1
fi
rm -rf "$T/linked" "$T/ran" "$T/.git" "$T/windows"

# --- 3d. the verbs: former names, one named test, the full gate ---
expect() {
  # expect <label> <exit code> <text the output carries> <build-tool.sh arguments...>
  local label="$1" want="$2" text="$3" out rc
  shift 3
  out="$( cd "$T" && ./scripts/agent-team/build-tool.sh "$@" 2>&1 )" && rc=0 || rc=$?
  if [ "$rc" -eq "$want" ] && grep -qF -- "$text" <<<"$out"; then
    echo "ok   $label"
  else
    echo "FAIL $label: exit $rc, output: $out"; fail=1
  fi
}
# The variables are the dispatcher's own names: the project's must not reach them.
cat > "$T/scripts/stack.sh" <<'EOF'
#!/usr/bin/env bash
here=/nowhere; feature=""; rc=0; cmd=list; CHECKS=()
verb_deps()   { echo "former deps"; }
verb_format() { echo "former format"; }
verb_lint()   { return 0; }
verb_test()   { echo "test: ${1:-all}"; }
verb_build()  { return 0; }
EOF
expect "a verb bound under its former name runs" 0 "former deps" check-dependencies
expect "a former name still calls its verb" 0 "former format" format
out="$( cd "$T" && ./scripts/agent-team/gate.sh lint 2>&1 )" && rc=0 || rc=$?
if [ "$rc" -eq 0 ]; then
  echo "ok   the script's former name hands its call on"
else
  echo "FAIL gate.sh exited $rc: $out"; fail=1
fi
expect "test hands on the one test's name" 0 "test: a name with spaces" test "a name with spaces"
expect "a test's name cannot be an option of the build tool" 2 "usage" test --init-script=x
expect "a verb that takes no argument refuses one" 2 "usage" lint extra
expect "an unbound verb outside verify fails" 1 "not implemented yet" scan-vulnerabilities
expect "verify alone names the full gate" 0 "the full gate is verify --feature" verify
git -C "$T" init -q
git -C "$T" add -A
git -C "$T" -c user.name=t -c user.email=t@example.invalid commit -qm base
expect "the full gate checks the design doc" 1 "gate: contracts-sync FAILED" verify --feature REQ-NONE-001
cp -R "$T/docs" "$T/docs.kept"
printf '\nREQ-ONE-001\n' | tee -a "$T/docs/prd.md" >> "$T/docs/system-design.md"
git -C "$T" -c user.name=t -c user.email=t@example.invalid commit -qam req
expect "the full gate passes for a recorded requirement, before any log" 0 "gate: quality gate passed" verify --feature REQ-ONE-001
mkdir -p "$T/.scratch"
echo 'not a record' > "$T/.scratch/handoff.jsonl"
expect "the full gate fails on a broken handoff log" 1 "gate: handoff-log FAILED" verify --feature REQ-ONE-001
rm -rf "$T/.git" "$T/.scratch" "$T/docs"
mv "$T/docs.kept" "$T/docs"
expect "list names every verb" 0 "apply-fixes" list

# --- 3e. a verb that leaves its failure to `set -e` fails verify ---
cat > "$T/scripts/stack.sh" <<'EOF'
#!/usr/bin/env bash
set -e
verb_check_dependencies() { return 0; }
verb_check_format() { return 0; }
verb_lint()   { false; echo "ran past the failure"; }
verb_test()   { return 0; }
verb_build()  { return 0; }
EOF
expect "a verb stopped by set -e fails verify" 1 "gate: lint FAILED" verify

# --- 3f. an exported CDPATH does not change where the script finds its folder ---
out="$( cd "$T" && CDPATH=.:/nonexistent scripts/agent-team/build-tool.sh check-format 2>&1 )" && rc=0 || rc=$?
if [ "$rc" -eq 0 ]; then
  echo "ok   the script runs by its relative path under an exported CDPATH"
else
  echo "FAIL build-tool.sh under CDPATH exited $rc: $out"; fail=1
fi

# --- 4. doctor passes on the materialized briefs ---
if ( cd "$T" && python3 scripts/agent-team/doctor.py check >/dev/null 2>&1 ); then
  echo "ok   doctor passes on the generic project"
else
  echo "FAIL doctor failed on the generic project"; fail=1
fi

# --- 5. no language-specific tokens in the generic stack's own files ---
# The generic stack must bind to no language. Scan the stack layer's own files
# (the skills, agents, schemas, and build-tool.sh it contributes). Core is the shared
# runtime — it serves every stack and may cite Go/Java as illustrative examples;
# that is not a generic-stack dependency, so core is out of scope here. English
# words like "go" in prose are excluded; build-tool and language identifiers are not.
gen_leak=0
while IFS= read -r rel; do
  [ -n "$rel" ] || continue
  hit="$(grep -inE '\bgolang\b|gofmt|golangci|goroutine|\bgo (test|build|mod|vet|fmt)\b|google go|\bjava\b|\bgradle\b|\bspring\b|\bmaven\b|\bkotlin\b|\.go\b|\.java\b|govulncheck|make ci|make lint' \
    "$harness/stacks/generic/$rel" 2>/dev/null || true)"
  if [ -n "$hit" ]; then
    echo "FAIL generic file leaks language token: $rel"; printf '%s\n' "$hit"; gen_leak=1; fail=1
  fi
done <<< "$(cd "$harness/stacks/generic" && find . -type f | sed 's#^\./##')"
[ "$gen_leak" -eq 0 ] && echo "ok   generic stack files carry no language-specific token"

# --- 6. tool-surface filtering works for generic (claude-only) ---
# init args: <stack> <target> <name> <desc> [version] [tools-csv] [channel].
T2="$(mktemp -d "${TMPDIR:-/tmp}/generic-stack.XXXXXX")"
python3 "$harness/init.py" generic "$T2" "Widget2" "claude-only generic" "" "claude" "copy" >/dev/null
python3 "$harness/materialize.py" generic "$T2" --no-verify >/dev/null
if [ -n "$(find "$T2/.claude/skills" -type f 2>/dev/null)" ] \
   && [ -z "$(find "$T2/.github/agents" "$T2/.opencode/agents" "$T2/.vibe" -type f 2>/dev/null)" ]; then
  echo "ok   tool filtering: claude-only installs .claude, omits the other tools"
else
  echo "FAIL tool filtering wrong for generic (claude-only): unexpected surface set"; fail=1
fi
rm -rf "$T2"

# --- 7. manifest channel: build-tool.sh is treated as runtime (ignored + untracked) ---
# The core runtime lists (gitignore-runtime.txt and the doctor's
# RUNTIME_PATHS) must cover it, or a manifest/marketplace generic consumer
# commits harness runtime while the doctor's channel invariant reports it clean.
if command -v git >/dev/null 2>&1; then
  T3="$(mktemp -d "${TMPDIR:-/tmp}/generic-stack.XXXXXX")"
  git -C "$T3" init -q
  python3 "$harness/init.py" generic "$T3" "Widget3" "manifest generic" "" "claude" "manifest" >/dev/null
  python3 "$harness/materialize.py" generic "$T3" --no-verify >/dev/null
  git -C "$T3" add -A 2>/dev/null || true
  if git -C "$T3" check-ignore scripts/agent-team/build-tool.sh >/dev/null 2>&1 \
     && [ -z "$(git -C "$T3" ls-files -- scripts/agent-team/build-tool.sh)" ]; then
    echo "ok   manifest: build-tool.sh is gitignored and stays untracked"
  else
    echo "FAIL manifest: build-tool.sh is not gitignored — runtime leaks into git"; fail=1
  fi
  if ( cd "$T3" && python3 scripts/agent-team/doctor.py check >/dev/null 2>&1 ); then
    echo "ok   manifest: doctor channel invariant passes with no runtime tracked"
  else
    echo "FAIL manifest: doctor failed on the manifest generic project"; fail=1
  fi
  # Negative half: force-track build-tool.sh (as a pre-fix repo or a careless `git add
  # -f` would) and assert the doctor's channel check CATCHES it. This guards the
  # RUNTIME_PATHS entry directly — the passing case above holds with or without
  # it, because the original bug was a silent false PASS.
  git -C "$T3" add -f scripts/agent-team/build-tool.sh 2>/dev/null || true
  # The doctor exits non-zero here by design, so capture then grep — piping into
  # grep under `set -o pipefail` would report the doctor's failure, not the match.
  dout="$( cd "$T3" && python3 scripts/agent-team/doctor.py check 2>&1 || true )"
  if grep -qi 'FAIL channel.*build-tool\.sh' <<<"$dout"; then
    echo "ok   manifest: doctor flags build-tool.sh when it is tracked (RUNTIME_PATHS covers it)"
  else
    echo "FAIL manifest: doctor did not flag a tracked build-tool.sh — RUNTIME_PATHS gap"; fail=1
  fi
  rm -rf "$T3"
else
  echo "ok   manifest build-tool.sh guard skipped (git unavailable)"
fi

if [ "$fail" -eq 0 ]; then
  echo "PASS test-generic-stack"
else
  echo "FAIL test-generic-stack"; exit 1
fi
