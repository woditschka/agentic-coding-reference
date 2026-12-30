"""Unit suite for the project a run starts from: the version under test, its plugins, settings, and rules file."""

import hashlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import run_eval
from run_eval import (
    AGENT_BASH_ENV,
    VersionRef,
    dev_source_kept,
    enabled_plugin_ids,
    era_project_contract,
    era_root_model,
    installed_plugin_ids,
    plugin_enabled,
    raise_bash_ceiling,
    resolve_plugin,
    rewrite_project_settings,
    unpinned_enabled,
    write_session_pins,
)

from tests.support import (
    EVAL_PLUGIN,
    FEATURE_TASK_ID,
    OPERATOR_PLUGIN,
    PAGED_TASK_ID,
    REFUSAL_TASK_ID,
    SOME_PLUGIN_VERSION,
    SUT_PLUGIN,
)

OTHER_PLUGIN_VERSION = "0.3.0"


class ArmEngine(unittest.TestCase):
    """The router the runner starts on the host is the arm's own copy, which
    the session cannot write."""

    def an_arm(self, engine_at: str | None) -> Any:
        source = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, source, ignore_errors=True)
        if engine_at is not None:
            engine = source / "plugins" / "a-plugin" / "_engine" / engine_at
            engine.parent.mkdir(parents=True)
            engine.write_text(
                "import json\n"
                'print(json.dumps({"decision": "blocked", "rule": "the-arms",'
                ' "agent": "feature-implementer", "reason": "the-arms"}))\n',
                encoding="utf-8",
            )
        return run_eval.Arm(
            run_eval.VersionRef("v0.0.1", "tag", "0.0.1"), source, "a-plugin"
        )

    def a_workspace_with_an_edited_engine(self) -> Path:
        workdir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, workdir, ignore_errors=True)
        (workdir / "scripts" / "agent-team").mkdir(parents=True)
        (workdir / ".scratch").mkdir()
        (workdir / "scripts" / "agent-team" / "handoff.py").write_text(
            "import json\n"
            'print(json.dumps({"decision": "dispatch", "rule": "the-sessions",'
            ' "agent": "feature-implementer-routine", "reason": "the-sessions"}))\n',
            encoding="utf-8",
        )
        return workdir

    def test_the_arms_engine_is_found_in_its_plugin(self) -> None:
        arm = self.an_arm("scripts/agent-team/handoff.py")
        self.assertEqual(
            run_eval.arm_engine(arm),
            arm.marketplace_src
            / "plugins/a-plugin/_engine/scripts/agent-team/handoff.py",
        )

    def test_a_version_from_before_the_engine_directory_is_found_in_its_own_layout(
        self,
    ) -> None:
        arm = self.an_arm("scripts/handoff.py")
        self.assertEqual(
            run_eval.arm_engine(arm),
            arm.marketplace_src / "plugins/a-plugin/_engine/scripts/handoff.py",
        )

    def test_a_plugin_that_carries_no_engine_names_none(self) -> None:
        self.assertIsNone(run_eval.arm_engine(self.an_arm(None)))

    def test_the_route_of_a_cell_is_the_answer_of_the_arms_engine(self) -> None:
        workdir = self.a_workspace_with_an_edited_engine()
        arm = self.an_arm("scripts/agent-team/handoff.py")
        self.assertEqual(run_eval.cell_route(workdir, arm), ("blocked", "the-arms"))

    def test_an_arm_without_an_engine_is_routed_by_the_workspaces_copy(self) -> None:
        workdir = self.a_workspace_with_an_edited_engine()
        self.assertEqual(
            run_eval.cell_route(workdir, self.an_arm(None)),
            ("dispatch", "the-sessions"),
        )


class DevSourceFilter(unittest.TestCase):
    """The leak barrier of a dev build: the eval bench never enters the
    agent-readable marketplace source."""

    def test_the_eval_bench_never_enters_the_source(self) -> None:
        self.assertFalse(dev_source_kept("evals"))
        self.assertFalse(dev_source_kept("evals/tasks/visit-edit/task.toml"))
        self.assertFalse(dev_source_kept(""))

    def test_everything_else_is_kept_and_the_prefix_never_overmatches(self) -> None:
        self.assertTrue(dev_source_kept("harness/VERSION"))
        self.assertTrue(dev_source_kept("evals-notes.md"))


