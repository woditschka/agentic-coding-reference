#!/usr/bin/env python3
"""Tests for the battery checks that hold two places to one statement: rosters, pins, briefs, and release lists."""

import json
import re
import shutil
import sys
import tempfile
import tomllib
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from _loader import ROOT, load

sys.path.insert(0, str(ROOT))
import registry
from _battery_support import STACKS, run_check
from verify_harness import text
from verify_harness.checks import suites, sync

A_MACHINE_FILE = ".DS_Store"
SOME_TAG = "v9.9.9\n"
GIT_DESCRIBE_NO_TAG = 128
A_RETIRED_PATH = "scripts/accounting.py"
PYPROJECT_RUFF_PIN = "0.15.22"
MISMATCHED_RUFF_PIN = "9.9.9"
CONFINEMENT_BINARIES = ("squid", "socat")


class GateVocabularyPins(unittest.TestCase):
    """The manifest's required gate verbs are the one home: every skeleton
    carries them and every gate table names exactly them as engine rows."""

    def test_engine_rows_are_the_verbs_whose_command_is_an_engine_script(self) -> None:
        table = (
            "| Check | Verb | Command | What |\n"
            "| Build | `build` | `make build` | compiles |\n"
            "| Log | `handoff-log` | `python3 scripts/agent-team/handoff.py validate` | records |\n"
            "| Audit | `autofix-audit` | `python3 scripts/agent-team/handoff.py audit-autofix` (procedure below) | fixes |\n"
        )
        self.assertEqual(
            sync.engine_verbs_in_gate_table(table), {"handoff-log", "autofix-audit"}
        )

    def test_the_manifest_requires_the_four_engine_checks(self) -> None:
        self.assertEqual(
            sync.required_gate_verbs(),
            {"handoff-log", "autofix-audit", "contracts-sync", "conventions-map"},
        )

    def test_every_stack_skeleton_and_gate_table_agree_with_the_manifest(self) -> None:
        for stack in registry.STACKS:
            with self.subTest(stack=stack):
                self.assertEqual(sync._gate_skeleton_problems(stack), [])
                self.assertEqual(sync._gate_table_problems(stack), [])


A_POLICY = '[egress]\nallow = ["repo.example", "tools.example"]\n'


def a_runner(hosts: str) -> str:
    """Return a runner source that states the hosts expression and passes each on."""
    return (
        f"BUILD_EGRESS_HOSTS = {hosts}\n"
        "def agent_argv():\n"
        "    argv = []\n"
        "    for host in BUILD_EGRESS_HOSTS:\n"
        '        argv += ["--allow", host]\n'
        "    return argv\n"
    )


class EvalEgressHosts(unittest.TestCase):
    """The eval runner allows no host the shipped egress policy lacks."""

    def test_hosts_inside_the_policy_pass(self) -> None:
        runner = a_runner('("repo.example", "tools.example")')

        self.assertEqual(suites.egress_subset_problems(runner, A_POLICY), [])

    def test_a_host_outside_the_policy_is_named(self) -> None:
        runner = a_runner('("repo.example", "stray.example")')

        problems = suites.egress_subset_problems(runner, A_POLICY)

        self.assertEqual(len(problems), 1)
        self.assertIn("stray.example", problems[0])
        self.assertNotIn("repo.example", problems[0])

    def test_a_runner_whose_hosts_cannot_be_read_is_a_problem(self) -> None:
        a_readable_runner = a_runner('("repo.example",)')
        unreadable = {
            "an empty tuple": a_runner("()"),
            "a computed value": a_runner("tuple(load_hosts())"),
            "a list": a_runner('["repo.example"]'),
            "a tuple holding a name": a_runner('("repo.example", EXTRA)'),
            "a tuple extended later": (
                a_readable_runner + 'BUILD_EGRESS_HOSTS += ("stray.example",)\n'
            ),
            "a second place that spells the flag": (
                a_readable_runner + 'EXTRA = ["--allow", "stray.example"]\n'
            ),
            "no assignment": "def agent_argv():\n    return []\n",
        }
        for name, runner in unreadable.items():
            with self.subTest(name=name):
                problems = suites.egress_subset_problems(runner, A_POLICY)
                self.assertEqual(len(problems), 1)
                self.assertIn("BUILD_EGRESS_HOSTS", problems[0])

    def test_a_runner_that_does_not_parse_is_a_problem(self) -> None:
        problems = suites.egress_subset_problems("def (", A_POLICY)

        self.assertEqual(len(problems), 1)
        self.assertIn("does not parse", problems[0])

    def test_a_policy_without_an_allow_list_is_a_problem(self) -> None:
        runner = a_runner('("repo.example",)')
        for policy in ("", "[egress]\n", "egress = 1\n", "[egress"):
            with self.subTest(policy=policy):
                problems = suites.egress_subset_problems(runner, policy)
                self.assertEqual(len(problems), 1)
                self.assertIn("egress.allow", problems[0])

    def test_the_hosts_of_this_trees_runner_are_read(self) -> None:
        runner = (text.ROOT / "evals" / "run_eval.py").read_text(encoding="utf-8")
        against_an_empty_policy = suites.egress_subset_problems(
            runner, "[egress]\nallow = []\n"
        )

        self.assertEqual(len(against_an_empty_policy), 1)
        self.assertIn("missing from", against_an_empty_policy[0])


