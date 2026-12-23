"""Unit suite for what a run may publish: names and paths scrubbed, leaks found, and times in UTC."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    LOGIN_NAME,
    SCRUB_PREFIXES,
    commit_baseline,
    leak_scan,
    listing_digest,
    parse_json_object,
    quoted_sut_stamps,
    recorded_sut_stamps,
    rescue_utc,
    scrub,
    sut_commit_stamps,
    utc_stamp,
)

from tests.support import EVAL_PLUGIN, OPERATOR_PLUGIN, SOME_PLUGIN_VERSION


class JsonObjectParse(unittest.TestCase):
    def test_a_fenced_object_parses(self) -> None:
        parsed = parse_json_object('```json\n{"design_fit": 4}\n```')
        self.assertEqual(parsed, {"design_fit": 4})

    def test_an_object_inside_noise_parses(self) -> None:
        parsed = parse_json_object('Verdict follows: {"a": 1} — done.')
        self.assertEqual(parsed, {"a": 1})

    def test_text_without_an_object_returns_none(self) -> None:
        self.assertIsNone(parse_json_object("no json here"))


class Scrub(unittest.TestCase):
    """Host identity never reaches a committed run folder as text."""

    def test_every_host_prefix_rewrites_to_its_label(self) -> None:
        scratch, repo, home = (prefix for prefix, _label in SCRUB_PREFIXES)
        out = scrub(
            f"src {scratch}/marketplace-src repo {repo}/evals home {home}/.claude"
        )
        self.assertIn("<scratch>/marketplace-src", out)
        self.assertIn("<repo>/evals", out)
        self.assertIn("~/.claude", out)
        for prefix, _label in SCRUB_PREFIXES:
            self.assertNotIn(prefix, out)

    def test_the_login_name_is_scrubbed_on_word_boundaries(self) -> None:
        if run_eval.LOGIN_RE is None:
            self.skipTest("no usable login name in this environment")
        self.assertEqual(
            scrub(f"started by {LOGIN_NAME} in dir"), "started by <user> in dir"
        )
        embedded = f"x{LOGIN_NAME}x"
        self.assertEqual(scrub(embedded), embedded)

    def test_neutral_text_passes_unchanged(self) -> None:
        self.assertEqual(scrub("BUILD SUCCESSFUL (61s)"), "BUILD SUCCESSFUL (61s)")


class LoginRegex(unittest.TestCase):
    def test_a_distinctive_login_matches_case_insensitively(self) -> None:
        pattern = run_eval.login_regex("bw")
        assert pattern is not None
        self.assertTrue(pattern.search("started by BW in"))
        self.assertIsNone(pattern.search("xbwx"))

    def test_common_word_and_short_logins_yield_no_pattern(self) -> None:
        self.assertIsNone(run_eval.login_regex("build"))
        self.assertIsNone(run_eval.login_regex("Test"))
        self.assertIsNone(run_eval.login_regex("x"))
        self.assertIsNone(run_eval.login_regex(""))


class ListingDigest(unittest.TestCase):
    """The run log's plugin listing carries no operator-machine facts."""

    LISTING = json.dumps(
        [
            {
                "id": EVAL_PLUGIN,
                "version": SOME_PLUGIN_VERSION,
                "enabled": True,
                "loadError": None,
                "installPath": "/Users/someone/.claude/plugins/cache/x",
                "installedAt": "2026-08-03T14:40:12.961Z",
                "lastUpdated": "2026-08-03T14:40:12.961Z",
            },
            {
                "id": OPERATOR_PLUGIN,
                "version": SOME_PLUGIN_VERSION,
                "enabled": False,
                "installPath": "/Users/someone/.claude/plugins/cache/y",
            },
        ]
    )

    def test_the_version_under_test_keeps_its_verdict_facts(self) -> None:
        digest = listing_digest(self.LISTING, EVAL_PLUGIN)
        self.assertIn(EVAL_PLUGIN, digest)
        self.assertIn(f'"version": "{SOME_PLUGIN_VERSION}"', digest)
        self.assertIn('"loadError": null', digest)

    def test_machine_facts_and_operator_ids_never_appear(self) -> None:
        digest = listing_digest(self.LISTING, EVAL_PLUGIN)
        self.assertNotIn("installPath", digest)
        self.assertNotIn("installedAt", digest)
        self.assertNotIn("lastUpdated", digest)
        self.assertNotIn(f'{OPERATOR_PLUGIN}"', digest)
        self.assertIn("1 other installed plugin(s)", digest)

    def test_unparseable_output_reads_as_such(self) -> None:
        self.assertEqual(
            listing_digest("Installed plugins:", EVAL_PLUGIN),
            "(no parseable plugin entries)",
        )


