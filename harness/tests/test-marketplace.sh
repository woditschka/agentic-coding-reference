#!/usr/bin/env bash
# Deterministic acceptance test for the marketplace (plugin) distribution channel.
# It proves, without a running model, everything the channel guarantees up to the
# point a live agent invokes a skill:
#
#   1. Manifest integrity   — marketplace.json + every plugin.json well-formed,
#                             entry names unique, sources resolve, version ==
#                             VERSION, plugin.json name == the shared skill
#                             namespace (registry.PLUGIN_NAMESPACE).
#   2. Namespace safety      — no rendered skill/agent body hardcodes a skill
#                             prefix (bodies are channel-neutral: a copy-channel
#                             consumer has no prefix at all, and entry-name
#                             prefixes never exist as namespaces).
#                             The plugin's user-typed materialize skill is the lone
#                             allowed exception.
#   3. Install simulation     — for one Go and one Spring plugin: scaffold a
#                             consumer (init, marketplace channel), run the
#                             bundled setup.sh, then assert the engines land
#                             gitignored, project files stay tracked, the doctor
#                             passes with the untracked invariant, and handoff.py
#                             appends a valid record while rejecting an invalid
#                             test name via the project's layout pattern.
#
# What it does NOT cover: a live agent model-invoking a namespaced plugin skill
# inside a subagent. That needs a running tool and a restart, so it is a manual
# release-checklist step — see docs/adr/2026-06-14-distribution-channels.md.
# The namespace-safety check (2) is its deterministic stand-in.
#
#   harness/tests/test-marketplace.sh        # needs bash, git, python3
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
harness="$(cd "$here/.." && pwd)"
root="$(cd "$harness/.." && pwd)"
cd "$root"

# shellcheck source=harness/registry.sh
. "$harness/registry.sh"   # note, empty_chapter

fail=0

tmp="$(mktemp -d "${TMPDIR:-/tmp}/marketplace.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT

built="$tmp/built"
mkdir "$built"
python3 -B "$harness/package-marketplace.py" "$built" >/dev/null

# 1–3. Static battery over the built marketplace (one python pass).
note "static checks (manifest, namespace)"
if ! python3 -P - "$root" "$built" <<'PY'; then fail=1; fi
import json, os, re, sys

root, built = sys.argv[1:]
errors = []

sys.path.insert(0, os.path.join(root, "harness"))
from registry import PLUGIN_NAMESPACE

# The namespace becomes plugin.json `name` in six plugins and the typed
# prefix; an illegal token ships nine broken manifests with no other gate.
if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", PLUGIN_NAMESPACE):
    errors.append(f"PLUGIN_NAMESPACE '{PLUGIN_NAMESPACE}' is not a legal plugin-name token")

version = open(os.path.join(root, "harness/VERSION")).read().strip()
mkt_path = os.path.join(built, ".claude-plugin/marketplace.json")
mkt = json.load(open(mkt_path))

# --- 1. manifest integrity ---
for key in ("name", "owner", "plugins"):
    if key not in mkt:
        errors.append(f"marketplace.json missing required key '{key}'")
if "name" not in mkt.get("owner", {}):
    errors.append("marketplace.json owner missing 'name'")

names = [p.get("name") for p in mkt.get("plugins", [])]
if len(names) != len(set(names)):
    errors.append(f"duplicate plugin names in marketplace.json: {names}")

# Entry-name scheme: the namespace leads every entry; claude — the primary
# target — drops the tool suffix. The token map is an independent copy of the
# renderer's PLUGIN_STACK_TOKENS on purpose: one oracle per surface.
from registry import PLUGIN_TOOLS, STACKS
stack_tokens = {"java-spring-boot": "spring-boot"}
expected = {
    f"{PLUGIN_NAMESPACE}-{stack_tokens.get(s, s)}" + ("" if t == "claude" else f"-{t}")
    for s in STACKS
    for t in PLUGIN_TOOLS
}
if set(names) != expected:
    errors.append(
        f"marketplace entry names {sorted(names)} != expected scheme {sorted(expected)}"
    )

