#!/usr/bin/env python3
"""Pin the materialize contract: roster parity, extras, layout gating, channel slivers, verify, and the plan."""

import contextlib
import importlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

from _loader import ROOT, load

_SCRIPT = ROOT / "materialize.py"

materialize = load("materialize", "materialize.py")
doctor = load("doctor", "core/scripts/agent-team/doctor.py")
refresh_chapters = load("refresh_chapters", "rules-file/refresh-chapters.py")
registry = load("registry", "registry.py")

ANY_CONTENT = "x\n"
COPY_LAYOUT = '[harness]\nchannel = "copy"\n'
MARKETPLACE_LAYOUT = (
    '[harness]\nchannel = "marketplace"\nspec_version = "0.1.0"\n'
    'tools = ["claude", "copilot"]\nextensions = []\n'
)
COPILOT_LAYOUT = COPY_LAYOUT + 'tools = ["claude", "copilot"]\n'
KEYLESS_LAYOUT = (
    "# project rules\n"
    'test_name_pattern = "^Test"\n'
    "\n"
    "[harness]\n"
    "# which channel\n"
    'channel = "copy"\n'
    'spec_version = "0.2.0"\n'
    "extensions = []\n"
    "\n"
    "[gate]\n"
    'command = "make ci"\n'
)
A_DECLARED_LAYOUT = COPY_LAYOUT + 'tools = ["claude", "opencode"]\n'
UNPLACEABLE_HARNESS_TABLES = (
    'harness = { channel = "copy" }\n',
    'harness.channel = "copy"\n',
)
NO_HARNESS_LAYOUT = 'test_name_pattern = "^Test"\n'
DUPLICATE_KEY_LAYOUT = '[harness]\nchannel = "marketplace"\nchannel = "copy"\n'
TYPO_CHANNEL = "marketplce"
UNKNOWN_TOOL = "copilott"
SLUGS_OUTSIDE_REGISTRY = ("java", "", "..", "../core", "/etc")
RETIRED_NOTE = "  [retired — harness/retired-paths.txt]"
A_RETIRED_ENGINE = "scripts/accounting.py"
# Every released router names the ledger path.
A_FORMER_ROUTER = 'LOG = ".scratch/handoff.jsonl"\n'
A_PROJECTS_OWN_SCRIPT = "print('the project wrote this')\n"
A_RETIRED_SKILL = ".claude/skills/ship/SKILL.md"
A_RETIRED_SKILL_IN_THE_HOME = ".agents/skills/ship/SKILL.md"
A_RETIRED_DIRECTORY = ".former-tool/"
A_SHIPPED_AGENT = ".claude/agents/README.md"
DECLARATIONS_OF_A_SHIPPED_PATH = (
    A_SHIPPED_AGENT,
    ".agents/skills/tdd-workflow",
    ".claude/skills/tdd-workflow/",
    f"./{A_SHIPPED_AGENT}",
    A_SHIPPED_AGENT.replace("/", "//", 1),
    A_SHIPPED_AGENT.upper(),
)
NO_SUITE_LINE = "verify: this channel installs no test suite, so none ran\n"
AN_OWN_CHAPTER = "## Writing Standards\n\nHouse rule: tabs only.\n"
A_STAMP_BELOW_THE_FLOOR = "<!-- harness: 2026-01-01 -->\n# Rules\n"
INSTALLED_SPEC_VERSION = "0.9.9"
STALE_SPEC_VERSION = "0.1.0"
TOOL_SURFACES = (
    ".claude/skills",
    ".claude/agents",
    ".claude/hooks",
    ".github/agents",
    ".opencode/agents",
    ".vibe/agents",
    ".codex/agents",
)
ENGINE_SLIVER = (
    "scripts/agent-team/handoff.py",
    "scripts/agent-team/doctor.py",
    "scripts/agent-team/doctor-expectations.toml",
    "schemas/scratch/prd-entry.schema.json",
    ".claude/templates/escalations.md",
)
A_PASSING_SUITE = (
    "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n"
    "        pass\n"
)
A_FAILING_SUITE = (
    "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_bad(self):\n"
    "        self.fail('boom')\n"
)
A_PASSING_HOOK_SUITE = "import sys\n\nsys.exit(0)\n"
AN_ALL_SKIPPED_SUITE = (
    "import unittest\n\n\ndef setUpModule():\n"
    '    raise unittest.SkipTest("channel")\n\n\n'
    "class T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
)
AN_EXTENSION_SKILL = ".claude/skills/perf-review"
AN_EXTENSION_AGENT = ".claude/agents/perf-reviewer.md"


def run_script(*argv):
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *argv],
        capture_output=True,
        text=True,
        check=False,
    )


def run_materialize(stack, target):
    # --no-verify keeps these tests fast; VerifyRuntime covers the suite run.
    result = run_script(stack, str(target), "--no-verify")
    if result.returncode != 0:
        raise AssertionError(f"materialize failed: {result.stderr}")
    return result.stdout


def extras_of(stdout):
    """Return the extras block of a materialize run, one path per line."""
    m = re.search(
        r"^--- extras: .*? ---\n(.*?)^--- end extras ---$",
        stdout,
        re.DOTALL | re.MULTILINE,
    )
    return [line for line in (m.group(1).splitlines() if m else []) if line]


def a_target(case, layout=None):
    holder = tempfile.TemporaryDirectory()
    case.addCleanup(holder.cleanup)
    target = Path(holder.name)
    if layout is not None:
        (target / "scripts").mkdir()
        (target / "scripts/layout.toml").write_text(layout, encoding="utf-8")
    return target


def plant(target, rel, content=ANY_CONTENT):
    path = target / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def is_suite_file(rel):
    path = PurePosixPath(rel)
    return "tests" in path.parts[:-1] or path.name.startswith("test_")


def assert_crlf_throughout(case, path):
    held = path.read_bytes()
    case.assertEqual(held.count(b"\n"), held.count(b"\r\n"), held)


