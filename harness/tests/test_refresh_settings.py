#!/usr/bin/env python3
"""Pin the ensure-present contract of refresh-settings.py."""

import codecs
import contextlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load
from folders import a_folder

refresh_settings = load("refresh_settings", "refresh-settings.py")

_SCRIPT = ROOT / "refresh-settings.py"
_TEMPLATE = ROOT / "init/core/.claude/settings.json"

AGENT_TEAMS_FLAG = "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"
AGENT_TEAMS_ENABLED = "1"
PROJECT_OVERRIDDEN_FLAG = "0"
NO_CHANGE_REPORT = "settings: no change"
PRE_TOOL_USE = "PreToolUse"
STOP = "Stop"

STOP_GUARD_HOOK = "intake-stop-guard.py"
HOOKS = (
    "sendmessage-continue-only.py",
    "handoff-allow.py",
    "handoff-log-guard.py",
    STOP_GUARD_HOOK,
)
LEGACY_SH_HOOK = "handoff-allow.sh"

EXPECTED_PAIRS = {
    ("SendMessage", "sendmessage-continue-only.py"),
    ("Bash", "handoff-allow.py"),
    ("Write|Edit|MultiEdit|NotebookEdit", "handoff-log-guard.py"),
    ("Bash", "handoff-log-guard.py"),
}

SOME_PROJECT_KEY = "MY_VAR"
SOME_PROJECT_VALUE = "keep"
SOME_HOOK_BODY = "#!/usr/bin/env python3\n"
ENGINE_ASK_RULE = "Edit(/scripts/agent-team/**)"
SOME_PROJECT_RULE = "Edit(/vendor/**)"


def hook_path(name: str) -> str:
    return f".claude/hooks/{name}"


def hook_command(name: str, runner: str = "python3") -> str:
    return f'{runner} "${{CLAUDE_PROJECT_DIR}}/{hook_path(name)}"'


def hook_entry(matcher: str, *names: str) -> dict:
    return {
        "matcher": matcher,
        "hooks": [{"type": "command", "command": hook_command(n)} for n in names],
    }


def registered_pairs(settings: dict) -> list[tuple[str, str]]:
    return [
        (entry["matcher"], hook["command"].rsplit("/", 1)[-1].rstrip('"'))
        for entry in settings.get("hooks", {}).get(PRE_TOOL_USE, [])
        for hook in entry["hooks"]
    ]