plugin_names = []
for p in mkt.get("plugins", []):
    name, src = p.get("name"), p.get("source")
    if not name or not src:
        errors.append(f"plugin entry missing name/source: {p}")
        continue
    plugin_names.append(name)
    pdir = os.path.normpath(os.path.join(built, src))
    if not os.path.isdir(pdir):
        errors.append(f"[{name}] source path does not exist: {src}")
        continue
    man = os.path.join(pdir, ".claude-plugin/plugin.json")
    if not os.path.isfile(man):
        errors.append(f"[{name}] missing .claude-plugin/plugin.json")
        continue
    pj = json.load(open(man))
    if pj.get("name") != PLUGIN_NAMESPACE:
        errors.append(
            f"[{name}] plugin.json name '{pj.get('name')}' != shared namespace "
            f"'{PLUGIN_NAMESPACE}'"
        )
    if pj.get("version") != version:
        errors.append(f"[{name}] plugin.json version '{pj.get('version')}' != harness/VERSION '{version}'")
    # A plugin directory lists a plugin from its own folder: the README and
    # the license must sit inside it, never only at the repository root.
    readme = os.path.join(pdir, "README.md")
    if not os.path.isfile(readme):
        errors.append(f"[{name}] missing README.md")
    else:
        text = open(readme, encoding="utf-8").read()
        if len(text.split()) < 40:
            errors.append(f"[{name}] README.md is under 40 words")
        if "{{" in text:
            errors.append(f"[{name}] README.md carries an unsubstituted placeholder")
        if "](SECURITY.md)" in text and not os.path.isfile(os.path.join(pdir, "SECURITY.md")):
            errors.append(f"[{name}] README.md links a SECURITY.md the plugin lacks")
    lic = os.path.join(pdir, "LICENSE")
    root_lic = open(os.path.join(root, "LICENSE"), "rb").read()
    if not os.path.isfile(lic) or open(lic, "rb").read() != root_lic:
        errors.append(f"[{name}] LICENSE missing or differs from the repository's")
    if not pj.get("license"):
        errors.append(f"[{name}] plugin.json carries no license")
    # A plugin with no agents ships silently useless — copy_agents produced nothing
    # (e.g. a PLUGIN_TOOLS entry whose case arm globs the wrong dir or suffix).
    agents_dir = os.path.join(pdir, "agents")
    if not (os.path.isdir(agents_dir) and any(f.endswith(".md") for f in os.listdir(agents_dir))):
        errors.append(f"[{name}] agents/ missing or empty — the render produced no agent files")
    # A plugin registers two session-start hooks: the rules-file guard every
    # channel carries and the engines notice a plugin alone carries.
    hooks_json = os.path.join(pdir, "hooks/hooks.json")
    if not os.path.isfile(hooks_json):
        errors.append(f"[{name}] missing hooks/hooks.json")
    else:
        starts = [
            os.path.basename(h.get("command", "").rstrip('"'))
            for entry in json.load(open(hooks_json))["hooks"].get("SessionStart", [])
            for h in entry.get("hooks", [])
        ]
        if starts != ["rules-file-guard.py", "engines-notice.py"]:
            errors.append(f"[{name}] hooks.json SessionStart commands are {starts}, not the rules-file guard then the engines notice")
        if not os.path.isfile(os.path.join(pdir, "hooks/engines-notice.py")):
            errors.append(f"[{name}] missing hooks/engines-notice.py")
        # Both channels run the same hook files under the same names: the
        # approval hook decides the handoff engine's command, and in a plugin
        # it compares the engines first, within a registered timeout.
        bash_hooks = [
            os.path.basename(h.get("command", "").rstrip('"'))
            for entry in json.load(open(hooks_json))["hooks"].get("PreToolUse", [])
            if entry.get("matcher") == "Bash"
            for h in entry.get("hooks", [])
        ]
        if bash_hooks != ["handoff-allow.py", "handoff-log-guard.py"]:
            errors.append(f"[{name}] hooks.json Bash commands are {bash_hooks}, not the approval hook then the log guard")
        allow_timeouts = [
            h.get("timeout")
            for entry in json.load(open(hooks_json))["hooks"].get("PreToolUse", [])
            for h in entry.get("hooks", [])
            if h.get("command", "").endswith('/handoff-allow.py"')
        ]
        if not allow_timeouts or not all(isinstance(t, int) and t > 0 for t in allow_timeouts):
            errors.append(f"[{name}] hooks.json registers handoff-allow.py without a timeout: {allow_timeouts}")
        # Every plugin hook starts isolated and writes no bytecode.
        loose = [
            h.get("command", "")
            for entries in json.load(open(hooks_json))["hooks"].values()
            for entry in entries
            for h in entry.get("hooks", [])
            if not h.get("command", "").startswith('python3 -I -B "${CLAUDE_PLUGIN_ROOT}/hooks/')
        ]
        if loose:
            errors.append(f"[{name}] hooks.json commands not run as python3 -I -B from the plugin's hooks: {loose}")
        stops = [
            os.path.basename(h.get("command", "").rstrip('"'))
            for entry in json.load(open(hooks_json))["hooks"].get("Stop", [])
            for h in entry.get("hooks", [])
        ]
        if stops != ["intake-stop-guard.py"]:
            errors.append(f"[{name}] hooks.json Stop commands are {stops}, not the stop guard alone")
        messages = [
            os.path.basename(h.get("command", "").rstrip('"'))
            for entry in json.load(open(hooks_json))["hooks"].get("PreToolUse", [])
            if entry.get("matcher") == "SendMessage"
            for h in entry.get("hooks", [])
        ]
        if messages != ["sendmessage-continue-only.py"]:
            errors.append(f"[{name}] hooks.json SendMessage commands are {messages}, not the message guard alone")
        # The comparison module sits beside the hooks, where they load it.
        for rel in (
            "hooks/handoff-allow.py",
            "hooks/intake-stop-guard.py",
            "hooks/sendmessage-continue-only.py",
            "hooks/engine_copies.py",
        ):
            if not os.path.isfile(os.path.join(pdir, rel)):
                errors.append(f"[{name}] missing {rel}")
        if os.path.exists(os.path.join(pdir, "engine_copies.py")):
            errors.append(f"[{name}] carries engine_copies.py outside hooks/, a second copy of the comparison")
    # The renderer must have substituted {{PLUGIN_NAMESPACE}} into the setup
    # skill — the namespace walk below skips the materialize skill, and the CLI
    # install test self-skips without a claude binary, so this is the one
    # deterministic positive gate on the substitution.
    sk = os.path.join(pdir, "skills/materialize/SKILL.md")
    if not os.path.isfile(sk):
        errors.append(f"[{name}] missing skills/materialize/SKILL.md")
    else:
        text = open(sk, encoding="utf-8").read()
        if f"/{PLUGIN_NAMESPACE}:materialize" not in text:
            errors.append(f"[{name}] materialize skill lacks the substituted invocation /{PLUGIN_NAMESPACE}:materialize")
        if "{{PLUGIN" in text:
            errors.append(f"[{name}] materialize skill carries an unsubstituted placeholder")
    ik = os.path.join(pdir, "skills/init/SKILL.md")
    if not os.path.isfile(ik):
        errors.append(f"[{name}] missing skills/init/SKILL.md")
    else:
        text = open(ik, encoding="utf-8").read()
        if f"/{PLUGIN_NAMESPACE}:init" not in text:
            errors.append(f"[{name}] init skill lacks the substituted invocation /{PLUGIN_NAMESPACE}:init")
        if "{{PLUGIN" in text or "{{STACK" in text:
            errors.append(f"[{name}] init skill carries an unsubstituted placeholder")
        if "marketplace" not in text.split("init.py", 1)[-1][:400]:
            errors.append(f"[{name}] init skill does not pin the marketplace channel argument")

