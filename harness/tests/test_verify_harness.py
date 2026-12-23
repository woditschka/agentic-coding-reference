#!/usr/bin/env python3
"""Pin the battery's parsing helpers and the failure branches of its checks."""

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from datetime import UTC, date, datetime
from pathlib import Path
from unittest import mock

from _loader import ROOT, load

sys.path.insert(0, str(ROOT))

import registry
from verify_harness import battery, suite_runner, text
from verify_harness.checks import lint, suites, sync

verify_harness_launcher = load("verify_harness_launcher", "verify-harness.py")
STACKS = registry.STACKS
SOME_TAG = "v9.9.9\n"
THE_ONE_MODEL = "mistral-5-flash"
ANOTHER_VIBE_ALIAS = "another-alias"
GIT_DESCRIBE_NO_TAG = 128
PENDING_TOOLS_CHANGE = "?? tools/x.py\n"
CLEAN_TREE = ""
SOME_MYPY_PATH = "/usr/bin/mypy"
SOME_DEV_VIEW = "evals/results/TREND-dev.md"
SOME_DEV_RUN = "evals/results/runs/dev-x"
A_RETIRED_PATH = "scripts/accounting.py"
PYPROJECT_RUFF_PIN = "0.15.22"
MISMATCHED_RUFF_PIN = "9.9.9"
CONFINEMENT_BINARIES = ("squid", "socat")
STATED_VERSION = "v1.2.0"
OLDER_VERSION = "v1.1.0"
NEWER_VERSION = "v1.3.0"
CHEAP_TASK = "owner-search"
DEAR_TASK = "visit-history"
REFUSAL_TASK = "visit-purge"
CHEAP_COST = "$1.00"
DEAR_COST = "$4.00"
CHEAP_WALL = "8m"
DEAR_WALL = "15m"
REFUSAL_COST = "$90.00"
BAR = "3/3"
STATED_CELLS = {CHEAP_TASK: (CHEAP_COST, CHEAP_WALL), DEAR_TASK: (DEAR_COST, DEAR_WALL)}
OLDER_CELLS = {CHEAP_TASK: ("$7.00", "20m"), DEAR_TASK: ("$9.00", "30m")}
# The mean of the two stated costs is $2.50; a headline rounds the half up.
STATED_HEADLINE = "$3"
FEATURE_HEADER = (
    "| Version | Reps | Bar | Ckpt | Cost/pass | Δ | Burn | Waste | Wall |\n"
    "|---|---|---|---|---|---|---|---|---|"
)
REFUSAL_HEADER = (
    "| Version | Reps | Bar | Outcome | Ckpt | Cost/pass | Δ | Burn | Waste | Wall |\n"
    "|---|---|---|---|---|---|---|---|---|---|"
)
JUDGE_HEADER = "| Version | Reps | design-fit |\n|---|---|---|"
DEMO_TASK = CHEAP_TASK
DEMO_REP = 2
DEMO_RUN = f"evals/results/runs/{STATED_VERSION}/2026-01-01-{DEMO_TASK}-r{DEMO_REP}"
OTHER_RUN = f"evals/results/runs/{OLDER_VERSION}/2026-01-01-{DEMO_TASK}-r{DEMO_REP}"
DEMO_CAST_TITLE = f"Ledger replay: {DEMO_RUN}"
PARENT_CAST_TITLE = "Ledger replay: evals/results/runs/../../elsewhere"
OUTSIDE_DIR = "elsewhere"
LINKED_VERSION = "v9.9.9"
LINKED_CAST_TITLE = f"Ledger replay: evals/results/runs/{LINKED_VERSION}/some-run"
DEMO_REQ_ID = "REQ-OWN-001"
OTHER_REQ_ID = "REQ-OWN-002"
DEMO_COST = 3.9
OTHER_COST = 7.25
# 575 seconds is 9.58 minutes: the caption states the rounded 10, never the floored 9.
DEMO_WALL_SECONDS = 575.0
DEMO_MINUTES = 10
DEMO_RECORDS = 29
LEADING_DIGIT = "1"
STALE_COST_AMOUNT = "$9"
STALE_COST_LINE = f"About {STALE_COST_AMOUNT} a feature"
ESCAPE_SEQUENCE = "\x1b[31m"
NESTING_DEPTH = 100_000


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


class StripFrontmatter(unittest.TestCase):
    def test_only_the_first_fence_pair_is_stripped(self):
        content = "---\nname: x\n---\nbody\n\n---\n\nrule stays\n"
        self.assertEqual(
            text.strip_frontmatter(content), ["body", "", "---", "", "rule stays"]
        )

    def test_no_fence_pair_yields_empty_body(self):
        self.assertEqual(text.strip_frontmatter("no fences here\n"), [])
        self.assertEqual(text.strip_frontmatter("---\nunclosed\n"), [])

    def test_fence_tolerates_trailing_whitespace_only(self):
        self.assertEqual(text.strip_frontmatter("--- \na\n---\t\nbody\n"), ["body"])
        self.assertEqual(text.strip_frontmatter("--- x\na\n"), [])


class NormLinks(unittest.TestCase):
    def test_sibling_form_normalizes_to_base_form(self):
        self.assertEqual(
            text.norm_links(["see [x](../../.agents/skills/foo/SKILL.md)"]),
            ["see [x](../skills/foo/SKILL.md)"],
        )

    def test_base_form_is_untouched(self):
        self.assertEqual(
            text.norm_links(["[x](../skills/foo/SKILL.md)"]),
            ["[x](../skills/foo/SKILL.md)"],
        )


class FrontmatterParsing(unittest.TestCase):
    FM = (
        "---\n"
        "description: >-\n"
        "  Reviews things\n"
        "  carefully.\n"
        "mode: subagent\n"
        "steps: 40\n"
        "permission:\n"
        "  read: allow\n"
        '  "mymcp_*": deny\n'
        "  edit: deny\n"
        "tools:\n"
        "  - Bash\n"
        "---\n"
        "body: a body line, not frontmatter\n"
    )

    def test_top_keys_skip_block_scalars_and_list_items(self):
        self.assertEqual(
            text.frontmatter_top_keys(self.FM),
            ["description", "mode", "steps", "permission", "tools"],
        )

    def test_unfenced_text_has_no_keys(self):
        self.assertEqual(text.frontmatter_top_keys("name: x\n"), [])

    def test_unclosed_fence_has_no_keys(self):
        self.assertEqual(text.frontmatter_top_keys("---\nname: x\n"), [])

    def test_block_returns_subkeys_of_named_key_only_unquoted(self):
        self.assertEqual(
            text.frontmatter_block(self.FM, "permission"),
            [("read", "allow"), ("mymcp_*", "deny"), ("edit", "deny")],
        )

    def test_block_absent_or_scalar_key_is_empty(self):
        self.assertEqual(text.frontmatter_block(self.FM, "hooks"), [])
        self.assertEqual(text.frontmatter_block(self.FM, "mode"), [])

    def test_block_values_lose_comments_and_quotes(self):
        fm = '---\npermission:\n  read: allow  # note\n  edit: "deny"\n---\n'
        self.assertEqual(
            text.frontmatter_block(fm, "permission"),
            [("read", "allow"), ("edit", "deny")],
        )

    def test_block_nested_map_lines_stay_out(self):
        fm = (
            "---\n"
            "permission:\n"
            "  bash:\n"
            '    "git push": ask\n'
            "    ify: deny\n"
            "  edit: deny\n"
            "---\n"
        )
        self.assertEqual(
            text.frontmatter_block(fm, "permission"),
            [("bash", ""), ("edit", "deny")],
        )

    def test_scalar_probe_sees_flow_style_and_ignores_block_form(self):
        flow = "---\npermission: {read: allow}\n---\n"
        self.assertEqual(text.frontmatter_scalar(flow, "permission"), "{read: allow}")
        self.assertEqual(text.frontmatter_scalar(self.FM, "permission"), "")
        self.assertEqual(text.frontmatter_scalar(self.FM, "absent"), "")


class SectionRows(unittest.TestCase):
    TEXT = (
        "## Agent Usage (Mandatory)\n"
        "| `handoff-routing` | routing |\n"
        "## Commit Convention\n"
        "| `feat` | new content |\n"
        "## Stack-specific skills\n"
        "| `goland` | oracle |\n"
    )

    def test_rows_scoped_to_matching_sections_only(self):
        rows = text.section_rows(self.TEXT, r"^## (Agent Usage|Stack-specific skills)")
        self.assertEqual(rows, ["handoff-routing", "goland"])


class BinaryDetection(unittest.TestCase):
    def test_nul_byte_marks_binary(self):
        with tempfile.TemporaryDirectory() as td:
            binary = Path(td) / "img.png"
            binary.write_bytes(b"\x89PNG\0\0")
            doc = Path(td) / "doc.md"
            doc.write_text("plain text\n", encoding="utf-8")
            self.assertTrue(text.is_binary(binary))
            self.assertFalse(text.is_binary(doc))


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


class SkillCompatibility(unittest.TestCase):
    """A skill's compatibility value is one string of known tool names."""

    def problems(self, frontmatter_line):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / ".claude" / "skills" / "a-skill"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                f"---\nname: a-skill\n{frontmatter_line}---\nbody\n", encoding="utf-8"
            )
            with contextlib.redirect_stdout(io.StringIO()):
                return sync._compatibility_problems(Path(tmp))

    def test_one_string_of_known_names_passes(self):
        self.assertEqual(
            self.problems("compatibility: claude-code, mistral-vibe\n"), []
        )

    def test_a_list_is_refused_because_one_tool_cannot_load_it(self):
        (problem,) = self.problems("compatibility:\n  - claude-code\n")
        self.assertIn("not one string", problem)

    def test_a_flow_list_is_refused_as_a_list_and_never_as_an_unknown_name(self):
        (problem,) = self.problems("compatibility: [claude-code, mistral-vibe]\n")
        self.assertIn("not one string", problem)

    def test_an_unknown_tool_name_is_named(self):
        (problem,) = self.problems("compatibility: claude-code, some-other-tool\n")
        self.assertIn("some-other-tool", problem)

    def test_a_skill_without_the_field_passes(self):
        self.assertEqual(self.problems(""), [])


class FrontmatterSkills(unittest.TestCase):
    def test_block_list_values_are_returned_in_order(self):
        fm = "---\nname: x\nskills:\n  - handoff-append\n  - security-checks\n---\nbody"
        self.assertEqual(
            sync._frontmatter_skills(fm), ["handoff-append", "security-checks"]
        )

    def test_absent_key_or_frontmatter_is_empty(self):
        self.assertEqual(sync._frontmatter_skills("no frontmatter"), [])
        self.assertEqual(sync._frontmatter_skills("---\nname: x\n---\n"), [])

    def test_list_ends_at_the_next_top_level_key(self):
        fm = "---\nskills:\n  - a\ntools:\n  - Bash\n---\n"
        self.assertEqual(sync._frontmatter_skills(fm), ["a"])


