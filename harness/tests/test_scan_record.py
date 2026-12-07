#!/usr/bin/env python3
"""The scan record: what a set of scanner reports sums to, and how it differs from the recorded one."""

import json
import tempfile
import unittest
from pathlib import Path

from _loader import load

scan_record = load("scan_record", "scan-record.py")

A_PLUGIN = "agent-team-go"
A_VERSION = "2.13.9"


def a_finding(rule, file, severity="HIGH"):
    return {"id": rule, "severity": severity, "location": {"file": file}}


def a_report(findings, *, score=100, advice="DO_NOT_INSTALL", llm=False):
    return {
        "risk_assessment": {"score": score, "recommendation": advice},
        "issues": findings,
        "metadata": {"skillspector_version": A_VERSION, "llm_requested": llm},
        "analysis_completeness": {"partially_inspected_files": 0},
    }


class ScanRecordCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.reports = Path(holder.name) / "reports"
        self.reports.mkdir()
        self.record = Path(holder.name) / "scan-record.json"

    def a_scan(self, plain, baselined, plugin=A_PLUGIN):
        for suffix, report in (("", plain), ("-baseline", baselined)):
            path = self.reports / f"{plugin}{suffix}.json"
            path.write_text(json.dumps(report), encoding="utf-8")

    def run_main(self, *flags):
        return scan_record.main(
            ["scan-record.py", str(self.reports), *flags], record=self.record
        )


class Summary(ScanRecordCase):
    def test_a_plugin_is_summed_from_its_two_reports(self):
        plain = a_report(
            [
                a_finding("TM1", "skills/a/SKILL.md"),
                a_finding("TM1", "skills/a/SKILL.md"),
                a_finding("BH1", "hooks/hooks.json", "MEDIUM"),
            ]
        )
        plain["analysis_completeness"]["partially_inspected_files"] = 9
        self.a_scan(
            plain,
            a_report(
                [a_finding("BH1", "hooks/hooks.json", "MEDIUM")],
                score=9,
                advice="CAUTION",
            ),
        )

        summary = scan_record.summarize(self.reports)

        self.assertEqual(summary["scanner"], A_VERSION)
        plugin = summary["plugins"][A_PLUGIN]
        self.assertEqual(
            plugin["findings"], {"BH1 hooks/hooks.json": 1, "TM1 skills/a/SKILL.md": 2}
        )
        self.assertEqual(plugin["severities"], {"HIGH": 2, "MEDIUM": 1})
        self.assertEqual((plugin["score"], plugin["advice"]), (100, "DO_NOT_INSTALL"))
        self.assertEqual(plugin["open"], {"BH1 hooks/hooks.json": 1})
        self.assertEqual((plugin["open_score"], plugin["open_advice"]), (9, "CAUTION"))
        self.assertEqual(plugin["partial_files"], 9)

    def test_a_plugin_without_its_baselined_report_is_refused(self):
        self.a_scan(a_report([]), a_report([]))
        (self.reports / f"{A_PLUGIN}-baseline.json").unlink()

        with self.assertRaises(scan_record.ScanRecordError) as refusal:
            scan_record.summarize(self.reports)

        self.assertIn(f"{A_PLUGIN}-baseline.json", str(refusal.exception))

    def test_a_report_that_is_no_scanner_report_is_refused(self):
        self.a_scan(a_report([]), a_report([]))
        (self.reports / f"{A_PLUGIN}.json").write_text(
            '{"issues": 3}', encoding="utf-8"
        )

        with self.assertRaises(scan_record.ScanRecordError):
            scan_record.summarize(self.reports)

    def test_an_empty_folder_is_refused(self):
        with self.assertRaises(scan_record.ScanRecordError):
            scan_record.summarize(self.reports)