# --- 2. namespace safety: no skill-prefix literal in shared bodies ---
# The plugin materialize skill is the one user-typed entry point allowed to name itself.
# Both the shared namespace and the entry names are forbidden: bodies stay
# channel-neutral, and an entry-name prefix was never a valid namespace.
prefixes = [
    re.compile(re.escape(n) + r":") for n in plugin_names + [PLUGIN_NAMESPACE]
]
for p in mkt.get("plugins", []):
    pdir = os.path.normpath(os.path.join(built, p["source"]))
    for sub in ("skills", "agents"):
        base = os.path.join(pdir, sub)
        for dirpath, _, files in os.walk(base):
            # The two user-typed entry points name their own namespaced
            # invocation by design: setup and the bundled init (both are
            # rendered from marketplace/ templates with the substitution
            # positively gated above).
            if dirpath.rstrip(os.sep).endswith(os.path.join("skills", "materialize")):
                continue
            if dirpath.rstrip(os.sep).endswith(os.path.join("skills", "init")):
                continue
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                fp = os.path.join(dirpath, fn)
                text = open(fp, encoding="utf-8").read()
                for rx in prefixes:
                    if rx.search(text):
                        rel = os.path.relpath(fp, built)
                        errors.append(f"[{p['name']}] hardcoded plugin namespace '{rx.pattern}' in {rel}")
                        break

# --- 3. docs oracle for the typed literal ---
# Both renderer and the checks above read registry.PLUGIN_NAMESPACE, so alone
# they cannot catch a silent constant edit. The adoption guide hardcodes the
# invocation a consumer types; a namespace change fails here until the
# consumer docs move with it.
guide = open(os.path.join(root, "docs/adoption-guide.md"), encoding="utf-8").read()
if f"/{PLUGIN_NAMESPACE}:materialize" not in guide:
    errors.append(
        f"docs/adoption-guide.md does not state the typed invocation "
        f"/{PLUGIN_NAMESPACE}:materialize — namespace and consumer docs disagree"
    )

if errors:
    for e in errors:
        print("FAIL:", e, file=sys.stderr)
    sys.exit(1)
print(f"  {len(plugin_names)} plugin(s): manifest + namespace + docs literal ok")
PY

