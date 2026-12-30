"""The router's stated guarantees against ledgers that slipped past them: stale inputs, the human pause, malformed authors, and split plans at scale."""

import unittest
import unittest.mock

from handoff import DESIGNER, GRADER, HUMAN, IMPLEMENTER, PLAN_ENGINE, PRODUCT, routing

from tests.handoff.test_routing import (
    A_REVIEWER,
    AUTOFIX,
    ESCALATE,
    FULL_ROSTER,
    OTHER_REQ_ID,
    OTHER_REVIEWERS,
    TRUNCATION,
    a_planned_entry,
    a_request,
    a_response,
    a_start,
    an_escalate_round,
    an_intake,
    an_override,
    approvals,
    approved,
    dissent,
)
from tests.support import A_SLICE, a_slice_record, route

UNFINISHED = "unfinished_requirements"
UNANSWERED = "unanswered_human_requests"
OWNER_ABSENT = "owner_absent_intakes"
A_CHANGED_NON_GOAL = "NG-5"
SOME_ERRORS = ["acceptance_criteria: fewer than minItems 1"]
SPLIT_PAIRS = 1000
JUDGEMENTS_PER_ENTRY = 4
REVIEW_READS_PER_ENTRY = 2
A_LIST_AUTHOR = ["x"]


class LineGate:
    """A gate that fails the records on the given lines and passes every other."""

    def __init__(self, *lines):
        self._lines = set(lines)

    def errors(self, entry, _record_type):
        return list(SOME_ERRORS) if entry.no in self._lines else []


def a_prd(**fields):
    return a_slice_record("prd-entry", author=PRODUCT, **fields)


def a_design(**fields):
    return a_slice_record("design-block", author=DESIGNER, verdict="minor", **fields)


def a_build():
    return a_slice_record("build-pass", author=IMPLEMENTER)


def a_full_plan():
    return a_slice_record(
        "review-plan",
        author=PLAN_ENGINE,
        risk="high",
        scope="full-diff",
        roster=list(FULL_ROSTER),
        basis={"tree_sha": "t1", "pass": "first"},
        rationale="x",
    )


def a_verdict():
    return a_slice_record("grader-verdict", author=GRADER, verdict="skim")


def a_reviewed_build():
    return [a_start(IMPLEMENTER), a_build(), a_full_plan(), *approvals()]


