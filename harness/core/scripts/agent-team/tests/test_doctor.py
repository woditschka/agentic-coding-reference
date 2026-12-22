#!/usr/bin/env python3
"""The doctor's checks, each driven over a materialized project tree."""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import unittest.mock
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import doctor

SCRIPTS = Path(__file__).resolve().parent.parent
MANIFEST = SCRIPTS / "doctor-expectations.toml"
# The templates sit in the skills folder the project's tools choose.
TEMPLATES = next(
    (
        folder
        for folder in (
            SCRIPTS.parents[1] / skills / "doctor/templates"
            for skills in doctor.SKILLS_FOLDERS
        )
        if folder.is_dir()
    ),
    SCRIPTS.parents[1] / doctor.SKILLS_FOLDERS[0] / "doctor/templates",
)
# The comparison module ships beside the hooks on every channel; the
# marketplace check loads the plugin's copy from the plugin's hooks folder.
COMPARISON = SCRIPTS.parents[1] / ".claude/hooks/engine_copies.py"


def setUpModule():
    # The marketplace channel ships the templates in the plugin cache, so the
    # suite skips there; every other channel materializes them, so their
    # absence is a broken tree. A tree with no readable layout is pre-init.
    if TEMPLATES.is_dir():
        return
    layout = SCRIPTS.parent / "layout.toml"
    try:
        channel = (
            tomllib.loads(layout.read_text(encoding="utf-8"))
            .get("harness", {})
            .get("channel", "copy")
        )
    except (OSError, tomllib.TOMLDecodeError):
        channel = None
    if channel is None or channel == "marketplace":
        raise unittest.SkipTest(
            "doctor templates not in this tree (plugin-delivered on the "
            "marketplace channel) — suite skipped"
        )
    raise RuntimeError(
        f"the doctor templates are missing on the '{channel}' channel — "
        "materialize the runtime (or the install is broken)"
    )


def manifest_value(*keys):
    """Read one value from the manifest, so a test never copies it."""
    node = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    for key in keys:
        node = node[key]
    return node


def manifest_file_entry(path):
    return next(entry for entry in manifest_value("file") if entry["path"] == path)


SPEC_VERSION = manifest_value("spec_version")
SYSTEM_DESIGN_CEILING = manifest_file_entry("docs/system-design.md")["max_words"]
SOME_OTHER_SPEC_VERSION = "9.9.9"
OVERSHOOT_WORDS = 1000
RAISED_CEILING = (SYSTEM_DESIGN_CEILING + OVERSHOOT_WORDS) * 2

STAMP_DATE = "2026-01-01"
NEWER_PLUGIN_DATE = "2026-02-02"
ANOTHER_REAL_DATE = "2026-06-26"
IMPOSSIBLE_SHAPED_DATE = "2026-13-99"
SOME_PROJECT_NAME = "sample"

TEMPLATE_TARGETS = {
    "prd.md": "docs/prd.md",
    "system-design.md": "docs/system-design.md",
    "ubiquitous-language.md": "docs/ubiquitous-language.md",
    "testing-principles.md": "docs/testing-principles.md",
    "architecture-principles.md": "docs/architecture-principles.md",
    "security-principles.md": "docs/security-principles.md",
    "adr-README.md": "docs/adr/README.md",
}

DEFAULT_TOOLS = ("claude", "copilot", "opencode", "vibe")
TOOLS_BEFORE_VIBE = ("claude", "copilot", "opencode")
FLOOR_REVIEWERS = (
    "code-quality-reviewer",
    "test-reviewer",
    "security-reviewer",
    "doc-reviewer",
)
REVIEWER_TOOL_DIRS = {
    "claude": ".claude/agents/{name}.md",
    "copilot": ".github/agents/{name}.agent.md",
    "opencode": ".opencode/agents/{name}.md",
    "vibe": ".vibe/agents/{name}.toml",
    "codex": ".codex/agents/{name}.toml",
}
VIBE_CONFIG = ".vibe/config.toml"
VIBE_HOOKS = ".vibe/hooks.toml"
A_HOOK_FILE_WITH_THE_STOP_GUARD_ALONE = """\
[[hooks]]
name = "stop-guard"
type = "post_agent"
match = "main"
command = "python3 .claude/hooks/intake-stop-guard.py"
"""
THE_MESSAGE_GUARD_ENTRY = """
[[hooks]]
name = "sendmessage-continue-only"
type = "pre_tool"
match = "agents_send_message"
strict = true
command = "python3 .claude/hooks/sendmessage-continue-only.py"
"""
THE_SPAWN_GUARD_ENTRY = """
[[hooks]]
name = "spawn-by-definition"
type = "pre_tool"
match = "agents_spawn"
strict = true
command = "python3 .vibe/hooks/vibe_spawn_guard.py"
"""
A_CONFORMING_VIBE_HOOK_FILE = (
    A_HOOK_FILE_WITH_THE_STOP_GUARD_ALONE
    + THE_MESSAGE_GUARD_ENTRY
    + THE_SPAWN_GUARD_ENTRY
)
VIBE_SKILLS_ENTRY = 'skill_paths = [".claude/skills"]\n'
VIBE_ALLOWLIST = (
    '[tools.bash]\nallowlist = ["cat", "python3 scripts/agent-team/handoff.py"]\n'
)
A_CONFORMING_VIBE_CONFIG = VIBE_ALLOWLIST
AN_ALIAS_VIBE_DOES_NOT_BUILD_IN = "some-preview-model"
A_BROADER_ALLOWLIST = '[tools.bash]\nallowlist = ["python3"]\n'
A_NARROWER_ALLOWLIST = (
    '[tools.bash]\nallowlist = ["python3 scripts/agent-team/handoff.py append"]\n'
)
A_FLOOR_REVIEWER = "security-reviewer"
EXTRA_REVIEWER = "perf-reviewer"
UNDECLARED_REVIEWER = "payment-reviewer"
MISNAMED_EXTRA = "perf"
UNKNOWN_TOOL = "cursor"
MALFORMED_TOOLS_VALUES = ('"claude"', "[1]")

HOOK_DIR = ".claude/hooks"
HOOK = "handoff-allow.py"
HOOK_SUBSTRING = "allow.py"
SHELL_HOOK = "project-guard.sh"
HOOK_TEST_SIBLING = "test_handoff_allow.py"
ABSENT_HOOK = "handoff-allow.py"

SOME_EXTENSION_SKILL = ".claude/skills/pricing-refresh"
A_HARNESS_SKILL = ".claude/skills/tdd-workflow"
A_RUNTIME_ENGINE = "scripts/agent-team/handoff.py"
A_RUNTIME_SCHEMA = "schemas/scratch/dispatch-start.schema.json"
A_RUNTIME_BODY = ".claude/agents/security-reviewer.md"
A_RUNTIME_IGNORE_LINE = ".claude/agents/*\n"
A_HOOK_SUITE = ".claude/hooks/test_handoff_allow.py"
AN_ENGINE_SUITE = "scripts/agent-team/tests/test_handoff.py"
THE_SUITE_IGNORE_LINES = "scripts/agent-team/tests/\n.claude/hooks/test_*.py\n"
IGNORED_BY_NAME = (
    ".claude/hooks/__pycache__/handoff-allow.cpython-311.pyc",
    ".claude/skills/.DS_Store",
)
THE_NAME_IGNORE_LINES = "__pycache__/\n.DS_Store\n"
# The lines every channel's ignore block carries, the copy channel's in full.
THE_COPY_CHANNEL_BLOCK = (
    ".scratch/\n"
    ".claude/settings.local.json\n"
    ".claude/worktrees/\n"
    ".github/copilot/settings.local.json\n"
    ".opencode/node_modules/\n"
    ".opencode/bun.lock\n"
    "__pycache__/\n"
    "*.pyc\n"
    ".DS_Store\n"
    "Thumbs.db\n"
)

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
    "PATH": "/usr/bin:/bin:/usr/local/bin",
}


def matcher_for(hook):
    """The settings.json body that registers one hook script."""
    return (
        '{"hooks":{"PreToolUse":[{"matcher":"Bash","hooks":[{"type":"command",'
        f'"command":"python3 \\"${{CLAUDE_PROJECT_DIR}}/{HOOK_DIR}/{hook}\\""}}]}}]}}}}'
    )


def reviewer_paths(name, tools=DEFAULT_TOOLS):
    """The agent-body paths for a reviewer across the given tool surfaces."""
    return [REVIEWER_TOOL_DIRS[t].format(name=name) for t in tools]


def write_reviewer_bodies(root, names, tools=DEFAULT_TOOLS, *, stanza=True):
    """Write a body per reviewer and tool; the default carries the dispatch-event contract."""
    conforming = (
        "# {name}\n\n## First Tool Call\n\nAppend one "
        "`dispatch-start` record as your first tool call.\n\n"
        "## Output\n\nAppend a `review-feedback` record per the "
        "`review-workflow` skill Output Protocol.\n"
    )
    for name in names:
        for rel in reviewer_paths(name, tools):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            text = conforming.format(name=name) if stanza else f"# {name}\n"
            path.write_text(text, encoding="utf-8")


@dataclass(frozen=True)
class HarnessTable:
    """The [harness] table a fixture declares in scripts/layout.toml."""

    channel: str = "copy"
    spec_version: str = SPEC_VERSION
    tools: tuple | None = DEFAULT_TOOLS
    extensions: tuple | None = None
    extra_reviewers: tuple | None = None
    suites: str | None = None

    def render(self):
        text = f'[harness]\nchannel = "{self.channel}"\nspec_version = "{self.spec_version}"\n'
        if self.suites is not None:
            text += f'suites = "{self.suites}"\n'
        if self.tools is not None:
            text += "tools = [" + ", ".join(f'"{t}"' for t in self.tools) + "]\n"
        if self.extensions is not None:
            items = ", ".join(f'"{e}"' for e in self.extensions)
            text += f"extensions = [{items}]\n"
        if self.extra_reviewers is not None:
            items = ", ".join(f'"{r}"' for r in self.extra_reviewers)
            text += f"extra_reviewers = [{items}]\n"
        return text


A_COPY_PROJECT = HarnessTable()


def materialize(root, harness=A_COPY_PROJECT, *, write_bodies=True):
    """Lay down the briefs, the layout, a stamped AGENTS.md, and the floor bodies."""
    for template, target in TEMPLATE_TARGETS.items():
        text = (TEMPLATES / template).read_text(encoding="utf-8")
        text = text.replace("{{PROJECT_NAME}}", SOME_PROJECT_NAME)
        text = text.replace("{{HARNESS_DATE}}", STAMP_DATE)
        path = root / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    scripts = root / "scripts"
    scripts.mkdir(exist_ok=True)
    (scripts / "layout.toml").write_text(harness.render(), encoding="utf-8")
    (scripts / "stack.sh").write_text("", encoding="utf-8")
    chapters = "\n\n".join(f"{t}\n\nDoctrine." for t in doctor.REQUIRED_CHAPTERS)
    (root / "AGENTS.md").write_text(
        f"<!-- harness: {STAMP_DATE} -->\n# AGENTS.md\n\n{chapters}\n\n## Toolchain\n\nBuild.\n",
        encoding="utf-8",
    )
    # Marketplace ships the floor bodies in the plugin, never the tree.
    if write_bodies and harness.channel != "marketplace":
        write_reviewer_bodies(root, FLOOR_REVIEWERS, harness.tools or DEFAULT_TOOLS)
    if "vibe" in (harness.tools or ()) and harness.channel != "marketplace":
        config = root / VIBE_CONFIG
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(A_CONFORMING_VIBE_CONFIG, encoding="utf-8")
        (root / VIBE_HOOKS).write_text(A_CONFORMING_VIBE_HOOK_FILE, encoding="utf-8")


class DoctorCase(unittest.TestCase):
    """A materialized project tree with the declared [harness] table."""

    HARNESS = A_COPY_PROJECT

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        materialize(self.root, self.HARNESS)

    def results(self, **kwargs):
        return doctor.run(self.root, MANIFEST, **kwargs)

    def rows(self, check):
        return [r for r in self.results() if r.check == check]

    def statuses(self, check):
        return [r.status for r in self.rows(check)]

    def failures(self):
        return [r for r in self.results() if r.status == doctor.FAIL]

    def assert_failure_mentions(self, fragment):
        failures = self.failures()
        self.assertTrue(
            any(fragment in r.detail for r in failures),
            f"expected a failure mentioning {fragment!r}, got: {failures}",
        )

    def assert_check_passes(self, check):
        rows = self.rows(check)
        self.assertTrue(rows and all(r.status == doctor.PASS for r in rows), rows)

    def edit(self, target, old, new):
        path = self.root / target
        text = path.read_text(encoding="utf-8")
        assert old in text, f"{old!r} not found in {target}"
        path.write_text(text.replace(old, new), encoding="utf-8")

    def append_layout(self, text):
        path = self.root / "scripts/layout.toml"
        path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")

    def write_settings(self, name, body):
        (self.root / ".claude").mkdir(parents=True, exist_ok=True)
        (self.root / ".claude" / name).write_text(body, encoding="utf-8")

    def write(self, rel, text=""):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git_init(self):
        git = shutil.which("git")
        if git is None:
            self.skipTest("git unavailable")
        subprocess.run([git, "init", "-q"], cwd=self.root, check=True, env=GIT_ENV)
        return git

    def git_add_all(self):
        git = self.git_init()
        subprocess.run([git, "add", "."], cwd=self.root, check=True, env=GIT_ENV)


class FreshMaterialization(DoctorCase):
    def test_passes_every_check(self):
        self.assertEqual(self.failures(), [])


