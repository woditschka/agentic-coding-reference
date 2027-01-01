"""A trial's runs on record: how a sweep starts and names them, which pages show them, and the bar they read under."""

import datetime
import io
import json
import sys
import unittest
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import DEFAULT, Mock, patch

import compare_tools
import progress
import run_eval
import summarize
import tool_runs
from pages import trial_page
from records import ledger_facts, run_records
from trials import generalist_trial

from tests.folders import a_folder
from tests.test_summarize import a_placed_manifest, a_run, patch_runs_dir

TRIAL = generalist_trial.NAME
BASELINE = generalist_trial.BASELINE_TAG
SOME_TASK = "visit-edit"
SOME_VERSION = "v0.0.1"
A_RESULT = {
    "schema": run_records.RESULT_SCHEMA,
    "bar": run_records.BAR_VERSION,
    "status": "complete",
}


def a_folder_of(runs_dir, infix="-generalist", rep=1, result=None, **manifest):
    """Write a run folder with the given word before its rep, and return it."""
    record = a_placed_manifest(rep=rep, **manifest)
    name = f"2026-12-30-{record['task']['id']}{infix}-r{rep}"
    folder = runs_dir / record["version"]["label"] / name
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps(record), encoding="utf-8")
    (folder / "result.json").write_text(
        json.dumps(A_RESULT if result is None else result), encoding="utf-8"
    )
    return folder


def a_trial_block(**fields):
    return {"name": TRIAL, "baseline": SOME_VERSION, **fields}


THE_TRIAL = generalist_trial.THE_TRIAL
THE_TRIAL_ARM = run_eval.VersionRef(BASELINE, "tag", "0.8.2", THE_TRIAL)


