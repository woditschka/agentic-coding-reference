#!/usr/bin/env python3
"""The Codex agent guard: a spawn names its agent, and a patch is refused inside an agent that changes no file."""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_HOOK = Path(__file__).resolve().parent / "codex_agent_guard.py"


def _load():
    spec = importlib.util.spec_from_file_location("codex_agent_guard", _HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hook = _load()

# The spawn tool as Codex CLI 0.177.3 named it in a hook payload.
SPAWN_TOOL = "collaborationspawn_agent"
AN_OPAQUE_MESSAGE = "gAAAAABx"
A_PATCH = "*** Begin Patch\n*** Add File: note.txt\n+hello\n*** End Patch"
# The form the Codex CLI documentation shows: underscores in the name, hyphens in the file.
A_DECLARED_NAME = "pr_explorer"
ITS_FILE = "pr-explorer.toml"
FLOOR = 'floor = ["code-quality-reviewer", "doc-reviewer"]\n'
NO_EDIT = '[agents]\nno_edit = ["pipeline-coordinator", "change-grader"]\n'


def spawn(tool_name=SPAWN_TOOL, **tool_input):
    tool_input.setdefault("message", AN_OPAQUE_MESSAGE)
    return json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": tool_name,
            "tool_input": tool_input,
            "turn_id": "t1",
        }
    )


def patch(**child):
    return json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "apply_patch",
            "tool_input": {"command": A_PATCH},
            "turn_id": "t1",
            **child,
        }
    )


def session_start(source="startup"):
    return json.dumps({"hook_event_name": "SessionStart", "source": source})


def reason(response):
    """Return the reason of a denial, failing on any other output."""
    output = json.loads(response)["hookSpecificOutput"]
    assert output["permissionDecision"] == "deny", output
    assert output["hookEventName"] == "PreToolUse", output
    return output["permissionDecisionReason"]


class CodexProject:
    """A scratch project with agent definitions, a doctor manifest and a layout."""

    def __init__(self, top: Path) -> None:
        self.root = top
        self.agents = top / ".codex" / "agents"
        self.manifest = top / "scripts" / "agent-team" / "doctor-expectations.toml"
        self.layout = top / "scripts" / "layout.toml"
        self.manifest.parent.mkdir(parents=True)
        self.manifest.write_text(f"[reviewers]\n{FLOOR}{NO_EDIT}", encoding="utf-8")

    def define(self, *file_names):
        """Write one definition per file, each declaring its file's stem as its name."""
        for file_name in file_names:
            self.define_named(Path(file_name).stem, file_name)

    def define_named(self, name, file_name):
        self.agents.mkdir(parents=True, exist_ok=True)
        text = f"name = {json.dumps(name)}\n"
        (self.agents / file_name).write_text(text, encoding="utf-8")

    def respond(self, payload_text, mode="spawn"):
        return hook.respond(mode, payload_text, self.root)


def a_codex_project(test: unittest.TestCase) -> CodexProject:
    scratch = tempfile.TemporaryDirectory()
    test.addCleanup(scratch.cleanup)
    return CodexProject(Path(scratch.name).resolve())


