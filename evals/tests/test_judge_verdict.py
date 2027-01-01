"""Unit suite for the reading of the judge's answer: the score rule and the recorded sample."""

import unittest
from typing import Any

from records.judge_verdict import FACET_QUESTIONS, facet_score, sample_from_verdict

SOME_EVIDENCE = "no test sends a blank date"


def a_verdict(**ratings: int) -> dict[str, Any]:
    """Build an answer without a defect, except the questions named with a rating."""
    return {
        facet: {
            question: {
                "rating": ratings.get(question, 0),
                "evidence": SOME_EVIDENCE if question in ratings else "",
            }
            for question in questions
        }
        for facet, questions in FACET_QUESTIONS.items()
    }


class FacetScore(unittest.TestCase):
    def test_a_facet_without_a_defect_scores_five(self) -> None:
        self.assertEqual(facet_score([0, 0, 0, 0]), 5.0)

    def test_the_worst_defect_sets_the_score(self) -> None:
        self.assertEqual(facet_score([0, 3, 0, 0]), 2.0)

    def test_each_further_defect_point_costs_a_quarter(self) -> None:
        self.assertEqual(facet_score([2, 1, 1, 0]), 2.5)

    def test_a_score_never_falls_below_one(self) -> None:
        self.assertEqual(facet_score([3, 3, 3, 3]), 1.0)


class SampleFromVerdict(unittest.TestCase):
    def test_a_defect_lowers_its_own_facet_alone(self) -> None:
        sample = sample_from_verdict(a_verdict(gaps=2))

        scores = {facet: sample[facet] for facet in FACET_QUESTIONS}
        self.assertEqual(
            scores, dict.fromkeys(FACET_QUESTIONS, 5.0) | {"test_quality": 3.0}
        )

    def test_a_sample_keeps_the_evidence_of_each_defect_found(self) -> None:
        sample = sample_from_verdict(a_verdict(gaps=2))

        self.assertEqual(
            sample["findings"],
            [
                {
                    "facet": "test_quality",
                    "question": "gaps",
                    "rating": 2,
                    "evidence": SOME_EVIDENCE,
                }
            ],
        )

    def test_a_sample_keeps_what_the_judge_listed_before_rating(self) -> None:
        conditions = [{"condition": "a page below one", "proven_by": "none"}]

        sample = sample_from_verdict(a_verdict() | {"conditions": conditions})

        self.assertEqual(sample["conditions"], conditions)

    def test_an_inventory_the_judge_left_out_does_not_read_as_empty(self) -> None:
        self.assertNotIn("conditions", sample_from_verdict(a_verdict()))

    def test_an_answer_without_one_question_is_refused(self) -> None:
        verdict = a_verdict()
        del verdict["doc_writing"]["clear"]

        with self.assertRaisesRegex(ValueError, "doc_writing.clear"):
            sample_from_verdict(verdict)

    def test_a_rating_outside_the_scale_is_refused(self) -> None:
        for rating in (-1, 4, True, "2", None):
            with self.subTest(rating=rating):
                verdict = a_verdict()
                verdict["design_fit"]["model"]["rating"] = rating

                with self.assertRaisesRegex(ValueError, "design_fit.model"):
                    sample_from_verdict(verdict)


if __name__ == "__main__":
    unittest.main()
