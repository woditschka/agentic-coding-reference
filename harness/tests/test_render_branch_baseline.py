#!/usr/bin/env python3
"""The scanner baseline of the agent-team branch: which entries it gets from each source."""

import contextlib
import io
import unittest
from pathlib import Path
from unittest import mock

from _loader import load
from folders import a_folder

renderer = load("render_branch_baseline", "render-branch-baseline.py")

A_PLUGIN_RULE = {
    "id": "AST4",
    "path": "_engine/scripts/agent-team/gitcall.py",
    "message": '*"git", ?args*',
    "reason": "Every engine runs git through this one call.",
}
A_BRANCH_RULE = {
    "id": "AST4",
    "path": "harness/core/scripts/agent-team/tests/*",
    "message": "subprocess.*",
    "reason": "The engine suite.",
}
THE_ENGINE = "harness/core/scripts/agent-team/gitcall.py"
THE_ENGINE_TEXT = 'subprocess.run(["git", *args])\n'
A_SUITE_FILE = "harness/core/scripts/agent-team/tests/test_gitcall.py"


def a_source(rules):
    lines = []
    for rule in rules:
        lines.append("[[rules]]")
        lines.extend(f"{key} = '{value}'" for key, value in rule.items())
    return "\n".join(lines) + "\n" if rules else "rules = []\n"


class BranchFolder:
    """A folder of branch files, and the two reason files beside it."""

    def __init__(self, top: Path) -> None:
        self.sources_folder = top / "sources"
        self.branch = top / "branch"
        self.sources_folder.mkdir()
        self.branch.mkdir()
        self.sources(plugin=[A_PLUGIN_RULE], branch=[])

    def write(self, path, text):
        target = self.branch / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def sources(self, plugin, branch):
        (self.sources_folder / "plugin.toml").write_text(a_source(plugin))
        (self.sources_folder / "branch.toml").write_text(a_source(branch))

    def rendered(self):
        return renderer.rendered(self.branch)


def a_branch_folder(test: unittest.TestCase) -> BranchFolder:
    """Return the folder; the renderer reads its reason files until the test ends."""
    folder = BranchFolder(a_folder(test))
    for name, file in (
        ("PLUGIN_SOURCE", "plugin.toml"),
        ("BRANCH_SOURCE", "branch.toml"),
    ):
        patch = mock.patch.object(renderer, name, folder.sources_folder / file)
        patch.start()
        test.addCleanup(patch.stop)
    return folder


class PluginEntries(unittest.TestCase):
    def setUp(self):
        self.folder = a_branch_folder(self)

    def test_an_entry_is_written_for_the_branch_file_that_ends_in_its_path(self):
        self.folder.write(THE_ENGINE, THE_ENGINE_TEXT)

        self.assertIn(f'path: "{THE_ENGINE}"', self.folder.rendered())

    def test_a_file_that_ends_in_the_path_without_the_text_gets_no_entry(self):
        self.folder.write(THE_ENGINE, "nothing is started here\n")

        self.assertNotIn("path:", self.folder.rendered())

    def test_a_file_whose_name_only_ends_alike_gets_no_entry(self):
        self.folder.write(
            "harness/core/scripts/agent-team/not_gitcall.py", THE_ENGINE_TEXT
        )

        self.assertNotIn("path:", self.folder.rendered())

    def test_a_baseline_already_at_the_root_is_no_file_of_the_branch(self):
        rule = A_PLUGIN_RULE | {"path": "*", "message": "run it"}
        self.folder.sources(plugin=[rule], branch=[])
        self.folder.write(".skillspector-baseline.yaml", "Run it.\n")

        self.assertNotIn("path:", self.folder.rendered())

    def test_a_dot_folder_and_a_skill_file_are_written_with_a_wildcard(self):
        rule = A_PLUGIN_RULE | {"path": "skills/a/SKILL.md", "message": "run it"}
        self.folder.sources(plugin=[rule], branch=[])
        self.folder.write("harness/core/.claude/skills/a/SKILL.md", "Run it.\n")

        self.assertIn(
            'path: "harness/core/?claude/skills/a/SKILL?md"', self.folder.rendered()
        )

    def test_a_folder_entry_is_written_once_for_each_file_that_holds_its_text(self):
        rule = A_PLUGIN_RULE | {"path": "skills/a/*", "message": "run it"}
        self.folder.sources(plugin=[rule], branch=[])
        self.folder.write("harness/core/skills/a/one.md", "Run it.\n")
        self.folder.write("harness/core/skills/a/two.md", "Run it.\n")
        self.folder.write("harness/core/skills/a/three.md", "Nothing.\n")

        rendered = self.folder.rendered()

        self.assertEqual(rendered.count("path:"), 2)
        self.assertIn('path: "harness/core/skills/a/one.md"', rendered)
        self.assertIn('path: "harness/core/skills/a/two.md"', rendered)

    def test_a_file_is_matched_by_its_path_below_the_folder(self):
        rule = A_PLUGIN_RULE | {"path": "skills/a/guide.md", "message": "run it"}
        self.folder.sources(plugin=[rule], branch=[])
        self.folder.write("skills/a/guide.md", "Run it.\n")

        self.assertIn('path: "skills/a/guide.md"', self.folder.rendered())


