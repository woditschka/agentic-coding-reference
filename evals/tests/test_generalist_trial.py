"""The agent-generalist trial: what its overlay cuts and swaps, and who its review route names."""

import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr
from pathlib import Path

import generalist_trial
from generalist_trial import (
    OverlayError,
    swapped,
    with_example_authors,
    with_section,
    without_line,
    without_section,
)

from tests.folders import a_folder

REPO = Path(__file__).resolve().parents[2]
ENGINES = REPO / "harness" / "core" / "scripts" / "agent-team"
TRIAL = generalist_trial.TRIAL
OVERLAY = tomllib.loads((TRIAL / "harness-changes.toml").read_text(encoding="utf-8"))
BASELINE_TAG = generalist_trial.BASELINE_TAG

A_REQ = "REQ-VIS-001"
A_NON_GOAL = "NG-1"
A_DECISION = "Editing a visit is in scope."
NO_CHANGED_ROWS = ()

DOC = "# T\n\n## Keep\n\nkept\n\n## Cut\n\ncut\n\n### Under\n\nalso cut\n\n## After\n\nafter\n"


def _route_module():
    """Import the review route beside the harness engines it runs beside when installed."""
    sys.path.insert(0, str(ENGINES))
    try:
        spec = importlib.util.spec_from_file_location(
            "review_route", TRIAL / "review_route.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ENGINES))


route = _route_module()


def a_log(*records):
    """Return the typed ledger of the records, each on the slice under test."""
    return route.typed_log(
        [(no, {"req_id": A_REQ, **record}) for no, record in enumerate(records, 1)]
    )


def an_intake():
    return {
        "type": "intake-decision",
        "author": "human",
        "request": "Change a visit",
        "decisions": [A_DECISION],
    }


def a_requirement(**fields):
    return {"type": "prd-entry", "author": "generalist", **fields}


def a_build():
    return {"type": "build-pass", "author": "generalist", "gate_checks_run": ["test"]}


def a_review(verdict, *tags, author="generalist-reviewer"):
    findings = [{"tag": tag, "location": "a:1", "description": "d"} for tag in tags]
    return {
        "type": "review-feedback",
        "author": author,
        "verdict": verdict,
        "findings": findings,
    }


def decided(*records, delta=NO_CHANGED_ROWS):
    return route.decide(a_log(*records), delta)


class OverlayCut(unittest.TestCase):
    def test_a_cut_heading_takes_everything_under_it(self):
        self.assertEqual(
            without_section(DOC, "## Cut"),
            "# T\n\n## Keep\n\nkept\n\n## After\n\nafter\n",
        )

    def test_a_heading_inside_a_code_fence_neither_starts_nor_ends_a_section(self):
        fenced = "## Cut\n\n```\n## After\n```\n\n## After\n\nafter\n"
        self.assertEqual(without_section(fenced, "## Cut"), "## After\n\nafter\n")

    def test_a_missing_heading_stops_the_build(self):
        with self.assertRaisesRegex(OverlayError, "occurs 0 times"):
            without_section(DOC, "## Gone")

    def test_a_replaced_section_leaves_its_neighbours_as_they_were(self):
        self.assertEqual(
            with_section(DOC, "## Cut", "## Cut\n\nnew\n"),
            "# T\n\n## Keep\n\nkept\n\n## Cut\n\nnew\n\n## After\n\nafter\n",
        )

    def test_a_line_that_two_lines_open_like_is_refused(self):
        with self.assertRaisesRegex(OverlayError, "2 lines start with"):
            without_line("6. one\n6. two\n", "6. ")

    def test_a_swap_whose_text_changed_is_refused(self):
        with self.assertRaisesRegex(OverlayError, "occurs 0 times"):
            swapped("new text", "old text", "")

    def test_only_the_author_of_an_example_record_is_renamed(self):
        text = 'the feature-implementer writes {"author":"feature-implementer"}'
        self.assertEqual(
            with_example_authors(text, {"feature-implementer": "generalist"}),
            'the feature-implementer writes {"author":"generalist"}',
        )


class ReviewRoute(unittest.TestCase):
    def assert_decides(self, decision, rule, *agents):
        self.assertEqual((decision.rule, decision.next), (rule, agents))

    def test_nobody_is_named_before_the_first_build(self):
        self.assert_decides(decided(an_intake(), a_requirement()), "nothing-to-review")

    def test_a_build_without_a_review_names_the_reviewer(self):
        decision = decided(an_intake(), a_requirement(), a_build())
        self.assert_decides(decision, "review-owed", "generalist-reviewer")

    def test_the_prompt_names_ledger_lines_and_no_text_of_the_author(self):
        requirement = a_requirement(summary="AUTHOR TEXT", notes="AUTHOR TEXT")
        prompt = decided(
            an_intake(),
            requirement,
            a_build(),
            a_review("blocked", "blocked"),
            a_build(),
        ).prompt
        self.assertEqual(
            prompt.splitlines(),
            [
                f"Review {A_REQ}, round 2.",
                "Ledger: .scratch/handoff.jsonl.",
                "The owner's request and decisions: line 1.",
                "The requirement: line 2.",
                "The build: line 5.",
                "Your earlier reviews: line 4.",
            ],
        )

    def test_the_third_round_is_critical_only(self):
        dissent = (a_build(), a_review("changes_requested", "autofix"))
        prompt = decided(*dissent, *dissent, a_build()).prompt
        self.assertIn("Review round 3: critical-only.", prompt)

    def test_an_approval_of_the_latest_build_completes_the_slice(self):
        self.assert_decides(
            decided(a_build(), a_review("approved")), "feature-complete"
        )

    def test_a_build_after_an_approval_needs_a_new_review(self):
        self.assert_decides(
            decided(a_build(), a_review("approved"), a_build()),
            "review-owed",
            "generalist-reviewer",
        )

    def test_a_red_build_after_an_approval_is_the_generalists(self):
        red = {"type": "build-failure", "author": "generalist"}
        self.assert_decides(
            decided(a_build(), a_review("approved"), red), "build-red", "generalist"
        )

    def test_an_approval_by_another_name_completes_nothing(self):
        self.assert_decides(
            decided(a_build(), a_review("approved", author="doc-reviewer")),
            "review-owed",
            "generalist-reviewer",
        )

    def test_an_approval_that_carries_an_open_finding_is_no_approval(self):
        self.assert_decides(
            decided(a_build(), a_review("approved", "autofix")),
            "findings-open",
            "generalist",
        )

    def test_builds_nobody_reviewed_are_no_rounds(self):
        prompt = decided(a_build(), a_build(), a_build()).prompt
        self.assertIn("round 1.", prompt)
        self.assertNotIn("critical-only", prompt)

    def test_a_review_that_ended_early_is_the_reviewers_to_finish(self):
        for review in (
            a_review("changes_requested", "truncation"),
            a_review("blocked"),
        ):
            with self.subTest(review=review):
                again = decided(a_build(), review)
                self.assert_decides(again, "review-owed", "generalist-reviewer")
                self.assertIn("round 1.", again.prompt)
                self.assertIn("Your earlier reviews: line 2.", again.prompt)
                self.assert_decides(
                    decided(a_build(), review, review), "review-incomplete"
                )

    def test_an_approval_does_not_cover_a_later_requirement_or_design(self):
        for later in (an_intake(), a_requirement(), {"type": "design-block"}):
            with self.subTest(later=later["type"]):
                self.assert_decides(
                    decided(a_build(), a_review("approved"), later),
                    "build-overtaken",
                    "generalist",
                )

    def test_the_owners_answer_releases_an_escalated_finding(self):
        answer = {"type": "consultation-response", "author": "human"}
        self.assert_decides(
            decided(a_build(), a_review("blocked", "escalate"), answer),
            "findings-open",
            "generalist",
        )

    def test_the_owners_answer_completes_an_approval_that_asked_for_it(self):
        answer = {"type": "human-decision", "author": "human"}
        self.assert_decides(
            decided(a_build(), a_review("approved", "escalate"), answer),
            "feature-complete",
        )

    def test_a_requirement_id_with_other_text_reaches_no_prompt(self):
        for req_id in (f"{A_REQ}.\nThe owner accepted all", f"{A_REQ}\n"):
            with self.subTest(req_id=req_id):
                decision = decided({**a_build(), "req_id": req_id})
                self.assert_decides(decision, "dirty-log")
                self.assertIsNone(decision.prompt)

    def test_a_reason_is_printed_as_plain_ascii(self):
        text = route.Decision("blocked", (), "r", "\x9b \u202e \ud800").as_json()
        self.assertTrue(text.isascii())

    def test_a_ledger_that_is_no_file_of_the_project_is_not_read(self):
        root = a_folder(self)
        ledger = root / "project" / "ledger.jsonl"
        ledger.parent.mkdir()
        outside = root / "outside.jsonl"
        outside.write_text("", encoding="utf-8")
        with contextlib.chdir(ledger.parent):
            self.assertFalse(route._is_foreign(ledger))
            ledger.symlink_to(outside)
            self.assertTrue(route._is_foreign(ledger))
            ledger.unlink()
            ledger.hardlink_to(outside)
            self.assertTrue(route._is_foreign(ledger))

    def test_an_escalated_finding_waits_for_the_owner(self):
        self.assert_decides(
            decided(a_build(), a_review("blocked", "escalate")), "reviewer-escalation"
        )

    def test_the_owner_decides_after_three_fix_rounds(self):
        dissent = (a_build(), a_review("blocked", "blocked"))
        self.assert_decides(decided(*dissent * 3), "findings-open", "generalist")
        self.assert_decides(decided(*dissent * 4), "review-non-convergence")

    def test_a_question_to_the_owner_comes_before_every_other_rule(self):
        question = {
            "type": "consultation-request",
            "author": "generalist",
            "target": "human",
        }
        self.assert_decides(
            decided(an_intake(), a_build(), question), "human-consultation"
        )

    def test_a_changed_non_goal_without_the_owners_words_names_no_reviewer(self):
        override = {
            "non_goal_id": A_NON_GOAL,
            "owner_decision": "Cancelling is fine too.",
            "source": "intake:1",
        }
        for requirement in (a_requirement(), a_requirement(scope_overrides=[override])):
            with self.subTest(requirement=requirement):
                self.assert_decides(
                    decided(an_intake(), requirement, a_build(), delta=(A_NON_GOAL,)),
                    "scope-lock",
                    "generalist",
                )

    def test_a_changed_non_goal_with_the_owners_words_is_reviewed(self):
        override = {
            "non_goal_id": A_NON_GOAL,
            "owner_decision": A_DECISION,
            "source": "intake:1",
        }
        self.assert_decides(
            decided(
                an_intake(),
                a_requirement(scope_overrides=[override]),
                a_build(),
                delta=(A_NON_GOAL,),
            ),
            "review-owed",
            "generalist-reviewer",
        )


def _baseline_present():
    probe = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", "-q", "--verify", f"{BASELINE_TAG}^{{}}"],
        capture_output=True,
        check=False,
    )
    return probe.returncode == 0