# 4. Install simulation — scaffold a consumer, run setup.sh, exercise the engines.
#    Args: <plugin> <stack> <valid-test-name> <invalid-test-name>.
install_sim() {
  local plugin="$1" stack="$2" vt="$3" it="$4"
  local consumer="$tmp/c-$plugin" cache="$tmp/cache-$plugin"
  mkdir -p "$consumer" "$cache"
  git -C "$consumer" init -q

  cp -R "$built/plugins/$plugin/." "$cache/"
  # Scaffold with the BUNDLED init, not the harness tree's — the plugin must
  # onboard a project without a reference clone (plugin-shipped init).
  if ! python3 "$cache/init.py" "$stack" "$consumer" "mkt-$plugin" "acceptance" "" "claude" marketplace >/dev/null 2>&1; then
    echo "FAIL[$plugin]: bundled init (marketplace) failed" >&2; fail=1; return
  fi
  # A plugin carries no test suite, and its install check is the checksum
  # comparison and the start of every engine.
  if [ -n "$(find "$cache" \( -name 'test_*.py' -o -type d -name tests \) -print -quit)" ]; then
    echo "FAIL[$plugin]: the plugin carries a test suite" >&2; fail=1; return
  fi
  # The preview of a first install names nothing: no copy exists to replace.
  local preview_out
  if ! preview_out="$(bash "$cache/setup.sh" "$consumer" --preview 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh --preview failed on a fresh project: $preview_out" >&2; fail=1; return
  fi
  if grep -q 'would replace' <<<"$preview_out" || [ -e "$consumer/scripts/agent-team" ]; then
    echo "FAIL[$plugin]: setup.sh --preview named or wrote a copy in a fresh project" >&2; fail=1; return
  fi
  if [ "$preview_out" != "setup: nothing would be replaced, and nothing was written." ]; then
    echo "FAIL[$plugin]: setup.sh --preview on a fresh project did not say in one line that nothing changes: $preview_out" >&2; fail=1; return
  fi
  local first_out
  if ! first_out="$(bash "$cache/setup.sh" "$consumer" 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh failed: $first_out" >&2; fail=1; return
  fi
  if ! grep -q 'engine file(s) match the plugin' <<<"$first_out"; then
    echo "FAIL[$plugin]: setup.sh did not report the checksum comparison" >&2; fail=1; return
  fi

  # scripts/agent-team/ is the harness's as a whole: a test file there goes
  # on the next setup whatever its origin, an earlier release's suite or a
  # file nobody declared. A project's own test lives in scripts/ beside it.
  # A damaged engine in the plugin cache fails the install by name.
  mkdir -p "$consumer/scripts/agent-team/tests/handoff"
  : > "$consumer/scripts/agent-team/tests/test_left_behind.py"
  : > "$consumer/scripts/agent-team/tests/support.py"
  : > "$consumer/scripts/agent-team/tests/handoff/__init__.py"
  : > "$consumer/scripts/agent-team/test_left_behind.py"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh re-run (earlier suites) exited non-zero" >&2; fail=1; return
  fi
  if [ -n "$(find "$consumer/scripts/agent-team" \( -name 'test_*.py' -o -type d -name tests \) -print -quit)" ]; then
    echo "FAIL[$plugin]: setup.sh left a test file under the harness-owned scripts/agent-team/" >&2; fail=1; return
  fi
  local damaged="$tmp/damaged-$plugin" damaged_out
  cp -R "$cache" "$damaged"
  echo '# damaged' >> "$damaged/_engine/scripts/agent-team/handoff.py"
  if damaged_out="$(bash "$damaged/setup.sh" "$consumer" 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh accepted an engine that differs from its checksum" >&2; fail=1; return
  fi
  if ! grep -q 'scripts/agent-team/handoff.py: differs from the plugin' <<<"$damaged_out"; then
    echo "FAIL[$plugin]: setup.sh did not name the damaged engine: $damaged_out" >&2; fail=1; return
  fi
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh could not restore the engines after the damaged copy" >&2; fail=1; return
  fi
  # The preview names an edited copy and leaves the edit in place.
  echo '# edited' >> "$consumer/scripts/agent-team/doctor.py"
  if ! preview_out="$(bash "$cache/setup.sh" "$consumer" --preview 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh --preview failed over an edited copy: $preview_out" >&2; fail=1; return
  fi
  if [ "$(grep 'would replace' <<<"$preview_out")" != "setup: would replace scripts/agent-team/doctor.py (differs from the plugin)" ]; then
    echo "FAIL[$plugin]: setup.sh --preview did not name the edited copy alone: $preview_out" >&2; fail=1; return
  fi
  if ! grep -q 'To keep an edit' <<<"$preview_out"; then
    echo "FAIL[$plugin]: setup.sh --preview did not say how to keep an edit: $preview_out" >&2; fail=1; return
  fi
  if [ "$(tail -n 1 "$consumer/scripts/agent-team/doctor.py")" != "# edited" ]; then
    echo "FAIL[$plugin]: setup.sh --preview replaced the edited copy" >&2; fail=1; return
  fi
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh could not replace the edited copy" >&2; fail=1; return
  fi
  # A link at a copied path is replaced by the copy; the project file it
  # names keeps its bytes.
  printf 'mine\n' > "$consumer/mine.py"
  rm -f "$consumer/scripts/agent-team/doctor.py"
  ln -s ../../mine.py "$consumer/scripts/agent-team/doctor.py"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh failed over a link at a copied path" >&2; fail=1; return
  fi
  if [ "$(cat "$consumer/mine.py")" != mine ] || [ -L "$consumer/scripts/agent-team/doctor.py" ]; then
    echo "FAIL[$plugin]: setup.sh wrote through a link at a copied path" >&2; fail=1; return
  fi
  rm -f "$consumer/mine.py"
  # A file the plugin does not list in scripts/agent-team/ is named and kept,
  # and the install stops before any engine starts beside it.
  local unlisted_out
  printf 'x = 1\n' > "$consumer/scripts/agent-team/json.py"
  if unlisted_out="$(bash "$cache/setup.sh" "$consumer" 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh finished beside a file the plugin does not list" >&2; fail=1; return
  fi
  if ! grep -q 'scripts/agent-team/json.py' <<<"$unlisted_out" || [ ! -f "$consumer/scripts/agent-team/json.py" ]; then
    echo "FAIL[$plugin]: setup.sh did not name and keep the unlisted file: $unlisted_out" >&2; fail=1; return
  fi
  rm -f "$consumer/scripts/agent-team/json.py"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh failed once the unlisted file was gone" >&2; fail=1; return
  fi

  # setup.sh must REFRESH the harness-managed chapters, not just install engines.
  # Empty the Agent Usage chapter, re-run setup, and confirm it is refilled from
  # the bundled rules-file/ — independent of init's fill (the marketplace upgrade
  # path: re-run setup after a plugin update).
  empty_chapter "$consumer/AGENTS.md" '## Agent Usage (Mandatory)'
  if grep -q 'Always use specialized agents' "$consumer/AGENTS.md"; then
    echo "FAIL[$plugin]: test could not empty the Agent Usage chapter" >&2; fail=1; return
  fi
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh re-run (chapter refresh) exited non-zero" >&2; fail=1; return
  fi
  if ! grep -q 'Always use specialized agents' "$consumer/AGENTS.md"; then
    echo "FAIL[$plugin]: setup.sh did not refresh the Agent Usage chapter from the bundled source" >&2; fail=1; return
  fi

  # setup.sh must FOLD a legacy CLAUDE.md into AGENTS.md — the marketplace
  # upgrade of a consumer adopted before the rules file was renamed. Claude
  # Code reads CLAUDE.md in place of AGENTS.md, so the rename is the upgrade.
  mv "$consumer/AGENTS.md" "$consumer/CLAUDE.md"
  if ! mout="$(bash "$cache/setup.sh" "$consumer" 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh re-run (legacy rules file) exited non-zero" >&2; fail=1; return
  fi
  if [ -e "$consumer/CLAUDE.md" ] || ! grep -q 'Always use specialized agents' "$consumer/AGENTS.md"; then
    echo "FAIL[$plugin]: setup.sh did not rename the legacy CLAUDE.md to AGENTS.md" >&2; fail=1; return
  fi
  if ! grep -q 'rules file: CLAUDE.md → AGENTS.md' <<<"$mout"; then
    echo "FAIL[$plugin]: setup.sh did not report the rules-file rename" >&2; fail=1; return
  fi

  # Two authored rules files must stop setup BEFORE the engine lands: the
  # consumer merges them, and a half-installed project is the failure avoided.
  local both="$tmp/both-$plugin"
  mkdir -p "$both"
  printf '# Old rules\n' > "$both/CLAUDE.md"
  printf '# New rules\n' > "$both/AGENTS.md"
  if bash "$cache/setup.sh" "$both" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh accepted two authored rules files" >&2; fail=1; return
  fi
  if [ -e "$both/scripts" ] || [ -e "$both/.gitignore" ]; then
    echo "FAIL[$plugin]: setup.sh installed before refusing two authored rules files" >&2; fail=1; return
  fi

  # An install older than the upgrade floor must stop setup BEFORE the engine
  # lands, with exit 3 and the way forward; --fresh installs over it and
  # stamps the release date.
  # A python3 older than the engines need must stop setup BEFORE the first
  # write, with the version and the path it found. The stub answers the two
  # questions setup.sh asks an interpreter and nothing else.
  local oldpy="$tmp/oldpy-$plugin" old_target="$tmp/old-$plugin" old_rc=0 old_out
  mkdir -p "$oldpy" "$old_target"
  printf '#!/bin/sh\ncase "$*" in *print*) echo "3.9.6 at %s/python3";; *) exit 1;; esac\n' "$oldpy" > "$oldpy/python3"
  chmod +x "$oldpy/python3"
  old_out="$(PATH="$oldpy:$PATH" bash "$cache/setup.sh" "$old_target" 2>&1)" || old_rc=$?
  if [ "$old_rc" -ne 1 ] || ! grep -q "needs Python 3.11 or later, found 3.9.6 at $oldpy/python3" <<<"$old_out"; then
    echo "FAIL[$plugin]: setup.sh did not name the old python3 it found (rc=$old_rc): $old_out" >&2; fail=1; return
  fi
  if [ -n "$(ls -A "$old_target")" ]; then
    echo "FAIL[$plugin]: setup.sh wrote into the project under an old python3" >&2; fail=1; return
  fi

  local aged="$tmp/aged-$plugin" aged_rc=0 aged_out
  mkdir -p "$aged"
  printf '<!-- harness: 2026-01-01 -->\n# Rules\n' > "$aged/AGENTS.md"
  aged_out="$(bash "$cache/setup.sh" "$aged" 2>&1)" || aged_rc=$?
  if [ "$aged_rc" -ne 3 ] || ! grep -q -- '--fresh' <<<"$aged_out"; then
    echo "FAIL[$plugin]: setup.sh did not stop an install below the upgrade floor with exit 3 (got $aged_rc)" >&2; fail=1; return
  fi
  if [ -e "$aged/scripts" ] || [ -e "$aged/.gitignore" ]; then
    echo "FAIL[$plugin]: setup.sh installed before stopping at the upgrade floor" >&2; fail=1; return
  fi
  if ! bash "$cache/setup.sh" "$aged" --fresh >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh --fresh did not install over an older harness" >&2; fail=1; return
  fi
  if [ ! -f "$aged/scripts/agent-team/handoff.py" ] ||
    ! grep -q -F "harness: $(cat "$cache/VERSION-DATE")" <<<"$(head -n 1 "$aged/AGENTS.md")"; then
    echo "FAIL[$plugin]: setup.sh --fresh left no engine or no release date" >&2; fail=1; return
  fi
  if ! bash "$cache/setup.sh" "$aged" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh stopped an upgrade inside the window" >&2; fail=1; return
  fi

  # A symlinked .claude must stop setup BEFORE the engine lands: the copy would
  # otherwise write the engine's templates into whatever the link points at.
  local linked="$tmp/linked-$plugin" outside="$tmp/outside-$plugin"
  mkdir -p "$linked" "$outside"
  ln -s "$outside" "$linked/.claude"
  if bash "$cache/setup.sh" "$linked" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh installed through a symlinked .claude" >&2; fail=1; return
  fi
  if [ -n "$(ls -A "$outside")" ] || [ -e "$linked/scripts" ]; then
    echo "FAIL[$plugin]: setup.sh wrote before refusing a symlinked .claude" >&2; fail=1; return
  fi
  # A broken or self-referential link on a path setup writes is refused before
  # the engine lands, like one that leaves the project.
  local looped="$tmp/looped-$plugin"
  rm -rf "$looped"; mkdir -p "$looped"
  ln -s .gitignore "$looped/.gitignore"
  if bash "$cache/setup.sh" "$looped" >/dev/null 2>&1 || [ -e "$looped/scripts" ]; then
    echo "FAIL[$plugin]: setup.sh installed past a self-referential .gitignore" >&2; fail=1; return
  fi
  # The two project files setup refreshes in place get the same refusal: a
  # .gitignore or AGENTS.md linked out of the project is never written through.
  local name
  for name in .gitignore AGENTS.md; do
    local escaping="$tmp/escaping-$plugin" victim="$tmp/victim-$plugin"
    rm -rf "$escaping" "$victim"; mkdir -p "$escaping"
    printf 'keep\n' > "$victim"
    ln -s "$victim" "$escaping/$name"
    if bash "$cache/setup.sh" "$escaping" >/dev/null 2>&1; then
      echo "FAIL[$plugin]: setup.sh installed with $name linked out of the project" >&2; fail=1; return
    fi
    if [ "$(cat "$victim")" != keep ] || [ -e "$escaping/scripts" ]; then
      echo "FAIL[$plugin]: setup.sh wrote through or beside a linked-out $name" >&2; fail=1; return
    fi
  done

  # setup.sh must ENSURE the .gitignore runtime paths present on every re-run —
  # the upgrade path. Drop a runtime path, list two engine files the way releases
  # up to v0.6.6 did and add a project ignore, then re-run setup. The path is
  # re-ensured, the folder's one line replaces the listed files, and the
  # project's own line survives.
  grep -vxF -e 'schemas/scratch/*' -e 'scripts/agent-team/*' "$consumer/.gitignore" > "$consumer/.gitignore.x" \
    && mv "$consumer/.gitignore.x" "$consumer/.gitignore"
  printf '%s\n' scripts/agent-team/doctor.py scripts/agent-team/handoff.py my-own-secret/ >> "$consumer/.gitignore"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh re-run (gitignore re-ensure) exited non-zero" >&2; fail=1; return
  fi
  if ! grep -qxF 'schemas/scratch/*' "$consumer/.gitignore"; then
    echo "FAIL[$plugin]: setup.sh did not re-ensure a dropped runtime path (upgrade freeze)" >&2; fail=1; return
  fi
  if [ "$(grep -F 'scripts/agent-team/' "$consumer/.gitignore")" != 'scripts/agent-team/*' ]; then
    echo "FAIL[$plugin]: setup.sh did not replace the listed engine files with the folder's line" >&2; fail=1; return
  fi
  if [ "$(grep -cxF 'my-own-secret/' "$consumer/.gitignore" || true)" != 1 ]; then
    echo "FAIL[$plugin]: setup.sh lost or duplicated a project .gitignore line" >&2; fail=1; return
  fi

  # setup.sh must PRUNE retired engine files on the upgrade from the former
  # layout — the removal half of an upgrade. Without the engine directory, and
  # with the former router in scripts/, the project reads as one an older
  # install wrote into scripts/ itself. Plant a manifest-listed retired file
  # plus one declared as a project extension: the first must be removed, the
  # second kept and named.
  # A project's own scripts/handoff.py is no former router: with no engine
  # directory beside it, a retired name under scripts/ still stays.
  rm -rf "$consumer/scripts/agent-team"
  printf 'the project wrote this\n' > "$consumer/scripts/handoff.py"
  printf 'mine\n' > "$consumer/scripts/accounting.py"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh re-run (project-owned handoff.py) exited non-zero" >&2; fail=1; return
  fi
  if [ ! -f "$consumer/scripts/accounting.py" ] || [ ! -f "$consumer/scripts/handoff.py" ]; then
    echo "FAIL[$plugin]: setup.sh pruned beside a handoff.py that is no former router" >&2; fail=1; return
  fi
  rm -rf "$consumer/scripts/agent-team"
  printf 'DEFAULT_LOG = ".scratch/handoff.jsonl"\n' > "$consumer/scripts/handoff.py"
  printf 'stale\n' > "$consumer/scripts/accounting.py"
  printf 'mine\n' > "$consumer/scripts/backlog.py"
  python3 - "$consumer/scripts/layout.toml" <<'PY'
import sys
p = sys.argv[1]
t = open(p).read()
assert "\nextensions = []\n" in t, "skeleton extensions line moved"
t = t.replace(
    "\nextensions = []\n", '\nextensions = ["scripts/backlog.py"]\n', 1
)
open(p, "w").write(t)
PY
  local pout
  if ! pout="$(bash "$cache/setup.sh" "$consumer" 2>&1)"; then
    echo "FAIL[$plugin]: setup.sh re-run (retired prune) exited non-zero" >&2; fail=1; return
  fi
  if [ -f "$consumer/scripts/accounting.py" ]; then
    echo "FAIL[$plugin]: setup.sh left the retired scripts/accounting.py in place" >&2; fail=1; return
  fi
  if ! grep -q 'prune: removed scripts/accounting.py' <<<"$pout"; then
    echo "FAIL[$plugin]: prune did not report the removal" >&2; fail=1; return
  fi
  if [ ! -f "$consumer/scripts/backlog.py" ]; then
    echo "FAIL[$plugin]: prune deleted a declared extension at a retired path" >&2; fail=1; return
  fi
  if ! grep -q 'prune: kept scripts/backlog.py' <<<"$pout"; then
    echo "FAIL[$plugin]: prune did not report the kept extension" >&2; fail=1; return
  fi

  # Once the engine directory exists, a file beside it is the project's, and a
  # retired name on it is a coincidence: the next run leaves it.
  printf 'mine now\n' > "$consumer/scripts/accounting.py"
  if ! bash "$cache/setup.sh" "$consumer" >/dev/null 2>&1; then
    echo "FAIL[$plugin]: setup.sh re-run (project script at a retired name) exited non-zero" >&2; fail=1; return
  fi
  if [ ! -f "$consumer/scripts/accounting.py" ]; then
    echo "FAIL[$plugin]: setup.sh pruned a project script beside the engine directory" >&2; fail=1; return
  fi
  rm -f "$consumer/scripts/accounting.py"
  # Restore the pristine consumer for the checks below — the extension probe
  # was scenario scaffolding, not part of the simulated project.
  rm -f "$consumer/scripts/backlog.py"
  python3 - "$consumer/scripts/layout.toml" <<'PY'
import sys
p = sys.argv[1]
t = open(p).read()
open(p, "w").write(
    t.replace(
        '\nextensions = ["scripts/backlog.py"]\n', "\nextensions = []\n", 1
    )
)
PY

  # engines present and gitignored; project-owned files stay tracked.
  if ! ( cd "$consumer"
    for f in scripts/agent-team/handoff.py scripts/agent-team/doctor.py schemas/scratch/prd-entry.schema.json; do
      [ -f "$f" ] || { echo "missing engine $f" >&2; exit 1; }
      git check-ignore -q "$f" || { echo "engine $f not gitignored" >&2; exit 1; }
    done
    for f in .claude/worktrees/a .claude/settings.local.json .DS_Store; do
      git check-ignore -q "$f" || { echo "local file $f not gitignored" >&2; exit 1; }
    done
    for f in scripts/layout.toml AGENTS.md .claude/settings.json; do
      ! git check-ignore -q "$f" || { echo "project file $f is gitignored" >&2; exit 1; }
    done
  ); then
    echo "FAIL[$plugin]: engine/project tracking boundary wrong" >&2; fail=1; return
  fi

  # doctor green AND reports the marketplace untracked invariant.
  local dout
  if ! dout="$( cd "$consumer" && python3 scripts/agent-team/doctor.py check 2>&1 )"; then
    echo "FAIL[$plugin]: doctor check exited non-zero" >&2; fail=1; return
  fi
  if ! grep -q 'marketplace channel: no harness runtime files tracked' <<<"$dout"; then
    echo "FAIL[$plugin]: doctor missing marketplace untracked invariant" >&2; fail=1; return
  fi

  # handoff engine runs from the installed location: valid appends, invalid rejected.
  local rec='{"type":"prd-entry","req_id":"REQ-MKT-001","ts":"2026-06-14T00:00:00Z","author":"product-requirements-expert","title":"t","summary":"s","acceptance_criteria":["a"],"file_targets":["f"],"test_names":["__T__"]}'
  if ! ( cd "$consumer" && printf '%s' "${rec/__T__/$vt}" | python3 scripts/agent-team/handoff.py append prd-entry >/dev/null 2>&1 ); then
    echo "FAIL[$plugin]: valid record (test '$vt') was rejected" >&2; fail=1; return
  fi
  if ( cd "$consumer" && printf '%s' "${rec/__T__/$it}" | python3 scripts/agent-team/handoff.py append prd-entry >/dev/null 2>&1 ); then
    echo "FAIL[$plugin]: invalid test name '$it' was accepted" >&2; fail=1; return
  fi
  echo "  [$plugin] init → setup → doctor → handoff ok"
}