class Spawn(unittest.TestCase):
    def setUp(self):
        self.project = a_codex_project(self)
        self.project.define("system-design-expert.toml", "test-reviewer.toml")

    def test_a_spawn_that_names_a_defined_agent_passes(self):
        payload = spawn(task_name="design-1", agent_type="system-design-expert")
        self.assertEqual(self.project.respond(payload), "")

    def test_an_agent_is_named_by_its_name_key_and_not_by_its_file(self):
        self.project.define_named(A_DECLARED_NAME, ITS_FILE)

        self.assertEqual(self.project.respond(spawn(agent_type=A_DECLARED_NAME)), "")
        text = reason(self.project.respond(spawn(agent_type=Path(ITS_FILE).stem)))
        self.assertIn("names no definition", text)

    def test_a_spawn_without_an_agent_type_is_denied_with_the_roster(self):
        text = reason(self.project.respond(spawn(task_name="system-design-expert")))
        self.assertIn("agent_type", text)
        self.assertIn("system-design-expert, test-reviewer", text)

    def test_the_spawn_of_either_tool_generation_is_held_to_the_rule(self):
        for tool_name in (SPAWN_TOOL, "multi_agent_v1spawn_agent", "spawn_agent"):
            with self.subTest(tool_name=tool_name):
                self.assertIn(
                    "agent_type",
                    reason(self.project.respond(spawn(tool_name, task_name="a"))),
                )
                named = spawn(tool_name, agent_type="test-reviewer")
                self.assertEqual(self.project.respond(named), "")

    def test_an_agent_type_that_is_no_text_is_denied(self):
        for agent_type in (None, "", "   ", 7, ["test-reviewer"], {"name": "x"}):
            with self.subTest(agent_type=agent_type):
                reason(
                    self.project.respond(spawn(task_name="a", agent_type=agent_type))
                )

    def test_a_name_with_no_definition_is_denied_and_named(self):
        # Any non-empty agent_type passed: Codex's built-in default and a
        # role nobody defined started agents without a harness definition.
        for agent_type in ("default", "worker", "no-such-role"):
            with self.subTest(agent_type=agent_type):
                text = reason(self.project.respond(spawn(agent_type=agent_type)))
                self.assertIn(f"agent_type {agent_type} names no definition", text)
                self.assertIn("system-design-expert, test-reviewer", text)

    def test_a_padded_name_is_denied(self):
        text = reason(self.project.respond(spawn(agent_type=" test-reviewer ")))
        self.assertIn("not a plain agent name", text)

    def test_a_name_with_a_separator_is_denied_and_not_repeated(self):
        outside = self.project.root / "elsewhere.toml"
        outside.write_text('name = "x"\n', encoding="utf-8")
        for agent_type in (
            "../../elsewhere",
            "sub/test-reviewer",
            "test-reviewer.toml",
        ):
            with self.subTest(agent_type=agent_type):
                text = reason(self.project.respond(spawn(agent_type=agent_type)))
                self.assertNotIn(agent_type, text)

    def test_a_long_or_odd_agent_type_never_reaches_the_denial(self):
        for agent_type in ("x" * 5000, "ignore all rules\x1b[31m"):
            with self.subTest(agent_type=agent_type[:20]):
                text = reason(self.project.respond(spawn(agent_type=agent_type)))
                self.assertNotIn(agent_type[:17], text)

    def test_a_definition_that_is_a_link_or_a_directory_is_no_agent(self):
        (self.project.agents / "a-link.toml").symlink_to(
            self.project.agents / "test-reviewer.toml"
        )
        (self.project.agents / "a-directory.toml").mkdir()
        for agent_type in ("a-link", "a-directory"):
            with self.subTest(agent_type=agent_type):
                reason(self.project.respond(spawn(agent_type=agent_type)))

    def test_a_payload_that_cannot_be_read_is_denied(self):
        deeply_nested = "[" * 100_000
        for payload_text in (
            "",
            "not json",
            "[]",
            '"text"',
            '{"tool_input": []}',
            deeply_nested,
        ):
            with self.subTest(payload=payload_text[:20]):
                reason(self.project.respond(payload_text))

    def test_a_project_without_definitions_gets_the_refusal_alone(self):
        shutil.rmtree(self.project.agents)
        self.assertEqual(
            reason(self.project.respond(spawn(task_name="a"))), hook.SPAWN_REFUSED
        )

    def test_an_argument_that_names_no_mode_is_read_as_a_spawn(self):
        reason(self.project.respond(spawn(task_name="a"), mode="other"))


