#!/usr/bin/env python3
"""The scan record: what a set of scanner reports sums to, and how it differs from the recorded one."""

import contextlib
import io
import json
import os
import shutil
import unittest
from pathlib import Path

from _loader import load
from folders import a_folder

scan_record = load("scan_record", "scan-record.py")

A_PLUGIN = "agent-team-go"
A_BRANCH = "agent-team"
A_VERSION = "2.13.9"


def a_finding(rule, file, severity="HIGH"):
    return {"id": rule, "severity": severity, "location": {"file": file}}


def a_report(findings, **parts):
    return {
        "risk_assessment": {
            "score": parts.get("score", 100),
            "recommendation": parts.get("advice", "DO_NOT_INSTALL"),
        },
        "issues": findings,
        "metadata": {
            "skillspector_version": A_VERSION,
            "llm_requested": parts.get("llm", False),
        },
        "analysis_completeness": {
            "ledger_exceptions": [{"path": path} for path in parts.get("partial", ())]
        },
    }


class ScanFolder:
    """The reports of a scan, the plugins and branches it read, and the record it is held against."""

    def __init__(self, top: Path) -> None:
        self.reports = top / "reports"
        self.reports.mkdir()
        self.record = top / "scan-record.json"
        self.plugins = top / "plugins"
        self.branches = top / "branches"

    def a_plugin_file(self, name, text, plugin=A_PLUGIN):
        path = self.plugins / plugin / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def summed(self):
        return scan_record.summarize(self.reports, self.plugins, self.branches)

    def a_scan(self, plain, baselined, plugin=A_PLUGIN):
        if not (self.branches / plugin).is_dir():
            (self.plugins / plugin).mkdir(parents=True, exist_ok=True)
        # The digests are kept before the scanner writes a report. The line
        # the step prints is the fixture's, not a test's.
        with contextlib.redirect_stdout(io.StringIO()):
            if self.run_main("--begin") != 0:
                raise AssertionError("the scan did not begin")
        for suffix, report in (("", plain), ("-baseline", baselined)):
            path = self.reports / f"{plugin}{suffix}.json"
            path.write_text(json.dumps(report), encoding="utf-8")
        # Every report of the folder is of the one scan that just began.
        for path in self.reports.glob("*.json"):
            os.utime(path)

    def run_main(self, *flags):
        return scan_record.main(
            ["scan-record.py", str(self.reports), *flags],
            record=self.record,
            plugins=self.plugins,
            branches=self.branches,
        )

    def run_scanned(self):
        return scan_record.main(
            ["scan-record.py", "--scanned"],
            record=self.record,
            plugins=self.plugins,
            branches=self.branches,
        )

    def a_branch_file(self, name, text, branch=A_BRANCH):
        path = self.branches / branch / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def a_scan_folder(test: unittest.TestCase) -> ScanFolder:
    return ScanFolder(a_folder(test))


