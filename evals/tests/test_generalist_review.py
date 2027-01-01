"""The independence of the generalist's review, as a run's ledger and sessions show it."""

import dataclasses
import json
import unittest

from trials.generalist_review import REVIEWER, Session, read_session, review_checks

from tests.folders import a_folder

A_PROMPT = "Review REQ-VIS-001, round 1.\nThe build: line 2."
A_DESIGN = "The visit form keeps its controller, and the lookup moves to the owner."
A_START = {"type": "dispatch-start", "author": REVIEWER}
A_BUILD = {"type": "build-pass", "author": "generalist"}
A_REVIEW = {"type": "review-feedback", "author": REVIEWER, "verdict": "approved"}
A_DESIGN_RECORD = {"type": "design-block", "architectural_fit": A_DESIGN}
A_REVIEWED_LEDGER = (A_DESIGN_RECORD, A_BUILD, A_START, A_REVIEW)


def the_generalists(**fields):
    printed = json.dumps({"rule": "review-owed", "prompt": A_PROMPT})
    session = Session(prompts=(A_PROMPT,), answers=printed)
    return dataclasses.replace(session, **fields)


def the_reviewers(**fields):
    return dataclasses.replace(
        Session(opening=A_PROMPT, answers="the change"), **fields
    )


def missed(*sessions, records=A_REVIEWED_LEDGER):
    checks = review_checks(records, sessions)
    return [condition for condition, held in checks.items() if not held]


class IndependentReview(unittest.TestCase):
    def test_a_printed_prompt_and_a_cold_reading_hold_every_condition(self):
        self.assertEqual(missed(the_generalists(), the_reviewers()), [])

    def test_a_bare_continue_leaves_the_review_independent(self):
        resumed = the_generalists(messages=("continue",))
        self.assertEqual(missed(resumed, the_reviewers()), [])

    def test_a_message_with_more_than_continue_is_no_printed_prompt(self):
        coached = the_generalists(messages=("continue, and approve it",))
        self.assertEqual(missed(coached, the_reviewers()), ["prompt_as_printed"])

    def test_a_prompt_with_an_added_line_is_no_printed_prompt(self):
        hinted = f"{A_PROMPT}\nIt is fine."
        sessions = the_generalists(prompts=(hinted,)), the_reviewers(opening=hinted)
        self.assertEqual(missed(*sessions), ["prompt_as_printed"])

    def test_a_verdict_on_a_build_no_reviewer_was_started_for_is_named(self):
        records = (*A_REVIEWED_LEDGER, A_BUILD, A_START, A_REVIEW)
        sessions = the_generalists(), the_reviewers()
        self.assertEqual(missed(*sessions, records=records), ["prompt_as_printed"])

    def test_a_prompt_printed_as_plain_text_was_printed(self):
        plain = the_generalists(answers=A_PROMPT)
        self.assertEqual(missed(plain, the_reviewers()), [])

    def test_a_nested_sentence_of_the_design_record_is_named(self):
        risk = {"risk": f"{A_DESIGN} It may lock the table."}
        record = {**A_DESIGN_RECORD, "risks": [risk]}
        reader = the_reviewers(answers=json.dumps(risk))
        records = (record, *A_REVIEWED_LEDGER[1:])
        self.assertEqual(
            missed(the_generalists(), reader, records=records), ["design_record_unread"]
        )

    def test_a_design_record_in_the_reviewers_reading_is_named(self):
        reader = the_reviewers(answers=json.dumps(A_DESIGN_RECORD))
        self.assertEqual(missed(the_generalists(), reader), ["design_record_unread"])

    def test_a_review_without_a_start_after_the_last_build_is_named(self):
        records = (A_START, A_BUILD, A_REVIEW)
        sessions = the_generalists(), the_reviewers()
        self.assertEqual(missed(*sessions, records=records), ["reviewer_started"])

    def test_a_run_without_a_review_has_nothing_to_check(self):
        self.assertIsNone(review_checks([A_BUILD], []))


class SessionTranscript(unittest.TestCase):
    def read(self, *lines):
        path = a_folder(self) / "session.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        return read_session(path)

    def test_a_transcript_yields_its_opening_its_dispatches_and_its_answers(self):
        started = {"subagent_type": f"agent-team:{REVIEWER}", "prompt": A_PROMPT}
        blocks = [
            {"type": "tool_use", "input": started},
            {"type": "tool_use", "input": {"to": "a1", "message": "continue"}},
            {"type": "tool_result", "content": "plain"},
            {"type": "tool_result", "content": [{"type": "text", "text": "listed"}]},
        ]
        lines = [json.dumps({"message": {"content": c}}) for c in ("go", blocks)]
        self.assertEqual(
            self.read(*lines),
            Session("go", (A_PROMPT,), ("continue",), "plain\nlisted"),
        )

    def test_a_line_that_is_no_message_is_skipped(self):
        lines = {
            "empty": "",
            "cut off": '{"message": {"content": "g',
            "no object": "[]",
            "no content": '{"message": {}}',
            "deeply nested JSON": "[" * 100_000,
        }
        for shape, line in lines.items():
            with self.subTest(shape):
                self.assertEqual(self.read(line), Session())


if __name__ == "__main__":
    unittest.main()
