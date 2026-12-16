#!/usr/bin/env python3
"""The comparison of a project's engines with the release it was installed from."""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _loader import ROOT, load

own_changes = load("own_changes", "own_changes.py")

A_RELEASE = "v0.6.1"
A_DATE = "2026-12-05"
AN_ENGINE = "scripts/agent-team/handoff.py"
A_HOOK = ".claude/hooks/handoff-allow.py"
A_SUITE = "scripts/agent-team/tests/test_handoff.py"
A_HOOK_SUITE = ".claude/hooks/test_handoff_allow.py"
A_VIBE_HOOK = ".vibe/hooks/vibe_spawn_guard.py"
# The engines sat directly under scripts/ up to this release.
AN_EARLIER_RELEASE = "v0.6.0"
AN_EARLIER_DATE = "2026-11-30"
AN_EARLIER_ENGINE = "scripts/handoff.py"
AN_EARLIER_SUITE = "scripts/tests/test_handoff.py"
INSTALLED = b"installed\n"
BASELINE = own_changes.Baseline(
    A_RELEASE,
    A_DATE,
    dict.fromkeys((AN_ENGINE, A_HOOK, A_SUITE, A_HOOK_SUITE), INSTALLED),
)


def a_project(case, files):
    holder = tempfile.TemporaryDirectory()
    case.addCleanup(holder.cleanup)
    target = Path(holder.name)
    for rel, content in files.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return target


def has_release_tag(release=A_RELEASE):
    result = subprocess.run(
        ["git", "-C", str(ROOT), "tag", "--list", release],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() == release


class Differences(unittest.TestCase):
    def test_an_untouched_install_has_none(self):
        target = a_project(self, BASELINE.files)
        self.assertEqual(own_changes.differences(target, BASELINE), [])

    def test_a_changed_engine_and_a_changed_hook_are_listed(self):
        files = dict(BASELINE.files) | {AN_ENGINE: b"mine\n", A_HOOK: b"mine\n"}
        target = a_project(self, files)
        self.assertEqual(
            own_changes.differences(target, BASELINE),
            [(own_changes.CHANGED, A_HOOK), (own_changes.CHANGED, AN_ENGINE)],
        )

    def test_a_missing_engine_is_listed_and_a_missing_suite_is_not(self):
        target = a_project(self, {A_HOOK: INSTALLED})
        self.assertEqual(
            own_changes.differences(target, BASELINE),
            [(own_changes.MISSING, AN_ENGINE)],
        )

    def test_a_hook_of_a_tool_the_project_never_installed_is_not_missing(self):
        baseline = own_changes.Baseline(
            A_RELEASE, A_DATE, dict.fromkeys((A_HOOK, A_VIBE_HOOK), INSTALLED)
        )
        target = a_project(self, {A_HOOK: INSTALLED})
        self.assertEqual(own_changes.differences(target, baseline), [])

    def test_a_missing_hook_of_an_installed_tool_is_listed(self):
        baseline = own_changes.Baseline(
            A_RELEASE, A_DATE, dict.fromkeys((A_HOOK, A_VIBE_HOOK), INSTALLED)
        )
        target = a_project(self, {A_HOOK: INSTALLED, ".vibe/hooks/other.py": b""})
        self.assertEqual(
            own_changes.differences(target, baseline),
            [(own_changes.MISSING, A_VIBE_HOOK)],
        )

    def test_an_earlier_layout_keeps_its_suites_out_of_the_missing_list(self):
        baseline = own_changes.Baseline(
            AN_EARLIER_RELEASE,
            AN_EARLIER_DATE,
            dict.fromkeys((AN_EARLIER_ENGINE, AN_EARLIER_SUITE), INSTALLED),
            engines="scripts/",
        )
        target = a_project(self, {AN_EARLIER_ENGINE: b"mine\n"})
        self.assertEqual(
            own_changes.differences(target, baseline),
            [(own_changes.CHANGED, AN_EARLIER_ENGINE)],
        )

    def test_a_changed_suite_is_listed(self):
        files = dict(BASELINE.files) | {A_SUITE: b"mine\n"}
        target = a_project(self, files)
        self.assertEqual(
            own_changes.differences(target, BASELINE), [(own_changes.CHANGED, A_SUITE)]
        )


class WriteBaseline(unittest.TestCase):
    def test_the_installed_form_lands_under_the_directory(self):
        with tempfile.TemporaryDirectory() as td:
            into = Path(td) / "installed"
            own_changes.write_baseline(into, BASELINE, [AN_ENGINE])
            self.assertEqual((into / AN_ENGINE).read_bytes(), INSTALLED)
            self.assertFalse((into / A_HOOK).exists())

    def test_a_directory_with_content_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "kept.txt").write_text("kept", encoding="utf-8")
            with self.assertRaises(own_changes.OwnChangesError):
                own_changes.write_baseline(Path(td), BASELINE, [AN_ENGINE])
            self.assertFalse((Path(td) / AN_ENGINE).exists())