class RequirementGateAfterTheDesign(unittest.TestCase):
    """Gate 1 holds for the entry the build implements, wherever later records put it."""

    def test_an_entry_that_fails_its_gate_never_completes_behind_a_design(self):
        ledger = [an_intake(), a_prd(), a_design(), *a_reviewed_build(), a_verdict()]
        its_line = 2

        decision = route(*ledger, gate=LineGate(its_line))

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_the_same_entry_as_the_latest_record_bounces_the_same_way(self):
        decision = route(an_intake(), a_prd(), gate=LineGate(2))

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_an_entry_rewritten_inside_a_consultation_is_gated_before_review(self):
        ledger = [
            an_intake(),
            a_prd(),
            a_start(DESIGNER),
            a_request(author=DESIGNER, target=PRODUCT),
            a_start(PRODUCT),
            a_prd(),
            a_response(author=PRODUCT, in_response_to=4),
            a_design(),
            *a_reviewed_build(),
        ]
        the_rewrite = 6

        decision = route(*ledger, gate=LineGate(the_rewrite))

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_changed_non_goal_no_override_names_bounces_behind_a_consultation(self):
        ledger = [
            an_intake(),
            a_prd(),
            a_request(author=DESIGNER, target=PRODUCT),
            a_prd(),
            a_response(author=PRODUCT, in_response_to=3),
        ]

        decision = route(*ledger, delta=(A_CHANGED_NON_GOAL,))

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn(A_CHANGED_NON_GOAL, " ".join(decision.context["errors"]))

    def test_a_bounce_behind_an_answer_to_the_product_expert_names_the_answer(self):
        # The expert that owes the entry asked for the decision it lacks: a
        # bounce without the answer sends it to ask again.
        ledger = [
            an_intake(),
            a_prd(),
            a_start(PRODUCT),
            a_request(author=PRODUCT, target=HUMAN),
            a_response(author=HUMAN, in_response_to=4),
        ]
        the_answer = len(ledger)

        decision = route(*ledger, delta=(A_CHANGED_NON_GOAL,))

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["answer"], the_answer)

    def test_a_changed_non_goal_the_entry_overrides_passes_behind_a_design(self):
        override = {"non_goal_id": A_CHANGED_NON_GOAL}
        ledger = [
            an_intake(),
            a_prd(scope_overrides=[override]),
            a_design(),
            *a_reviewed_build(),
        ]

        decision = route(*ledger, delta=(A_CHANGED_NON_GOAL,))

        self.assertEqual(decision.rule, "grade")

    def test_a_changed_non_goal_another_slices_entry_overrides_passes(self):
        override = {"non_goal_id": A_CHANGED_NON_GOAL}
        ledger = [
            an_intake(),
            a_prd(),
            a_design(),
            *a_reviewed_build(),
            a_prd(req_id=OTHER_REQ_ID, scope_overrides=[override]),
        ]

        decision = route(*ledger, req_id=A_SLICE, delta=(A_CHANGED_NON_GOAL,))

        self.assertEqual(decision.rule, "grade")

    def test_an_unreadable_prd_baseline_bounces_no_entry_behind_a_design(self):
        ledger = [an_intake(), a_prd(), a_design(), *a_reviewed_build()]

        self.assertEqual(route(*ledger, delta=None).rule, "grade")

    def test_a_passing_entry_behind_a_design_changes_nothing(self):
        ledger = [an_intake(), a_prd(), a_design(), *a_reviewed_build()]

        self.assertEqual(route(*ledger).rule, "grade")

    def test_a_superseded_failing_entry_is_not_gated_again(self):
        ledger = [an_intake(), a_prd(), a_prd(), a_design(), *a_reviewed_build()]

        self.assertEqual(route(*ledger, gate=LineGate(2)).rule, "grade")


def a_finished_slice(**fields):
    records = [an_intake(), a_prd(), a_design(), *a_reviewed_build(), a_verdict()]
    return [{**record, **fields} for record in records]


class WhatACompletedFeaturesLedgerStillOwes(unittest.TestCase):
    """A completed feature names the other requirements in flight and the questions the human has not answered."""

    def test_a_ledger_of_one_finished_requirement_names_none(self):
        decision = route(*a_finished_slice())

        self.assertEqual(decision.rule, "feature-complete")
        self.assertNotIn(UNFINISHED, decision.context)
        self.assertNotIn(UNANSWERED, decision.context)
        self.assertNotIn(OWNER_ABSENT, decision.context)

    def test_a_requirement_still_in_flight_is_named(self):
        ledger = [a_prd(req_id=OTHER_REQ_ID), *a_finished_slice()]

        decision = route(*ledger)

        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context[UNFINISHED], [OTHER_REQ_ID])

    def test_another_finished_requirement_is_not_named(self):
        ledger = [*a_finished_slice(req_id=OTHER_REQ_ID), *a_finished_slice()]

        self.assertNotIn(UNFINISHED, route(*ledger).context)

    def test_a_question_the_absent_owner_never_answered_is_named(self):
        asked = a_request(author=IMPLEMENTER, target=HUMAN)
        asked_on = a_request(author=IMPLEMENTER, target=DESIGNER)
        intake = an_intake(owner_present=False)
        ledger = [intake, asked, asked_on, *a_finished_slice()[1:]]
        its_line = 2

        decision = route(*ledger)

        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context[UNANSWERED], [its_line])

    def test_a_slice_run_without_its_owner_names_its_intake(self):
        ledger = [an_intake(owner_present=False), *a_finished_slice()[1:]]
        the_intake = 1

        decision = route(*ledger)

        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context[OWNER_ABSENT], [the_intake])