note "install simulation (go + spring + generic)"
install_sim agent-team-go          go               TestSmokePasses    notATestName
install_sim agent-team-spring-boot java-spring-boot shouldComputeTotal BadStart
# generic's skeleton floor is ^.+$ (any non-empty name), so the empty string
# is the one invalid probe it can reject.
install_sim agent-team-generic     generic          runs_end_to_end    ""

# 5. Channel guardrail — a target declaring another channel stops setup
#    before the first write, with the declaration named. Reuses the plugin
#    cache install_sim agent-team-generic created above.
note "channel guardrail (mis-declared target stops before the install)"
mis="$tmp/c-misdeclared"
mkdir -p "$mis"
git -C "$mis" init -q
if ! python3 "$harness/init.py" generic "$mis" mkt-mis "acceptance" "" claude copy >/dev/null 2>&1; then
  echo "FAIL[guardrail]: init (copy) failed" >&2; fail=1
elif serr="$(bash "$tmp/cache-agent-team-generic/setup.sh" "$mis" 2>&1 >/dev/null)"; then
  echo "FAIL[guardrail]: setup.sh succeeded on a copy-declared target" >&2; fail=1
elif ! grep -q 'declares channel = "copy"' <<<"$serr"; then
  echo "FAIL[guardrail]: setup did not name the mis-declared channel" >&2; fail=1
elif [ -e "$mis/scripts/agent-team" ]; then
  echo "FAIL[guardrail]: setup installed engines into a copy-declared target" >&2; fail=1
else
  echo "  [guardrail] declaration named, nothing installed"
fi

echo
if [ "$fail" -eq 0 ]; then
  echo "PASS test-marketplace: manifest, namespace, install all green"
else
  echo "FAIL test-marketplace: see failures above" >&2
  exit 1
fi