class ProjectData(DoctorCase):
    def test_a_missing_layout_fails_without_a_crash(self):
        (self.root / "scripts/layout.toml").unlink()
        self.assert_failure_mentions("scripts/layout.toml does not exist")
        self.assert_failure_mentions(doctor.RUN_INIT)

    def test_an_unparseable_layout_fails_without_a_crash(self):
        (self.root / "scripts/layout.toml").write_text("[harness\n", encoding="utf-8")
        self.assert_failure_mentions("scripts/layout.toml is not valid TOML")

    def test_a_layout_without_a_harness_table_fails(self):
        (self.root / "scripts/layout.toml").write_text("[test]\n", encoding="utf-8")
        self.assert_failure_mentions("has no key harness.channel")

    def test_a_channel_outside_the_manifest_values_fails(self):
        materialize(self.root, HarnessTable(channel="floppy"))
        self.assert_failure_mentions(
            "harness.channel is 'floppy' in scripts/layout.toml, which is not one of"
        )

    def test_a_spec_version_other_than_the_manifests_fails(self):
        materialize(self.root, HarnessTable(spec_version=SOME_OTHER_SPEC_VERSION))
        self.assert_failure_mentions(
            f"harness.spec_version is {SOME_OTHER_SPEC_VERSION}"
        )

    def test_a_quoted_auto_grade_fails(self):
        # The router fails open on a non-boolean, so this is the layer that
        # catches the typo.
        self.append_layout('auto_grade = "false"\n')
        self.assert_failure_mentions(
            "harness.auto_grade is 'false', where true or false is expected"
        )

    def test_a_boolean_auto_grade_passes(self):
        self.append_layout("auto_grade = false\n")
        self.assertEqual([f for f in self.failures() if "auto_grade" in f.detail], [])

    def test_an_unknown_tool_name_fails_instead_of_being_filtered(self):
        self.edit(
            "scripts/layout.toml",
            'tools = ["claude"',
            'tools = ["copilott", "claude"',
        )
        self.assert_failure_mentions("harness.tools names 'copilott'")


class RosterFiles(DoctorCase):
    def test_a_missing_brief_fails_naming_its_template(self):
        (self.root / "docs/testing-principles.md").unlink()
        self.assert_failure_mentions(
            "this file does not exist. Create it from the doctor skill's template templates/testing-principles.md"
        )

    def test_a_decision_log_without_a_readme_fails(self):
        (self.root / "docs/adr/README.md").unlink()
        self.assert_failure_mentions("its README.md does not exist")

    def test_a_missing_required_section_fails(self):
        self.edit("docs/system-design.md", "## Threat Model", "## Threats")
        self.assert_failure_mentions(
            "the section '## Threat Model' is not in this file"
        )

    def test_a_pyramid_without_percentage_shares_fails_the_slot(self):
        brief = self.root / "docs/testing-principles.md"
        text = brief.read_text(encoding="utf-8").replace("%", "")
        brief.write_text(text, encoding="utf-8")
        self.assert_failure_mentions(
            "the section 'Test Pyramid' does not hold the data"
        )

    def test_an_adr_entry_outside_the_dated_kebab_shape_fails(self):
        (self.root / "docs/adr/notes.md").write_text("# Notes\n", encoding="utf-8")
        self.assert_failure_mentions("notes.md does not follow this folder's naming")

    def test_a_dated_kebab_adr_entry_passes(self):
        (self.root / "docs/adr/2026-01-01-first-decision.md").write_text(
            "# First Decision\n", encoding="utf-8"
        )
        self.assertEqual(self.failures(), [])


class RequirementIds(DoctorCase):
    def test_a_design_citation_the_prd_never_defines_fails(self):
        self.edit(
            "docs/system-design.md",
            "## Threat Model",
            "Realizes REQ-AB-999.\n\n## Threat Model",
        )
        self.assert_failure_mentions("REQ-AB-999")

    def test_a_four_digit_id_fails_at_doctor_time(self):
        # The record schemas anchor req_id to three digits; the near miss must
        # fail here, not on the first ledger append.
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            "The system does a thing `[REQ-AB-1000]`.\n\n"
            "**Done when:**\n- `[REQ-AB-1000]` given input, when run, then output.\n\n"
            "## Open Questions",
        )
        self.assert_failure_mentions("REQ-AB-1000")

    def test_a_cited_id_the_prd_defines_passes(self):
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            '<a id="req-ab-999"></a>\nThe system does a sample thing `[REQ-AB-999]`.\n\n'
            "**Done when:**\n- `[REQ-AB-999]` given input, when run, then output.\n\n"
            "## Open Questions",
        )
        self.edit(
            "docs/system-design.md",
            "## Threat Model",
            "Realizes REQ-AB-999.\n\n## Threat Model",
        )
        self.assertEqual(self.failures(), [])

    def test_an_id_mentioned_only_in_prose_fails(self):
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            "Some narrative names `[REQ-AB-001]` but never bounds it.\n\n## Open Questions",
        )
        self.assert_failure_mentions("requirement(s) in prose alone")

    def test_an_id_with_an_acceptance_bullet_passes(self):
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            "Narrative for `[REQ-AB-001]`.\n\n**Done when:**\n"
            "- `[REQ-AB-001]` given x, when run, then y.\n\n## Open Questions",
        )
        self.assert_check_passes("req-acceptance")

    def test_an_id_inside_a_code_fence_is_not_an_orphan(self):
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            "```\nThe system does X `[REQ-AB-002]`.\n```\n\n## Open Questions",
        )
        self.assert_check_passes("req-acceptance")


class DesignDocFormat(DoctorCase):
    def test_a_field_table_fails(self):
        self.edit(
            "docs/system-design.md",
            "## Contracts",
            "## Contracts\n\n| Field | Type | Description |\n|---|---|---|\n"
            "| id | string | the id |\n",
        )
        self.assert_failure_mentions("field or parameter table")

    def test_a_field_table_inside_a_code_fence_passes(self):
        self.edit(
            "docs/system-design.md",
            "## Contracts",
            "## Contracts\n\n```\n| Field | Type |\n| id | string |\n```\n",
        )
        self.assert_check_passes("field-tables")


class DocBudgets(DoctorCase):
    def pad_the_design_doc(self):
        self.edit(
            "docs/system-design.md",
            "## Overview",
            "## Overview\n\n" + ("word " * (SYSTEM_DESIGN_CEILING + OVERSHOOT_WORDS)),
        )

    def test_a_doc_over_its_ceiling_fails(self):
        self.pad_the_design_doc()
        self.assert_failure_mentions(f"over its limit of {SYSTEM_DESIGN_CEILING}")

    def test_a_layout_override_raises_the_ceiling(self):
        self.pad_the_design_doc()
        self.append_layout(f"system_design_max_words = {RAISED_CEILING}\n")
        budget = [r for r in self.rows("doc-budget") if "system-design" in r.detail]
        self.assertTrue(budget and all(r.status == doctor.PASS for r in budget), budget)
        self.assertIn("override", budget[0].detail)


class HandbookBoundary(DoctorCase):
    def test_a_brief_referencing_a_handbook_doc_fails(self):
        self.edit(
            "docs/prd.md",
            "## Open Questions",
            "See agentic-harness.md for the loop model.\n\n## Open Questions",
        )
        self.assert_failure_mentions("agentic-harness.md")

    def test_a_handbook_doc_copied_into_docs_fails(self):
        (self.root / "docs/tdd-principles.md").write_text("# stale\n", encoding="utf-8")
        self.assert_failure_mentions("handbook document(s) of the harness")


class HookRegistration(DoctorCase):
    def write_hook(self, name=HOOK):
        hooks = self.root / HOOK_DIR
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / name).write_text("#!/usr/bin/env python3\n", encoding="utf-8")

    def test_a_registered_hook_passes(self):
        self.write_hook()
        self.write_settings("settings.json", matcher_for(HOOK))
        self.assertEqual(self.failures(), [])

    def test_an_unregistered_hook_fails(self):
        self.write_hook()
        self.write_settings("settings.json", '{"hooks":{"PreToolUse":[]}}')
        self.assert_failure_mentions(
            f"{HOOK_DIR}/{HOOK} exists and .claude/settings.json does not register it"
        )

    def test_the_comparison_module_beside_the_hooks_needs_no_registration(self):
        self.write_hook()
        self.write_hook(doctor.HOOK_HELPER_MODULE)
        self.write_settings("settings.json", matcher_for(HOOK))
        self.assertEqual(self.failures(), [])

    def test_a_module_of_another_name_beside_the_hooks_still_fails(self):
        self.write_hook()
        self.write_hook("engine_copies_extra.py")
        self.write_settings("settings.json", matcher_for(HOOK))
        self.assert_failure_mentions(
            f"{HOOK_DIR}/engine_copies_extra.py exists and .claude/settings.json does not register it"
        )

    def test_a_harness_hook_name_in_a_hook_directory_elsewhere_is_left_alone(self):
        self.write_hook()
        elsewhere = matcher_for(HOOK) + matcher_for(HOOK).replace(
            f"${{CLAUDE_PROJECT_DIR}}/{HOOK_DIR}", "~/.claude/hooks"
        )
        self.write_settings("settings.json", elsewhere)
        self.assertEqual(self.failures(), [])

    def test_a_hook_registered_only_in_a_hook_directory_elsewhere_fails(self):
        self.write_hook()
        for elsewhere in (
            "~/.claude/hooks",
            "$HOME/.claude/hooks",
            "tools/.claude/hooks",
            "$NOT_CLAUDE_PROJECT_DIR/.claude/hooks",
            "~\\\\.claude/hooks",
        ):
            with self.subTest(elsewhere=elsewhere):
                self.write_settings(
                    "settings.json",
                    matcher_for(HOOK).replace(
                        f"${{CLAUDE_PROJECT_DIR}}/{HOOK_DIR}", elsewhere
                    ),
                )
                self.assert_failure_mentions(
                    f"{HOOK_DIR}/{HOOK} exists and .claude/settings.json does not register it"
                )

    def test_another_hook_in_a_hook_directory_elsewhere_is_left_alone(self):
        self.write_hook()
        elsewhere = matcher_for(HOOK) + matcher_for(SHELL_HOOK).replace(
            f"${{CLAUDE_PROJECT_DIR}}/{HOOK_DIR}", "~/.claude/hooks"
        )
        self.write_settings("settings.json", elsewhere)
        self.assertEqual(self.failures(), [])

    def test_a_hook_registered_behind_the_quoted_project_variable_passes(self):
        self.write_hook()
        self.write_settings(
            "settings.json",
            matcher_for(HOOK)
            .replace('\\"${CLAUDE_PROJECT_DIR}/', '\\"$CLAUDE_PROJECT_DIR\\"/')
            .replace(f'{HOOK}\\"', HOOK),
        )
        self.assertEqual(self.failures(), [])

    def test_a_hook_registered_by_its_bare_relative_path_passes(self):
        self.write_hook()
        self.write_settings(
            "settings.json",
            matcher_for(HOOK).replace("${CLAUDE_PROJECT_DIR}/", ""),
        )
        self.assertEqual(self.failures(), [])

    def test_an_unregistered_shell_hook_fails(self):
        self.write_hook(SHELL_HOOK)
        self.write_settings("settings.json", '{"hooks":{"PreToolUse":[]}}')
        self.assert_failure_mentions(
            f"{HOOK_DIR}/{SHELL_HOOK} exists and .claude/settings.json does not register it"
        )

    def test_a_test_sibling_needs_no_registration(self):
        self.write_hook()
        self.write_hook(HOOK_TEST_SIBLING)
        self.write_settings("settings.json", matcher_for(HOOK))
        self.assertEqual(self.failures(), [])

    def test_a_hook_without_any_settings_file_fails(self):
        self.write_hook()
        self.assert_failure_mentions("no .claude/settings.json registers them")

    def test_a_hook_whose_name_is_a_substring_of_a_registered_one_still_fails(self):
        self.write_hook(HOOK_SUBSTRING)
        self.write_hook(HOOK)
        self.write_settings("settings.json", matcher_for(HOOK))
        self.assert_failure_mentions(
            f"{HOOK_DIR}/{HOOK_SUBSTRING} exists and .claude/settings.json does not register it"
        )

    def test_a_matcher_for_an_absent_script_fails(self):
        self.write_settings("settings.json", matcher_for(ABSENT_HOOK))
        self.assert_failure_mentions("that script does not exist")