class ReintakeDuringReview(unittest.TestCase):
    """A human intake recorded after the entry the build implements is a new instruction, whatever lands after it."""

    def ledger(self, *tail):
        return [
            an_intake(),
            a_prd(),
            a_design(),
            a_start(IMPLEMENTER),
            a_build(),
            a_full_plan(),
            *approvals(FULL_ROSTER[:3]),
            *tail,
        ]

    def a_reintake(self):
        return an_intake(request="STOP: do y instead")

    def test_a_late_reviewer_record_does_not_drop_the_reintake(self):
        decision = route(*self.ledger(self.a_reintake(), approved(FULL_ROSTER[3])))

        self.assertEqual(decision.rule, "intake-ready")

    def test_the_reintake_as_the_latest_record_routes_the_same_way(self):
        decision = route(*self.ledger(approved(FULL_ROSTER[3]), self.a_reintake()))

        self.assertEqual(decision.rule, "intake-ready")

    def test_a_grader_verdict_after_the_reintake_closes_nothing(self):
        ledger = self.ledger(self.a_reintake(), approved(FULL_ROSTER[3]), a_verdict())

        self.assertEqual(route(*ledger).rule, "intake-ready")


class StickyHumanPause(unittest.TestCase):
    """A human-targeted request waits for the response that names it."""

    def ledger(self, *tail):
        return [
            an_intake(),
            a_prd(),
            a_design(),
            a_start(IMPLEMENTER),
            a_request(target=DESIGNER),
            a_request(target=HUMAN),
            *tail,
        ]

    def test_an_agents_response_to_an_earlier_request_does_not_lift_it(self):
        ledger = self.ledger(a_start(DESIGNER), a_response(in_response_to=5))

        self.assertEqual(route(*ledger).rule, "human-consultation")

    def test_a_response_naming_a_line_that_is_no_request_does_not_lift_it(self):
        for named in (1, 99, None, "6", True):
            with self.subTest(in_response_to=named):
                ledger = self.ledger(a_response(author=HUMAN, in_response_to=named))

                self.assertEqual(route(*ledger).rule, "human-consultation")

    def test_an_answer_to_a_later_agent_request_does_not_lift_an_earlier_question(self):
        ledger = [
            an_intake(),
            a_request(author=IMPLEMENTER, target=HUMAN),
            a_request(author=PRODUCT, target=DESIGNER),
            a_response(author=DESIGNER, in_response_to=3),
        ]

        decision = route(*ledger)

        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.errors, ())

    def test_a_human_reply_that_names_no_question_is_reported_with_its_reason(self):
        ledger = self.ledger(a_response(author=HUMAN, in_response_to=1))
        the_reply, the_question = 7, 6

        decision = route(*ledger)

        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["unmatched_response_line"], the_reply)
        (error,) = decision.errors
        self.assertIn(f"consultation-response at line {the_reply}", error)
        self.assertIn("in_response_to (1)", error)
        self.assertIn(f"line {the_question}", error)

    def test_one_answer_releases_a_question_its_author_asked_twice(self):
        ledger = [
            an_intake(),
            a_request(author=IMPLEMENTER, target=HUMAN),
            a_request(author=IMPLEMENTER, target=HUMAN),
            a_response(author=HUMAN, in_response_to=3),
        ]

        decision = route(*ledger)

        self.assertEqual(
            (decision.rule, decision.next), ("consultation-return", (IMPLEMENTER,))
        )

    def test_another_authors_question_stays_held_and_the_halt_says_which_was_answered(
        self,
    ):
        ledger = [
            an_intake(),
            a_request(author=DESIGNER, target=HUMAN),
            a_request(author=IMPLEMENTER, target=HUMAN),
            a_response(author=HUMAN, in_response_to=3),
        ]
        still_open, answered = 2, 3

        decision = route(*ledger)

        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["answered_line"], answered)
        self.assertIn(
            f"the question at line {still_open} is a separate one still open",
            decision.reason,
        )

    def test_the_response_naming_the_human_request_lifts_it(self):
        ledger = self.ledger(a_response(author=HUMAN, in_response_to=6))

        self.assertEqual(route(*ledger).rule, "consultation-return")


