#!/usr/bin/env python3
"""Pin the scaffold contract of init.py: create once, fill without leaks, honor the declared layout."""

import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from _loader import ROOT, load

_INIT = ROOT / "init.py"

init_mod = load("init_mod", "init.py")
# The doctor imports the project rule from the folder it sits in.
sys.path.insert(0, str(ROOT / "core" / "scripts" / "agent-team"))
doctor = load("doctor", "core/scripts/agent-team/doctor.py")

SOME_PROJECT_NAME = "Widget"
SOME_DESCRIPTION = "A demo service"
HARNESS_STAMP = r"^<!-- harness: \d{4}-\d{2}-\d{2} -->$"
EXECUTABLE_MODE = 0o755
UNKNOWN_TOOL = "copilott"
UNKNOWN_CHANNEL = "floppy"
SLUGS_OUTSIDE_REGISTRY = ("java", "", "..", "../core", "/etc")
LEGACY_LAYOUT = 'test_name_pattern = "^Test"\n'
LEDGER_IGNORE = ".scratch/"
A_RUNTIME_IGNORE = "scripts/agent-team/*"
RUNTIME_SKILLS_IGNORE = ".claude/skills/*"
LOCAL_FILE_IGNORES = (".claude/worktrees/", "__pycache__/", ".DS_Store")
MANAGED_CHAPTER = "## Agent Usage (Mandatory)"
REALIZATION_HEADING = "## Language Realization"
REALIZATION_SLOT_COMMENT = "<!-- How this project implements"
A_FILLED_CHAPTER_MIN_CHARS = 100
VIBE_CONFIG = ".vibe/config.toml"
VIBE_HOOKS = ".vibe/hooks.toml"
CODEX_CONFIG = ".codex/config.toml"
CODEX_HOOKS = ".codex/hooks.json"
SKILLS_FOLDERS = (".agents/skills", ".claude/skills")
HARNESS_TABLE_SPELLINGS = (
    '  [harness]\n  channel = "copy"\n',
    '[ harness ]\nchannel = "copy"\n',
    'harness = { channel = "copy" }\n',
    'harness.channel = "copy"\n',
)
ENGINE_PREFIX = "python3 scripts/agent-team/"
A_PROJECT_EDIT = "# kept by the project\n"
AN_ENGINE = "scripts/agent-team/handoff.py"
AN_OWN_AGENT = ".claude/agents/mine.md"
CRLF_LAYOUT = b'test_name_pattern = "^Test"\r\n'
CRLF_GITIGNORE = b"build/\r\n"
UNLOADABLE_GIT_MODULE = "init: gitcall.py could not be loaded"
SCAFFOLDED_FILES = (
    "AGENTS.md",
    "docs/prd.md",
    "docs/system-design.md",
    "docs/adr/README.md",
    "scripts/layout.toml",
    ".claude/settings.json",
)


def token(name):
    # Assembled at runtime: a literal token in this file would trip the
    # battery's placeholder gate, which allows tokens only in templates.
    return "{{" + name + "}}"


def init_result(target, stack, *, tools="", channel=""):
    return subprocess.run(
        [
            sys.executable,
            str(_INIT),
            stack,
            str(target),
            SOME_PROJECT_NAME,
            SOME_DESCRIPTION,
            "",
            tools,
            channel,
        ],
        capture_output=True,
        text=True,
        check=False,
    )


def run_init(target, stack, *, tools="", channel=""):
    result = init_result(target, stack, tools=tools, channel=channel)
    if result.returncode != 0:
        raise AssertionError(f"init failed: {result.stderr}")
    return result


