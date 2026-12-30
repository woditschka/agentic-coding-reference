"""Unit suite for the runner's sweep: one run at a time, the task list, the order, and the labels of a run."""

import datetime
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    VersionRef,
    attempt_name,
    best_effort,
    load_tasks,
    next_rep,
    sweep_order,
)

from tests.support import (
    FEATURE_TASK_ID,
    PAGED_TASK_ID,
    REFUSAL_TASK_ID,
)

A_TERMINAL_ESCAPE = "\x1b[2J"


class OneRunAtATime(unittest.TestCase):
    """A measuring run holds the bench; the next one waits for it."""

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        patcher = mock.patch.multiple(
            run_eval, SCRATCH=self.root, BENCH_LOCK=self.root / "bench.lock"
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def held_elsewhere(self) -> bool:
        """Whether another process finds the bench held."""
        probe = (
            "import fcntl, sys\n"
            "with open(sys.argv[1], 'a+') as handle:\n"
            "    try:\n"
            "        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
            "    except BlockingIOError:\n"
            "        sys.exit(3)\n"
        )
        done = subprocess.run(
            [sys.executable, "-c", probe, str(run_eval.BENCH_LOCK)], check=False
        )
        return done.returncode == 3

    def test_the_bench_is_held_for_the_run_and_free_after_it(self) -> None:
        with run_eval.one_run_at_a_time("a sweep"):
            self.assertTrue(self.held_elsewhere())

        self.assertFalse(self.held_elsewhere())

    def test_the_bench_is_free_after_a_run_that_broke(self) -> None:
        with self.assertRaises(RuntimeError), run_eval.one_run_at_a_time("a sweep"):
            raise RuntimeError("a cell broke")

        self.assertFalse(self.held_elsewhere())

    def test_the_lock_names_its_holder(self) -> None:
        with run_eval.one_run_at_a_time("run_vibe.py visit-edit"):
            text = run_eval.BENCH_LOCK.read_text(encoding="utf-8")

        self.assertEqual(text, f"run_vibe.py visit-edit, pid {os.getpid()}\n")

    def test_a_second_run_says_who_holds_the_bench_and_waits_for_it(self) -> None:
        holder = (
            "import fcntl, sys, time\n"
            "handle = open(sys.argv[1], 'a+')\n"
            "fcntl.flock(handle, fcntl.LOCK_EX)\n"
            "handle.write('a first run, pid 1\\n'); handle.flush()\n"
            "print('held', flush=True)\n"
            "time.sleep(1.5)\n"
        )
        first = subprocess.Popen(
            [sys.executable, "-c", holder, str(run_eval.BENCH_LOCK)],
            stdout=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(first.wait)
        assert first.stdout is not None
        self.addCleanup(first.stdout.close)
        first.stdout.readline()
        said = io.StringIO()

        with mock.patch("sys.stdout", said), run_eval.one_run_at_a_time("a second"):
            self.assertIsNotNone(first.wait(timeout=10))

        self.assertIn(
            "waiting: the bench is held by a first run, pid 1", said.getvalue()
        )


class SweepOrder(unittest.TestCase):
    """The version-interleaved cell order of a multi-version sweep."""

    A = VersionRef(label="v0.1.0", kind="tag", expected_version="0.1.0")
    B = VersionRef(label="v0.2.0", kind="tag", expected_version="0.2.0")

    def test_versions_alternate_within_each_task(self) -> None:
        reps, tasks, versions = 2, ["t1", "t2"], [self.A, self.B]
        order = sweep_order(reps, tasks, versions)
        self.assertEqual(
            [(task, v.label) for task, v in order[:4]],
            [
                ("t1", self.A.label),
                ("t1", self.B.label),
                ("t2", self.A.label),
                ("t2", self.B.label),
            ],
        )
        self.assertEqual(len(order), reps * len(tasks) * len(versions))

    def test_a_single_version_sweep_keeps_task_order(self) -> None:
        order = sweep_order(1, ["t1", "t2"], [self.A])
        self.assertEqual(
            [(task, v.label) for task, v in order], [("t1", "v0.1.0"), ("t2", "v0.1.0")]
        )


class TaskLoader(unittest.TestCase):
    """The task loader's kind/oracle lockstep."""

    def tasks_dir_with(self, kind: str, with_oracle: bool) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        task_dir = Path(holder.name) / "a-task"
        task_dir.mkdir()
        manifest = (
            f'id = "a-task"\nkind = "{kind}"\ntitle = "A task"\n'
            'req_prefix = "AAA"\nprompt = "Do the thing."\n'
        )
        if with_oracle:
            (task_dir / "oracle").mkdir()
            (task_dir / "oracle" / "Oracle.java").write_text("class Oracle {}\n")
            manifest += (
                '[[oracle]]\nfile = "Oracle.java"\ndest = "src/test/Oracle.java"\n'
                'test_class = "Oracle"\nbase_green = ["a"]\nbase_red = ["b"]\n'
            )
        (task_dir / "task.toml").write_text(manifest, encoding="utf-8")
        return Path(holder.name)

    def test_a_refusal_task_loads_without_an_oracle(self) -> None:
        tasks = load_tasks(self.tasks_dir_with("refusal", with_oracle=False))
        self.assertEqual(tasks["a-task"].oracles, ())
        self.assertTrue(tasks["a-task"].fingerprint())

    def test_a_refusal_task_with_an_oracle_is_refused(self) -> None:
        with self.assertRaises(RuntimeError):
            load_tasks(self.tasks_dir_with("refusal", with_oracle=True))

    def test_a_feature_task_without_an_oracle_is_refused(self) -> None:
        with self.assertRaises(RuntimeError):
            load_tasks(self.tasks_dir_with("feature", with_oracle=False))

    def test_a_task_id_that_ends_in_a_tools_name_is_refused(self) -> None:
        tasks_dir = self.tasks_dir_with("refusal", with_oracle=False)
        manifest = tasks_dir / "a-task" / "task.toml"
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace('"a-task"', '"a-task-codex"'),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(RuntimeError, "name of a tool"):
            load_tasks(tasks_dir)

    def test_the_committed_task_set_loads_clean(self) -> None:
        tasks = load_tasks()
        self.assertIn(REFUSAL_TASK_ID, tasks)
        self.assertEqual(tasks[REFUSAL_TASK_ID].kind, "refusal")
        self.assertIn("specialty-directory", tasks)


class CellTreesRemoved(unittest.TestCase):
    """A kept workspace stays for a reading or for its container, never with
    the cell's copy of the dependency cache."""

    def setUp(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        self.trees = run_eval.CellTrees(
            root / "work", root / "gradle-cell", root / "config"
        )
        self.kept_repository = run_eval.baseline_repository(self.trees.workdir)
        for folder in (*self.trees, self.kept_repository):
            (folder / "inside").mkdir(parents=True)

    def test_the_copy_of_the_dependency_cache_is_removed_beside_a_kept_workspace(
        self,
    ) -> None:
        run_eval.remove_cell_trees(self.trees, keep_workspace=True)
        self.assertFalse(self.trees.gradle_home.exists())
        self.assertTrue(self.trees.workdir.is_dir())
        self.assertTrue(self.trees.config_dir.is_dir())
        self.assertTrue(self.kept_repository.is_dir())

    def test_a_workspace_that_is_not_kept_goes_with_its_repository_copy_and_config(
        self,
    ) -> None:
        run_eval.remove_cell_trees(self.trees, keep_workspace=False)
        for folder in (*self.trees, self.kept_repository):
            self.assertFalse(folder.exists(), folder.name)

    def test_a_cell_without_a_config_folder_is_removed_all_the_same(self) -> None:
        trees = self.trees._replace(config_dir=None)
        run_eval.remove_cell_trees(trees, keep_workspace=False)
        self.assertFalse(trees.workdir.exists())

    def test_each_workspace_left_in_place_is_listed_with_the_command_that_removes_it(
        self,
    ) -> None:
        note = run_eval.left_in_place_note([self.trees])
        self.assertIn("1 workspace(s) left in place", note)
        self.assertIn("was not confirmed stopped", note)
        self.assertIn(
            f"rm -r {self.trees.workdir} {self.kept_repository} "
            f"{self.trees.config_dir}",
            note,
        )

    def test_a_sweep_that_left_no_workspace_says_nothing(self) -> None:
        self.assertEqual(run_eval.left_in_place_note([]), "")


class DevLabel(unittest.TestCase):
    def test_the_label_holds_eight_hex_digits_whatever_git_abbreviates_to(self) -> None:
        longer = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "core.abbrev",
            "GIT_CONFIG_VALUE_0": "12",
        }
        with mock.patch.dict(os.environ, longer):
            label = run_eval.resolve_version("dev").label
        self.assertRegex(label, r"\Adev-[0-9a-f]{8}(-dirty)?\Z")


class CapturedOutput(unittest.TestCase):
    def test_a_byte_that_is_no_utf8_is_replaced_and_the_output_kept(self) -> None:
        script = "import sys; sys.stdout.buffer.write(b'Stra\\xdfe')"

        captured = run_eval.sh([sys.executable, "-c", script])

        self.assertEqual(captured.stdout, "Stra\ufffde")


class AttemptName(unittest.TestCase):
    def test_the_attempt_suffixes_the_run_name_with_time_of_day(self) -> None:
        now = datetime.datetime(2026, 8, 22, 14, 32, 7, tzinfo=datetime.UTC)
        run = f"2026-08-22-{PAGED_TASK_ID}-r2"
        self.assertEqual(attempt_name(run, now), f"{run}-T{now:%H%M%S}")

    def test_two_attempts_at_one_cell_get_distinct_names(self) -> None:
        a = datetime.datetime(2026, 8, 22, 14, 32, 7, tzinfo=datetime.UTC)
        b = datetime.datetime(2026, 8, 22, 15, 1, 44, tzinfo=datetime.UTC)
        run = f"2026-08-22-{FEATURE_TASK_ID}-r1"
        self.assertNotEqual(attempt_name(run, a), attempt_name(run, b))


class NextRep(unittest.TestCase):
    def test_existing_reps_count_toward_the_next_number(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "v0.1.1"
            (vdir / "2026-08-05-visit-edit-r1").mkdir(parents=True)
            (vdir / "2026-08-22-visit-edit-r2").mkdir()
            self.assertEqual(next_rep("v0.1.1", "visit-edit", Path(tmp)), 3)

    def test_other_tasks_and_stray_folders_never_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "v0.1.1"
            (vdir / "2026-08-05-owners-page-param-r4").mkdir(parents=True)
            (vdir / "notes").mkdir()
            self.assertEqual(next_rep("v0.1.1", "visit-edit", Path(tmp)), 1)

    def test_a_missing_version_dir_starts_at_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(next_rep("v9.9.9", "visit-edit", Path(tmp)), 1)


def a_step_failing_with_a_terminal_escape() -> None:
    raise RuntimeError(f"probe said {A_TERMINAL_ESCAPE}hidden")


class BestEffortGuard(unittest.TestCase):
    def test_a_failing_step_records_its_error_without_terminal_escapes(self) -> None:
        result: dict[str, Any] = {}
        with tempfile.TemporaryDirectory() as tmp:
            outcome = best_effort(result, Path(tmp) / "run.log", "probe")(
                a_step_failing_with_a_terminal_escape
            )
        self.assertIsNone(outcome)
        (recorded,) = result["collection_errors"]
        self.assertIn("probe: probe said", recorded)
        self.assertNotIn("\x1b", recorded)


class EvalDefinitionsDirty(unittest.TestCase):
    """The manifest's dirty flag reads the eval definitions, never the sweep's own run folders."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name)
        (self.repo / "evals" / "tasks").mkdir(parents=True)
        (self.repo / "evals" / "tasks" / "task.toml").write_text("id = 1\n", "utf-8")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "commit",
            "-q",
            "-m",
            "base",
        )

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), *args], check=True)

    def test_a_clean_tree_is_not_dirty(self) -> None:
        self.assertFalse(run_eval.eval_definitions_dirty(self.repo))

    def test_a_new_run_folder_under_results_is_not_dirty(self) -> None:
        run_dir = self.repo / "evals" / "results" / "runs" / "dev-0000000a" / "r1"
        run_dir.mkdir(parents=True)
        (run_dir / "manifest.json").write_text("{}", encoding="utf-8")

        self.assertFalse(run_eval.eval_definitions_dirty(self.repo))

    def test_a_new_run_folder_under_results_leaves_the_whole_tree_clean(self) -> None:
        run_dir = self.repo / "evals" / "results" / "runs" / "v0.2.0" / "r1"
        run_dir.mkdir(parents=True)
        (run_dir / "manifest.json").write_text("{}", encoding="utf-8")

        self.assertFalse(run_eval.tree_dirty(self.repo, "."))

    def test_an_edited_task_definition_is_dirty(self) -> None:
        (self.repo / "evals" / "tasks" / "task.toml").write_text("id = 2\n", "utf-8")

        self.assertTrue(run_eval.eval_definitions_dirty(self.repo))

    def test_an_untracked_file_beside_the_definitions_is_dirty(self) -> None:
        (self.repo / "evals" / "new_task.toml").write_text("id = 3\n", "utf-8")

        self.assertTrue(run_eval.eval_definitions_dirty(self.repo))


if __name__ == "__main__":
    unittest.main()