class Summary(unittest.TestCase):
    def setUp(self):
        self.scan = a_scan_folder(self)

    def test_a_plugin_is_summed_from_its_two_reports(self):
        plain = a_report(
            [
                a_finding("TM1", "skills/a/SKILL.md"),
                a_finding("TM1", "skills/a/SKILL.md"),
                a_finding("BH1", "hooks/hooks.json", "MEDIUM"),
            ],
            partial=("init.py", "hooks/hooks.json", "init.py"),
        )
        self.scan.a_scan(
            plain,
            a_report(
                [a_finding("BH1", "hooks/hooks.json", "MEDIUM")],
                score=9,
                advice="CAUTION",
            ),
        )

        summary = self.scan.summed()

        self.assertEqual(summary["scanner"], A_VERSION)
        plugin = summary["plugins"][A_PLUGIN]
        self.assertEqual(
            plugin["findings"], {"BH1 hooks/hooks.json": 1, "TM1 skills/a/SKILL.md": 2}
        )
        self.assertEqual(plugin["severities"], {"HIGH": 2, "MEDIUM": 1})
        self.assertEqual((plugin["score"], plugin["advice"]), (100, "DO_NOT_INSTALL"))
        self.assertEqual(plugin["open"], {"BH1 hooks/hooks.json": 1})
        self.assertEqual((plugin["open_score"], plugin["open_advice"]), (9, "CAUTION"))
        self.assertEqual(plugin["partial_files"], ["hooks/hooks.json", "init.py"])

    def test_a_folder_reached_through_a_link_is_summed_the_same(self):
        self.scan.a_plugin_file("README.md", "# widget\n")
        self.scan.a_branch_file("README.md", "# agent-team\n")
        self.scan.a_scan(a_report([]), a_report([]))
        link = a_folder(self) / "scan"
        link.symlink_to(self.scan.reports.parent)

        summary = scan_record.summarize(
            link / "reports", link / "plugins", link / "branches"
        )

        self.assertEqual(summary, self.scan.summed())

    def test_a_plugin_without_its_baselined_report_is_refused(self):
        self.scan.a_scan(a_report([]), a_report([]))
        (self.scan.reports / f"{A_PLUGIN}-baseline.json").unlink()

        with self.assertRaises(scan_record.ScanRecordError) as refusal:
            self.scan.summed()

        self.assertIn(f"{A_PLUGIN}-baseline.json", str(refusal.exception))

    def test_a_report_that_is_no_scanner_report_is_refused(self):
        self.scan.a_scan(a_report([]), a_report([]))
        (self.scan.reports / f"{A_PLUGIN}.json").write_text(
            '{"issues": 3}', encoding="utf-8"
        )

        with self.assertRaises(scan_record.ScanRecordError):
            self.scan.summed()

    def test_an_empty_folder_is_refused(self):
        with self.assertRaises(scan_record.ScanRecordError):
            self.scan.summed()

    def test_a_baselined_report_without_its_plain_report_is_refused(self):
        self.scan.a_scan(a_report([]), a_report([]))
        (self.scan.reports / "agent-team-go-old-baseline.json").write_text(
            json.dumps(a_report([])), encoding="utf-8"
        )

        with self.assertRaises(scan_record.ScanRecordError) as refusal:
            self.scan.summed()

        self.assertIn("agent-team-go-old.json", str(refusal.exception))

    def test_a_mode_that_is_no_boolean_is_refused(self):
        self.scan.a_scan(a_report([], llm="false"), a_report([], llm="false"))

        with self.assertRaises(scan_record.ScanRecordError):
            self.scan.summed()