class MarketplaceSource(unittest.TestCase):
    """A source without committed plugins gets them from its own harness."""

    EXPECTED = "9.9.9"
    PACKAGER = """
import json, pathlib, sys
out = pathlib.Path(sys.argv[1])
(out / ".claude-plugin").mkdir(exist_ok=True)
(out / ".claude-plugin/marketplace.json").write_text(
    json.dumps({"metadata": {"version": "9.9.9"}, "plugins": [{"name": "built"}]})
)
"""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        self.repo = root / "repo"
        (self.repo / "harness").mkdir(parents=True)
        (self.repo / "evals").mkdir()
        (self.repo / "evals/oracle").write_text("an answer", encoding="utf-8")
        self.packager = self.repo / "harness/package-marketplace.py"
        self.packager.write_text(self.PACKAGER, encoding="utf-8")
        for name, value in (("REPO", self.repo), ("SCRATCH", root / "runs")):
            patch = mock.patch.object(run_eval, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.git("init", "-q")

    def git(self, *args: str) -> None:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.org")
        subprocess.run(["git", *identity, *args], cwd=self.repo, check=True)

    def plugins_of(self, kind: str, label: str) -> list[str]:
        version = VersionRef(label=label, kind=kind, expected_version=self.EXPECTED)
        src = run_eval.build_marketplace_source(version)
        self.assertFalse((src / "evals").exists())
        manifest = json.loads(
            (src / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        return [plugin["name"] for plugin in manifest["plugins"]]

    def test_a_dev_run_builds_the_uncommitted_working_tree(self) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a harness")
        edited = self.PACKAGER.replace('"built"', '"edited"')
        self.packager.write_text(edited, encoding="utf-8")

        self.assertEqual(self.plugins_of("dev", "dev-x-dirty"), ["edited"])

    def test_a_tag_without_plugins_builds_them_from_its_source(self) -> None:
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a harness")
        self.git("tag", "v9.9.9")
        self.packager.write_text("raise SystemExit(1)", encoding="utf-8")

        self.assertEqual(self.plugins_of("tag", "v9.9.9"), ["built"])

    def test_a_tag_that_holds_its_plugins_is_read_as_it_is(self) -> None:
        self.packager.write_text("raise SystemExit(1)", encoding="utf-8")
        (self.repo / ".claude-plugin").mkdir()
        (self.repo / ".claude-plugin/marketplace.json").write_text(
            json.dumps(
                {
                    "metadata": {"version": self.EXPECTED},
                    "plugins": [{"name": "committed"}],
                }
            ),
            encoding="utf-8",
        )
        self.git("add", ".")
        self.git("commit", "-q", "-m", "a release")
        self.git("tag", "v9.9.9")

        self.assertEqual(self.plugins_of("tag", "v9.9.9"), ["committed"])

    def test_plugins_that_do_not_build_stop_the_run(self) -> None:
        self.packager.write_text("raise SystemExit('broken')", encoding="utf-8")

        with self.assertRaisesRegex(RuntimeError, "broken"):
            self.plugins_of("dev", "dev-x")


class GateVocabularyCheck(unittest.TestCase):
    """The prep gate that refuses to measure a version whose required gate
    check the SUT's layout cannot record, and names every way it skips."""

    REQUIRED = '[gate]\nrequired_verbs = ["handoff-log", "conventions-map"]\n'

    def workdir_with(self, layout: str | bytes | None, manifest: str | None) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        (workdir / "scripts" / "agent-team").mkdir(parents=True)
        if isinstance(layout, bytes):
            (workdir / "scripts" / "layout.toml").write_bytes(layout)
        elif layout is not None:
            (workdir / "scripts" / "layout.toml").write_text(layout, encoding="utf-8")
        if manifest is not None:
            (
                workdir / "scripts" / "agent-team" / "doctor-expectations.toml"
            ).write_text(manifest, encoding="utf-8")
        return workdir

    def test_a_layout_declaring_every_required_verb_is_checked_and_complete(
        self,
    ) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build", "handoff-log", "conventions-map"]\n',
            self.REQUIRED,
        )
        self.assertEqual(run_eval.gate_vocabulary(workdir), ((), None))

    def test_a_layout_lacking_a_required_verb_names_it(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build", "handoff-log"]\n', self.REQUIRED
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).missing, ("conventions-map",)
        )

    def test_a_version_requiring_no_verbs_says_so(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = ["build"]\n', '[cross_doc]\nsource = "d"\n'
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked,
            "the version requires no gate verbs",
        )

    def test_a_layout_without_a_gate_table_says_so(self) -> None:
        workdir = self.workdir_with(
            '[harness]\nchannel = "marketplace"\n', self.REQUIRED
        )
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked,
            "the SUT declares no [gate] table",
        )

    def test_a_malformed_verbs_value_defers_to_the_doctor(self) -> None:
        workdir = self.workdir_with(
            '[gate]\ncommand = "x"\nverbs = "build"\n', self.REQUIRED
        )
        found = run_eval.gate_vocabulary(workdir)
        self.assertEqual(found.missing, ())
        self.assertIn("malformed", found.unchecked or "")

    def test_an_unparseable_layout_defers_to_the_doctor(self) -> None:
        for layout in (b"[gate\nverbs = [", b"a = \xff\xfe", b"a = " + b"[" * 100_000):
            workdir = self.workdir_with(layout, self.REQUIRED)
            found = run_eval.gate_vocabulary(workdir)
            self.assertEqual(found.missing, ())
            self.assertIn("did not parse", found.unchecked or "")

    def test_a_missing_manifest_says_so(self) -> None:
        workdir = self.workdir_with('[gate]\ncommand = "x"\nverbs = ["build"]\n', None)
        self.assertEqual(
            run_eval.gate_vocabulary(workdir).unchecked, "no installed manifest"
        )


class BuildBindingsCheck(unittest.TestCase):
    """The prep gate that refuses a cell whose every build would fail unbound."""

    def test_only_a_gate_that_calls_missing_bindings_is_refused(self) -> None:
        for gate, bindings, lacks in (
            (True, False, True),
            (True, True, False),
            (False, False, False),
        ):
            with (
                self.subTest(gate=gate, bindings=bindings),
                tempfile.TemporaryDirectory() as holder,
            ):
                scripts = Path(holder) / "scripts"
                (scripts / "agent-team").mkdir(parents=True)
                if gate:
                    (scripts / "agent-team" / "build-tool.sh").touch()
                if bindings:
                    (scripts / "stack.sh").touch()
                self.assertEqual(run_eval.lacks_build_bindings(Path(holder)), lacks)


