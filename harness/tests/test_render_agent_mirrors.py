#!/usr/bin/env python3
"""Pin the agent-mirror render, prune, and variant contracts on a throwaway layer."""

import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from _loader import ROOT

_SCRIPT = ROOT / "render-agent-mirrors.py"

BASE_LINK_PREFIX = "../skills/"
MIRROR_LINK_PREFIX = "../../.agents/skills/"
IN_BODY_RULE_LINE = "A rule above this line is body content, not a fence."

BASE = f"""---
name: sample
tools:
  - Read
---
# Sample Agent

Read [the handoff rules]({BASE_LINK_PREFIX}handoff-routing/SKILL.md) first.

---

{IN_BODY_RULE_LINE}
"""

OPENCODE_FRONTMATTER = '---\nmode: subagent\npermissions:\n  - { action: edit, resource: "*", effect: deny }\n---\n'
OPENCODE = OPENCODE_FRONTMATTER + "Stale opencode body.\n"
COPILOT = (
    "---\nname: Sample\nmodel: Claude Opus 4.7 (copilot)\n---\nStale copilot body.\n"
)

VIBE_MIRROR = ".vibe/agents/sample.toml"
VIBE_HEAD = (
    'description = "Sample"\n'
    'agent_type = "subagent"\n'
    "enabled_tools = [\n"
    '  "read_file",\n'
    "]\n"
    "instructions = '''\n"
)
VIBE = VIBE_HEAD + "Stale vibe body.\n'''\n"
CODEX_MIRROR = ".codex/agents/sample.toml"
CODEX_HEAD = (
    'name = "sample"\ndescription = "Sample"\ndeveloper_instructions = \'\'\'\n'
)
CODEX = CODEX_HEAD + "Stale codex body.\n'''\n"
TOML_DELIMITER = "'''"
UNCARRIABLE_CHARACTERS = {
    "form feed": "\x0c",
    "start of heading": "\x01",
    "delete": "\x7f",
    "bare carriage return": "\r",
    "line separator": "\u2028",
}
A_TABLE_HEADER = "[tools.bash]"

MARKDOWN_MIRRORS = (
    ".opencode/agents/sample.md",
    ".github/agents/sample.agent.md",
)
MIRRORS = (*MARKDOWN_MIRRORS, VIBE_MIRROR, CODEX_MIRROR)
MIRROR_DIRS = (".opencode/agents", ".github/agents", ".vibe/agents", ".codex/agents")

VARIANT = """---
name: sample-routine
variant-of: sample
effort: medium
---
"""

SOME_README = "roster notes\n"
ANY_TEXT = "x\n"


def an_agent_file(name):
    return f"---\nname: {name}\n---\nold\n"


def body_of(text):
    lines = text.splitlines()
    fences = 0
    for i, line in enumerate(lines):
        if line.rstrip(" \t") == "---" and line.lstrip(" \t") == "---":
            fences += 1
            if fences == 2:
                return lines[i + 1 :]
    return []