class OpencodeVocabulary(unittest.TestCase):
    """An OpenCode mirror carries native keys alone: OpenCode logs a warning for any other."""

    HEAD = (
        "description: Reviews.\nmode: subagent\nsteps: 20\npermissions:\n"
        '  - { action: question, resource: "*", effect: deny }\n'
    )

    def _problems(self, extra=""):
        with tempfile.TemporaryDirectory() as td:
            file = Path(td) / "sample.md"
            file.write_text(f"---\n{self.HEAD}{extra}---\nbody\n", encoding="utf-8")
            with mock.patch.object(sync, "rel", str):
                return sync._frontmatter_problems(file, sync.OPENCODE_AGENTS)

    def test_a_native_head_passes(self):
        self.assertEqual(self._problems(), [])

    def test_the_harness_budget_key_is_out_of_vocabulary(self):
        problems = self._problems("toolCallBudget: 14\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("out-of-vocabulary frontmatter key `toolCallBudget`", problems[0])

    def test_a_key_of_the_one_x_line_is_out_of_vocabulary(self):
        for key in ("temperature: 0", "permission:\n  edit: deny"):
            with self.subTest(key=key):
                problems = self._problems(key + "\n")
                self.assertTrue(any("out-of-vocabulary" in p for p in problems))


class OpencodePermissionProblems(unittest.TestCase):
    FILE = ROOT / "core/.opencode/agents/x.md"

    def _fm(self, *rules):
        lines = "".join(f"  - {rule}\n" for rule in rules)
        return "---\nmode: subagent\npermissions:\n" + lines + "---\nbody"

    def _problems(self, *rules):
        return sync._opencode_permission_problems(self.FILE, self._fm(*rules))

    def test_a_mirror_that_omits_the_question_denial_is_a_problem(self):
        problems = self._problems(
            '{ action: edit, resource: "*", effect: deny }',
            '{ action: subagent, resource: "*", effect: deny }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("`question` not denied", problems[0])

    def test_a_question_denial_satisfies_the_required_denials(self):
        problems = self._problems(
            '{ action: edit, resource: "*", effect: deny }',
            '{ action: question, resource: "*", effect: deny }',
        )
        self.assertEqual(problems, [])

    def test_an_allow_rule_is_a_problem(self):
        problems = self._problems(
            '{ action: question, resource: "*", effect: deny }',
            '{ action: shell, resource: "*", effect: allow }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("`shell` allowed", problems[0])

    def test_a_wildcard_denial_covers_the_question(self):
        self.assertEqual(
            self._problems('{ action: "*", resource: "*", effect: deny }'), []
        )

    def test_a_later_rule_that_asks_the_question_undoes_the_denial(self):
        problems = self._problems(
            '{ action: question, resource: "*", effect: deny }',
            '{ action: question, resource: "*", effect: ask }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("`question` not denied", problems[0])

    def test_a_mirror_with_no_permissions_list_lacks_the_denial(self):
        problems = sync._opencode_permission_problems(
            self.FILE, "---\nmode: subagent\n---\nbody"
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("`question` not denied", problems[0])

    def test_a_rule_in_block_form_is_reported_as_unread(self):
        content = (
            "---\npermissions:\n  - action: question\n    resource: '*'\n"
            "    effect: deny\n---\nbody"
        )
        problems = sync._opencode_permission_problems(self.FILE, content)
        self.assertTrue(any("unread `permissions` line" in p for p in problems))
        self.assertTrue(any("`question` not denied" in p for p in problems))

    def test_a_later_wider_pattern_that_asks_the_question_undoes_the_denial(self):
        problems = self._problems(
            '{ action: question, resource: "*", effect: deny }',
            '{ action: "quest*", resource: "**", effect: ask }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("`question` not denied", problems[0])

    def test_a_bare_star_is_unread_since_yaml_reads_it_as_an_alias(self):
        problems = self._problems("{ action: question, resource: *, effect: deny }")
        self.assertTrue(any("unread `permissions` line" in p for p in problems))

    def test_a_rule_indented_by_a_tab_is_unread(self):
        content = '---\npermissions:\n\t- { action: question, resource: "*", effect: deny }\n---\n'
        problems = sync._opencode_permission_problems(self.FILE, content)
        self.assertTrue(any("unread `permissions` line" in p for p in problems))

    def test_a_quoted_effect_is_read(self):
        self.assertEqual(
            self._problems('{ action: question, resource: "*", effect: "deny" }'), []
        )

    def test_an_action_name_of_the_one_x_line_is_unknown(self):
        problems = self._problems(
            '{ action: question, resource: "*", effect: deny }',
            '{ action: bash, resource: "*", effect: deny }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("unknown OpenCode permission action `bash`", problems[0])

    def test_an_effect_outside_the_three_is_a_problem(self):
        problems = self._problems(
            '{ action: question, resource: "*", effect: deny }',
            '{ action: read, resource: "*", effect: maybe }',
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("effect must be allow/ask/deny", problems[0])


class SkillReach(unittest.TestCase):
    RULE = sync.ON_DEMAND_RULE + "\n"

    def _agent(self, core, name, *, skills=("handoff-append",), body=None):
        fm = "---\nname: x\nskills:\n" + "".join(f"  - {s}\n" for s in skills) + "---\n"
        text = "## Skills\n\n" + self.RULE + "\n## Next\n" if body is None else body
        (core / ".claude/agents").mkdir(parents=True, exist_ok=True)
        (core / ".claude/agents" / name).write_text(fm + text, encoding="utf-8")

    def _tree(self, td):
        core = Path(td) / "core"
        (core / ".claude/skills/handoff-append").mkdir(parents=True)
        plugins = Path(td) / "plugins"
        (plugins / "agent-team-x" / "agents").mkdir(parents=True)
        (plugins / "agent-team-x" / "agents" / "a.md").write_text(
            "`${CLAUDE_PLUGIN_ROOT}/skills/a/`", encoding="utf-8"
        )
        return core, plugins

    def _problems(self, core, plugins):
        return "\n".join(sync.skill_reach_problems([core], core, plugins))

    def test_a_conforming_tree_has_no_problems(self):
        with tempfile.TemporaryDirectory() as td:
            core, plugins = self._tree(td)
            self._agent(core, "good.md")
            self._agent(core, "last.md", body="## Skills\n\n" + self.RULE)
            self.assertEqual(sync.skill_reach_problems([core], core, plugins), [])

    def test_each_base_defect_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            core, plugins = self._tree(td)
            self._agent(core, "no-rule.md", body="## Skills\n\n- Load x.\n")
            self._agent(core, "misplaced.md", body="## Skills\n\n## Next\n" + self.RULE)
            self._agent(
                core, "clipped.md", body="## Skills\n\n" + self.RULE[:-12] + "\n"
            )
            self._agent(
                core,
                "rel-link.md",
                body="## Skills\n\n" + self.RULE + "see ../skills/x/SKILL.md\n",
            )
            self._agent(core, "ghost.md", skills=("ghost",))
            problems = self._problems(core, plugins)
            for name in ("no-rule", "misplaced", "clipped"):
                self.assertIn(
                    f"{name}.md: Skills section lacks the on-demand rule", problems
                )
            self.assertIn("rel-link.md: agents-dir-relative skill link", problems)
            self.assertIn("ghost.md: preloads 'ghost', not a shipped skill", problems)

    def test_a_project_skill_path_left_in_a_plugin_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            core, plugins = self._tree(td)
            self._agent(core, "good.md")
            (plugins / "agent-team-x/agents/a.md").write_text(
                "`.agents/skills/a/`", encoding="utf-8"
            )
            problems = self._problems(core, plugins)
            self.assertIn("survives the claude plugin render", problems)

    def test_an_empty_tree_fails_instead_of_passing(self):
        with tempfile.TemporaryDirectory() as td:
            core = Path(td) / "core"
            core.mkdir()
            problems = self._problems(core, Path(td) / "plugins")
            self.assertIn("no agent bases scanned", problems)
            self.assertIn("no plugin agent files scanned", problems)


class PreCheckPin(unittest.TestCase):
    def test_section_ends_at_the_next_heading_of_its_level_or_higher(self):
        text = "## A\n\nx\n### sub\ny\n## B\nz\n"
        self.assertEqual(sync.pre_check_section(text, "## A"), ["x", "### sub", "y"])
        self.assertEqual(sync.pre_check_section(text, "### sub"), ["y"])
        self.assertEqual(sync.pre_check_section(text, "## none"), [])

    def test_a_comment_inside_a_fence_does_not_end_the_section(self):
        text = "## A\n```sh\n# not a heading\n```\nafter\n## B\n"
        self.assertEqual(
            sync.pre_check_section(text, "## A"),
            ["```sh", "# not a heading", "```", "after"],
        )

    def test_every_source_contributes_lines(self):
        lines = sync._pre_check_lines()
        labels = {line.split(": ", 1)[0] for line in lines}
        self.assertEqual(labels, {label for label, _, _ in sync.PRE_CHECK_SOURCES})


class BundledSkillDenylist(unittest.TestCase):
    def test_the_proven_collision_is_pinned(self):
        self.assertIn("security-review", sync.CLAUDE_CODE_BUNDLED_SKILLS)

    def test_no_shipped_preload_names_a_bundled_skill(self):
        surfaces = ((".claude/agents", ".md"), *registry.mirror_surfaces())
        layers = [ROOT / "core"] + [ROOT / "stacks" / s for s in STACKS]
        for layer in layers:
            for agents_dir, suffix in surfaces:
                base = layer / agents_dir
                if not base.is_dir():
                    continue
                for path in sorted(base.glob(f"*{suffix}")):
                    names = sync._frontmatter_skills(path.read_text(encoding="utf-8"))
                    with self.subTest(path=str(path.relative_to(ROOT))):
                        self.assertEqual(
                            set(names) & sync.CLAUDE_CODE_BUNDLED_SKILLS, set()
                        )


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


class ParityGateHelpers(unittest.TestCase):
    BODY = (
        "## One",
        "```",
        "## fenced heading stays out",
        "### CRITICAL (fenced)",
        "```",
        "  ```json",
        "## indented-fence heading stays out",
        "  ```",
        "~~~",
        "## tilde-fenced heading stays out",
        "```",
        "~~~",
        "## Severity Classification",
        "### CRITICAL (BLOCKED)",
        "  ```",
        "### indented-fenced severity stays out",
        "  ```",
        "### LOW",
        "## After",
        "### stray outside the section",
    )
    CANON = frozenset({"autofix", "blocked", "clarify", "escalate", "truncation"})

    def test_a_shorter_mark_stays_inside_a_longer_fence(self):
        body = ["````diff", "```", "## inside", "```", "````", "## After"]

        self.assertEqual(text.h2_headings(body), ["After"])

    def test_a_longer_mark_closes_a_shorter_fence(self):
        body = ["```", "## inside", "````", "## After"]

        self.assertEqual(text.h2_headings(body), ["After"])

    def test_h2_headings_skip_fenced_blocks(self):
        self.assertEqual(
            text.h2_headings(self.BODY), ["One", "Severity Classification", "After"]
        )

    def test_severity_headings_scoped_to_their_section(self):
        self.assertEqual(
            text.severity_headings(self.BODY), ["CRITICAL (BLOCKED)", "LOW"]
        )

    def test_tag_findings_passes_canonical_tags_and_skips_prose(self):
        sample = (
            "fix [AUTOFIX] then [CLARIFY:security-reviewer]; "
            "regex [A-Z], id [REQ-XX-NNN], and [BLOCKED]; "
            "a [link](somewhere) is text, not a tag; see [docs]"
        )
        self.assertEqual(text.tag_findings(sample, self.CANON), (3, []))

    def test_tag_findings_flags_unknown_uppercase_head(self):
        judged, problems = text.tag_findings("todo: [BOGUS]", self.CANON)
        self.assertEqual((judged, len(problems)), (1, 1))
        self.assertIn("not in review-workflow's canonical set", problems[0])

    def test_tag_findings_judges_variant_forms_instead_of_skipping_them(self):
        for sample, fragment in (
            ("[Blocked]", "case-variant head"),
            ("[autofix]", "case-variant head"),
            ("[CLARIFY :security-reviewer]", "whitespace before the colon"),
            ("[AUTOFIX](note)", "styled as a markdown link"),
        ):
            judged, problems = text.tag_findings(sample, self.CANON)
            self.assertEqual((judged, len(problems)), (1, 1), sample)
            self.assertIn(fragment, problems[0])
        for benign in ("[README](x)", "see [docs] for more", "[A-Z]"):
            self.assertEqual(text.tag_findings(benign, self.CANON), (0, []), benign)

    def test_tag_findings_malformed_targets_reach_judgment(self):
        for bad in (
            "[CLARIFY:Security-Reviewer]",
            "[CLARIFY:2fast]",
            "[CLARIFY:]",
            "[CLARIFY: security-reviewer]",
        ):
            judged, problems = text.tag_findings(bad, self.CANON)
            self.assertEqual((judged, len(problems)), (1, 1), bad)
            self.assertIn("malformed target", problems[0])
        self.assertIsNotNone(text.TAG_TARGET.match("security-reviewer"))

    def test_live_tree_carries_judged_tags(self):
        canon = set(
            text.section_rows(
                (ROOT / "core/.claude/skills/review-workflow/SKILL.md").read_text(
                    encoding="utf-8"
                ),
                r"^## Feedback Tags",
            )
        )
        total = sum(
            text.tag_findings(f.read_text(encoding="utf-8"), canon)[0]
            for f in (ROOT / "stacks").glob("*/.claude/skills/**/*.md")
        )
        self.assertGreater(total, 0)

    def test_pinned_ide_delta_still_names_live_headings(self):
        for skill_pair, pins in sync.IDE_HEADING_DELTA.items():
            rosters = [
                text.h2_headings(
                    text.strip_frontmatter(
                        (ROOT / rel_path).read_text(encoding="utf-8")
                    )
                )
                for rel_path in skill_pair
            ]
            for go_heading, java_heading in pins:
                self.assertIn(go_heading, rosters[0])
                self.assertIn(java_heading, rosters[1])

    def test_stack_parallel_pins_name_a_proper_subset_and_match_each_stack(self):
        for rel_path, pins in sync.STACK_PARALLEL_PINNED.items():
            self.assertIn(rel_path, sync.STACK_PARALLEL_FILES)
            live = {}
            for s in STACKS:
                content = (ROOT / "stacks" / s / rel_path).read_text(encoding="utf-8")
                # Like the gate, frontmatter is stripped only behind an opening fence.
                lines = content.splitlines()
                if lines and text.FENCE.match(lines[0]):
                    lines = text.strip_frontmatter(content)
                live[s] = text.h2_headings(lines)
            for heading, carriers in pins.items():
                self.assertTrue(set(carriers) < set(STACKS), (heading, carriers))
                self.assertTrue(carriers, heading)
                for s in STACKS:
                    self.assertEqual(heading in live[s], s in carriers, (heading, s))
                    self.assertLessEqual(live[s].count(heading), 1, (heading, s))

    def test_stack_parallel_files_exist_in_every_stack(self):
        for rel_path in sync.STACK_PARALLEL_FILES:
            for s in STACKS:
                self.assertTrue(
                    (ROOT / "stacks" / s / rel_path).is_file(), (s, rel_path)
                )


class StackDetection(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.root = Path(self._td.name)

    def _detect(self, *markers):
        for m in markers:
            (self.root / m).write_text("", encoding="utf-8")
        return registry.detect_stack(self.root)

    def test_each_single_marker_maps_to_its_stack(self):
        for marker, stack in (
            ("go.mod", "go"),
            ("build.gradle", "java-spring-boot"),
            ("build.gradle.kts", "java-spring-boot"),
            ("pom.xml", "java-spring-boot"),
        ):
            with self.subTest(marker=marker):
                d = self.root / marker
                d.write_text("", encoding="utf-8")
                self.assertEqual(registry.detect_stack(self.root), stack)
                d.unlink()

    def test_multi_marker_prefers_go(self):
        self.assertEqual(self._detect("go.mod", "pom.xml"), "go")

    def test_no_marker_falls_back_to_generic(self):
        self.assertEqual(self._detect(), "generic")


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
        import tomllib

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
        import json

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


class QuickSuiteSkipProof(unittest.TestCase):
    """The tools and eval suites skip under --quick only on a joint clean-tree proof."""

    def _battery(self, quick):
        return battery.Battery(quick=quick, strict=False)

    def _quiet(self):
        import contextlib
        import io

        sink = io.StringIO()
        return contextlib.redirect_stdout(sink), sink

    def test_no_proof_outside_quick(self):
        import unittest.mock as mock

        with mock.patch.object(suites, "git_status", return_value=CLEAN_TREE):
            self.assertIsNone(suites._quick_skip_proof(self._battery(quick=False)))

    def test_pending_change_blocks_the_proof(self):
        import unittest.mock as mock

        with mock.patch.object(
            suites, "git_status", return_value=PENDING_TOOLS_CHANGE
        ) as gs:
            self.assertIsNone(suites._quick_skip_proof(self._battery(quick=True)))
        gs.assert_called_once_with("tools/", "evals/")

    def test_clean_trees_yield_the_proof_in_quick(self):
        import unittest.mock as mock

        with mock.patch.object(suites, "git_status", return_value=CLEAN_TREE):
            self.assertIsNotNone(suites._quick_skip_proof(self._battery(quick=True)))

    def test_tools_suites_skip_runs_nothing(self):
        import unittest.mock as mock

        b = self._battery(quick=True)
        redirect, _ = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites.subprocess, "run", side_effect=AssertionError("ran a suite")
            ),
            redirect,
        ):
            suites.check_tools_suites(b)
        self.assertFalse(b.failed)

    def test_eval_suites_skip_runs_nothing_without_dev_artifacts(self):
        import unittest.mock as mock

        b = self._battery(quick=True)
        redirect, _ = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(suites, "_dev_artifacts", return_value=[]),
            mock.patch.object(
                suites.subprocess, "run", side_effect=AssertionError("ran a suite")
            ),
            redirect,
        ):
            suites.check_eval_suites(b)
        self.assertFalse(b.failed)

    def test_eval_suites_validate_views_when_dev_artifacts_exist(self):
        import subprocess as sp
        import unittest.mock as mock

        b = self._battery(quick=True)
        calls = []

        def fake_run(cmd, **_kwargs):
            calls.append(cmd)
            return sp.CompletedProcess(cmd, 0, stdout="", stderr="")

        redirect, out = self._quiet()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites,
                "_dev_artifacts",
                return_value=[SOME_DEV_VIEW],
            ),
            mock.patch.object(suites.subprocess, "run", side_effect=fake_run),
            redirect,
        ):
            suites.check_eval_suites(b)
        self.assertFalse(b.failed)
        self.assertEqual(len(calls), 1)
        self.assertIn("--check", calls[0])
        self.assertIn("git-invisible", out.getvalue())

    def test_eval_suites_fail_on_drifted_dev_views(self):
        import subprocess as sp
        import unittest.mock as mock

        b = self._battery(quick=True)
        import contextlib
        import io

        sink = io.StringIO()
        with (
            mock.patch.object(suites, "git_status", return_value=CLEAN_TREE),
            mock.patch.object(
                suites,
                "_dev_artifacts",
                return_value=[SOME_DEV_RUN],
            ),
            mock.patch.object(
                suites.subprocess,
                "run",
                return_value=sp.CompletedProcess([], 1, stdout="", stderr="drift"),
            ),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            suites.check_eval_suites(b)
        self.assertTrue(b.failed)


class StepTimes(unittest.TestCase):
    """A step's time runs from its header to the next header or the closing read."""

    def _battery(self, ticks):
        return battery.Battery(quick=False, clock=iter(ticks).__next__)

    def test_a_step_ends_where_the_next_header_starts(self):
        b = self._battery([10.0, 12.5, 20.0])
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("first")
            b.note("second")
            seconds = b.step_seconds()
        self.assertEqual(seconds, [("first", 2.5), ("second", 7.5)])

    def test_reading_twice_counts_the_last_step_once(self):
        b = self._battery([0.0, 3.0])
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("only")
            b.step_seconds()
            seconds = b.step_seconds()
        self.assertEqual(seconds, [("only", 3.0)])

    def test_a_step_of_a_second_or_more_prints_its_time_as_it_ends(self):
        b = self._battery([0.0, 0.5, 4.0])
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            b.note("fast")
            b.note("slow")
            b.note("next")
        self.assertEqual(
            sink.getvalue().splitlines(),
            ["== fast ==", "== slow ==", "  took 3.5s", "== next =="],
        )

    def test_no_step_gives_no_times(self):
        self.assertEqual(self._battery([]).step_seconds(), [])

    def test_report_lists_slow_steps_slowest_first_and_sums_all(self):
        b = self._battery([0.0, 0.5, 2.5, 12.5])
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            b.note("fast")
            b.note("slow")
            b.note("slowest")
            verify_harness_launcher._step_times(b)
        lines = sink.getvalue().splitlines()[-3:]
        self.assertEqual(
            lines,
            ["     10.0s  slowest", "      2.0s  slow", "     12.5s  all 3 steps"],
        )


class ScansStayOutOfSkippedTrees(unittest.TestCase):
    """A scan never enters a folder it skips, so the eval run copies cost no time."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        for relpath in ("kept/a.md", "kept/deep/b.py", ".runs/copy/c.md", "top.py"):
            file = self.base / relpath
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text("")

    def _names(self, paths):
        return sorted(path.relative_to(self.base).as_posix() for path in paths)

    def test_walk_yields_every_file_outside_a_pruned_folder(self):
        found = text.walk_files(self.base, lambda folder: folder.name == ".runs")
        self.assertEqual(self._names(found), ["kept/a.md", "kept/deep/b.py", "top.py"])

    def test_walk_never_lists_a_pruned_folder(self):
        entered = []
        real_walk = os.walk

        def recording_walk(base):
            for folder, dirnames, filenames in real_walk(base):
                entered.append(Path(folder).name)
                yield folder, dirnames, filenames

        with mock.patch.object(text.os, "walk", recording_walk):
            list(text.walk_files(self.base, lambda folder: folder.name == ".runs"))
        self.assertNotIn("copy", entered)

    def test_bandit_reads_the_python_files_and_every_folder_but_the_run_copies(self):
        (self.base / "notes.md").write_text("")
        targets = lint.bandit_eval_targets(self.base)
        self.assertEqual(self._names(Path(t) for t in targets), ["kept", "top.py"])

    def test_the_placeholder_gate_skips_git_the_run_copies_and_bytecode(self):
        root = text.ROOT
        skipped = [root / ".git", root / "evals" / ".runs", root / "x" / "__pycache__"]
        kept = [root / "evals", root / "samples" / ".git", root / "evals" / "results"]
        self.assertTrue(all(sync._outside_placeholder_scan(f) for f in skipped))
        self.assertFalse(any(sync._outside_placeholder_scan(f) for f in kept))


class RunTimesFile(unittest.TestCase):
    """A finished run writes its times to a file of its own, named by its start."""

    SOME_START = datetime(2026, 12, 11, 9, 30, 5, tzinfo=UTC)
    SOME_COMMIT = "0" * 40
    SOME_PID = 4242
    SOME_NAME = "20261211T093005Z-4242.json"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "battery-times"

    def _finished(self, *, quick=False, failed=False):
        b = battery.Battery(quick=quick, clock=iter([0.0, 1.25, 4.0]).__next__)
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            b.note("first")
            b.note("second")
            if failed:
                b.fail("some problem")
        return b

    def _record(self, b):
        with contextlib.redirect_stdout(io.StringIO()):
            return battery.run_record(
                b, started=self.SOME_START, commit=self.SOME_COMMIT, dirty=True
            )

    def test_record_names_the_run_and_each_step(self):
        self.assertEqual(
            self._record(self._finished()),
            {
                "started": "2026-12-11T09:30:05Z",
                "commit": self.SOME_COMMIT,
                "dirty": True,
                "mode": "full",
                "strict": False,
                "verdict": "pass",
                "seconds": 4.0,
                "steps": [["first", 1.25], ["second", 2.75]],
                "suites": {},
            },
        )

    def test_record_carries_a_quick_mode_and_a_failed_verdict(self):
        record = self._record(self._finished(quick=True, failed=True))
        self.assertEqual((record["mode"], record["verdict"]), ("quick", "fail"))

    def test_file_name_is_the_start_time_and_the_process(self):
        name = battery.run_file_name(self.SOME_START, self.SOME_PID)
        self.assertEqual(name, self.SOME_NAME)

    def test_a_run_is_written_as_one_json_file_in_a_new_folder(self):
        record = self._record(self._finished())
        path = battery.write_run(self.folder, self.SOME_NAME, record)
        self.assertEqual(path, self.folder / self.SOME_NAME)
        self.assertEqual(json.loads(path.read_text()), record)

    def test_an_existing_file_of_that_name_is_refused_and_kept(self):
        first = self._record(self._finished())
        battery.write_run(self.folder, self.SOME_NAME, first)
        with self.assertRaises(FileExistsError):
            battery.write_run(
                self.folder, self.SOME_NAME, self._record(self._finished(failed=True))
            )
        self.assertEqual(json.loads((self.folder / self.SOME_NAME).read_text()), first)

    def test_a_link_at_the_file_name_is_refused_and_its_target_untouched(self):
        self.folder.mkdir()
        target = self.folder.parent / "elsewhere"
        target.write_text("")
        (self.folder / self.SOME_NAME).symlink_to(target)
        with self.assertRaises(OSError):
            battery.write_run(
                self.folder, self.SOME_NAME, self._record(self._finished())
            )
        self.assertEqual(target.read_text(), "")

    def test_an_unwritable_folder_is_reported_and_does_not_raise(self):
        missing_parent = self.folder.parent / "absent" / "absent" / "battery-times"
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._record_times(
                self._finished(), self.SOME_START, missing_parent
            )
        self.assertIn(
            "The step times were not written to battery-times/", sink.getvalue()
        )


class ShellScriptsWaitForTheirChildren(unittest.TestCase):
    """A shell script starts no child that bash 3.2 never waits for."""

    def test_a_loop_or_an_argument_read_from_a_process_substitution_is_named(self):
        script = (
            "#!/bin/bash\n"
            "while read -r f; do :; done < <(find .)\n"
            "comm -12 <(sort a) <(sort b)\n"
            "tee >(wc -l)\n"
            "while read -r x; do n=${#x}; done < <(find .)\n"
            '[ "$#" -gt 0 ] && diff <(sort a) <(sort b)\n'
        )
        self.assertEqual(lint.process_substitutions(script), [2, 3, 4, 5, 6])

    def test_a_command_substitution_a_file_read_and_a_comment_are_not(self):
        script = (
            'while read -r f; do :; done <<< "$(find .)"\n'
            'text="$(<file)"\n'
            "# a note on < <(find .)\n"
            "[ 1 -lt 2 ] && (echo yes)\n"
        )
        self.assertEqual(lint.process_substitutions(script), [])

    def test_the_maintained_scripts_start_none(self):
        scripts = [
            *battery.shell_scripts(battery.ROOT / "harness"),
            *battery.shell_scripts(battery.ROOT / "tools"),
        ]
        found = {
            text.rel(script): lines
            for script in scripts
            if (lines := lint.process_substitutions(text.read_text(script)))
        }
        self.assertEqual(found, {})


class NamingRules(unittest.TestCase):
    """The naming rules of the testing brief that a scan can judge."""

    def problems_of(self, name, method="test_an_empty_ledger_is_refused"):
        source = f"class {name}(TestCase):\n    def {method}(self): ...\n"
        return lint.test_name_problems({"test_x.py": source})

    def test_a_noun_phrase_with_an_outcome_method_passes(self):
        for name in ("WriteGate", "AnswerFormat", "Testbed"):
            with self.subTest(name=name):
                self.assertEqual(self.problems_of(name), [])

    def test_an_acronym_that_opens_with_an_a_is_no_article(self):
        self.assertEqual(self.problems_of("ADRIndex"), [])

    def test_a_test_affix_at_either_end_is_named(self):
        for name in ("TestLedger", "LedgerTest", "LedgerTests"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.problems_of(name),
                    [f"test_x.py:1: class {name} carries a Test affix"],
                )

    def test_a_leading_article_is_named(self):
        for name in ("ALedger", "AnOldLedger", "TheLedger"):
            with self.subTest(name=name):
                self.assertEqual(
                    self.problems_of(name),
                    [f"test_x.py:1: class {name} starts with an article"],
                )

    def test_a_case_class_that_carries_tests_is_named(self):
        self.assertEqual(
            self.problems_of("LedgerCase"),
            ["test_x.py:1: class LedgerCase is named a base and carries tests"],
        )

    def test_a_method_of_two_words_is_named_as_a_topic(self):
        self.assertEqual(
            self.problems_of("Ledger", method="test_empty_input"),
            ["test_x.py:2: Ledger.test_empty_input names a topic, not an outcome"],
        )


class SharedByInheritance(unittest.TestCase):
    """What a test class may inherit: unittest's own classes, and nothing of the project."""

    A_TEST = "    def test_a_line_is_read(self): ...\n"

    @staticmethod
    def refused(place, name, base):
        return (
            f"{place}: test class {name} inherits {base}; what tests share is "
            "a function or an object the test holds"
        )

    def test_the_frameworks_own_classes_pass(self):
        for base in ("TestCase", "unittest.TestCase", "IsolatedAsyncioTestCase"):
            with self.subTest(base=base):
                source = f"class Reading({base}):\n{self.A_TEST}"

                self.assertEqual(lint.test_name_problems({"test_x.py": source}), [])

    def test_a_project_base_is_refused_where_it_is_inherited(self):
        source = (
            "class LedgerCase(TestCase): ...\n"
            f"class Reading(LedgerCase):\n{self.A_TEST}"
        )

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:2", "Reading", "LedgerCase")],
        )

    def test_a_base_the_scan_cannot_find_is_refused_too(self):
        # A class re-exported through a package is found under no module.
        source = f"class Reading(shared.LedgerCase):\n{self.A_TEST}"

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:1", "Reading", "shared.LedgerCase")],
        )

    def test_an_inherited_test_is_refused_however_its_class_is_imported(self):
        # The class defines no test itself, so only its found base tells.
        for imported, base in (
            ("import tests.support", "tests.support.Reads"),
            ("import tests.support as s", "s.Reads"),
            ("from tests import support", "support.Reads"),
            ("from tests import Reads", "Reads"),
        ):
            with self.subTest(imported=imported):
                modules = {
                    "tests/support.py": f"class Reads(TestCase):\n{self.A_TEST}",
                    "tests/test_x.py": f"{imported}\nclass FileReading({base}): ...\n",
                }

                self.assertEqual(
                    lint.test_name_problems(modules),
                    [self.refused("tests/test_x.py:2", "FileReading", base)],
                )

    def test_a_project_class_under_the_frameworks_name_is_refused(self):
        modules = {
            "tests/support.py": "class LedgerCase(unittest.TestCase): ...\n",
            "tests/test_x.py": "from tests.support import LedgerCase as TestCase\n"
            f"class Reading(TestCase):\n{self.A_TEST}",
        }

        self.assertEqual(
            lint.test_name_problems(modules),
            [self.refused("tests/test_x.py:2", "Reading", "TestCase")],
        )

    def test_a_mixin_beside_the_framework_class_is_refused(self):
        source = f"class Reads:\n{self.A_TEST}class FileReading(Reads, TestCase): ...\n"

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            [self.refused("test_x.py:3", "FileReading", "Reads")],
        )

    def test_a_class_without_tests_that_extends_a_test_case_is_refused(self):
        modules = {
            "tests/support.py": "class LedgerCase(TestCase): ...\n",
            "tests/test_x.py": "from tests.support import LedgerCase\n"
            "class RouteCase(LedgerCase): ...\n",
        }

        self.assertEqual(
            lint.test_name_problems(modules),
            [self.refused("tests/test_x.py:2", "RouteCase", "LedgerCase")],
        )

    def test_a_fake_that_another_fake_inherits_is_no_test_class(self):
        source = "class FakeClock: ...\nclass StoppedClock(FakeClock): ...\n"

        self.assertEqual(lint.test_name_problems({"test_x.py": source}), [])


A_READER_OF_A_LEDGER_CASE = {
    "tests/support.py": "class LedgerCase(TestCase): ...\n",
    "tests/test_x.py": "from tests.support import LedgerCase\n"
    "class Reading(LedgerCase):\n    def test_a_line_is_read(self): ...\n",
}


class StandingBases(unittest.TestCase):
    """The project classes tests still inherit, a list that only gets shorter."""

    def test_a_listed_base_may_still_be_inherited(self):
        standing = frozenset({"tests/support.py:LedgerCase"})

        self.assertEqual(
            lint.test_name_problems(A_READER_OF_A_LEDGER_CASE, standing), []
        )
        self.assertEqual(lint.stale_bases(A_READER_OF_A_LEDGER_CASE, standing), [])

    def test_a_listed_base_does_not_cover_another_class_of_its_name(self):
        modules = {
            "tests/support.py": "class LedgerCase(TestCase): ...\n",
            "tests/other.py": "class LedgerCase(TestCase): ...\n",
            "tests/test_x.py": "from tests import other, support\n"
            "class Reading(support.LedgerCase, other.LedgerCase): ...\n",
        }

        (problem,) = lint.test_name_problems(
            modules, frozenset({"tests/support.py:LedgerCase"})
        )

        self.assertIn("inherits other.LedgerCase", problem)

    def test_a_base_of_the_same_name_elsewhere_is_not_the_listed_one(self):
        standing = frozenset({"other/support.py:LedgerCase"})

        self.assertEqual(
            len(lint.test_name_problems(A_READER_OF_A_LEDGER_CASE, standing)), 1
        )

    def test_an_entry_nobody_inherits_any_more_has_to_leave(self):
        standing = frozenset({"tests/support.py:GoneCase"})

        self.assertEqual(
            lint.stale_bases(A_READER_OF_A_LEDGER_CASE, standing),
            [
                "tests/support.py:GoneCase is inherited by no test class: "
                "remove it from STANDING_BASES"
            ],
        )

    def test_a_case_that_carries_tests_is_named(self):
        source = (
            "class ReadingCase(TestCase):\n    def test_a_line_is_read(self): ...\n"
        )

        self.assertEqual(
            lint.test_name_problems({"test_x.py": source}),
            ["test_x.py:1: class ReadingCase is named a base and carries tests"],
        )


class PyramidLimit(unittest.TestCase):
    """The most tests of a suite that may start a process."""

    LIMIT = 5

    def problem(self, starting, limits=None):
        outcome = suite_runner.Outcome(ran=9, listed=9, failures=(), starting=starting)
        limits = {"a suite": self.LIMIT} if limits is None else limits
        return suites.pyramid_problem("a suite", outcome, limits)

    def test_a_suite_at_its_limit_holds_it(self):
        self.assertIsNone(self.problem(self.LIMIT))

    def test_one_more_test_that_starts_a_process_breaks_it(self):
        self.assertIn(f"the limit is {self.LIMIT}", self.problem(self.LIMIT + 1))

    def test_a_suite_without_a_limit_is_refused(self):
        self.assertIn("has no limit", self.problem(0, limits={}))

    def test_a_run_without_a_count_is_refused(self):
        self.assertIn("printed no count", self.problem(None))


class NamingCheck(unittest.TestCase):
    def test_a_named_problem_fails_the_step(self):
        root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, root)
        suite = root / "evals" / "tests" / "test_x.py"
        suite.parent.mkdir(parents=True)
        suite.write_text(
            "class TestX:\n    def test_an_x_is_kept(self): ...\n", encoding="utf-8"
        )
        b = battery.Battery(quick=False)
        failures = io.StringIO()

        with (
            mock.patch.object(lint, "ROOT", root),
            mock.patch.object(text, "ROOT", root),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(failures),
        ):
            lint.check_test_names(b)

        self.assertIn(
            "evals/tests/test_x.py:1: class TestX carries a Test affix",
            failures.getvalue(),
        )


class RunTimesFolder(unittest.TestCase):
    """The run files stay inside the checkout and out of git."""

    def test_a_link_in_place_of_the_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            link = Path(tmp) / "battery-times"
            link.symlink_to(elsewhere, target_is_directory=True)
            with self.assertRaises(OSError):
                battery.write_run(link, "a-run.json", {})
            self.assertEqual(list(elsewhere.iterdir()), [])

    def test_a_link_in_place_of_the_folder_above_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            elsewhere = Path(tmp) / "elsewhere"
            elsewhere.mkdir()
            link = Path(tmp) / ".scratch"
            link.symlink_to(elsewhere, target_is_directory=True)
            with self.assertRaises(OSError):
                battery.write_run(link / "battery-times", "a-run.json", {})
            self.assertEqual(list(elsewhere.iterdir()), [])

    def test_the_repository_ignores_a_run_file(self):
        # A run file git reported would be a pending change, and the push
        # gate would find no recorded pass for the tree.
        git = shutil.which("git")
        self.assertIsNotNone(git)
        run_file = text.rel(battery.TIMES_DIR / "some-run.json")
        ignored = subprocess.run(
            [str(git), "check-ignore", "-q", run_file],
            cwd=battery.ROOT,
            check=False,
        )
        self.assertEqual(ignored.returncode, 0)

    def test_the_placeholder_gate_stays_out_of_the_run_files(self):
        self.assertTrue(sync._outside_placeholder_scan(battery.TIMES_DIR.parent))


class SuiteStepVerdict(unittest.TestCase):
    """A suite step fails on a failed job and on a test count that differs from the listing."""

    def _reported(self, outcome):
        b = battery.Battery(quick=False)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            count = suites._tree_outcome_passes(b, "some tree", outcome)
        return b, count, out.getvalue() + err.getvalue()

    def test_every_listed_test_run_passes_with_the_count(self):
        b, count, _ = self._reported(suite_runner.Outcome(ran=5, listed=5, failures=()))
        self.assertEqual((b.failed, count), (False, "5"))

    def test_fewer_tests_run_than_listed_fails_the_step(self):
        b, count, printed = self._reported(
            suite_runner.Outcome(ran=4, listed=5, failures=())
        )
        self.assertEqual((b.failed, count), (True, None))
        self.assertIn("ran 4 of the 5 tests", printed)

    def test_no_test_run_fails_the_step(self):
        b, count, _ = self._reported(suite_runner.Outcome(ran=0, listed=0, failures=()))
        self.assertEqual((b.failed, count), (True, None))

    def test_a_failed_job_fails_the_step_and_shows_its_output_without_control_bytes(
        self,
    ):
        outcome = suite_runner.Outcome(
            ran=5, listed=5, failures=(("a\x1b[2Jjob", "it broke\x1b[2J here\n"),)
        )
        b, count, printed = self._reported(outcome)
        self.assertEqual((b.failed, count), (True, None))
        self.assertIn("it broke[2J here", printed)
        self.assertNotIn("\x1b", printed)

    def test_a_tree_whose_classes_cannot_be_listed_runs_in_order_and_says_so(self):
        b = battery.Battery(quick=False)
        sink = io.StringIO()
        with (
            mock.patch.object(suites, "tree_jobs", return_value=None),
            mock.patch.object(
                suites, "_discovered_suite_passes", return_value="7"
            ) as discovered,
            contextlib.redirect_stdout(sink),
        ):
            count = suites._tree_suite_passes(b, Path("/some/tree"), "some tree")
        self.assertEqual(count, "7")
        discovered.assert_called_once()
        self.assertIn("could not be listed; run in order", sink.getvalue())


class VerdictAfterTheTimes(unittest.TestCase):
    """The verdict is printed even when the report of the times fails."""

    def test_a_failing_times_report_still_prints_the_verdict(self):
        launcher = verify_harness_launcher
        with (
            mock.patch.object(launcher, "_run_steps"),
            mock.patch.object(launcher, "_step_times", side_effect=RuntimeError),
            mock.patch.object(launcher, "_verdict", return_value=0) as verdict,
            self.assertRaises(RuntimeError),
        ):
            launcher.main(["verify-harness.py"])
        verdict.assert_called_once()


class SuiteTimesReport(unittest.TestCase):
    """A step's suite jobs are kept under its title and summed into job time and wait."""

    def _battery(self):
        b = battery.Battery(quick=False, clock=iter([0.0, 9.0, 20.0]).__next__)
        with contextlib.redirect_stdout(io.StringIO()):
            b.note("tools unit suites")
            b.add_suite_times([("a: Slow", 6.0, True), ("a: Plain", 2.0, False)], 6.5)
            b.add_suite_times([("b: Other", 1.0, True)], 1.5)
            b.note("a step without suites")
        return b

    def test_runs_of_one_step_add_up_under_its_title(self):
        times = self._battery().suite_times()
        self.assertEqual(list(times), ["tools unit suites"])
        self.assertEqual(
            (times["tools unit suites"].work(), times["tools unit suites"].wall),
            (9.0, 8.0),
        )

    def test_the_record_holds_each_job_with_work_and_wait(self):
        with contextlib.redirect_stdout(io.StringIO()):
            record = battery.run_record(
                self._battery(), started=datetime.now(UTC), commit="", dirty=False
            )
        self.assertEqual(
            record["suites"],
            {
                "tools unit suites": {
                    "wall": 8.0,
                    "work": 9.0,
                    "jobs": [
                        ["a: Slow", 6.0, True],
                        ["a: Plain", 2.0, False],
                        ["b: Other", 1.0, True],
                    ],
                }
            },
        )

    def test_the_summary_states_wait_and_job_time_and_lists_the_slowest_job_first(self):
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._suite_times(self._battery())
        lines = sink.getvalue().splitlines()
        self.assertIn(
            "      8.0s waited for     9.0s of job time  tools unit suites "
            "(3 jobs, 2 beside others)",
            lines,
        )
        self.assertEqual(
            lines[lines.index("Slowest 3 suite jobs:") + 1],
            "      6.0s  a: Slow (tools unit suites, beside others)",
        )

    def test_a_run_without_suite_jobs_prints_no_summary(self):
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            verify_harness_launcher._suite_times(battery.Battery(quick=True))
        self.assertEqual(sink.getvalue(), "")


class ShippedScriptScan(unittest.TestCase):
    """The stdlib-only scan reads its loose scripts from the packager and the branch list."""

    A_PACKAGER = (
        'BUNDLED_PRODUCER_MODULES = ("init.py", "registry.py")\n'
        'copy(HERE / "marketplace/prune-retired.py", plugin_dir / "prune-retired.py")\n'
        'copy(HERE / "rules-file/refresh.py", rules_file / "refresh.py")\n'
        'copy(HERE / "retired-paths.txt", plugin_dir / "retired-paths.txt")\n'
        'copy(elsewhere / "not-bundled.py", plugin_dir)\n'
        'HOOKS = (PluginHook(HERE / "marketplace/notice.py", "SessionStart"),)\n'
    )
    A_BRANCH_LIST = (
        "# The installer.\n"
        "LICENSE LICENSE\n"
        "harness/init.py harness/init.py\n"
        "harness/agent-team-branch/channels.txt harness/CHANNELS\n"
        "harness/core harness/core\n"
    )

    def test_the_packager_names_every_script_a_plugin_bundles(self):
        self.assertEqual(
            lint.bundled_script_names(self.A_PACKAGER),
            [
                "init.py",
                "marketplace/notice.py",
                "marketplace/prune-retired.py",
                "registry.py",
                "rules-file/refresh.py",
            ],
        )

    def test_each_bundled_script_is_held_under_the_folder_it_ships_to(self):
        self.assertEqual(
            lint.bundled_folders(self.A_PACKAGER),
            {
                "plugin_dir": [
                    "init.py",
                    "marketplace/prune-retired.py",
                    "registry.py",
                ],
                "rules_file": ["rules-file/refresh.py"],
                lint.PLUGIN_HOOKS_FOLDER: ["marketplace/notice.py"],
            },
        )

    def test_a_bundle_list_that_is_absent_or_in_another_form_is_refused(self):
        for source in (
            'copy(HERE / "tool.py", plugin_dir / "tool.py")\n',
            "BUNDLED_PRODUCER_MODULES = ()\n",
            'BUNDLED_PRODUCER_MODULES = ["init.py"]\n',
            'BUNDLED_PRODUCER_MODULES = ("init.py", A_NAME)\n',
            'BUNDLED_PRODUCER_MODULES = tuple(sorted(["init.py"]))\n',
        ):
            with self.subTest(source=source), self.assertRaises(lint.ScanSetError):
                lint.bundled_folders(source)

    def test_a_script_the_packager_names_outside_a_copy_is_refused(self):
        source = self.A_PACKAGER + 'LOOSE = HERE / "marketplace/loose.py"\n'
        with self.assertRaisesRegex(lint.ScanSetError, "marketplace/loose.py"):
            lint.bundled_folders(source)

    def test_a_branch_line_without_two_paths_is_refused(self):
        for line in ("harness/init.py", "harness/init.py harness/init.py extra"):
            with (
                self.subTest(line=line),
                self.assertRaisesRegex(lint.ScanSetError, "harness/init.py"),
            ):
                lint.branch_entries(f"LICENSE LICENSE\n{line}\n")

    def a_branch_tree(self, files):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for name, content in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(content, encoding="utf-8")
        return root

    def test_a_path_the_branch_list_names_that_is_absent_is_refused(self):
        root = self.a_branch_tree({"harness/tool.py": ""})
        listed = "harness/tool.py harness/tool.py\nharness/gone harness/gone\n"
        with self.assertRaisesRegex(lint.ScanSetError, "harness/gone"):
            lint.branch_scripts(root, listed)

    def test_the_check_fails_on_a_branch_list_that_names_an_absent_path(self):
        root = self.a_branch_tree({"paths.txt": "harness/gone harness/gone\n"})
        b = battery.Battery(quick=True)
        with (
            mock.patch.object(lint, "BRANCH_PATHS", root / "paths.txt"),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as sink,
        ):
            lint.check_stdlib_only(b)
        self.assertTrue(b.failed)
        self.assertIn("harness/gone", sink.getvalue())

    def test_the_branch_list_names_the_scripts_and_the_folders_it_carries(self):
        self.assertEqual(
            lint.branch_sources(self.A_BRANCH_LIST),
            [
                "LICENSE",
                "harness/init.py",
                "harness/agent-team-branch/channels.txt",
                "harness/core",
            ],
        )

    def test_the_real_scan_covers_the_installer_and_the_plugin_scripts(self):
        scanned = {path for path, _ in lint.shipped_scripts()}
        for name in (
            "init.py",
            "materialize.py",
            "own_changes.py",
            "refresh-gitignore.py",
            "marketplace/prune-retired.py",
            "marketplace/engines-notice.py",
        ):
            self.assertIn(ROOT / name, scanned, name)

    def test_an_import_of_a_module_that_does_not_ship_beside_the_script_is_a_hit(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "tool.py"
            script.write_text("import json\nimport yaml\nimport registry\n")
            hits = lint.script_import_hits([(script, {"registry"})])
            beside = lint.script_import_hits([(script, {"registry", "yaml"})])
        self.assertEqual(len(hits), 1)
        self.assertIn("imports 'yaml'", hits[0])
        self.assertEqual(beside, [])

    def test_a_module_of_the_same_folder_that_the_branch_leaves_out_is_a_hit(self):
        # The folder holds the module on main; the branch does not carry it.
        root = self.a_branch_tree(
            {
                "harness/tool.py": "import carried\nimport left_out\n",
                "harness/carried.py": "",
                "harness/left_out.py": "",
            }
        )
        listed = (
            "harness/tool.py harness/tool.py\nharness/carried.py harness/carried.py\n"
        )
        hits = lint.script_import_hits(lint.branch_scripts(root, listed))
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("tool.py:2: imports 'left_out'", hits[0])

    def test_a_module_the_branch_carries_in_another_folder_is_a_hit(self):
        root = self.a_branch_tree(
            {"harness/tool.py": "import other\n", "harness/sub/other.py": ""}
        )
        listed = "harness/tool.py harness/tool.py\nharness/sub/other.py lib/other.py\n"
        hits = lint.script_import_hits(lint.branch_scripts(root, listed))
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("imports 'other'", hits[0])

    def test_a_plugin_script_does_not_see_a_module_of_another_plugin_folder(self):
        places = dict(lint.shipped_scripts())
        self.assertNotIn("registry", places[ROOT / "rules-file/refresh-chapters.py"])
        self.assertIn("registry", places[ROOT / "init.py"])


class RootGitignore(unittest.TestCase):
    """The root .gitignore names the local files the tools and the system leave behind."""

    def test_the_committed_root_gitignore_holds(self):
        text = (ROOT.parent / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(sync.root_gitignore_problems(text), [])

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


class RetiredPathsCheck(unittest.TestCase):
    """The retired-paths check fails on a reintroduced entry, an uncovered deletion, and a tagless strict checkout."""

    def _run(self, strict, produced_now, retired, describe_rc=0):
        import contextlib
        import io
        import subprocess as sp
        import unittest.mock as mock

        import retired_paths

        b = battery.Battery(quick=False, strict=strict)
        describe = sp.CompletedProcess([], describe_rc, stdout=SOME_TAG, stderr="")
        sink = io.StringIO()
        with (
            mock.patch.object(
                retired_paths, "produced_paths", return_value=produced_now
            ),
            mock.patch.object(retired_paths, "retired_since", return_value=retired),
            mock.patch.object(sync.subprocess, "run", return_value=describe),
            # The floor's own check has its own class below.
            mock.patch.object(sync, "check_upgrade_floor"),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            sync.check_retired_paths(b)
        return b.failed, sink.getvalue()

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
        b = battery.Battery(quick=False, strict=strict)
        sink = io.StringIO()
        with (
            mock.patch.object(sync, "_git_lines", return_value=date_lines),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            sync.check_upgrade_floor(b)
        return b.failed, sink.getvalue()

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
        b = battery.Battery(quick=False, strict=False)
        sink = io.StringIO()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "CHANGELOG.md"
            if text is not None:
                path.write_text(text, encoding="utf-8")
            with (
                mock.patch.object(sync.changelog, "CHANGELOG", path),
                contextlib.redirect_stdout(sink),
                contextlib.redirect_stderr(sink),
            ):
                sync.check_release_list(b)
        return b.failed, sink.getvalue()

    def _current_heading(self):
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        date = (ROOT / "VERSION-DATE").read_text(encoding="utf-8").strip()
        return f"## [{version}] - {date}\n"

    def test_a_changelog_headed_by_the_current_release_passes(self):
        failed, _ = self._run("## [Unreleased]\n\n" + self._current_heading())
        self.assertFalse(failed)

    def test_a_changelog_without_the_current_release_fails(self):
        failed, out = self._run("## [Unreleased]\n\n## [0.0.1] - 2026-01-01\n")
        self.assertTrue(failed)
        self.assertIn("release-version.sh stamps", out)

    def test_a_missing_changelog_fails(self):
        failed, out = self._run(None)
        self.assertTrue(failed)
        self.assertIn("CHANGELOG.md missing", out)

    def test_the_committed_changelog_passes(self):
        b = battery.Battery(quick=False, strict=False)
        with contextlib.redirect_stdout(io.StringIO()):
            sync.check_release_list(b)
        self.assertFalse(b.failed)


class StrictToolPresence(unittest.TestCase):
    """A missing or non-running lint tool fails under --strict and skips without it."""

    def _failed_when_absent(self, check, strict, on_path=False):
        """Run one check with the tool absent, or on PATH but failing to exec when on_path."""
        import contextlib
        import io
        import unittest.mock as mock

        b = battery.Battery(quick=False, strict=strict)
        sink = io.StringIO()
        which = SOME_MYPY_PATH if on_path else None
        with (
            mock.patch.object(lint.shutil, "which", return_value=which),
            mock.patch.object(
                lint.subprocess, "run", side_effect=FileNotFoundError(2, "No such file")
            ),
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            check(b)
        return b.failed

    _GATED = (
        lint.check_bandit,
        lint.check_shellcheck,
        lint.check_ruff_format,
        lint.check_ruff_lint,
        lint.check_mypy,
    )

    def test_missing_tool_fails_under_strict(self):
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertTrue(self._failed_when_absent(check, strict=True))

    def test_missing_tool_only_skips_without_strict(self):
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertFalse(self._failed_when_absent(check, strict=False))

    def test_a_tool_on_path_that_does_not_exec_is_treated_as_missing(self):
        # A pipx shim whose venv interpreter was removed is found by PATH lookup
        # yet raises ENOENT on exec; the verdict must match a missing tool.
        for check in self._GATED:
            with self.subTest(check=check.__name__):
                self.assertTrue(
                    self._failed_when_absent(check, strict=True, on_path=True)
                )
                self.assertFalse(
                    self._failed_when_absent(check, strict=False, on_path=True)
                )


class MypyScope(unittest.TestCase):
    """The mypy step reads its scope from the root pyproject and always checks the entries."""

    def test_scope_is_a_list_from_pyproject(self):
        self.assertIsInstance(lint._mypy_scope(), list)

    def test_an_empty_scope_still_checks_every_entry_module(self):
        import contextlib
        import io
        import types
        import unittest.mock as mock

        b = battery.Battery(quick=False, strict=True)
        sink = io.StringIO()
        clean = types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with (
            mock.patch.object(lint.shutil, "which", return_value=SOME_MYPY_PATH),
            mock.patch.object(lint, "_mypy_scope", return_value=[]),
            mock.patch.object(lint.subprocess, "run", return_value=clean) as run,
            contextlib.redirect_stdout(sink),
            contextlib.redirect_stderr(sink),
        ):
            lint.check_mypy(b)
        self.assertFalse(b.failed)
        # The first call is the presence probe; every entry module follows it.
        self.assertEqual(run.call_count, 1 + len(lint.ENTRY_MODULES))
        self.assertEqual(
            [c.args[0] for c in run.call_args_list],
            [["mypy", "--version"], *(["mypy", entry] for entry in lint.ENTRY_MODULES)],
        )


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
        import contextlib
        import io
        import unittest.mock as mock

        b = battery.Battery(quick=False, strict=True)
        err = io.StringIO()
        with (
            mock.patch.object(suites, "ROOT", Path(root)),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(err),
        ):
            suites.check_pod_toolchain_pins(b)
        return b.failed, err.getvalue()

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

    def test_real_repo_pins_agree(self):
        failed, err = self._run(text.ROOT)
        self.assertFalse(failed, err)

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


class ImportBoundaries(unittest.TestCase):
    """The import-boundary check passes on the real tree and names a forbidden edge by file and line."""

    def _run(self, here):
        import contextlib
        import io
        import unittest.mock as mock

        # The check resolves each file before relative_to(ROOT), so an
        # unresolved macOS tempdir would fall outside the patched root.
        here = Path(here).resolve()
        b = battery.Battery(quick=False, strict=True)
        err = io.StringIO()
        with (
            mock.patch.object(lint, "HERE", here),
            mock.patch.object(text, "ROOT", here),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(err),
        ):
            lint.check_import_boundaries(b)
        return b.failed, err.getvalue()

    def _copy_trees(self, root):
        # The gate fails on a table entry with no file, so both trees are copied.
        import shutil

        ignore = shutil.ignore_patterns("__pycache__")
        scripts = Path(root) / "core/scripts/agent-team"
        shutil.copytree(lint.HERE / "core/scripts/agent-team", scripts, ignore=ignore)
        shutil.copytree(
            lint.HERE / "verify_harness", Path(root) / "verify_harness", ignore=ignore
        )
        return scripts

    def test_real_repo_graph_is_intact(self):
        failed, err = self._run(lint.HERE)
        self.assertFalse(failed, err)

    def test_a_forbidden_edge_fails_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as td:
            scripts = self._copy_trees(td)
            routing = scripts / "handoff/routing.py"
            routing.write_text(
                "from .view import render_view\n" + routing.read_text(),
                encoding="utf-8",
            )
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("handoff/routing.py:1", err)
            self.assertIn("handoff.view", err)

    def test_bare_import_in_entry_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            scripts = self._copy_trees(td)
            entry = scripts / "handoff.py"
            entry.write_text("import handoff\n" + entry.read_text(), encoding="utf-8")
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("submodule-form", err)
            self.assertIn("resolves to the entry itself", err)

    def test_a_module_missing_from_the_table_fails(self):
        with tempfile.TemporaryDirectory() as td:
            self._copy_trees(td)
            scripts = Path(td) / "core/scripts/agent-team"
            (scripts / "newthing.py").write_text("x = 1\n", encoding="utf-8")
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("newthing.py", err)

    def test_a_leaf_importing_the_aggregator_fails_with_its_file_and_line(self):
        with tempfile.TemporaryDirectory() as td:
            self._copy_trees(td)
            leaf = Path(td) / "verify_harness/text.py"
            leaf.write_text(
                "from verify_harness.battery import Battery\n" + leaf.read_text(),
                encoding="utf-8",
            )
            failed, err = self._run(td)
            self.assertTrue(failed)
            self.assertIn("verify_harness/text.py:1", err)
            self.assertIn("verify_harness.battery", err)


class AnnotationProbe(unittest.TestCase):
    """The probe imports a scripts tree and evaluates every annotation on this interpreter."""

    PROBE = ROOT / "verify_harness" / "probe_annotations.py"

    GUARDED_IMPORT = (
        "try:\n"
        "    from engine import Config\n"
        "except ImportError:\n"
        "    pass\n\n"
        "if TYPE_CHECKING:\n"
        "    from engine import Config\n\n\n"
    )

    def probe(self, source, *, by_path=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        scripts = Path(tmp.name)
        (scripts / "entry.py").write_text(source, encoding="utf-8")
        (scripts / "engine").mkdir()
        (scripts / "engine" / "__init__.py").write_text(
            "class Config:\n    pass\n", encoding="utf-8"
        )
        entry = str(scripts / "entry.py")
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(self.PROBE),
                str(scripts),
                entry,
                *(["--by-path", entry] if by_path else []),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_a_stub_only_generic_in_a_signature_fails_the_probe(self):
        done = self.probe(
            "import argparse\n\n\n"
            "def build(sub: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:\n"
            "    return None\n"
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("entry.py: TypeError", done.stdout)

    def test_a_signature_that_evaluates_passes_the_probe(self):
        done = self.probe(
            "import re\n\n\n"
            "def build(pattern: re.Pattern[str]) -> list[str]:\n"
            "    return []\n"
        )

        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("1 annotated objects across 1 modules", done.stdout)

    def test_a_name_bound_only_under_a_guarded_import_fails_the_by_path_load(self):
        done = self.probe(
            "from typing import TYPE_CHECKING\n\n"
            + self.GUARDED_IMPORT
            + "def build(config: Config) -> None:\n    return None\n",
            by_path=True,
        )

        self.assertEqual(done.returncode, 1)
        self.assertIn("entry.py (loaded by path): NameError", done.stdout)

    def test_the_string_form_of_a_guarded_name_passes_the_by_path_load(self):
        done = self.probe(
            "from typing import TYPE_CHECKING\n\n"
            + self.GUARDED_IMPORT
            + 'def build(config: "Config") -> None:\n    return None\n',
            by_path=True,
        )

        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("1 of them loaded by path as well", done.stdout)


def _load_launcher():
    spec = importlib.util.spec_from_file_location(
        "verify_harness_launcher", ROOT / "verify-harness.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _normalized(label):
    return "".join(ch for ch in re.sub(r"\(.*?\)", "", label).lower() if ch.isalnum())


def _header_steps(source):
    """Return the header's (id, label) pairs in step order, read from both columns."""
    header = source.split('"""')[1]
    table = header.split("re-enumerating:\n", 1)[1].split("\n\n", 1)[0]
    steps = []
    for line in table.splitlines():
        for column in (line[:41], line[41:]):
            match = re.match(r"^\s*(\d)([a-z]*)\s+(.+?)\s*$", column)
            if match:
                steps.append(((int(match.group(1)), match.group(2)), match.group(3)))
    return [label for _, label in sorted(steps, key=lambda step: step[0])]


def _dispatched_titles(source):
    """Return the note title of every step `_run_steps` dispatches, in order."""
    launcher = {
        n.name: n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)
    }
    return _titles_in(launcher["_run_steps"], launcher)


def _titles_in(function, launcher):
    titles = []
    for call in (
        s.value
        for s in function.body
        if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)
    ):
        if isinstance(call.func, ast.Attribute):
            titles.append(call.args[0].value)
        elif call.func.id in launcher:
            titles.extend(_titles_in(launcher[call.func.id], launcher))
        else:
            titles.append(_note_title(call.func.id))
    return titles


def _note_title(function_name):
    for path in (ROOT / "verify_harness" / "checks").glob("*.py"):
        for node in ast.parse(path.read_text()).body:
            if isinstance(node, ast.FunctionDef) and node.name == function_name:
                for call in ast.walk(node):
                    if (
                        isinstance(call, ast.Call)
                        and isinstance(call.func, ast.Attribute)
                        and call.func.attr == "note"
                    ):
                        argument = call.args[0]
                        if isinstance(argument, ast.JoinedStr):
                            argument = argument.values[0]
                        return argument.value
    raise AssertionError(f"no note title for {function_name}")


class LauncherHeader(unittest.TestCase):
    def test_the_header_lists_every_dispatched_step_in_order(self):
        source = (ROOT / "verify-harness.py").read_text()
        labels = _header_steps(source)
        titles = _dispatched_titles(source)
        self.assertEqual(len(labels), len(titles))
        for label, title in zip(labels, titles, strict=True):
            self.assertTrue(
                _normalized(title).startswith(_normalized(label)), (label, title)
            )


class LauncherVerdict(unittest.TestCase):
    def test_an_unknown_flag_is_a_usage_failure_with_exit_two(self):
        launcher = _load_launcher()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = launcher.main(["verify-harness.py", "--bogus"])
        self.assertEqual(code, 2)
        self.assertTrue(err.getvalue().startswith("FAIL: usage:"))

    def test_a_failed_run_ends_with_the_verdict_line(self):
        launcher = _load_launcher()
        b = battery.Battery(quick=False)
        b.failed = True
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            code = launcher._verdict(b)
        self.assertEqual(code, 1)
        self.assertIn("FAIL: verify-harness: see failures above", err.getvalue())


class ShippedProseGates(unittest.TestCase):
    def _run(self, check, layer_text, suffix=".md"):
        import tempfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as td:
            layer = Path(td) / "core"
            skill = layer / ".claude" / "skills" / "one"
            skill.mkdir(parents=True)
            (skill / f"SKILL{suffix}").write_text(layer_text, encoding="utf-8")
            b = battery.Battery(quick=False)
            err = io.StringIO()
            with (
                mock.patch.object(sync, "LAYERS", (layer,)),
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(err),
            ):
                check(b)
            return b.failed, err.getvalue()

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

    def test_the_live_tree_passes_both_gates(self):
        for check in (
            sync.check_prose_self_containment,
            sync.check_runtime_number_free_prose,
        ):
            b = battery.Battery(quick=False)
            with (
                contextlib.redirect_stdout(io.StringIO()),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                check(b)
            self.assertFalse(b.failed, check.__name__)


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


class TomlMirror(unittest.TestCase):
    """A TOML mirror holds the base body as its `instructions` string, under a pinned head."""

    DESCRIPTION = "Reviews a sample."
    BODY = "\n# Sample\n\nRead [the rules](../skills/handoff-routing/SKILL.md).\n"
    MIRROR_BODY = BODY.replace(text.LOCAL_SKILL_LINK, text.SIBLING_SKILL_LINK)
    HEAD = (
        f'description = "{DESCRIPTION}"\n'
        'agent_type = "subagent"\n'
        f'active_model = "{sync.VIBE_MODEL_PIN}"\n'
        'enabled_tools = ["read_file", "bash"]\n'
    )

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        base_path = Path(td.name) / "sample.md"
        base_path.write_text(
            f"---\nname: sample\ndescription: {self.DESCRIPTION}\n---{self.BODY}",
            encoding="utf-8",
        )
        self.base = sync._AgentFile.load(base_path)
        self.mirror = Path(td.name) / sync.VIBE_AGENTS / "sample.toml"
        self.mirror.parent.mkdir(parents=True)

    def _write(self, head=HEAD, body=MIRROR_BODY):
        self.mirror.write_text(f"{head}instructions = '''{body}'''\n", encoding="utf-8")

    def _parity(self):
        return sync._mirror_problems(self.base, self.mirror)

    def _vocabulary(self):
        return sync._frontmatter_problems(self.mirror, sync.VIBE_AGENTS)

    def test_a_rendered_mirror_matches_its_base(self):
        self._write()
        self.assertEqual(self._parity(), [])
        self.assertEqual(self._vocabulary(), [])

    def test_instructions_one_byte_off_the_base_fail_parity(self):
        self._write(body=self.MIRROR_BODY.replace("Sample", "Sampl"))
        problems = self._parity()
        self.assertEqual(len(problems), 1)
        self.assertIn("agent body drift", problems[0])

    def test_a_dropped_trailing_newline_fails_parity(self):
        self._write(body=self.MIRROR_BODY.removesuffix("\n"))
        self.assertIn("agent body drift", self._parity()[0])

    def test_an_unrewritten_skill_link_fails_parity(self):
        self._write(body=self.BODY)
        self.assertIn("un-rewritten skill link", self._parity()[0])

    def test_a_reworded_description_fails_parity(self):
        self._write(head=self.HEAD.replace(self.DESCRIPTION, "Reviews."))
        problems = self._parity()
        self.assertEqual(len(problems), 1)
        self.assertIn("agent description drift", problems[0])

    def test_a_mirror_that_does_not_parse_fails_parity_and_vocabulary(self):
        self.mirror.write_text("description = \n", encoding="utf-8")
        self.assertIn("does not parse as TOML", self._parity()[0])
        self.assertIn("does not parse as TOML", self._vocabulary()[0])

    def test_an_unknown_head_key_is_out_of_vocabulary(self):
        self._write(head=self.HEAD + "toolCallBudget = 27\n")
        problems = self._vocabulary()
        self.assertEqual(len(problems), 1)
        self.assertIn("out-of-vocabulary head key `toolCallBudget`", problems[0])

    def test_a_head_that_is_not_a_subagent_fails(self):
        self._write(head=self.HEAD.replace('"subagent"', '"agent"'))
        self.assertIn("`agent_type` is not", self._vocabulary()[0])

    def test_a_head_without_a_tool_list_fails(self):
        self._write(
            head=self.HEAD.replace('enabled_tools = ["read_file", "bash"]\n', "")
        )
        self.assertIn("no `enabled_tools` list", self._vocabulary()[0])

    def test_a_tool_name_vibe_does_not_have_fails(self):
        self._write(head=self.HEAD.replace('"bash"', '"grep"'))
        self.assertIn("unknown Vibe tool `grep`", self._vocabulary()[0])

    def test_instructions_over_the_vibe_limit_fail(self):
        self._write(body="x" * (sync.VIBE_INSTRUCTION_CHARS + 1))
        self.assertIn("Vibe rejects a subagent above", self._vocabulary()[0])

    def test_every_mirror_surface_has_a_vocabulary_pin(self):
        for agents_dir, _ in sync.AGENT_SURFACES:
            with self.subTest(agents_dir=agents_dir):
                self.assertIn(agents_dir, sync.FRONTMATTER_VOCABULARY)

    def test_the_variant_gate_reads_the_toml_model_key(self):
        self._write()
        self.assertEqual(sync._mirror_model_pin(self.mirror), sync.VIBE_MODEL_PIN)

    def test_a_head_on_another_alias_fails(self):
        self._write(head=self.HEAD.replace(sync.VIBE_MODEL_PIN, ANOTHER_VIBE_ALIAS))
        problems = self._vocabulary()
        self.assertEqual(len(problems), 1)
        self.assertIn("this surface runs one model", problems[0])

    def test_a_head_without_a_model_pin_fails(self):
        self._write(
            head=self.HEAD.replace(f'active_model = "{sync.VIBE_MODEL_PIN}"\n', "")
        )
        self.assertIn("`active_model` is not", self._vocabulary()[0])


class SkillsFolders(unittest.TestCase):
    """A sample holds its skills in the home and an equal copy for Claude Code, in real files."""

    HOME = ".agents/skills"
    COPY = ".claude/skills"
    A_SKILL = "tdd-workflow/SKILL.md"

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.project = Path(td.name)
        for folder in (self.HOME, self.COPY):
            self.hold(folder)

    def hold(self, folder, text="# a skill\n"):
        path = self.project / folder / self.A_SKILL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def problems(self):
        return sync._skills_folder_problems(self.project, "samples/x")

    def record_the_copy(self):
        rule = sync.skills_tree.rule()
        copy = self.project / self.COPY
        digests = {rel: rule.file_digest(copy / rel) for rel in rule.skill_files(copy)}
        (copy / rule.COPY_RECORD).write_text(
            rule.copy_record_text(digests), encoding="utf-8"
        )

    def test_the_home_with_an_equal_recorded_copy_passes(self):
        self.record_the_copy()
        self.assertEqual(self.problems(), [])

    def test_a_copy_without_its_record_fails(self):
        # The next install reads the record to tell a stale file from an
        # edited one; a sample without it was installed some other way.
        (problem,) = self.problems()
        self.assertIn(
            f"samples/x/{self.COPY}/.copy-of-agents-skills does not record", problem
        )

    def test_a_link_at_either_folder_fails(self):
        # The link Codex once reached the skills through passed this check.
        for folder, other in ((self.HOME, self.COPY), (self.COPY, self.HOME)):
            with self.subTest(folder=folder):
                shutil.rmtree(self.project / folder)
                (self.project / folder).symlink_to(f"../{other}")
                (problem,) = self.problems()
                self.assertIn(f"samples/x/{folder} is a symbolic link", problem)
                (self.project / folder).unlink()
                self.hold(folder)

    def test_a_missing_folder_fails(self):
        for folder in (self.HOME, self.COPY):
            with self.subTest(folder=folder):
                shutil.rmtree(self.project / folder)
                (problem,) = self.problems()
                self.assertIn(f"samples/x/{folder} is no directory", problem)
                self.hold(folder)

    def test_a_copy_that_differs_fails_naming_the_file(self):
        self.hold(self.COPY, "# edited\n")
        (problem,) = self.problems()
        self.assertIn(f"first in {self.A_SKILL}", problem)
        self.hold(self.COPY)
        (self.project / self.COPY / "extra.md").write_text("x", encoding="utf-8")
        (problem,) = self.problems()
        self.assertIn("first in extra.md", problem)


class CodexMirror(unittest.TestCase):
    """A Codex mirror holds the body as `developer_instructions`, under a head of four keys."""

    DESCRIPTION = "Reviews a sample."
    BODY = "\n# Sample\n\nOne body.\n"
    HEAD = (
        'name = "sample"\n'
        f'description = "{DESCRIPTION}"\n'
        f'model = "{sync.CODEX_ROUTINE_TIER_PIN}"\n'
        f'model_reasoning_effort = "{sync.CODEX_EFFORT_PIN}"\n'
    )

    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        layer = Path(td.name)
        self.base_path = layer / sync.CLAUDE_AGENTS / "sample.md"
        self.mirror = layer / sync.CODEX_AGENTS / "sample.toml"
        self.base_path.parent.mkdir(parents=True)
        self.mirror.parent.mkdir(parents=True)
        self._write_base("claude-sonnet-5-5")

    def _write_base(self, model):
        self.base_path.write_text(
            f"---\nname: sample\ndescription: {self.DESCRIPTION}\n"
            f"model: {model}\n---{self.BODY}",
            encoding="utf-8",
        )

    def _write(self, head=HEAD, key="developer_instructions"):
        self.mirror.write_text(f"{head}{key} = '''{self.BODY}'''\n", encoding="utf-8")

    def _parity(self):
        return sync._mirror_problems(sync._AgentFile.load(self.base_path), self.mirror)

    def _vocabulary(self):
        return sync._frontmatter_problems(self.mirror, sync.CODEX_AGENTS)

    def test_a_rendered_mirror_matches_its_base(self):
        self._write()
        self.assertEqual(self._parity(), [])
        self.assertEqual(self._vocabulary(), [])

    def test_a_body_under_the_key_of_another_tool_fails_both_checks(self):
        # Codex drops a file that carries a key it does not know.
        self._write(key="instructions")
        self.assertIn("no `developer_instructions` string", self._parity()[0])
        self.assertIn(
            "out-of-vocabulary head key `instructions`", self._vocabulary()[0]
        )

    def test_a_key_codex_does_not_know_is_out_of_vocabulary(self):
        for line in ("toolCallBudget = 27\n", 'sandbox_mode = "read-only"\n'):
            with self.subTest(line=line):
                self._write(head=self.HEAD + line)
                problems = self._vocabulary()
                self.assertEqual(len(problems), 1)
                self.assertIn("out-of-vocabulary head key", problems[0])

    def test_a_name_that_is_not_the_file_stem_fails(self):
        self._write(head=self.HEAD.replace('"sample"', '"Sample"'))
        self.assertIn("`name` is not the file stem `sample`", self._vocabulary()[0])

    def test_a_base_on_the_higher_tier_takes_the_higher_pin(self):
        for family in sync.CODEX_HIGHER_TIER_FAMILIES:
            with self.subTest(family=family):
                self._write_base(f"claude-{family}-5-5")
                self._write()
                problems = self._vocabulary()
                self.assertEqual(len(problems), 1)
                self.assertIn(
                    f'`model` is not "{sync.CODEX_HIGHER_TIER_PIN}"', problems[0]
                )
                self._write(
                    head=self.HEAD.replace(
                        sync.CODEX_ROUTINE_TIER_PIN, sync.CODEX_HIGHER_TIER_PIN
                    )
                )
                self.assertEqual(self._vocabulary(), [])

    def test_a_routine_base_on_the_higher_pin_fails(self):
        self._write(
            head=self.HEAD.replace(
                sync.CODEX_ROUTINE_TIER_PIN, sync.CODEX_HIGHER_TIER_PIN
            )
        )
        self.assertIn(
            f'`model` is not "{sync.CODEX_ROUTINE_TIER_PIN}"', self._vocabulary()[0]
        )

    def test_another_effort_level_fails(self):
        self._write(head=self.HEAD.replace(f'"{sync.CODEX_EFFORT_PIN}"', '"high"'))
        self.assertIn("`model_reasoning_effort` is not", self._vocabulary()[0])

    def test_the_variant_gate_reads_the_codex_model_key(self):
        self._write()
        self.assertEqual(
            sync._mirror_model_pin(self.mirror), sync.CODEX_ROUTINE_TIER_PIN
        )


class VariantRule(unittest.TestCase):
    """The tier variant pins the other tier, on the base and on every mirror."""

    BODY = "\n# Implementer\n\nOne body.\n"

    def _agent(self, path, **keys):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.name.endswith(sync.TOML_MIRROR_SUFFIX):
            surface = sync._mirror_surface(path)
            path.write_text(
                f'{sync.TOML_MODEL_KEYS[surface]} = "{keys["model"]}"\n'
                f"{sync.TOML_BODY_KEYS[surface]} = '''{self.BODY}'''\n",
                encoding="utf-8",
            )
            return
        front = "\n".join(f"{k}: {v}" for k, v in keys.items())
        path.write_text(f"---\n{front}\n---{self.BODY}", encoding="utf-8")

    def _layer(
        self,
        td,
        variant_model="claude-sonnet-5-5",
        variant_effort="medium",
        mirror_pin="Sonnet",
    ):
        layer = Path(td) / "stack"
        agents = layer / sync.CLAUDE_AGENTS
        self._agent(
            agents / "feature-implementer.md",
            name="feature-implementer",
            model="claude-opus-5-5",
            effort="medium",
        )
        self._agent(
            agents / "code-quality-reviewer.md",
            name="code-quality-reviewer",
            model="claude-sonnet-5-5",
            effort="medium",
        )
        keys = {
            "name": "feature-implementer-routine",
            "variant-of": "feature-implementer",
            "model": variant_model,
        }
        if variant_effort:
            keys["effort"] = variant_effort
        self._agent(agents / "feature-implementer-routine.md", **keys)
        for mirror_dir, suffix in sync.MIRROR_SURFACES:
            self._agent(
                layer / mirror_dir / f"feature-implementer{suffix}", model="Opus"
            )
            self._agent(
                layer / mirror_dir / f"code-quality-reviewer{suffix}", model="Sonnet"
            )
            self._agent(
                layer / mirror_dir / f"feature-implementer-routine{suffix}",
                model=mirror_pin,
            )
        base = sync._AgentFile.load(agents / "feature-implementer-routine.md")
        return layer, base

    def _one_model_layer(self, td, variant_pin):
        """Build the layer, then put one surface on a single model."""
        layer, base = self._layer(td)
        suffix = dict(sync.MIRROR_SURFACES)[sync.VIBE_AGENTS]
        surface = layer / sync.VIBE_AGENTS
        for name in ("feature-implementer", "code-quality-reviewer"):
            self._agent(surface / f"{name}{suffix}", model=THE_ONE_MODEL)
        self._agent(surface / f"feature-implementer-routine{suffix}", model=variant_pin)
        return layer, base

    def test_a_variant_on_the_other_tier_passes(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(sync._variant_problems(*self._layer(td)), [])

    def test_a_variant_on_a_one_model_surface_pins_that_model(self):
        with tempfile.TemporaryDirectory() as td:
            layer = self._one_model_layer(td, THE_ONE_MODEL)
            self.assertEqual(sync._variant_problems(*layer), [])

    def test_the_scaffolded_vibe_config_defines_the_one_model(self):
        # Vibe builds the alias in nowhere, so a head pinning another alias
        # than the scaffolded entry defines starts no agent.
        config = tomllib.loads(
            (ROOT / "init/core/.vibe/config.toml").read_text(encoding="utf-8")
        )
        self.assertEqual(
            [model["alias"] for model in config["models"]], [sync.VIBE_MODEL_PIN]
        )

    def test_a_variant_off_the_one_model_fails_on_that_surface_alone(self):
        with tempfile.TemporaryDirectory() as td:
            layer = self._one_model_layer(td, ANOTHER_VIBE_ALIAS)
            problems = sync._variant_problems(*layer)
            self.assertEqual(len(problems), 1)
            self.assertIn("this surface runs one model", problems[0])
            self.assertIn(sync.VIBE_AGENTS, problems[0])

    def test_a_variant_on_its_bases_model_is_a_no_op(self):
        with tempfile.TemporaryDirectory() as td:
            problems = sync._variant_problems(
                *self._layer(td, variant_model="claude-opus-5-5")
            )
            self.assertEqual(len(problems), 1)
            self.assertIn("its base's model", problems[0])

    def test_a_variant_on_a_model_no_plain_agent_carries_fails(self):
        with tempfile.TemporaryDirectory() as td:
            problems = sync._variant_problems(
                *self._layer(td, variant_model="claude-haiku-4-5")
            )
            self.assertEqual(len(problems), 1)
            self.assertIn("no plain agent in the layer carries", problems[0])

    def test_a_variant_without_an_effort_pin_fails(self):
        with tempfile.TemporaryDirectory() as td:
            problems = sync._variant_problems(*self._layer(td, variant_effort=""))
            self.assertEqual(len(problems), 1)
            self.assertIn("effort pin missing", problems[0])

    def test_a_mirror_off_its_tiers_pin_fails_per_surface(self):
        with tempfile.TemporaryDirectory() as td:
            problems = sync._variant_problems(*self._layer(td, mirror_pin="Opus"))
            self.assertEqual(len(problems), len(sync.MIRROR_SURFACES))
            self.assertTrue(all("variant mirror pin drift" in p for p in problems))


class PublishedFigures(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self._write_trend(
            [(STATED_VERSION, STATED_CELLS), (OLDER_VERSION, OLDER_CELLS)]
        )
        self._write_demo_run(cost=DEMO_COST, req_id=DEMO_REQ_ID)
        self._write(sync.DEMO_CAST, json.dumps({"title": DEMO_CAST_TITLE}) + "\n")
        self._write(
            sync.DECK_SLIDES,
            f"<li>about {STATED_HEADLINE} a feature, measured</li>\n"
            f"<p><code>{DEMO_TASK}</code>, harness {STATED_VERSION}, rep r{DEMO_REP}: "
            f"{DEMO_MINUTES} minutes end to end, ${DEMO_COST:.2f} with grading, "
            f"{DEMO_RECORDS} ledger records.</p>\n"
            f"<p>shows the first page <code>[{DEMO_REQ_ID}]</code> "
            f'{{"req_id": "{DEMO_REQ_ID}"}}</p>\n'
            f"<strong>About {STATED_HEADLINE} a feature</strong>\n"
            f"{a_slide_row(CHEAP_TASK, CHEAP_COST, CHEAP_WALL)}\n"
            f"{a_slide_row(DEAR_TASK, DEAR_COST, DEAR_WALL)}\n"
            f'<p class="source">Harness {STATED_VERSION}: cost per pass</p>\n',
        )
        self._write(
            sync.ROOT_README,
            f"a change in {DEMO_MINUTES} minutes for ${DEMO_COST:.2f}, reviewed.\n"
            f"**About {STATED_HEADLINE} a feature.**\n",
        )
        self._write(
            sync.WALKTHROUGH,
            f"Ten minutes and ${DEMO_COST:.2f} later, a {DEMO_RECORDS}-record ledger: "
            f"[run](../{DEMO_RUN}/README.md)\n",
        )

    def _write(self, relative, content):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _append(self, relative, content):
        path = self.root / relative
        path.write_text(path.read_text(encoding="utf-8") + content, encoding="utf-8")

    def _write_trend(self, versions):
        feature_tables = "".join(
            f"#### {task}\n\n{FEATURE_HEADER}\n"
            + "".join(
                f"| {version} | r1 | {BAR} |  | {cells[task][0]} | | | | {cells[task][1]} |\n"
                for version, cells in versions
            )
            + "\n"
            for task in (CHEAP_TASK, DEAR_TASK)
        )
        self._write(
            sync.TREND_PAGE,
            f"### Trend by task\n\n{feature_tables}"
            f"#### {REFUSAL_TASK}\n\n{REFUSAL_HEADER}\n"
            f"| {STATED_VERSION} | r1 | {BAR} | refused |  | {REFUSAL_COST} | | | | 1m |\n\n"
            f"### Advisory judge medians\n\n#### {CHEAP_TASK}\n\n{JUDGE_HEADER}\n"
            f"| {STATED_VERSION} | r1 | 5 |\n",
        )

    def _write_demo_run(self, *, cost, req_id):
        result = {
            "wall_seconds": DEMO_WALL_SECONDS,
            "agent": {"total_cost_usd": cost},
            "pipeline": {"handoff_entries": DEMO_RECORDS},
        }
        manifest = {
            "task": {"id": DEMO_TASK},
            "version": {"label": STATED_VERSION},
            "rep": DEMO_REP,
        }
        self._write(f"{DEMO_RUN}/result.json", json.dumps(result))
        self._write(f"{DEMO_RUN}/manifest.json", json.dumps(manifest))
        self._write(
            f"{DEMO_RUN}/handoff.jsonl",
            json.dumps({"type": "intake-decision", "req_id": req_id}) + "\n",
        )

    def _run_step(self):
        import unittest.mock as mock

        b = battery.Battery(quick=False)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(sync, "ROOT", self.root),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            sync.check_published_figures(b)
        return b.failed, out.getvalue(), err.getvalue()

    def test_documents_stating_every_recorded_figure_pass(self):
        self.assertEqual(sync.published_figure_problems(self.root), [])
        self.assertEqual(sync.deck_refresh_note(self.root), "")

    def test_the_stated_version_is_checked_while_a_newer_one_is_noted(self):
        self._write_trend(
            [(NEWER_VERSION, OLDER_CELLS), (STATED_VERSION, STATED_CELLS)]
        )

        failed, out, _ = self._run_step()

        self.assertFalse(failed)
        self.assertIn(f"latest measured is {NEWER_VERSION}", out)

    def test_a_results_row_off_its_recorded_cells_is_named(self):
        self._write_trend([(STATED_VERSION, OLDER_CELLS)])

        problems = sync.published_figure_problems(self.root)

        older_cost, older_wall = OLDER_CELLS[CHEAP_TASK]
        self.assertIn(
            a_slide_row(CHEAP_TASK, older_cost, older_wall),
            next(p for p in problems if f"<td>{CHEAP_TASK}</td>" in p),
        )

    def test_a_lower_bound_cost_is_demanded_with_its_mark_escaped(self):
        bounded = {**STATED_CELLS, DEAR_TASK: (f">={DEAR_COST}", DEAR_WALL)}
        self._write_trend([(STATED_VERSION, bounded)])

        problems = sync.published_figure_problems(self.root)

        self.assertEqual(len(problems), 1)
        self.assertIn(f"<td>&gt;={DEAR_COST}</td>", problems[0])

    def test_an_unrecorded_wall_is_demanded_as_unknown(self):
        unwalled = {**STATED_CELLS, DEAR_TASK: (DEAR_COST, "?m")}
        self._write_trend([(STATED_VERSION, unwalled)])

        problems = sync.published_figure_problems(self.root)

        self.assertEqual(len(problems), 1)
        self.assertIn("<td>? min</td>", problems[0])

    def test_a_version_split_over_two_model_pins_is_refused(self):
        split = [(f"{STATED_VERSION} (some-pin)", STATED_CELLS)]
        self._write_trend(split)

        with self.assertRaisesRegex(ValueError, "more than one model pin"):
            sync.published_figure_problems(self.root)

    def test_a_stale_cost_line_beside_a_current_one_is_named_per_document(self):
        for document in (sync.DECK_SLIDES, sync.ROOT_README):
            with self.subTest(document=document):
                self.setUp()
                self._append(document, f"{STALE_COST_LINE}\n")

                problems = sync.published_figure_problems(self.root)

                self.assertEqual(len(problems), 1)
                self.assertIn(document, problems[0])
                self.assertIn(STALE_COST_AMOUNT, problems[0])

    def test_a_demo_cost_off_its_run_record_is_named_in_every_document(self):
        self._write_demo_run(cost=OTHER_COST, req_id=DEMO_REQ_ID)

        problems = sync.published_figure_problems(self.root)

        for document in sync.PUBLISHED_DOCUMENTS:
            self.assertTrue(
                any(document in p and f"${OTHER_COST:.2f}" in p for p in problems),
                (document, problems),
            )

    def test_an_excerpt_quoting_another_requirement_is_named_as_tag_and_field(self):
        self._write_demo_run(cost=DEMO_COST, req_id=OTHER_REQ_ID)

        problems = sync.published_figure_problems(self.root)

        self.assertEqual(len(problems), 2)
        self.assertTrue(any(f"`[{OTHER_REQ_ID}]`" in p for p in problems), problems)
        self.assertTrue(
            any(f'"req_id": "{OTHER_REQ_ID}"' in p for p in problems), problems
        )

    def test_a_walkthrough_linking_another_run_is_named(self):
        self._write(
            sync.WALKTHROUGH,
            f"Ten minutes and ${DEMO_COST:.2f} later, a {DEMO_RECORDS}-record ledger: "
            f"[run](../{OTHER_RUN}/README.md)\n",
        )

        problems = sync.published_figure_problems(self.root)

        self.assertEqual(len(problems), 1)
        self.assertIn(f"../{DEMO_RUN}/README.md", problems[0])

    def test_a_longer_figure_ending_in_the_recorded_digits_is_named(self):
        self._write(
            sync.WALKTHROUGH,
            f"Ten minutes and ${LEADING_DIGIT}{DEMO_COST:.2f} later, a "
            f"{LEADING_DIGIT}{DEMO_RECORDS}-record ledger: "
            f"[run](../{DEMO_RUN}/README.md)\n",
        )

        problems = sync.published_figure_problems(self.root)

        self.assertEqual(len(problems), 2)
        self.assertTrue(all(sync.WALKTHROUGH in p for p in problems))

    def test_a_cast_naming_a_parent_directory_is_refused(self):
        self._write(sync.DEMO_CAST, json.dumps({"title": PARENT_CAST_TITLE}) + "\n")

        with self.assertRaisesRegex(ValueError, "names no run folder"):
            sync.published_figure_problems(self.root)

    def test_a_run_folder_linked_outside_the_runs_tree_is_refused(self):
        outside = self.root / OUTSIDE_DIR
        outside.mkdir()
        (self.root / sync.RUNS_DIR / LINKED_VERSION).symlink_to(outside)
        self._write(sync.DEMO_CAST, json.dumps({"title": LINKED_CAST_TITLE}) + "\n")

        with self.assertRaisesRegex(ValueError, "outside"):
            sync.published_figure_problems(self.root)

    def test_an_empty_ledger_is_refused_by_path(self):
        self._write(f"{DEMO_RUN}/handoff.jsonl", "")

        with self.assertRaisesRegex(
            ValueError, re.escape(f"{DEMO_RUN}/handoff.jsonl line 1 is not JSON")
        ):
            sync.published_figure_problems(self.root)

    def test_a_deeply_nested_ledger_line_is_refused(self):
        self._write(f"{DEMO_RUN}/handoff.jsonl", "[" * NESTING_DEPTH + "\n")

        with self.assertRaises((ValueError, TypeError)):
            sync.published_figure_problems(self.root)

    def test_a_non_finite_run_cost_is_refused_by_path(self):
        self._write_demo_run(cost=float("nan"), req_id=DEMO_REQ_ID)

        with self.assertRaisesRegex(
            ValueError, re.escape(f"{DEMO_RUN}/result.json holds a non-finite number")
        ):
            sync.published_figure_problems(self.root)

    def test_a_requirement_id_carrying_control_bytes_is_refused_escaped(self):
        self._write_demo_run(cost=DEMO_COST, req_id=DEMO_REQ_ID + ESCAPE_SEQUENCE)

        with self.assertRaises(ValueError) as refused:
            sync.published_figure_problems(self.root)

        self.assertIn("holds a non-identifier", str(refused.exception))
        self.assertNotIn(ESCAPE_SEQUENCE, str(refused.exception))

    def test_a_slide_without_a_source_line_fails_the_step_and_names_the_cause(self):
        self._write(sync.DECK_SLIDES, "<p>no source line</p>\n")

        failed, _, err = self._run_step()

        self.assertTrue(failed)
        self.assertIn("carries no", err)

    def test_a_run_record_of_the_wrong_shape_fails_the_step_and_names_the_file(self):
        self._write(f"{DEMO_RUN}/result.json", json.dumps([]))

        failed, _, err = self._run_step()

        self.assertTrue(failed)
        self.assertIn(f"{DEMO_RUN}/result.json is not a JSON object", err)


def a_slide_row(task, cost, wall):
    return (
        f"<tr><td>{task}</td><td>{cost}</td><td>{wall.removesuffix('m')} min</td>"
        f"<td>{BAR.replace('/', ' of ')}</td></tr>"
    )


if __name__ == "__main__":
    unittest.main()