class BranchEntries(unittest.TestCase):
    def setUp(self):
        self.folder = a_branch_folder(self)

    def test_an_entry_a_branch_file_holds_is_written_as_the_source_states_it(self):
        self.folder.sources(plugin=[], branch=[A_BRANCH_RULE])
        self.folder.write(A_SUITE_FILE, THE_ENGINE_TEXT)

        self.assertIn(f'path: "{A_BRANCH_RULE["path"]}"', self.folder.rendered())

    def test_an_entry_no_branch_file_holds_is_refused_by_rule_and_path(self):
        self.folder.sources(plugin=[], branch=[A_BRANCH_RULE])
        self.folder.write(A_SUITE_FILE, "no process is started\n")

        with self.assertRaises(renderer.RenderError) as raised:
            self.folder.rendered()

        self.assertIn("AST4", str(raised.exception))
        self.assertIn(A_BRANCH_RULE["path"], str(raised.exception))


class Command(unittest.TestCase):
    def setUp(self):
        self.folder = a_branch_folder(self)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = renderer.main(["render-branch-baseline.py", *args])
        return code, out.getvalue(), err.getvalue()

    def test_the_baseline_is_printed_and_no_file_is_written(self):
        self.folder.write(THE_ENGINE, THE_ENGINE_TEXT)

        code, printed, _ = self.run_main(str(self.folder.branch))

        self.assertEqual(code, 0)
        self.assertEqual(printed, self.folder.rendered())
        self.assertEqual(
            [path.name for path in self.folder.branch.rglob("*") if path.is_file()],
            ["gitcall.py"],
        )

    def test_an_entry_no_branch_file_holds_prints_nothing_and_fails(self):
        self.folder.sources(plugin=[], branch=[A_BRANCH_RULE])

        code, printed, said = self.run_main(str(self.folder.branch))

        self.assertEqual((code, printed), (1, ""))
        self.assertIn("no file of the branch holds", said)

    def test_a_folder_that_does_not_exist_fails(self):
        code, printed, said = self.run_main(str(self.folder.branch / "absent"))

        self.assertEqual((code, printed), (1, ""))
        self.assertIn("is no folder", said)

    def test_no_folder_and_a_flag_are_usage_errors(self):
        for args in ((), ("--check",), ("a", "b")):
            with self.subTest(args=args):
                code, _, said = self.run_main(*args)

                self.assertEqual(code, 2)
                self.assertIn("usage", said)


if __name__ == "__main__":
    unittest.main()