class Comparison(unittest.TestCase):
    def setUp(self):
        self.scan = a_scan_folder(self)

    def recorded(self, plain, baselined):
        self.scan.a_scan(plain, baselined)
        self.assertEqual(self.scan.run_main("--write"), 0)

    def test_the_recorded_scan_compares_equal_to_itself(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))

        self.assertEqual(self.scan.run_main(), 0)

    def test_a_new_finding_is_named_and_fails_the_comparison(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))
        self.scan.a_scan(
            a_report(
                [
                    a_finding("TM1", "skills/a/SKILL.md"),
                    a_finding("AS1", "skills/b/SKILL.md"),
                ]
            ),
            a_report([a_finding("AS1", "skills/b/SKILL.md")]),
        )

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertIn(f"{A_PLUGIN}: new finding AS1 skills/b/SKILL.md (1)", differences)
        self.assertIn(
            f"{A_PLUGIN}: new open finding AS1 skills/b/SKILL.md (1)", differences
        )
        self.assertEqual(self.scan.run_main(), 1)

    def test_a_finding_that_went_away_is_named(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))
        self.scan.a_scan(a_report([]), a_report([]))

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertEqual(
            differences,
            [
                f"{A_PLUGIN}: gone finding TM1 skills/a/SKILL.md (1)",
                f"{A_PLUGIN}: gone severity HIGH (1)",
            ],
        )

    def test_a_changed_count_score_or_scanner_is_named(self):
        self.recorded(
            a_report([a_finding("TM1", "skills/a/SKILL.md")], score=40), a_report([])
        )
        changed = a_report([a_finding("TM1", "skills/a/SKILL.md")] * 2, score=60)
        unchanged = a_report([])
        for report in (changed, unchanged):
            report["metadata"]["skillspector_version"] = "2.14.0"
        self.scan.a_scan(changed, unchanged)

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertIn("scanner: 2.13.9 recorded, 2.14.0 scanned", differences)
        self.assertIn(
            f"{A_PLUGIN}: finding TM1 skills/a/SKILL.md 1 recorded, 2 scanned",
            differences,
        )
        self.assertIn(f"{A_PLUGIN}: score 40 recorded, 60 scanned", differences)

    def test_a_changed_severity_is_named(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))
        self.scan.a_scan(
            a_report([a_finding("TM1", "skills/a/SKILL.md", "LOW")]), a_report([])
        )

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertEqual(
            differences,
            [
                f"{A_PLUGIN}: gone severity HIGH (1)",
                f"{A_PLUGIN}: new severity LOW (1)",
            ],
        )

    def test_a_changed_file_inspected_in_part_is_named(self):
        self.recorded(a_report([], partial=("init.py",)), a_report([]))
        self.scan.a_scan(a_report([], partial=("doctor.py",)), a_report([]))

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertEqual(
            differences,
            [
                f"{A_PLUGIN}: now inspected in part doctor.py",
                f"{A_PLUGIN}: no longer inspected in part init.py",
            ],
        )

    def test_a_record_with_a_damaged_entry_fails_the_comparison(self):
        self.scan.a_scan(a_report([]), a_report([]))
        for damaged in ({A_PLUGIN: []}, {A_PLUGIN: {"findings": []}}):
            self.scan.record.write_text(
                json.dumps({"model_stage": False, "plugins": damaged}),
                encoding="utf-8",
            )

            self.assertEqual(self.scan.run_main(), 1)

    def test_a_plugin_added_or_dropped_is_named(self):
        self.recorded(a_report([]), a_report([]))
        self.scan.a_scan(a_report([]), a_report([]), plugin="agent-team-generic")
        for path in self.scan.reports.glob(f"{A_PLUGIN}*.json"):
            path.unlink()

        differences = scan_record.differences(
            scan_record.read_record(self.scan.record), self.scan.summed()
        )

        self.assertEqual(
            differences,
            [
                "agent-team-generic: scanned, not recorded",
                f"{A_PLUGIN}: recorded, not scanned",
            ],
        )

    def test_a_missing_record_fails_the_comparison(self):
        self.scan.a_scan(a_report([]), a_report([]))

        self.assertEqual(self.scan.run_main(), 1)


