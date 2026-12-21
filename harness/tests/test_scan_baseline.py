#!/usr/bin/env python3
"""The scanner baseline a plugin carries: which source entries it gets, and the unused one."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from _loader import load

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


class ScanBaselineCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)

    def a_plugin(self, name, files):
        plugin = self.root / name
        for rel, text in files.items():
            path = plugin / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return plugin

    def a_source(self, *rules):
        source = self.root / "baseline.toml"
        source.write_text("".join(an_entry(rule) for rule in rules), encoding="utf-8")
        patch = mock.patch.object(packager, "SCAN_BASELINE", source)
        patch.start()
        self.addCleanup(patch.stop)


class RuleApplies(ScanBaselineCase):
    def held(self, files):
        plugin = self.a_plugin("p", files)
        self.a_source(A_RULE)
        return packager._plugin_rules(plugin)

    def test_the_text_under_the_path_applies_across_lines_and_case(self):
        self.assertEqual(self.held({A_HELD_FILE: THE_HELD_TEXT.upper()}), [A_RULE])

    def test_the_text_under_another_path_does_not_apply(self):
        self.assertEqual(self.held({"skills/ship-it/SKILL.md": THE_HELD_TEXT}), [])

    def test_the_path_without_the_text_does_not_apply(self):
        self.assertEqual(self.held({A_HELD_FILE: "git reset --soft\n"}), [])


class RenderedBaseline(ScanBaselineCase):
    def test_a_plugin_gets_the_entries_it_holds_and_no_other(self):
        another = A_RULE | {"id": "E3", "path": "hooks/*", "message": "os.walk"}
        self.a_source(A_RULE, another)
        plugin = self.a_plugin("p", {A_HELD_FILE: THE_HELD_TEXT})
        with packager.write_guard.write_scope(plugin):
            packager._render_scan_baseline(plugin)
        rendered = (plugin / ".skillspector-baseline.yaml").read_text(encoding="utf-8")
        self.assertIn('  - id: "TM1"', rendered)
        self.assertIn(r'reason: "Undo of the \"regroup\" step."', rendered)
        self.assertNotIn("E3", rendered)

    def test_an_entry_with_another_key_is_refused(self):
        self.a_source(A_RULE | {"fingerprint": "abc"})
        with self.assertRaises(packager.PackageError) as raised:
            packager._scan_baseline_rules()
        self.assertIn("fingerprint", str(raised.exception))


class BranchBaseline(ScanBaselineCase):
    """A scan of the whole marketplace branch reads one baseline at its root."""

    def rendered(self, plugins):
        with packager.write_guard.write_scope(self.root):
            packager._render_branch_scan_baseline(self.root, plugins)
        return (self.root / ".skillspector-baseline.yaml").read_text(encoding="utf-8")

    def test_each_plugins_entry_is_written_under_the_plugins_folder(self):
        self.a_source(A_RULE)
        one = self.a_plugin("plugins/one", {A_HELD_FILE: THE_HELD_TEXT})
        two = self.a_plugin("plugins/two", {A_HELD_FILE: THE_HELD_TEXT})

        rendered = self.rendered([one, two])

        self.assertIn('path: "plugins/one/skills/prepare-ship/*"', rendered)
        self.assertIn('path: "plugins/two/skills/prepare-ship/*"', rendered)

    def test_a_plugin_that_lacks_the_text_gets_no_entry(self):
        self.a_source(A_RULE)
        holding = self.a_plugin("plugins/one", {A_HELD_FILE: THE_HELD_TEXT})
        without = self.a_plugin("plugins/two", {A_HELD_FILE: "edited\n"})

        rendered = self.rendered([holding, without])

        self.assertIn("plugins/one/", rendered)
        self.assertNotIn("plugins/two/", rendered)


class BaselineInUse(ScanBaselineCase):
    def test_an_entry_one_plugin_holds_passes(self):
        self.a_source(A_RULE)
        without = self.a_plugin("a", {"README.md": "nothing\n"})
        holding = self.a_plugin("b", {A_HELD_FILE: THE_HELD_TEXT})
        packager._check_scan_baseline_in_use([without, holding])

    def test_an_entry_no_plugin_holds_is_refused_by_rule_and_path(self):
        self.a_source(A_RULE)
        without = self.a_plugin("a", {A_HELD_FILE: "the text was edited\n"})
        with self.assertRaises(packager.PackageError) as raised:
            packager._check_scan_baseline_in_use([without])
        self.assertIn("TM1", str(raised.exception))
        self.assertIn(A_RULE["path"], str(raised.exception))


if __name__ == "__main__":
    unittest.main()
