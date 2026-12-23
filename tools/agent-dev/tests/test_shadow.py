#!/usr/bin/env python3
"""Tests for what the launcher makes and removes in the folders a session writes."""

import io
import os
import pathlib
import stat
import unittest
from unittest import mock

import agent_dev as cli

from tests.marks import parallel_safe
from tests.support import SWAP_STEPS, Swap, a_folder, happened
from tests.test_cli import run_cli

# Every test here writes only under its own temporary folder, so the battery
# runs this file's classes side by side.
suite_mark = parallel_safe

SOME_CONTENT = "the operator's own"
SOME_TOOL = ("--tool", "claude")


def a_host_folder(test: unittest.TestCase) -> pathlib.Path:
    folder = a_folder(test)
    for name in ("history.jsonl", "kept"):
        (folder / name).write_text(SOME_CONTENT)
    return folder


def assert_untouched(test: unittest.TestCase, host_folder: pathlib.Path) -> None:
    test.assertEqual(
        {path.name: path.read_text() for path in host_folder.iterdir()},
        {"history.jsonl": SOME_CONTENT, "kept": SOME_CONTENT},
    )


class MountPoints(unittest.TestCase):
    """The entries of a shadow that the shared paths are mounted on."""

    def test_an_absent_entry_is_made_with_its_parents(self):
        shadow = a_folder(self)

        cli.make_mount_points(shadow, ["dir|projects/some-key", "file|history.jsonl"])

        self.assertTrue((shadow / "projects" / "some-key").is_dir())
        self.assertEqual((shadow / "history.jsonl").read_text(), "")

    def test_an_entry_of_the_right_kind_keeps_its_content(self):
        shadow = a_folder(self)
        (shadow / "projects").mkdir()
        (shadow / "projects" / "notes").write_text(SOME_CONTENT)
        (shadow / "history.jsonl").write_text(SOME_CONTENT)

        cli.make_mount_points(shadow, ["dir|projects", "file|history.jsonl"])

        self.assertEqual((shadow / "projects" / "notes").read_text(), SOME_CONTENT)
        self.assertEqual((shadow / "history.jsonl").read_text(), SOME_CONTENT)

    def test_an_entry_of_another_kind_is_replaced(self):
        for wanted, there in (
            ("dir", lambda path: path.write_text("no directory")),
            ("file", lambda path: (path / "inner").mkdir(parents=True)),
            ("file", os.mkfifo),
        ):
            with self.subTest(wanted=wanted):
                shadow = a_folder(self)
                there(shadow / "entry")

                cli.make_mount_points(shadow, [f"{wanted}|entry"])

                entry = (shadow / "entry").lstat()
                right_kind = stat.S_ISDIR if wanted == "dir" else stat.S_ISREG
                self.assertTrue(right_kind(entry.st_mode))

    def test_a_link_is_replaced_and_its_target_left_alone(self):
        for entry, link in (
            ("file|history.jsonl", "history.jsonl"),
            ("dir|projects", "projects"),
            ("file|projects/history.jsonl", "projects"),
        ):
            with self.subTest(entry=entry):
                shadow, host_folder = a_folder(self), a_host_folder(self)
                target = host_folder / "kept" if link.endswith("jsonl") else host_folder
                (shadow / link).symlink_to(target)

                cli.make_mount_points(shadow, [entry])

                self.assertFalse((shadow / link).is_symlink())
                assert_untouched(self, host_folder)

    def test_a_directory_swapped_for_a_link_meanwhile_leaves_its_target_alone(self):
        # A session of the same project may be running and owns the shadow.
        for entry, swapped in (
            ("file|projects/history.jsonl", "projects"),
            ("dir|projects/some-key", "projects"),
            ("file|history.jsonl", "history.jsonl"),
        ):
            reached = []
            for step in range(1, SWAP_STEPS + 1):
                with self.subTest(entry=entry, before_step=step):
                    shadow, host_folder = a_folder(self), a_host_folder(self)
                    (shadow / swapped).mkdir()
                    is_file = swapped.endswith("jsonl")
                    target = host_folder / "absent" if is_file else host_folder
                    verb = [*SOME_TOOL, "mount-points", str(shadow)]

                    if happened(Swap(shadow / swapped, target, step), verb, entry):
                        reached.append(step)

                    assert_untouched(self, host_folder)
            self.assertIn(1, reached)
            self.assertNotIn(SWAP_STEPS, reached, "a later step was never tried")


class ProjectState:
    """One project's shadow, where an overlay was kept in it, and where it belongs."""

    def __init__(self, folder: pathlib.Path) -> None:
        self.shadow = folder / "claude-state" / "some-key"
        self.shadow.mkdir(parents=True)
        self.inside = self.shadow / "plugins-data"
        self.overlay = folder / "claude-state-overlays" / "some-key" / "plugins-data"

    def place(self) -> None:
        cli.place_overlay(self.shadow, self.inside.name, self.overlay)


