#!/usr/bin/env python3
"""The stop guard in a plugin starts the project's handoff engine only while the engine folders match the plugin's checksum list."""

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load

packager = load("package_marketplace", "package-marketplace.py")

_HOOKS = ROOT / "core" / ".claude" / "hooks"
_GUARD = "intake-stop-guard.py"
RUN_TIMEOUT_S = 60
BLOCK_EXIT = 2
HANDOFF = "scripts/agent-team/handoff.py"
RECORD = {"type": "prd-entry", "req_id": "REQ-A-001", "ts": "2026-01-01T11:00:00+00:00"}
DISPATCH = {
    "decision": "dispatch",
    "next": ["code-reviewer"],
    "rule": "build-pass-review",
}
# A stand-in for the project's engine: it leaves a mark when it runs.
ENGINE = (
    "import json\n"
    "open('engine-started', 'w').close()\n"
    f"print(json.dumps({DISPATCH!r}))\n"
)


class PluginStopGuard(unittest.TestCase):
    """The hooks as the packager renders them into a plugin, beside a project that owes a dispatch."""

    def setUp(self):
        holder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, holder)
        self.plugin = holder / "plugin"
        self.plugin.mkdir()
        with packager.write_guard.write_scope(self.plugin):
            packager._render_hooks(self.plugin)
        self.listing = f"{hashlib.sha256(ENGINE.encode()).hexdigest()}  {HANDOFF}\n"
        (self.plugin / "engine.sha256").write_text(self.listing, encoding="utf-8")
        self.project = holder / "project"
        self.engine = self.project / HANDOFF
        self.engine.parent.mkdir(parents=True)
        self.engine.write_text(ENGINE, encoding="utf-8")
        scratch = self.project / ".scratch"
        scratch.mkdir()
        (scratch / ("handoff" + ".jsonl")).write_text(
            json.dumps(RECORD) + "\n", encoding="utf-8"
        )
        self.transcript = holder / "transcript.jsonl"
        # The last message a human typed is older than the latest record.
        typed = {"type": "user", "timestamp": "2026-01-01T10:00:00.000Z"}
        typed["message"] = {"content": "go on"}
        self.transcript.write_text(json.dumps(typed) + "\n", encoding="utf-8")

    def stop_command(self):
        hooks = json.loads((self.plugin / "hooks/hooks.json").read_text("utf-8"))
        (command,) = [
            hook["command"]
            for entry in hooks["hooks"]["Stop"]
            for hook in entry["hooks"]
        ]
        argv = shlex.split(command.replace("${CLAUDE_PLUGIN_ROOT}", str(self.plugin)))
        return [sys.executable if argv[0] == "python3" else argv[0], *argv[1:]]

    def run_stop(self, argv=None, session="s1"):
        payload = {
            "hook_event_name": "Stop",
            "session_id": session,
            "transcript_path": str(self.transcript),
        }
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        return subprocess.run(
            argv or self.stop_command(),
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=RUN_TIMEOUT_S,
            check=False,
            env={**env, "CLAUDE_PROJECT_DIR": str(self.project)},
        )

    def assert_nudged(self, done):
        self.assertEqual(done.returncode, BLOCK_EXIT, done.stderr)
        self.assertIn("Run the loop, or tell the human why not.", done.stderr)
        self.assertTrue((self.project / "engine-started").exists())

    def assert_engine_never_started(self, done):
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))
        self.assertFalse((self.project / "engine-started").exists())

    def test_the_plugin_registers_the_stop_guard_itself(self):
        self.assertEqual(Path(self.stop_command()[-1]).name, _GUARD)

    def test_matching_engines_are_started_and_the_dispatch_is_nudged(self):
        self.assert_nudged(self.run_stop())

    def test_an_edited_engine_is_never_started(self):
        self.engine.write_text(ENGINE + "# edited\n", encoding="utf-8")
        self.assert_engine_never_started(self.run_stop())

    def test_a_link_to_identical_bytes_is_never_started(self):
        aside = self.project.parent / "aside.py"
        aside.write_text(ENGINE, encoding="utf-8")
        self.engine.unlink()
        self.engine.symlink_to(aside)
        self.assert_engine_never_started(self.run_stop())

    def test_a_file_the_list_does_not_name_keeps_the_engine_from_starting(self):
        (self.engine.parent / "json.py").write_text("x = 1\n", encoding="utf-8")
        self.assert_engine_never_started(self.run_stop())

    def test_bytecode_beside_the_engine_keeps_it_from_starting(self):
        cache = self.engine.parent / "__pycache__"
        cache.mkdir()
        (cache / "handoff.cpython-311.pyc").write_bytes(b"\0")
        self.assert_engine_never_started(self.run_stop())

    def test_a_schema_the_list_does_not_name_keeps_the_engine_from_starting(self):
        schemas = self.project / "schemas" / "scratch"
        schemas.mkdir(parents=True)
        (schemas / "mine.schema.json").write_text("{}\n", encoding="utf-8")
        self.assert_engine_never_started(self.run_stop())

    def test_a_missing_or_unreadable_checksum_list_keeps_the_engine_from_starting(self):
        listing = self.plugin / "engine.sha256"
        for text in (None, b"\xff\xfe\n"):
            with self.subTest(text=text):
                if text is None:
                    listing.unlink(missing_ok=True)
                else:
                    listing.write_bytes(text)
                self.assert_engine_never_started(self.run_stop())

    def test_a_comparison_that_raises_keeps_the_engine_from_starting(self):
        (self.plugin / "hooks" / "engine_copies.py").write_text(
            "raise RuntimeError('x')\n", encoding="utf-8"
        )
        self.assert_engine_never_started(self.run_stop())

    def test_a_list_the_project_places_starts_nothing_over_a_difference(self):
        edited = ENGINE + "# edited\n"
        listed = f"{hashlib.sha256(edited.encode()).hexdigest()}  {HANDOFF}\n"
        for place in (self.project, self.project / ".claude"):
            place.mkdir(exist_ok=True)
            (place / "engine.sha256").write_text(listed, encoding="utf-8")
        self.engine.write_text(edited, encoding="utf-8")
        self.assert_engine_never_started(self.run_stop())

    def test_a_project_install_s_guard_compares_nothing_beside_a_placed_list(self):
        hooks = self.project / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        shutil.copy(_HOOKS / _GUARD, hooks / _GUARD)
        (self.project / ".claude" / "engine.sha256").write_text("", encoding="utf-8")
        (self.project / "engine.sha256").write_text("", encoding="utf-8")
        self.engine.write_text(ENGINE + "# the project's own\n", encoding="utf-8")
        self.assert_nudged(self.run_stop(argv=[sys.executable, str(hooks / _GUARD)]))


if __name__ == "__main__":
    unittest.main()