class ScannedFiles(unittest.TestCase):
    def setUp(self):
        self.scan = a_scan_folder(self)

    def recorded(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "as scanned")
        self.scan.a_plugin_file(
            ".claude-plugin/plugin.json", '{"name": "a", "version": "0.1.0"}'
        )
        self.scan.a_plugin_file("VERSION", "0.1.0")
        self.scan.a_scan(a_report([]), a_report([]))
        self.assertEqual(self.scan.run_main("--write"), 0)

    def test_the_scanned_plugins_pass(self):
        self.recorded()

        self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_restamped_file_is_no_change(self):
        self.recorded()
        self.scan.a_plugin_file("VERSION", "0.2.0")
        self.scan.a_plugin_file("VERSION-DATE", "2026-12-07")
        self.scan.a_plugin_file(
            ".claude-plugin/plugin.json", '{"version": "0.2.0", "name": "a"}'
        )

        self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_manifest_key_added_after_the_scan_fails(self):
        self.recorded()
        self.scan.a_plugin_file(
            ".claude-plugin/plugin.json",
            '{"name": "a", "version": "0.1.0", "hooks": {}}',
        )

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_manifest_that_is_no_object_counts_whole(self):
        self.recorded()
        self.scan.a_plugin_file(".claude-plugin/plugin.json", "[]")

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_file_changed_after_the_scan_fails(self):
        self.recorded()
        self.scan.a_plugin_file("skills/a/SKILL.md", "edited")

        self.assertEqual(self.scan.run_scanned(), 1)
        self.assertEqual(
            scan_record.differences(
                scan_record.read_record(self.scan.record), self.scan.summed()
            ),
            [f"{A_PLUGIN}: files changed since the recorded scan"],
        )

    def test_a_file_added_or_renamed_after_the_scan_fails(self):
        self.recorded()
        self.scan.a_plugin_file("hooks/new.py", "")

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_restamped_name_deeper_in_the_plugin_is_a_change(self):
        self.recorded()
        self.scan.a_plugin_file("skills/a/VERSION", "smuggled")

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_renamed_file_fails(self):
        self.recorded()
        skill = self.scan.plugins / A_PLUGIN / "skills/a"
        (skill / "SKILL.md").rename(skill / "OTHER.md")

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_symlink_counts_by_its_target_and_is_not_followed(self):
        outside = self.scan.plugins.parent / "outside.sh"
        outside.write_text("first", encoding="utf-8")
        self.recorded()
        link = self.scan.plugins / A_PLUGIN / "hook.sh"

        link.symlink_to(outside)
        added = scan_record.plugin_digest(self.scan.plugins / A_PLUGIN)
        outside.write_text("second", encoding="utf-8")
        link.unlink()
        link.symlink_to(self.scan.plugins.parent)

        self.assertEqual(self.scan.run_scanned(), 1)
        self.assertNotEqual(
            added, scan_record.plugin_digest(self.scan.plugins / A_PLUGIN)
        )

    def test_a_file_a_machine_leaves_behind_is_no_change(self):
        self.recorded()
        self.scan.a_plugin_file(".DS_Store", "x")
        self.scan.a_plugin_file("hooks/__pycache__/guard.pyc", "x")

        self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_recorded_plugin_that_is_gone_fails(self):
        self.recorded()
        self.scan.a_scan(a_report([]), a_report([]), plugin="agent-team-generic")
        self.assertEqual(self.scan.run_main("--write"), 0)
        (self.scan.plugins / "agent-team-generic").rmdir()

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_plugin_edited_after_its_scan_is_not_recorded(self):
        self.recorded()
        before = self.scan.record.read_text(encoding="utf-8")
        self.scan.a_plugin_file("skills/a/SKILL.md", "edited after the scan")
        later = (self.scan.reports / f"{A_PLUGIN}.json").stat().st_mtime + 60
        os.utime(self.scan.plugins / A_PLUGIN / "skills/a/SKILL.md", (later, later))

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertEqual(self.scan.record.read_text(encoding="utf-8"), before)

    def test_a_plugin_rebuilt_with_an_older_file_time_is_not_recorded(self):
        # A build copies a file with the time of its source, which can be
        # older than the reports of the build before it.
        self.recorded()
        before = self.scan.record.read_text(encoding="utf-8")
        self.assertEqual(self.scan.run_main(), 0)
        self.scan.a_plugin_file("skills/a/SKILL.md", "built again after the scan")
        earlier = (self.scan.reports / f"{A_PLUGIN}.json").stat().st_mtime - 60
        os.utime(self.scan.plugins / A_PLUGIN / "skills/a/SKILL.md", (earlier, earlier))

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertEqual(self.scan.record.read_text(encoding="utf-8"), before)

    def test_a_plugin_rebuilt_between_its_scan_and_the_first_sum_is_not_recorded(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "as scanned")
        self.scan.a_scan(a_report([]), a_report([]))
        self.scan.a_plugin_file("skills/a/SKILL.md", "built again before any sum")

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertFalse(self.scan.record.exists())

    def test_reports_without_digests_kept_before_them_are_not_recorded(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "as scanned")
        self.scan.a_scan(a_report([]), a_report([]))
        (self.scan.reports / scan_record.KEPT_DIGESTS).unlink()

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertFalse(self.scan.record.exists())

    def test_digests_kept_after_the_reports_are_not_recorded(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "as scanned")
        self.scan.a_scan(a_report([]), a_report([]))
        (self.scan.reports / scan_record.KEPT_DIGESTS).unlink()
        self.assertEqual(self.scan.run_main("--begin"), 0)
        kept = self.scan.reports / scan_record.KEPT_DIGESTS
        later = (self.scan.reports / f"{A_PLUGIN}.json").stat().st_mtime + 60
        os.utime(kept, (later, later))

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertFalse(self.scan.record.exists())

    def test_a_comparison_names_a_plugin_changed_since_the_scan_began(self):
        self.recorded()
        self.assertEqual(self.scan.run_main(), 0)
        self.scan.a_plugin_file("skills/a/SKILL.md", "built again after the scan")

        self.assertEqual(self.scan.run_main(), 1)

    def test_begin_without_a_plugin_folder_is_refused(self):
        self.assertEqual(self.scan.run_main("--begin"), 2)

    def test_a_scan_of_the_rebuilt_plugin_is_recorded(self):
        self.recorded()
        self.scan.a_plugin_file("skills/a/SKILL.md", "built again")
        self.scan.a_scan(a_report([]), a_report([]))
        for report in self.scan.reports.glob("*.json"):
            later = report.stat().st_mtime + 60
            os.utime(report, (later, later))

        self.assertEqual(self.scan.run_main("--write"), 0)
        self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_plugin_that_was_never_scanned_fails(self):
        self.recorded()
        self.scan.a_plugin_file("README.md", "", plugin="agent-team-generic")

        self.assertEqual(self.scan.run_scanned(), 1)

    def test_a_missing_record_fails(self):
        self.scan.a_plugin_file("README.md", "")

        self.assertEqual(self.scan.run_scanned(), 1)