class MalformedAuthor(unittest.TestCase):
    def test_a_list_author_beside_an_open_escalate_finding_never_raises(self):
        ledger = [
            a_prd(),
            a_design(),
            *an_escalate_round(),
            a_slice_record(
                "review-feedback", author=A_LIST_AUTHOR, verdict="approved", findings=[]
            ),
        ]

        self.assertEqual(route(*ledger).rule, "escalate-finding-halt")

    def test_a_list_author_on_the_escalating_record_never_raises(self):
        ledger = [
            a_prd(),
            a_design(),
            a_build(),
            *approvals(OTHER_REVIEWERS),
            a_slice_record(
                "review-feedback",
                author=A_LIST_AUTHOR,
                verdict="changes_requested",
                findings=[ESCALATE],
            ),
        ]

        decision = route(*ledger)

        # A record under a list author is no roster reviewer's: the one
        # reviewer with no record of its own is still owed.
        self.assertEqual(
            (decision.rule, decision.next), ("reviews-needed", (A_REVIEWER,))
        )


class TruncationOnAnApproval(unittest.TestCase):
    def test_an_approved_verdict_carrying_a_truncation_finding_bounces(self):
        ledger = [
            a_prd(),
            a_design(),
            a_build(),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[TRUNCATION], verdict="approved"),
        ]

        decision = route(*ledger)

        self.assertEqual(decision.rule, "review-record-invalid")


class SplitPlanAtScale(unittest.TestCase):
    """A thousand repeats of one split entry, each followed by a build."""

    def setUp(self):
        self.ledger = [an_intake()]
        for _ in range(SPLIT_PAIRS):
            self.ledger += [a_planned_entry(1, 2), a_build()]

    def test_each_split_entry_is_judged_once(self):
        # The walk is counted, not timed: the count does not move with the
        # machine's load, and re-deriving the sequence per prefix squares it.
        judge = routing._slice_sequence_defect
        with unittest.mock.patch.object(
            routing, "_slice_sequence_defect", side_effect=judge
        ) as judged:
            route(*self.ledger)

        self.assertLessEqual(judged.call_count, JUDGEMENTS_PER_ENTRY * SPLIT_PAIRS)

    def test_the_review_state_of_each_repeat_is_read_at_most_twice(self):
        # Counted for the same reason: a prefix routed once per later entry
        # would read the review state a quarter of a million times.
        review_state = routing._review_state
        with unittest.mock.patch.object(
            routing, "_review_state", side_effect=review_state
        ) as read:
            decision = route(*self.ledger)

        self.assertLessEqual(read.call_count, REVIEW_READS_PER_ENTRY * SPLIT_PAIRS)
        self.assertEqual((decision.rule, decision.next), ("prd-approved", (DESIGNER,)))


class OrderedGradingAndStaleVerdicts(unittest.TestCase):
    def test_a_requirement_rewritten_after_the_order_to_grade_voids_it(self):
        decision = route(
            a_build(),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            an_override(GRADER),
            a_start(GRADER),
            a_prd(),
            a_verdict(),
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_verdict_on_an_earlier_build_does_not_close_a_later_one(self):
        decision = route(
            a_prd(),
            a_design(),
            *a_reviewed_build(),
            a_verdict(),
            *a_reviewed_build(),
        )

        self.assertEqual(decision.rule, "grade")
        self.assertEqual(decision.next, (GRADER,))


if __name__ == "__main__":
    unittest.main()