class TrialArm(unittest.TestCase):
    def test_the_trial_runs_alone_on_each_version_or_beside_its_team(self):
        dev = run_eval.VersionRef("dev-0123abcd", "dev", "0.8.2")
        tag = run_eval.VersionRef(BASELINE, "tag", "0.8.2")
        cases = [
            (None, False, [(BASELINE, None), (dev.label, None)]),
            (THE_TRIAL, False, [(BASELINE, THE_TRIAL), (dev.label, THE_TRIAL)]),
            (
                THE_TRIAL,
                True,
                [
                    (BASELINE, None),
                    (BASELINE, THE_TRIAL),
                    (dev.label, None),
                    (dev.label, THE_TRIAL),
                ],
            ),
        ]
        for trial, with_team, expected in cases:
            with self.subTest(trial=trial is not None, with_team=with_team):
                arms = run_eval.sweep_arms([tag, dev], trial, with_team=with_team)
                self.assertEqual([(arm.label, arm.trial) for arm in arms], expected)

    def test_both_arms_of_one_sweep_keep_scratch_trees_of_their_own(self):
        team = run_eval.VersionRef(BASELINE, "tag", "0.8.2")
        self.assertNotEqual(team.arm_name, THE_TRIAL_ARM.arm_name)

    def test_a_trials_transcripts_and_quarantine_lie_under_its_version(self):
        # The recost and the rescue find both by the version's label.
        scratch = a_folder(self)
        out_dir = scratch / "out"
        out_dir.mkdir()
        cell = Mock(
            spec=run_eval.CellRun,
            arm=run_eval.Arm(THE_TRIAL_ARM, scratch, "a-plugin"),
            attempt="a-run-generalist-r1-T000000",
            out_dir=out_dir,
        )
        with patch.object(run_eval, "SCRATCH", scratch), redirect_stdout(io.StringIO()):
            saved = run_eval.CellRun.transcripts_dir.fget(cell)
            run_eval._quarantine(cell, {"status": "complete"}, ["a leak"])
        self.assertEqual(saved, scratch / "transcripts" / BASELINE / cell.attempt)
        held = scratch / "quarantine" / BASELINE / cell.attempt
        self.assertTrue((held / "result.json").is_file())

    def test_the_manifest_names_the_trial_its_baseline_its_commit_and_its_plugin(self):
        source = a_folder(self)
        manifest = source / "plugins" / "a-plugin" / ".claude-plugin" / "plugin.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text('{"version": "0.8.1-generalist.abc"}', encoding="utf-8")
        arm = run_eval.Arm(THE_TRIAL_ARM, source, "a-plugin")
        self.assertEqual(
            run_eval.trial_fields(arm, THE_TRIAL, "abc1234", dirty=False),
            {
                "tool": "claude",
                "trial": {
                    "name": TRIAL,
                    "baseline": BASELINE,
                    "sha": "abc1234",
                    "dirty": False,
                    "plugin_version": "0.8.1-generalist.abc",
                },
            },
        )

    def test_a_recorded_run_of_an_uncommitted_trial_is_refused(self):
        dev = run_eval.VersionRef("dev-1", "dev", "0.8.2", trial=THE_TRIAL)
        for dirty, arm, refused in (
            (True, THE_TRIAL_ARM, True),
            (False, THE_TRIAL_ARM, False),
            (True, dev, False),
        ):
            with (
                self.subTest(dirty=dirty, arm=arm.label),
                patch.object(run_eval, "trial_commit", return_value=("a", dirty)),
                self.assertRaises(RuntimeError) if refused else nullcontext(),
            ):
                run_eval.refuse_uncommitted_trial([arm])

    def test_a_sweep_asks_for_committed_trial_files_before_its_first_cell(self):
        args = SimpleNamespace(
            offline=True,
            oracle_check=False,
            version=[BASELINE],
            trial=TRIAL,
            with_team=False,
        )
        with (
            patch.multiple(
                run_eval,
                resolve_base=DEFAULT,
                load_accounting=DEFAULT,
                Sweep=DEFAULT,
                SweepOptions=DEFAULT,
                _exec_mode_name=DEFAULT,
                _sweep=DEFAULT,
                trial_commit=Mock(return_value=("a", True)),
            ) as replaced,
            self.assertRaisesRegex(RuntimeError, "uncommitted files"),
        ):
            run_eval._held_run(args, None, {}, [])
        replaced["_sweep"].assert_not_called()

    def test_a_trial_arm_is_routed_by_the_trials_own_engine(self):
        source = a_folder(self)
        engines = source / "plugins" / "a-plugin" / "_engine" / "scripts" / "agent-team"
        engines.mkdir(parents=True)
        for name in ("handoff.py", generalist_trial.ROUTE):
            (engines / name).write_text("", encoding="utf-8")
        team = run_eval.VersionRef(BASELINE, "tag", "0.8.2")
        for version, engine in (
            (team, "handoff.py"),
            (THE_TRIAL_ARM, generalist_trial.ROUTE),
        ):
            with self.subTest(engine=engine):
                arm = run_eval.Arm(version, source, "a-plugin")
                self.assertEqual(run_eval.arm_engine(arm).name, engine)

    def test_a_cells_folder_carries_the_trials_word_before_the_rep(self):
        runs_dir = patch_runs_dir(self)
        sweep = SimpleNamespace(
            options=SimpleNamespace(model="a-model", era_contract=False),
            cfg=SimpleNamespace(model=""),
            mode_name="claude-dev",
        )
        arm = run_eval.Arm(THE_TRIAL_ARM, a_folder(self), "a-plugin")
        with (
            patch.object(run_eval, "RUNS_DIR", runs_dir),
            patch.object(run_eval, "SCRATCH", a_folder(self)),
        ):
            cell = run_eval._cell_run(sweep, arm, SimpleNamespace(id=SOME_TASK))
        self.assertTrue(cell.run_name.endswith(f"-{SOME_TASK}-generalist-r1"))
        self.assertEqual(cell.out_dir, runs_dir / BASELINE / cell.run_name)

    def test_a_trial_is_refused_with_a_verb_that_starts_no_run_of_it(self):
        for verb in ("--judge-runs", "--rejudge", "--era-contract"):
            argv = ["run_eval.py", "--trial", TRIAL, verb]
            with (
                self.subTest(verb=verb),
                patch.object(sys, "argv", argv),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit),
            ):
                run_eval._parse_args()

    def test_the_result_names_the_trial_and_a_run_of_the_harness_names_none(self):
        self.assertEqual(run_eval._result_record("a-run", THE_TRIAL)["trial"], TRIAL)
        self.assertNotIn("trial", run_eval._result_record("a-run"))


