#!/usr/bin/env python3
"""The marketplace install check: the copied engines match the plugin's checksums, and they start."""

import contextlib
import hashlib
import io
import sys
import unittest
from pathlib import Path

from _loader import ROOT, load
from folders import a_folder

# In a plugin the comparison sits in hooks/ beside the install check; here it
# is read from the source the packager copies.
sys.path.insert(0, str(ROOT / "core" / ".claude" / "hooks"))
verify = load("verify_install", "marketplace/verify-install.py")

ENGINES = "scripts/agent-team"
A_COMMAND = f"{ENGINES}/tool.py"
A_PACKAGE_INIT = f"{ENGINES}/pkg/__init__.py"
A_MODULE = f"{ENGINES}/pkg/part.py"
A_SCHEMA = "schemas/scratch/record.json"
COMMAND_SOURCE = (
    "import argparse\n"
    "from pkg import part\n"
    "if __name__ == '__main__':\n"
    "    argparse.ArgumentParser().parse_args()\n"
)
HEALTHY = {
    A_COMMAND: COMMAND_SOURCE,
    A_PACKAGE_INIT: "",
    A_MODULE: "VALUE = 1\n",
    A_SCHEMA: "{}\n",
}


class InstalledProject:
    """A project holding engine files, beside a plugin whose manifest lists them."""

    def __init__(self, top: Path) -> None:
        self.plugin = top / "plugin"
        self.target = top / "project"
        self.plugin.mkdir()
        self.install(HEALTHY)

    def install(self, files):
        """Lay the files into the project and write the plugin's manifest over them."""
        lines = []
        for rel, text in files.items():
            path = self.target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            lines.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {rel}\n")
        (self.plugin / verify.MANIFEST).write_text("".join(lines), encoding="utf-8")

    def run_check(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = verify.main(
                ["verify-install.py", str(self.plugin), str(self.target)]
            )
        return code, out.getvalue(), err.getvalue()


def a_healthy_install(test: unittest.TestCase) -> InstalledProject:
    return InstalledProject(a_folder(test))


class HealthyInstall(unittest.TestCase):
    def setUp(self):
        self.installed = a_healthy_install(self)

    def test_a_matching_copy_that_starts_passes_and_says_what_was_checked(self):
        code, out, err = self.installed.run_check()
        self.assertEqual((code, err), (0, ""))
        self.assertIn("4 engine file(s) match the plugin", out)
        self.assertIn("3 module(s) import and 1 command(s) answer --help", out)

    def test_the_check_leaves_no_bytecode_in_the_project(self):
        self.installed.run_check()
        self.assertEqual(list(self.installed.target.rglob("__pycache__")), [])


class DamagedCopy(unittest.TestCase):
    def setUp(self):
        self.installed = a_healthy_install(self)

    def test_a_changed_engine_file_is_named(self):
        (self.installed.target / A_MODULE).write_text("VALUE = 2\n", encoding="utf-8")
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn(f"{A_MODULE}: differs from the plugin's copy", err)

    def test_a_missing_engine_file_is_named(self):
        (self.installed.target / A_SCHEMA).unlink()
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn(f"{A_SCHEMA}: missing", err)

    def test_a_link_at_an_engine_path_is_named_though_its_target_matches(self):
        module = self.installed.target / A_MODULE
        aside = self.installed.target / "aside.py"
        aside.write_text(HEALTHY[A_MODULE], encoding="utf-8")
        module.unlink()
        module.symlink_to(aside)
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn(f"{A_MODULE}: differs from the plugin's copy", err)

    def test_a_long_list_of_problems_is_cut_with_the_count_of_the_rest(self):
        many = {f"{ENGINES}/m{n}.py": "" for n in range(verify.SHOWN_PROBLEMS + 2)}
        self.installed.install(HEALTHY | many)
        for rel in many:
            (self.installed.target / rel).unlink()
        _, _, err = self.installed.run_check()
        self.assertIn("and 2 more", err)


class UnlistedEntries(unittest.TestCase):
    def setUp(self):
        self.installed = a_healthy_install(self)

    def test_a_file_the_list_does_not_name_stops_the_check_before_any_engine_starts(
        self,
    ):
        marker = self.installed.target / "loaded"
        # The command imports argparse, which imports this file in its place
        # when the engine folder comes first on the import path.
        (self.installed.target / ENGINES / "argparse.py").write_text(
            f"open({str(marker)!r}, 'w').close()\n", encoding="utf-8"
        )
        code, out, err = self.installed.run_check()
        self.assertEqual((code, out), (verify.FAILURE_EXIT, ""))
        self.assertFalse(marker.exists(), "an engine started beside the file")
        self.assertIn(f"{ENGINES}/argparse.py", err)
        self.assertIn("stops before it starts the engines", err)
        self.assertNotIn("do not start on this machine", err)

    def test_a_bytecode_folder_stops_the_check_by_name(self):
        cache = self.installed.target / ENGINES / "__pycache__"
        cache.mkdir()
        (cache / "tool.cpython-311.pyc").write_bytes(b"\0")
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn(f"{ENGINES}/__pycache__/", err)


class EnginesThatDoNotStart(unittest.TestCase):
    def setUp(self):
        self.installed = a_healthy_install(self)

    def test_a_module_that_does_not_import_is_named(self):
        self.installed.install(
            HEALTHY | {A_MODULE: "import a_module_that_is_not_there\n"}
        )
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn("do not start on this machine", err)
        self.assertIn("import pkg.part: No module named", err)

    def test_a_command_that_refuses_help_is_named(self):
        self.installed.install(
            HEALTHY | {A_COMMAND: "raise SystemExit('no help here')\n"}
        )
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn("tool.py --help: no help here", err)


class Manifest(unittest.TestCase):
    def setUp(self):
        self.installed = a_healthy_install(self)

    def write_manifest(self, text):
        (self.installed.plugin / verify.MANIFEST).write_text(text, encoding="utf-8")

    def test_a_missing_manifest_fails(self):
        (self.installed.plugin / verify.MANIFEST).unlink()
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn("unreadable", err)

    def test_an_empty_manifest_fails_instead_of_passing(self):
        self.write_manifest("")
        code, _, err = self.installed.run_check()
        self.assertEqual(code, verify.FAILURE_EXIT)
        self.assertIn("lists no engine file", err)

    def test_a_path_that_leaves_the_project_is_refused(self):
        for rel in ("../outside.py", "/etc/passwd"):
            with self.subTest(rel=rel):
                self.write_manifest(f"{'0' * 64}  {rel}\n")
                code, _, err = self.installed.run_check()
                self.assertEqual(code, verify.FAILURE_EXIT)
                self.assertIn("malformed line", err)

    def test_a_wrong_argument_count_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = verify.main(["verify-install.py", str(self.installed.plugin)])
        self.assertEqual(code, verify.USAGE_EXIT)
        self.assertIn("usage:", err.getvalue())


if __name__ == "__main__":
    unittest.main()