class RegistryShRosterFree(unittest.TestCase):
    def test_registry_sh_carries_no_roster(self):
        sh = (ROOT / "registry.sh").read_text(encoding="utf-8")
        for name in ("STACKS", "ALL_TOOLS", "PLUGIN_TOOLS"):
            self.assertNotIn(f"{name}=(", sh)
            self.assertNotIn(f"{name}=", sh)


class StackParallelCompleteness(unittest.TestCase):
    def test_every_three_way_parallel_is_gated(self):
        per_stack = [
            {
                p.relative_to(ROOT / "stacks" / s).as_posix()
                for p in (ROOT / "stacks" / s / ".claude").rglob("*.md")
            }
            for s in STACKS
        ]
        self.assertEqual(set.intersection(*per_stack), set(sync.STACK_PARALLEL_FILES))


class StackSchemasDoNotShadowCore(unittest.TestCase):
    def test_no_stack_schema_shadows_a_core_schema(self):
        # materialize copies core then stack with stack winning on overlap.
        core = {p.name for p in (ROOT / "core" / "schemas" / "scratch").glob("*.json")}
        for s in STACKS:
            names = {
                p.name
                for p in (ROOT / "stacks" / s / "schemas" / "scratch").glob("*.json")
            }
            self.assertEqual(
                names & core,
                set(),
                f"stacks/{s} shadows core schemas: {sorted(names & core)}",
            )


class PlaceholderAllowlist(unittest.TestCase):
    def test_documented_locations_are_allowed(self):
        for path in (
            "harness/init/stacks/go/AGENTS.md",
            "harness/core/.claude/skills/doctor/templates/prd.md",
            "samples/go/AGENTS.md",
            "samples/java-spring-boot/docs/prd.md",
            ".claude/skills/init/SKILL.md",
            "samples/go/Makefile",
        ):
            with self.subTest(path=path):
                self.assertIsNotNone(sync.PH_ALLOW.match(path))

    def test_runtime_content_is_not_allowed(self):
        for path in (
            "harness/core/.claude/skills/tdd-workflow/SKILL.md",
            "docs/agentic-harness.md",
            "samples/go/docs/testing-principles.md",
            "README.md",
        ):
            with self.subTest(path=path):
                self.assertIsNone(sync.PH_ALLOW.match(path))

    def test_tokens_are_built_by_concatenation(self):
        # A literal token in the battery source would flag its own scanner.
        sources = [
            ROOT / "verify-harness.py",
            *sorted((ROOT / "verify_harness").rglob("*.py")),
        ]
        for token in sync.PH_TOKENS:
            for src in sources:
                self.assertNotIn(token, src.read_text(encoding="utf-8"), str(src))