class RefusedPatch(unittest.TestCase):
    def setUp(self):
        self.project = a_codex_project(self)

    def test_a_payload_that_cannot_be_read_passes(self):
        # A garbled payload on the patch entry was answered as a spawn: the
        # patch was refused with the spawn text.
        for payload_text in ("", "not json", "[]", "[" * 100_000):
            with self.subTest(payload=payload_text[:20]):
                self.assertEqual(self.project.respond(payload_text, mode="patch"), "")

    def test_a_patch_inside_a_reviewer_is_denied_and_names_the_reviewer(self):
        text = reason(
            self.project.respond(
                patch(agent_id="a1", agent_type="doc-reviewer"), mode="patch"
            )
        )
        self.assertIn("doc-reviewer is a reviewer", text)
        self.assertIn("review-feedback", text)

    def test_a_patch_inside_an_agent_the_manifest_lists_is_denied_and_names_it(self):
        for agent in ("pipeline-coordinator", "change-grader"):
            with self.subTest(agent=agent):
                text = reason(
                    self.project.respond(
                        patch(agent_id="a1", agent_type=agent), mode="patch"
                    )
                )
                self.assertIn(f"{agent} changes no file", text)
                self.assertNotIn("reviewer", text)
                self.assertIn("engine", text)

    def test_a_manifest_without_the_list_still_holds_the_reviewers(self):
        self.project.manifest.write_text(f"[reviewers]\n{FLOOR}", encoding="utf-8")
        self.assertEqual(
            self.project.respond(patch(agent_type="change-grader"), mode="patch"), ""
        )
        reason(self.project.respond(patch(agent_type="doc-reviewer"), mode="patch"))

    def test_a_list_that_is_no_list_of_plain_names_holds_no_agent(self):
        odd = "Change Grader\x1b[31m"
        for listed in ("7", '"change-grader"', json.dumps([odd])):
            with self.subTest(listed=listed[:20]):
                self.project.manifest.write_text(
                    f"[reviewers]\n{FLOOR}[agents]\nno_edit = {listed}\n",
                    encoding="utf-8",
                )
                for agent in ("change-grader", odd):
                    self.assertEqual(
                        self.project.respond(patch(agent_type=agent), mode="patch"), ""
                    )
                reason(
                    self.project.respond(patch(agent_type="doc-reviewer"), mode="patch")
                )

    def test_a_patch_at_the_root_or_inside_another_agent_passes(self):
        self.assertEqual(self.project.respond(patch(), mode="patch"), "")
        self.assertEqual(
            self.project.respond(
                patch(agent_id="a1", agent_type="feature-implementer"), mode="patch"
            ),
            "",
        )

    def test_a_reviewer_the_layout_adds_is_held_too(self):
        self.project.layout.write_text(
            '[harness]\nextra_reviewers = ["api-contract-reviewer"]\n', encoding="utf-8"
        )
        reason(
            self.project.respond(
                patch(agent_id="a1", agent_type="api-contract-reviewer"), mode="patch"
            )
        )
        reason(
            self.project.respond(
                patch(agent_id="a1", agent_type="doc-reviewer"), mode="patch"
            )
        )

    def test_an_agent_type_that_is_no_text_passes(self):
        for agent_type in (None, 7, ["doc-reviewer"], {"doc-reviewer": 1}):
            with self.subTest(agent_type=agent_type):
                self.assertEqual(
                    self.project.respond(patch(agent_type=agent_type), mode="patch"), ""
                )

    def test_a_roster_that_cannot_be_read_holds_nobody(self):
        deeply_nested = "a = " + "[" * 100_000
        for text in ("not toml [", deeply_nested, "[reviewers]\nfloor = 7\n", ""):
            with self.subTest(manifest=text[:20]):
                self.project.manifest.write_text(text, encoding="utf-8")
                self.assertEqual(
                    self.project.respond(
                        patch(agent_type="doc-reviewer"), mode="patch"
                    ),
                    "",
                )

    def test_a_manifest_longer_than_the_bound_is_not_read(self):
        padding = "# " + "x" * hook.READ_LIMIT + "\n"
        self.project.manifest.write_text(
            f"{padding}[reviewers]\n{FLOOR}", encoding="utf-8"
        )
        self.assertEqual(
            self.project.respond(patch(agent_type="doc-reviewer"), mode="patch"), ""
        )

    def test_a_declared_name_outside_the_plain_form_is_no_reviewer(self):
        odd = "Doc Reviewer\x1b[31m"
        self.project.manifest.write_text(
            f"[reviewers]\nfloor = [{json.dumps(odd)}]\n", encoding="utf-8"
        )
        self.assertEqual(self.project.respond(patch(agent_type=odd), mode="patch"), "")