class Scaffold(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.target = Path(td.name)

    def read(self, rel):
        return (self.target / rel).read_text(encoding="utf-8")

    def write_layout(self, text):
        (self.target / "scripts").mkdir()
        (self.target / "scripts/layout.toml").write_text(text, encoding="utf-8")

    def track(self, *rels, target=None):
        """Write each file and add the whole folder to a new git repository."""
        target = target or self.target
        for rel in rels:
            (target / rel).parent.mkdir(parents=True, exist_ok=True)
            (target / rel).write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(target)], check=True)
        subprocess.run(["git", "-C", str(target), "add", "-A"], check=True)

    def test_shipped_backlog_skeleton_is_unbound(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "backlog_engine", ROOT / "core" / "scripts" / "agent-team" / "backlog.py"
        )
        assert spec is not None and spec.loader is not None
        engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(engine)
        skeleton = ROOT / "init" / "core" / "scripts" / "backlog.sh"
        mode, items = engine.board_items(skeleton, self.target)
        self.assertEqual((mode, items), ("unbound", []))

    def test_a_maven_project_is_told_that_its_build_is_not_bound(self):
        (self.target / "pom.xml").touch()
        result = run_init(self.target, "java-spring-boot")
        self.assertIn("this project builds with Maven", result.stdout)
        (self.target / "build.gradle").touch()
        result = run_init(self.target, "java-spring-boot")
        self.assertNotIn("Maven", result.stdout)

    def test_a_chapter_the_project_wrote_under_a_managed_heading_is_kept_and_named(
        self,
    ):
        (self.target / "AGENTS.md").write_text(
            "# Probe\n\n## Writing Standards\n\nOur own house rules.\n\n"
            "## Build\n\nmake\n",
            encoding="utf-8",
        )
        result = run_init(self.target, "generic")
        lines = self.read("AGENTS.md").splitlines()
        kept = lines.index("## Writing Standards (project)")
        self.assertLess(lines.index("## Writing Standards"), kept)
        self.assertEqual(lines[kept + 2], "Our own house rules.")
        self.assertLess(kept, lines.index("## Build"))
        self.assertIn("AGENTS.md existed", result.stdout)
        self.assertIn("## Writing Standards (project)", result.stdout)

    def test_a_kept_chapter_is_named_by_a_run_that_stops_in_a_later_step(self):
        (self.target / "AGENTS.md").write_text(
            "# Probe\n\n## Writing Standards\n\nOur own house rules.\n",
            encoding="utf-8",
        )
        with tempfile.TemporaryDirectory() as outside:
            (self.target / "docs").symlink_to(outside)
            result = init_result(self.target, "generic")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("init: stopped", result.stderr)
        self.assertIn("## Writing Standards (project)", self.read("AGENTS.md"))
        self.assertIn("## Writing Standards (project)", result.stdout)

    def test_a_second_run_keeps_no_second_copy_of_a_kept_chapter(self):
        (self.target / "AGENTS.md").write_text(
            "# Probe\n\n## Writing Standards\n\nOur own house rules.\n",
            encoding="utf-8",
        )
        run_init(self.target, "generic")
        once = self.read("AGENTS.md")
        result = run_init(self.target, "generic")
        self.assertEqual(self.read("AGENTS.md"), once)
        self.assertNotIn("AGENTS.md existed", result.stdout)

    def test_a_greenfield_scaffold_keeps_no_chapter(self):
        result = run_init(self.target, "generic")
        self.assertNotIn("(project)", self.read("AGENTS.md"))
        self.assertNotIn("AGENTS.md existed", result.stdout)

    def test_greenfield_scaffold_fills_placeholders(self):
        result = run_init(self.target, "go")
        self.assertIn("created, 0 pre-existing kept", result.stdout)
        rules_file = self.read("AGENTS.md")
        self.assertIn(SOME_PROJECT_NAME, rules_file)
        self.assertIn(SOME_DESCRIPTION, rules_file)
        for rel in SCAFFOLDED_FILES:
            self.assertTrue((self.target / rel).is_file(), rel)
            self.assertNotIn("{{", self.read(rel), rel)

    def test_fill_reports_unmapped_tokens_and_ignores_fill_marker(self):
        unmapped = "HARNESS_DATE"
        p = self.target / "doc.md"
        p.write_text(
            f"{token('PROJECT_NAME')} {token(unmapped)} {token('FILL')}\n",
            encoding="utf-8",
        )
        with init_mod.write_guard.write_scope(self.target):
            leaks = init_mod.fill(p, {"PROJECT_NAME": SOME_PROJECT_NAME})
        self.assertEqual(leaks, [unmapped])
        self.assertIn(SOME_PROJECT_NAME, self.read("doc.md"))

    def test_fill_preserves_the_executable_bit(self):
        p = self.target / "stack.sh"
        p.write_text(
            f"#!/usr/bin/env bash\n# {token('PROJECT_NAME')}\n", encoding="utf-8"
        )
        p.chmod(EXECUTABLE_MODE)
        with init_mod.write_guard.write_scope(self.target):
            init_mod.fill(p, {"PROJECT_NAME": SOME_PROJECT_NAME})
        self.assertEqual(p.stat().st_mode & 0o777, EXECUTABLE_MODE)

    @unittest.skipIf(os.geteuid() == 0, "root writes through chmod 555")
    def test_a_refused_write_stops_with_one_line_and_no_traceback(self):
        protected = self.target / ".claude"
        protected.mkdir()
        protected.chmod(0o555)
        self.addCleanup(protected.chmod, 0o755)

        result = init_result(self.target, "generic")

        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("init: stopped", result.stderr)

    def test_a_folder_linked_out_of_the_project_stops_with_one_line_and_no_traceback(
        self,
    ):
        with tempfile.TemporaryDirectory() as outside:
            (self.target / ".claude").symlink_to(outside)

            result = init_result(self.target, "generic")

            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("init: stopped", result.stderr)
            self.assertEqual(list(Path(outside).iterdir()), [])

    def test_unknown_stack_fails_loud_and_scaffolds_nothing(self):
        # "", "..", and an absolute slug are the pathlib traps membership
        # must also reject.
        for slug in SLUGS_OUTSIDE_REGISTRY:
            with self.subTest(slug=slug), tempfile.TemporaryDirectory() as td:
                target = Path(td)
                result = init_result(target, slug)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("unknown stack", result.stderr)
                self.assertIn("java-spring-boot", result.stderr)
                self.assertFalse((target / "AGENTS.md").exists())

    def test_unknown_tool_fails_loud_and_scaffolds_nothing(self):
        result = init_result(self.target, "go", tools=f"claude, {UNKNOWN_TOOL}")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(UNKNOWN_TOOL, result.stderr)
        self.assertIn("Name only these tools:", result.stderr)
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_a_legacy_rules_file_keeps_init_from_scaffolding_a_second(self):
        (self.target / "CLAUDE.md").write_text("# mine\n", encoding="utf-8")
        run_init(self.target, "go")
        self.assertFalse((self.target / "AGENTS.md").exists())
        self.assertEqual(self.read("CLAUDE.md"), "# mine\n")

    def test_an_import_stub_is_no_rules_file_so_the_skeleton_still_lands(self):
        (self.target / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
        run_init(self.target, "go")
        self.assertTrue((self.target / "AGENTS.md").is_file())
        self.assertEqual(self.read("CLAUDE.md"), "@AGENTS.md\n")

    def test_a_legacy_rules_file_under_the_claude_directory_stands_in_too(self):
        (self.target / ".claude").mkdir()
        (self.target / ".claude/CLAUDE.md").write_text("# mine\n", encoding="utf-8")
        run_init(self.target, "go")
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_rerun_never_overwrites(self):
        run_init(self.target, "go")
        (self.target / "AGENTS.md").write_text("# mine\n", encoding="utf-8")
        result = run_init(self.target, "go")
        self.assertEqual(self.read("AGENTS.md"), "# mine\n")
        self.assertIn("0 created", result.stdout)

    def test_fresh_layout_normalized_to_requested_channel_and_tools(self):
        run_init(self.target, "generic", tools="claude, opencode", channel="manifest")
        layout = self.read("scripts/layout.toml")
        self.assertIn('channel = "manifest"', layout)
        self.assertIn('tools = ["claude", "opencode"]', layout)

    def test_the_vibe_config_lands_only_for_a_project_that_carries_vibe(self):
        run_init(self.target, "generic", tools="claude, opencode")
        self.assertFalse((self.target / VIBE_CONFIG).exists())
        self.assertFalse((self.target / VIBE_HOOKS).exists())

    def test_the_vibe_config_pre_approves_the_engine_and_names_no_skills_folder(self):
        # Vibe reads .agents/skills itself: an entry would be flagged.
        run_init(self.target, "generic", tools="claude, vibe")
        config = tomllib.loads(self.read(VIBE_CONFIG))
        self.assertNotIn("skill_paths", config)
        self.assertEqual(doctor._vibe_skill_paths_results(config), [])
        self.assertEqual(doctor._vibe_allowlist_result(config).status, doctor.PASS)

    def test_the_vibe_config_pre_approves_only_engines_the_harness_ships(self):
        run_init(self.target, "generic", tools="claude, vibe")
        allowlist = tomllib.loads(self.read(VIBE_CONFIG))["tools"]["bash"]["allowlist"]
        engines = [
            e.removeprefix(ENGINE_PREFIX)
            for e in allowlist
            if e.startswith(ENGINE_PREFIX)
        ]
        self.assertEqual(engines, ["handoff.py", "grading.py", "changeset.py"])
        for engine in engines:
            self.assertTrue(
                (ROOT / "core/scripts/agent-team" / engine).is_file(), engine
            )

    def test_the_vibe_hooks_file_runs_a_shipped_hook_at_each_registered_event(self):
        run_init(self.target, "generic", tools="claude, vibe")
        hooks = tomllib.loads(self.read(VIBE_HOOKS))["hooks"]
        events = [(hook["type"], hook.get("match")) for hook in hooks]
        self.assertEqual(
            events,
            [
                ("post_agent", "main"),
                ("pre_tool", "agents_send_message"),
                ("session_start", None),
                ("pre_tool", "agents_spawn"),
            ],
        )
        for hook in hooks:
            # A command names one script path, however often it repeats it.
            scripts = {
                word.rstrip("';")
                for word in hook["command"].split()
                if word.endswith((".py", ".py'", ".py;"))
            }
            self.assertEqual(len(scripts), 1, hook["command"])
            (script,) = scripts
            self.assertIn(f"python3 {script}", hook["command"])
            self.assertTrue((ROOT / "core" / script).is_file(), script)
            # A fail-open hook passes when its script is absent; the strict
            # guard runs it unchecked, so an absent script denies.
            self.assertEqual("test -f" in hook["command"], not hook.get("strict"))

    def test_the_codex_files_land_only_for_a_project_that_carries_codex(self):
        run_init(self.target, "generic", tools="claude, vibe")
        for rel in (CODEX_CONFIG, CODEX_HOOKS):
            self.assertFalse((self.target / rel).exists(), rel)

    def test_the_scaffolded_codex_files_satisfy_the_doctor(self):
        run_init(self.target, "generic", tools="claude, codex")
        events = json.loads(self.read(CODEX_HOOKS))["hooks"]
        for guard in doctor.CODEX_GUARDS:
            with self.subTest(guard=guard.exposure):
                self.assertTrue(doctor._registers_codex_guard(events, guard))
        self.assertEqual(doctor._codex_agent_cap_results(self.target), [])

    def test_the_codex_config_sets_the_agent_cap_and_nothing_else(self):
        run_init(self.target, "generic", tools="claude, codex")
        config = tomllib.loads(self.read(CODEX_CONFIG))
        self.assertEqual(list(config), ["agents"])
        self.assertEqual(list(config["agents"]), ["max_concurrent_threads_per_session"])

    def test_the_codex_hooks_file_runs_a_shipped_hook_at_each_registered_event(self):
        run_init(self.target, "generic", tools="claude, codex")
        events = json.loads(self.read(CODEX_HOOKS))["hooks"]
        registered = [
            (event, group.get("matcher"), len(group["hooks"]))
            for event, groups in events.items()
            for group in groups
        ]
        self.assertEqual(
            registered,
            [
                ("SessionStart", None, 1),
                (
                    "PreToolUse",
                    "collaborationspawn_agent|multi_agent_v1spawn_agent|spawn_agent",
                    1,
                ),
                ("PreToolUse", "apply_patch", 2),
                ("PreToolUse", "Bash", 1),
                ("Stop", None, 1),
            ],
        )
        commands = [
            (group.get("matcher"), hook["command"])
            for groups in events.values()
            for group in groups
            for hook in group["hooks"]
        ]
        for matcher, command in commands:
            (script,) = set(re.findall(r"/(\.[a-z]+/hooks/[a-z_-]+\.py)", command))
            self.assertTrue((ROOT / "core" / script).is_file(), script)
            # Only the spawn guard's command refuses; every other entry
            # passes whatever fails.
            self.assertEqual("exit 2" in command, "spawn_agent" in (matcher or ""))
            self.assertEqual("exit 0" in command, "spawn_agent" not in (matcher or ""))

    def test_the_scaffold_places_no_skills_folder_and_no_link(self):
        # The skills are the installer's; init once placed a link for Codex.
        for tools in ("claude", "claude, codex", "codex", "vibe, codex"):
            with self.subTest(tools=tools):
                target = Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, target)
                run_init(target, "generic", tools=tools)
                for folder in SKILLS_FOLDERS:
                    self.assertFalse((target / folder).exists(), folder)
                    self.assertFalse((target / folder).is_symlink(), folder)

    def test_a_tool_list_is_taken_as_named_with_or_without_claude(self):
        # claude was forced into every list, so no project could do without.
        for tools, written in (
            ("codex", '["codex"]'),
            ("vibe, codex", '["vibe", "codex"]'),
            ("claude, vibe", '["claude", "vibe"]'),
            ("", '["claude"]'),
        ):
            with self.subTest(tools=tools):
                target = Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, target)
                run_init(target, "generic", tools=tools)
                layout = (target / "scripts/layout.toml").read_text(encoding="utf-8")
                self.assertIn(f"tools = {written}", layout)

    def test_the_marketplace_channel_scaffolds_no_codex_file(self):
        run_init(self.target, "generic", tools="claude,codex", channel="marketplace")
        for rel in (CODEX_CONFIG, CODEX_HOOKS):
            self.assertFalse((self.target / rel).exists(), rel)

    def test_an_omitted_tool_list_scaffolds_claude_alone(self):
        run_init(self.target, "generic")
        self.assertIn('tools = ["claude"]', self.read("scripts/layout.toml"))
        self.assertFalse((self.target / VIBE_CONFIG).exists())

    def test_an_explicit_list_lands_whole_in_any_combination(self):
        run_init(self.target, "generic", tools="claude,vibe,copilot")
        self.assertIn(
            'tools = ["claude", "vibe", "copilot"]', self.read("scripts/layout.toml")
        )
        self.assertTrue((self.target / VIBE_CONFIG).is_file())

    def test_a_project_edited_vibe_config_is_never_overwritten(self):
        run_init(self.target, "generic", tools="claude, vibe")
        (self.target / VIBE_CONFIG).write_text(A_PROJECT_EDIT, encoding="utf-8")
        run_init(self.target, "generic", tools="claude, vibe")
        self.assertEqual(self.read(VIBE_CONFIG), A_PROJECT_EDIT)

    def test_a_declared_tool_list_without_vibe_keeps_the_config_out_on_a_rerun(self):
        run_init(self.target, "generic", tools="claude")
        run_init(self.target, "generic")
        self.assertFalse((self.target / VIBE_CONFIG).exists())

    def test_a_kept_harness_table_without_tools_follows_the_surfaces_on_disk(self):
        self.write_layout('[harness]\nchannel = "copy"\n')
        (self.target / ".opencode/agents").mkdir(parents=True)
        run_init(self.target, "generic")
        self.assertFalse((self.target / VIBE_CONFIG).exists())
        (self.target / ".vibe/agents").mkdir(parents=True)
        run_init(self.target, "generic")
        self.assertTrue((self.target / VIBE_CONFIG).is_file())

    def test_the_marketplace_channel_scaffolds_no_vibe_config(self):
        run_init(self.target, "generic", channel="marketplace")
        self.assertFalse((self.target / VIBE_CONFIG).exists())

    def test_a_named_list_a_declared_list_overrides_fails_before_any_write(self):
        self.write_layout(
            '[harness]\nchannel = "copy"\ntools = ["claude", "opencode"]\n'
        )
        result = init_result(self.target, "generic", tools="claude,vibe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already declares tools = [claude, opencode]", result.stderr)
        self.assertIn("[claude, vibe]", result.stderr)
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_a_named_list_the_surfaces_on_disk_override_fails_the_same_way(self):
        self.write_layout('[harness]\nchannel = "copy"\n')
        result = init_result(self.target, "generic", tools="claude,vibe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("without a tools list", result.stderr)
        self.assertFalse((self.target / "AGENTS.md").exists())

    def test_the_summary_prints_the_tools_in_force_not_the_default(self):
        self.write_layout(
            '[harness]\nchannel = "copy"\ntools = ["claude", "opencode"]\n'
        )
        result = run_init(self.target, "generic")
        self.assertIn('tools=["claude", "opencode"]', result.stdout)

    def test_a_harness_table_in_any_spelling_never_gains_a_second_one(self):
        for spelling in HARNESS_TABLE_SPELLINGS:
            with self.subTest(spelling=spelling), tempfile.TemporaryDirectory() as td:
                target = Path(td)
                (target / "scripts").mkdir()
                layout = target / "scripts/layout.toml"
                layout.write_text(spelling, encoding="utf-8")
                result = run_init(target, "generic")
                self.assertIn("harness-table-injected=0", result.stdout)
                self.assertEqual(layout.read_text(encoding="utf-8"), spelling)

    def test_legacy_layout_gains_harness_table_additively(self):
        self.write_layout(LEGACY_LAYOUT)
        result = run_init(self.target, "go", channel="manifest")
        self.assertIn("harness-table-injected=1", result.stdout)
        layout = self.read("scripts/layout.toml")
        self.assertTrue(layout.startswith(LEGACY_LAYOUT))
        self.assertIn("[harness]", layout)
        self.assertIn('channel = "manifest"', layout)

    def test_project_files_with_crlf_endings_keep_them_on_every_line(self):
        (self.target / "scripts").mkdir()
        files = {"scripts/layout.toml": CRLF_LAYOUT, ".gitignore": CRLF_GITIGNORE}
        for rel, held in files.items():
            (self.target / rel).write_bytes(held)

        run_init(self.target, "go", channel="manifest")

        for rel, held in files.items():
            with self.subTest(rel):
                after = (self.target / rel).read_bytes()
                self.assertGreater(len(after), len(held))
                self.assertEqual(after.count(b"\n"), after.count(b"\r\n"))

    def test_marketplace_settings_carry_no_project_hook_matchers(self):
        # The plugin registers its hooks via its own hooks.json; a project-side
        # matcher would name a script that never exists on disk there.
        run_init(self.target, "go", channel="marketplace")
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertNotIn("hooks", settings)
        self.assertIn("env", settings)

    def test_settings_a_plugin_install_wrote_gain_the_skeleton_keys(self):
        installed = {
            "extraKnownMarketplaces": {
                "agent-team": {"source": {"ref": "marketplace"}}
            },
            "enabledPlugins": {"agent-team-go@agent-team": True},
        }
        path = self.target / ".claude/settings.json"
        path.parent.mkdir()
        path.write_text(json.dumps(installed), encoding="utf-8")
        run_init(self.target, "go", channel="marketplace")
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings, settings | installed)
        self.assertEqual(set(settings) - set(installed), {"env", "permissions"})

    def test_settings_with_a_key_of_the_project_are_kept_as_written(self):
        for text in (
            '{"enabledPlugins": {}, "permissions": {"allow": []}}',
            "{}",
            "[]",
            "not json",
        ):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / ".claude/settings.json"
                path.parent.mkdir()
                path.write_text(text, encoding="utf-8")
                run_init(Path(tmp), "go", channel="marketplace")
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_settings_behind_a_link_out_of_the_project_are_kept_as_written(self):
        text = '{"enabledPlugins": {}}'
        with tempfile.TemporaryDirectory() as outside:
            (Path(outside) / "settings.json").write_text(text, encoding="utf-8")
            (self.target / ".claude").symlink_to(outside)
            run_init(self.target, "go", channel="marketplace")
            self.assertEqual(self.read(".claude/settings.json"), text)

    def test_copy_settings_keep_the_hook_matchers(self):
        run_init(self.target, "go")
        self.assertIn(
            ".claude/hooks/handoff-allow.py",
            self.read(".claude/settings.json"),
        )

    def test_conflicting_channel_argument_fails_loud(self):
        run_init(self.target, "generic", channel="copy")
        (self.target / "docs/prd.md").unlink()
        result = init_result(self.target, "generic", channel="marketplace")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("init keeps a declared channel", result.stderr)
        self.assertFalse((self.target / "docs/prd.md").exists())
        self.assertIn('channel = "copy"', self.read("scripts/layout.toml"))

    def test_rerun_adopts_declared_channel_in_summary_and_gitignore(self):
        run_init(self.target, "generic", channel="manifest")
        (self.target / ".gitignore").unlink()
        result = run_init(self.target, "generic")
        self.assertIn("channel=manifest", result.stdout)
        self.assertIn(RUNTIME_SKILLS_IGNORE, self.read(".gitignore"))

    def test_invalid_declared_channel_fails_loud(self):
        run_init(self.target, "generic")
        layout = self.target / "scripts/layout.toml"
        layout.write_text(
            layout.read_text(encoding="utf-8").replace(
                'channel = "copy"', f'channel = "{UNKNOWN_CHANNEL}"'
            ),
            encoding="utf-8",
        )
        result = init_result(self.target, "generic")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(UNKNOWN_CHANNEL, result.stderr)

    def test_declared_unknown_tool_fails_loud_before_writes(self):
        self.write_layout(f'[harness]\ntools = ["claude", "{UNKNOWN_TOOL}"]\n')
        result = init_result(self.target, "go")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"unknown tool(s) {UNKNOWN_TOOL}", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((self.target / "AGENTS.md").exists())

    @unittest.skipIf(os.geteuid() == 0, "root reads through chmod 000")
    def test_unreadable_layout_reports_one_clean_line(self):
        self.write_layout('[harness]\nchannel = "copy"\n')
        lt = self.target / "scripts/layout.toml"
        lt.chmod(0o000)
        try:
            result = init_result(self.target, "go")
        finally:
            lt.chmod(0o644)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scripts/layout.toml could not be read", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_gitignore_copy_channel_ignores_the_ledger_and_local_files(self):
        run_init(self.target, "go")
        gitignore = self.read(".gitignore")
        for line in (LEDGER_IGNORE, *LOCAL_FILE_IGNORES):
            self.assertIn(line, gitignore.splitlines())
        self.assertNotIn(RUNTIME_SKILLS_IGNORE, gitignore)

    def test_gitignore_copy_channel_never_repeats_a_line_the_project_holds(self):
        (self.target / ".gitignore").write_text("# OS\n.DS_Store\n", encoding="utf-8")
        run_init(self.target, "go")
        first = self.read(".gitignore")
        self.assertEqual(first.splitlines().count(".DS_Store"), 1)
        self.assertIn(".claude/worktrees/", first.splitlines())
        run_init(self.target, "go")
        self.assertEqual(self.read(".gitignore"), first)

    def test_gitignore_manifest_channel_carries_the_local_files(self):
        run_init(self.target, "go", channel="manifest")
        lines = self.read(".gitignore").splitlines()
        for line in LOCAL_FILE_IGNORES:
            self.assertIn(line, lines)

    def test_gitignore_manifest_channel_appends_runtime_block_once(self):
        run_init(self.target, "go", channel="manifest")
        first = self.read(".gitignore")
        self.assertIn(A_RUNTIME_IGNORE, first.splitlines())
        run_init(self.target, "go", channel="manifest")
        self.assertEqual(self.read(".gitignore"), first)

    def test_refresh_then_init_shares_one_gitignore_sentinel(self):
        # A detection-token mismatch between the two writers would append
        # the whole runtime block a second time.
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "refresh-gitignore.py"),
                str(self.target / ".gitignore"),
                str(ROOT / "init/core/gitignore-runtime.txt"),
                "manifest",
            ],
            check=True,
            capture_output=True,
        )
        run_init(self.target, "go", tools="claude", channel="manifest")
        lines = self.read(".gitignore").splitlines()
        self.assertEqual(lines.count(LEDGER_IGNORE), 1)
        self.assertEqual(lines.count(A_RUNTIME_IGNORE), 1)

    def test_tracked_runtime_reports_untrack_note(self):
        self.track(".claude/skills/tdd-workflow/SKILL.md", AN_ENGINE)
        result = run_init(self.target, "go", channel="manifest")
        self.assertIn("tracked-runtime-file(s)-need-untracking", result.stdout)
        self.assertIn("git", result.stderr)
        self.assertIn("rm -r --cached --ignore-unmatch", result.stderr)

    def test_a_project_with_no_tracked_engine_is_told_its_tracked_files_by_name(self):
        # The plugin's setup made the engine folder, which git ignores.
        self.track(AN_OWN_AGENT)
        (self.target / "scripts/agent-team").mkdir(parents=True)

        said = run_init(self.target, "go", channel="manifest").stderr

        self.assertIn(f"init left them tracked: {AN_OWN_AGENT}.", said)
        self.assertIn("or list the project's own in [harness] extensions", said)
        self.assertNotIn("rm -r --cached", said)

    def test_the_untrack_command_quotes_a_declared_extension(self):
        extension = ".claude/skills/$(touch made)"
        self.write_layout(
            f"[harness]\nchannel = 'manifest'\nextensions = ['{extension}']\n"
        )
        self.track(".claude/skills/tdd-workflow/SKILL.md", AN_ENGINE)
        result = run_init(self.target, "go", channel="manifest")
        command = next(
            line for line in result.stderr.splitlines() if "rm -r --cached" in line
        )
        words = shlex.split(command)
        self.assertEqual(words[:3], ["git", "-C", str(self.target)])
        self.assertIn(f":!{extension}", words)
        # Single quotes: a shell runs the substitution inside double quotes.
        self.assertIn(f"':!{extension}'", command)

    def test_the_untrack_command_names_no_folder_a_message_would_alter(self):
        target = self.target.parent / (self.target.name + "\u200bx")
        self.addCleanup(shutil.rmtree, target, ignore_errors=True)
        self.track(".claude/skills/tdd-workflow/SKILL.md", AN_ENGINE, target=target)
        result = run_init(target, "go", channel="manifest")
        lines = result.stderr.splitlines()
        command = next(line for line in lines if "rm -r --cached" in line)
        self.assertNotIn(" -C ", command)
        self.assertIn("Run it from inside the project folder.", lines)

    def test_a_tracked_local_file_is_not_named_as_runtime(self):
        (self.target / ".DS_Store").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(self.target)], check=True)
        subprocess.run(["git", "-C", str(self.target), "add", "-A"], check=True)
        result = run_init(self.target, "go", channel="manifest")
        self.assertNotIn("need-untracking", result.stdout)

    def test_invalid_channel_argument_fails(self):
        result = init_result(self.target, "go", channel=UNKNOWN_CHANNEL)
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown channel", result.stderr)

    def test_managed_chapters_are_filled(self):
        run_init(self.target, "go")
        rules_file = self.read("AGENTS.md")
        self.assertIn(MANAGED_CHAPTER, rules_file)
        agent_usage = rules_file.split(MANAGED_CHAPTER, 1)[1]
        body = agent_usage.split("\n## ", 1)[0]
        self.assertGreater(len(body.strip()), A_FILLED_CHAPTER_MIN_CHARS)

    def test_language_realization_filled_from_the_stack_fragment(self):
        run_init(self.target, "java-spring-boot")
        brief = self.read("docs/architecture-principles.md")
        fragment = (
            ROOT / "stacks/java-spring-boot" / init_mod.TEMPLATES_REL
        ) / "architecture-principles.realization.md"
        self.assertIn(REALIZATION_HEADING, brief)
        self.assertIn(fragment.read_text(encoding="utf-8").strip("\n"), brief)
        self.assertNotIn(REALIZATION_SLOT_COMMENT, brief)

    def test_language_realization_slot_kept_without_a_fragment(self):
        run_init(self.target, "go")
        brief = self.read("docs/architecture-principles.md")
        self.assertIn(REALIZATION_HEADING, brief)
        self.assertIn(REALIZATION_SLOT_COMMENT, brief)

    def test_realize_replaces_only_the_section_body(self):
        text = "# T\n\n## A\n\na\n\n## Language Realization\n\nold\n\n## B\n\nb\n"
        realized = init_mod.realize(text, "new\n")
        self.assertEqual(
            realized,
            "# T\n\n## A\n\na\n\n## Language Realization\n\nnew\n\n## B\n\nb\n",
        )

    def test_realize_returns_none_without_the_section(self):
        self.assertIsNone(init_mod.realize("# T\n\n## A\n\na\n", "new"))

    def test_a_fragment_without_a_slot_in_its_template_fails_loud(self):
        templates = self.target / "templates"
        stack_templates = self.target / "stack"
        templates.mkdir()
        stack_templates.mkdir()
        (templates / "prd.md").write_text("# P\n\n## Goals\n", encoding="utf-8")
        (stack_templates / "prd.realization.md").write_text("body\n", encoding="utf-8")
        dest = self.target / "prd.md"
        dest.write_text(
            (templates / "prd.md").read_text(encoding="utf-8"), encoding="utf-8"
        )
        plan = init_mod.Plan(
            request=init_mod.Request(
                "go", str(self.target), SOME_PROJECT_NAME, SOME_DESCRIPTION, "", "", ""
            ),
            target=self.target,
            channel="copy",
            templates=templates,
            stack_templates=stack_templates,
            toml_array='["claude"]',
            tools=("claude",),
            replacements={},
            layout=self.target / "scripts/layout.toml",
            layout_preexisting=False,
        )
        with self.assertRaises(init_mod.InitError) as raised:
            init_mod._fill_realization(plan, "prd.md", dest)
        self.assertIn(REALIZATION_HEADING, raised.exception.message)

    def test_a_rules_file_new_to_the_harness_gains_the_date(self):
        # An install that stops halfway is then no undated older one.
        (self.target / "AGENTS.md").write_text("# mine\n", encoding="utf-8")
        run_init(self.target, "go")
        lines = self.read("AGENTS.md").splitlines()
        self.assertRegex(lines[0], HARNESS_STAMP)
        self.assertEqual(lines[1:], ["# mine"])

    def test_a_kept_rules_file_keeps_the_date_of_its_release(self):
        run_init(self.target, "go")
        older = re.sub(
            r"2\d{3}-\d\d-\d\d", "2026-01-02", self.read("AGENTS.md"), count=1
        )
        (self.target / "AGENTS.md").write_text(older, encoding="utf-8")
        (self.target / "scripts/stack.sh").unlink()
        run_init(self.target, "go")
        self.assertEqual(self.read("AGENTS.md"), older)
        self.assertTrue((self.target / "scripts/stack.sh").is_file())

    def test_harness_date_stamped_on_line_one(self):
        run_init(self.target, "go")
        first_line = self.read("AGENTS.md").splitlines()[0]
        self.assertRegex(first_line, HARNESS_STAMP)