class ExportedBranches(unittest.TestCase):
    """A scan of a branch's exported tree is summed, kept and held to the record as a plugin's is."""

    def setUp(self):
        self.scan = a_scan_folder(self)

    def recorded(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "a skill\n")
        self.scan.a_branch_file("harness/VERSION", "1.2.3\n")
        self.scan.a_branch_file("harness/init.py", "as scanned\n")
        self.scan.a_branch_file("README.md", "# agent-team 1.2.3\n")
        self.scan.a_scan(a_report([]), a_report([]))
        self.scan.a_scan(
            a_report([a_finding("AST4", "harness/init.py")]),
            a_report([]),
            plugin=A_BRANCH,
        )
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scan.run_main("--write"), 0)

    def changed(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = self.scan.run_scanned()
        self.assertIn(f"{A_BRANCH}: {scan_record.CHANGED}", out.getvalue())
        return code

    def test_a_branch_is_summed_beside_the_plugins(self):
        self.recorded()

        summary = self.scan.summed()

        self.assertEqual(list(summary["plugins"]), [A_PLUGIN])
        self.assertEqual(
            summary["branches"][A_BRANCH]["findings"], {"AST4 harness/init.py": 1}
        )

    def test_the_recorded_branch_passes(self):
        self.recorded()

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_restamped_branch_is_no_change(self):
        self.recorded()
        self.scan.a_branch_file("harness/VERSION", "1.2.4\n")
        self.scan.a_branch_file("harness/VERSION-DATE", "2027-01-01\n")
        self.scan.a_branch_file("harness/retired-paths.txt", "scripts/old.py\n")
        self.scan.a_branch_file("README.md", "# agent-team 1.2.4\n")

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scan.run_scanned(), 0)

    def test_a_readme_changed_beyond_its_version_fails(self):
        self.recorded()
        self.scan.a_branch_file("README.md", "# agent-team 1.2.3, and more\n")

        self.assertEqual(self.changed(), 1)

    def test_a_stamp_name_outside_the_stamp_folders_counts(self):
        self.recorded()
        self.scan.a_branch_file("harness/core/VERSION", "anything\n")

        self.assertEqual(self.changed(), 1)

    def test_a_stamp_name_below_a_plugin_s_own_folder_counts(self):
        self.assertTrue(scan_record._is_release_written("plugins/a/VERSION"))
        self.assertFalse(scan_record._is_release_written("plugins/a/skills/VERSION"))

    def test_a_file_changed_after_the_scan_fails(self):
        self.recorded()
        self.scan.a_branch_file("harness/init.py", "changed\n")

        self.assertEqual(self.changed(), 1)

    def test_a_tracked_bytecode_or_system_file_counts(self):
        self.recorded()
        self.scan.a_branch_file("harness/core/__pycache__/x.pyc", "bytecode\n")

        self.assertEqual(self.changed(), 1)

    def test_a_branch_named_as_a_plugin_is_refused(self):
        self.recorded()
        self.scan.a_branch_file("README.md", "a branch\n", branch=A_PLUGIN)

        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertEqual(self.scan.run_main("--begin"), 2)
        self.assertIn("the name of a plugin and of an exported branch", said.getvalue())

    def test_an_exported_branch_that_was_never_scanned_fails(self):
        self.recorded()
        self.scan.a_branch_file("README.md", "plugins\n", branch="marketplace")

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.scan.run_scanned(), 1)
        self.assertIn("marketplace: not scanned", out.getvalue())

    def test_a_recorded_branch_that_was_not_exported_fails(self):
        self.recorded()
        shutil.rmtree(self.scan.branches / A_BRANCH)

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.scan.run_scanned(), 1)
        self.assertIn(f"{A_BRANCH}: recorded, no such", out.getvalue())

    def test_a_branch_changed_after_the_scan_began_is_not_recorded(self):
        self.recorded()
        self.scan.a_branch_file("harness/init.py", "changed\n")

        with (
            contextlib.redirect_stderr(io.StringIO()),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(self.scan.run_main("--write"), 2)

    def test_a_record_from_before_the_branches_were_scanned_is_read(self):
        self.scan.a_plugin_file("skills/a/SKILL.md", "a skill\n")
        self.scan.a_scan(a_report([]), a_report([]))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scan.run_main("--write"), 0)
        record = json.loads(self.scan.record.read_text(encoding="utf-8"))
        del record["branches"]
        self.scan.record.write_text(json.dumps(record), encoding="utf-8")

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.scan.run_main(), 0)