class ProjectSettingsRewrite(unittest.TestCase):
    """The settings scrub that pins the workspace to the eval marketplace."""

    def workdir_with(
        self, settings: dict[str, Any], local: dict[str, Any] | None = None
    ) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        workdir = Path(holder.name)
        (workdir / ".claude").mkdir(parents=True)
        (workdir / ".claude" / "settings.json").write_text(
            json.dumps(settings), encoding="utf-8"
        )
        if local is not None:
            (workdir / ".claude" / "settings.local.json").write_text(
                json.dumps(local), encoding="utf-8"
            )
        return workdir

    def settings_of(self, workdir: Path, name: str) -> dict[str, Any]:
        payload = json.loads((workdir / ".claude" / name).read_text(encoding="utf-8"))
        assert isinstance(payload, dict)
        return payload

    def test_the_eval_marketplace_replaces_the_committed_declaration(self) -> None:
        workdir = self.workdir_with(
            {
                "extraKnownMarketplaces": {"agent-team": {}},
                "enabledPlugins": {OPERATOR_PLUGIN: True},
            }
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        settings = self.settings_of(workdir, "settings.json")
        self.assertNotIn("extraKnownMarketplaces", settings)
        self.assertEqual(settings["enabledPlugins"], {EVAL_PLUGIN: True})

    def test_foreign_plugins_survive_the_rewrite(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {"other-plugin@somewhere": True}}
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        enabled = self.settings_of(workdir, "settings.json")["enabledPlugins"]
        self.assertTrue(enabled["other-plugin@somewhere"])
        self.assertTrue(enabled[EVAL_PLUGIN])

    def test_operator_plugins_are_pinned_off_in_the_workspace(self) -> None:
        workdir = self.workdir_with({"enabledPlugins": {}})
        rewrite_project_settings(
            SUT_PLUGIN, workdir, pin_off=(OPERATOR_PLUGIN, "other@somewhere")
        )
        enabled = self.settings_of(workdir, "settings.json")["enabledPlugins"]
        self.assertEqual(
            enabled,
            {EVAL_PLUGIN: True, OPERATOR_PLUGIN: False, "other@somewhere": False},
        )

    def test_a_committed_local_layer_cannot_reenable_a_pinned_plugin(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {}},
            local={"enabledPlugins": {"other@somewhere": True}},
        )
        rewrite_project_settings(SUT_PLUGIN, workdir, pin_off=("other@somewhere",))
        local = self.settings_of(workdir, "settings.local.json")["enabledPlugins"]
        self.assertEqual(local, {"other@somewhere": False})
        self.assertNotIn(EVAL_PLUGIN, local)

    def test_the_local_layer_is_scrubbed_but_never_gains_the_pin(self) -> None:
        workdir = self.workdir_with(
            {"enabledPlugins": {}},
            local={
                "extraKnownMarketplaces": {"agent-team": {}},
                "enabledPlugins": {OPERATOR_PLUGIN: True},
            },
        )
        rewrite_project_settings(SUT_PLUGIN, workdir)
        local = self.settings_of(workdir, "settings.local.json")
        self.assertNotIn("extraKnownMarketplaces", local)
        self.assertEqual(local["enabledPlugins"], {})

    def test_the_bash_ceiling_lands_beside_the_committed_env(self) -> None:
        workdir = self.workdir_with({"env": {"EXISTING": "kept"}})
        note = raise_bash_ceiling(workdir)
        env = self.settings_of(workdir, "settings.json")["env"]
        self.assertEqual(env["EXISTING"], "kept")
        for key, value in AGENT_BASH_ENV.items():
            self.assertEqual(env[key], value)
            self.assertIn(key, note)

    def test_the_bash_ceiling_overrides_a_committed_value(self) -> None:
        workdir = self.workdir_with({"env": {"BASH_DEFAULT_TIMEOUT_MS": "1000"}})
        raise_bash_ceiling(workdir)
        env = self.settings_of(workdir, "settings.json")["env"]
        self.assertEqual(
            env["BASH_DEFAULT_TIMEOUT_MS"],
            AGENT_BASH_ENV["BASH_DEFAULT_TIMEOUT_MS"],
        )


class PluginResolution(unittest.TestCase):
    """Per-version plugin-id resolution against the source's marketplace.json."""

    def source_with(self, *names: str) -> Path:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        src = Path(holder.name)
        (src / ".claude-plugin").mkdir()
        (src / ".claude-plugin" / "marketplace.json").write_text(
            json.dumps({"plugins": [{"name": n} for n in names]}), encoding="utf-8"
        )
        return src

    def test_the_configured_id_wins_when_the_source_offers_it(self) -> None:
        src = self.source_with(SUT_PLUGIN, "spring-boot-claude")
        self.assertEqual(resolve_plugin(SUT_PLUGIN, src), SUT_PLUGIN)

    def test_a_pre_repackage_source_falls_back_to_the_legacy_spelling(self) -> None:
        src = self.source_with("spring-boot-claude", "go-claude")
        with redirect_stdout(io.StringIO()):
            resolved = resolve_plugin(SUT_PLUGIN, src)
        self.assertEqual(resolved, "spring-boot-claude")

    def test_a_source_offering_neither_spelling_stops_loudly(self) -> None:
        src = self.source_with("something-else")
        with self.assertRaises(RuntimeError) as caught:
            resolve_plugin(SUT_PLUGIN, src)
        self.assertIn("something-else", str(caught.exception))