class EnsurePresentRefresh(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name) / "project"
        (self.root / ".claude").mkdir(parents=True)
        self.settings = self.root / ".claude" / "settings.json"

    def deliver_hooks(self, names=HOOKS):
        for name in names:
            path = self.root / hook_path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(SOME_HOOK_BODY, encoding="utf-8")

    def write_settings(self, settings: dict):
        self.settings.write_text(json.dumps(settings) + "\n", encoding="utf-8")

    def run_refresh(self, template: Path = _TEMPLATE):
        return subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                str(self.settings),
                str(template),
                str(self.root),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_settings_symlink_that_leaves_the_project_is_refused_unwritten(self):
        outside = self.root.parent / "outside.json"
        outside.write_text("{}\n", encoding="utf-8")
        self.deliver_hooks()
        self.settings.symlink_to(outside)
        result = self.run_refresh()
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "leads out of the project through one, so it was not changed", result.stderr
        )
        self.assertEqual(outside.read_text(encoding="utf-8"), "{}\n")

    def test_a_settings_symlink_inside_the_project_is_followed(self):
        shared = self.root / "shared-settings.json"
        shared.write_text("{}\n", encoding="utf-8")
        self.deliver_hooks()
        self.settings.symlink_to(shared)
        self.assertEqual(self.run_refresh().returncode, 0)
        self.assertIn("hooks", json.loads(shared.read_text(encoding="utf-8")))

    def read_settings(self):
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_env_flag_and_delivered_hook_matchers_ensured_project_key_kept(self):
        self.deliver_hooks()
        self.write_settings({"env": {SOME_PROJECT_KEY: SOME_PROJECT_VALUE}})
        self.assertEqual(self.run_refresh().returncode, 0)
        settings = self.read_settings()
        self.assertEqual(settings["env"][AGENT_TEAMS_FLAG], AGENT_TEAMS_ENABLED)
        self.assertEqual(settings["env"][SOME_PROJECT_KEY], SOME_PROJECT_VALUE)
        self.assertEqual(set(registered_pairs(settings)), EXPECTED_PAIRS)

    def test_the_engine_directory_ask_rule_is_added_beside_a_project_rule(self):
        self.write_settings({"permissions": {"ask": [SOME_PROJECT_RULE]}})
        result = self.run_refresh()
        self.assertEqual(result.returncode, 0)
        self.assertIn(f"permissions.ask:{ENGINE_ASK_RULE}", result.stdout)
        self.assertEqual(
            self.read_settings()["permissions"]["ask"],
            [SOME_PROJECT_RULE, ENGINE_ASK_RULE],
        )

    def test_a_project_deny_of_the_engine_directory_stands_for_the_ask_rule(self):
        self.write_settings({"permissions": {"deny": [ENGINE_ASK_RULE]}})
        self.assertEqual(self.run_refresh().returncode, 0)
        self.assertEqual(
            self.read_settings()["permissions"], {"deny": [ENGINE_ASK_RULE]}
        )

    def test_a_project_allow_of_the_engine_directory_is_not_opposed(self):
        self.write_settings({"permissions": {"allow": [ENGINE_ASK_RULE]}})
        self.assertEqual(self.run_refresh().returncode, 0)
        self.assertEqual(
            self.read_settings()["permissions"], {"allow": [ENGINE_ASK_RULE]}
        )

    def test_a_permissions_value_that_is_no_object_is_left(self):
        self.write_settings({"permissions": "none"})
        self.assertEqual(self.run_refresh().returncode, 0)
        self.assertEqual(self.read_settings()["permissions"], "none")

    def test_stop_event_hook_registers_when_delivered(self):
        self.deliver_hooks()
        self.write_settings({})
        self.run_refresh()
        stop = self.read_settings()["hooks"][STOP]
        commands = [h["command"] for e in stop for h in e["hooks"]]
        self.assertTrue(any(STOP_GUARD_HOOK in c for c in commands))

    def test_stop_hook_not_registered_when_not_delivered(self):
        self.deliver_hooks(tuple(h for h in HOOKS if h != STOP_GUARD_HOOK))
        self.write_settings({})
        self.run_refresh()
        self.assertNotIn(STOP, self.read_settings().get("hooks", {}))

    def test_a_hook_directory_outside_the_project_root_is_left(self):
        self.deliver_hooks()
        own = {
            "matcher": "Bash",
            "hooks": [
                {
                    "type": "command",
                    "command": "python3 ~/.claude/hooks/handoff-allow.py",
                }
            ],
        }
        self.write_settings({"hooks": {PRE_TOOL_USE: [own]}})
        self.run_refresh()
        settings = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertIn(own, settings["hooks"][PRE_TOOL_USE])

    def test_a_hook_of_the_same_name_outside_the_root_does_not_stand_in(self):
        self.deliver_hooks()
        own = {
            "matcher": "Bash",
            "hooks": [
                {
                    "type": "command",
                    "command": "python3 ~/.claude/hooks/handoff-allow.py",
                }
            ],
        }
        self.write_settings({"hooks": {PRE_TOOL_USE: [own]}})
        self.run_refresh()
        commands = [
            hook["command"]
            for entry in self.read_settings()["hooks"][PRE_TOOL_USE]
            if entry["matcher"] == "Bash"
            for hook in entry["hooks"]
        ]
        self.assertIn(
            'python3 "${CLAUDE_PROJECT_DIR}/.claude/hooks/handoff-allow.py"', commands
        )

    def test_a_second_refresh_reports_no_change(self):
        self.deliver_hooks()
        self.write_settings({})
        self.run_refresh()
        result = self.run_refresh()
        self.assertEqual(result.stdout.strip(), NO_CHANGE_REPORT)

    def test_no_delivered_hooks_means_no_matcher(self):
        self.write_settings({})
        self.run_refresh()
        settings = self.read_settings()
        self.assertEqual(settings["env"][AGENT_TEAMS_FLAG], AGENT_TEAMS_ENABLED)
        self.assertNotIn("hooks", settings)

    def test_project_overridden_flag_not_clobbered(self):
        self.write_settings({"env": {AGENT_TEAMS_FLAG: PROJECT_OVERRIDDEN_FLAG}})
        self.run_refresh()
        self.assertEqual(
            self.read_settings()["env"][AGENT_TEAMS_FLAG], PROJECT_OVERRIDDEN_FLAG
        )

    def test_partial_multi_hook_entry_appends_only_missing_hooks(self):
        # Appending the whole two-hook entry would register the first hook
        # twice, and it would run twice per tool call.
        self.deliver_hooks()
        template = self.root / "template.json"
        template.write_text(
            json.dumps(
                {
                    "hooks": {
                        PRE_TOOL_USE: [
                            hook_entry(
                                "Bash", "handoff-allow.py", "handoff-log-guard.py"
                            )
                        ]
                    }
                }
            )
            + "\n",
            encoding="utf-8",
        )
        self.write_settings(
            {"hooks": {PRE_TOOL_USE: [hook_entry("Bash", "handoff-allow.py")]}}
        )
        result = self.run_refresh(template)
        self.assertEqual(result.returncode, 0)
        pairs = registered_pairs(self.read_settings())
        self.assertEqual(pairs.count(("Bash", "handoff-allow.py")), 1)
        self.assertEqual(pairs.count(("Bash", "handoff-log-guard.py")), 1)

    def test_legacy_sh_matcher_is_kept_and_the_py_hook_still_registers(self):
        # Ensure-present never removes: the stale matcher lingers inert while
        # the delivered hook still gains its own registration.
        self.deliver_hooks()
        legacy_entry = {
            "matcher": "Bash",
            "hooks": [
                {"type": "command", "command": hook_command(LEGACY_SH_HOOK, "bash")}
            ],
        }
        self.write_settings({"hooks": {PRE_TOOL_USE: [legacy_entry]}})
        self.run_refresh()
        pairs = set(registered_pairs(self.read_settings()))
        self.assertIn(("Bash", LEGACY_SH_HOOK), pairs)
        self.assertEqual(pairs - {("Bash", LEGACY_SH_HOOK)}, EXPECTED_PAIRS)

    def test_unparseable_target_skipped_gracefully(self):
        self.settings.write_text("{ not json", encoding="utf-8")
        result = self.run_refresh()
        self.assertEqual(result.returncode, 0)
        self.assertIn("skipped", result.stdout)

    def test_a_project_entry_of_another_shape_is_kept_and_the_hooks_register(self):
        self.deliver_hooks()
        shapes = (
            {"matcher": ["Bash"], "hooks": [{"command": hook_command(HOOKS[1])}]},
            {"matcher": "Bash", "hooks": 5},
            {"matcher": "Bash", "hooks": [{"command": 5}]},
        )
        for shape in shapes:
            with self.subTest(shape=shape):
                self.write_settings({"hooks": {PRE_TOOL_USE: [shape]}})
                result = self.run_refresh()
                self.assertEqual(result.returncode, 0, result.stderr)
                entries = self.read_settings()["hooks"][PRE_TOOL_USE]
                self.assertEqual(entries[0], shape)
                registered = {
                    (entry["matcher"], hook["command"].rsplit("/", 1)[-1].rstrip('"'))
                    for entry in entries[1:]
                    for hook in entry["hooks"]
                }
                self.assertEqual(registered, EXPECTED_PAIRS)

    def test_a_target_that_is_not_utf8_is_skipped_unwritten(self):
        latin1 = '{"description": "Pr\u00fcfung"}'.encode("latin-1")
        self.settings.write_bytes(latin1)
        result = self.run_refresh()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipped", result.stdout)
        self.assertEqual(self.settings.read_bytes(), latin1)

    def test_a_non_ascii_project_value_stays_as_written(self):
        self.deliver_hooks()
        self.settings.write_text('{"description": "Pr\u00fcfung"}\n', encoding="utf-8")
        self.run_refresh()
        self.assertIn("Pr\u00fcfung", self.settings.read_text(encoding="utf-8"))

    def test_an_escaped_lone_surrogate_is_written_back_escaped(self):
        self.deliver_hooks()
        self.settings.write_text('{"description": "\\ud800"}\n', encoding="utf-8")
        result = self.run_refresh()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("\\ud800", self.settings.read_text(encoding="utf-8"))
        self.assertIn(AGENT_TEAMS_FLAG, self.read_settings()["env"])

    def test_missing_target_created_with_harness_keys(self):
        self.deliver_hooks()
        result = self.run_refresh()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(set(registered_pairs(self.read_settings())), EXPECTED_PAIRS)


class ByteOrderMark(unittest.TestCase):
    def test_a_file_that_opens_with_the_mark_gains_the_keys_and_keeps_the_mark(self):
        settings = a_folder(self) / "settings.json"
        settings.write_bytes(codecs.BOM_UTF8 + b"{}\n")

        with contextlib.redirect_stdout(None):
            refresh_settings.main(
                ["", str(settings), str(_TEMPLATE), str(settings.parent)]
            )

        held = settings.read_bytes()
        self.assertTrue(held.startswith(codecs.BOM_UTF8))
        self.assertIn(AGENT_TEAMS_FLAG, json.loads(held.decode("utf-8-sig"))["env"])


class OneRootRule(unittest.TestCase):
    def test_the_doctor_carries_the_same_project_root_pattern(self):
        refresh = load("refresh_settings", "refresh-settings.py")
        doctor = load("harness_doctor", "core/scripts/agent-team/doctor.py")

        self.assertEqual(refresh.AT_PROJECT_ROOT, doctor._AT_PROJECT_ROOT)


if __name__ == "__main__":
    unittest.main()