class ModelStage(unittest.TestCase):
    def setUp(self):
        self.scan = a_scan_folder(self)

    def test_a_scan_with_the_model_stage_is_never_recorded(self):
        self.scan.a_scan(a_report([], llm=True), a_report([], llm=True))

        self.assertEqual(self.scan.run_main("--write"), 2)
        self.assertFalse(self.scan.record.exists())

    def test_reports_of_two_modes_are_refused(self):
        self.scan.a_scan(a_report([], llm=True), a_report([]))

        with self.assertRaises(scan_record.ScanRecordError):
            self.scan.summed()


class ShownText(unittest.TestCase):
    def setUp(self):
        self.scan = a_scan_folder(self)

    def test_a_control_character_in_a_file_name_is_not_printed(self):
        self.scan.a_scan(
            a_report([a_finding("TM1", "skills/a\x1b[31m/SKILL.md")]), a_report([])
        )

        summary = self.scan.summed()

        self.assertEqual(
            list(summary["plugins"][A_PLUGIN]["findings"]),
            ["TM1 skills/a?[31m/SKILL.md"],
        )

    def test_a_control_character_in_a_rating_is_not_printed(self):
        finding = a_finding("TM1", "skills/a/SKILL.md", "\x1b[31mHIGH")
        self.scan.a_scan(
            a_report([finding], advice="\x1b]0;x\x07"),
            a_report([], advice="\x1b]0;x\x07"),
        )

        plugin = self.scan.summed()["plugins"][A_PLUGIN]

        self.assertEqual(plugin["severities"], {"?[31mHIGH": 1})
        self.assertEqual(plugin["advice"], "?]0;x?")


if __name__ == "__main__":
    unittest.main()
