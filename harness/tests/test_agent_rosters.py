#!/usr/bin/env python3
"""The agent lists the engines hold agree with the agent files: who is refused the patch tool, and who may be dispatched."""

import re
import sys
import tomllib
import unittest
from pathlib import Path

from _loader import ROOT

MANIFEST = ROOT / "core" / "scripts" / "agent-team" / "doctor-expectations.toml"
CLAUDE_AGENTS = Path(".claude") / "agents"
EDIT_TOOL = "Edit"
ENGINES = ROOT / "core" / "scripts" / "agent-team"


def refused_the_patch_tool() -> set[str]:
    """Return the names the guard reads from the manifest: the reviewer floor and the no-edit list."""
    manifest = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    return {*manifest["reviewers"]["floor"], *manifest["agents"]["no_edit"]}


def claude_heads() -> dict[Path, list[str]]:
    """Return the tools of every Claude Code agent head in the harness source, by file."""
    heads = {}
    for folder in (ROOT / "core", *sorted((ROOT / "stacks").iterdir())):
        for path in sorted((folder / CLAUDE_AGENTS).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            head = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
            if head is None:
                continue
            listed = re.search(
                r"^tools:\n((?:  - .*\n?)+)", head.group(1), re.MULTILINE
            )
            heads[path] = re.findall(r"  - (\S+)", listed.group(1)) if listed else []
    return heads


class PatchGuardRoster(unittest.TestCase):
    def test_an_agent_is_refused_the_patch_tool_exactly_when_it_holds_no_edit_tool(
        self,
    ):
        refused = refused_the_patch_tool()
        heads = claude_heads()
        self.assertTrue(heads)
        for path, tools in heads.items():
            with self.subTest(head=str(path.relative_to(ROOT))):
                self.assertEqual(path.stem in refused, EDIT_TOOL not in tools)

    def test_every_refused_agent_has_a_head(self):
        defined = {path.stem for path in claude_heads()}
        self.assertEqual(refused_the_patch_tool() - defined, set())


class ShippedAgents(unittest.TestCase):
    @staticmethod
    def forget_the_engine_package():
        for name in [m for m in sys.modules if m.split(".")[0] == "handoff"]:
            del sys.modules[name]

    def test_the_engines_list_names_exactly_the_agents_with_a_head(self):
        sys.path.insert(0, str(ENGINES))
        self.addCleanup(sys.path.remove, str(ENGINES))
        self.addCleanup(self.forget_the_engine_package)
        from handoff.records import SHIPPED_AGENTS

        self.assertEqual(SHIPPED_AGENTS, {path.stem for path in claude_heads()})


if __name__ == "__main__":
    unittest.main()