class LayoutTables(DoctorCase):
    def append_module_rule(self, strategy):
        self.append_layout(f'\n[[module]]\nmatch = "src/**"\nfrom = "{strategy}"\n')

    def write_defaults(self, text):
        path = self.root / "scripts/agent-team/layout-defaults.toml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_every_module_strategy_the_engine_accepts_passes(self):
        for strategy in ("dir", "gradle", "maven", "regex:(src/[^/]+)/"):
            with self.subTest(strategy=strategy):
                self.append_module_rule(strategy)
                self.assertEqual(self.statuses("layout-modules"), [doctor.PASS])

    def test_an_unknown_module_strategy_fails_at_doctor_time(self):
        self.append_module_rule("dirr")
        self.assert_failure_mentions("unknown 'from' strategy")

    def test_a_valid_review_table_passes(self):
        self.append_layout(
            '\n[review]\nmode = "always-full"\nsize_threshold = 100\n'
            '\n[review.surface_reviewers]\ndocs = ["doc-reviewer"]\n'
        )
        self.assertEqual(self.statuses("layout-review"), [doctor.PASS])

    def test_the_review_check_validates_the_merged_probe(self):
        self.write_defaults("[review]\nsecurity_surface = ['@Get(']\n")
        rows = self.rows("layout-review")
        self.assertEqual([r.status for r in rows], [doctor.FAIL])
        self.assertIn("not a valid regex", rows[0].detail)

    def test_a_review_pass_names_the_probe_in_effect(self):
        probes = ("@Get", "@Post")
        self.write_defaults(f"[review]\nsecurity_surface = {list(probes)!r}\n")
        rows = self.rows("layout-review")
        self.assertEqual([r.status for r in rows], [doctor.PASS])
        self.assertIn(f"stack default, {len(probes)} patterns", rows[0].detail)
        self.append_layout("\n[review]\nsecurity_surface = []\n")
        self.assertIn("empty", self.rows("layout-review")[0].detail)

    def test_a_defaults_file_carrying_a_project_fact_fails(self):
        self.write_defaults("[review]\nsize_threshold = 1000\n")
        rows = self.rows("layout-defaults")
        self.assertEqual([r.status for r in rows], [doctor.FAIL])
        self.assertIn("size_threshold", rows[0].detail)

    def test_a_restated_default_warns(self):
        self.write_defaults("[conventions]\ncomment_markers = ['//']\n")
        self.append_layout("\n[conventions]\ncomment_markers = ['//']\n")
        rows = self.rows("layout-defaults")
        self.assertEqual([r.status for r in rows], [doctor.WARN])
        self.assertIn("conventions.comment_markers", rows[0].detail)

    def test_a_missing_defaults_file_skips(self):
        self.assertEqual(self.statuses("layout-defaults"), [doctor.SKIP])

    def test_a_malformed_review_mode_fails_at_doctor_time(self):
        self.append_layout('\n[review]\nmode = "sometimes"\n')
        self.assert_failure_mentions("mode must be 'risk' or 'always-full'")

    def test_a_surface_reviewer_outside_the_roster_fails(self):
        self.append_layout(
            '\n[review.surface_reviewers]\ndocs = ["stranger-reviewer"]\n'
        )
        self.assert_failure_mentions("roster reviewer names")

    def test_a_valid_gate_table_passes(self):
        self.append_layout('\n[gate]\ncommand = "make ci"\nverbs = ["build", "test"]\n')
        self.assertEqual(self.statuses("layout-gate"), [doctor.PASS])

    def test_a_project_without_build_bindings_fails(self):
        self.assert_check_passes("build-bindings")
        (self.root / "scripts/stack.sh").unlink()
        self.assert_failure_mentions("scripts/stack.sh does not exist")

    def test_an_absent_gate_table_is_a_visible_skip(self):
        self.assertEqual(self.statuses("layout-gate"), [doctor.SKIP])

    def test_gate_verbs_of_the_wrong_shape_fail(self):
        self.append_layout('\n[gate]\ncommand = "make ci"\nverbs = "build"\n')
        self.assert_failure_mentions("where a non-empty list of strings is expected")

    def test_a_gate_table_without_a_command_fails(self):
        self.append_layout('\n[gate]\nverbs = ["build"]\n')
        self.assert_failure_mentions("where a non-empty string is expected")

    def test_a_gate_vocabulary_carrying_every_required_verb_passes(self):
        required = ", ".join(f'"{v}"' for v in manifest_value("gate", "required_verbs"))
        self.append_layout(
            f'\n[gate]\ncommand = "make ci"\nverbs = ["build", {required}]\n'
        )
        self.assertEqual(self.statuses("layout-gate-verbs"), [doctor.PASS])

    def test_a_gate_vocabulary_missing_a_required_verb_fails_naming_it(self):
        self.append_layout(
            '\n[gate]\ncommand = "make ci"\n'
            'verbs = ["build", "handoff-log", "autofix-audit", "contracts-sync"]\n'
        )
        self.assert_failure_mentions(
            "[gate] verbs in scripts/layout.toml lacks conventions-map"
        )

    def gate_command(self, command):
        self.append_layout(f'\n[gate]\ncommand = "{command}"\nverbs = ["build"]\n')
        return self.rows("layout-gate-command")

    def test_a_gate_command_forcing_a_full_rebuild_warns_naming_the_token(self):
        rows = self.gate_command("make clean build && make test --rerun-tasks")
        self.assertEqual([r.status for r in rows], [doctor.WARN, doctor.WARN])
        self.assertIn("`clean`", rows[0].detail)
        self.assertIn("`--rerun-tasks`", rows[1].detail)
        self.assertIn("the gate still passes", rows[0].detail)

    def test_a_full_rebuild_warning_never_fails_the_doctor(self):
        self.gate_command("go test -count=1 ./...")
        self.assertEqual(
            [f for f in self.failures() if f.check == "layout-gate-command"], []
        )

    def test_a_gate_command_without_such_a_token_passes(self):
        rows = self.gate_command("make ci")
        self.assertEqual([r.status for r in rows], [doctor.PASS])

    def test_a_token_inside_another_word_does_not_warn(self):
        rows = self.gate_command("make cleanup-check && ./run --rerun-tasks-later")
        self.assertEqual([r.status for r in rows], [doctor.PASS])

    def test_an_absent_gate_table_skips_the_command_check(self):
        self.assertEqual(self.statuses("layout-gate-command"), [doctor.SKIP])

    def test_an_absent_gate_table_skips_the_vocabulary_check(self):
        self.assertEqual(self.statuses("layout-gate-verbs"), [doctor.SKIP])

    def test_a_malformed_vocabulary_defers_to_the_shape_check(self):
        self.append_layout('\n[gate]\ncommand = "make ci"\nverbs = "build"\n')
        self.assertEqual(self.statuses("layout-gate-verbs"), [doctor.SKIP])
        self.assert_failure_mentions("where a non-empty list of strings is expected")

    def test_a_manifest_with_a_malformed_required_list_is_a_manifest_defect(self):
        manifest = MANIFEST.read_text(encoding="utf-8").replace(
            'required_verbs = ["handoff-log", "autofix-audit", "contracts-sync", "conventions-map"]',
            'required_verbs = "handoff-log"',
        )
        bad = self.root / "bad-manifest.toml"
        bad.write_text(manifest, encoding="utf-8")
        with self.assertRaises(TypeError) as caught:
            doctor.run(self.root, bad)
        self.assertIn(
            "where a list of non-empty strings is expected", str(caught.exception)
        )


class ManagedChapters(DoctorCase):
    def test_a_missing_rules_file_fails(self):
        (self.root / "AGENTS.md").unlink()
        self.assert_failure_mentions(
            "AGENTS.md does not exist in the project's top folder"
        )

    def test_a_rules_file_without_the_chapter_fails(self):
        (self.root / "AGENTS.md").write_text(
            "# AGENTS.md\n\nNo managed chapter here.\n", encoding="utf-8"
        )
        self.assert_failure_mentions(
            f"no '## Agent Usage (Mandatory)' chapter. {doctor.RUN_MATERIALIZE}"
        )

    def test_an_empty_chapter_fails(self):
        (self.root / "AGENTS.md").write_text(
            "# AGENTS.md\n\n## Agent Usage (Mandatory)\n\n## Toolchain\n\nBuild.\n",
            encoding="utf-8",
        )
        self.assert_failure_mentions(
            "the '## Agent Usage (Mandatory)' chapter of AGENTS.md is empty"
        )

    def test_a_heading_only_inside_a_code_fence_fails(self):
        chapters = "\n\n".join(
            f"{t}\n\nDoctrine." for t in doctor.REQUIRED_CHAPTERS[1:]
        )
        (self.root / "AGENTS.md").write_text(
            "# AGENTS.md\n\n```markdown\n## Agent Usage (Mandatory)\n```\n\n"
            f"{chapters}\n\n## Toolchain\n\nBuild.\n",
            encoding="utf-8",
        )
        self.assert_failure_mentions(
            f"no '## Agent Usage (Mandatory)' chapter. {doctor.RUN_MATERIALIZE}"
        )

    def test_a_duplicated_chapter_fails(self):
        chapters = "\n\n".join(f"{t}\n\nDoctrine." for t in doctor.REQUIRED_CHAPTERS)
        (self.root / "AGENTS.md").write_text(
            f"# AGENTS.md\n\n{chapters}\n\n## Agent Usage (Mandatory)\n\nStale copy.\n",
            encoding="utf-8",
        )
        self.assert_failure_mentions(
            "'## Agent Usage (Mandatory)' chapters, where one is expected"
        )


class HarnessStamp(DoctorCase):
    STAMP = f"<!-- harness: {STAMP_DATE} -->"

    def test_a_missing_stamp_fails(self):
        self.edit("AGENTS.md", self.STAMP + "\n", "")
        self.assert_failure_mentions("AGENTS.md has no harness stamp")

    def test_a_malformed_stamp_fails(self):
        self.edit("AGENTS.md", self.STAMP, "<!-- harness: June 2026 -->")
        self.assert_failure_mentions(
            "the harness stamp in AGENTS.md is not of the form"
        )

    def test_a_duplicated_stamp_fails(self):
        self.edit("AGENTS.md", self.STAMP, f"{self.STAMP}\n{self.STAMP}")
        self.assert_failure_mentions("harness stamps, where one is expected")

    def test_a_real_date_stamp_passes(self):
        self.edit("AGENTS.md", self.STAMP, f"<!-- harness: {ANOTHER_REAL_DATE} -->")
        self.assertEqual(self.failures(), [])

    def test_the_retired_semver_token_is_not_a_stamp(self):
        self.edit("AGENTS.md", self.STAMP, "<!-- harness-version: 0.1.0 -->")
        self.assert_failure_mentions("AGENTS.md has no harness stamp")

    def test_a_stamp_behind_a_byte_order_mark_is_found(self):
        rules_file = self.root / "AGENTS.md"
        rules_file.write_bytes(b"\xef\xbb\xbf" + rules_file.read_bytes())
        self.assertEqual(self.failures(), [])

    def test_a_shaped_but_impossible_date_passes_by_design(self):
        # The check validates shape, not the calendar: the value is machine-written.
        self.edit(
            "AGENTS.md", self.STAMP, f"<!-- harness: {IMPOSSIBLE_SHAPED_DATE} -->"
        )
        self.assertEqual(self.failures(), [])


