"""The counts behind the overview texts, and the check that holds a text to them."""

import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from typing import Any, cast
from unittest import mock

import overview_facts
from overview_facts import tool_facts, unsupported_figures
from pages import tools_page
from pages.tools_page import BuiltRun
from records.run_records import Run

A_CLASS = "src/main/java/a/widget/WidgetRepository.java"
A_GLOSSARY = "docs/ubiquitous-language.md"
SOME_FACTS = {
    "runs": "12",
    "changes the reviewers asked for, per run": "2.0 (0–5)",  # noqa: RUF001
    "runs that updated the glossary": "8 of 12",
    "widget-edit r3, classes changed": "Widget7.java",
}


def a_patch(path: str, *added: str) -> str:
    lines = "".join(f"+{line}\n" for line in added)
    return (
        f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
        f"@@ -1,0 +1,{len(added)} @@\n{lines}"
    )


def a_built_run(patch: str = "", **overrides: Any) -> BuiltRun:
    fields: dict[str, Any] = {
        "task": "widget-edit",
        "rep": 1,
        "review_findings": 0,
        "sent_back": 0,
        "consultations": 0,
    }
    run = cast("Run", SimpleNamespace(**{**fields, **overrides}))
    return BuiltRun(run, tools_page.patch_changes(patch))


class ToolFacts(unittest.TestCase):
    def test_findings_show_as_a_mean_over_the_range(self) -> None:
        facts = tool_facts([a_built_run(review_findings=n) for n in (0, 1, 5)])

        self.assertEqual(
            facts["changes the reviewers asked for, per run"],
            "2.0 (0–5)",  # noqa: RUF001
        )

    def test_a_run_without_a_ledger_enters_no_mean(self) -> None:
        facts = tool_facts(
            [a_built_run(review_findings=4), a_built_run(review_findings=None)]
        )

        self.assertEqual(
            facts["changes the reviewers asked for, per run"],
            "4.0 (4–4)",  # noqa: RUF001
        )

    def test_a_brief_counts_the_runs_that_changed_it(self) -> None:
        facts = tool_facts([a_built_run(a_patch(A_GLOSSARY, "a term")), a_built_run()])

        self.assertEqual(facts["runs that updated the glossary"], "1 of 2")

    def test_an_annotation_counts_the_runs_that_added_it(self) -> None:
        patch = a_patch(A_CLASS, '\t@Cacheable("widgets")', '\t@Cacheable("gadgets")')

        facts = tool_facts([a_built_run(patch), a_built_run()])

        self.assertEqual(facts["runs that added @Cacheable"], "1 of 2")

    def test_a_question_to_the_experts_counts_its_run_once(self) -> None:
        facts = tool_facts([a_built_run(consultations=2), a_built_run()])

        self.assertEqual(facts["runs that asked the experts mid-build"], "1 of 2")


class Output(unittest.TestCase):
    def test_an_escape_byte_in_a_recorded_name_is_printed_as_text(self) -> None:
        facts = {"codex": {"widget-edit r1, classes changed": "\x1b]0;x\x07.java"}}
        out = io.StringIO()
        with (
            mock.patch.object(overview_facts, "version_facts", lambda _version: facts),
            redirect_stdout(out),
        ):
            overview_facts.main(["v0.1.0"])

        self.assertNotIn("\x1b", out.getvalue())


class UnsupportedFigures(unittest.TestCase):
    def test_a_text_of_counted_figures_is_supported(self) -> None:
        text = (
            "Reviewers asked for 2.0 changes per run (0–5). Glossary in 8 of 12 runs."  # noqa: RUF001
        )

        self.assertEqual(unsupported_figures(text, SOME_FACTS), [])

    def test_a_figure_the_counts_lack_is_named(self) -> None:
        self.assertEqual(unsupported_figures("3 changes per run", SOME_FACTS), ["3"])

    def test_a_ratio_of_two_counted_numbers_is_no_counted_ratio(self) -> None:
        self.assertEqual(
            unsupported_figures("In 5 of 12 runs", SOME_FACTS), ["5 of 12"]
        )

    def test_every_way_to_write_a_ratio_is_checked(self) -> None:
        for text in ("5 out of 12 runs", "5/12 runs", "five of twelve runs"):
            with self.subTest(text=text):
                self.assertEqual(unsupported_figures(text, SOME_FACTS), ["5 of 12"])

    def test_a_digit_in_a_class_name_supports_no_figure(self) -> None:
        self.assertEqual(unsupported_figures("7 changes", SOME_FACTS), ["7"])


if __name__ == "__main__":
    unittest.main()
