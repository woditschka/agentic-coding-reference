#!/usr/bin/env python3
"""The scanner baseline a plugin carries: which source entries it gets, and the unused one."""

import unittest
from pathlib import Path
from unittest import mock

from _loader import load
from folders import a_folder

packager = load("package_marketplace", "package-marketplace.py")

A_RULE = {
    "id": "TM1",
    "path": "skills/prepare-ship/*",
    "message": "git reset*--hard",
    "reason": 'Undo of the "regroup" step.',
}
A_HELD_FILE = "skills/prepare-ship/SKILL.md"
THE_HELD_TEXT = "Run:\n   git reset\n   --hard <B>\n"


def an_entry(rule):
    lines = ["[[rules]]"]
    lines.extend(f"{key} = '{value}'" for key, value in rule.items())
    return "\n".join(lines) + "\n"


def a_plugin(folder: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


def use_the_rules(test: unittest.TestCase, *rules) -> None:
    """Make the rules the packager's baseline source until the test ends."""
    source = a_folder(test) / "baseline.toml"
    source.write_text("".join(an_entry(rule) for rule in rules), encoding="utf-8")
    patch = mock.patch.object(packager, "SCAN_BASELINE", source)
    patch.start()
    test.addCleanup(patch.stop)


class RuleApplies(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)

    def held(self, files):
        plugin = a_plugin(self.root / "p", files)
        use_the_rules(self, A_RULE)
        return packager._plugin_rules(plugin)

    def test_the_text_under_the_path_applies_across_lines_and_case(self):
        self.assertEqual(self.held({A_HELD_FILE: THE_HELD_TEXT.upper()}), [A_RULE])

    def test_the_text_under_another_path_does_not_apply(self):
        self.assertEqual(self.held({"skills/ship-it/SKILL.md": THE_HELD_TEXT}), [])

    def test_the_path_without_the_text_does_not_apply(self):
        self.assertEqual(self.held({A_HELD_FILE: "git reset --soft\n"}), [])


class RenderedBaseline(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)

    def test_a_plugin_gets_the_entries_it_holds_and_no_other(self):
        another = A_RULE | {"id": "E3", "path": "hooks/*", "message": "os.walk"}
        use_the_rules(self, A_RULE, another)
        plugin = a_plugin(self.root / "p", {A_HELD_FILE: THE_HELD_TEXT})
        with packager.write_guard.write_scope(plugin):
            packager._render_scan_baseline(plugin)
        rendered = (plugin / ".skillspector-baseline.yaml").read_text(encoding="utf-8")
        self.assertIn('  - id: "TM1"', rendered)
        self.assertIn(r'reason: "Undo of the \"regroup\" step."', rendered)
        self.assertNotIn("E3", rendered)

    def test_an_entry_with_another_key_is_refused(self):
        use_the_rules(self, A_RULE | {"fingerprint": "abc"})
        with self.assertRaises(packager.PackageError) as raised:
            packager._scan_baseline_rules()
        self.assertIn("fingerprint", str(raised.exception))


class BranchBaseline(unittest.TestCase):
    """A scan of the whole marketplace branch reads one baseline at its root."""

    def setUp(self):
        self.root = a_folder(self)

    def rendered(self, plugins):
        with packager.write_guard.write_scope(self.root):
            packager._render_branch_scan_baseline(self.root, plugins)
        return (self.root / ".skillspector-baseline.yaml").read_text(encoding="utf-8")

    def test_each_plugins_entry_is_written_under_the_plugins_folder(self):
        use_the_rules(self, A_RULE)
        one = a_plugin(self.root / "plugins/one", {A_HELD_FILE: THE_HELD_TEXT})
        two = a_plugin(self.root / "plugins/two", {A_HELD_FILE: THE_HELD_TEXT})

        rendered = self.rendered([one, two])

        self.assertIn('path: "plugins/one/skills/prepare-ship/*"', rendered)
        self.assertIn('path: "plugins/two/skills/prepare-ship/*"', rendered)

    def test_a_plugin_that_lacks_the_text_gets_no_entry(self):
        use_the_rules(self, A_RULE)
        holding = a_plugin(self.root / "plugins/one", {A_HELD_FILE: THE_HELD_TEXT})
        without = a_plugin(self.root / "plugins/two", {A_HELD_FILE: "edited\n"})

        rendered = self.rendered([holding, without])

        self.assertIn("plugins/one/", rendered)
        self.assertNotIn("plugins/two/", rendered)


class BaselineInUse(unittest.TestCase):
    def setUp(self):
        self.root = a_folder(self)

    def test_an_entry_one_plugin_holds_passes(self):
        use_the_rules(self, A_RULE)
        without = a_plugin(self.root / "a", {"README.md": "nothing\n"})
        holding = a_plugin(self.root / "b", {A_HELD_FILE: THE_HELD_TEXT})
        packager._check_scan_baseline_in_use([without, holding])

    def test_an_entry_no_plugin_holds_is_refused_by_rule_and_path(self):
        use_the_rules(self, A_RULE)
        without = a_plugin(self.root / "a", {A_HELD_FILE: "the text was edited\n"})
        with self.assertRaises(packager.PackageError) as raised:
            packager._check_scan_baseline_in_use([without])
        self.assertIn("TM1", str(raised.exception))
        self.assertIn(A_RULE["path"], str(raised.exception))


if __name__ == "__main__":
    unittest.main()