class RosterParity(unittest.TestCase):
    def test_extras_scan_roots_derive_from_doctor_runtime_paths(self):
        dirs = materialize.runtime_dirs()
        expected = [p for p in doctor.RUNTIME_PATHS if "." not in p.rsplit("/", 1)[-1]]
        self.assertEqual(dirs, expected)
        self.assertIn(".claude/skills", dirs)
        self.assertIn("schemas/scratch", dirs)
        self.assertIn("scripts/agent-team", dirs)

    def test_gitignore_runtime_matches_doctor_runtime_paths(self):
        template = (ROOT / "init/core/gitignore-runtime.txt").read_text(
            encoding="utf-8"
        )
        # The lines above the runtime section are the ledger and local files.
        runtime = template.split("\n# Harness runtime", 1)[1].split("\n", 1)[1]
        gi_paths = sorted(
            line.removesuffix("/*").removesuffix("/")
            for line in runtime.splitlines()
            if line and not line.startswith("#")
        )
        self.assertEqual(gi_paths, sorted(set(doctor.RUNTIME_PATHS)))

    def test_every_shipped_script_sits_under_the_engine_folder(self):
        # The doctor's roster and the ignore block name the folder alone.
        outside = [
            f.relative_to(ROOT).as_posix()
            for scripts_dir in [
                ROOT / "core/scripts",
                *(ROOT / "stacks").glob("*/scripts"),
            ]
            for f in scripts_dir.rglob("*")
            if f.is_file()
            and "__pycache__" not in f.parts
            and f.relative_to(scripts_dir).parts[0] != "agent-team"
        ]
        self.assertEqual(outside, [])
        self.assertIn("scripts/agent-team", doctor.RUNTIME_PATHS)

    def test_tool_registry_surfaces_covered_by_doctor_runtime_paths(self):
        for tool, row in registry.TOOLS.items():
            self.assertIn(row["agents_dir"], doctor.RUNTIME_PATHS, tool)
            for surface in row["surfaces"]:
                prefix = surface.rstrip("/")
                self.assertTrue(
                    any(
                        p == prefix or p.startswith(prefix + "/")
                        for p in doctor.RUNTIME_PATHS
                    ),
                    f"{tool}: {surface}",
                )

    def test_the_doctor_tool_roster_matches_the_registry(self):
        # The doctor ships to consumers and cannot import the registry.
        manifest = tomllib.loads(
            (ROOT / "core/scripts/agent-team/doctor-expectations.toml").read_text(
                encoding="utf-8"
            )
        )
        expected = {
            tool: f"{row['agents_dir']}/{{name}}{row['suffix']}"
            for tool, row in registry.TOOLS.items()
        }
        self.assertEqual(manifest["reviewers"]["tool_dirs"], expected)

    def test_the_marketplace_double_load_scan_covers_every_agents_dir(self):
        for tool, row in registry.TOOLS.items():
            self.assertIn(row["agents_dir"], doctor.MARKETPLACE_PLUGIN_PATHS, tool)

    def test_the_grading_planner_treats_every_tool_root_as_runtime(self):
        with mock.patch.object(
            sys, "path", [str(ROOT / "core/scripts/agent-team"), *sys.path]
        ):
            planner = importlib.import_module("grading.planner")
        for tool, row in registry.TOOLS.items():
            tool_root = row["agents_dir"].split("/", 1)[0] + "/"
            self.assertIn(tool_root, planner.RUNTIME_PREFIXES, tool)

    def test_doctor_required_chapters_match_managed_chapters_headings(self):
        source = (ROOT / "rules-file/managed-chapters.md").read_text(encoding="utf-8")
        headings = refresh_chapters.chapter_titles(source.splitlines())
        self.assertEqual(sorted(set(headings)), sorted(set(doctor.REQUIRED_CHAPTERS)))


class ExtrasDetection(unittest.TestCase):
    def test_planted_extras_are_reported_and_project_owned_files_are_not(self):
        target = a_target(self)
        run_materialize("go", target)
        self.assertEqual(extras_of(run_materialize("go", target)), [])

        extras = (
            ".agents/skills/tdd-workflow/STALE.md",
            ".agents/skills/custom-x/SKILL.md",
            "scripts/agent-team/retired-engine.py",
        )
        project_owned = (
            "scripts/layout.toml",
            "scripts/backlog.sh",
            "scripts/stack.sh",
            "scripts/my-own-tool.py",
        )
        for rel in extras:
            plant(target, rel)
        plant(target, "scripts/layout.toml", COPY_LAYOUT)
        plant(target, "scripts/backlog.sh")
        plant(target, "scripts/stack.sh")
        plant(target, "scripts/my-own-tool.py")

        reported = extras_of(run_materialize("go", target))
        for rel in extras:
            self.assertIn(rel, reported)
        for rel in project_owned:
            self.assertNotIn(rel, reported)

    def test_manifest_covered_extra_is_annotated_retired(self):
        # The project is on the former layout: the engines sat in scripts/.
        target = a_target(self)
        plant(target, materialize.FORMER_ROUTER, A_FORMER_ROUTER)
        plant(target, A_RETIRED_ENGINE)
        plant(target, A_RETIRED_SKILL)
        plant(target, "scripts/my-own-tool.py")
        reported = extras_of(run_materialize("go", target))
        self.assertIn(A_RETIRED_ENGINE + RETIRED_NOTE, reported)
        self.assertNotIn("scripts/my-own-tool.py", reported)
        # A retired skill of an older install is the harness's own leftover:
        # the move of the skills drops it and carries it nowhere.
        for folder in (".claude/skills", ".agents/skills"):
            self.assertFalse((target / folder / "ship").exists(), folder)

    def test_a_retired_name_without_the_former_router_is_the_projects(self):
        # scripts/ holds the project's own files, and one of them may carry
        # a name the harness once used.
        target = a_target(self)
        plant(target, A_RETIRED_ENGINE)
        reported = extras_of(run_materialize("go", target))
        self.assertNotIn(A_RETIRED_ENGINE + RETIRED_NOTE, reported)

    def test_an_install_stopped_after_its_copy_is_still_on_the_former_layout(self):
        target = a_target(self)
        plant(target, materialize.FORMER_ROUTER, A_FORMER_ROUTER)
        (target / materialize.ENGINE_DIR).mkdir(parents=True)
        self.assertTrue(materialize.on_former_layout(target))

    def test_a_projects_own_router_name_marks_no_former_layout(self):
        target = a_target(self)
        plant(target, materialize.FORMER_ROUTER, A_PROJECTS_OWN_SCRIPT)
        self.assertFalse(materialize.on_former_layout(target))

    def test_a_retired_skill_in_the_home_is_annotated_retired(self):
        self.assertEqual(
            materialize._extra_line(A_RETIRED_SKILL_IN_THE_HOME, [A_RETIRED_SKILL]),
            A_RETIRED_SKILL_IN_THE_HOME + RETIRED_NOTE,
        )

    def test_claude_codes_copy_of_a_retired_skill_is_left_to_the_home(self):
        target = a_target(self)
        plant(target, A_RETIRED_SKILL)
        plant(target, A_RETIRED_SKILL_IN_THE_HOME)

        present = materialize.scan_present(target, [], former_layout=False)

        self.assertNotIn(A_RETIRED_SKILL, present)

    def test_a_retired_directory_outside_the_runtime_dirs_is_reported(self):
        # A retired tool surface is no runtime dir any more, so the extras
        # scan must walk it from the manifest or the leftover tree persists.
        target = a_target(self)
        leftovers = {
            f"{A_RETIRED_DIRECTORY}agents/x.md",
            f"{A_RETIRED_DIRECTORY}config.json",
        }
        for rel in leftovers:
            plant(target, rel)
        with mock.patch.object(
            materialize, "read_manifest", return_value=[A_RETIRED_DIRECTORY]
        ):
            present = materialize.scan_present(target, [], former_layout=False)
        self.assertEqual(present, leftovers)

    def test_generic_stack_owns_its_stack_sh(self):
        target = a_target(self)
        run_materialize("generic", target)
        plant(target, "scripts/stack.sh")
        self.assertNotIn(
            "scripts/stack.sh", extras_of(run_materialize("generic", target))
        )