class InstalledPlugin(unittest.TestCase):
    def a_pair(self):
        root = a_folder(self)
        for name in ("built", "installed"):
            (root / name).mkdir()
            (root / name / "a.md").write_text("text", encoding="utf-8")
        return root / "built", root / "installed"

    def test_a_copy_with_a_file_the_tool_added_matches(self):
        built, installed = self.a_pair()
        (installed / ".orphaned_at").write_text("1", encoding="utf-8")
        self.assertEqual(run_eval.installed_differences(built, installed), [])

    def test_an_older_copy_under_the_same_version_is_told_apart(self):
        built, installed = self.a_pair()
        (installed / "a.md").write_text("older", encoding="utf-8")
        (built / "b.md").write_text("new", encoding="utf-8")
        self.assertEqual(
            run_eval.installed_differences(built, installed), ["a.md", "b.md"]
        )

    def test_the_folder_the_session_reads_comes_before_the_cached_copy(self):
        listed = {"id": "a@b", "installPath": "/cache"}
        for entry, expected in (
            (listed, "/cache"),
            ({**listed, "readFromFolder": "/source"}, "/source"),
        ):
            with self.subTest(expected=expected):
                path = run_eval.install_path(json.dumps([entry]), "a@b")
                self.assertEqual(path, Path(expected))

    def test_a_listing_without_the_plugin_is_no_match(self):
        built, _installed = self.a_pair()
        path = run_eval.install_path("[]", "a@b")
        self.assertTrue(run_eval.installed_differences(built, path))


