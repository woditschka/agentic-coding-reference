#!/usr/bin/env python3
"""The release cut: a step that fails after the stamps leaves the tree as it was.

Each test builds on the push gate's scratch repository, with the real release
script and its real shell library beside stand-ins for the steps it calls. A
stand-in takes its behavior from marker files outside the repository.
"""

import signal
import subprocess
import time
import unittest

from gated_checkout import Checkout, a_gated_checkout
from marks import parallel_safe

# Every test here writes only under its own temporary folder and only reads
# the repository, so the battery runs this script beside the others.
suite_mark = parallel_safe

SCRIPT = "harness/release-version.sh"
LIBRARY = "harness/registry.sh"
THE_RELEASE = "1.2.3"
THE_NEXT_RELEASE = "1.2.4"
THE_RELEASE_DATE = "2026-01-01"
STAMPS = {
    "harness/VERSION": f"{THE_RELEASE}\n",
    "harness/VERSION-DATE": f"{THE_RELEASE_DATE}\n",
    "harness/retired-paths.txt": "# retired\n",
    "CHANGELOG.md": "## [Unreleased]\n\n- A note.\n",
    "docs/adoption-guide.md": f'"ref": "mp-v{THE_RELEASE}"\n',
    "samples/kept.txt": "kept\n",
}
FAIL_CHANGELOG = "fail-changelog"
FAIL_PROPAGATE = "fail-propagate"
STRAY_PROPAGATE = "stray-propagate"
MOVED_ASIDE = ".scratch/release-revert"
SLOW_PROPAGATE = "slow-propagate"
PROPAGATING = "propagating"
# How long a slow propagation runs, and how long a test waits for it to start.
SLOW_SECONDS = 2
START_WAIT_SECONDS = 20

# Each stand-in writes what its real step writes, then fails on its marker.
STAND_INS = {
    "harness/package-marketplace.py": "",
    # The scan check: it fails on its marker, or on the tree the cut staged.
    "harness/scan-record.py": """
import pathlib, sys
control = pathlib.Path({control!r})
exported = (control / "exported").read_text().split()
(control / "exported").unlink()
if (control / "fail-scan").exists():
    sys.exit(1)
if (control / "fail-staged-scan").exists() and "HEAD" not in exported:
    sys.exit(1)
""",
    "harness/retired_paths.py": """
import pathlib
with pathlib.Path("harness/retired-paths.txt").open("a") as manifest:
    manifest.write("scripts/retired-by-this-cut.py\\n")
""",
    "harness/changelog.py": """
import pathlib, sys
if sys.argv[1] == "release":
    if (pathlib.Path({control!r}) / "fail-changelog").exists():
        sys.exit(1)
    pathlib.Path("CHANGELOG.md").write_text("## [" + sys.argv[2] + "]\\n")
""",
    "harness/propagate-harness.sh": """#!/bin/sh
echo propagated > samples/made-by-the-propagation.txt
echo changed >> samples/kept.txt
if [ -e {control}/stray-propagate ]; then
  mkdir -p docs/made-by-the-propagation
  echo rendered > docs/made-by-the-propagation/new.md
  echo rendered > harness/made-by-the-propagation.txt
  exit 1
fi
if [ -e {control}/slow-propagate ]; then
  touch {control}/propagating
  sleep 2
fi
[ ! -e {control}/fail-propagate ]
""",
    # An export names the tree it reads; a build writes nothing.
    "harness/release-branch.sh": """#!/bin/sh
[ "$1" != export ] || echo "$4" >> {control}/exported
exit 0
""",
}


def a_checkout_at_a_release(test: unittest.TestCase) -> Checkout:
    """Return a checkout of a tagged release, with the release script and stand-ins for its steps."""
    checkout = a_gated_checkout(test)
    checkout.copy_from_the_reference(SCRIPT, LIBRARY)
    for path, text in STAND_INS.items():
        checkout.write(path, text.format(control=str(checkout.control)))
        (checkout.work / path).chmod(0o755)
    for path, text in STAMPS.items():
        checkout.write(path, text)
    # The reference ignores its scratch folder.
    with (checkout.work / ".gitignore").open("a") as rules:
        rules.write("/.scratch/\n")
    checkout.commit("a-release")
    checkout.tag(f"v{THE_RELEASE}")
    return checkout


def cut(checkout: Checkout, version: str = THE_NEXT_RELEASE):
    return checkout.run_script(SCRIPT, version, interpreter="bash")