class UpgradeWindow(unittest.TestCase):
    def test_an_install_below_the_floor_stops_before_the_first_write(self):
        target = a_target(self)
        plant(target, "AGENTS.md", A_STAMP_BELOW_THE_FLOOR)
        result = run_script("go", str(target), "--no-verify")
        self.assertEqual(result.returncode, 3)
        self.assertIn("materialize: AGENTS.md records", result.stderr)
        self.assertIn("--fresh", result.stderr)
        self.assertEqual(sorted(p.name for p in target.iterdir()), ["AGENTS.md"])
        self.assertEqual(
            (target / "AGENTS.md").read_text(encoding="utf-8"),
            A_STAMP_BELOW_THE_FLOOR,
        )

    def test_the_plan_of_an_install_below_the_floor_stops_as_well(self):
        target = a_target(self)
        plant(target, "AGENTS.md", A_STAMP_BELOW_THE_FLOOR)
        result = run_script("go", str(target), "--dry-run")
        self.assertEqual(result.returncode, 3)

    def test_fresh_installs_over_it_and_stamps_the_release_date(self):
        target = a_target(self)
        plant(target, "AGENTS.md", A_STAMP_BELOW_THE_FLOOR)
        result = run_script("go", str(target), "--no-verify", "--fresh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / registry.ENGINE_DIR / "handoff.py").is_file())
        release_date = (ROOT / "VERSION-DATE").read_text(encoding="utf-8").strip()
        self.assertTrue(
            (target / "AGENTS.md")
            .read_text(encoding="utf-8")
            .startswith(f"<!-- harness: {release_date} -->")
        )

    def test_an_upgrade_inside_the_window_needs_no_flag(self):
        target = a_target(self)
        plant(target, "AGENTS.md", A_STAMP_BELOW_THE_FLOOR)
        run_script("go", str(target), "--no-verify", "--fresh")
        run_materialize("go", target)


class LayoutParsing(unittest.TestCase):
    def test_unparseable_layout_fails_loud_and_installs_nothing(self):
        target = a_target(self, DUPLICATE_KEY_LAYOUT)
        result = run_script("go", str(target))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("scripts/layout.toml is not valid TOML", result.stderr)
        self.assertFalse((target / ".claude/skills").exists())

    def test_unknown_stack_fails_loud_and_installs_nothing(self):
        # The empty, "..", and absolute slugs are the pathlib traps: an
        # is_dir() guard would pass while the install copied core alone.
        for slug in SLUGS_OUTSIDE_REGISTRY:
            with self.subTest(slug=slug):
                target = a_target(self, COPY_LAYOUT)
                result = run_script(slug, str(target))
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("unknown stack", result.stderr)
                self.assertIn("java-spring-boot", result.stderr)
                self.assertFalse((target / ".claude").exists())

    def test_invalid_channel_value_fails_loud_and_installs_nothing(self):
        # A typo'd channel would install the full runtime into a marketplace
        # project; the doctor flags the enum only after the damaging install.
        target = a_target(self, f'[harness]\nchannel = "{TYPO_CHANNEL}"\n')
        result = run_script("go", str(target))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(TYPO_CHANNEL, result.stderr)
        self.assertFalse((target / ".claude/skills").exists())


class HostileNames(unittest.TestCase):
    """A folder name is the file system's text: it reaches a line as plain text."""

    A_FOLDER_NAME = "pro\x1b[31mject\u202e\nfake: a line of its own"

    def a_project(self, layout):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        target = Path(holder.name) / self.A_FOLDER_NAME
        (target / "scripts").mkdir(parents=True)
        (target / "scripts/layout.toml").write_text(layout, encoding="utf-8")
        return target

    def assert_plain(self, result):
        for stream in (result.stdout, result.stderr):
            self.assertNotIn("\x1b", stream)
            self.assertNotIn("\u202e", stream)
            self.assertNotIn("\nfake: a line of its own", stream)

    def test_an_install_and_its_preview_print_the_folder_as_plain_text(self):
        target = self.a_project(COPY_LAYOUT)
        for flags in (("--dry-run",), ("--no-verify",)):
            with self.subTest(flags=flags):
                result = run_script("generic", str(target), *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("pro[31mjectfake: a line of its own", result.stdout)
                self.assert_plain(result)

    def test_a_refusal_prints_the_folder_as_plain_text(self):
        target = self.a_project(COPY_LAYOUT + f'tools = ["{UNKNOWN_TOOL}"]\n')
        result = run_script("generic", str(target))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(UNKNOWN_TOOL, result.stderr)
        self.assert_plain(result)

    def test_a_folder_that_does_not_exist_is_named_as_plain_text(self):
        result = run_script("generic", f"/nowhere/{self.A_FOLDER_NAME}")
        self.assertNotEqual(result.returncode, 0)
        self.assert_plain(result)

    def test_the_record_verbs_print_the_folder_as_plain_text(self):
        target = self.a_project(COPY_LAYOUT)
        for verb in (
            ("record-extension", str(target), "docs/absent.md"),
            ("record-tools", str(target), "--show"),
            ("record-suites", str(target), "committed", "--show"),
        ):
            with self.subTest(verb=verb[0]):
                result = run_script(*verb)
                self.assertIn(
                    "pro[31mjectfake: a line of its own",
                    result.stdout + result.stderr,
                )
                self.assert_plain(result)

    def test_a_failing_suites_lines_keep_their_tabs(self):
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            materialize.report("verify: a\tb\x1b[31m\n  next\tline")
        self.assertEqual(stderr.getvalue(), "verify: a\tb[31m\n  next\tline\n")


class UndeclaredTools(unittest.TestCase):
    """No optional tool is pre-selected, and a missing tools list is written only on request."""

    def layout(self, target):
        return (target / "scripts/layout.toml").read_text(encoding="utf-8")

    def test_a_bare_target_gets_the_claude_surface_alone(self):
        target = a_target(self)
        self.assertIn("tools=claude:", run_materialize("go", target))
        self.assertTrue((target / ".claude/agents").is_dir())
        for surface in (".github/agents", ".opencode/agents", ".vibe/agents"):
            self.assertFalse((target / surface).exists(), surface)

    def test_a_missing_list_gets_the_surfaces_on_disk_claude_first(self):
        target = a_target(self, KEYLESS_LAYOUT)
        (target / ".vibe/agents").mkdir(parents=True)
        (target / ".github/agents").mkdir(parents=True)
        result = run_script("record-tools", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        added = 'tools = ["claude", "copilot", "vibe"]\n'
        self.assertEqual(
            self.layout(target),
            KEYLESS_LAYOUT.replace(
                'spec_version = "0.2.0"\n', 'spec_version = "0.2.0"\n' + added
            ),
        )
        self.assertEqual(
            registry.read_harness_layout(target).tools, ["claude", "copilot", "vibe"]
        )

    def test_show_prints_the_line_and_writes_nothing(self):
        target = a_target(self, KEYLESS_LAYOUT)
        result = run_script("record-tools", str(target), "--show")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("would add", result.stdout)
        self.assertIn('tools = ["claude"]', result.stdout)
        self.assertEqual(self.layout(target), KEYLESS_LAYOUT)

    def test_a_crlf_layout_keeps_its_line_endings_byte_for_byte(self):
        crlf = KEYLESS_LAYOUT.replace("\n", "\r\n").encode()
        target = a_target(self)
        (target / "scripts").mkdir()
        (target / "scripts/layout.toml").write_bytes(crlf)
        result = run_script("record-tools", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        anchor = b'spec_version = "0.2.0"\r\n'
        self.assertEqual(
            (target / "scripts/layout.toml").read_bytes(),
            crlf.replace(anchor, anchor + b'tools = ["claude"]\r\n'),
        )

    def test_an_indented_or_spaced_header_takes_the_line(self):
        for header in ("  [harness]", "[ harness ]"):
            with self.subTest(header=header):
                target = a_target(self, f'{header}\nchannel = "copy"\n')
                result = run_script("record-tools", str(target))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(registry.read_harness_layout(target).tools, ["claude"])

    def test_a_table_with_no_header_line_fails_naming_the_line_to_add(self):
        for layout in UNPLACEABLE_HARNESS_TABLES:
            with self.subTest(layout=layout):
                target = a_target(self, layout)
                result = run_script("record-tools", str(target))
                self.assertEqual(result.returncode, 1)
                self.assertIn('Add `tools = ["claude"]`', result.stderr)
                self.assertIn("by hand", result.stderr)
                self.assertEqual(self.layout(target), layout)

    def test_show_says_the_list_is_detected_from_directories(self):
        target = a_target(self, KEYLESS_LAYOUT)
        (target / ".github/agents").mkdir(parents=True)
        result = run_script("record-tools", str(target), "--show")
        self.assertIn('tools = ["claude", "copilot"]', result.stdout)
        self.assertIn("detected from the agent directories present", result.stdout)

    def test_a_declared_list_is_never_rewritten(self):
        target = a_target(self, A_DECLARED_LAYOUT)
        (target / ".vibe/agents").mkdir(parents=True)
        result = run_script("record-tools", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already declared", result.stdout)
        self.assertEqual(self.layout(target), A_DECLARED_LAYOUT)

    def test_a_layout_without_a_harness_table_is_left_for_init(self):
        target = a_target(self, NO_HARNESS_LAYOUT)
        result = run_script("record-tools", str(target))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("left for /init", result.stdout)
        self.assertEqual(self.layout(target), NO_HARNESS_LAYOUT)

    def test_a_second_run_is_a_no_op(self):
        target = a_target(self, KEYLESS_LAYOUT)
        run_script("record-tools", str(target))
        written = self.layout(target)
        again = run_script("record-tools", str(target))
        self.assertIn("already declared", again.stdout)
        self.assertEqual(self.layout(target), written)

    def test_a_table_without_anchor_keys_takes_the_line_under_its_header(self):
        target = a_target(self, "[harness]\nextensions = []\n")
        run_script("record-tools", str(target))
        self.assertEqual(
            self.layout(target), '[harness]\ntools = ["claude"]\nextensions = []\n'
        )

    def test_a_missing_layout_fails_naming_init(self):
        result = run_script("record-tools", str(a_target(self)))
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "scripts/layout.toml does not exist, so nothing was written. Run /init first",
            result.stderr,
        )

    def test_an_unknown_flag_is_a_usage_error(self):
        result = run_script(
            "record-tools", str(a_target(self, KEYLESS_LAYOUT)), "--now"
        )
        self.assertEqual(result.returncode, 2)


class Suites(unittest.TestCase):
    """A copy-channel project says once what it does with the installed suites."""

    SUITE_LINES = (
        "scripts/agent-team/tests/",
        ".claude/hooks/test_*.py",
        ".vibe/hooks/test_*.py",
        ".codex/hooks/test_*.py",
    )

    def with_suites(self, mode):
        return KEYLESS_LAYOUT.replace(
            "extensions = []\n", f'extensions = []\nsuites = "{mode}"\n'
        )

    def gitignore(self, target):
        path = target / ".gitignore"
        return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []

    def test_an_undeclared_key_changes_nothing_and_names_the_verb(self):
        target = a_target(self, KEYLESS_LAYOUT)
        out = run_materialize("go", target)
        self.assertIn("suites: undeclared", out)
        self.assertIn("record-suites", out)
        self.assertTrue((target / "scripts/agent-team/tests").is_dir())
        self.assertFalse(set(self.SUITE_LINES) & set(self.gitignore(target)))

    def test_ignored_lays_the_suites_down_and_ignores_them(self):
        target = a_target(self, self.with_suites("ignored"))
        out = run_materialize("go", target)
        self.assertIn("suites: ignored (gitignore: 4 path(s) added)", out)
        self.assertTrue((target / "scripts/agent-team/tests").is_dir())
        self.assertLessEqual(set(self.SUITE_LINES), set(self.gitignore(target)))
        self.assertIn(
            "suites: ignored (gitignore: 0 path(s) added)",
            run_materialize("go", target),
        )

    def test_committed_writes_no_ignore_line(self):
        target = a_target(self, self.with_suites("committed"))
        self.assertIn("suites: committed", run_materialize("go", target))
        self.assertFalse(set(self.SUITE_LINES) & set(self.gitignore(target)))

    def test_another_channel_has_no_suites_line(self):
        layout = self.with_suites("ignored").replace('"copy"', '"manifest"')
        target = a_target(self, layout)
        self.assertNotIn("suites:", run_materialize("go", target))

    def test_an_unknown_value_stops_the_install(self):
        target = a_target(self, self.with_suites("sometimes"))
        result = run_script("go", str(target))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "suites 'sometimes' is not one of ignored, committed", result.stderr
        )
        self.assertFalse((target / ".claude/skills").exists())

    def test_record_suites_writes_the_missing_key_inside_the_table(self):
        target = a_target(self, KEYLESS_LAYOUT)
        shown = run_script("record-suites", str(target), "ignored", "--show")
        self.assertIn("would add", shown.stdout)
        self.assertEqual(
            (target / "scripts/layout.toml").read_text(encoding="utf-8"), KEYLESS_LAYOUT
        )
        result = run_script("record-suites", str(target), "ignored")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(registry.read_harness_layout(target).suites, "ignored")

    def test_record_suites_never_rewrites_a_declared_key(self):
        target = a_target(self, self.with_suites("committed"))
        result = run_script("record-suites", str(target), "ignored")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("already declared (committed)", result.stdout)
        self.assertEqual(registry.read_harness_layout(target).suites, "committed")

    def test_record_suites_refuses_a_value_outside_the_two(self):
        target = a_target(self, KEYLESS_LAYOUT)
        result = run_script("record-suites", str(target), "sometimes")
        self.assertEqual(result.returncode, materialize.USAGE_EXIT)


class MarketplaceChannel(unittest.TestCase):
    def test_marketplace_installs_the_engine_sliver_and_no_tool_surface(self):
        target = a_target(self, MARKETPLACE_LAYOUT)
        run_materialize("go", target)
        for surface in TOOL_SURFACES:
            files = (
                list((target / surface).rglob("*"))
                if (target / surface).is_dir()
                else []
            )
            self.assertEqual([f for f in files if f.is_file()], [], surface)
        for engine in ENGINE_SLIVER:
            self.assertTrue((target / engine).is_file(), engine)

    def test_an_install_without_a_suite_says_so_and_claims_no_pass(self):
        said = io.StringIO()

        with contextlib.redirect_stdout(said):
            failures = materialize.verify_runtime(a_target(self), [])

        self.assertEqual((failures, said.getvalue()), (0, NO_SUITE_LINE))

    def test_the_install_holds_no_file_of_a_test_suite(self):
        prefixes = materialize.excluded_prefixes(["claude"], "marketplace")

        created, _ = materialize.plan_install("go", a_target(self), prefixes)

        self.assertEqual([rel for rel in created if is_suite_file(rel)], [])


class DeclaredExtensions(unittest.TestCase):
    def test_a_release_that_ships_a_file_at_a_declared_extension_stops_unwritten(self):
        for declared in DECLARATIONS_OF_A_SHIPPED_PATH:
            with self.subTest(declared):
                target = a_target(self, COPY_LAYOUT + f'extensions = ["{declared}"]\n')
                request = materialize.parse_request(["", "go", str(target)])

                with self.assertRaises(materialize.MaterializeError) as stopped:
                    materialize.resolve_install(request)

                self.assertIn(
                    f"so nothing was installed: {declared}. ",
                    stopped.exception.message,
                )


class VibePathMove(unittest.TestCase):
    """The project's Vibe files follow the harness scripts to their new place."""

    FORMER = 'allowlist = ["python3 scripts/handoff.py", "make test"]\n# my own note\n'

    def test_a_former_path_moves_once_its_script_is_installed(self):
        target = a_target(self)
        plant(target, ".vibe/config.toml", self.FORMER)
        plant(target, "scripts/agent-team/handoff.py")
        self.assertIn(".vibe/config.toml", materialize.move_former_paths(target))
        self.assertEqual(
            (target / ".vibe/config.toml").read_text(encoding="utf-8"),
            self.FORMER.replace("scripts/handoff.py", "scripts/agent-team/handoff.py"),
        )
        self.assertIn("no change", materialize.move_former_paths(target))

    def test_a_former_path_stays_while_its_script_is_not_installed(self):
        target = a_target(self)
        plant(target, ".vibe/config.toml", self.FORMER)
        self.assertIn("no change", materialize.move_former_paths(target))
        self.assertEqual(
            (target / ".vibe/config.toml").read_text(encoding="utf-8"), self.FORMER
        )

    def test_a_hook_command_that_names_an_engine_follows_it(self):
        target = a_target(self)
        former = 'command = "python3 scripts/handoff.py route"\n'
        plant(target, ".vibe/hooks.toml", former)
        plant(target, "scripts/agent-team/handoff.py")
        materialize.move_former_paths(target)
        self.assertEqual(
            (target / ".vibe/hooks.toml").read_text(encoding="utf-8"),
            'command = "python3 scripts/agent-team/handoff.py route"\n',
        )

    def test_a_file_with_windows_line_endings_keeps_them(self):
        target = a_target(self)
        plant(target, "scripts/agent-team/handoff.py")
        (target / ".vibe").mkdir()
        (target / ".vibe/config.toml").write_bytes(
            self.FORMER.replace("\n", "\r\n").encode()
        )

        self.assertIn(".vibe/config.toml", materialize.move_former_paths(target))

        assert_crlf_throughout(self, target / ".vibe/config.toml")

    def test_a_longer_path_ending_in_a_former_name_stays(self):
        target = a_target(self)
        other = 'allowlist = ["python3 tools/scripts/handoff.py"]\n'
        plant(target, ".vibe/config.toml", other)
        plant(target, "scripts/agent-team/handoff.py")
        self.assertIn("no change", materialize.move_former_paths(target))

    def test_the_generic_gate_command_follows_its_dispatcher(self):
        layout = '[gate]\ncommand = "scripts/gate.sh verify"\n'
        target = a_target(self, layout)
        plant(target, "scripts/agent-team/build-tool.sh")
        plant(target, "scripts/agent-team/gate.sh")
        self.assertIn("scripts/layout.toml", materialize.move_former_paths(target))
        self.assertEqual(
            (target / "scripts/layout.toml").read_text(encoding="utf-8"),
            '[gate]\ncommand = "scripts/agent-team/build-tool.sh verify"\n',
        )

    def test_the_gate_script_of_another_stack_is_the_projects_own(self):
        target = a_target(self, '[gate]\ncommand = "scripts/gate.sh verify"\n')
        plant(target, "scripts/agent-team/build-tool.sh")
        self.assertIn("no change", materialize.move_former_paths(target))

    def test_a_gate_command_behind_dot_slash_follows_too(self):
        target = a_target(self, '[gate]\ncommand = "./scripts/gate.sh verify"\n')
        plant(target, "scripts/agent-team/build-tool.sh")
        plant(target, "scripts/agent-team/gate.sh")
        materialize.move_former_paths(target)
        self.assertEqual(
            (target / "scripts/layout.toml").read_text(encoding="utf-8"),
            '[gate]\ncommand = "./scripts/agent-team/build-tool.sh verify"\n',
        )


class SpecVersionRestamp(unittest.TestCase):
    """The one deterministic layout.toml write follows the installed doctor manifest."""

    def target_with_layout(self, body):
        target = a_target(self, body)
        (target / "scripts" / "agent-team").mkdir()
        (target / "scripts" / "agent-team" / "doctor-expectations.toml").write_text(
            f'spec_version = "{INSTALLED_SPEC_VERSION}"\n', encoding="utf-8"
        )
        return target

    def test_a_stale_declaration_is_restamped(self):
        target = self.target_with_layout(
            COPY_LAYOUT + f'spec_version = "{STALE_SPEC_VERSION}"\n'
        )
        status = materialize.restamp_spec_version(target)
        self.assertIn(f"restamped to {INSTALLED_SPEC_VERSION}", status)
        text = (target / "scripts" / "layout.toml").read_text(encoding="utf-8")
        self.assertIn(f'spec_version = "{INSTALLED_SPEC_VERSION}"', text)
        self.assertIn('channel = "copy"', text)

    def test_a_current_declaration_is_left_byte_identical(self):
        body = COPY_LAYOUT + f'spec_version = "{INSTALLED_SPEC_VERSION}"\n'
        target = self.target_with_layout(body)
        status = materialize.restamp_spec_version(target)
        self.assertIn("current", status)
        self.assertEqual(
            (target / "scripts" / "layout.toml").read_text(encoding="utf-8"), body
        )

    def test_a_missing_declaration_reports_and_writes_nothing(self):
        target = self.target_with_layout(COPY_LAYOUT)
        status = materialize.restamp_spec_version(target)
        self.assertIn("left for /init", status)
        self.assertEqual(
            (target / "scripts" / "layout.toml").read_text(encoding="utf-8"),
            COPY_LAYOUT,
        )

    def test_a_layout_with_windows_line_endings_keeps_them(self):
        target = self.target_with_layout("")
        (target / "scripts/layout.toml").write_bytes(
            f'[harness]\r\nspec_version = "{STALE_SPEC_VERSION}"\r\n'.encode()
        )

        status = materialize.restamp_spec_version(target)

        self.assertIn(f"restamped to {INSTALLED_SPEC_VERSION}", status)
        assert_crlf_throughout(self, target / "scripts/layout.toml")

    def test_a_full_run_restamps_the_scaffolded_layout(self):
        target = a_target(
            self, COPY_LAYOUT + f'spec_version = "{STALE_SPEC_VERSION}"\n'
        )
        stdout = run_materialize("generic", target)
        self.assertIn("spec_version: restamped to", stdout)


class VerifyRuntime(unittest.TestCase):
    """The install-time suite run, the one place the vendored runtime is tested on the consumer's host."""

    def _target(self, **files):
        target = a_target(self)
        for rel, body in files.items():
            plant(target, rel, body)
        return target

    def test_passing_suites_verify_clean(self):
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": A_PASSING_SUITE,
                ".claude/hooks/test_b.py": A_PASSING_HOOK_SUITE,
            }
        )
        suites = [
            "scripts/agent-team/tests/test_a.py",
            ".claude/hooks/test_b.py",
        ]
        self.assertEqual(materialize.verify_runtime(target, suites), 0)

    def test_failing_suite_is_counted(self):
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": A_PASSING_SUITE,
                "scripts/agent-team/tests/test_bad.py": A_FAILING_SUITE,
            }
        )
        suites = [
            "scripts/agent-team/tests/test_a.py",
            "scripts/agent-team/tests/test_bad.py",
        ]
        self.assertEqual(materialize.verify_runtime(target, suites), 1)

    def test_project_authored_test_is_never_executed(self):
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": A_PASSING_SUITE,
                "scripts/agent-team/tests/test_project_own.py": A_FAILING_SUITE,
                "scripts/test_project_root.py": A_FAILING_SUITE,
            }
        )
        self.assertEqual(
            materialize.verify_runtime(target, ["scripts/agent-team/tests/test_a.py"]),
            0,
        )

    def test_installed_suites_filters_to_test_files(self):
        installed = {
            "scripts/agent-team/handoff.py",
            "scripts/agent-team/tests/test_handoff.py",
            ".claude/hooks/test_handoff_allow.py",
            ".claude/hooks/handoff-allow.py",
            ".claude/skills/doctor/test_data.md",
            "schemas/scratch/build-pass.schema.json",
        }
        self.assertEqual(
            sorted(materialize._installed_suites(installed)),
            [
                ".claude/hooks/test_handoff_allow.py",
                "scripts/agent-team/tests/test_handoff.py",
            ],
        )

    def test_nested_suite_runs_as_a_named_module(self):
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/handoff/__init__.py": "",
                "scripts/agent-team/tests/handoff/test_bad.py": A_FAILING_SUITE,
            }
        )
        suites = ["scripts/agent-team/tests/handoff/test_bad.py"]
        self.assertEqual(materialize.verify_runtime(target, suites), 1)

    def test_missing_suite_fails_instead_of_silently_skipping(self):
        target = self._target(**{"scripts/agent-team/tests/__init__.py": ""})
        suites = ["scripts/agent-team/tests/test_gone.py"]
        self.assertEqual(materialize.verify_runtime(target, suites), 1)

    def test_scripts_root_suite_runs_as_a_named_module(self):
        suite = "scripts/agent-team/test_top.py"
        target = self._target(**{suite: A_FAILING_SUITE})
        self.assertEqual(materialize.verify_runtime(target, [suite]), 1)

    def test_truncated_suite_counts_as_failure(self):
        # An empty suite file imports clean and runs nothing; it must fail on
        # either branch (exit 5 on 3.12+, the zero-tests check on 3.11).
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": "",
            }
        )
        self.assertEqual(
            materialize.verify_runtime(target, ["scripts/agent-team/tests/test_a.py"]),
            1,
        )

    def test_all_skipped_suite_is_not_a_failure(self):
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": AN_ALL_SKIPPED_SUITE,
            }
        )
        self.assertEqual(
            materialize.verify_runtime(target, ["scripts/agent-team/tests/test_a.py"]),
            0,
        )

    def test_forced_color_output_still_counts_runs_and_skips(self):
        # Python 3.13+ colorizes unittest output under FORCE_COLOR, which -E
        # does not strip; the counters must read through the SGR escapes.
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": AN_ALL_SKIPPED_SUITE,
            }
        )
        with mock.patch.dict(os.environ, {"FORCE_COLOR": "1"}):
            self.assertEqual(
                materialize.verify_runtime(
                    target, ["scripts/agent-team/tests/test_a.py"]
                ),
                0,
            )

    def test_stale_pycache_is_purged_before_the_run(self):
        # copy2 preserves mtime and size, the pyc invalidation key, so a
        # pre-existing cache artifact could stay import-valid across the install.
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": A_PASSING_SUITE,
                "scripts/agent-team/tests/__pycache__/test_a.cpython-311.pyc": ANY_CONTENT,
            }
        )
        self.assertEqual(
            materialize.verify_runtime(target, ["scripts/agent-team/tests/test_a.py"]),
            0,
        )
        self.assertFalse((target / "scripts/agent-team/tests/__pycache__").exists())

    def test_caller_pythonpath_is_ignored(self):
        pythonpath_only = a_target(self)
        (pythonpath_only / "helper_only_on_pythonpath.py").write_text(
            "VALUE = 1\n", encoding="utf-8"
        )
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_a.py": "import helper_only_on_pythonpath\n"
                + A_PASSING_SUITE,
            }
        )
        with mock.patch.dict(os.environ, {"PYTHONPATH": str(pythonpath_only)}):
            self.assertEqual(
                materialize.verify_runtime(
                    target, ["scripts/agent-team/tests/test_a.py"]
                ),
                1,
            )

    def test_diagnostic_tail_names_a_failing_test_from_further_up(self):
        stderr = "\n".join(["FAIL: test_a (x.Y.test_a)", *"123456789"])
        self.assertEqual(
            materialize._diagnostic_tail(stderr, count=2),
            ["FAIL: test_a (x.Y.test_a)", "8", "9"],
        )

    def test_diagnostic_tail_strips_control_characters(self):
        # Suite output is target-influenced; a raw ESC in the failure tail
        # could rewrite the operator's terminal.
        stderr = "early line\n" + "AssertionError: boom \x1b]0;t\x07\x9btail\n"
        tail = materialize._diagnostic_tail(stderr)
        self.assertEqual(tail, ["early line", "AssertionError: boom ]0;ttail"])
        target = self._target(
            **{
                "scripts/agent-team/tests/__init__.py": "",
                "scripts/agent-team/tests/test_bad.py": A_FAILING_SUITE,
            }
        )
        captured = io.StringIO()
        with contextlib.redirect_stderr(captured):
            self.assertEqual(
                materialize.verify_runtime(
                    target, ["scripts/agent-team/tests/test_bad.py"]
                ),
                1,
            )
        text = captured.getvalue()
        self.assertIn("FAILED", text)
        self.assertFalse(re.search(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", text))

    def test_an_install_with_no_suites_verifies_clean(self):
        self.assertEqual(materialize.verify_runtime(self._target(), []), 0)

    def test_no_verify_flag_skips_the_run(self):
        target = a_target(self, COPY_LAYOUT)
        out = run_materialize("generic", target)
        self.assertNotIn("verified:", out)


class RecordExtension(unittest.TestCase):
    """The durable-keep primitive: a layout entry plus the channel-aware .gitignore re-include."""

    def _target(self, channel):
        target = a_target(self, f'[harness]\nchannel = "{channel}"\nextensions = []\n')
        plant(target, f"{AN_EXTENSION_SKILL}/SKILL.md")
        plant(target, AN_EXTENSION_AGENT)
        return target

    def _record(self, target, path):
        return run_script("record-extension", str(target), path)

    def _layout(self, target):
        return (target / "scripts/layout.toml").read_text()

    def test_a_directory_and_a_file_get_their_gitignore_reinclude_forms(self):
        target = self._target("manifest")
        r1 = self._record(target, AN_EXTENSION_SKILL)
        r2 = self._record(target, AN_EXTENSION_AGENT)
        self.assertEqual((r1.returncode, r2.returncode), (0, 0), r1.stderr + r2.stderr)
        self.assertIn(
            f'extensions = ["{AN_EXTENSION_SKILL}", "{AN_EXTENSION_AGENT}"]',
            self._layout(target),
        )
        gi = (target / ".gitignore").read_text().splitlines()
        self.assertIn(f"!{AN_EXTENSION_SKILL}/", gi)
        self.assertIn(f"!{AN_EXTENSION_AGENT}", gi)

    def test_a_second_record_is_a_noop_and_the_copy_channel_writes_no_gitignore(self):
        target = self._target("copy")
        self._record(target, AN_EXTENSION_SKILL)
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already recorded", r.stdout)
        self.assertEqual(self._layout(target).count(AN_EXTENSION_SKILL), 1)
        self.assertFalse((target / ".gitignore").exists())

    def _declared(self, target, table):
        return tomllib.loads(self._layout(target))[table]["extensions"]

    def test_a_single_quoted_entry_keeps_its_path(self):
        target = self._target("copy")
        (target / "scripts/layout.toml").write_text(
            "[harness]\nchannel = \"copy\"\nextensions = ['docs/kept.md']\n"
        )
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            self._declared(target, "harness"), ["docs/kept.md", AN_EXTENSION_SKILL]
        )

    def test_a_same_named_key_of_another_table_stays_as_written(self):
        target = self._target("copy")
        (target / "scripts/layout.toml").write_text(
            '[other]\nextensions = ["theirs"]\n\n'
            '[harness]\nchannel = "copy"\nextensions = []\n'
        )
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self._declared(target, "other"), ["theirs"])
        self.assertEqual(self._declared(target, "harness"), [AN_EXTENSION_SKILL])

    def test_a_path_declared_in_an_array_over_several_lines_is_already_recorded(
        self,
    ):
        target = self._target("copy")
        layout = (
            '[harness]\nchannel = "copy"\nextensions = [\n'
            f'  "{AN_EXTENSION_SKILL}",\n]\n'
        )
        (target / "scripts/layout.toml").write_text(layout)
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already recorded", r.stdout)
        self.assertEqual(self._layout(target), layout)

    def test_a_gitignore_with_windows_line_endings_keeps_them(self):
        target = self._target("manifest")
        (target / ".gitignore").write_bytes(b"build/\r\ndist/\r\n")

        with materialize.write_guard.write_scope(target):
            added = materialize._reinclude(target, AN_EXTENSION_AGENT)

        self.assertTrue(added)
        assert_crlf_throughout(self, target / ".gitignore")

    def test_a_layout_with_windows_line_endings_keeps_them(self):
        target = self._target("copy")
        (target / "scripts/layout.toml").write_bytes(
            b'[harness]\r\nchannel = "copy"\r\nextensions = []\r\n'
        )
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            (target / "scripts/layout.toml").read_bytes(),
            b'[harness]\r\nchannel = "copy"\r\n'
            + f'extensions = ["{AN_EXTENSION_SKILL}"]\r\n'.encode(),
        )

    def test_an_array_of_arrays_over_several_lines_ends_no_table(self):
        target = self._target("copy")
        (target / "scripts/layout.toml").write_text(
            '[harness]\nchannel = "copy"\npairs = [\n  ["a", "b"],\n  ["c"]\n]\n'
            "extensions = []\n"
        )
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self._declared(target, "harness"), [AN_EXTENSION_SKILL])
        self.assertEqual(
            tomllib.loads(self._layout(target))["harness"]["pairs"],
            [["a", "b"], ["c"]],
        )

    def test_a_same_named_key_of_a_table_below_stays_as_written(self):
        target = self._target("copy")
        layout = '[harness]\nchannel = "copy"\n\n[other]\nextensions = ["theirs"]\n'
        (target / "scripts/layout.toml").write_text(layout)
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self._layout(target), layout)

    def test_a_harness_table_without_the_key_is_refused_unwritten(self):
        target = self._target("copy")
        layout = '[other]\nextensions = ["theirs"]\n\n[harness]\nchannel = "copy"\n'
        (target / "scripts/layout.toml").write_text(layout)
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 1)
        self.assertIn("extensions = [...]", r.stderr)
        self.assertEqual(self._layout(target), layout)

    def test_missing_path_fails_loud(self):
        target = self._target("manifest")
        r = self._record(target, ".claude/skills/no-such-skill")
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not exist", r.stderr)

    def test_a_quote_newline_or_dot_dot_path_is_rejected(self):
        # The path lands verbatim in layout.toml and .gitignore, so a quote
        # or newline would add config lines and dot-dot would leave the target.
        target = self._target("manifest")
        quoted_dir = '.claude/skills/q", "uoted'
        (target / quoted_dir).mkdir(parents=True)
        for path in (
            quoted_dir,
            '.claude/skills/x"]\nsize_threshold = 9',
            "../outside",
            "/etc/passwd",
        ):
            r = self._record(target, path)
            self.assertEqual(r.returncode, 1, path)
        self.assertIn("extensions = []", self._layout(target))

    def test_comma_backslash_and_degenerate_paths_are_rejected(self):
        # A comma corrupts the array's comma-joined re-parse on the next
        # record; a backslash is a TOML escape; "" and "." would record the
        # whole target as one extension.
        target = self._target("manifest")
        (target / ".claude/skills/a,b").mkdir(parents=True)
        (target / ".claude/skills/a\\b").mkdir(parents=True)
        for path in (".claude/skills/a,b", ".claude/skills/a\\b", ".", "/", "./"):
            r = self._record(target, path)
            self.assertEqual(r.returncode, 1, path)
        self.assertIn("extensions = []", self._layout(target))

    def test_dead_reinclude_under_bare_dir_ignore_fails_loud(self):
        # git never descends into a dir ignored by the bare "dir/" form, so
        # a "!path/" re-include under it is silently dead.
        target = self._target("manifest")
        subprocess.run(
            ["git", "init", "-q"], cwd=target, check=True, capture_output=True
        )
        (target / ".gitignore").write_text(".claude/\n")
        r = self._record(target, AN_EXTENSION_SKILL)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("git still ignores .claude/skills/perf-review", r.stderr)

    def test_the_ignore_question_starts_no_program_the_target_configures(self):
        target = self._target("manifest")
        marker = target / "monitor-ran"
        monitor = target / "monitor.sh"
        monitor.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
        monitor.chmod(0o755)
        for args in (
            ["init", "-q"],
            ["add", "scripts/layout.toml"],
            ["config", "core.fsmonitor", str(monitor)],
        ):
            subprocess.run(["git", *args], cwd=target, check=True, capture_output=True)

        r = self._record(target, AN_EXTENSION_SKILL)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(marker.exists())

    def test_a_missing_git_module_ends_in_one_line_that_names_it(self):
        target = self._target("manifest")
        err = io.StringIO()
        with (
            mock.patch.object(materialize, "HERE", a_target(self, COPY_LAYOUT)),
            contextlib.redirect_stderr(err),
        ):
            code = materialize.main(
                ["materialize.py", "record-extension", str(target), AN_EXTENSION_SKILL]
            )
        self.assertEqual(code, materialize.FAILURE_EXIT)
        self.assertIn("gitcall.py could not be loaded", err.getvalue())
        self.assertEqual(err.getvalue().count("\n"), 1)
        self.assertIn(AN_EXTENSION_SKILL, self._layout(target))