class TrialFolder(unittest.TestCase):
    def scanned(self):
        with redirect_stderr(io.StringIO()):
            every, unloaded = run_records.scan_every_run()
            harness, _ = run_records.scan_runs()
        return every, harness, [folder.reason for folder in unloaded]

    def test_a_trial_run_loads_and_is_no_run_of_the_harness(self):
        a_folder_of(
            patch_runs_dir(self),
            result={**A_RESULT, "trial": TRIAL},
            trial=a_trial_block(),
        )
        every, harness, refused = self.scanned()
        self.assertEqual(
            ([r.trial for r in every], harness, refused), ([TRIAL], [], [])
        )

    def test_a_trial_and_the_team_hold_the_same_rep_side_by_side(self):
        runs_dir = patch_runs_dir(self)
        a_folder_of(runs_dir, infix="")
        a_folder_of(
            runs_dir, result={**A_RESULT, "trial": TRIAL}, trial=a_trial_block()
        )
        every, harness, refused = self.scanned()
        self.assertEqual((len(every), len(harness), refused), (2, 1, []))

    def test_a_folder_whose_records_disagree_on_the_trial_is_refused(self):
        trial, named = a_trial_block(), {**A_RESULT, "trial": TRIAL}
        cases = {
            "the result alone names it": ("-generalist", named, {}),
            "the manifest alone names it": ("-generalist", A_RESULT, {"trial": trial}),
            "the folder does not": ("", named, {"trial": trial}),
            "the folder alone does": ("-generalist", A_RESULT, {}),
            "nobody declared it": (
                "-generalist",
                {**A_RESULT, "trial": "x"},
                {"trial": {"name": "x"}},
            ),
        }
        for case, (infix, result, manifest) in cases.items():
            with self.subTest(case):
                a_folder_of(patch_runs_dir(self), infix, result=result, **manifest)
                every, _harness, refused = self.scanned()
                self.assertEqual((every, len(refused)), ([], 1))

    def test_the_tools_comparison_counts_no_trial_run(self):
        folder = a_folder_of(
            patch_runs_dir(self),
            result={**A_RESULT, "trial": TRIAL},
            trial=a_trial_block(),
        )
        self.assertFalse(compare_tools.read_record(folder.parent).finished)

    def test_a_sweep_of_the_trial_reports_the_trials_cells_alone(self):
        runs_dir = patch_runs_dir(self)
        a_folder_of(runs_dir, infix="")
        folder = a_folder_of(runs_dir, rep=2)
        version_dir = folder.parent
        task = a_placed_manifest()["task"]["id"]
        found = progress.cell_folders(version_dir, task, TRIAL)
        self.assertEqual(found, {2: folder})
        self.assertEqual(list(progress.cell_folders(version_dir, task)), [1])

    def test_a_sweeps_cell_name_is_split_into_its_label_and_its_trial(self):
        for label in (BASELINE, "dev-0123abcd-dirty"):
            with self.subTest(label=label):
                self.assertEqual(progress.split_arm(label), (label, None))
                self.assertEqual(progress.split_arm(f"{label}-{TRIAL}"), (label, TRIAL))

    def test_a_tagged_trial_is_read_beside_the_team_of_its_own_version(self):
        self.assertEqual(progress.team_range(BASELINE, TRIAL), BASELINE)
        self.assertIsNone(progress.team_range("dev-0123abcd", TRIAL))
        self.assertIsNone(progress.team_range(BASELINE, None))

    def test_a_trials_folder_is_no_recorded_range_for_a_sweep(self):
        self.assertIsNone(
            progress.CLAUDE_RUN.fullmatch(f"2026-12-30-{SOME_TASK}-generalist-r1")
        )