class LeakScan(unittest.TestCase):
    """The gate behind the scrub: a surviving host token fails the folder."""

    def setUp(self) -> None:
        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir, ignore_errors=True)

    def test_a_clean_folder_scans_empty(self) -> None:
        (self.out_dir / "run.log").write_text(
            "=== setup.sh <scratch>/work ===\nstarted by <user> in <scratch>/work\n"
        )
        self.assertEqual(leak_scan(self.out_dir), [])

    def test_hits_report_the_label_never_the_leaking_value(self) -> None:
        repo = SCRUB_PREFIXES[1][0]
        (self.out_dir / "result.json").write_text(f'{{"error": "{repo}/evals"}}')
        hits = leak_scan(self.out_dir)
        self.assertIn("result.json: <repo>", hits)
        self.assertNotIn(repo, json.dumps(hits))

    def test_the_login_name_is_a_hit_on_its_own(self) -> None:
        if run_eval.LOGIN_RE is None:
            self.skipTest("no usable login name in this environment")
        (self.out_dir / "run.log").write_text(f"started by {LOGIN_NAME} in <scratch>\n")
        self.assertEqual(leak_scan(self.out_dir), ["run.log: login name"])

    def test_a_case_variant_host_prefix_is_still_a_hit(self) -> None:
        repo = SCRUB_PREFIXES[1][0]
        (self.out_dir / "run.log").write_text(f"path {repo.upper()}/evals\n")
        self.assertIn("run.log: <repo>", leak_scan(self.out_dir))

    def test_plugin_machine_fact_keys_are_hits(self) -> None:
        (self.out_dir / "run.log").write_text('{"installPath": "x"}\n')
        self.assertEqual(
            leak_scan(self.out_dir),
            ['run.log: plugin machine fact "installPath"'],
        )

    def test_a_non_utc_timestamp_is_a_hit_and_utc_is_not(self) -> None:
        (self.out_dir / "ok.log").write_text(
            "2026-08-03T14:40:11+00:00 and 2026-08-03T14:40:43.968Z\n"
        )
        self.assertEqual(leak_scan(self.out_dir), [])
        (self.out_dir / "run.log").write_text("2026-08-03T16:40:30.845+02:00\n")
        self.assertEqual(leak_scan(self.out_dir), ["run.log: non-UTC timestamp"])

    def test_a_time_of_day_range_is_not_a_hit(self) -> None:
        # Reviewer prose citing an mtime range: the second time reads as a
        # zone offset without the right boundary.
        (self.out_dir / "handoff.jsonl").write_text(
            '{"note": "all mtimes fall in the 00:47:43-00:51:08 range"}\n'
        )
        self.assertEqual(leak_scan(self.out_dir), [])

    def test_a_stamp_from_the_suts_own_history_is_not_a_hit(self) -> None:
        # Git renders the offset stored in the commit object, so an agent
        # quoting a commit date emits public repo data, not the host clock.
        (self.out_dir / "handoff.jsonl").write_text(
            '{"note": "last doc commit 2026-08-03T16:36:18+02:00"}\n'
        )
        self.assertEqual(leak_scan(self.out_dir, frozenset({"16:36:18+02:00"})), [])

    def test_an_exempt_stamp_does_not_excuse_a_different_one(self) -> None:
        (self.out_dir / "handoff.jsonl").write_text(
            "commit 2026-08-03T16:36:18+02:00 and host 2026-08-03T19:04:02+02:00\n"
        )
        self.assertEqual(
            leak_scan(self.out_dir, frozenset({"16:36:18+02:00"})),
            ["handoff.jsonl: non-UTC timestamp"],
        )