class PlanInstall(unittest.TestCase):
    """The --dry-run plan: the source tree stat against the target's disk, no install required."""

    def snapshot(self, target):
        return {
            p.relative_to(target).as_posix(): p.read_bytes()
            for p in target.rglob("*")
            if p.is_file()
        }

    def test_greenfield_is_all_created(self):
        created, overwritten = materialize.plan_install("go", a_target(self), [])
        self.assertEqual(overwritten, [])
        self.assertIn(".claude/agents/README.md", created)
        self.assertEqual(created, sorted(set(created)))

    def test_present_file_moves_to_overwritten(self):
        target = a_target(self)
        rel = ".claude/agents/README.md"
        plant(target, rel)
        created, overwritten = materialize.plan_install("go", target, [])
        self.assertIn(rel, overwritten)
        self.assertNotIn(rel, created)

    def test_core_stack_overlap_counted_once(self):
        created, overwritten = materialize.plan_install("go", a_target(self), [])
        allrels = created + overwritten
        self.assertEqual(len(allrels), len(set(allrels)))

    def test_dry_run_writes_nothing(self):
        target = a_target(self)
        result = run_script("go", str(target), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("dry run — nothing written", result.stdout)
        self.assertIn("--- plan create:", result.stdout)
        self.assertEqual(list(target.iterdir()), [])

    def test_dry_run_leaves_populated_target_byte_identical(self):
        # A populated target gives every refresh writer and the runtime copy
        # something to touch; the plan must still write nothing.
        target = a_target(self, COPY_LAYOUT)
        plant(target, "AGENTS.md", "# Widget\n\ncontent\n")
        plant(target, ".gitignore", "*.tmp\n")
        plant(target, ".claude/agents/README.md")
        plant(target, ".claude/skills/mine/SKILL.md")
        before = self.snapshot(target)
        result = run_script("go", str(target), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--- plan overwrite:", result.stdout)
        self.assertEqual(self.snapshot(target), before)


class RulesFileMigration(unittest.TestCase):
    """The upgrade from a legacy CLAUDE.md through materialize; the migration's own cases are in test_migrate_rules_file."""

    AUTHORED = "# Widget\n\nProject rules.\n"

    def test_a_legacy_rules_file_is_renamed_then_refreshed(self):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "CLAUDE.md", self.AUTHORED)
        stdout = run_materialize("go", target)
        self.assertIn("rules file: CLAUDE.md → AGENTS.md", stdout)
        self.assertIn("managed chapters:", stdout)
        self.assertFalse((target / "CLAUDE.md").exists())
        rules = (target / "AGENTS.md").read_text("utf-8")
        self.assertIn("Project rules.", rules)
        self.assertIn("<!-- harness:", rules)

    def test_a_chapter_a_legacy_rules_file_holds_under_a_managed_heading_is_kept(
        self,
    ):
        target = a_target(self, COPY_LAYOUT)
        plant(
            target,
            "CLAUDE.md",
            "# Widget\n\n## Writing Standards\n\nHouse rule: tabs only.\n",
        )
        stdout = run_materialize("go", target)
        rules = (target / "AGENTS.md").read_text("utf-8")
        self.assertIn("## Writing Standards (project)\n\nHouse rule: tabs only.", rules)
        self.assertIn("kept: ## Writing Standards (project)", stdout)

    def test_a_chapter_an_unstamped_rules_file_holds_under_a_managed_heading_is_kept(
        self,
    ):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "AGENTS.md", "# Widget\n\n" + AN_OWN_CHAPTER)

        stdout = run_materialize("go", target)

        self.assertIn("kept: ## Writing Standards (project)", stdout)

    def test_a_stamped_legacy_rules_file_keeps_no_chapter(self):
        target = a_target(self, COPY_LAYOUT)
        plant(
            target,
            "CLAUDE.md",
            "<!-- harness: 2026-08-01 -->\n# Widget\n\n"
            "## Writing Standards\n\nDoctrine of an earlier release.\n",
        )
        stdout = run_materialize("go", target)
        rules = (target / "AGENTS.md").read_text("utf-8")
        self.assertNotIn("(project)", rules)
        self.assertNotIn("Doctrine of an earlier release.", rules)
        self.assertNotIn("kept:", stdout)

    def test_two_authored_rules_files_are_refused_before_any_install(self):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "CLAUDE.md", self.AUTHORED)
        plant(target, "AGENTS.md", "# Other\n")
        result = run_script("go", str(target), "--no-verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("both carry content", result.stderr)
        self.assertIn("nothing was installed", result.stderr)
        self.assertFalse((target / ".claude").exists())
        self.assertEqual((target / "CLAUDE.md").read_text("utf-8"), self.AUTHORED)

    def test_the_dry_run_names_the_rename_and_writes_nothing(self):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "CLAUDE.md", self.AUTHORED)
        result = run_script("go", str(target), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("migrate:   CLAUDE.md → AGENTS.md", result.stdout)
        self.assertIn("refresh:   AGENTS.md managed chapters", result.stdout)
        self.assertTrue((target / "CLAUDE.md").is_file())
        self.assertFalse((target / "AGENTS.md").exists())

    def test_the_dry_run_on_two_authored_files_is_refused_and_writes_nothing(self):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "CLAUDE.md", self.AUTHORED)
        plant(target, "AGENTS.md", "# Other\n")
        result = run_script("go", str(target), "--dry-run")
        self.assertEqual(result.returncode, 1)
        self.assertFalse((target / ".claude").exists())

    def test_a_refreshed_project_file_linked_out_of_the_project_stops_the_install(
        self,
    ):
        for rel in materialize.REFRESHED_PROJECT_FILES:
            with self.subTest(rel=rel):
                target = a_target(self)
                outside = target.parent / f"{target.name}-outside"
                outside.write_text("keep\n", encoding="utf-8")
                self.addCleanup(outside.unlink)
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                (target / rel).symlink_to(outside)
                result = run_script("go", str(target), "--no-verify")
                self.assertEqual(result.returncode, 1)
                self.assertIn(
                    "leads out of the project through one, so nothing was installed",
                    result.stderr,
                )
                self.assertEqual(outside.read_text(encoding="utf-8"), "keep\n")
                self.assertFalse((target / ".claude" / "agents").exists())

    def test_a_runtime_path_linked_out_of_the_project_stops_before_any_copy(self):
        for rel in (
            ".github",
            "schemas",
            ".claude/hooks",
            ".claude/hooks/handoff-allow.py",
        ):
            with self.subTest(rel=rel):
                target = a_target(self, COPILOT_LAYOUT)
                outside = target.parent / f"{target.name}-outside"
                outside.mkdir()
                self.addCleanup(shutil.rmtree, outside)
                (target / rel).parent.mkdir(parents=True, exist_ok=True)
                (target / rel).symlink_to(outside)
                result = run_script("go", str(target), "--no-verify")
                self.assertEqual(result.returncode, 1)
                self.assertIn("nothing was installed", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(list(outside.iterdir()), [])
                self.assertFalse((target / "scripts/agent-team/handoff.py").exists())

    def test_a_self_referential_project_file_is_refused_without_a_traceback(self):
        target = a_target(self)
        (target / ".gitignore").symlink_to(".gitignore")
        result = run_script("go", str(target), "--no-verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("broken symlink", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((target / "scripts").exists())

    def test_a_self_referential_runtime_directory_is_refused_before_any_copy(self):
        target = a_target(self, COPILOT_LAYOUT)
        (target / ".github").symlink_to(".github")
        result = run_script("go", str(target), "--no-verify")
        self.assertEqual(result.returncode, 1)
        self.assertIn("nothing was installed", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse((target / "scripts/agent-team/handoff.py").exists())

    def test_a_project_without_a_legacy_file_reports_no_migration(self):
        target = a_target(self, COPY_LAYOUT)
        plant(target, "AGENTS.md", self.AUTHORED)
        self.assertNotIn("rules file:", run_materialize("go", target))


if __name__ == "__main__":
    unittest.main()