class TrialPage(unittest.TestCase):
    def page(self, *runs, spent=None):
        return trial_page.render_trial(TRIAL, list(runs), spent=spent)

    def test_a_trial_without_a_run_has_no_page(self):
        self.assertIsNone(self.page(a_run()))

    def test_the_team_stands_beside_the_trial_on_the_same_base_alone(self):
        page = self.page(
            a_run(trial=TRIAL, folder="runs/the-trial"),
            a_run(folder="runs/the-team"),
            a_run(epoch="f" * 40, rep=2, folder="runs/another-base"),
            a_run(version="v9.9.9", rep=3, folder="runs/another-version"),
        )
        self.assertIn("| Team | [r1](runs/the-team/README.md)", page)
        self.assertIn("| Generalist | [r1](runs/the-trial/README.md)", page)
        self.assertNotIn("runs/another", page)

    def test_a_trial_run_alone_is_shown_without_a_team_row(self):
        page = self.page(a_run(trial=TRIAL))
        self.assertIn("| Generalist |", page)
        self.assertNotIn("| Team |", page)

    def test_each_tool_has_a_section_with_its_own_team(self):
        page = self.page(
            a_run(trial=TRIAL),
            a_run(trial=TRIAL, tool="vibe", folder="runs/vibe-trial"),
            a_run(tool="vibe", folder="runs/vibe-team"),
            a_run(tool="codex", folder="runs/codex-team"),
        )
        section = page.split(" on Mistral Vibe\n")[1]
        self.assertIn("runs/vibe-trial", section)
        self.assertIn("runs/vibe-team", section)
        self.assertNotIn("runs/codex-team", page)

    def test_each_build_of_the_trial_has_a_section_of_its_own(self):
        one = a_run(trial=TRIAL, trial_build="0.8.1-generalist.aaa", cost=2.0)
        other = a_run(trial=TRIAL, trial_build="0.8.1-generalist.bbb", rep=2, cost=8.0)
        self.assertIn(f"\n## {one.version}\n", self.page(one))
        page = self.page(one, other)
        for build in (one.trial_build, other.trial_build):
            self.assertIn(f"## {one.version}, trial build {build}\n", page)
        self.assertNotIn("$5.00", page)

    def test_a_build_from_uncommitted_files_says_so(self):
        build = "0.8.1-generalist.aaa"
        page = self.page(a_run(trial=TRIAL, trial_build=build, trial_dirty=True))
        self.assertIn(f"built as `{build}` from uncommitted files", page)

    def test_a_review_that_was_not_independent_is_named(self):
        fault = "prompt_as_printed"
        page = self.page(a_run(trial=TRIAL, trial_misses=(fault,)))
        self.assertIn(THE_TRIAL.misses[fault], page)
        self.assertNotIn("Not as planned", self.page(a_run(trial=TRIAL)))

    def test_the_totals_are_also_stated_without_the_change_grader(self):
        page = self.page(
            a_run(trial=TRIAL, folder="the-trial", wall=300.0),
            a_run(folder="the-team", wall=600.0, grading_seconds=60.0),
            spent={
                "the-trial": {"Main session": 3.0},
                "the-team": {"Build": 6.0, "Change grading": 1.0},
            },
        )
        self.assertIn("| Total without change grading | $6.00 | $3.00 |", page)
        self.assertIn("| Time without change grading | 9.0 min | 5.0 min |", page)

    def test_a_run_under_a_minute_is_shown_in_seconds(self):
        page = self.page(a_run(trial=TRIAL, wall=28.4))
        self.assertIn("| 28 s |", page)

    def test_the_money_is_split_by_the_part_of_the_work(self):
        page = self.page(
            a_run(trial=TRIAL, folder="the-trial"),
            a_run(folder="the-team"),
            spent={
                "the-trial": {"Main session": 3.0, "Review": 1.0},
                "the-team": {"Build": 6.0, "Review": 2.0},
            },
        )
        self.assertIn("| Main session | — | $3.00 (75%) |", page)
        self.assertIn("| Build | $6.00 (75%) | — |", page)
        self.assertIn("| **Total** | **$8.00** | **$4.00** |", page)

    def test_a_run_without_a_split_leaves_the_money_table_out(self):
        page = self.page(
            a_run(trial=TRIAL, folder="the-trial"),
            a_run(folder="the-team"),
            spent={"the-team": {"Build": 6.0}},
        )
        self.assertNotIn(trial_page.MONEY_HEADING, page)


class TrialEnd(unittest.TestCase):
    def test_a_trial_past_its_end_date_is_named(self):
        end = THE_TRIAL.ends
        self.assertIsNone(summarize.trial_end_notice(end))
        late = summarize.trial_end_notice(end + datetime.timedelta(days=1))
        self.assertIn(TRIAL, late)


class StageCosts(unittest.TestCase):
    def test_every_agent_counts_toward_the_part_of_the_work_it_does(self):
        names = {
            "(parent)": "Main session",
            "agent-team-spring-boot:product-requirements-expert": "Requirements",
            "agent-team-spring-boot:feature-implementer-routine": "Build",
            "agent-team-spring-boot:generalist-reviewer": "Review",
            "test-reviewer": "Review",
            "general-purpose": "Other agents",
        }
        for name, stage in names.items():
            with self.subTest(name):
                self.assertEqual(trial_page.agent_stage(name), stage)

    def test_a_record_sums_its_agents_and_one_without_them_splits_nothing(self):
        agents = [
            {"agent_type": "test-reviewer", "totals": {"cost": 1.0}},
            {"agent_type": "doc-reviewer", "totals": {"cost": 0.5}},
        ]
        self.assertEqual(trial_page.stage_costs({"per_agent": agents}), {"Review": 1.5})
        self.assertEqual(trial_page.stage_costs({"total": {"cost": 1.0}}), {})