def pending(checkout: Checkout) -> str:
    return checkout.git("status", "--porcelain")


def tags(checkout: Checkout) -> list[str]:
    return checkout.git("tag", "--list").split()


class FailedCut(unittest.TestCase):
    def setUp(self):
        self.checkout = a_checkout_at_a_release(self)

    def assert_the_tree_is_as_it_was(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(pending(self.checkout), "", result.stderr)
        for path, text in STAMPS.items():
            self.assertEqual((self.checkout.work / path).read_text(), text, path)
        self.assertEqual(tags(self.checkout), [f"v{THE_RELEASE}"])

    def test_a_failed_changelog_step_leaves_the_tree_as_it_was(self):
        (self.checkout.control / FAIL_CHANGELOG).touch()
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)
        self.assertIn("reverting", result.stderr)

    def test_a_tree_that_differs_from_the_recorded_scan_is_not_cut(self):
        (self.checkout.control / "fail-scan").touch()
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)
        self.assertIn("not the ones the recorded scan read", result.stderr)
        self.assertNotIn("reverting", result.stderr)

    def test_a_file_the_cut_itself_changed_after_the_scan_reverts_the_cut(self):
        (self.checkout.control / "fail-staged-scan").touch()
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)
        self.assertIn("the cut changed a file the recorded scan read", result.stderr)
        self.assertIn("reverting", result.stderr)

    def test_a_failed_propagation_leaves_the_tree_as_it_was(self):
        (self.checkout.control / FAIL_PROPAGATE).touch()
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)
        self.assertIn("reverting", result.stderr)

    def test_a_refused_release_commit_leaves_the_tree_as_it_was(self):
        hook = self.checkout.work / ".githooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        self.checkout.commit("a-refusing-hook", "--no-verify")
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)

    def moved_aside(self):
        runs = list((self.checkout.work / MOVED_ASIDE).iterdir())
        self.assertEqual(len(runs), 1, runs)
        return runs[0]

    def test_a_new_file_outside_the_samples_is_moved_aside_and_named(self):
        # Another session may have written it while the cut ran.
        (self.checkout.control / STRAY_PROPAGATE).touch()
        result = cut(self.checkout)
        self.assert_the_tree_is_as_it_was(result)
        self.assertFalse((self.checkout.work / "docs/made-by-the-propagation").exists())
        self.assertFalse(
            (self.checkout.work / "harness/made-by-the-propagation.txt").exists()
        )
        kept = self.moved_aside()
        for path in (
            "docs/made-by-the-propagation/new.md",
            "harness/made-by-the-propagation.txt",
        ):
            self.assertEqual((kept / path).read_text(), "rendered\n", path)
            self.assertIn(f"{MOVED_ASIDE}/{kept.name}/{path}", result.stderr)

    def test_a_new_file_under_the_samples_is_removed(self):
        (self.checkout.control / STRAY_PROPAGATE).touch()
        result = cut(self.checkout)
        self.assertFalse(
            (self.checkout.work / "samples/made-by-the-propagation.txt").exists()
        )
        self.assertFalse((self.moved_aside() / "samples").exists())
        self.assertNotIn("samples/made-by-the-propagation.txt", result.stderr)

    def test_a_failed_cut_with_no_new_file_outside_the_samples_moves_nothing(self):
        (self.checkout.control / FAIL_PROPAGATE).touch()
        cut(self.checkout)
        self.assertFalse((self.checkout.work / MOVED_ASIDE).exists())

    def test_the_failure_says_that_edits_to_tracked_files_are_discarded(self):
        (self.checkout.control / FAIL_PROPAGATE).touch()
        self.assertIn("another session", cut(self.checkout).stderr)

    def test_an_ignored_file_survives_a_failed_cut(self):
        ignored = self.checkout.work / ".scratch-of-the-owner"
        with (self.checkout.work / ".gitignore").open("a") as rules:
            rules.write(f"/{ignored.name}\n")
        self.checkout.commit("an-ignore-rule")
        ignored.write_text("kept")
        (self.checkout.control / FAIL_PROPAGATE).touch()
        self.assert_the_tree_is_as_it_was(cut(self.checkout))
        self.assertEqual(ignored.read_text(), "kept")

    def cut_ended_by(self, signal_number):
        (self.checkout.control / SLOW_PROPAGATE).touch()
        running = subprocess.Popen(
            ["bash", SCRIPT, THE_NEXT_RELEASE],
            cwd=self.checkout.work,
            env=self.checkout.env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        deadline = time.monotonic() + START_WAIT_SECONDS
        while not (self.checkout.control / PROPAGATING).exists():
            self.assertLess(time.monotonic(), deadline, "the propagation never began")
            time.sleep(0.05)
        running.send_signal(signal_number)
        _, stderr = running.communicate(timeout=START_WAIT_SECONDS + SLOW_SECONDS)
        return subprocess.CompletedProcess(running.args, running.returncode, "", stderr)

    def test_a_cut_ended_by_a_termination_signal_leaves_the_tree_as_it_was(self):
        for signal_number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            with self.subTest(signal=signal_number.name):
                (self.checkout.control / PROPAGATING).unlink(missing_ok=True)
                result = self.cut_ended_by(signal_number)
                self.assert_the_tree_is_as_it_was(result)
                self.assertIn("reverting", result.stderr)


class RefusedCut(unittest.TestCase):
    """A cut a guard refuses has written nothing, and restores nothing."""

    def setUp(self):
        self.checkout = a_checkout_at_a_release(self)

    def edit_by_the_owner(self):
        (self.checkout.work / "samples/kept.txt").write_text("edited by the owner\n")
        (self.checkout.work / "samples/left-by-the-owner.txt").write_text("x")

    def assert_the_edit_is_kept(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("reverting", result.stderr)
        kept = (self.checkout.work / "samples/kept.txt").read_text()
        self.assertEqual(kept, "edited by the owner\n")
        self.assertTrue((self.checkout.work / "samples/left-by-the-owner.txt").exists())

    def test_a_version_that_is_not_greater_reverts_nothing(self):
        self.edit_by_the_owner()
        result = cut(self.checkout, THE_RELEASE)
        self.assert_the_edit_is_kept(result)

    def test_a_tree_that_is_not_clean_reverts_nothing(self):
        self.edit_by_the_owner()
        result = cut(self.checkout)
        self.assert_the_edit_is_kept(result)
        self.assertIn("not clean", result.stderr)

    def test_an_untracked_file_that_the_git_configuration_hides_stops_the_cut(self):
        self.checkout.git("config", "status.showUntrackedFiles", "no")
        (self.checkout.work / "left-by-the-owner").write_text("x")
        result = cut(self.checkout)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not clean", result.stderr)
        self.assertTrue((self.checkout.work / "left-by-the-owner").exists())

    def test_a_tag_of_the_version_left_by_a_dropped_cut_stops_the_cut_uncommitted(
        self,
    ):
        before = self.checkout.git("rev-parse", "HEAD")
        for prefix in ("v", "mp-v", "cp-v"):
            with self.subTest(prefix):
                left = f"{prefix}{THE_NEXT_RELEASE}"
                self.checkout.tag(left)

                result = cut(self.checkout)

                self.assertIn(f"left a tag behind ( {left} )", result.stderr)
                self.assertEqual(self.checkout.git("rev-parse", "HEAD"), before)
                self.checkout.git("tag", "-d", left)


class UntaggedCut(unittest.TestCase):
    def test_a_tag_step_that_fails_names_the_commands_that_finish_the_release(self):
        checkout = a_checkout_at_a_release(self)
        checkout.git("config", "tag.gpgSign", "true")
        checkout.git("config", "gpg.program", "false")

        result = cut(checkout)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"run: git tag -a v{THE_NEXT_RELEASE}", result.stderr)
        self.assertIn(
            f"harness/release-branch.sh build agent-team {THE_NEXT_RELEASE}",
            result.stderr,
        )


class PassingCut(unittest.TestCase):
    def setUp(self):
        self.checkout = a_checkout_at_a_release(self)

    def test_the_stamps_and_the_propagation_land_in_the_release_commit(self):
        result = cut(self.checkout)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(pending(self.checkout), "")
        self.assertIn(f"v{THE_NEXT_RELEASE}", tags(self.checkout))
        version = (self.checkout.work / "harness/VERSION").read_text()
        self.assertEqual(version, f"{THE_NEXT_RELEASE}\n")
        guide = (self.checkout.work / "docs/adoption-guide.md").read_text()
        self.assertIn(f"mp-v{THE_NEXT_RELEASE}", guide)
        self.assertTrue(
            (self.checkout.work / "samples/made-by-the-propagation.txt").exists()
        )


if __name__ == "__main__":
    unittest.main()