class CommandLine(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = own_changes.main(["own_changes.py", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_an_unknown_stack_or_a_stray_argument_prints_the_usage(self):
        for argv in (("cobol", "."), ("go",), ("go", ".", "--into")):
            with self.subTest(argv=argv):
                code, _, err = self.run_main(*argv)
                self.assertEqual(code, own_changes.USAGE_EXIT)
                self.assertIn("usage:", err)

    def test_a_project_without_a_release_date_is_named(self):
        target = a_project(self, {"AGENTS.md": b"# Rules\n"})
        code, _, err = self.run_main("go", str(target))
        self.assertEqual(code, own_changes.FAILURE_EXIT)
        self.assertIn("no release date", err)

    def test_a_date_no_tag_carries_is_named(self):
        target = a_project(self, {"AGENTS.md": b"<!-- harness: 1999-01-01 -->\n"})
        code, _, err = self.run_main("go", str(target))
        self.assertEqual(code, own_changes.FAILURE_EXIT)
        self.assertIn("no release tag", err)

    @unittest.skipUnless(has_release_tag(), f"this clone holds no {A_RELEASE} tag")
    def test_a_repository_named_in_the_environment_is_not_read(self):
        stamp = f"<!-- harness: {A_DATE} -->\n".encode()
        target = a_project(self, {"AGENTS.md": stamp})
        elsewhere = a_project(self, {})
        subprocess.run(["git", "init", "-q", str(elsewhere)], check=True)
        result = subprocess.run(
            [sys.executable, str(ROOT / "own_changes.py"), "go", str(target)],
            env={**os.environ, "GIT_DIR": str(elsewhere / ".git")},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotIn("no release tag", result.stderr)

    @unittest.skipUnless(has_release_tag(), f"this clone holds no {A_RELEASE} tag")
    def test_a_real_release_is_the_baseline_and_one_edit_is_the_one_change(self):
        baseline = own_changes.baseline_of("go", A_DATE)
        self.assertEqual(baseline.release, A_RELEASE)
        self.assertIn(A_HOOK, baseline.files)
        files = dict(baseline.files) | {
            "AGENTS.md": f"<!-- harness: {A_DATE} -->\n".encode(),
            AN_ENGINE: baseline.files[AN_ENGINE] + b"# mine\n",
        }
        target = a_project(self, files)
        with tempfile.TemporaryDirectory() as td:
            into = Path(td) / "installed"
            code, out, err = self.run_main("go", str(target), "--into", str(into))
            self.assertEqual(code, 0, err)
            self.assertIn(f"baseline: {A_RELEASE} ({A_DATE})", out)
            self.assertIn("1 file(s) differ", out)
            self.assertIn(f"changed {AN_ENGINE}", out)
            self.assertEqual((into / AN_ENGINE).read_bytes(), baseline.files[AN_ENGINE])

    @unittest.skipUnless(
        has_release_tag(AN_EARLIER_RELEASE),
        f"this clone holds no {AN_EARLIER_RELEASE} tag",
    )
    def test_an_edit_to_an_engine_of_the_earlier_layout_is_the_one_change(self):
        baseline = own_changes.baseline_of("go", AN_EARLIER_DATE)
        self.assertEqual(baseline.release, AN_EARLIER_RELEASE)
        self.assertIn(AN_EARLIER_ENGINE, baseline.files)
        files = dict(baseline.files) | {
            "AGENTS.md": f"<!-- harness: {AN_EARLIER_DATE} -->\n".encode(),
            AN_EARLIER_ENGINE: baseline.files[AN_EARLIER_ENGINE] + b"# mine\n",
        }
        target = a_project(self, files)
        code, out, err = self.run_main("go", str(target))
        self.assertEqual(code, 0, err)
        self.assertIn("1 file(s) differ", out)
        self.assertIn(f"changed {AN_EARLIER_ENGINE}", out)

    @unittest.skipUnless(has_release_tag(), f"this clone holds no {A_RELEASE} tag")
    def test_the_report_says_what_an_install_from_a_later_commit_shows(self):
        baseline = own_changes.baseline_of("go", A_DATE)
        files = dict(baseline.files) | {
            "AGENTS.md": f"<!-- harness: {A_DATE} -->\n".encode()
        }
        _, out, _ = self.run_main("go", str(a_project(self, files)))
        self.assertIn(f"a commit after {A_RELEASE}", out)


if __name__ == "__main__":
    unittest.main()