class TrialDevPage(unittest.TestCase):
    A_DEV_LABEL = "dev-0123abcd"

    def test_a_dev_run_of_a_trial_loads(self):
        a_folder_of(
            patch_runs_dir(self),
            result={**A_RESULT, "trial": TRIAL},
            trial=a_trial_block(),
            version={"label": self.A_DEV_LABEL, "kind": "dev"},
        )
        with redirect_stderr(io.StringIO()):
            every, unloaded = run_records.scan_every_run()
        self.assertEqual(([r.trial for r in every], unloaded), ([TRIAL], []))

    def test_a_dev_run_stands_on_the_local_page_alone(self):
        runs = [a_run(trial=TRIAL), a_run(trial=TRIAL, version=self.A_DEV_LABEL)]
        pages = trial_page.trial_views(runs)
        committed = pages.pop(trial_page.trial_page_path(TRIAL))
        local = pages.pop(trial_page.trial_page_path(TRIAL, dev=True))
        self.assertNotIn(self.A_DEV_LABEL, committed)
        self.assertIn(self.A_DEV_LABEL, local)

    def test_a_trial_run_on_dev_alone_has_no_committed_page(self):
        pages = trial_page.trial_views([a_run(trial=TRIAL, version=self.A_DEV_LABEL)])
        self.assertEqual(list(pages), [trial_page.trial_page_path(TRIAL, dev=True)])


class TrialVersions(unittest.TestCase):
    OLD, NEW = "v0.8.0", "v0.9.0"

    def pages(self, *versions):
        """Return the trial's pages over the versions, by file name; each side has one run a version."""
        runs = [
            a_run(trial=trial, version=version, accounted_cost=cost)
            for version, own in versions
            for trial, cost in ((None, 10.0), (TRIAL, own))
        ]
        views = trial_page.trial_views(runs)
        return {path.name: text for path, text in views.items()}

    def test_each_version_keeps_a_report_of_its_own(self):
        pages = self.pages((self.OLD, 6.0), (self.NEW, 4.0))
        entry = pages[trial_page.trial_page_path(TRIAL).name]
        for version, other in ((self.OLD, self.NEW), (self.NEW, self.OLD)):
            name = trial_page.trial_report_path(TRIAL, version).name
            self.assertIn(f"(trials/{name})", entry)
            self.assertIn(version, pages[name])
            self.assertNotIn(other, pages[name])

    def test_the_versions_stand_beside_each_other_with_the_gap_to_the_team(self):
        entry = self.pages((self.OLD, 6.0), (self.NEW, 4.0))["TRIAL-generalist.md"]
        minus = "\N{MINUS SIGN}"
        self.assertRegex(entry, rf"\| {self.OLD} \|[^\n]*{minus}40%")
        self.assertRegex(entry, rf"\| {self.NEW} \|[^\n]*{minus}60%")

    def test_one_version_alone_has_its_row_and_no_figure_over_time(self):
        pages = self.pages((self.NEW, 4.0))
        name = trial_page.trial_report_path(TRIAL, self.NEW).name
        self.assertIn(f"| [{self.NEW}](trials/{name}) |", pages["TRIAL-generalist.md"])
        self.assertNotIn("generalist-trend.svg", pages["TRIAL-generalist.md"])
        self.assertNotIn("generalist-trend.svg", pages)

    def test_the_entry_page_leaves_the_tasks_to_the_report(self):
        pages = self.pages((self.NEW, 4.0))
        report = pages[trial_page.trial_report_path(TRIAL, self.NEW).name]
        entry = pages["TRIAL-generalist.md"]
        for page in (entry, report):
            self.assertIn("### What this does not show", page)
        for heading in ("### The aspects of quality", "### At a glance"):
            self.assertIn(heading, report)
            self.assertNotIn(heading, entry)