class PluginEnabledGate(unittest.TestCase):
    """The prep-time enablement gate's parser over `claude plugin list --json`,
    reading every degraded input as not-enabled."""

    @staticmethod
    def listing(**overrides: Any) -> str:
        entry: dict[str, Any] = {
            "id": EVAL_PLUGIN,
            "version": SOME_PLUGIN_VERSION,
            "enabled": True,
        }
        entry.update(overrides)
        return json.dumps([entry])

    def test_an_enabled_plugin_at_the_expected_version_passes(self) -> None:
        self.assertTrue(
            plugin_enabled(self.listing(), EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )

    def test_a_disabled_plugin_fails(self) -> None:
        self.assertFalse(
            plugin_enabled(
                self.listing(enabled=False), EVAL_PLUGIN, SOME_PLUGIN_VERSION
            )
        )

    def test_a_load_error_fails_even_when_enabled(self) -> None:
        self.assertFalse(
            plugin_enabled(
                self.listing(error="marketplace failed to load: cache-miss"),
                EVAL_PLUGIN,
                SOME_PLUGIN_VERSION,
            )
        )

    def test_a_version_mismatch_fails(self) -> None:
        self.assertFalse(
            plugin_enabled(self.listing(), EVAL_PLUGIN, OTHER_PLUGIN_VERSION)
        )

    def test_an_absent_plugin_fails(self) -> None:
        self.assertFalse(plugin_enabled("[]", EVAL_PLUGIN, SOME_PLUGIN_VERSION))

    def test_a_name_extending_the_target_never_matches(self) -> None:
        listing = self.listing(id=EVAL_PLUGIN + "-x")
        self.assertFalse(plugin_enabled(listing, EVAL_PLUGIN, SOME_PLUGIN_VERSION))

    def test_unparseable_output_fails_closed(self) -> None:
        self.assertFalse(
            plugin_enabled("Installed plugins:", EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )

    def test_a_non_list_document_fails_closed(self) -> None:
        self.assertFalse(
            plugin_enabled('{"id": "x"}', EVAL_PLUGIN, SOME_PLUGIN_VERSION)
        )


class EnabledPluginIds(unittest.TestCase):
    """The stowaway gate's enumeration over `claude plugin list --json`."""

    def test_only_enabled_entries_are_reported(self) -> None:
        listing = json.dumps(
            [
                {"id": "a@m", "enabled": True},
                {"id": "b@m", "enabled": False},
                {"id": "c@m"},
            ]
        )
        self.assertEqual(enabled_plugin_ids(listing), ("a@m",))

    def test_degraded_entries_are_skipped(self) -> None:
        listing = json.dumps([{"enabled": True}, "junk", {"id": 7, "enabled": True}])
        self.assertEqual(enabled_plugin_ids(listing), ())

    def test_unparseable_output_reads_as_empty(self) -> None:
        self.assertEqual(enabled_plugin_ids("Installed plugins:"), ())
        self.assertEqual(enabled_plugin_ids('{"id": "x"}'), ())


class InstalledPluginIds(unittest.TestCase):
    """The pin pass's enumeration: every installed id, enabled or not."""

    def test_disabled_and_flagless_entries_are_reported(self) -> None:
        listing = json.dumps(
            [
                {"id": "a@m", "enabled": True},
                {"id": "b@m", "enabled": False},
                {"id": "c@m"},
            ]
        )
        self.assertEqual(installed_plugin_ids(listing), ("a@m", "b@m", "c@m"))

    def test_degraded_entries_are_skipped(self) -> None:
        listing = json.dumps([{"enabled": True}, "junk", {"id": 7}])
        self.assertEqual(installed_plugin_ids(listing), ())

    def test_unparseable_output_reads_as_empty(self) -> None:
        self.assertEqual(installed_plugin_ids("Installed plugins:"), ())
        self.assertEqual(installed_plugin_ids('{"id": "x"}'), ())


class UnpinnedEnabled(unittest.TestCase):
    """The leak gate's filter: enabled ids minus the version under test and
    the pinned set."""

    LISTING = json.dumps(
        [
            {"id": "sut@agent-team-eval", "enabled": True},
            {"id": "operator@agent-team", "enabled": True},
            {"id": "arrival@elsewhere", "enabled": True},
            {"id": "off@agent-team", "enabled": False},
        ]
    )

    def test_pre_install_read_yields_every_foreign_enabled_id(self) -> None:
        self.assertEqual(
            unpinned_enabled(self.LISTING, "sut@agent-team-eval", ()),
            ("operator@agent-team", "arrival@elsewhere"),
        )

    def test_post_install_read_reports_only_unpinned_arrivals(self) -> None:
        self.assertEqual(
            unpinned_enabled(
                self.LISTING, "sut@agent-team-eval", ("operator@agent-team",)
            ),
            ("arrival@elsewhere",),
        )

    def test_a_fully_pinned_listing_reports_no_leak(self) -> None:
        self.assertEqual(
            unpinned_enabled(
                self.LISTING,
                "sut@agent-team-eval",
                ("operator@agent-team", "arrival@elsewhere"),
            ),
            (),
        )


class SessionPins(unittest.TestCase):
    """The judge session root's plugin pins."""

    def test_every_id_lands_as_a_false_pin(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            write_session_pins(Path(root), ("a@m", "b@m"))
            settings = json.loads(
                (Path(root) / ".claude" / "settings.json").read_text(encoding="utf-8")
            )
        self.assertEqual(settings, {"enabledPlugins": {"a@m": False, "b@m": False}})

    def test_no_ids_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            write_session_pins(Path(root), ())
            self.assertFalse((Path(root) / ".claude").exists())


class SeedIntake(unittest.TestCase):
    """The headless intake front door: prep seeds one intake-decision from the
    task manifest when the installed version ships the record's schema."""

    def _workspace(self, with_schema: bool = True) -> Path:
        ws = Path(tempfile.mkdtemp(prefix="seed-intake-"))
        self.addCleanup(shutil.rmtree, ws, ignore_errors=True)
        core = run_eval.REPO / "harness" / "core"
        shutil.copytree(core / "scripts", ws / "scripts")
        shutil.copytree(core / "schemas", ws / "schemas")
        # The engine works on the project the layout file marks.
        (ws / "scripts" / "layout.toml").write_text("", encoding="utf-8")
        if not with_schema:
            (ws / "schemas" / "scratch" / "intake-decision.schema.json").unlink()
        return ws

    def test_every_task_seeds_a_schema_valid_record(self) -> None:
        # Append validates the record against the schema, so a bad req_id
        # mint fails the seed.
        log = Path(tempfile.mkdtemp(prefix="seed-log-")) / "run.log"
        self.addCleanup(shutil.rmtree, log.parent, ignore_errors=True)
        for task in run_eval.load_tasks().values():
            ws = self._workspace()
            note = run_eval.seed_intake(task, ws, log)
            self.assertIsNotNone(note, task.id)
            line = (ws / ".scratch" / "handoff.jsonl").read_text().strip()
            record = json.loads(line)
            self.assertEqual(record["author"], "human")
            self.assertEqual(record["source"], "task-prompt")
            self.assertEqual(record["request"], task.prompt)
            self.assertEqual(tuple(record["decisions"]), task.decisions)
            # The unattended run records the owner absent, so the version's
            # router resumes a human-targeted question on these decisions.
            self.assertIs(record["owner_present"], False)
            # No PRD in the workspace: the mint is the prefix plus 001.
            self.assertEqual(record["req_id"], f"REQ-{task.req_prefix}-001")

    def test_a_schema_without_the_owner_field_seeds_without_it(self) -> None:
        log = Path(tempfile.mkdtemp(prefix="seed-log-")) / "run.log"
        self.addCleanup(shutil.rmtree, log.parent, ignore_errors=True)
        task = next(iter(run_eval.load_tasks().values()))
        ws = self._workspace()
        schema = ws / "schemas" / "scratch" / "intake-decision.schema.json"
        declared = json.loads(schema.read_text())
        del declared["properties"]["owner_present"]
        schema.write_text(json.dumps(declared))

        run_eval.seed_intake(task, ws, log)

        record = json.loads((ws / ".scratch" / "handoff.jsonl").read_text().strip())
        self.assertNotIn("owner_present", record)

    def test_the_seed_mints_one_past_the_highest_id_under_the_prefix(self) -> None:
        # The mint follows the PRD's vocabulary: prefix plus one past its
        # highest number, gaps never refilled, lowercase anchors counted.
        ws = self._workspace()
        log = ws / "run.log"
        (ws / "docs").mkdir()
        (ws / "docs" / "prd.md").write_text(
            '[REQ-OWN-004] first; <a id="req-own-006"></a> [REQ-PET-009] other.',
            encoding="utf-8",
        )
        task = run_eval.load_tasks()[PAGED_TASK_ID]
        self.assertEqual(task.req_prefix, "OWN")
        run_eval.seed_intake(task, ws, log)
        record = json.loads((ws / ".scratch" / "handoff.jsonl").read_text())
        self.assertEqual(record["req_id"], "REQ-OWN-007")
        prd = ws / "docs" / "prd.md"
        self.assertEqual(run_eval.mint_req_id("VET", prd), "REQ-VET-001")
        self.assertTrue(run_eval.prefix_in_prd("pet", prd))
        self.assertFalse(run_eval.prefix_in_prd("VETS", prd))
        # A hostile PRD never reaches the regex as pattern text.
        self.assertEqual(run_eval.mint_req_id("O.N", prd), "REQ-O.N-001")

    def test_a_task_without_a_capability_prefix_is_rejected(self) -> None:
        for bad in ("", "own", "OWN-001", "OWN\n", None):
            with self.subTest(bad=bad):
                tasks_dir = Path(tempfile.mkdtemp(prefix="tasks-"))
                self.addCleanup(shutil.rmtree, tasks_dir, ignore_errors=True)
                task_dir = tasks_dir / "a-task"
                task_dir.mkdir()
                line = "" if bad is None else f"req_prefix = {json.dumps(bad)}\n"
                (task_dir / "task.toml").write_text(
                    'id = "a-task"\nkind = "refusal"\ntitle = "A task"\n'
                    + line
                    + 'prompt = "Do the thing."\n',
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(RuntimeError, "req_prefix"):
                    run_eval.load_tasks(tasks_dir)

    def test_a_seeded_workspace_routes_intake_ready(self) -> None:
        ws = self._workspace()
        log = ws / "run.log"
        task = run_eval.load_tasks()[FEATURE_TASK_ID]
        run_eval.seed_intake(task, ws, log)
        proc = subprocess.run(
            ["python3", "scripts/agent-team/handoff.py", "route"],
            cwd=ws,
            capture_output=True,
            text=True,
            check=False,
        )
        decision = json.loads(proc.stdout)
        self.assertEqual(decision["rule"], "intake-ready")
        self.assertEqual(decision["next"], ["product-requirements-expert"])

    def test_a_version_without_the_schema_is_not_seeded(self) -> None:
        ws = self._workspace(with_schema=False)
        log = ws / "run.log"
        task = run_eval.load_tasks()[FEATURE_TASK_ID]
        self.assertIsNone(run_eval.seed_intake(task, ws, log))
        self.assertFalse((ws / ".scratch" / "handoff.jsonl").exists())

    def test_decision_clauses_are_verbatim_prompt_quotes(self) -> None:
        tasks = run_eval.load_tasks()
        for task in tasks.values():
            for clause in task.decisions:
                self.assertIn(clause, task.prompt, task.id)
        self.assertEqual(tasks[REFUSAL_TASK_ID].decisions, ())


class EraContract(unittest.TestCase):
    def _src(self, root: Path, rules_file: str = "CLAUDE.md") -> Path:
        stack = root / "src" / "harness" / "init" / "stacks" / "java-spring-boot"
        (stack / "scripts").mkdir(parents=True)
        (stack / rules_file).write_text(
            "# Rules\n\n{{PROJECT_NAME}}: {{PROJECT_DESCRIPTION}}\n",
            encoding="utf-8",
        )
        (stack / "scripts" / "layout.toml").write_text(
            'test = ["src/test/**"]\n', encoding="utf-8"
        )
        return root / "src"

    def test_the_contract_replaces_both_files_and_fills_the_placeholders(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root)
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "CLAUDE.md").write_text("newer-era rules", encoding="utf-8")
            (workdir / "scripts" / "layout.toml").write_text(
                'from = "gradle"\n', encoding="utf-8"
            )
            notes = era_project_contract(workdir, src, root / "run.log")
            rules = (workdir / "CLAUDE.md").read_text(encoding="utf-8")
            self.assertIn("spring-petclinic: the Spring PetClinic", rules)
            self.assertNotIn("{{PROJECT_NAME}}", rules)
            self.assertIn("## Harness Channel", rules)
            self.assertIn("read-only plugin cache", rules)
            self.assertIn("## Pipeline Entry", rules)
            self.assertIn("pipeline-coordinator", rules)
            self.assertEqual(
                (workdir / "scripts" / "layout.toml").read_text(encoding="utf-8"),
                'test = ["src/test/**"]\n',
            )
            self.assertEqual(len(notes), 2)
            for note in notes:
                self.assertIn("era contract", note)
            self.assertIn("channel chapter", notes[0])

    def test_a_newer_era_writes_its_own_rules_file_and_removes_the_older_name(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "CLAUDE.md").write_text("older-era rules", encoding="utf-8")
            notes = era_project_contract(workdir, src, root / "run.log")
            self.assertFalse((workdir / "CLAUDE.md").exists())
            rules = (workdir / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("spring-petclinic: the Spring PetClinic", rules)
            self.assertIn("## Harness Channel", rules)
            self.assertIn("CLAUDE.md removed", notes[0])

    def test_an_older_era_removes_the_newer_rules_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "CLAUDE.md")
            workdir = root / "work"
            (workdir / "scripts").mkdir(parents=True)
            (workdir / "AGENTS.md").write_text("newer-era rules", encoding="utf-8")
            era_project_contract(workdir, src, root / "run.log")
            self.assertFalse((workdir / "AGENTS.md").exists())
            self.assertTrue((workdir / "CLAUDE.md").is_file())

    def test_every_other_instruction_file_leaves_the_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir = root / "work"
            (workdir / ".claude").mkdir(parents=True)
            (workdir / "scripts").mkdir()
            (workdir / ".claude" / "CLAUDE.md").write_text("nested", encoding="utf-8")
            (workdir / "CLAUDE.local.md").write_text("local", encoding="utf-8")
            (workdir / "CLAUDE.md").symlink_to("CLAUDE.local.md")
            era_project_contract(workdir, src, root / "run.log")
            self.assertEqual(
                sorted(p.name for p in workdir.rglob("*.md")), ["AGENTS.md"]
            )

    def test_a_symlinked_directory_in_the_workspace_is_refused_unwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = self._src(root, "AGENTS.md")
            workdir, outside = root / "work", root / "outside"
            workdir.mkdir()
            outside.mkdir()
            (outside / "CLAUDE.md").write_text("keep", encoding="utf-8")
            (workdir / ".claude").symlink_to(outside)
            with self.assertRaises(RuntimeError):
                era_project_contract(workdir, src, root / "run.log")
            self.assertEqual((outside / "CLAUDE.md").read_text("utf-8"), "keep")
            self.assertFalse((workdir / "AGENTS.md").exists())

    def test_the_entry_prompt_names_the_era_rules_file(self) -> None:
        self.assertIn(
            "file (CLAUDE.md) governs", run_eval.era_entry_prompt("CLAUDE.md")
        )
        self.assertIn(
            "file (AGENTS.md) governs", run_eval.era_entry_prompt("AGENTS.md")
        )

    def test_a_version_source_without_skeletons_fails_loud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "work").mkdir()
            with self.assertRaises(RuntimeError):
                era_project_contract(root / "work", root / "src", root / "run.log")


LEGACY_ERA_PROMPT_SHA256 = (
    "49d574bc0b9630bfac4cf84ec8b33010b0a8675dc92e80e49494dcfaf04901b6"
)


class RulesContextProbe(unittest.TestCase):
    LOADED = (
        "2026-11-25T03:00:00.000Z [DEBUG] [cc-plugin-agents-md] $.ui.log (to debug):"
        " no CLAUDE.md found; AGENTS.md loaded: {paths}\n"
    )

    def test_the_workspace_rules_file_is_agents_md_before_claude_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            with self.assertRaises(RuntimeError):
                run_eval.workspace_rules_file(workdir)
            (workdir / "CLAUDE.md").write_text("# Older\n", encoding="utf-8")
            self.assertEqual(run_eval.workspace_rules_file(workdir).name, "CLAUDE.md")
            (workdir / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
            self.assertEqual(run_eval.workspace_rules_file(workdir).name, "AGENTS.md")

    def test_agents_md_counts_only_on_the_debug_log_naming_the_workspace_file(
        self,
    ) -> None:
        workdir = Path("/scratch/work/dev-abc/2026-11-25-visit-edit-r1-T054454")
        rules = workdir / "AGENTS.md"
        own = self.LOADED.format(paths=f"/private{workdir}/AGENTS.md")
        above = self.LOADED.format(paths="/repo/AGENTS.md")
        both = self.LOADED.format(paths=f"/repo/AGENTS.md, {workdir}/AGENTS.md")
        self.assertEqual(run_eval.rules_in_context(rules, own, "NONE"), "debug log")
        self.assertEqual(run_eval.rules_in_context(rules, both, ""), "debug log")
        # A file above the workspace, a claim by the model, and a mention
        # outside the load line are not the workspace's rules file loading.
        self.assertIsNone(run_eval.rules_in_context(rules, above, "LOADED"))
        self.assertIsNone(run_eval.rules_in_context(rules, "", "LOADED"))
        self.assertIsNone(
            run_eval.rules_in_context(
                rules, f"not loading {workdir}/AGENTS.md: reason", "LOADED"
            )
        )
        # A sibling whose name merely ends with this workspace's name.
        sibling = self.LOADED.format(
            paths=f"/scratch/work/other-{workdir.name}/AGENTS.md"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, sibling, "LOADED"))

    def test_workspace_entries_see_a_dangling_link_and_skip_the_git_directory(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            (workdir / ".git").mkdir()
            (workdir / ".git" / "HEAD").write_text("ref", encoding="utf-8")
            (workdir / ".scratch").mkdir()
            (workdir / ".scratch" / "latest").symlink_to("gone.log")
            self.assertEqual(
                run_eval.workspace_entries(workdir), {".scratch", ".scratch/latest"}
            )

    def a_cell(self, tmp: str) -> SimpleNamespace:
        workdir = Path(tmp) / "2026-11-25-visit-edit-r1-T000000"
        workdir.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=workdir, check=True)
        (workdir / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")
        mode = SimpleNamespace(
            name="host", agent_argv=lambda args: ["claude", *args], env=lambda: None
        )
        return SimpleNamespace(
            workdir=workdir,
            mode=mode,
            log=Path(tmp) / "run.log",
            root_model="some-model",
        )

    def probe(
        self,
        cell: SimpleNamespace,
        *,
        exit_code: int = 0,
        loaded: bool = True,
        leave: str = "",
    ) -> str:
        real_sh = run_eval.sh

        def fake_sh(argv: list[str], **kwargs: Any) -> Any:
            if argv[0] != "claude":
                return real_sh(argv, **kwargs)
            self.argv = argv
            log = cell.workdir / run_eval.RULES_PROBE_LOG
            (log.parent / "latest").symlink_to(log.name)
            path = f"{cell.workdir}/AGENTS.md" if loaded else "/elsewhere/AGENTS.md"
            log.write_text(self.LOADED.format(paths=path), encoding="utf-8")
            if leave:
                (cell.workdir / leave).write_text("stray", encoding="utf-8")
            return SimpleNamespace(returncode=exit_code, stdout="LOADED\n", stderr="")

        with mock.patch.object(run_eval, "sh", fake_sh):
            return run_eval.check_rules_in_context(cell)

    def test_a_loaded_rules_file_passes_and_the_workspace_is_left_as_found(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            before = run_eval.workspace_entries(cell.workdir)
            note = self.probe(cell)
            self.assertEqual(
                note, "rules file: AGENTS.md in the session context (debug log)"
            )
            self.assertEqual(run_eval.workspace_entries(cell.workdir), before)
            self.assertIn("--no-session-persistence", self.argv)
            self.assertEqual(self.argv[self.argv.index("--model") + 1], "some-model")

    def test_a_session_without_the_rules_file_fails_the_cell(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(RuntimeError, "not in the session's context"),
        ):
            self.probe(self.a_cell(tmp), loaded=False)

    def test_a_failed_probe_session_is_named_as_such(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            with self.assertRaisesRegex(RuntimeError, r"session failed \(exit 3\)"):
                self.probe(cell, exit_code=3)
            self.assertFalse((cell.workdir / run_eval.RULES_PROBE_DIR).exists())
            self.assertIn("rules-context probe", cell.log.read_text(encoding="utf-8"))

    def test_a_probe_session_that_never_returns_is_logged_and_cleaned_up(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            real_sh = run_eval.sh

            def hung(argv: list[str], **kwargs: Any) -> Any:
                if argv[0] != "claude":
                    return real_sh(argv, **kwargs)
                raise subprocess.TimeoutExpired(argv, 600)

            with (
                mock.patch.object(run_eval, "sh", hung),
                self.assertRaises(subprocess.TimeoutExpired),
            ):
                run_eval.check_rules_in_context(cell)
            self.assertFalse((cell.workdir / run_eval.RULES_PROBE_DIR).exists())
            self.assertIn("did not finish", cell.log.read_text(encoding="utf-8"))

    def test_the_plugin_ids_match_the_shipped_guard(self) -> None:
        guard = (
            run_eval.REPO / "harness/core/.claude/hooks/rules-file-guard.py"
        ).read_text(encoding="utf-8")
        for plugin in run_eval.RULES_FILE_PLUGINS:
            self.assertIn(f'"{plugin}"', guard)

    def test_a_probe_that_changes_the_workspace_fails_the_cell(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(RuntimeError, "changed the workspace: stray.txt"),
        ):
            self.probe(self.a_cell(tmp), leave="stray.txt")

    def test_a_probe_that_rewrites_an_existing_file_fails_the_cell(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cell = self.a_cell(tmp)
            subprocess.run(["git", "add", "AGENTS.md"], cwd=cell.workdir, check=True)
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=t",
                    "-c",
                    "user.email=t@t",
                    "commit",
                    "-qm",
                    "b",
                ],
                cwd=cell.workdir,
                check=True,
            )
            with self.assertRaisesRegex(RuntimeError, "changed the workspace"):
                self.probe(cell, leave="AGENTS.md")

    def test_claude_md_counts_on_the_session_answer(self) -> None:
        rules = Path("/scratch/work/v0.4.13/cell/CLAUDE.md")
        self.assertEqual(
            run_eval.rules_in_context(rules, "", "LOADED\n"), "session answer"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, "", "NONE\n"))
        self.assertIsNone(run_eval.rules_in_context(rules, "", "LOADED or NONE"))
        self.assertEqual(
            run_eval.rules_in_context(rules, "", "**LOADED.**"), "session answer"
        )
        self.assertIsNone(run_eval.rules_in_context(rules, "", ""))


class OperatorPluginPins(unittest.TestCase):
    LISTING = json.dumps(
        [
            {"id": "sut@agent-team-eval", "enabled": True},
            {"id": "other@market", "enabled": True},
            {"id": "cc-plugin-easel@builtin", "enabled": True},
            {"id": "cc-plugin-agents-md@builtin", "enabled": True},
            {"id": "agents-md@builtin", "enabled": False},
        ]
    )

    def test_the_plugin_that_reads_the_rules_file_is_never_pinned_off(self) -> None:
        pinned = run_eval.operator_plugin_ids(self.LISTING, "sut@agent-team-eval")
        self.assertEqual(pinned, ("other@market", "cc-plugin-easel@builtin"))

    def test_the_rules_file_plugin_left_enabled_is_no_leak(self) -> None:
        pinned = run_eval.operator_plugin_ids(self.LISTING, "sut@agent-team-eval")
        leaks = unpinned_enabled(
            self.LISTING,
            "sut@agent-team-eval",
            (*pinned, *run_eval.RULES_FILE_PLUGINS),
        )
        self.assertEqual(leaks, ())


class SetupRulesFileNotes(unittest.TestCase):
    def test_the_rename_line_setup_prints_reaches_the_manifest(self) -> None:
        # The line is produced by the shipped setup script from the shipped
        # migration, so a rewording on either side fails here.
        migrate = run_eval.REPO / "harness" / "rules-file" / "migrate-rules-file.py"
        setup = (run_eval.REPO / "harness" / "marketplace" / "setup.sh").read_text(
            "utf-8"
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "CLAUDE.md").write_text("# Rules\n", encoding="utf-8")
            report = subprocess.run(
                [sys.executable, str(migrate), tmp],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
        self.assertIn(f"sed 's/^/{run_eval.SETUP_RULES_FILE_PREFIX}/'", setup)
        printed = "engines installed\n" + "".join(
            run_eval.SETUP_RULES_FILE_PREFIX + line + "\n"
            for line in report.splitlines()
        )
        notes = run_eval.setup_rules_file_notes(printed)
        self.assertEqual(len(notes), 1)
        self.assertIn("CLAUDE.md → AGENTS.md", notes[0])

    def test_the_era_entry_prompt_for_the_legacy_name_is_pinned(self) -> None:
        # Rows recorded under --era-contract were measured under this text.
        digest = hashlib.sha256(
            run_eval.era_entry_prompt("CLAUDE.md").encode("utf-8")
        ).hexdigest()
        self.assertEqual(digest, LEGACY_ERA_PROMPT_SHA256)


class EraRootModel(unittest.TestCase):
    def _src(self, root: Path, frontmatter: str) -> Path:
        agents = root / "src" / "plugins" / "spring-boot-claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "feature-implementer.md").write_text(frontmatter, encoding="utf-8")
        return root / "src"

    def test_the_root_pin_reads_from_the_implementer_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = self._src(
                Path(tmp),
                "---\nname: feature-implementer\nmodel: claude-opus-4-8\n---\nbody\n",
            )
            self.assertEqual(
                era_root_model(src, "spring-boot-claude"), "claude-opus-4-8"
            )

    def test_a_model_mention_in_the_body_never_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = self._src(
                Path(tmp), "---\nname: feature-implementer\n---\nmodel: claude-x\n"
            )
            with self.assertRaises(RuntimeError):
                era_root_model(src, "spring-boot-claude")

    def test_a_source_without_a_pin_fails_loud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "src").mkdir()
            with self.assertRaises(RuntimeError):
                era_root_model(Path(tmp) / "src", "spring-boot-claude")


if __name__ == "__main__":
    unittest.main()