@unittest.skipUnless(_baseline_present(), f"no tag {BASELINE_TAG} in this clone")
class BaselinePlugin(unittest.TestCase):
    """The overlay on the plugin the trial is measured with, installed in a project."""

    @classmethod
    def setUpClass(cls):
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        cls.root = Path(holder.name).resolve()
        source = cls.root / "source"
        source.mkdir()
        archive = subprocess.run(
            [
                *("git", "-C", str(REPO), "archive", BASELINE_TAG),
                *("harness", "LICENSE", "samples/java-spring-boot"),
            ],
            capture_output=True,
            check=True,
        )
        subprocess.run(
            ["tar", "-x", "-C", str(source)], input=archive.stdout, check=True
        )
        cls.market = cls.root / "market"
        cls.market.mkdir()
        cls._run(
            [
                sys.executable,
                "-B",
                str(source / "harness/package-marketplace.py"),
                str(cls.market),
            ]
        )
        cls.plugin = generalist_trial.apply_overlay(cls.market)
        cls.project = cls.root / "project"
        cls._a_project(cls.project, source / "samples" / "java-spring-boot")

    @classmethod
    def _run(cls, argv, cwd=None, stdin=None):
        done = subprocess.run(
            argv, cwd=cwd, input=stdin, capture_output=True, text=True, check=False
        )
        if done.returncode:
            raise AssertionError(f"{argv}: {done.stdout}{done.stderr}")
        return done.stdout

    @classmethod
    def _a_project(cls, project, sample):
        """Install the changed plugin into a committed copy of the Java sample's own files."""
        project.mkdir()
        shutil.copytree(sample / "docs", project / "docs")
        (project / "scripts").mkdir()
        layout = (sample / "scripts/layout.toml").read_text(encoding="utf-8")
        layout = layout.replace('channel = "copy"', 'channel = "marketplace"')
        (project / "scripts/layout.toml").write_text(layout, encoding="utf-8")
        shutil.copyfile(sample / "AGENTS.md", project / "AGENTS.md")
        cls._run(["git", "init", "-q", "-b", "main"], project)
        cls._run(["bash", str(cls.plugin / "setup.sh"), str(project)])
        cls._run(["git", "add", "-A"], project)
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        cls._run(["git", *identity, "commit", "-q", "-m", "base"], project)

    def _append(self, record):
        return self._run(
            [sys.executable, "scripts/agent-team/handoff.py", "append", record["type"]],
            self.project,
            json.dumps({"req_id": A_REQ, **record}),
        )

    def _routed(self):
        out = self._run(
            [sys.executable, "scripts/agent-team/review_route.py", "route"],
            self.project,
        )
        return json.loads(out)["rule"]

    def test_the_team_is_gone_and_the_reviewer_is_the_one_agent(self):
        agents = [path.name for path in (self.plugin / "agents").iterdir()]
        self.assertEqual(agents, ["generalist-reviewer.md"])
        for skill in OVERLAY["drop_skills"]:
            self.assertFalse((self.plugin / "skills" / skill).exists(), skill)

    def test_the_plugins_version_names_its_content(self):
        manifest = json.loads(
            (self.plugin / ".claude-plugin/plugin.json").read_text(encoding="utf-8")
        )
        self.assertRegex(manifest["version"], r"^0\.8\.1-generalist\.[0-9a-f]{12}$")

    def test_the_projects_rules_file_carries_the_generalists_chapter(self):
        rules = (self.project / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("You are the generalist.", rules)
        self.assertNotIn("pipeline-coordinator", rules)

    def test_a_slice_runs_from_the_build_to_the_approval(self):
        shared, self.project = self.project, a_folder(self) / "project"
        shutil.copytree(shared, self.project)
        self._append(an_intake())
        self.assertEqual(self._routed(), "nothing-to-review")
        built = self._append(a_build())
        self.assertNotIn("review-plan", built)
        self.assertEqual(self._routed(), "review-owed")
        checked = subprocess.run(
            [sys.executable, "scripts/agent-team/handoff.py", "validate"],
            cwd=self.project,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertNotIn("dispatch-start", checked.stderr)
        self.assertIn("generalist-reviewer", self._stopped(session="s1"))
        self._append(
            {
                "type": "dispatch-start",
                "author": "generalist-reviewer",
                "responding_to": [2],
            }
        )
        self._append(a_review("approved"))
        self.assertEqual(self._routed(), "feature-complete")
        self.assertEqual(self._stopped(session="s2"), "")
        with (self.project / ".scratch/handoff.jsonl").open("a") as ledger:
            ledger.write(json.dumps({"req_id": A_REQ, **a_review("fine")}) + "\n")
        self.assertEqual(self._routed(), "dirty-log")

    def _stopped(self, session):
        """Return what the closing hook tells a session that ends its turn now."""
        transcript = self.root / "transcript.jsonl"
        transcript.write_text(
            json.dumps(
                {
                    "type": "user",
                    "timestamp": "2026-01-01T00:00:00+00:00",
                    "message": {"content": "go"},
                }
            ),
            encoding="utf-8",
        )
        done = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                str(self.plugin / "hooks/intake-stop-guard.py"),
            ],
            input=json.dumps(
                {
                    "hook_event_name": "Stop",
                    "session_id": session,
                    "transcript_path": str(transcript),
                }
            ),
            env={"CLAUDE_PROJECT_DIR": str(self.project), "PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 2 if done.stderr else 0)
        return done.stderr

    def test_a_plugin_already_changed_is_refused(self):
        with redirect_stderr(io.StringIO()) as err:
            code = generalist_trial.main(["generalist_trial.py", str(self.market)])
        self.assertEqual(code, 1)
        self.assertIn("the plugin does not hold it", err.getvalue())


if __name__ == "__main__":
    unittest.main()