class Comparison(ScanRecordCase):
    def recorded(self, plain, baselined):
        self.a_scan(plain, baselined)
        self.assertEqual(self.run_main("--write"), 0)

    def test_the_recorded_scan_compares_equal_to_itself(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))

        self.assertEqual(self.run_main(), 0)

    def test_a_new_finding_is_named_and_fails_the_comparison(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))
        self.a_scan(
            a_report(
                [
                    a_finding("TM1", "skills/a/SKILL.md"),
                    a_finding("AS1", "skills/b/SKILL.md"),
                ]
            ),
            a_report([a_finding("AS1", "skills/b/SKILL.md")]),
        )

        differences = scan_record.differences(
            scan_record.read_record(self.record), scan_record.summarize(self.reports)
        )

        self.assertIn(f"{A_PLUGIN}: new finding AS1 skills/b/SKILL.md (1)", differences)
        self.assertIn(
            f"{A_PLUGIN}: new open finding AS1 skills/b/SKILL.md (1)", differences
        )
        self.assertEqual(self.run_main(), 1)

    def test_a_finding_that_went_away_is_named(self):
        self.recorded(a_report([a_finding("TM1", "skills/a/SKILL.md")]), a_report([]))
        self.a_scan(a_report([]), a_report([]))

        differences = scan_record.differences(
            scan_record.read_record(self.record), scan_record.summarize(self.reports)
        )

        self.assertEqual(
            differences, [f"{A_PLUGIN}: gone finding TM1 skills/a/SKILL.md (1)"]
        )

    def test_a_changed_count_score_or_scanner_is_named(self):
        self.recorded(
            a_report([a_finding("TM1", "skills/a/SKILL.md")], score=40), a_report([])
        )
        changed = a_report([a_finding("TM1", "skills/a/SKILL.md")] * 2, score=60)
        unchanged = a_report([])
        for report in (changed, unchanged):
            report["metadata"]["skillspector_version"] = "2.14.0"
        self.a_scan(changed, unchanged)

        differences = scan_record.differences(
            scan_record.read_record(self.record), scan_record.summarize(self.reports)
        )

        self.assertIn("scanner: 2.13.9 recorded, 2.14.0 scanned", differences)
        self.assertIn(
            f"{A_PLUGIN}: finding TM1 skills/a/SKILL.md 1 recorded, 2 scanned",
            differences,
        )
        self.assertIn(f"{A_PLUGIN}: score 40 recorded, 60 scanned", differences)

    def test_a_plugin_added_or_dropped_is_named(self):
        self.recorded(a_report([]), a_report([]))
        self.a_scan(a_report([]), a_report([]), plugin="agent-team-generic")
        for path in self.reports.glob(f"{A_PLUGIN}*.json"):
            path.unlink()

        differences = scan_record.differences(
            scan_record.read_record(self.record), scan_record.summarize(self.reports)
        )

        self.assertEqual(
            differences,
            [
                "agent-team-generic: scanned, not recorded",
                f"{A_PLUGIN}: recorded, not scanned",
            ],
        )

    def test_a_missing_record_fails_the_comparison(self):
        self.a_scan(a_report([]), a_report([]))

        self.assertEqual(self.run_main(), 1)


class ModelStage(ScanRecordCase):
    def test_a_scan_with_the_model_stage_is_never_recorded(self):
        self.a_scan(a_report([], llm=True), a_report([], llm=True))

        self.assertEqual(self.run_main("--write"), 2)
        self.assertFalse(self.record.exists())

    def test_reports_of_two_modes_are_refused(self):
        self.a_scan(a_report([], llm=True), a_report([]))

        with self.assertRaises(scan_record.ScanRecordError):
            scan_record.summarize(self.reports)


class ShownText(ScanRecordCase):
    def test_a_control_character_in_a_file_name_is_not_printed(self):
        self.a_scan(
            a_report([a_finding("TM1", "skills/a\x1b[31m/SKILL.md")]), a_report([])
        )

        summary = scan_record.summarize(self.reports)

        self.assertEqual(
            list(summary["plugins"][A_PLUGIN]["findings"]),
            ["TM1 skills/a?[31m/SKILL.md"],
        )


if __name__ == "__main__":
    unittest.main()