class BaselineCommit(unittest.TestCase):
    """The runner's own commit carries no host zone: an agent quoting its
    date must emit a UTC stamp, or the leak gate would read the host clock."""

    def test_the_baseline_commit_is_stamped_utc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            subprocess.run(["git", "init", "-q", str(workdir)], check=True)
            (workdir / "f").write_text("x")
            with mock.patch.dict(os.environ, {"TZ": "Europe/Vienna"}):
                sha = commit_baseline(workdir)
            log = subprocess.run(
                ["git", "-C", str(workdir), "log", "-1", "--format=%aI %cI", sha],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.split()
            self.assertEqual(len(log), 2)
            for stamp in log:
                self.assertTrue(stamp.endswith(("Z", "+00:00")), stamp)


HOST_ZONED_STAMP = "2026-08-27T19:24:23+02:00"
SAME_INSTANT_UTC = "2026-08-27T17:24:23Z"


class UtcRescue(unittest.TestCase):
    """A leak-gated folder whose only host identity is the runner's own
    host-zoned baseline stamp comes back with the stamps in UTC."""

    def folder(self, ledger: str, **result: Any) -> Path:
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        folder = tmp / "2026-08-27-visit-edit-r2-T192417"
        folder.mkdir()
        (folder / "handoff.jsonl").write_text(ledger)
        (folder / "manifest.json").write_text("{}")
        payload: dict[str, Any] = {
            "status": "leak",
            "status_before_leak": "complete",
            "leaks": ["handoff.jsonl: non-UTC timestamp"],
            "run": "2026-08-27-visit-edit-r2",
        }
        payload.update(result)
        (folder / "result.json").write_text(json.dumps(payload))
        return folder

    def test_a_stamp_keeps_its_instant_in_utc(self) -> None:
        self.assertEqual(utc_stamp(HOST_ZONED_STAMP), SAME_INSTANT_UTC)

    def test_the_rescue_normalizes_and_clears_the_leak(self) -> None:
        folder = self.folder(
            f'{{"note": "after the last commit ({HOST_ZONED_STAMP})"}}\n'
        )
        repairs = rescue_utc(folder)
        self.assertEqual(
            repairs, ["handoff.jsonl: 1 non-UTC stamp(s) normalized to UTC"]
        )
        self.assertIn(SAME_INSTANT_UTC, (folder / "handoff.jsonl").read_text())
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual(result["status"], "complete")
        self.assertNotIn("leaks", result)
        self.assertEqual(result["repairs"], repairs)
        self.assertEqual(leak_scan(folder), [])

    def test_the_rescue_restores_the_status_from_before_the_gate(self) -> None:
        folder = self.folder(
            f'{{"note": "{HOST_ZONED_STAMP}"}}\n', status_before_leak="timeout"
        )
        rescue_utc(folder)
        result = json.loads((folder / "result.json").read_text())
        self.assertEqual(result["status"], "timeout")
        self.assertNotIn("status_before_leak", result)

    def test_a_run_that_never_engaged_the_pipeline_refuses(self) -> None:
        for status in run_eval.QUARANTINED_STATUSES:
            with self.subTest(status=status):
                folder = self.folder(
                    f'{{"note": "{HOST_ZONED_STAMP}"}}\n', status_before_leak=status
                )
                with self.assertRaisesRegex(ValueError, status):
                    rescue_utc(folder)
                self.assertIn(HOST_ZONED_STAMP, (folder / "handoff.jsonl").read_text())

    def test_a_folder_without_the_status_from_before_the_gate_refuses(self) -> None:
        folder = self.folder(f'{{"note": "{HOST_ZONED_STAMP}"}}\n')
        result_path = folder / "result.json"
        result = json.loads(result_path.read_text())
        del result["status_before_leak"]
        result_path.write_text(json.dumps(result))
        with self.assertRaisesRegex(
            ValueError, "status_before_leak.*run.log.*run the rescue again"
        ):
            rescue_utc(folder)
        self.assertEqual(json.loads(result_path.read_text())["status"], "leak")

    def test_the_leak_gate_keeps_the_status_it_replaces(self) -> None:
        result: dict[str, Any] = {"status": "no-pipeline"}
        run_eval.gate_leak(result, ["run.log: login name"])
        self.assertEqual(
            result,
            {
                "status": "leak",
                "status_before_leak": "no-pipeline",
                "leaks": ["run.log: login name"],
            },
        )

    def test_another_leak_refuses(self) -> None:
        folder = self.folder("{}\n", leaks=["run.log: login name"])
        with self.assertRaises(ValueError):
            rescue_utc(folder)

    def test_a_dateless_stamp_refuses(self) -> None:
        folder = self.folder('{"note": "at 19:24:23+02:00"}\n')
        with self.assertRaises(ValueError):
            rescue_utc(folder)


COMMIT_TIME = "16:36:18"
HOST_OFFSET = "+02:00"


class SutCommitStamps(unittest.TestCase):
    """The SUT's own commit offsets, which git renders as stored and the
    timestamp gate must not read as host identity."""

    def a_repo_committed_at(self, offset: str) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        git = ["git", "-C", str(workdir)]
        subprocess.run([*git, "init", "--quiet"], check=True)
        (workdir / "doc.md").write_text("brief\n")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run(
            [
                *git,
                "-c",
                "user.name=t",
                "-c",
                "user.email=t@localhost",
                "commit",
                "--quiet",
                "-m",
                "baseline",
                f"--date=2026-08-03T{COMMIT_TIME}{offset}",
            ],
            check=True,
            env={
                **os.environ,
                "GIT_COMMITTER_DATE": f"2026-08-03T{COMMIT_TIME}{offset}",
            },
        )
        return workdir

    def test_a_stored_offset_is_collected(self) -> None:
        stamps = sut_commit_stamps(self.a_repo_committed_at(HOST_OFFSET))
        self.assertEqual(stamps, frozenset({COMMIT_TIME + HOST_OFFSET}))

    def test_tz_utc_does_not_normalize_a_stored_offset(self) -> None:
        workdir = self.a_repo_committed_at(HOST_OFFSET)
        with mock.patch.dict(os.environ, {"TZ": "UTC"}):
            stamps = sut_commit_stamps(workdir)
        self.assertEqual(stamps, frozenset({COMMIT_TIME + HOST_OFFSET}))

    def test_a_utc_history_collects_nothing(self) -> None:
        self.assertEqual(
            sut_commit_stamps(self.a_repo_committed_at("+00:00")), frozenset()
        )

    def test_a_missing_repo_yields_no_exemptions(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.assertEqual(sut_commit_stamps(Path(holder.name)), frozenset())


class RecordedSutStamps(unittest.TestCase):
    """The bridge to the offline re-scan: `--leak-scan` runs from the
    committed tree with no SUT clone, so the folder records its own
    exemptions."""

    def setUp(self) -> None:
        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir, ignore_errors=True)

    def test_only_stamps_the_folder_quotes_are_recorded(self) -> None:
        (self.out_dir / "handoff.jsonl").write_text(
            "last doc commit 2026-08-03T16:36:18+02:00\n"
        )
        quoted = quoted_sut_stamps(
            self.out_dir, frozenset({"16:36:18+02:00", "09:54:30-03:00"})
        )
        self.assertEqual(quoted, ["16:36:18+02:00"])

    def test_a_host_stamp_is_never_recorded_as_exempt(self) -> None:
        (self.out_dir / "run.log").write_text("2026-08-03T19:04:02+02:00\n")
        self.assertEqual(quoted_sut_stamps(self.out_dir, frozenset()), [])

    def test_the_recorded_list_round_trips_through_result_json(self) -> None:
        (self.out_dir / "result.json").write_text(
            json.dumps({"sut_quoted_stamps": ["16:36:18+02:00"]})
        )
        self.assertEqual(
            recorded_sut_stamps(self.out_dir), frozenset({"16:36:18+02:00"})
        )

    def test_a_folder_with_no_record_gates_at_full_strength(self) -> None:
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())
        (self.out_dir / "result.json").write_text('{"status": "complete"}')
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())

    def test_a_malformed_record_gates_at_full_strength(self) -> None:
        (self.out_dir / "result.json").write_text('{"sut_quoted_stamps": "not a list"}')
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())
        (self.out_dir / "result.json").write_text("{ broken")
        self.assertEqual(recorded_sut_stamps(self.out_dir), frozenset())


if __name__ == "__main__":
    unittest.main()