CORE = ROOT / "core"
THE_CODEX_GUARD = ".codex/hooks/codex_agent_guard.py"
THE_SHARED_GUARDS = (
    ".claude/hooks/handoff-log-guard.py",
    ".claude/hooks/intake-stop-guard.py",
)
A_SPAWN_WITHOUT_AN_AGENT = json.dumps(
    {"tool_name": "collaborationspawn_agent", "tool_input": {"task_name": "a"}}
)


class HostileNames(unittest.TestCase):
    """A folder name is the file system's text: it reaches a line as plain text."""

    A_FOLDER_NAME = "pro\x1b[31mject\u202e\nfake: a line of its own"

    def assert_plain(self, result):
        for stream in (result.stdout, result.stderr):
            self.assertNotIn("\x1b", stream)
            self.assertNotIn("\u202e", stream)
            self.assertNotIn("\nfake: a line of its own", stream)

    def test_a_scaffold_and_its_repeat_print_the_folder_as_plain_text(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / self.A_FOLDER_NAME
        target.mkdir()
        for _ in range(2):
            result = run_init(target, "generic")
            self.assertIn("pro[31mjectfake: a line of its own", result.stdout)
            self.assert_plain(result)

    def test_a_refusal_prints_the_folder_as_plain_text(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / self.A_FOLDER_NAME
        self.assert_plain(init_result(target, "generic"))
        target.mkdir()
        run_init(target, "generic", channel="copy")
        refused = init_result(target, "generic", channel="marketplace")
        self.assertNotEqual(refused.returncode, 0)
        self.assert_plain(refused)

    @unittest.skipIf(os.geteuid() == 0, "root writes through chmod 500")
    def test_a_refused_write_names_the_path_as_plain_text(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / self.A_FOLDER_NAME
        (target / "scripts").mkdir(parents=True)
        (target / "scripts").chmod(0o500)
        self.addCleanup((target / "scripts").chmod, 0o700)
        refused = init_result(target, "generic")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("init: stopped at ", refused.stderr)
        self.assert_plain(refused)


class CodexHookCommands(unittest.TestCase):
    """The command strings of the scaffolded hooks file, run as Codex runs them."""

    def setUp(self):
        git = shutil.which("git")
        if git is None or shutil.which("python3") is None:
            self.skipTest("git and python3 are needed to run the hook commands")
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.project = Path(td.name).resolve() / "project"
        self.below = self.project / "src"
        self.below.mkdir(parents=True)
        subprocess.run([git, "init", "-q"], cwd=self.project, check=True)
        events = json.loads(
            (ROOT / "init" / "core" / CODEX_HOOKS).read_text(encoding="utf-8")
        )["hooks"]
        self.commands = [
            (group.get("matcher", event), hook["command"])
            for event, groups in events.items()
            for group in groups
            for hook in group["hooks"]
        ]
        (self.spawn,) = [c for m, c in self.commands if "spawn_agent" in m]
        self.others = [c for m, c in self.commands if "spawn_agent" not in m]

    def install(self, *scripts):
        for script in scripts:
            placed = self.project / script
            placed.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(CORE / script, placed)

    def run_command(self, command, payload="{}", cwd=None, env=None):
        return subprocess.run(
            ["/bin/sh", "-c", command],
            input=payload,
            capture_output=True,
            text=True,
            cwd=cwd or self.below,
            env=env,
            timeout=60,
            check=False,
        )

    def assert_every_other_entry_passes(self, **run):
        for command in self.others:
            with self.subTest(command=command[-60:]):
                done = self.run_command(command, **run)
                self.assertEqual((done.returncode, done.stdout), (0, ""))

    def test_a_missing_guard_script_refuses_the_spawn_and_says_what_to_run(self):
        # The refusal used to be the interpreter's own "can't open file".
        done = self.run_command(self.spawn, A_SPAWN_WITHOUT_AN_AGENT)
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn(f"no file at {self.project / THE_CODEX_GUARD}", done.stderr)
        self.assertIn("the spawn was refused", done.stderr)
        self.assertIn("Run /materialize", done.stderr)
        self.assert_every_other_entry_passes()

    def test_a_folder_outside_a_repository_refuses_the_spawn_with_its_own_line(self):
        outside = self.project.parent / "no-repository"
        outside.mkdir()
        env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(outside.parent)}
        done = self.run_command(self.spawn, cwd=outside, env=env)
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("git found no repository", done.stderr)
        self.assert_every_other_entry_passes(cwd=outside, env=env)

    def test_a_missing_interpreter_refuses_the_spawn(self):
        # Exit 127 from the shell is no deny code: the spawn used to pass.
        self.install(THE_CODEX_GUARD, *THE_SHARED_GUARDS)
        tools = self.project.parent / "bin"
        tools.mkdir()
        (tools / "git").symlink_to(shutil.which("git"))
        env = {**os.environ, "PATH": str(tools)}
        done = self.run_command(self.spawn, A_SPAWN_WITHOUT_AN_AGENT, env=env)
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn("python3 did not run the guard", done.stderr)
        self.assert_every_other_entry_passes(env=env)

    def test_an_installed_guard_answers_from_a_folder_below_the_root(self):
        self.install(THE_CODEX_GUARD, *THE_SHARED_GUARDS)
        defined = self.project / ".codex/agents/test-reviewer.toml"
        defined.parent.mkdir(parents=True)
        defined.write_text('name = "test-reviewer"\n', encoding="utf-8")
        refused = self.run_command(self.spawn, A_SPAWN_WITHOUT_AN_AGENT)
        self.assertEqual((refused.returncode, refused.stderr), (0, ""))
        decision = json.loads(refused.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        named = json.dumps({"tool_input": {"agent_type": "test-reviewer"}})
        passed = self.run_command(self.spawn, named)
        self.assertEqual((passed.returncode, passed.stdout, passed.stderr), (0, "", ""))
        (session,) = [c for m, c in self.commands if m == "SessionStart"]
        self.assertIn("test-reviewer", self.run_command(session).stdout)


class GitModule(unittest.TestCase):
    """The scaffolder reads git through the engines' git module, in a clone and in a plugin."""

    def test_a_plugin_layout_loads_the_module_from_its_engine_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp).resolve()
            home = plugin / "_engine" / init_mod.ENGINE_DIR
            home.mkdir(parents=True)
            shutil.copy(ROOT / "core" / init_mod.ENGINE_DIR / init_mod.GIT_MODULE, home)
            with mock.patch.object(init_mod, "HERE", plugin):
                module = init_mod._gitcall()
            self.assertEqual(Path(module.__file__), home / init_mod.GIT_MODULE)

    def test_a_tree_without_the_module_is_refused_by_name(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(init_mod, "HERE", Path(tmp)),
            self.assertRaises(init_mod.InitError) as raised,
        ):
            init_mod._gitcall()
        self.assertIn(init_mod.GIT_MODULE, raised.exception.message)

    def test_a_target_outside_a_git_work_tree_gets_no_untrack_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_init(Path(tmp), "go", channel="manifest")
        self.assertNotIn("need-untracking", result.stdout)
        self.assertNotIn("git", result.stderr)

    def test_a_module_that_cannot_load_ends_in_one_line_and_a_failing_exit(self):
        refusal = init_mod.InitError(init_mod.FAILURE_EXIT, UNLOADABLE_GIT_MODULE)
        err = io.StringIO()
        with (
            tempfile.TemporaryDirectory() as tmp,
            mock.patch.object(init_mod, "_gitcall", side_effect=refusal),
            contextlib.redirect_stderr(err),
        ):
            argv = ["init.py", "go", tmp, SOME_PROJECT_NAME, SOME_DESCRIPTION]
            code = init_mod.main([*argv, "", "", "manifest"])
        self.assertEqual(code, init_mod.FAILURE_EXIT)
        self.assertEqual(err.getvalue(), UNLOADABLE_GIT_MODULE + "\n")


if __name__ == "__main__":
    unittest.main()