class MirrorRender(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.layer = self.root / "layer"
        for d in (".claude/agents", *MIRROR_DIRS):
            (self.layer / d).mkdir(parents=True)
        self.write(".claude/agents/sample.md", BASE)
        self.write(".claude/agents/README.md", SOME_README)
        self.write(".opencode/agents/sample.md", OPENCODE)
        self.write(".github/agents/sample.agent.md", COPILOT)
        self.write(VIBE_MIRROR, VIBE)
        self.write(CODEX_MIRROR, CODEX)

    def write(self, relpath, text):
        (self.layer / relpath).write_text(text, encoding="utf-8")

    def read(self, relpath):
        return (self.layer / relpath).read_text(encoding="utf-8")

    def run_render(self, layer=None):
        return subprocess.run(
            [sys.executable, str(_SCRIPT), str(layer or self.layer)],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_drifted_mirror_takes_the_base_body_with_mirror_links(self):
        result = self.run_render()
        self.assertEqual(result.returncode, 0)
        self.assertIn(
            f"{len(MIRRORS)} rendered, 0 already current, 0 pruned", result.stdout
        )

        expected_body = [
            line.replace(BASE_LINK_PREFIX, MIRROR_LINK_PREFIX) for line in body_of(BASE)
        ]
        for mirror in MARKDOWN_MIRRORS:
            text = self.read(mirror)
            self.assertEqual(body_of(text), expected_body, mirror)
            self.assertIn(f"{MIRROR_LINK_PREFIX}handoff-routing", text)
            self.assertIn(IN_BODY_RULE_LINE, text)
        self.assertTrue(
            self.read(".opencode/agents/sample.md").startswith(OPENCODE_FRONTMATTER)
        )

    def test_a_toml_mirror_takes_the_base_body_as_its_instructions_string(self):
        self.run_render()
        text = self.read(VIBE_MIRROR)
        self.assertTrue(text.startswith(VIBE_HEAD))
        expected = "\n".join(body_of(BASE)).replace(
            BASE_LINK_PREFIX, MIRROR_LINK_PREFIX
        )
        self.assertEqual(tomllib.loads(text)["instructions"], expected + "\n")

    def test_each_toml_mirror_holds_the_body_under_the_key_its_tool_reads(self):
        self.assertEqual(self.run_render().returncode, 0)
        vibe = tomllib.loads(self.read(VIBE_MIRROR))
        codex = tomllib.loads(self.read(CODEX_MIRROR))
        self.assertEqual(codex["developer_instructions"], vibe["instructions"])
        self.assertNotIn("instructions", codex)
        self.assertNotIn("developer_instructions", vibe)

    def test_a_head_closed_by_the_key_of_another_tool_is_refused(self):
        self.write(
            CODEX_MIRROR, CODEX.replace("developer_instructions", "instructions")
        )
        result = self.run_render()
        self.assertEqual(result.returncode, 1)
        self.assertIn("has no `developer_instructions = ", result.stderr)
        self.assertIn("Stale codex body.", self.read(CODEX_MIRROR))

    def test_a_toml_head_authored_without_a_body_is_filled(self):
        self.write(VIBE_MIRROR, VIBE_HEAD)
        self.assertEqual(self.run_render().returncode, 0)
        self.assertIn(
            IN_BODY_RULE_LINE, tomllib.loads(self.read(VIBE_MIRROR))["instructions"]
        )

    def test_a_body_holding_the_toml_delimiter_is_refused_and_the_mirror_kept(self):
        self.write(
            ".claude/agents/sample.md",
            f"---\nname: sample\n---\nQuote {TOML_DELIMITER}this{TOML_DELIMITER}.\n",
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("a TOML literal string cannot carry", result.stderr)
        self.assertEqual(self.read(VIBE_MIRROR), VIBE)

    def test_a_toml_head_opening_a_table_before_instructions_is_refused(self):
        with_table = VIBE.replace(
            "instructions = ", f"{A_TABLE_HEADER}\ninstructions = "
        )
        self.write(VIBE_MIRROR, with_table)
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("top-level `instructions` string", result.stderr)
        self.assertEqual(self.read(VIBE_MIRROR), with_table)

    def assert_refused_unchanged(self, mirror_text, fragment):
        self.write(VIBE_MIRROR, mirror_text)
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(fragment, result.stderr)
        self.assertEqual(self.read(VIBE_MIRROR), mirror_text)

    def test_keys_after_the_closing_delimiter_are_refused_not_dropped(self):
        self.assert_refused_unchanged(
            VIBE + 'tools.bash.permission = "ask"\n',
            "content after the closing delimiter",
        )

    def test_a_string_value_that_looks_like_an_array_does_not_hide_a_table(self):
        head = (
            'description = "x = [a"\n[tools]\ninstructions = ' + TOML_DELIMITER + "\n"
        )
        self.assert_refused_unchanged(head, "top-level `instructions` string")

    def test_an_opener_line_inside_a_multi_line_string_is_refused(self):
        head = (
            'description = """\n'
            "instructions = " + TOML_DELIMITER + "\n"
            '"""\n'
            "instructions = " + TOML_DELIMITER + "\n"
        )
        self.assert_refused_unchanged(head, "does not parse as TOML on its own")

    def test_a_nested_array_in_the_head_renders(self):
        nested = VIBE_HEAD.replace(
            "instructions = ",
            'allowed_models = [\n  [\n    "a",\n  ],\n]\ninstructions = ',
        )
        self.write(VIBE_MIRROR, nested)
        self.assertEqual(self.run_render().returncode, 0)
        rendered = tomllib.loads(self.read(VIBE_MIRROR))
        self.assertEqual(rendered["allowed_models"], [["a"]])
        self.assertIn(IN_BODY_RULE_LINE, rendered["instructions"])

    def test_a_base_character_a_literal_string_cannot_carry_is_refused(self):
        for name, char in UNCARRIABLE_CHARACTERS.items():
            with self.subTest(character=name):
                self.write(VIBE_MIRROR, VIBE)
                self.write(
                    ".claude/agents/sample.md",
                    f"---\nname: sample\n---\nBefore{char}after.\n",
                )
                result = self.run_render()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"U+{ord(char):04X}", result.stderr)
                self.assertEqual(self.read(VIBE_MIRROR), VIBE)

    def test_a_toml_mirror_without_the_instructions_line_is_refused(self):
        self.write(VIBE_MIRROR, 'description = "Sample"\n')
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("has no `instructions = ", result.stderr)

    def test_a_missing_toml_mirror_is_reported_and_never_created(self):
        (self.layer / VIBE_MIRROR).unlink()
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"missing mirror {self.layer / VIBE_MIRROR}", result.stderr)
        self.assertFalse((self.layer / VIBE_MIRROR).exists())

    def test_second_render_is_a_byte_stable_noop(self):
        self.run_render()
        snapshot = [self.read(m) for m in MIRRORS]
        result = self.run_render()
        self.assertIn(
            f"0 rendered, {len(MIRRORS)} already current, 0 pruned", result.stdout
        )
        self.assertEqual([self.read(m) for m in MIRRORS], snapshot)

    def test_readme_is_never_a_base(self):
        # README has no mirrors; a clean run proves it was skipped.
        self.assertEqual(self.run_render().returncode, 0)

    def test_missing_mirror_fails_loud(self):
        (self.layer / ".opencode/agents/sample.md").unlink()
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing mirror", result.stderr)

    def test_base_with_mirror_link_form_fails(self):
        self.write(
            ".claude/agents/sample.md",
            f"---\nname: sample\n---\nBad [link]({MIRROR_LINK_PREFIX}x/SKILL.md).\n",
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("mirror link form", result.stderr)

    def test_base_with_broken_two_up_skill_link_fails(self):
        self.write(
            ".claude/agents/sample.md",
            "---\nname: sample\n---\nBad [link](../../skills/x/SKILL.md).\n",
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("../../skills/", result.stderr)

    def test_malformed_base_and_empty_body_fail(self):
        self.write(".claude/agents/sample.md", "name: sample\nno fences\n")
        self.assertIn("no frontmatter fence pair", self.run_render().stderr)
        self.write(".claude/agents/sample.md", "---\nname: sample\n---\n")
        self.assertIn("empty body", self.run_render().stderr)

    def test_orphaned_mirrors_pruned_readmes_and_strays_survive(self):
        orphans = (
            ".opencode/agents/retired.md",
            ".github/agents/retired.agent.md",
            ".vibe/agents/retired.toml",
        )
        kept = (
            ".github/agents/README.md",
            ".opencode/agents/README.md",
            ".opencode/agents/notes.txt",
            ".vibe/agents/notes.md",
        )
        for orphan in orphans:
            self.write(orphan, an_agent_file("retired"))
        for path in kept:
            self.write(path, ANY_TEXT)
        result = self.run_render()
        self.assertIn(
            f"{len(MIRRORS)} rendered, 0 already current, {len(orphans)} pruned",
            result.stdout,
        )
        for orphan in orphans:
            self.assertFalse((self.layer / orphan).exists(), orphan)
        for path in kept:
            self.assertTrue((self.layer / path).is_file(), path)

    def test_prune_skipped_while_the_layer_fails(self):
        self.write(".opencode/agents/orphan.md", an_agent_file("orphan"))
        (self.layer / ".opencode/agents/sample.md").unlink()
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue((self.layer / ".opencode/agents/orphan.md").is_file())
        self.write(".opencode/agents/sample.md", OPENCODE)
        self.run_render()
        self.assertFalse((self.layer / ".opencode/agents/orphan.md").exists())

    def test_empty_roster_fails_and_prunes_nothing(self):
        empty = self.root / "empty-layer"
        for d in (".claude/agents", *MIRROR_DIRS):
            (empty / d).mkdir(parents=True)
        (empty / ".claude/agents/README.md").write_text(SOME_README, encoding="utf-8")
        keeper = empty / ".opencode/agents/keeper.md"
        keeper.write_text(an_agent_file("keeper"), encoding="utf-8")
        result = self.run_render(layer=empty)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("roster empty or path renamed", result.stderr)
        self.assertTrue(keeper.is_file())

    def test_missing_agents_dir_fails(self):
        result = self.run_render(layer=self.root / "nowhere")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no .claude/agents under", result.stderr)

    def add_variant_with_mirrors(self, name="sample-routine", frontmatter=VARIANT):
        self.write(f".claude/agents/{name}.md", frontmatter)
        self.write(f".opencode/agents/{name}.md", OPENCODE)
        self.write(f".github/agents/{name}.agent.md", COPILOT)
        self.write(f".vibe/agents/{name}.toml", VIBE)
        self.write(f".codex/agents/{name}.toml", CODEX)

    def test_variant_body_renders_from_base_and_keeps_its_frontmatter(self):
        self.add_variant_with_mirrors()
        result = self.run_render()
        self.assertEqual(result.returncode, 0, result.stderr)
        variant = self.read(".claude/agents/sample-routine.md")
        self.assertTrue(variant.startswith(VARIANT.rstrip("\n") + "\n"))
        self.assertEqual(body_of(variant), body_of(BASE))
        mirror = self.read(".opencode/agents/sample-routine.md")
        self.assertIn(f"{MIRROR_LINK_PREFIX}handoff-routing/SKILL.md", mirror)
        again = self.run_render()
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertIn("0 rendered", again.stdout)
        self.assertEqual(self.read(".claude/agents/sample-routine.md"), variant)

    def test_variant_missing_target_fails(self):
        self.add_variant_with_mirrors(
            frontmatter=VARIANT.replace("variant-of: sample", "variant-of: nowhere")
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("has no base", result.stderr)

    def test_variant_not_named_target_routine_is_refused_unrewritten(self):
        self.add_variant_with_mirrors()
        self.add_variant_with_mirrors(
            name="sample-slow",
            frontmatter="---\nname: sample-slow\nvariant-of: sample\n---\n",
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is not named sample-routine", result.stderr)
        self.assertNotIn("Sample Agent", self.read(".claude/agents/sample-slow.md"))

    def test_variant_chain_fails(self):
        self.add_variant_with_mirrors()
        self.add_variant_with_mirrors(
            name="sample-turbo",
            frontmatter="---\nname: sample-turbo\nvariant-of: sample-routine\n---\n",
        )
        result = self.run_render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("chains variant-of", result.stderr)


if __name__ == "__main__":
    unittest.main()
