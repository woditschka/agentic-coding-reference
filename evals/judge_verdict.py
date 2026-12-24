"""Read the blind judge's answer to rubric v2 and turn its defect ratings into facet scores."""

from typing import Any

# The rubric's questions per facet, in render order. The rubric file states what
# each one asks; a test holds the two rosters together.
FACET_QUESTIONS = {
    "design_fit": ("placement", "model", "boundaries", "fit_for_purpose"),
    "test_quality": ("proof", "gaps", "readable", "independent"),
    "maintainability": ("one_place", "surprise", "test_coupling", "test_weight"),
    "doc_fit": ("stale", "missing", "contradiction", "noise"),
    "doc_writing": ("clear", "concise", "exact", "right_level"),
}
# What the judge lists before it rates, kept as the evidence behind the ratings.
INVENTORIES = ("conditions", "false_statements")

BEST_SCORE = 5.0
WORST_SCORE = 1.0
SEVERE = 3
FURTHER_DEFECT_SHARE = 0.25


def facet_score(ratings: list[int]) -> float:
    """Score one facet from its defect ratings: the worst sets it, each further point costs a quarter."""
    # A mean would dilute one severe defect among three clean answers.
    worst = max(ratings)
    further = sum(ratings) - worst
    return max(WORST_SCORE, BEST_SCORE - worst - further * FURTHER_DEFECT_SHARE)


def _answer(verdict: dict[str, Any], facet: str, question: str) -> tuple[int, str]:
    """Return one question's rating and evidence, raising ValueError on a malformed answer."""
    facet_answers = verdict.get(facet)
    answer = facet_answers.get(question) if isinstance(facet_answers, dict) else None
    rating = answer.get("rating") if isinstance(answer, dict) else None
    if type(rating) is not int or not 0 <= rating <= SEVERE:
        msg = f"{facet}.{question} carries no rating from 0 to {SEVERE}"
        raise ValueError(msg)
    evidence = answer.get("evidence") if isinstance(answer, dict) else None
    return rating, evidence if isinstance(evidence, str) else ""


def sample_from_verdict(verdict: dict[str, Any]) -> dict[str, Any]:
    """Build one recorded sample: a score per facet, each defect found, and the judge's inventories.

    Raises ValueError when an answer is missing or its rating is out of range. An inventory
    the judge left out stays out, since an empty one says that it found nothing.
    """
    sample: dict[str, Any] = {}
    findings: list[dict[str, Any]] = []
    for facet, questions in FACET_QUESTIONS.items():
        ratings = []
        for question in questions:
            rating, evidence = _answer(verdict, facet, question)
            ratings.append(rating)
            if rating:
                findings.append(
                    {
                        "facet": facet,
                        "question": question,
                        "rating": rating,
                        "evidence": evidence,
                    }
                )
        sample[facet] = facet_score(ratings)
    sample["findings"] = findings
    for name in INVENTORIES:
        if isinstance(entries := verdict.get(name), list):
            sample[name] = entries
    return sample
