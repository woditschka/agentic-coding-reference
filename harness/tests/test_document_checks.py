#!/usr/bin/env python3
"""Tests for the battery checks that read the documents and the core tree: stack tokens, links, the spec version."""

import sys
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from unittest import mock

from _battery_support import run_check
from _loader import ROOT
from marks import parallel_safe

sys.path.insert(0, str(ROOT))

from verify_harness.battery import Battery
from verify_harness.checks import sync

# Every test here writes only under its own temporary folder, so the battery
# runs this file's classes side by side.
suite_mark = parallel_safe

SOME_SPEC_VERSION = "4.2.0"
ANOTHER_SPEC_VERSION = "4.1.0"
STACK_TOKENS = (
    "go.mod",
    "build.gradle",
    "pom.xml",
    "Widget.java",
    "widget.go",
    "./gradlew",
    "golangci-lint",
    "spotless",
    "JUnit",
    "com/example",
)
A_CORE_SKILL = "harness/core/.claude/skills/some-skill/SKILL.md"
EXPECTATIONS = "harness/core/scripts/agent-team/doctor-expectations.toml"
PROJECT_API = "docs/harness-project-api.md"
ADOPTION_GUIDE = "docs/adoption-guide.md"


def verdict_of(
    test: unittest.TestCase, check: Callable[[Battery], None], *, files: dict[str, str]
) -> tuple[bool, str]:
    """Run one check over a repository of these files; return whether it passed, and what it printed."""
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    root = Path(folder.name).resolve()
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    with (
        mock.patch.object(sync, "ROOT", root),
        mock.patch.object(sync, "HERE", root / "harness"),
    ):
        failed, printed = run_check(check)
    return not failed, printed


class StackAgnosticCore(unittest.TestCase):
    def test_a_core_that_names_no_stack_passes(self) -> None:
        passed, _ = verdict_of(
            self,
            sync.check_stack_agnostic_core,
            files={A_CORE_SKILL: "Run the build.\n"},
        )
        self.assertTrue(passed)

    def test_a_file_tool_or_package_of_one_stack_named_in_the_core_fails_with_its_line(
        self,
    ) -> None:
        for token in STACK_TOKENS:
            with self.subTest(token=token):
                passed, printed = verdict_of(
                    self,
                    sync.check_stack_agnostic_core,
                    files={A_CORE_SKILL: f"Run the build.\nRead `{token}` first.\n"},
                )
                self.assertFalse(passed)
                self.assertIn(f"{A_CORE_SKILL}:2:", printed)

    def test_a_missing_core_fails(self) -> None:
        passed, _ = verdict_of(
            self,
            sync.check_stack_agnostic_core,
            files={"README.md": "# Some project\n"},
        )
        self.assertFalse(passed)


class RootLinks(unittest.TestCase):
    def links_from_the_readme(self, line: str) -> tuple[bool, str]:
        return verdict_of(
            self,
            sync.check_root_links,
            files={
                "README.md": f"# Some project\n\n{line}\n",
                "docs/guide.md": "# Guide\n\n## First Steps\n",
            },
        )

    def test_links_to_a_file_a_heading_and_a_site_pass(self) -> None:
        for link in (
            "[guide](docs/guide.md)",
            "[steps](docs/guide.md#first-steps)",
            "[here](#some-project)",
            "[site](https://example.com/absent)",
        ):
            with self.subTest(link=link):
                passed, printed = self.links_from_the_readme(link)
                self.assertTrue(passed, printed)

    def test_a_link_to_an_absent_file_fails_with_its_line(self) -> None:
        passed, printed = self.links_from_the_readme("[gone](docs/absent.md)")
        self.assertFalse(passed)
        self.assertIn("README.md:3 -> docs/absent.md", printed)

    def test_a_link_in_another_letter_case_than_the_file_name_fails(self) -> None:
        # A file system that ignores letter case finds the file; the published
        # page does not.
        passed, printed = self.links_from_the_readme("[guide](docs/GUIDE.md)")
        self.assertFalse(passed)
        self.assertIn("README.md:3 -> docs/GUIDE.md", printed)

    def test_a_link_to_an_absent_heading_fails(self) -> None:
        passed, printed = self.links_from_the_readme("[gone](docs/guide.md#last-steps)")
        self.assertFalse(passed)
        self.assertIn("no anchor 'last-steps'", printed)

    def test_every_tree_of_the_reference_has_its_links_read(self) -> None:
        for document in (
            "AGENTS.md",
            "harness/README.md",
            "docs/adr/some-decision.md",
            ".claude/skills/some-skill/SKILL.md",
            "tools/some-tool/README.md",
            "evals/README.md",
        ):
            with self.subTest(document=document):
                passed, printed = verdict_of(
                    self,
                    sync.check_root_links,
                    files={
                        "README.md": "# Some project\n",
                        document: "[x](absent.md)\n",
                    },
                )
                self.assertFalse(passed)
                self.assertIn(f"{document}:1 -> absent.md", printed)

    def test_a_link_inside_a_code_block_is_an_example(self) -> None:
        passed, printed = self.links_from_the_readme("```\n[x](docs/absent.md)\n```")
        self.assertTrue(passed, printed)


class SpecVersion(unittest.TestCase):
    def documents_that_state(self, api: str, guide: str) -> tuple[bool, str]:
        return verdict_of(
            self,
            sync.check_spec_version_sync,
            files={
                EXPECTATIONS: f'spec_version = "{SOME_SPEC_VERSION}"\n',
                PROJECT_API: f"**Version:** {api} of the contract\n",
                ADOPTION_GUIDE: f"The guide covers spec {guide} of the contract.\n",
            },
        )

    def test_documents_that_state_the_doctors_version_pass(self) -> None:
        passed, printed = self.documents_that_state(
            SOME_SPEC_VERSION, SOME_SPEC_VERSION
        )
        self.assertTrue(passed, printed)

    def test_a_document_left_at_another_version_fails_by_name(self) -> None:
        for stale, api, guide in (
            (PROJECT_API, ANOTHER_SPEC_VERSION, SOME_SPEC_VERSION),
            (ADOPTION_GUIDE, SOME_SPEC_VERSION, ANOTHER_SPEC_VERSION),
        ):
            with self.subTest(stale=stale):
                passed, printed = self.documents_that_state(api, guide)
                self.assertFalse(passed)
                self.assertIn(f"{stale} does not state spec", printed)


if __name__ == "__main__":
    unittest.main()