class RulesFileShadow(unittest.TestCase):
    """A project under a holder directory that is the walk's ceiling, so no host file above it is read."""

    RULES = "# Project rules\n"
    THE_IMPORT = "@AGENTS.md\n"

    def setUp(self):
        self.holder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.holder)
        self.home = self.holder / "home"
        self.project = self.holder / "work" / "project"
        self.project.mkdir(parents=True)
        self.home.mkdir()
        self.plant("AGENTS.md")

    def plant(self, rel, content=RULES, base=None):
        path = (base or self.project) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def rows(self, project=None):
        return doctor.check_rules_file_shadow(
            project or self.project, home=self.home, ceiling=self.holder
        )

    def assert_one(self, status, fragment, project=None):
        rows = self.rows(project)
        self.assertEqual([r.status for r in rows], [status], rows)
        self.assertIn(fragment, rows[0].detail)

    def test_a_project_with_only_the_rules_file_passes(self):
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_claude_md_beside_the_rules_file_fails(self):
        self.plant("CLAUDE.md")
        self.assert_one(doctor.FAIL, "CLAUDE.md exists beside AGENTS.md")

    def test_a_claude_md_under_the_claude_directory_fails(self):
        self.plant(".claude/CLAUDE.md")
        self.assert_one(doctor.FAIL, ".claude/CLAUDE.md exists beside AGENTS.md")

    def test_an_import_under_the_claude_directory_still_fails(self):
        self.plant(".claude/CLAUDE.md", self.THE_IMPORT)
        self.assert_one(doctor.FAIL, ".claude/CLAUDE.md exists beside AGENTS.md")

    def test_a_local_rules_file_fails_with_its_own_remedy(self):
        self.plant("CLAUDE.local.md")
        self.assert_one(doctor.FAIL, "or ~/.claude/CLAUDE.md, then delete it")

    def test_a_symlink_onto_the_rules_file_fails_as_a_double_read(self):
        (self.project / "CLAUDE.md").symlink_to("AGENTS.md")
        self.assert_one(doctor.FAIL, "is a symlink to AGENTS.md")

    def test_a_broken_symlink_fails(self):
        (self.project / "CLAUDE.md").symlink_to("gone.md")
        self.assert_one(doctor.FAIL, "a symlink that leads to no file")

    def test_a_legacy_file_without_the_rules_file_names_the_upgrade(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.md")
        self.assert_one(doctor.FAIL, "holds the rules, and AGENTS.md is missing")

    def test_a_rules_file_linked_onto_the_legacy_file_names_the_upgrade(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.md")
        (self.project / "AGENTS.md").symlink_to("CLAUDE.md")
        self.assert_one(doctor.FAIL, "AGENTS.md is a symlink to CLAUDE.md")

    def test_a_stub_without_the_rules_file_is_not_promised_a_rename(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.md", self.THE_IMPORT)
        self.assert_one(doctor.FAIL, "holds only an import of AGENTS.md")

    def test_a_local_file_without_the_rules_file_is_not_promised_a_rename(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.local.md")
        self.assert_one(doctor.FAIL, "CLAUDE.local.md exists, and Claude Code reads it")

    def test_no_row_about_the_local_file_names_the_upgrade(self):
        (self.project / "CLAUDE.local.md").symlink_to("AGENTS.md")
        self.assert_one(doctor.FAIL, "CLAUDE.local.md is a symlink")
        self.assertNotIn("upgrade", self.rows()[0].detail)

    def test_a_rules_file_linked_onto_the_local_file_is_told_to_rename_it(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.local.md")
        (self.project / "AGENTS.md").symlink_to("CLAUDE.local.md")
        self.assert_one(doctor.FAIL, "rename CLAUDE.local.md to AGENTS.md")

    def test_only_claude_md_is_judged_above_the_project(self):
        self.plant("CLAUDE.local.md", base=self.project.parent)
        self.plant(".claude/CLAUDE.md", base=self.project.parent)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_an_import_with_content_and_no_rules_file_keeps_its_content(self):
        (self.project / "AGENTS.md").unlink()
        self.plant("CLAUDE.md", "@AGENTS.md\n\n# The only rules\n")
        self.assert_one(doctor.FAIL, "remove the import line")
        self.assertNotIn("delete CLAUDE.md", self.rows()[0].detail)

    def test_a_local_file_that_imports_the_rules_file_still_fails(self):
        self.plant("CLAUDE.local.md", self.THE_IMPORT)
        self.assert_one(doctor.FAIL, "CLAUDE.local.md exists, and Claude Code reads it")

    def test_a_line_separator_in_a_path_above_never_reaches_the_row(self):
        odd = self.holder / "work" / "odd\u2028name"
        project = odd / "project"
        project.mkdir(parents=True)
        self.plant("AGENTS.md", base=project)
        self.plant("CLAUDE.md", base=odd)
        self.assert_one(doctor.WARN, "odd?name", project)

    PIN = '{"enabledPlugins": {"cc-plugin-agents-md@builtin": false}}\n'

    def test_a_project_setting_that_switches_off_the_reader_fails(self):
        self.plant(".claude/settings.json", self.PIN)
        self.assert_one(doctor.FAIL, "switches off cc-plugin-agents-md@builtin")

    def test_the_local_settings_layer_and_the_older_plugin_id_count_too(self):
        self.plant(
            ".claude/settings.local.json",
            '{"enabledPlugins": {"agents-md@builtin": false}}\n',
        )
        self.assert_one(doctor.FAIL, ".claude/settings.local.json switches off")

    def test_the_local_layer_that_enables_the_reader_outranks_the_project_layer(self):
        self.plant(".claude/settings.json", self.PIN)
        self.plant(
            ".claude/settings.local.json",
            '{"enabledPlugins": {"cc-plugin-agents-md@builtin": true}}\n',
        )
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_the_current_id_decides_over_the_older_one_across_layers(self):
        self.plant(
            ".claude/settings.local.json",
            '{"enabledPlugins": {"agents-md@builtin": true}}',
        )
        self.plant(".claude/settings.json", self.PIN)
        self.assert_one(
            doctor.FAIL,
            ".claude/settings.json switches off cc-plugin-agents-md@builtin",
        )

    def test_a_stale_older_id_never_outranks_the_current_one(self):
        self.plant(
            ".claude/settings.json",
            '{"enabledPlugins": {"agents-md@builtin": false, "cc-plugin-agents-md@builtin": true}}',
        )
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_member_path_the_filesystem_cannot_name_is_left_out(self):
        self.plant(
            "scripts/layout.toml", '[workspace.members]\na = { path = "a\\u0000b" }\n'
        )
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_member_with_its_rules_under_dot_claude_is_named_with_that_file(self):
        self.plant(
            "scripts/layout.toml",
            '[workspace.members]\napi = { path = "../member-api" }\n',
        )
        self.plant(".claude/CLAUDE.md", base=self.project.parent / "member-api")
        self.assert_one(doctor.WARN, "holds its rules in .claude/CLAUDE.md")

    def test_a_layout_that_is_a_pipe_is_never_read(self):
        (self.project / "scripts").mkdir(exist_ok=True)
        (self.project / "scripts" / "layout.toml").unlink(missing_ok=True)
        os.mkfifo(self.project / "scripts" / "layout.toml")
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_the_older_plugin_id_is_named_as_written(self):
        self.plant(
            ".claude/settings.json", '{"enabledPlugins": {"agents-md@builtin": false}}'
        )
        self.assert_one(doctor.FAIL, "switches off agents-md@builtin,")

    def test_a_deeply_nested_or_non_regular_settings_file_passes(self):
        self.plant(".claude/settings.json", "[" * 200_000)
        os.mkfifo(self.project / ".claude" / "settings.local.json")
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_layout_whose_workspace_is_no_table_passes(self):
        for layout in ('workspace = "x"\n', "workspace = 3\n", "a = " + "[" * 100_000):
            with self.subTest(layout=layout[:20]):
                self.plant("scripts/layout.toml", layout)
                self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_member_key_with_control_characters_is_shown_without_them(self):
        self.plant(
            "scripts/layout.toml",
            '[workspace.members]\n"a\\nb" = { path = "../member-api" }\n',
        )
        self.plant("CLAUDE.md", base=self.project.parent / "member-api")
        self.assert_one(doctor.WARN, "workspace member a?b (../member-api)")

    def test_a_member_that_is_the_project_itself_is_left_out(self):
        self.plant(
            "scripts/layout.toml", '[workspace.members]\nself = { path = "." }\n'
        )
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_root_import_excuses_a_file_above_the_project(self):
        self.plant("CLAUDE.md", base=self.project.parent)
        self.plant("CLAUDE.md", self.THE_IMPORT)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_root_import_excuses_a_switched_off_reader(self):
        self.plant(".claude/settings.json", self.PIN)
        self.plant("CLAUDE.md", self.THE_IMPORT)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_an_enabled_reader_and_an_unreadable_settings_file_pass(self):
        self.plant(
            ".claude/settings.json",
            '{"enabledPlugins": {"cc-plugin-agents-md@builtin": true}}\n',
        )
        self.plant(".claude/settings.local.json", "not json")
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_a_workspace_member_with_a_legacy_file_warns(self):
        self.plant(
            "scripts/layout.toml",
            '[workspace.members]\napi = { path = "../member-api" }\n',
        )
        self.plant("CLAUDE.md", base=self.project.parent / "member-api")
        self.assert_one(doctor.WARN, "workspace member api (../member-api)")

    def test_a_migrated_workspace_member_passes(self):
        self.plant(
            "scripts/layout.toml",
            '[workspace.members]\napi = { path = "../member-api" }\n',
        )
        self.plant("AGENTS.md", base=self.project.parent / "member-api")
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_the_import_stub_displaces_nothing(self):
        self.plant("CLAUDE.md", self.THE_IMPORT)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant displaces")

    def test_an_import_with_more_content_warns(self):
        self.plant("CLAUDE.md", "@./AGENTS.md\n\n## Claude Code\n\nExtras.\n")
        self.assert_one(doctor.WARN, "holds more content")

    def test_an_import_inside_a_code_fence_is_no_import(self):
        self.plant("CLAUDE.md", "```\n@AGENTS.md\n```\n")
        self.assert_one(doctor.FAIL, "CLAUDE.md exists beside AGENTS.md")

    def test_a_claude_md_above_the_project_warns(self):
        self.plant("CLAUDE.md", base=self.project.parent)
        self.assert_one(doctor.WARN, "is in a folder above the project")
        self.assert_one(
            doctor.WARN,
            "Add a CLAUDE.md in the project's top folder holding the one line @AGENTS.md",
        )

    def test_an_import_stub_above_the_project_still_warns(self):
        self.plant("CLAUDE.md", self.THE_IMPORT, base=self.project.parent)
        self.assert_one(doctor.WARN, "is in a folder above the project")

    def test_the_user_level_file_above_the_project_is_left_out(self):
        project = self.home / "project"
        project.mkdir()
        self.plant("AGENTS.md", base=project)
        self.plant(".claude/CLAUDE.md", base=self.home)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant", project)

    def test_a_project_that_is_the_home_directory_keeps_its_user_level_file(self):
        self.plant("AGENTS.md", base=self.home)
        self.plant(".claude/CLAUDE.md", base=self.home)
        self.assert_one(doctor.PASS, "no CLAUDE.md variant", self.home)

    def test_a_file_beyond_the_ceiling_is_never_read(self):
        inner = self.project / "inner"
        inner.mkdir()
        self.plant("AGENTS.md", base=inner)
        self.plant("CLAUDE.md", base=self.project.parent)
        rows = doctor.check_rules_file_shadow(
            inner, home=self.home, ceiling=self.project
        )
        self.assertEqual([r.status for r in rows], [doctor.PASS])


class RulesFileShadowInTheDoctorRun(DoctorCase):
    def test_a_displacing_file_fails_the_whole_run(self):
        (self.root / "CLAUDE.md").write_text("# Old rules\n", encoding="utf-8")
        self.assert_failure_mentions("CLAUDE.md exists beside AGENTS.md")


class VersionSkew(DoctorCase):
    OLDER_PLUGIN_DATE = "2025-12-01"
    PROJECT_IS_BEHIND = (
        "Run /agent-team:materialize, which brings the project's engines"
    )
    PLUGIN_IS_BEHIND = "Update the plugin from the marketplace"

    def version_date(self, date):
        path = self.root / "VERSION-DATE"
        path.write_text(f"{date}\n", encoding="utf-8")
        return path

    def test_a_newer_plugin_warns_and_never_fails(self):
        results = self.results(plugin_version_date=self.version_date(NEWER_PLUGIN_DATE))
        skew = [r for r in results if r.check == "version-skew"]
        self.assertEqual(len(skew), 1)
        self.assertEqual(skew[0].status, doctor.WARN)
        self.assertIn(self.PROJECT_IS_BEHIND, skew[0].detail)
        self.assertNotIn(self.PLUGIN_IS_BEHIND, skew[0].detail)
        self.assertEqual([r for r in results if r.status == doctor.FAIL], [])

    def test_an_older_plugin_warns_to_update_the_plugin_first(self):
        results = self.results(
            plugin_version_date=self.version_date(self.OLDER_PLUGIN_DATE)
        )
        skew = [r for r in results if r.check == "version-skew"]
        self.assertEqual([r.status for r in skew], [doctor.WARN])
        self.assertIn(self.PLUGIN_IS_BEHIND, skew[0].detail)
        self.assertNotIn(self.PROJECT_IS_BEHIND, skew[0].detail)

    def test_matching_dates_pass(self):
        results = self.results(plugin_version_date=self.version_date(STAMP_DATE))
        skew = [r for r in results if r.check == "version-skew"]
        self.assertEqual(skew[0].status, doctor.PASS)

    def test_an_unreadable_version_date_skips(self):
        results = self.results(plugin_version_date=self.root / "absent")
        skew = [r for r in results if r.check == "version-skew"]
        self.assertEqual(skew[0].status, doctor.SKIP)

    def test_no_row_appears_without_the_flag_off_marketplace(self):
        self.assertEqual(self.rows("version-skew"), [])


class ChannelInvariants(DoctorCase):
    def test_a_marketplace_tree_without_git_skips_or_passes(self):
        # A fresh root: the copy fixture leaves reviewer bodies on disk, which
        # the marketplace presence check flags.
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(root, HarnessTable(channel="marketplace"))
        channel = [r for r in doctor.run(root, MANIFEST) if r.check == "channel"]
        self.assertEqual(len(channel), 1)
        self.assertIn(channel[0].status, (doctor.SKIP, doctor.PASS))

    def test_runtime_on_disk_on_marketplace_fails_before_git_state(self):
        materialize(self.root, HarnessTable(channel="marketplace"))
        skill = self.root / ".claude/skills/sample/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: sample\n---\n", encoding="utf-8")
        self.assert_failure_mentions("loads twice")

    def test_tracked_runtime_on_manifest_fails(self):
        materialize(self.root, HarnessTable(channel="manifest"))
        skill = self.root / ".claude/skills/sample/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: sample\n---\n", encoding="utf-8")
        self.git_add_all()
        self.assert_failure_mentions("keeps the runtime out of git")

    def test_a_tracked_declared_extension_on_manifest_passes(self):
        materialize(
            self.root,
            HarnessTable(channel="manifest", extensions=(SOME_EXTENSION_SKILL,)),
            write_bodies=False,
        )
        # The manifest channel gitignores the runtime; clear what the copy
        # fixture wrote.
        for surface in (
            ".claude/agents",
            ".github/agents",
            ".opencode/agents",
            ".vibe/agents",
        ):
            shutil.rmtree(self.root / surface, ignore_errors=True)
        extension = self.root / SOME_EXTENSION_SKILL / "SKILL.md"
        extension.parent.mkdir(parents=True)
        extension.write_text("---\nname: pricing-refresh\n---\n", encoding="utf-8")
        self.git_add_all()
        channel = self.rows("channel")
        self.assertEqual(len(channel), 1)
        self.assertEqual(channel[0].status, doctor.PASS, channel[0].detail)
        self.assertIn("declared extension", channel[0].detail)

    def test_a_declared_extension_does_not_excuse_other_tracked_runtime(self):
        materialize(
            self.root,
            HarnessTable(channel="manifest", extensions=(SOME_EXTENSION_SKILL,)),
        )
        (self.root / SOME_EXTENSION_SKILL).mkdir(parents=True)
        (self.root / SOME_EXTENSION_SKILL / "SKILL.md").write_text(
            "---\nname: pricing-refresh\n---\n", encoding="utf-8"
        )
        stray = self.root / A_HARNESS_SKILL / "SKILL.md"
        stray.parent.mkdir(parents=True)
        stray.write_text("---\nname: tdd-workflow\n---\n", encoding="utf-8")
        self.git_add_all()
        self.assert_failure_mentions("keeps the runtime out of git")


class MarketplaceTree(DoctorCase):
    HARNESS = HarnessTable(channel="marketplace")

    def test_a_clean_tree_passes_the_channel_check(self):
        self.assertNotIn(doctor.FAIL, set(self.statuses("channel")))

    def test_runtime_on_disk_beside_the_plugin_fails(self):
        stale = self.root / A_HARNESS_SKILL
        stale.mkdir(parents=True)
        (stale / "SKILL.md").write_text("# stale copy\n", encoding="utf-8")
        details = [r.detail for r in self.rows("channel") if r.status == doctor.FAIL]
        self.assertTrue(any("loads twice" in d for d in details), details)

    def test_a_linked_runtime_folder_is_named_and_never_walked(self):
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside)
        (outside / "elsewhere.md").write_text("# elsewhere\n", encoding="utf-8")
        (self.root / ".claude").mkdir(exist_ok=True)
        (self.root / ".claude" / "agents").symlink_to(outside)
        details = [r.detail for r in self.rows("channel") if r.status == doctor.FAIL]
        self.assertEqual(len(details), 1, details)
        self.assertIn(
            "1 harness runtime file(s) that the plugin also supplies, so each loads twice: .claude/agents.",
            details[0],
        )
        self.assertNotIn("elsewhere.md", details[0])

    def test_a_leftover_hook_and_its_matcher_draw_no_pass_row(self):
        hooks = self.root / HOOK_DIR
        hooks.mkdir(parents=True, exist_ok=True)
        (hooks / HOOK).write_text("#!/usr/bin/env python3\n", encoding="utf-8")
        self.write_settings("settings.json", matcher_for(HOOK))

        self.assertEqual(self.statuses("hook-registration"), [doctor.FAIL])

    def test_a_declared_extension_on_disk_stays_healthy(self):
        materialize(
            self.root,
            HarnessTable(
                channel="marketplace", extensions=(".claude/skills/my-skill/",)
            ),
        )
        extension = self.root / ".claude/skills/my-skill"
        extension.mkdir(parents=True)
        (extension / "SKILL.md").write_text("# mine\n", encoding="utf-8")
        self.assertNotIn(doctor.FAIL, set(self.statuses("channel")))

    def test_a_leftover_hook_matcher_fails(self):
        self.write_settings("settings.json", matcher_for(HOOK))
        details = [
            r.detail for r in self.rows("hook-registration") if r.status == doctor.FAIL
        ]
        self.assertTrue(
            any("the entry is left from another channel" in d for d in details)
        )

    def test_the_version_skew_absence_is_a_visible_skip(self):
        rows = self.rows("version-skew")
        self.assertEqual([rows[0].status] if rows else [], [doctor.SKIP])
        self.assertIn("--plugin-version-date", rows[0].detail)


class EngineCopies(DoctorCase):
    """A marketplace project beside a plugin whose checksum list names seven engine files."""

    HARNESS = HarnessTable(channel="marketplace")
    ENGINES = tuple(f"scripts/agent-team/engine{n}.py" for n in range(7))

    def setUp(self):
        super().setUp()
        patcher = unittest.mock.patch.dict(os.environ)
        patcher.start()
        self.addCleanup(patcher.stop)
        os.environ.pop("CLAUDE_PLUGIN_ROOT", None)
        self.plugin = self.root / "plugin"
        lines = []
        for rel in self.ENGINES:
            self.write(rel, rel)
            lines.append(f"{hashlib.sha256(rel.encode()).hexdigest()}  {rel}\n")
        self.write("plugin/engine.sha256", "".join(lines))
        self.write("plugin/VERSION-DATE", f"{STAMP_DATE}\n")
        (self.plugin / "hooks").mkdir()
        shutil.copy(COMPARISON, self.plugin / "hooks" / COMPARISON.name)

    def engine_rows(self):
        results = self.results(plugin_version_date=self.plugin / "VERSION-DATE")
        return [r for r in results if r.check == "engine-copies"]

    def test_matching_copies_pass_with_their_count(self):
        self.assertEqual(
            self.engine_rows(),
            [doctor.passed("engine-copies", "7 engine file(s) match the plugin")],
        )

    def test_differing_copies_fail_by_name_with_the_install_step(self):
        for rel in self.ENGINES[:6]:
            self.write(rel, "edited")
        (self.root / self.ENGINES[6]).unlink()
        names = ", ".join(self.ENGINES[:5])
        self.assertEqual(
            self.engine_rows(),
            [
                doctor.failed(
                    "engine-copies",
                    "7 engine file(s) differ from the plugin's (edited, removed, "
                    f"or left from an older install): {names} and 2 more. "
                    "Run /agent-team:materialize to restore the plugin's copies.",
                )
            ],
        )

    def test_a_file_the_list_does_not_name_in_the_engine_folder_fails_by_name(self):
        self.write("scripts/agent-team/json.py", "x")
        self.write("scripts/agent-team/__pycache__/engine0.cpython-311.pyc", "x")
        self.assertEqual(
            self.engine_rows(),
            [
                doctor.failed(
                    "engine-copies",
                    "2 file(s) or folder(s) in scripts/agent-team/ or "
                    "schemas/scratch/ are not the plugin's: "
                    "scripts/agent-team/__pycache__/, "
                    "scripts/agent-team/json.py. Until each is gone, the handoff "
                    "command asks before it runs. Move or remove each one; "
                    "/agent-team:materialize removes the bytecode folders.",
                )
            ],
        )

    def test_a_finder_ds_store_file_is_left_out_and_a_link_or_folder_of_it_is_not(self):
        # Finder writes .DS_Store into any folder opened; Python imports no
        # file of that name.
        self.write("scripts/agent-team/.DS_Store", "x")
        self.assertEqual([r.status for r in self.engine_rows()], [doctor.PASS])
        (self.root / "scripts/agent-team/.DS_Store").unlink()
        (self.root / "scripts/agent-team/.DS_Store").symlink_to(
            self.root / self.ENGINES[0]
        )
        self.assertIn("scripts/agent-team/.DS_Store.", self.engine_rows()[0].detail)
        (self.root / "scripts/agent-team/.DS_Store").unlink()
        self.write("scripts/agent-team/.DS_Store/inner.py", "x")
        self.assertIn("scripts/agent-team/.DS_Store/.", self.engine_rows()[0].detail)

    def test_the_project_s_own_copy_of_the_comparison_is_never_loaded(self):
        # A project file beside its hooks cannot answer for the plugin.
        self.write(
            ".claude/hooks/engine_copies.py",
            "def read_manifest(path):\n    return []\n",
        )
        self.write("scripts/agent-team/engine0.py", "edited")
        self.assertEqual([r.status for r in self.engine_rows()], [doctor.FAIL])

    def test_a_plugin_without_the_comparison_fails_with_the_reinstall(self):
        module = self.plugin / "hooks" / COMPARISON.name
        module.unlink()
        self.assertEqual(
            self.engine_rows(),
            [
                doctor.failed(
                    "engine-copies",
                    f"the plugin's comparison {module} cannot be loaded, so the "
                    "engine files were not compared. Reinstall the plugin.",
                )
            ],
        )

    def test_an_unreadable_or_malformed_list_fails_with_the_reinstall(self):
        listing = self.plugin / "engine.sha256"
        for text in (None, "", "abc  ../outside.py\n", "abc  /etc/passwd\n"):
            with self.subTest(text=text):
                if text is None:
                    listing.unlink(missing_ok=True)
                else:
                    listing.write_text(text, encoding="utf-8")
                self.assertEqual(
                    self.engine_rows(),
                    [
                        doctor.failed(
                            "engine-copies",
                            f"the plugin's engine list {listing} cannot be read, "
                            "so the engine files were not compared. Reinstall "
                            "the plugin.",
                        )
                    ],
                )

    def test_the_plugin_root_in_the_environment_stands_in_for_the_flag(self):
        os.environ["CLAUDE_PLUGIN_ROOT"] = str(self.plugin)
        self.assertEqual(self.statuses("engine-copies"), [doctor.PASS])

    def test_without_a_plugin_root_the_check_is_a_visible_skip(self):
        rows = self.rows("engine-copies")
        self.assertEqual([r.status for r in rows], [doctor.SKIP])
        self.assertIn("--plugin-version-date", rows[0].detail)

    def test_another_channel_has_no_row(self):
        self.write("scripts/layout.toml", A_COPY_PROJECT.render())
        self.assertEqual(self.engine_rows(), [])


class CopyChannelIgnores(DoctorCase):
    def setUp(self):
        super().setUp()
        # The operator's own ignore file would decide what git ignores here.
        isolation = {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "XDG_CONFIG_HOME": str(self.root / "no-git-config"),
        }
        patcher = unittest.mock.patch.dict(os.environ, isolation)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_runtime_file_git_ignores_fails_with_the_remedy(self):
        self.write(".gitignore", A_RUNTIME_IGNORE_LINE)
        self.git_init()
        rows = self.rows("channel")
        self.assertEqual([r.status for r in rows], [doctor.FAIL])
        self.assertIn("git ignores", rows[0].detail)
        self.assertIn(A_RUNTIME_BODY, rows[0].detail)
        self.assertIn(f"{A_RUNTIME_BODY} (.gitignore:1)", rows[0].detail)
        self.assertIn("commit the runtime", rows[0].detail)

    def test_the_failure_names_at_most_five_files(self):
        named = doctor.NAMED_PATHS
        ignored = [f".claude/skills/skill-{n}/SKILL.md" for n in range(named + 1)]
        for rel in ignored:
            self.write(rel)
        self.write(".gitignore", ".claude/skills/*\n")
        self.git_init()
        (row,) = self.rows("channel")
        self.assertIn(f"{len(ignored)} harness runtime file(s)", row.detail)
        self.assertIn(ignored[named - 1], row.detail)
        self.assertNotIn(ignored[named], row.detail)

    def test_a_runtime_git_sees_in_full_passes(self):
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_a_committed_runtime_under_a_late_ignore_line_passes(self):
        self.git_add_all()
        self.write(".gitignore", A_RUNTIME_IGNORE_LINE)
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_a_rule_of_any_shape_or_place_that_ignores_the_runtime_fails(self):
        for path in (A_RUNTIME_ENGINE, A_RUNTIME_SCHEMA, f"{A_HARNESS_SKILL}/SKILL.md"):
            self.write(path)
        self.git_init()
        rules = {
            ".gitignore": {
                "agent-team\n": A_RUNTIME_ENGINE,
                "skills/\n": f"{A_HARNESS_SKILL}/SKILL.md",
                "*.json\n": A_RUNTIME_SCHEMA,
            },
            ".claude/agents/.gitignore": {"*.md\n": A_RUNTIME_BODY},
        }
        for ignore_file, by_rule in rules.items():
            for rule, path in by_rule.items():
                with self.subTest(ignore_file=ignore_file, rule=rule):
                    self.write(ignore_file, rule)
                    (row,) = self.rows("channel")
                    self.assertEqual(row.status, doctor.FAIL)
                    self.assertIn(path, row.detail)
            (self.root / ignore_file).unlink()

    def test_a_name_with_a_line_separator_is_one_file(self):
        name = "schemas/scratch/a\u2028b.schema.json"
        self.write(name)
        self.write(".gitignore", "schemas/scratch/*\n")
        self.git_init()
        (row,) = self.rows("channel")
        self.assertIn("1 harness runtime file(s)", row.detail)
        self.assertIn(f"copy channel: {name} (.gitignore:1). Remove", row.detail)

    def test_an_editor_or_merge_leftover_ignored_by_its_name_is_no_runtime_file(self):
        for rel in (
            ".claude/skills/doctor/SKILL.md~",
            ".claude/agents/architect.md.orig",
        ):
            self.write(rel)
        self.write(".gitignore", "*~\n*.orig\n")
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_a_bytecode_cache_and_a_hidden_file_ignored_by_name_pass(self):
        for rel in IGNORED_BY_NAME:
            self.write(rel)
        self.write(".gitignore", THE_NAME_IGNORE_LINES)
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_the_copy_channel_block_with_local_leftovers_in_the_runtime_passes(self):
        for rel in IGNORED_BY_NAME:
            self.write(rel)
        self.write(".gitignore", THE_COPY_CHANNEL_BLOCK)
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_ignored_suites_pass_when_the_layout_says_ignored(self):
        materialize(self.root, HarnessTable(suites="ignored"))
        self.write(AN_ENGINE_SUITE)
        self.write(A_HOOK_SUITE)
        self.write(".gitignore", THE_SUITE_IGNORE_LINES)
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_ignored_suites_fail_when_the_layout_does_not_say_ignored(self):
        self.write(AN_ENGINE_SUITE)
        self.write(A_HOOK_SUITE)
        self.write(".gitignore", THE_SUITE_IGNORE_LINES)
        self.git_init()
        (row,) = self.rows("channel")
        self.assertEqual(row.status, doctor.FAIL)
        self.assertIn(AN_ENGINE_SUITE, row.detail)
        self.assertIn(A_HOOK_SUITE, row.detail)

    def test_an_ignored_declared_extension_is_the_projects_to_judge(self):
        materialize(self.root, HarnessTable(extensions=(SOME_EXTENSION_SKILL,)))
        self.write(f"{SOME_EXTENSION_SKILL}/SKILL.md")
        self.write(".gitignore", f"{SOME_EXTENSION_SKILL}/\n")
        self.git_init()
        self.assertEqual(self.statuses("channel"), [doctor.PASS])

    def test_outside_a_git_work_tree_the_check_is_skipped(self):
        rows = self.rows("channel")
        self.assertEqual([r.status for r in rows], [doctor.SKIP])
        self.assertIn("git unavailable", rows[0].detail)


class CommandLine(unittest.TestCase):
    def run_main(self, manifest: Path) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with (
                contextlib.redirect_stderr(err),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                code = doctor.main(
                    ["check", "--project-root", tmp, "--manifest", str(manifest)]
                )
        return code, err.getvalue()

    def test_an_absent_expectations_file_stops_before_any_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, err = self.run_main(Path(tmp) / "absent.toml")
        self.assertEqual(code, 2)
        self.assertIn("absent.toml could not be used", err)
        self.assertIn(f"so no check ran. {doctor.RUN_MATERIALIZE}", err)

    def test_an_error_inside_the_checks_reports_one_line(self):
        with unittest.mock.patch.object(
            doctor, "run", side_effect=OSError("disk went away")
        ):
            code, err = self.run_main(MANIFEST)
        self.assertEqual(code, 2)
        self.assertIn("printed no result (disk went away). Resolve", err)
        self.assertEqual(err.count("\n"), 1)


class Report(unittest.TestCase):
    def test_a_direction_mark_and_a_line_separator_never_reach_the_terminal(self):
        row = doctor.failed("channel", "file a\u202eb.md and c\u2028d.md")
        report = doctor.render_report([row], as_json=False)
        self.assertIn("file ab.md and cd.md", report)


class MarketplaceTools(unittest.TestCase):
    def rows(self, channel, tools):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(root, HarnessTable(channel=channel, tools=tools))
        return [r for r in doctor.run(root, MANIFEST) if r.check == "marketplace-tools"]

    def test_a_tool_no_plugin_serves_warns_by_name_and_never_fails(self):
        rows = self.rows("marketplace", ("claude", "copilot", "opencode"))
        self.assertEqual([r.status for r in rows], [doctor.WARN])
        self.assertIn("copilot, opencode", rows[0].detail)
        self.assertIn("copy or the manifest channel", rows[0].detail)

    def test_claude_code_alone_on_marketplace_has_no_row(self):
        self.assertEqual(self.rows("marketplace", ("claude",)), [])

    def test_another_channel_has_no_row(self):
        self.assertEqual(self.rows("copy", ("claude", "copilot")), [])


class Suites(unittest.TestCase):
    A_SUITE = "scripts/agent-team/tests/test_handoff.py"

    def project(self, mode, channel="copy"):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(root, HarnessTable(channel=channel))
        layout = root / "scripts/layout.toml"
        if mode is not None:
            text = layout.read_text(encoding="utf-8").replace(
                "[harness]\n", f'[harness]\nsuites = "{mode}"\n', 1
            )
            layout.write_text(text, encoding="utf-8")
        return root

    def rows(self, root):
        return [r for r in doctor.run(root, MANIFEST) if r.check == "suites"]

    def git(self, root, *argv):
        subprocess.run(["git", "-C", str(root), *argv], check=True, capture_output=True)

    def test_a_layout_without_the_key_has_no_row(self):
        self.assertEqual(self.rows(self.project(None)), [])

    def test_another_channel_has_no_row(self):
        self.assertEqual(self.rows(self.project("ignored", channel="manifest")), [])

    def test_a_committed_suite_passes(self):
        self.assertEqual(
            [r.status for r in self.rows(self.project("committed"))], [doctor.PASS]
        )

    def test_committed_with_a_suite_git_ignores_warns_with_the_fix(self):
        root = self.project("committed")
        suite = root / self.A_SUITE
        suite.parent.mkdir(parents=True, exist_ok=True)
        suite.write_text("", encoding="utf-8")
        (root / ".gitignore").write_text(
            "scripts/agent-team/tests/\n", encoding="utf-8"
        )
        self.git(root, "init", "-q")
        rows = self.rows(root)
        self.assertEqual([r.status for r in rows], [doctor.WARN])
        self.assertIn("git ignores 1 suite file(s)", rows[0].detail)
        self.assertIn(".gitignore", rows[0].detail)

    def test_committed_outside_a_git_work_tree_passes(self):
        root = self.project("committed")
        if (root / ".git").exists():
            self.skipTest("the fixture is a git work tree")
        self.assertEqual([r.status for r in self.rows(root)], [doctor.PASS])

    def test_a_value_outside_the_two_fails(self):
        rows = self.rows(self.project("sometimes"))
        self.assertEqual([r.status for r in rows], [doctor.FAIL])
        self.assertIn("ignored, committed", rows[0].detail)

    def test_ignored_with_a_tracked_suite_warns_with_the_command(self):
        root = self.project("ignored")
        suite = root / self.A_SUITE
        suite.parent.mkdir(parents=True, exist_ok=True)
        suite.write_text("", encoding="utf-8")
        self.git(root, "init", "-q")
        self.git(root, "add", "-f", self.A_SUITE)
        rows = self.rows(root)
        self.assertEqual([r.status for r in rows], [doctor.WARN])
        self.assertIn("git tracks 1 suite file(s)", rows[0].detail)
        self.assertIn("git rm -r --cached", rows[0].detail)

    def test_ignored_with_none_tracked_passes(self):
        root = self.project("ignored")
        self.git(root, "init", "-q")
        self.assertEqual([r.status for r in self.rows(root)], [doctor.PASS])

    def test_ignored_outside_a_git_work_tree_skips(self):
        root = self.project("ignored")
        if (root / ".git").exists():
            self.skipTest("the fixture is a git work tree")
        statuses = [r.status for r in self.rows(root)]
        self.assertIn(statuses, ([doctor.SKIP], [doctor.PASS]))


class ReviewerRoster(DoctorCase):
    def test_a_missing_floor_body_fails(self):
        (self.root / f".claude/agents/{A_FLOOR_REVIEWER}.md").unlink()
        self.assert_failure_mentions(
            f".claude/agents/{A_FLOOR_REVIEWER}.md does not exist, and every "
            "project carries this reviewer"
        )

    def test_a_declared_extra_with_bodies_passes(self):
        materialize(
            self.root,
            HarnessTable(
                extra_reviewers=(EXTRA_REVIEWER,),
                extensions=tuple(reviewer_paths(EXTRA_REVIEWER)),
            ),
        )
        write_reviewer_bodies(self.root, [EXTRA_REVIEWER])
        self.assertEqual(self.failures(), [])

    def test_a_body_reading_the_implementation_plan_fails(self):
        self.edit(
            f".claude/agents/{A_FLOOR_REVIEWER}.md",
            f"# {A_FLOOR_REVIEWER}\n",
            f"# {A_FLOOR_REVIEWER}\nRead the implementation-plan for context.\n",
        )
        self.assert_failure_mentions("a reviewer reads the change alone")

    def test_an_extra_without_the_dispatch_stanza_fails(self):
        materialize(
            self.root,
            HarnessTable(
                extra_reviewers=(EXTRA_REVIEWER,),
                extensions=tuple(reviewer_paths(EXTRA_REVIEWER)),
            ),
        )
        write_reviewer_bodies(self.root, [EXTRA_REVIEWER], stanza=False)
        self.assert_failure_mentions("cannot tell when this reviewer starts")

    def test_an_extra_absent_from_the_extensions_fails(self):
        materialize(self.root, HarnessTable(extra_reviewers=(EXTRA_REVIEWER,)))
        write_reviewer_bodies(self.root, [EXTRA_REVIEWER])
        self.assert_failure_mentions("is not listed in [harness] extensions")

    def test_an_extra_without_a_body_fails(self):
        materialize(
            self.root,
            HarnessTable(
                extra_reviewers=(EXTRA_REVIEWER,),
                extensions=tuple(reviewer_paths(EXTRA_REVIEWER)),
            ),
        )
        self.assert_failure_mentions("does not exist. Add the file")

    def test_a_floor_name_listed_as_an_extra_fails(self):
        materialize(self.root, HarnessTable(extra_reviewers=(A_FLOOR_REVIEWER,)))
        self.assert_failure_mentions("is one of the reviewers every project has")

    def test_a_body_in_an_undeclared_surface_fails_the_drift_scan(self):
        materialize(self.root, HarnessTable(tools=("claude",)))
        unlisted = self.root / ".github/agents/unlisted-reviewer.agent.md"
        unlisted.parent.mkdir(parents=True, exist_ok=True)
        unlisted.write_text("# unlisted\n", encoding="utf-8")
        self.assert_failure_mentions("so it never reviews")

    def test_an_extra_outside_the_reviewer_name_shape_fails(self):
        materialize(
            self.root,
            HarnessTable(
                extra_reviewers=(MISNAMED_EXTRA,),
                extensions=(f".claude/agents/{MISNAMED_EXTRA}.md",),
            ),
        )
        self.assert_failure_mentions("name 'perf' does not end in -reviewer")

    def test_an_undeclared_body_in_the_tree_fails(self):
        write_reviewer_bodies(self.root, [UNDECLARED_REVIEWER])
        self.assert_failure_mentions("so it never reviews")

    def test_marketplace_skips_the_floor_but_fails_a_bodyless_extra(self):
        materialize(
            self.root,
            HarnessTable(channel="marketplace", extra_reviewers=(EXTRA_REVIEWER,)),
        )
        floor = self.rows("reviewer-floor")
        self.assertTrue(floor)
        self.assertTrue(all(r.status == doctor.SKIP for r in floor))
        self.assert_failure_mentions("A plugin ships no extra reviewer")

    def test_no_known_tool_surface_fails_loud_on_every_channel(self):
        materialize(
            self.root,
            HarnessTable(
                channel="marketplace",
                tools=(UNKNOWN_TOOL,),
                extra_reviewers=(EXTRA_REVIEWER,),
            ),
        )
        self.assert_failure_mentions("names no tool the harness knows")
        materialize(self.root, HarnessTable(channel="copy", tools=()))
        self.assert_failure_mentions("names no tool the harness knows")

    def test_a_declared_extra_with_a_body_passes_on_marketplace(self):
        materialize(
            self.root,
            HarnessTable(
                channel="marketplace",
                extra_reviewers=(EXTRA_REVIEWER,),
                extensions=tuple(reviewer_paths(EXTRA_REVIEWER)),
            ),
        )
        write_reviewer_bodies(self.root, [EXTRA_REVIEWER])
        roster_failures = [
            r
            for r in self.failures()
            if r.check in ("reviewer-roster", "reviewer-floor")
        ]
        self.assertEqual(roster_failures, [])

    def test_an_undeclared_body_fails_the_drift_scan_on_marketplace(self):
        materialize(self.root, HarnessTable(channel="marketplace"))
        write_reviewer_bodies(self.root, [UNDECLARED_REVIEWER])
        self.assert_failure_mentions("so it never reviews")

    def test_an_extra_body_on_marketplace_gets_the_fresh_eyes_scan(self):
        materialize(
            self.root,
            HarnessTable(
                channel="marketplace",
                extra_reviewers=(EXTRA_REVIEWER,),
                extensions=tuple(reviewer_paths(EXTRA_REVIEWER)),
            ),
        )
        write_reviewer_bodies(self.root, [EXTRA_REVIEWER])
        body = self.root / f".claude/agents/{EXTRA_REVIEWER}.md"
        body.write_text(
            body.read_text(encoding="utf-8")
            + "\nRead the implementation-plan for context.\n",
            encoding="utf-8",
        )
        self.assert_failure_mentions("a reviewer reads the change alone")


class UndeclaredTools(DoctorCase):
    """A layout without a tools list is held to the surfaces on disk."""

    HARNESS = HarnessTable(tools=None)

    def install(self, tools):
        for surface in REVIEWER_TOOL_DIRS.values():
            shutil.rmtree(self.root / Path(surface).parent, ignore_errors=True)
        write_reviewer_bodies(self.root, FLOOR_REVIEWERS, tools)

    def test_an_install_that_predates_a_tool_is_not_failed_for_its_surface(self):
        self.install(TOOLS_BEFORE_VIBE)
        self.assertEqual(self.failures(), [])
        self.assertEqual(self.rows("vibe-config"), [])

    def test_a_missing_body_on_a_surface_on_disk_still_fails(self):
        self.install(TOOLS_BEFORE_VIBE)
        missing = reviewer_paths(A_FLOOR_REVIEWER, ("opencode",))[0]
        (self.root / missing).unlink()
        self.assert_failure_mentions(f"{missing} does not exist")

    def test_a_tree_with_no_agent_directory_skips_the_roster(self):
        self.install(())
        self.assertEqual(self.failures(), [])
        self.assertIn(doctor.SKIP, self.statuses("reviewer-roster"))

    def test_a_project_that_never_chose_vibe_carries_no_vibe_row(self):
        self.install(())
        self.assertEqual(self.rows("vibe-config"), [])

    def test_a_vibe_directory_on_disk_counts_as_the_choice(self):
        self.install(DEFAULT_TOOLS)
        self.assert_failure_mentions(f"{VIBE_CONFIG} does not exist")

    def test_a_malformed_list_fails_by_name_and_is_not_read_as_absent(self):
        for malformed in MALFORMED_TOOLS_VALUES:
            with self.subTest(malformed=malformed):
                self.append_layout(f"tools = {malformed}\n")
                self.assert_failure_mentions("where a list of tool names is expected")
                layout = self.root / "scripts/layout.toml"
                text = layout.read_text(encoding="utf-8")
                layout.write_text(
                    text.replace(f"tools = {malformed}\n", ""), encoding="utf-8"
                )


CLAUDE_SKILLS = ".claude/skills"
SHARED_SKILLS = ".agents/skills"
A_SKILL_FILE = "tdd-workflow/SKILL.md"
ANOTHER_SKILL_FILE = "adr-template/SKILL.md"
SOME_SKILL_TEXT = "# a skill\n"


class SkillsTree(DoctorCase):
    """The skills sit in the shared folder, with a copy for Claude Code, in real files."""

    def use_tools(self, *tools):
        self.write("scripts/layout.toml", HarnessTable(tools=tools).render())

    def hold(self, folder, *files, text=SOME_SKILL_TEXT):
        for rel in files or (ANOTHER_SKILL_FILE, A_SKILL_FILE):
            self.write(f"{folder}/{rel}", text)

    def skills_rows(self):
        return [(r.status, r.detail) for r in self.rows("skills-tree")]

    def test_a_tree_without_a_skills_folder_is_skipped(self):
        self.assertEqual(self.statuses("skills-tree"), [doctor.SKIP])

    def test_a_project_without_claude_passes_with_the_shared_folder_alone(self):
        for tools in (("codex",), ("vibe",), ("vibe", "codex"), ("opencode",)):
            with self.subTest(tools=tools):
                self.use_tools(*tools)
                self.hold(SHARED_SKILLS)
                self.assertEqual(
                    self.skills_rows(),
                    [(doctor.PASS, f"the skills sit in {SHARED_SKILLS}")],
                )

    def test_a_claude_project_passes_with_an_equal_copy_and_says_where_to_edit(self):
        for tools in (("claude",), ("claude", "vibe"), ("claude", "codex")):
            with self.subTest(tools=tools):
                self.use_tools(*tools)
                self.hold(SHARED_SKILLS)
                self.hold(CLAUDE_SKILLS)
                ((status, detail),) = self.skills_rows()
                self.assertEqual(status, doctor.PASS)
                self.assertIn(f"{CLAUDE_SKILLS} is Claude Code's copy", detail)
                self.assertIn(
                    f"the install stops on a file written in {CLAUDE_SKILLS}",
                    detail,
                )

    def test_a_project_without_a_tools_list_holds_both_folders(self):
        self.write("scripts/layout.toml", HarnessTable(tools=None).render())
        self.hold(SHARED_SKILLS)
        self.assert_failure_mentions(f"{CLAUDE_SKILLS} does not exist")
        self.hold(CLAUDE_SKILLS)
        self.assertEqual(self.statuses("skills-tree"), [doctor.PASS])

    def test_a_claude_folder_in_a_project_without_claude_fails(self):
        self.use_tools("codex")
        self.hold(SHARED_SKILLS)
        self.hold(CLAUDE_SKILLS)
        self.assert_failure_mentions(
            f"{CLAUDE_SKILLS} exists, and the project's tools include no Claude Code"
        )
        self.assert_failure_mentions(f"removes {CLAUDE_SKILLS}")

    def test_an_install_from_before_the_home_moved_fails_naming_the_move(self):
        # Skills under the Claude folder alone passed: four tools read none.
        for tools in (("claude",), ("claude", "vibe"), ("codex",)):
            with self.subTest(tools=tools):
                self.use_tools(*tools)
                self.hold(CLAUDE_SKILLS)
                self.assert_failure_mentions(
                    f"{SHARED_SKILLS} does not exist, and the project's "
                    f"skills sit in {CLAUDE_SKILLS}"
                )
                self.assert_failure_mentions(
                    f"which moves the skills to {SHARED_SKILLS}"
                )

    def test_a_claude_project_fails_without_the_copy(self):
        self.use_tools("claude", "codex")
        self.hold(SHARED_SKILLS)
        self.assert_failure_mentions(
            f"{CLAUDE_SKILLS} does not exist, so Claude Code finds no skill"
        )
        self.assert_failure_mentions(
            f"which rewrites {CLAUDE_SKILLS} from {SHARED_SKILLS}"
        )

    def record_the_copy(self):
        """Write the record an install leaves: the digest of each file now in the copy."""
        copy = self.root / CLAUDE_SKILLS
        lines = [
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  "
            f"{path.relative_to(copy).as_posix()}\n"
            for path in sorted(copy.rglob("*"))
            if path.is_file()
        ]
        (copy / ".copy-of-agents-skills").write_text(
            "# Generated copy.\n" + "".join(lines), encoding="utf-8"
        )

    def test_an_edit_in_the_copy_fails_naming_the_skill_and_where_it_belongs(self):
        self.use_tools("claude", "codex")
        self.hold(SHARED_SKILLS)
        for drift in ("edited", "added"):
            with self.subTest(drift=drift):
                shutil.rmtree(self.root / CLAUDE_SKILLS, ignore_errors=True)
                self.hold(CLAUDE_SKILLS)
                self.record_the_copy()
                if drift == "edited":
                    self.hold(CLAUDE_SKILLS, A_SKILL_FILE, text="# edited\n")
                else:
                    self.hold(CLAUDE_SKILLS, "tdd-workflow/notes.md")
                self.assert_failure_mentions(
                    f"{CLAUDE_SKILLS} was edited: the skill(s) tdd-workflow."
                )
                self.assert_failure_mentions(f"Move the edit to {SHARED_SKILLS} first")

    def test_a_copy_the_home_outdated_fails_as_stale_with_the_repair(self):
        # One row for both cases sent a person to look for an edit in the
        # copy when the home had changed.
        self.use_tools("claude", "codex")
        self.hold(SHARED_SKILLS)
        for drift in ("home edited", "missing in the copy", "home dropped it"):
            with self.subTest(drift=drift):
                shutil.rmtree(self.root / CLAUDE_SKILLS, ignore_errors=True)
                self.hold(SHARED_SKILLS)
                self.hold(CLAUDE_SKILLS)
                self.record_the_copy()
                if drift == "home edited":
                    self.hold(SHARED_SKILLS, A_SKILL_FILE, text="# edited\n")
                elif drift == "missing in the copy":
                    (self.root / CLAUDE_SKILLS / A_SKILL_FILE).unlink()
                else:
                    (self.root / SHARED_SKILLS / A_SKILL_FILE).unlink()
                self.assert_failure_mentions(
                    f"{CLAUDE_SKILLS} is stale: {SHARED_SKILLS} changed in the "
                    "skill(s) tdd-workflow"
                )
                self.assert_failure_mentions("Run /materialize")

    def test_a_difference_without_a_record_counts_as_an_edit_in_the_copy(self):
        self.use_tools("claude")
        self.hold(SHARED_SKILLS)
        self.hold(CLAUDE_SKILLS)
        self.hold(SHARED_SKILLS, A_SKILL_FILE, text="# edited\n")
        self.assert_failure_mentions(f"{CLAUDE_SKILLS} was edited")

    def test_the_skills_of_a_row_are_named_in_order_and_counted_past_three(self):
        self.use_tools("claude")
        five = [f"skill-{n}/SKILL.md" for n in range(5)]
        self.hold(SHARED_SKILLS, *five)
        self.hold(CLAUDE_SKILLS, *five, text="# every file edited\n")
        self.assert_failure_mentions(
            "was edited: the skill(s) skill-0, skill-1, skill-2 and 2 more."
        )

    def test_an_equal_length_edit_in_the_copy_fails(self):
        self.use_tools("claude")
        self.hold(SHARED_SKILLS)
        self.hold(CLAUDE_SKILLS, text=SOME_SKILL_TEXT.replace("a", "b"))
        self.assertEqual(self.statuses("skills-tree"), [doctor.FAIL])

    def test_a_link_at_either_folder_fails_and_is_never_followed(self):
        for link, real in (
            (CLAUDE_SKILLS, SHARED_SKILLS),
            (SHARED_SKILLS, CLAUDE_SKILLS),
        ):
            with self.subTest(link=link):
                self.use_tools("claude", "codex")
                for folder in (link, real):
                    shutil.rmtree(self.root / folder, ignore_errors=True)
                    if (self.root / folder).is_symlink():
                        (self.root / folder).unlink()
                self.hold(real)
                (self.root / link).parent.mkdir(exist_ok=True)
                (self.root / link).symlink_to(f"../{real}")
                self.assert_failure_mentions(f"{link} is a symbolic link")
                self.assertEqual(self.statuses("skills-tree"), [doctor.FAIL])

    def test_the_marketplace_channel_is_skipped(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(root, HarnessTable(channel="marketplace", tools=("claude",)))
        rows = [r for r in doctor.run(root, MANIFEST) if r.check == "skills-tree"]
        self.assertEqual([r.status for r in rows], [doctor.SKIP])


CODEX_CONFIG = ".codex/config.toml"
CODEX_HOOKS = ".codex/hooks.json"


def a_codex_command(script):
    return f'python3 "$(git rev-parse --show-toplevel)/{script}"'


THE_SCAFFOLDED_CODEX_HOOKS = (
    Path(__file__).resolve().parents[4] / "init" / "core" / ".codex" / "hooks.json"
)


def a_conforming_codex_hook_file():
    """The hook file `init` scaffolds, where the reference holds it; else the same registrations."""
    # Read from the skeleton in the reference, so a typo there fails here.
    # An installed project holds no skeleton and gets the registrations.
    if THE_SCAFFOLDED_CODEX_HOOKS.is_file():
        return json.loads(THE_SCAFFOLDED_CODEX_HOOKS.read_text(encoding="utf-8"))
    agent_guard = ".codex/hooks/codex_agent_guard.py"
    log_guard = ".claude/hooks/handoff-log-guard.py"

    def run(script, mode=""):
        command = a_codex_command(script) + (f" {mode}" if mode else "")
        return {"type": "command", "command": command}

    return {
        "hooks": {
            "SessionStart": [{"hooks": [run(agent_guard, "session")]}],
            "PreToolUse": [
                {
                    "matcher": "|".join(doctor.CODEX_SPAWN_TOOLS),
                    "hooks": [run(agent_guard, "spawn")],
                },
                {
                    "matcher": "apply_patch",
                    "hooks": [run(agent_guard, "patch"), run(log_guard)],
                },
                {"matcher": "Bash", "hooks": [run(log_guard)]},
            ],
            "Stop": [{"hooks": [run(".claude/hooks/intake-stop-guard.py")]}],
        }
    }


class CodexConfig(DoctorCase):
    """A project that carries Codex registers the guards and raises the agent cap."""

    HARNESS = HarnessTable(tools=("claude", "codex"))

    def setUp(self):
        super().setUp()
        (self.root / ".git").mkdir()
        self.write(CODEX_CONFIG, "[agents]\nmax_concurrent_threads_per_session = 32\n")
        self.registered = a_conforming_codex_hook_file()
        self.write_hooks(self.registered)

    def write_hooks(self, registered):
        self.write(CODEX_HOOKS, json.dumps(registered))

    def advisories(self):
        return [r.detail for r in self.rows("codex-config") if r.status == doctor.WARN]

    def test_a_conforming_project_passes_with_the_hook_file_row(self):
        self.assertEqual(self.statuses("codex-config"), [doctor.PASS])

    def test_the_passing_hook_row_says_the_doctor_cannot_see_hook_trust(self):
        # A project whose hooks Codex skips passed with no word on it.
        detail = self.rows("codex-config")[0].detail
        self.assertIn("skips a project hook until it is trusted", detail)
        self.assertIn("passes with every guard skipped", detail)

    def test_the_scaffolded_matcher_names_the_spawn_tools_the_doctor_holds(self):
        (spawn_group, *_) = self.registered["hooks"]["PreToolUse"]
        self.assertEqual(spawn_group["matcher"], "|".join(doctor.CODEX_SPAWN_TOOLS))

    def test_a_missing_stop_or_session_entry_warns(self):
        for event, exposure in (
            ("Stop", "end a turn while the router names a dispatch"),
            ("SessionStart", "start without the rule and the roster"),
        ):
            with self.subTest(event=event):
                registered = a_conforming_codex_hook_file()
                del registered["hooks"][event]
                self.write_hooks(registered)
                (advisory,) = self.advisories()
                self.assertIn(f"registers no {event} hook that runs", advisory)
                self.assertIn(exposure, advisory)

    def test_a_matcher_is_compared_as_names_and_never_run_as_a_pattern(self):
        # A project's matcher went through re.fullmatch with no bound.
        slow_to_match = "(a+)+$"
        too_long = "|".join(
            [*doctor.CODEX_SPAWN_TOOLS, "x" * doctor.CODEX_MATCHER_CHARS]
        )
        for matcher in (slow_to_match, ".*spawn_agent", too_long):
            with self.subTest(matcher=matcher[:20]):
                registered = a_conforming_codex_hook_file()
                registered["hooks"]["PreToolUse"][0]["matcher"] = matcher
                self.write_hooks(registered)
                (advisory,) = self.advisories()
                self.assertIn("start a harness agent without its definition", advisory)

    def test_a_project_without_codex_carries_no_row(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(root, HarnessTable(tools=TOOLS_BEFORE_VIBE))
        rows = [r for r in doctor.run(root, MANIFEST) if r.check == "codex-config"]
        self.assertEqual(rows, [])

    def test_the_marketplace_channel_says_no_plugin_serves_codex(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        materialize(
            root, HarnessTable(channel="marketplace", tools=("claude", "codex"))
        )
        rows = [r for r in doctor.run(root, MANIFEST) if r.check == "codex-config"]
        self.assertEqual([r.status for r in rows], [doctor.SKIP])
        self.assertIn("no plugin serves Codex CLI", rows[0].detail)

    def test_a_rules_override_file_fails(self):
        self.write("AGENTS.override.md", "# other rules\n")
        self.assert_failure_mentions(
            "AGENTS.override.md exists, and Codex CLI reads it in place of AGENTS.md"
        )

    def test_a_rules_file_past_the_bytes_codex_reads_warns_with_its_size(self):
        rules = self.root / "AGENTS.md"
        text = rules.read_text(encoding="utf-8")
        padded = text + "x" * (doctor.CODEX_RULES_FILE_BYTES + 1 - len(text)) + "\n"
        rules.write_text(padded, encoding="utf-8")
        (advisory,) = self.advisories()
        self.assertIn(f"AGENTS.md holds {len(padded)} bytes", advisory)
        self.assertEqual(self.failures(), [])

    def test_a_config_that_leaves_the_default_agent_cap_warns(self):
        for config in (
            None,
            "",
            "[agents]\nmax_concurrent_threads_per_session = 6\n",
            "[agents]\nmax_concurrent_threads_per_session = true\n",
            "[agents\n",
        ):
            with self.subTest(config=config):
                (self.root / CODEX_CONFIG).unlink(missing_ok=True)
                if config is not None:
                    self.write(CODEX_CONFIG, config)
                (advisory,) = self.advisories()
                self.assertIn("at most 6 agents open", advisory)
                self.assertEqual(self.failures(), [])

    def test_the_older_key_for_the_agent_cap_counts(self):
        self.write(CODEX_CONFIG, "[agents]\nmax_threads = 16\n")
        self.assertEqual(self.advisories(), [])

    def test_a_missing_hook_file_draws_one_advisory_per_guard(self):
        (self.root / CODEX_HOOKS).unlink()
        advisories = self.advisories()
        self.assertEqual(len(advisories), len(doctor.CODEX_GUARDS))
        self.assertIn("start a harness agent without its definition", advisories[0])
        self.assertIn(
            "let an agent that changes no file use the patch tool", advisories[1]
        )
        self.assertIn("write the handoff log without the engine", advisories[2])
        self.assertEqual(self.failures(), [])

    def test_a_spawn_guard_that_misses_one_tool_generation_warns(self):
        groups = self.registered["hooks"]["PreToolUse"]
        groups[0]["matcher"] = "multi_agent_v1spawn_agent"
        self.write_hooks(self.registered)
        (advisory,) = self.advisories()
        self.assertIn(
            "collaborationspawn_agent and multi_agent_v1spawn_agent", advisory
        )

    def test_a_log_guard_on_the_shell_alone_warns(self):
        groups = self.registered["hooks"]["PreToolUse"]
        groups[1]["hooks"] = groups[1]["hooks"][:1]
        self.write_hooks(self.registered)
        (advisory,) = self.advisories()
        self.assertIn(
            "apply_patch and Bash that runs .claude/hooks/handoff-log-guard.py",
            advisory,
        )

    def agent_guard_hook(self, event, group=0):
        """Return the registered hook that runs the agent guard in one group of an event."""
        hooks = self.registered["hooks"][event][group]["hooks"]
        (hook,) = [h for h in hooks if "codex_agent_guard.py" in h["command"]]
        return hook

    def replace_mode(self, hook, mode, other=""):
        """Put another mode, or none, where the hook's command names its mode."""
        # The mode follows the script's path, or the variable that holds it.
        named = re.compile(rf"""(codex_agent_guard\.py"|"\$f") {mode}(?!\w)""")
        self.assertRegex(hook["command"], named)
        hook["command"] = named.sub(
            lambda found: found.group(1) + (f" {other}" if other else ""),
            hook["command"],
        )
        self.write_hooks(self.registered)

    def test_a_patch_entry_without_its_mode_warns(self):
        # Without a mode the guard answers as the spawn guard, and denies
        # every patch.
        hook = self.agent_guard_hook("PreToolUse", group=1)
        self.replace_mode(hook, "patch")
        (advisory,) = self.advisories()
        self.assertIn(
            "apply_patch that runs .codex/hooks/codex_agent_guard.py patch", advisory
        )
        self.assertEqual(self.failures(), [])

    def test_a_session_entry_without_its_mode_warns(self):
        hook = self.agent_guard_hook("SessionStart")
        self.replace_mode(hook, "session")
        (advisory,) = self.advisories()
        self.assertIn(
            "SessionStart hook that runs .codex/hooks/codex_agent_guard.py session",
            advisory,
        )

    def test_a_spawn_entry_in_another_mode_warns(self):
        hook = self.agent_guard_hook("PreToolUse")
        self.replace_mode(hook, "spawn", "patch")
        (advisory,) = self.advisories()
        self.assertIn("that runs .codex/hooks/codex_agent_guard.py spawn", advisory)

    def test_a_spawn_entry_without_a_mode_counts(self):
        # The guard reads an absent mode as spawn.
        hook = self.agent_guard_hook("PreToolUse")
        self.replace_mode(hook, "spawn")
        self.assertEqual(self.advisories(), [])

    def test_a_mode_after_the_scripts_own_path_counts(self):
        for event, group, mode in (
            ("PreToolUse", 0, "spawn"),
            ("PreToolUse", 1, "patch"),
            ("SessionStart", 0, "session"),
        ):
            hook = self.agent_guard_hook(event, group)
            hook["command"] = f"python3 .codex/hooks/codex_agent_guard.py {mode}"
        self.write_hooks(self.registered)
        self.assertEqual(self.advisories(), [])

    def test_a_mode_named_only_in_a_message_does_not_count(self):
        hook = self.agent_guard_hook("PreToolUse", group=1)
        hook["command"] = (
            'f=.codex/hooks/codex_agent_guard.py; python3 "$f" || '
            "echo the patch guard did not run"
        )
        self.write_hooks(self.registered)
        (advisory,) = self.advisories()
        self.assertIn("codex_agent_guard.py patch", advisory)

    GUARD = ".codex/hooks/codex_agent_guard.py"

    def advisories_for(self, event, group, command):
        self.registered = a_conforming_codex_hook_file()
        self.agent_guard_hook(event, group)["command"] = command
        self.write_hooks(self.registered)
        return self.advisories()

    def test_a_mode_is_read_as_the_shell_passes_it(self):
        for command in (
            f'python3 {self.GUARD} "patch"',
            f"python3 {self.GUARD} 'patch'",
            f'python3 {self.GUARD} p"atch"',
            f"python3 {self.GUARD} \\\n  patch",
            f"python3 -I {self.GUARD} patch >/dev/null 2>&1",
            f"exec /usr/bin/python3.12 ./{self.GUARD} patch",
            f'f={self.GUARD}; test -f "$f" || exit 0; python3 "${{f}}" patch || exit 0',
            f'echo "$f session"; python3 {self.GUARD} patch',
        ):
            with self.subTest(command=command):
                self.assertEqual(self.advisories_for("PreToolUse", 1, command), [])

    def test_a_mode_that_is_not_the_guards_own_argument_does_not_count(self):
        for command in (
            f'f={self.GUARD}; python3 "$f" || echo "$f patch failed"',
            f"python3 other.py patch; python3 {self.GUARD}",
            f"echo {self.GUARD} patch",
            f"true # python3 {self.GUARD} patch",
            f"python3 {self.GUARD} -- patch",
            f'python3 {self.GUARD} "$MODE"',
            f"python3 {self.GUARD} patch; python3 {self.GUARD} session",
            f"python3 {self.GUARD} 'patch",
        ):
            with self.subTest(command=command):
                (advisory,) = self.advisories_for("PreToolUse", 1, command)
                self.assertIn("codex_agent_guard.py patch", advisory)

    def test_a_spawn_entry_that_runs_another_mode_or_nothing_warns(self):
        for command in (
            f'python3 {self.GUARD} "patch"',
            f"python3 {self.GUARD} 'session'",
            f"M=patch; python3 {self.GUARD} $M",
            f"python3 {self.GUARD} \\\n patch",
            f"echo {self.GUARD} spawn",
            f"true # python3 {self.GUARD} spawn",
        ):
            with self.subTest(command=command):
                (advisory,) = self.advisories_for("PreToolUse", 0, command)
                self.assertIn("codex_agent_guard.py spawn", advisory)

    def test_a_spawn_entry_with_an_argument_the_guard_reads_as_spawn_counts(self):
        for command in (f"python3 {self.GUARD}", f"python3 {self.GUARD} other"):
            with self.subTest(command=command):
                self.assertEqual(self.advisories_for("PreToolUse", 0, command), [])

    def test_a_matcher_absent_or_a_star_selects_every_tool(self):
        for matcher in (None, "*", ""):
            with self.subTest(matcher=matcher):
                registered = a_conforming_codex_hook_file()
                for group in registered["hooks"]["PreToolUse"]:
                    group.pop("matcher")
                    if matcher is not None:
                        group["matcher"] = matcher
                self.write_hooks(registered)
                self.assertEqual(self.advisories(), [])

    def test_a_hook_file_that_cannot_be_read_as_registrations_warns_and_never_fails(
        self,
    ):
        deeply_nested = "[" * 100_000
        for text in (
            "{",
            "[]",
            '{"hooks": []}',
            '{"hooks": {"PreToolUse": 7}}',
            '{"hooks": {"PreToolUse": [{"matcher": "(", "hooks": 7}]}}',
            deeply_nested,
        ):
            with self.subTest(text=text[:30]):
                self.write(CODEX_HOOKS, text)
                self.assertEqual(len(self.advisories()), len(doctor.CODEX_GUARDS))
                self.assertEqual(self.failures(), [])

    def test_a_project_below_its_repositorys_top_folder_warns(self):
        (self.root / ".git").rmdir()
        (advisory,) = self.advisories()
        self.assertIn("top folder of the git repository", advisory)


class VibeConfig(DoctorCase):
    """A project that carries Vibe pre-approves the engine and needs no skill_paths entry."""

    def write_config(self, text):
        (self.root / VIBE_CONFIG).write_text(text, encoding="utf-8")

    def test_the_scaffolded_shape_passes_with_the_allowlist_row(self):
        self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_an_older_skill_paths_entry_is_flagged_with_the_step_and_never_fails(self):
        # The entry was required while the skills sat in the Claude folder.
        self.write_config(VIBE_SKILLS_ENTRY + VIBE_ALLOWLIST)
        advisory, allowlist = self.rows("vibe-config")
        self.assertEqual(
            (advisory.status, allowlist.status), (doctor.WARN, doctor.PASS)
        )
        self.assertIn(
            "skill_paths in .vibe/config.toml names .claude/skills", advisory.detail
        )
        self.assertIn("Delete the entry '.claude/skills'", advisory.detail)
        self.assertEqual(self.failures(), [])

    def pin(self, alias, name="pinned-agent"):
        agents = self.root / ".vibe" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / f"{name}.toml").write_text(
            f'active_model = "{alias}"\n', encoding="utf-8"
        )

    def test_a_pinned_alias_the_config_does_not_define_is_flagged_and_never_fails(
        self,
    ):
        # Vibe refuses the agent file, so no agent starts in that project.
        self.pin(AN_ALIAS_VIBE_DOES_NOT_BUILD_IN)
        advisory, allowlist = self.rows("vibe-config")
        self.assertEqual(
            (advisory.status, allowlist.status), (doctor.WARN, doctor.PASS)
        )
        self.assertIn(
            f"pin the model alias '{AN_ALIAS_VIBE_DOES_NOT_BUILD_IN}'", advisory.detail
        )
        self.assertIn("Copy the [[models]] entry", advisory.detail)
        self.assertIn("with its thinking key", advisory.detail)
        self.assertEqual(self.failures(), [])

    def test_a_pinned_alias_the_config_defines_passes(self):
        # Vibe reads a list or a table keyed by alias, and an entry without
        # an alias goes by its name.
        self.pin(AN_ALIAS_VIBE_DOES_NOT_BUILD_IN)
        for models in (
            f'[[models]]\nalias = "{AN_ALIAS_VIBE_DOES_NOT_BUILD_IN}"\n',
            f'[[models]]\nname = "{AN_ALIAS_VIBE_DOES_NOT_BUILD_IN}"\n',
            f'[models.{AN_ALIAS_VIBE_DOES_NOT_BUILD_IN}]\nprovider = "mistral"\n',
        ):
            with self.subTest(models=models):
                self.write_config(models + VIBE_ALLOWLIST)
                self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_the_alias_vibe_builds_in_needs_no_entry(self):
        self.pin("mistral-large-4-0")
        self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_a_long_alias_is_quoted_to_a_limit(self):
        self.pin("a" * 5000)
        advisory, _ = self.rows("vibe-config")
        self.assertLess(len(advisory.detail), 1000)

    def test_two_files_pinning_one_alias_are_flagged_once(self):
        self.pin(AN_ALIAS_VIBE_DOES_NOT_BUILD_IN, "first-agent")
        self.pin(AN_ALIAS_VIBE_DOES_NOT_BUILD_IN, "second-agent")
        self.assertEqual(self.statuses("vibe-config"), [doctor.WARN, doctor.PASS])

    def test_an_agent_file_that_names_no_alias_pins_nothing(self):
        agents = self.root / ".vibe" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        pin = f'active_model = "{AN_ALIAS_VIBE_DOES_NOT_BUILD_IN}"\n'
        for text in (
            "active_model = [\n",
            "active_model = 7\n",
            'active_model = ""\n',
            "x = " + "[" * 100_000 + "\n",
            pin + "#" * (1 << 20),
        ):
            with self.subTest(text=text[:40]):
                (agents / "broken-agent.toml").write_text(text, encoding="utf-8")
                self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_an_agent_entry_that_is_no_regular_file_pins_nothing(self):
        agents = self.root / ".vibe" / "agents"
        (agents / "a-folder.toml").mkdir(parents=True)
        os.mkfifo(agents / "a-pipe.toml")
        self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_a_models_value_that_defines_no_alias_defines_nothing(self):
        self.pin(AN_ALIAS_VIBE_DOES_NOT_BUILD_IN)
        for models in (
            'models = "x"\n',
            "models = [1]\n",
            '[[models]]\nalias = ["x"]\n',
            "[[models]]\nalias = {a = 1}\n",
        ):
            with self.subTest(models=models):
                self.write_config(models + VIBE_ALLOWLIST)
                self.assertEqual(
                    self.statuses("vibe-config"), [doctor.WARN, doctor.PASS]
                )

    def test_a_missing_config_fails_naming_init(self):
        (self.root / VIBE_CONFIG).unlink()
        self.assert_failure_mentions(f"{VIBE_CONFIG} does not exist")
        self.assert_failure_mentions("Run /init")

    def test_a_config_without_the_engine_on_the_allowlist_fails(self):
        self.write_config("")
        self.assert_failure_mentions(
            "allowlist in .vibe/config.toml lacks 'python3 scripts/agent-team/handoff.py'"
        )

    def test_a_broader_prefix_covers_the_engine(self):
        self.write_config(A_BROADER_ALLOWLIST)
        self.assertEqual(self.statuses("vibe-config"), [doctor.PASS])

    def test_a_narrower_prefix_does_not_cover_the_engine(self):
        self.write_config(A_NARROWER_ALLOWLIST)
        self.assert_failure_mentions(
            "allowlist in .vibe/config.toml lacks 'python3 scripts/agent-team/handoff.py'"
        )

    def test_an_unparseable_config_fails_without_a_crash(self):
        self.write_config("skill_paths = [\n")
        self.assert_failure_mentions(f"{VIBE_CONFIG} could not be read")

    def assert_hook_file_advisories(self, cases):
        for hooks, advisories in cases:
            with self.subTest(hooks=hooks):
                path = self.root / VIBE_HOOKS
                path.unlink(missing_ok=True)
                if hooks is not None:
                    path.write_text(hooks, encoding="utf-8")
                self.assertEqual(
                    self.statuses("vibe-config"),
                    [doctor.PASS, *advisories],
                )
                self.assertEqual(self.failures(), [])

    def test_a_hook_file_draws_one_advisory_per_missing_guard(self):
        stop_guard = A_HOOK_FILE_WITH_THE_STOP_GUARD_ALONE
        self.assert_hook_file_advisories(
            (
                (A_CONFORMING_VIBE_HOOK_FILE, []),
                (stop_guard + THE_MESSAGE_GUARD_ENTRY, [doctor.WARN]),
                (stop_guard + THE_SPAWN_GUARD_ENTRY, [doctor.WARN]),
                (stop_guard, [doctor.WARN, doctor.WARN]),
                (None, [doctor.WARN, doctor.WARN]),
                ("[[hooks]\n", [doctor.WARN, doctor.WARN]),
            )
        )

    def test_a_guard_entry_that_cannot_deny_counts_as_missing(self):
        for entry in (THE_MESSAGE_GUARD_ENTRY, THE_SPAWN_GUARD_ENTRY):
            match = tomllib.loads(entry)["hooks"][0]["match"]
            others = A_CONFORMING_VIBE_HOOK_FILE.replace(entry, "")
            self.assert_hook_file_advisories(
                (
                    # The guard's script under another event guards nothing.
                    (
                        others + entry.replace('"pre_tool"', '"post_agent"'),
                        [doctor.WARN],
                    ),
                    # Vibe's hooks fail open: without `strict` the script denies nothing.
                    (others + entry.replace("strict = true\n", ""), [doctor.WARN]),
                    # Vibe skips a hook whose match names no tool, without a word.
                    (others + entry.replace(f'match = "{match}"\n', ""), [doctor.WARN]),
                    (others + entry.replace(f'"{match}"', '"bash"'), [doctor.WARN]),
                    (others + entry.replace(f'"{match}"', '"re:("'), [doctor.WARN]),
                    # The script's name inside another word runs another command.
                    (others + entry.replace('.py"', '.py.bak"'), [doctor.WARN]),
                    # A type that is no string is no registration, and no crash.
                    (
                        others + entry.replace('"pre_tool"', '["pre_tool"]'),
                        [doctor.WARN],
                    ),
                )
            )

    def test_a_guard_in_another_spelling_vibe_accepts_draws_no_advisory(self):
        for entry in (THE_MESSAGE_GUARD_ENTRY, THE_SPAWN_GUARD_ENTRY):
            hook = tomllib.loads(entry)["hooks"][0]
            match, script = hook["match"], hook["command"].split()[-1]
            others = A_CONFORMING_VIBE_HOOK_FILE.replace(entry, "")
            wrapped = entry.replace(
                f'"python3 {script}"', f"\"sh -c 'exec python3 {script}'\""
            )
            self.assertIn("sh -c", wrapped)
            self.assert_hook_file_advisories(
                (
                    # The qualified name, another letter case, a glob, an expression.
                    (others + entry.replace(match, match.replace("_", ".", 1)), []),
                    (others + entry.replace(match, match.upper()), []),
                    (others + entry.replace(match, match[:-3] + "*"), []),
                    (others + entry.replace(match, f"re:{match}|bash"), []),
                    # The script inside a shell wrapper, as the skeleton's
                    # fail-open entries run theirs, and under an absolute path.
                    (others + wrapped, []),
                    (others + entry.replace(script, f"$PWD/{script}"), []),
                )
            )

    def test_each_guard_advisory_names_its_script_and_its_match(self):
        (self.root / VIBE_HOOKS).write_text(
            A_HOOK_FILE_WITH_THE_STOP_GUARD_ALONE, encoding="utf-8"
        )
        details = [
            row.detail for row in self.rows("vibe-config") if row.status == doctor.WARN
        ]
        self.assertEqual(len(details), 2)
        self.assertIn(
            "agents_send_message that runs .claude/hooks/sendmessage-continue-only.py",
            details[0],
        )
        self.assertIn(
            "agents_spawn that runs .vibe/hooks/vibe_spawn_guard.py",
            details[1],
        )

    def test_a_project_without_vibe_carries_no_row(self):
        shutil.rmtree(self.root)
        self.root.mkdir()
        materialize(self.root, HarnessTable(tools=TOOLS_BEFORE_VIBE))
        self.assertEqual(self.rows("vibe-config"), [])
        self.assertEqual(self.failures(), [])

    def test_the_marketplace_channel_skips(self):
        shutil.rmtree(self.root)
        self.root.mkdir()
        materialize(self.root, HarnessTable(channel="marketplace"))
        self.assertEqual(self.statuses("vibe-config"), [doctor.SKIP])


if __name__ == "__main__":
    unittest.main(verbosity=2)