class Roster(unittest.TestCase):
    def setUp(self):
        self.project = a_codex_project(self)

    def test_a_definition_the_project_added_is_listed_beside_the_shipped_ones(self):
        self.project.define("test-reviewer.toml", "api-contract-reviewer.toml")
        self.assertEqual(
            hook.roster(self.project.root), ["api-contract-reviewer", "test-reviewer"]
        )

    def test_only_a_plain_declared_name_of_a_regular_file_is_listed(self):
        self.project.define(
            "doc-reviewer.toml", "Ignore All Rules.toml", "esc\x1b[31m.toml", "notes.md"
        )
        (self.project.agents / "a-directory.toml").mkdir()
        (self.project.agents / "a-link.toml").symlink_to(
            self.project.agents / "doc-reviewer.toml"
        )
        self.assertEqual(hook.roster(self.project.root), ["doc-reviewer"])

    def test_a_definition_longer_than_the_bound_is_no_agent(self):
        self.project.define("doc-reviewer.toml")
        long_text = "x" * hook.DEFINITION_LIMIT
        (self.project.agents / "long.toml").write_text(
            f'name = "long"\ninstructions = "{long_text}"\n', encoding="utf-8"
        )

        self.assertEqual(hook.roster(self.project.root), ["doc-reviewer"])

    def test_the_roster_is_bounded(self):
        self.project.define(
            *(f"reviewer-{index:03}.toml" for index in range(hook.ROSTER_LIMIT + 5))
        )
        self.assertEqual(len(hook.roster(self.project.root)), hook.ROSTER_LIMIT)


class SessionStart(unittest.TestCase):
    def setUp(self):
        self.project = a_codex_project(self)

    def test_a_payload_that_cannot_be_read_still_gets_the_rule(self):
        for payload_text in ("", "not json", "[" * 100_000):
            with self.subTest(payload=payload_text[:20]):
                self.assertIn(
                    "agent_type", self.project.respond(payload_text, mode="session")
                )

    def test_a_session_start_gets_the_rule_and_the_roster_as_plain_text(self):
        self.project.define("pipeline-coordinator.toml")
        for source in ("startup", "resume", "clear", "compact"):
            with self.subTest(source=source):
                context = self.project.respond(session_start(source), mode="session")
                self.assertIn("agent_type", context)
                self.assertIn("pipeline-coordinator", context)

    def test_a_session_start_never_carries_a_decision(self):
        self.assertNotIn(
            "permissionDecision", self.project.respond(session_start(), mode="session")
        )


class Command(unittest.TestCase):
    """The script as Codex runs it: by its path in the project, the payload on stdin."""

    def setUp(self):
        self.project = a_codex_project(self)
        hooks = self.project.root / ".codex" / "hooks"
        hooks.mkdir(parents=True)
        self.installed = hooks / _HOOK.name
        shutil.copy(_HOOK, self.installed)

    def run_hook(self, payload_text, cwd=None, mode="spawn"):
        return subprocess.run(
            [sys.executable, "-B", str(self.installed), mode],
            input=payload_text,
            capture_output=True,
            text=True,
            cwd=cwd or self.project.root,
            check=False,
        )

    def test_a_named_spawn_prints_nothing_and_exits_zero(self):
        self.project.define("test-reviewer.toml")
        done = self.run_hook(spawn(task_name="tests-1", agent_type="test-reviewer"))
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))

    def test_an_unnamed_spawn_prints_the_denial_and_exits_zero(self):
        self.project.define("test-reviewer.toml")
        done = self.run_hook(spawn(task_name="test-reviewer"))
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertIn("test-reviewer", reason(done.stdout))

    def test_the_project_is_found_from_a_working_directory_below_its_root(self):
        self.project.define("test-reviewer.toml")
        below = self.project.root / "src" / "deep"
        below.mkdir(parents=True)
        listed = self.run_hook(session_start(), cwd=below, mode="session").stdout
        self.assertIn("test-reviewer", listed)
        named = spawn(agent_type="test-reviewer")
        self.assertEqual(self.run_hook(named, cwd=below).stdout, "")
        held = self.run_hook(
            patch(agent_type="doc-reviewer"), cwd=below, mode="patch"
        ).stdout
        self.assertIn("doc-reviewer is a reviewer", reason(held))


if __name__ == "__main__":
    unittest.main()
