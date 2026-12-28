#!/usr/bin/env python3
"""Tests for the battery checks over agents and skills: frontmatter, tool mirrors, skill reach, and variants."""

import contextlib
import io
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from _loader import ROOT

sys.path.insert(0, str(ROOT))
from _battery_support import STACKS
from verify_harness import text
from verify_harness.checks import sync

A_MACHINE_FILE = ".DS_Store"
THE_ONE_MODEL = "mistral-5-flash"
ANOTHER_VIBE_ALIAS = "another-alias"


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

    def test_a_variant_that_preloads_an_unshipped_skill_is_named(self):
        with tempfile.TemporaryDirectory() as td:
            core, plugins = self._tree(td)
            self._agent(core, "good.md")
            self._agent(core, "good-routine.md", skills=("ghost",))
            variant = core / ".claude/agents/good-routine.md"
            variant.write_text(
                variant.read_text(encoding="utf-8").replace(
                    "name: x\n", "name: x\nvariant-of: good\n"
                ),
                encoding="utf-8",
            )
            self.assertIn(
                "good-routine.md: preloads 'ghost', not a shipped skill",
                self._problems(core, plugins),
            )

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

    def test_a_plain_mirror_on_the_other_tiers_pin_fails_on_its_surface(self):
        with tempfile.TemporaryDirectory() as td:
            layer, _ = self._layer(td)
            self._agent(
                layer / sync.CLAUDE_AGENTS / "test-reviewer.md",
                name="test-reviewer",
                model="claude-sonnet-5-5",
            )
            for mirror_dir, suffix in sync.MIRROR_SURFACES:
                self._agent(
                    layer / mirror_dir / f"test-reviewer{suffix}", model="Sonnet"
                )
            self.assertEqual(sync._tier_pin_problems(layer), [])
            drifted, suffix = sync.MIRROR_SURFACES[0]
            self._agent(layer / drifted / f"test-reviewer{suffix}", model="Opus")
            (problem,) = sync._tier_pin_problems(layer)
            self.assertIn(f"mirror pin drift in {layer.resolve() / drifted}", problem)
            self.assertIn("claude-sonnet-5-5 agents pin Opus, Sonnet", problem)

    def test_finder_metadata_in_a_mirror_folder_is_no_stray_mirror(self):
        with tempfile.TemporaryDirectory() as td:
            layer, _ = self._layer(td)
            mirror_dir, _suffix = sync.MIRROR_SURFACES[0]
            (layer / mirror_dir / A_MACHINE_FILE).write_bytes(b"")
            self.assertEqual(sync._stray_mirror_problems(layer), [])

    def test_a_mirror_off_its_tiers_pin_fails_per_surface(self):
        with tempfile.TemporaryDirectory() as td:
            problems = sync._variant_problems(*self._layer(td, mirror_pin="Opus"))
            self.assertEqual(len(problems), len(sync.MIRROR_SURFACES))
            self.assertTrue(all("variant mirror pin drift" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