class HandSyncedConstantParity(unittest.TestCase):
    """Constants the router, the grader, and the doctor manifest carry as hand-owned copies agree."""

    @staticmethod
    def _load_handoff_pkg():
        import importlib

        scripts = str(ROOT / "core/scripts/agent-team")
        if scripts not in sys.path:
            sys.path.insert(0, scripts)
        return importlib.import_module("handoff")

    @staticmethod
    def _manifest():

        return tomllib.loads(
            (ROOT / "core/scripts/agent-team/doctor-expectations.toml").read_text(
                encoding="utf-8"
            )
        )

    def test_reviewer_floor_agrees_across_router_grader_doctor(self):
        handoff = self._load_handoff_pkg()
        import importlib

        grading_config = importlib.import_module("grading.config")
        self.assertEqual(handoff.ROSTER_FLOOR, grading_config.REVIEWERS)
        self.assertEqual(
            list(handoff.ROSTER_FLOOR), self._manifest()["reviewers"]["floor"]
        )

    def test_retry_cap_matches_the_core_schema(self):
        handoff = self._load_handoff_pkg()

        schema = json.loads(
            (ROOT / "core/schemas/scratch/build-failure.schema.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(handoff.RETRY_CAP, schema["properties"]["retry"]["maximum"])

    def test_channel_enum_matches_doctor_manifest(self):
        self.assertEqual(
            list(registry.CHANNELS),
            self._manifest()["project_data"]["channel_values"],
        )

    def test_the_battery_and_the_doctor_exempt_one_helper_module_beside_the_hooks(self):
        doctor = load("doctor_for_parity", "core/scripts/agent-team/doctor.py")
        self.assertEqual(registry.HOOK_HELPER_MODULE, doctor.HOOK_HELPER_MODULE)
        hooks = ROOT / "core" / registry.HOOK_DIRS["claude"]
        self.assertTrue((hooks / registry.HOOK_HELPER_MODULE).is_file())
        self.assertEqual(sync._hook_registration_problems(), [])


class RootGitignore(unittest.TestCase):
    """The root .gitignore names the local files the tools and the system leave behind."""

    def test_an_entry_under_any_anchor_counts(self):
        text = (
            "**/__pycache__/\n**/*.pyc\n/.DS_Store\n"
            "**/.claude/settings.local.json\n.claude/worktrees/\n"
        )
        self.assertEqual(sync.root_gitignore_problems(text), [])

    def test_a_missing_or_commented_entry_is_named(self):
        text = "__pycache__/\n*.pyc\n# .DS_Store\n.claude/settings.local.json\n"
        problems = sync.root_gitignore_problems(text)
        self.assertEqual(len(problems), 2)
        self.assertIn(".DS_Store", problems[0])
        self.assertIn(".claude/worktrees/", problems[1])

    def test_a_negated_entry_does_not_count(self):
        text = "__pycache__/\n*.pyc\n!.DS_Store\n.claude/settings.local.json\n"
        text += ".claude/worktrees/\n"
        self.assertEqual(len(sync.root_gitignore_problems(text)), 1)


class SingleRulesFile(unittest.TestCase):
    """The root, the workspace umbrella and each member hold AGENTS.md alone, and no per-tool skills folder."""

    UMBRELLA = "samples/product-workspace/bookstore"
    MEMBER = "samples/product-workspace/bookstore-api"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        for project in ("", self.UMBRELLA, self.MEMBER):
            (self.root / project).mkdir(parents=True, exist_ok=True)
            (self.root / project / "AGENTS.md").write_text("# Rules\n")

    def problems(self):
        with mock.patch.object(sync, "ROOT", self.root):
            return sync._displaced_rules_file_problems()

    def test_a_workspace_of_single_rules_files_passes(self):
        self.assertEqual(self.problems(), [])

    def test_a_codex_override_fails_wherever_it_sits(self):
        for project in ("", self.UMBRELLA, self.MEMBER):
            with self.subTest(project=project):
                override = self.root / project / sync.CODEX_RULES_OVERRIDE
                override.write_text("# Other rules\n")
                (problem,) = self.problems()
                self.assertIn(f"carries {sync.CODEX_RULES_OVERRIDE}", problem)
                override.unlink()

    def test_a_per_tool_skills_folder_in_the_umbrella_fails(self):
        (self.root / self.UMBRELLA / ".codex/skills").mkdir(parents=True)
        (problem,) = self.problems()
        self.assertIn("bookstore carries .codex/skills", problem)


class UmbrellaOwnedFiles(unittest.TestCase):
    """The workspace umbrella holds the generic skeletons verbatim, its layout and bindings aside."""

    def problems_with(self, target, content):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        shutil.copytree(text.ROOT / sync.UMBRELLA, root / sync.UMBRELLA)
        (root / sync.UMBRELLA / target).write_text(content, encoding="utf-8")
        with mock.patch.object(sync, "ROOT", root):
            return "\n".join(sync._umbrella_owned_problems())

    def test_a_skeleton_copy_that_differs_is_named(self):
        problems = self.problems_with(".vibe/config.toml", "# edited\n")
        self.assertIn(".vibe/config.toml differs from its init skeleton", problems)

    def test_the_umbrellas_own_layout_may_differ(self):
        problems = self.problems_with("scripts/layout.toml", "# own\n")
        self.assertNotIn("scripts/layout.toml differs", problems)


class SampleRosterFolders(unittest.TestCase):
    """A sample's roster checks read the rows under their heading and the files a project commits."""

    def test_a_skill_row_under_another_heading_does_not_count(self):
        rules = text.read_text(text.ROOT / "samples/go/AGENTS.md")
        readme = text.read_text(text.ROOT / "samples/go/.claude/agents/README.md")
        row = next(
            line for line in rules.splitlines() if line.startswith("| `tdd-workflow`")
        )
        moved = rules.replace(row + "\n", "") + f"\n## Elsewhere\n\n{row}\n"
        self.assertEqual(sync._skills_table_problems("go", rules, readme), [])
        (problem,) = sync._skills_table_problems("go", moved, readme)
        self.assertIn("no row for shipped skill 'tdd-workflow'", problem)

    def test_finder_metadata_beside_the_adr_readme_passes(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        adr = Path(folder.name) / "samples/go/docs/adr"
        adr.mkdir(parents=True)
        for name in ("README.md", A_MACHINE_FILE):
            (adr / name).write_bytes(b"")
        with mock.patch.object(sync, "ROOT", Path(folder.name)):
            self.assertEqual(sync._adr_placement_problems("go"), [])


class RetiredPathsCheck(unittest.TestCase):
    """The retired-paths check fails on a reintroduced entry, an uncovered deletion, and a tagless strict checkout."""

    def _run(self, strict, produced_now, retired, describe_rc=0):
        import subprocess as sp
        import unittest.mock as mock

        import retired_paths

        describe = sp.CompletedProcess([], describe_rc, stdout=SOME_TAG, stderr="")
        with (
            mock.patch.object(
                retired_paths, "produced_paths", return_value=produced_now
            ),
            mock.patch.object(retired_paths, "retired_since", return_value=retired),
            mock.patch.object(sync.subprocess, "run", return_value=describe),
            # The floor's own check has its own class below.
            mock.patch.object(sync, "check_upgrade_floor"),
        ):
            return run_check(sync.check_retired_paths, strict=strict)

    def test_a_reproduced_manifest_entry_fails(self):
        failed, out = self._run(
            strict=False, produced_now={A_RETIRED_PATH}, retired=set()
        )
        self.assertTrue(failed)
        self.assertIn("reintroduced", out)

    def test_uncovered_deletion_fails_and_names_the_fix(self):
        failed, out = self._run(
            strict=False,
            produced_now=set(),
            retired={"scripts/brand-new-retirement.py"},
        )
        self.assertTrue(failed)
        self.assertIn("retired_paths.py update", out)

    def test_covered_state_passes(self):
        failed, _ = self._run(strict=False, produced_now=set(), retired=set())
        self.assertFalse(failed)

    def test_tagless_checkout_fails_only_under_strict(self):
        failed, out = self._run(
            strict=True,
            produced_now=set(),
            retired=set(),
            describe_rc=GIT_DESCRIBE_NO_TAG,
        )
        self.assertTrue(failed)
        self.assertIn("fetch-depth", out)
        failed, out = self._run(
            strict=False,
            produced_now=set(),
            retired=set(),
            describe_rc=GIT_DESCRIBE_NO_TAG,
        )
        self.assertFalse(failed)
        self.assertIn("not checked", out)


class UpgradeFloorCheck(unittest.TestCase):
    """The floor stays where the promise put it, and carries its tag's date."""

    LAST_PROMISED_DAY = date(2027, 6, 30)
    DAY_AFTER = date(2027, 7, 1)
    PROMISED = sync.upgrade_floor.Floor(date(2026, 8, 1), "v0.2.0")
    LATER = sync.upgrade_floor.Floor(date(2026, 11, 26), "v0.5.0")

    def test_the_promised_floor_passes_on_any_date(self):
        self.assertIsNone(sync.floor_problem(self.PROMISED, self.LAST_PROMISED_DAY))
        self.assertIsNone(sync.floor_problem(self.PROMISED, self.DAY_AFTER))

    def test_a_later_floor_waits_for_the_promised_date(self):
        problem = sync.floor_problem(self.LATER, self.LAST_PROMISED_DAY)
        self.assertIn("until 2027-06-30", problem or "")
        self.assertIsNone(sync.floor_problem(self.LATER, self.DAY_AFTER))

    def test_a_floor_younger_than_six_months_fails(self):
        young = sync.upgrade_floor.Floor(date(2027, 3, 1), "v0.9.0")
        problem = sync.floor_problem(young, self.DAY_AFTER)
        self.assertIn("six months", problem or "")

    def _run(self, strict, date_lines):
        with (
            mock.patch.object(sync, "_git_lines", return_value=date_lines),
        ):
            return run_check(sync.check_upgrade_floor, strict=strict)

    def test_the_shipped_floor_passes_against_its_own_tag(self):
        tagged = (ROOT / "UPGRADE-FLOOR").read_text(encoding="utf-8").split()[0]
        failed, _ = self._run(False, [tagged])
        self.assertFalse(failed)

    def test_a_floor_that_names_another_date_fails(self):
        failed, out = self._run(False, ["1999-01-01"])
        self.assertTrue(failed)
        self.assertIn("UPGRADE-FLOOR dates", out)

    def test_a_tagless_checkout_fails_only_under_strict(self):
        failed, out = self._run(True, None)
        self.assertTrue(failed)
        self.assertIn("fetch-depth", out)
        failed, out = self._run(False, None)
        self.assertFalse(failed)
        self.assertIn("not checked", out)


class ReleaseListCheck(unittest.TestCase):
    """The changelog's newest release section must be the stamped version and date."""

    def _run(self, text):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "CHANGELOG.md"
            if text is not None:
                path.write_text(text, encoding="utf-8")
            with (
                mock.patch.object(sync.changelog, "CHANGELOG", path),
            ):
                return run_check(sync.check_release_list)

    def _current_heading(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        date = (ROOT / "VERSION-DATE").read_text(encoding="utf-8").strip()
        return f"## [{version}] - {date}\n"

    def test_a_changelog_headed_by_the_current_release_passes(self):
        release = self._current_heading() + "\n- A change.\n\n**To upgrade:** run it.\n"
        failed, out = self._run("## [Unreleased]\n\n" + release)
        self.assertFalse(failed, out)

    def test_a_changelog_without_the_current_release_fails(self):
        failed, out = self._run("## [Unreleased]\n\n## [0.0.1] - 2026-01-01\n")
        self.assertTrue(failed)
        self.assertIn("release-version.sh stamps", out)

    def test_a_missing_changelog_fails(self):
        failed, out = self._run(None)
        self.assertTrue(failed)
        self.assertIn("CHANGELOG.md missing", out)


class AnchorHelpers(unittest.TestCase):
    """github_slug and heading_anchors feed the link-integrity anchor check."""

    def test_slug_strips_markdown_and_punctuation(self):
        self.assertEqual(
            text.github_slug("Risk-Proportional Roster (the review-plan)"),
            "risk-proportional-roster-the-review-plan",
        )
        self.assertEqual(text.github_slug("`code` in a Heading!"), "code-in-a-heading")
        self.assertEqual(text.github_slug("[Linked](x.md) Title"), "linked-title")

    def test_duplicate_headings_get_github_suffixes(self):
        sample = "## Setup\n\ntext\n\n## Setup\n"
        self.assertEqual(text.heading_anchors(sample), {"setup", "setup-1"})

    def test_fenced_headings_are_skipped_and_anchor_ids_are_collected(self):
        sample = '# Real\n\n```\n# commented heading\n```\n\n<a id="pinned"></a>\n'
        self.assertEqual(text.heading_anchors(sample), {"real", "pinned"})


def _pod_dockerfile(
    ruff="'ruff==" + PYPROJECT_RUFF_PIN + "'",
    mypy="'mypy==2.3.0'",
    binaries=CONFINEMENT_BINARIES,
    extra_line="",
):
    return (
        f"RUN pip install {ruff} {mypy} 'bandit==1.9.4'\n"
        f"RUN apt-get install -y {' '.join(binaries)}\n" + extra_line
    )


POD_SANDBOX_OFF = (
    'SANDBOX_OFF = {"sandbox": {"enabled": False, "failIfUnavailable": False}}\n'
)
POD_SETTINGS_FETCH = 'SESSION_SETTINGS="$(config_py session-settings "$CONFIG")"\n'
POD_SETTINGS_PASS = 'SESSION_CMD+=("$SETTINGS_FLAG" "$SESSION_SETTINGS")\n'


def _pod_profiles(
    declaration=POD_SANDBOX_OFF,
    emitter_body="return dict(SANDBOX_OFF)",
    claude_flag="--settings",
    other_profile="",
):
    return (
        f"{declaration}"
        f"def claude_session_settings():\n    {emitter_body}\n"
        f'CLAUDE = Profile(settings_flag="{claude_flag}", '
        "session_settings=claude_session_settings)\n" + other_profile
    )


class PodToolchainPins(unittest.TestCase):
    """The pod Dockerfile's toolchain pins agree with the pyproject and stay ==-pinned."""

    def _run(self, root):
        import unittest.mock as mock

        with (
            mock.patch.object(suites, "ROOT", Path(root)),
        ):
            return run_check(suites.check_pod_toolchain_pins, strict=True)

    def _write(self, root, dockerfile=None):
        pod = Path(root) / "tools/agent-dev"
        pod.mkdir(parents=True)
        (pod / "Dockerfile").write_text(
            dockerfile if dockerfile is not None else _pod_dockerfile(),
            encoding="utf-8",
        )
        (pod / "agent-dev").write_text(
            POD_SETTINGS_FETCH + POD_SETTINGS_PASS, encoding="utf-8"
        )
        (pod / "agent_dev_profiles.py").write_text(_pod_profiles(), encoding="utf-8")
        (Path(root) / "pyproject.toml").write_text(
            f'[tool.ruff]\nrequired-version = "{PYPROJECT_RUFF_PIN}"\n',
            encoding="utf-8",
        )
        # The workflow mirrors the image's pins, so a test that drifts the
        # image against pyproject still exercises that comparison alone.
        image = (pod / "Dockerfile").read_text(encoding="utf-8")
        pins = re.findall(r"'(ruff|mypy|bandit)==([0-9][0-9.]*)'", image)
        workflow = Path(root) / ".github/workflows"
        workflow.mkdir(parents=True)
        (workflow / "checks.yml").write_text(
            "".join(f'pipx install "{tool}=={version}"\n' for tool, version in pins),
            encoding="utf-8",
        )

    def test_matching_synthetic_pins_pass(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            failed, err = self._run(root)
            self.assertFalse(failed, err)

    def test_a_ruff_pin_off_the_pyproject_version_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root, _pod_dockerfile(ruff=f"'ruff=={MISMATCHED_RUFF_PIN}'"))
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("required-version", err)

    def test_an_unpinned_mypy_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root, _pod_dockerfile(mypy="mypy"))
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("==-pin mypy", err)

    def test_a_dropped_sandbox_override_fails(self):
        # bubblewrap cannot create a user namespace under the default seccomp
        # profile, so dropping the override would revive a startup refusal.
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent-dev").write_text("SESSION_CMD=(claude)\n", encoding="utf-8")
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_launcher_that_passes_a_settings_value_it_did_not_fetch_fails(self):
        # The pass-through alone proves nothing: a literal in the variable
        # would keep the argv shape and drop the declaration.
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent-dev").write_text(
                "SESSION_SETTINGS='{}'\n" + POD_SETTINGS_PASS, encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_launcher_that_fetches_the_settings_and_never_passes_them_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent-dev").write_text(
                POD_SETTINGS_FETCH + "SESSION_CMD=(claude)\n", encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_launcher_whose_settings_lines_are_commented_out_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent-dev").write_text(
                f"# {POD_SETTINGS_FETCH}  # {POD_SETTINGS_PASS}", encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_profile_module_without_the_sandbox_declaration_fails(self):
        # The launcher passes the module's document through, so the
        # declaration is pinned where it is written, not where it is sent.
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent_dev_profiles.py").write_text(
                _pod_profiles(declaration="SANDBOX_OFF = {}\n"), encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_claude_profile_that_stops_delivering_by_settings_flag_fails(self):
        # The document reaches the session only if the profile names the flag.
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent_dev_profiles.py").write_text(
                _pod_profiles(claude_flag=""), encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_settings_flag_on_another_tools_profile_does_not_stand_in_for_claudes(
        self,
    ):
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent_dev_profiles.py").write_text(
                _pod_profiles(
                    claude_flag="",
                    other_profile='OPENCODE = Profile(settings_flag="--settings")\n',
                ),
                encoding="utf-8",
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_claude_emitter_that_ignores_the_declaration_fails(self):
        with tempfile.TemporaryDirectory() as root:
            self._write(root)
            pod = Path(root) / "tools/agent-dev"
            (pod / "agent_dev_profiles.py").write_text(
                _pod_profiles(emitter_body="return {}"), encoding="utf-8"
            )
            failed, err = self._run(root)
            self.assertTrue(failed)
            self.assertIn("sandbox-off --settings injection", err)

    def test_a_dropped_confinement_binary_fails(self):
        for binary in CONFINEMENT_BINARIES:
            with self.subTest(binary=binary), tempfile.TemporaryDirectory() as root:
                kept = [b for b in CONFINEMENT_BINARIES if b != binary]
                self._write(root, _pod_dockerfile(binaries=kept))
                failed, err = self._run(root)
                self.assertTrue(failed, binary)
                self.assertIn(binary, err)

    def test_an_install_piped_into_a_shell_fails(self):
        for tail in ("| bash", "| sudo bash", "|/bin/sh", "| env zsh", "| dash"):
            with self.subTest(tail=tail), tempfile.TemporaryDirectory() as root:
                curl = f"RUN curl -fsSL https://example.com/install.sh {tail}\n"
                self._write(root, _pod_dockerfile(extra_line=curl))
                failed, err = self._run(root)
                self.assertTrue(failed, tail)
                self.assertIn("pipes into a shell", err)


class ShippedProseGates(unittest.TestCase):
    def _run(self, check, layer_text, suffix=".md"):
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as td:
            layer = Path(td) / "core"
            skill = layer / ".claude" / "skills" / "one"
            skill.mkdir(parents=True)
            (skill / f"SKILL{suffix}").write_text(layer_text, encoding="utf-8")
            with (
                mock.patch.object(sync, "LAYERS", (layer,)),
            ):
                return run_check(check)

    def test_clean_prose_passes_both_gates(self):
        text = "---\ntoolCallBudget: 12\n---\nRead docs/adr/ before writing. The placeholder is REQ-XX-001.\n"
        self.assertFalse(self._run(sync.check_prose_self_containment, text)[0])
        self.assertFalse(self._run(sync.check_runtime_number_free_prose, text)[0])

    def test_a_dated_decision_record_citation_fails(self):
        failed, err = self._run(
            sync.check_prose_self_containment,
            "See docs/adr/2026-07-02-tiered-maintainer-workflow.md.\n",
        )
        self.assertTrue(failed)
        self.assertIn("decision record", err)

    def test_a_concrete_requirement_id_fails(self):
        failed, err = self._run(
            sync.check_prose_self_containment, "Implements REQ-AUTH-002.\n"
        )
        self.assertTrue(failed)
        self.assertIn("requirement id", err)

    def test_the_schema_placeholder_and_a_write_scope_path_pass(self):
        text = '{"pattern": "docs/adr/2026-01-01-...md"}'
        self.assertFalse(
            self._run(sync.check_prose_self_containment, text, suffix=".json")[0]
        )

    def test_a_numeric_budget_outside_frontmatter_fails(self):
        failed, err = self._run(
            sync.check_runtime_number_free_prose,
            "---\nname: x\n---\nStop after 40 tool calls.\n",
        )
        self.assertTrue(failed)
        self.assertIn("runtime number", err)

    def test_enforcer_tactic_lines_are_checklist_lines_without_a_citation(self):
        text = (
            "- [ ] `@Service` for stateless services\n"
            "- [ ] `@Entity` only where the Brief's § Language Realization says\n"
            "- [ ] Aggregates are the consistency boundary\n"
            "- [ ] Early returns for edge cases\n"
            "A `@Service` named in prose is not a checklist line.\n"
        )
        self.assertEqual(
            sync.enforcer_tactic_lines(text),
            [
                "- [ ] `@Service` for stateless services",
                "- [ ] Aggregates are the consistency boundary",
            ],
        )

    def test_enforcer_tactic_annotation_match_is_case_sensitive(self):
        text = (
            "- [ ] Javadoc carries no `@param` tag restating the signature\n"
            "- [ ] Contact `owner@example.com` on a failure\n"
            "- [ ] `@Repository` per aggregate root\n"
        )
        self.assertEqual(
            sync.enforcer_tactic_lines(text), ["- [ ] `@Repository` per aggregate root"]
        )

    def test_section_body_reads_back_what_init_realizes_across_a_fenced_heading(self):
        init_mod = load("init_for_pin", "init.py")
        body = "Rows.\n\n```text\n## not a heading\n```\n\nMore rows.\n"
        template = "# T\n\n## Language Realization\n\n<!-- slot -->\n\n## Naming\n\nn\n"
        realized = init_mod.realize(template, body)
        self.assertEqual(
            sync._section_body(realized, "## Language Realization"), body.strip("\n")
        )
        self.assertEqual(init_mod.realize(realized, body), realized)

    def test_pinned_multiset_reports_each_side_of_a_divergence(self):
        with tempfile.TemporaryDirectory() as td:
            expected = Path(td) / "x.expected"
            expected.write_text("# header\n\nkept\ngone\n", encoding="utf-8")
            live = sync.Counter({"kept": 1, "new": 1})
            self.assertEqual(
                sync._pinned_multiset_problems(
                    expected, sync.Counter({"kept": 1, "gone": 1}), "s", "f"
                ),
                [],
            )
            (problem,) = sync._pinned_multiset_problems(expected, live, "s", "Fix it")
            self.assertIn("    - gone\n    + new\nFix it", problem)
            self.assertIn(
                "missing",
                sync._pinned_multiset_problems(Path(td) / "none", live, "s", "f")[0],
            )


class SampleBriefDelta(unittest.TestCase):
    """The principle briefs of one sample against the templates an install fills."""

    TEMPLATE = (
        "<!-- harness: {{HARNESS_DATE}} -->\n# T\n\nA shared rule.\n\n"
        "## Language Realization\n\n<!-- slot -->\n\n## Checklist\n\nc\n"
    )
    INSTALLED = TEMPLATE.replace("{{HARNESS_DATE}}", "2026-01-01").replace(
        "<!-- slot -->", "The stack's own rule."
    )

    def delta_of(self, sample):
        """Return the delta when one sample carries this text as each of its principle briefs."""
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        core = root / "harness/core" / sync.TEMPLATES_REL
        stack = root / "harness/stacks/go" / sync.TEMPLATES_REL
        docs = root / "samples/go/docs"
        for folder in (core, stack, docs):
            folder.mkdir(parents=True)
        for name in sync.PRINCIPLE_BRIEFS:
            (core / name).write_text(self.TEMPLATE, encoding="utf-8")
            fragment = name.removesuffix(".md") + sync.REALIZATION_SUFFIX
            (stack / fragment).write_text("The stack's own rule.\n", encoding="utf-8")
            (docs / name).write_text(sample, encoding="utf-8")
        with (
            mock.patch.object(sync, "ROOT", root),
            mock.patch.object(sync, "HERE", root / "harness"),
            mock.patch.object(sync, "STACKS", ("go",)),
            mock.patch.object(sync, "FRAGMENT_CARRIERS", ()),
        ):
            return sync._sample_brief_delta()

    def test_a_sample_that_equals_a_fresh_install_has_no_delta(self):
        self.assertEqual(self.delta_of(self.INSTALLED), {})

    def test_a_rule_the_sample_lacks_and_one_it_adds_are_both_named(self):
        drifted = self.INSTALLED.replace("A shared rule.", "An older rule.")

        self.assertEqual(
            self.delta_of(drifted),
            {
                f"samples/go/docs/{name}: {line}": 1
                for name in sync.PRINCIPLE_BRIEFS
                for line in ("-A shared rule.", "+An older rule.")
            },
        )


if __name__ == "__main__":
    unittest.main()