class Overlay(unittest.TestCase):
    """The writable directory a session gets beneath a read-only share."""

    def test_a_first_launch_gets_an_empty_directory(self):
        state = ProjectState(a_folder(self))
        state.place()
        self.assertEqual(list(state.overlay.iterdir()), [])

    def test_what_an_earlier_version_kept_in_the_shadow_is_taken_over(self):
        state = ProjectState(a_folder(self))
        state.inside.mkdir()
        (state.inside / "state.json").write_text(SOME_CONTENT)

        state.place()

        self.assertEqual((state.overlay / "state.json").read_text(), SOME_CONTENT)
        self.assertFalse(state.inside.exists())

    def test_a_directory_the_session_locked_is_taken_over_too(self):
        for mode in (0o000, 0o555):
            with self.subTest(mode=oct(mode)):
                state = ProjectState(a_folder(self))
                state.inside.mkdir()
                (state.inside / "state.json").write_text(SOME_CONTENT)
                state.inside.chmod(mode)

                state.place()

                kept = state.overlay / "state.json"
                self.assertEqual(kept.read_text(), SOME_CONTENT)

    def test_a_takeover_that_was_cut_short_is_finished_by_the_next_launch(self):
        state = ProjectState(a_folder(self))
        taken = state.overlay.parent / ".taken-plugins-data"
        taken.mkdir(parents=True)
        (taken / "state.json").write_text(SOME_CONTENT)
        (state.inside / "made-since").mkdir(parents=True)

        state.place()

        self.assertEqual((state.overlay / "state.json").read_text(), SOME_CONTENT)

    def test_a_link_beside_the_shadow_is_replaced_by_the_projects_data(self):
        # A takeover that was cut short can leave one, and so can a restored backup.
        for name in (".taken-plugins-data", "plugins-data"):
            with self.subTest(left_at=name):
                state, host_folder = ProjectState(a_folder(self)), a_host_folder(self)
                state.overlay.parent.mkdir(parents=True)
                (state.overlay.parent / name).symlink_to(host_folder)
                state.inside.mkdir()
                (state.inside / "state.json").write_text(SOME_CONTENT)

                state.place()

                beside = list(state.overlay.parent.iterdir())
                self.assertEqual(beside, [state.overlay])
                self.assertFalse(state.overlay.is_symlink())
                kept = state.overlay / "state.json"
                self.assertEqual(kept.read_text(), SOME_CONTENT)
                assert_untouched(self, host_folder)

    def test_a_directory_swapped_for_a_link_meanwhile_is_not_taken_over(self):
        reached = []
        for step in range(1, SWAP_STEPS + 1):
            with self.subTest(before_step=step):
                state = ProjectState(a_folder(self))
                state.inside.mkdir()
                host_folder = a_host_folder(self)
                verb = [
                    *SOME_TOOL,
                    "place-overlay",
                    str(state.shadow),
                    state.inside.name,
                    str(state.overlay),
                ]

                if happened(Swap(state.inside, host_folder, step), verb):
                    reached.append(step)

                self.assertFalse(state.overlay.is_symlink())
                assert_untouched(self, host_folder)
        self.assertIn(1, reached)
        self.assertNotIn(SWAP_STEPS, reached, "a later step was never tried")

    def test_a_link_in_the_shadow_is_never_taken_over(self):
        state = ProjectState(a_folder(self))
        host_folder = a_host_folder(self)
        state.inside.symlink_to(host_folder)

        state.place()

        self.assertFalse(state.overlay.is_symlink())
        self.assertEqual(list(state.overlay.iterdir()), [])
        assert_untouched(self, host_folder)

    def test_a_later_launch_keeps_the_directory_and_reads_nothing_from_the_shadow(self):
        state = ProjectState(a_folder(self))
        state.place()
        (state.overlay / "state.json").write_text(SOME_CONTENT)
        state.inside.symlink_to(a_host_folder(self))

        state.place()

        self.assertEqual((state.overlay / "state.json").read_text(), SOME_CONTENT)


class RunDirectory(unittest.TestCase):
    def test_the_verb_removes_a_directory_and_leaves_what_its_links_name(self):
        run, host_folder = a_folder(self) / "run", a_host_folder(self)
        (run / "locked").mkdir(parents=True)
        (run / "link").symlink_to(host_folder)
        (run / "locked").chmod(0)

        status, _, err = run_cli(*SOME_TOOL, "remove-tree", str(run))

        self.assertEqual((status, err), (0, ""))
        self.assertFalse(run.exists())
        assert_untouched(self, host_folder)

    @unittest.skipIf(os.geteuid() == 0, "root writes where the mode forbids it")
    def test_a_step_that_fails_names_the_directory_and_what_to_do(self):
        locked = a_folder(self)
        (locked / "run").mkdir()
        (locked / "some-key").write_text("no directory")
        self.addCleanup(locked.chmod, 0o700)
        locked.chmod(0o500)
        run, shadow = locked / "run", locked / "some-key"
        for verb, named, advice in (
            (["remove-tree", str(run)], run, f"rm -rf {run}"),
            (["mount-points", str(shadow)], shadow, "try again"),
            (["place-overlay", str(shadow), "x", str(run / "x")], shadow, "try again"),
        ):
            with self.subTest(verb=verb[0]):
                with mock.patch("sys.stdin", io.StringIO("dir|projects")):
                    status, _, err = run_cli(*SOME_TOOL, *verb)

                self.assertEqual(status, 1)
                self.assertIn(str(named), err)
                self.assertIn(advice, err)

    def test_an_absent_directory_needs_no_removal(self):
        absent = a_folder(self) / "run"
        self.assertEqual(run_cli(*SOME_TOOL, "remove-tree", str(absent))[0], 0)


if __name__ == "__main__":
    unittest.main()