class TrialReport(unittest.TestCase):
    """What a version's report says of every tool's runs."""

    def views(self, **fields):
        """Return the pages over one task, which each of three tools ran in both shapes."""
        runs = [
            a_run(trial=trial, tool=tool, folder=f"{tool}-{trial}", **fields)
            for tool in ("claude", "codex", "vibe")
            for trial in (None, TRIAL)
        ]
        patch = (
            "diff --git a/src/main/java/A.java b/src/main/java/A.java\n"
            "--- a/src/main/java/A.java\n+++ b/src/main/java/A.java\n"
            "@@ -1 +1 @@\n-old\n+new\n"
        )
        self.report = trial_page.trial_report_path(TRIAL, runs[0].version).name
        views = trial_page.trial_views(runs, {r.folder: patch for r in runs})
        return {path.name: text for path, text in views.items()}

    def test_the_report_links_the_diffs_of_every_tool(self):
        views = self.views()
        self.assertNotIn("Code diff", views[self.report])
        for tool in ("claude", "codex", "vibe"):
            name = f"{self.report.removesuffix('.md')}-{tool}.md"
            self.assertIn(f"]({name})", views[self.report])
            self.assertIn("Code diff", views[name])

    def test_a_record_that_misstates_the_first_message_is_explained(self):
        for opening, explained in (
            (run_records.ENTRY_OF_THE_TEAM, True),
            (tool_runs.ENTRY_OF_A_TRIAL, False),
        ):
            with self.subTest(opening=opening):
                runs_dir = patch_runs_dir(self)
                result = {**A_RESULT, "trial": TRIAL}
                a_folder_of(
                    runs_dir, result=result, trial=a_trial_block(), prep=[opening]
                )
                (run,), _unloaded = run_records.scan_every_run()
                views = trial_page.trial_views([run])
                report = views[trial_page.trial_report_path(TRIAL, run.version)]
                found = "**Wrong in the run records:**" in report
                self.assertEqual(found, explained)


class TrialBar(unittest.TestCase):
    """A trial records no review plan, and owes the approval of its last build all the same."""

    def label(self, *types, trial=TRIAL, route="blocked", rule=None):
        out = a_folder(self)
        records = [
            {"type": kind, "req_id": "REQ-A-001", "author": "generalist-reviewer"}
            | ({"verdict": "approved"} if kind == "review-feedback" else {})
            for kind in types
        ]
        (out / "handoff.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in records), encoding="utf-8"
        )
        result = {
            "status": "complete",
            "pipeline": {"route_decision": route, "route_rule": rule},
            **({"trial": trial} if trial else {}),
        }
        return run_eval.pipeline_incomplete(Path(out), "feature", result)

    def test_an_approved_last_build_finishes_the_slice(self):
        self.assertIsNone(self.label("build-pass", "review-feedback"))

    def test_a_build_after_the_approval_does_not(self):
        reworked = ("build-pass", "review-feedback", "build-pass")
        self.assertEqual(self.label(*reworked), ledger_facts.LATE_IMPLEMENTATION)

    def test_a_route_that_still_names_somebody_does_not(self):
        self.assertEqual(
            self.label("build-pass", "review-feedback", route="dispatch"),
            ledger_facts.ROUTER_OWES_DISPATCH,
        )

    def test_an_approval_that_waits_for_the_owner_does_not(self):
        approved = ("build-pass", "review-feedback")
        self.assertEqual(
            self.label(*approved, route="blocked", rule="reviewer-escalation"),
            ledger_facts.ROUTE_UNFINISHED,
        )
        self.assertIsNone(
            self.label(*approved, route="blocked", rule="feature-complete")
        )

    def test_a_ledger_of_the_harness_keeps_its_reading(self):
        reworked = ("build-pass", "review-feedback", "build-pass")
        self.assertIsNone(self.label(*reworked, trial=None))


if __name__ == "__main__":
    unittest.main()
