#!/usr/bin/env python3
"""The routing core in process: one test per rule of the Handoff Conditions table, the gates, the recovery ladders, the consultation roundtrip, and the cross-cutting invariants."""

import dataclasses
import itertools
import time
import unittest
import unittest.mock

from handoff import (
    DESIGNER,
    GRADER,
    HUMAN,
    IMPLEMENTER,
    PLAN_ENGINE,
    PLANNER,
    PRODUCT,
    RECORD_TYPES,
    RETRY_CAP,
    REVIEW_ROUND_CAP,
    ROUTE_ENGINE,
    ROUTINE_IMPLEMENTER,
    STANDING_HALTS,
    Decision,
    blocked,
    dispatch,
    escalate,
    routing,
)
from handoff.routing import (
    CONSULTATION_CAP,
    DISPATCH_BUDGET,
    RETRIAGE_CAP,
    SILENT_REPEATS,
    RouteInput,
    SplitWalk,
    route_context,
    route_slice,
)
from handoff.schema import LogEntry

from tests.support import (
    A_SLICE,
    FLOOR,
    NO_SCHEMAS_DIR,
    PIPELINE_TYPES,
    SOME_TS,
    FakeGate,
    a_slice_record,
    route,
)

ROOT = "root"
# Two requirements that each wait on a refactor; the first sorts ahead of the second.
WAITING_FIRST = "REQ-AA-001"
ITS_REFACTOR = "REQ-AB-001"
WAITING_SECOND = "REQ-CC-001"
THE_OTHER_REFACTOR = "REQ-CD-001"
A_REVIEWER = "doc-reviewer"
ANOTHER_REVIEWER = "security-reviewer"
OFF_ROSTER_REVIEWER = "polish-reviewer"
EXTRA_REVIEWER = "perf-reviewer"
FULL_ROSTER = tuple(FLOOR)
OTHER_REVIEWERS = tuple(r for r in FULL_ROSTER if r != A_REVIEWER)
THIS_REQ_ID = A_SLICE
OTHER_REQ_ID = "REQ-B-001"
A_SECOND_REFACTOR = "REQ-C-001"
# A slice opened while another requirement waits on its refactor.
OPENED_BESIDE = "REQ-D-001"
SEVERAL_REPEATS = 6
SOME_ERRORS = ["a gate error"]
SOME_DELTA = ("NG-5",)
VARIANT_HUMAN = "Human"
SOME_QUESTION = "Is REQ-XX-001's scope one behavior?"
FIRST_LINE = 1
NO_SUCH_LINE = 99
FIRST_ROUND = 1
BELOW_THE_CAP = REVIEW_ROUND_CAP - 1
CAPPED_ROUND = REVIEW_ROUND_CAP
PAST_THE_CAP = REVIEW_ROUND_CAP + 1
SOME_ROUNDS_PAST_THE_CAP = 3
DISSENTS_TO_CHURN = 3
TRUNCATION_RUN = 3
FIRST_RETRY = 1
FIRST_CONTINUATION = 1

EXTRA_REVIEWER_LAYOUT = {"harness": {"extra_reviewers": [EXTRA_REVIEWER]}}
GRADING_OFF = {"harness": {"auto_grade": False}}
GRADING_ON = {"harness": {"auto_grade": True}}
GRADING_MISTYPED = {"harness": {"auto_grade": "false"}}

CRITICAL_BLOCKED = {
    "tag": "blocked",
    "location": "src/widget:1",
    "description": "d",
    "severity": "critical",
}
CLARIFY = {
    "tag": "clarify",
    "location": "src/widget:1",
    "description": "d",
    "clarify_target": DESIGNER,
}
ESCALATE = {"tag": "escalate", "location": "src/widget:1", "description": "d"}
PRD_CLARIFY = {
    "tag": "clarify",
    "location": "docs/prd.md:9",
    "description": "d",
    "clarify_target": PRODUCT,
}
DESIGN_DOC_CLARIFY = {
    "tag": "clarify",
    "location": "docs/system-design.md:7",
    "description": "d",
    "clarify_target": DESIGNER,
}
TRUNCATION = {
    "tag": "truncation",
    "location": "src/",
    "description": "planned checkpoint reached",
}


def autofix(severity="fixable", location="src/widget:1"):
    return {
        "tag": "autofix",
        "location": location,
        "description": "d",
        "fix": "f",
        "severity": severity,
    }


AUTOFIX = autofix()


def approved(reviewer):
    return a_slice_record(
        "review-feedback", author=reviewer, verdict="approved", findings=[]
    )


def approvals(reviewers=FULL_ROSTER):
    return [approved(r) for r in reviewers]


def dissent(reviewer=A_REVIEWER, findings=(AUTOFIX,), verdict="changes_requested"):
    return a_slice_record(
        "review-feedback", author=reviewer, verdict=verdict, findings=list(findings)
    )


def review_pass(dissenter=A_REVIEWER, severity="fixable"):
    """One full review pass: build-pass, every other reviewer approving, one dissent."""
    others = [r for r in FULL_ROSTER if r != dissenter]
    return [
        a_slice_record("build-pass"),
        *approvals(others),
        dissent(dissenter, (autofix(severity),)),
    ]


def review_passes(count, severity="fixable"):
    return [record for _ in range(count) for record in review_pass(severity=severity)]


def line_of(records, record):
    """The one-based ledger line the record lands on."""
    return records.index(record) + 1


def truncation_pass(dissenter=A_REVIEWER):
    """One full review pass whose only dissent is a truncation checkpoint."""
    others = [r for r in FULL_ROSTER if r != dissenter]
    return [
        a_slice_record("build-pass"),
        *approvals(others),
        dissent(dissenter, (TRUNCATION,), verdict="blocked"),
    ]


def a_plan(**fields):
    base = {
        "author": PLAN_ENGINE,
        "scope": "full-diff",
        "basis": {"tree_sha": "t1", "pass": "first"},
        "rationale": "x",
    }
    base.update(fields)
    return a_slice_record("review-plan", **base)


def implementer_start():
    return a_slice_record(
        "dispatch-start", author=IMPLEMENTER, responding_to=[FIRST_LINE]
    )


def an_intake(**fields):
    base = {
        "author": HUMAN,
        "request": "add a specialty filter to the vet list",
        "decisions": ["ship it on the existing list page"],
    }
    base.update(fields)
    return a_slice_record("intake-decision", **base)


def a_request(author=IMPLEMENTER, target=DESIGNER, **fields):
    return a_slice_record(
        "consultation-request", author=author, target=target, **fields
    )


def a_response(author=DESIGNER, in_response_to=2, **fields):
    return a_slice_record(
        "consultation-response", author=author, in_response_to=in_response_to, **fields
    )


def a_start(author):
    return a_slice_record("dispatch-start", author=author)


def a_conflicting_design():
    return a_slice_record(
        "design-block", verdict="conflicting", escalations=["e"], author=DESIGNER
    )


def an_escalate_round(findings=(ESCALATE,), verdict="changes_requested"):
    """One full review pass whose last report carries an escalate finding; five lines."""
    return [
        a_slice_record("build-pass", author=IMPLEMENTER),
        *approvals(OTHER_REVIEWERS),
        dissent(findings=findings, verdict=verdict),
    ]


def a_decision(*agents, rule="prd-approved", **fields):
    """A dispatch the engine recorded for the routed slice."""
    base = {"author": ROUTE_ENGINE, "decision": "dispatch", "rule": rule}
    return a_slice_record("route-decision", next=list(agents), **{**base, **fields})


def a_halt(rule, **fields):
    """A blocked decision the engine recorded for the routed slice."""
    base = {"author": ROUTE_ENGINE, "decision": "blocked", "rule": rule}
    return a_slice_record("route-decision", **{**base, **fields})


def an_override(*agents, **fields):
    """A dispatch root recorded off the table on a human's order."""
    base = {
        "author": ROOT,
        "decision": "dispatch",
        "rule": "override",
        "reason": "the owner ordered it",
    }
    return a_slice_record("route-decision", next=list(agents), **{**base, **fields})


def an_answer(halt_line, outcome="continue", **fields):
    """The human's recorded answer to the halt at a line."""
    base = {
        "author": HUMAN,
        "halt_line": halt_line,
        "outcome": outcome,
        "decision": "go on",
    }
    return a_slice_record("human-decision", **{**base, **fields})


def a_recorded(decision):
    """The route-decision record the recording form writes for a decision."""
    fields = {"author": ROUTE_ENGINE, "decision": decision.kind, "rule": decision.rule}
    if decision.kind == "dispatch":
        fields["next"] = list(decision.next)
    if decision.context.get("then"):
        fields["then"] = list(decision.context["then"])
    return a_slice_record("route-decision", **fields)


class DecisionJson(unittest.TestCase):
    def test_a_dispatch_lists_its_keys_in_contract_order(self):
        decision = dispatch(
            [IMPLEMENTER], "a-rule", "why", THIS_REQ_ID, round=FIRST_ROUND
        )

        payload = decision.as_json()

        self.assertEqual(
            list(payload), ["decision", "next", "rule", "reason", "req_id", "context"]
        )
        self.assertEqual(payload["next"], [IMPLEMENTER])

    def test_a_bounce_carries_its_errors_first_inside_the_context(self):
        decision = dispatch(
            [IMPLEMENTER],
            "a-rule",
            "why",
            THIS_REQ_ID,
            errors=SOME_ERRORS,
            round=FIRST_ROUND,
        )

        payload = decision.as_json()

        self.assertNotIn("errors", payload)
        self.assertEqual(list(payload["context"]), ["errors", "round"])

    def test_a_blocked_decision_lists_errors_before_the_context(self):
        decision = blocked("a-rule", "why", THIS_REQ_ID, SOME_ERRORS, cause="x")

        self.assertEqual(
            list(decision.as_json()),
            ["decision", "rule", "reason", "req_id", "errors", "context"],
        )

    def test_an_escalate_lists_its_keys_in_contract_order(self):
        decision = escalate("a-rule", "why", THIS_REQ_ID, author="x")

        self.assertEqual(
            list(decision.as_json()),
            ["decision", "rule", "reason", "req_id", "context"],
        )

    def test_empty_payload_fields_are_omitted(self):
        payload = escalate("a-rule", "why").as_json()

        self.assertEqual(
            payload, {"decision": "escalate", "rule": "a-rule", "reason": "why"}
        )

    def test_a_falsy_req_id_is_omitted(self):
        self.assertNotIn("req_id", blocked("a-rule", "why", "").as_json())


class SliceSelection(unittest.TestCase):
    def test_an_empty_log_escalates_with_no_active_slice(self):
        decision = route()

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "no-active-slice")

    def test_a_latest_record_without_a_req_id_blocks(self):
        decision = route({"type": "prd-entry", "ts": SOME_TS, "author": "tester"})

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "missing-req-id")

    def test_an_unknown_req_id_blocks(self):
        decision = route(a_slice_record("prd-entry"), req_id="REQ-Z-999")

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "unknown-req-id")
        self.assertEqual(decision.req_id, "REQ-Z-999")

    def test_the_req_id_argument_selects_the_slice(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID),
            req_id=THIS_REQ_ID,
        )

        self.assertEqual(decision.req_id, THIS_REQ_ID)
        self.assertEqual(decision.next, (DESIGNER,))

    def test_the_latest_record_names_the_slice_by_default(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID),
        )

        self.assertEqual(decision.req_id, OTHER_REQ_ID)

    def test_a_malformed_reviewer_roster_blocks_as_layout_invalid(self):
        layout = {"harness": {"extra_reviewers": EXTRA_REVIEWER}}

        decision = route(a_slice_record("build-pass"), layout=layout)

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "layout-invalid")

    def test_a_log_of_root_notes_alone_escalates_with_no_substantive_record(self):
        note = a_slice_record(
            "design-doc-autofix", author=ROOT, file="docs/system-design.md"
        )

        decision = route(note)

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "no-substantive-record")


class IntakeRow(unittest.TestCase):
    def test_an_intake_decision_dispatches_the_product_expert(self):
        decision = route(an_intake())

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "intake-ready")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_an_invalid_intake_blocks_for_the_owner(self):
        # No agent bounce target exists for a human-authored record: the halt
        # puts the fix with the owner.
        decision = route(an_intake(), gate=FakeGate(intake_decision=SOME_ERRORS))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "intake-record-invalid")
        self.assertEqual(decision.errors, tuple(SOME_ERRORS))

    def test_a_prd_entry_supersedes_the_intake_row(self):
        decision = route(an_intake(), a_slice_record("prd-entry", author=PRODUCT))

        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))


class PrdGate(unittest.TestCase):
    def test_a_passing_prd_entry_dispatches_the_designer(self):
        decision = route(a_slice_record("prd-entry", author=PRODUCT))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_gate_failure_bounces_the_product_expert_with_the_errors(self):
        decision = route(
            a_slice_record("prd-entry"), gate=FakeGate(prd_entry=SOME_ERRORS)
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["errors"], SOME_ERRORS)

    def test_a_failing_entry_bounces_under_a_later_design_or_consultation(self):
        later_records = {
            "design-block": [a_slice_record("design-block", verdict="covered")],
            "consultation": [
                a_request(PRODUCT, DESIGNER),
                a_response(DESIGNER, in_response_to=2),
            ],
        }
        for name, later in later_records.items():
            with self.subTest(later=name):
                decision = route(
                    a_slice_record("prd-entry", author=PRODUCT),
                    *later,
                    gate=FakeGate(prd_entry=SOME_ERRORS),
                )

                self.assertEqual(decision.rule, "prd-gate-failed")
                self.assertEqual(decision.next, (PRODUCT,))

    def test_a_changed_non_goal_without_an_override_bounces(self):
        decision = route(a_slice_record("prd-entry"), delta=SOME_DELTA)

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("NG-5", " ".join(decision.context["errors"]))

    def test_a_dispatch_override_after_an_intake_on_any_slice_bounces(self):
        override = {
            "non_goal_id": "NG-5",
            "owner_decision": "yes",
            "source": "dispatch",
        }
        decision = route(
            an_intake(req_id=OTHER_REQ_ID),
            a_slice_record("prd-entry", scope_overrides=[override]),
            delta=SOME_DELTA,
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn(
            "not valid once a human intake-decision exists",
            decision.context["errors"][0],
        )

    def test_an_unreadable_scope_lock_baseline_fails_closed(self):
        decision = route(a_slice_record("prd-entry"), delta=None)

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("fails closed", " ".join(decision.context["errors"]))

    def test_a_designer_authored_sibling_prd_entry_escalates_as_refactor_first(self):
        # Route must not advance the sibling on its own; ordering is the
        # coordinator's call.
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
        )

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "refactor-first")


class DesignGate(unittest.TestCase):
    def test_an_implementable_verdict_dispatches_the_implementer(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["verdict"], "covered")

    def test_a_routine_rated_first_dispatch_runs_the_routine_variant(self):
        decision = route(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="routine"
            )
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (ROUTINE_IMPLEMENTER,))
        self.assertEqual(decision.context["tier_reason"], "initial:rated-routine")

    def test_an_involved_rated_first_dispatch_runs_the_base_tier(self):
        decision = route(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="involved"
            )
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["tier_reason"], "initial")

    def test_an_unknown_verdict_bounces_the_designer(self):
        decision = route(a_slice_record("design-block", verdict="bogus"))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "design-gate-failed")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_gate_failure_bounces_the_designer_with_the_errors(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            gate=FakeGate(design_block=SOME_ERRORS),
        )

        self.assertEqual(decision.rule, "design-gate-failed")
        self.assertEqual(decision.context["errors"], SOME_ERRORS)

    def test_a_boolean_supersedes_pointer_fails_the_gate(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record(
                "design-block", verdict="covered", supersedes_record_at=True
            ),
        )

        self.assertEqual(decision.rule, "design-gate-failed")
        self.assertIn("supersedes_record_at (True)", decision.context["errors"][0])

    def test_a_dangling_supersedes_pointer_fails_the_gate(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record(
                "design-block", verdict="covered", supersedes_record_at=NO_SUCH_LINE
            ),
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "design-gate-failed")
        self.assertIn("supersedes_record_at", decision.context["errors"][0])

    def test_a_valid_supersedes_pointer_passes_the_gate(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", retry=FIRST_RETRY),
            a_slice_record(
                "design-block", verdict="minor", supersedes_record_at=FIRST_LINE
            ),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "design-approved")

    def test_a_conflicting_verdict_blocks_with_its_escalations(self):
        decision = route(
            a_slice_record("design-block", verdict="conflicting", escalations=["e1"])
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "design-conflict")
        self.assertEqual(decision.context["escalations"], ["e1"])
        self.assertEqual(decision.errors, ())

    def test_a_conflicting_verdict_without_escalations_names_the_gap(self):
        decision = route(a_slice_record("design-block", verdict="conflicting"))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "design-conflict")
        self.assertIn("no escalations", decision.errors[0])

    def test_a_refactor_first_verdict_escalates_to_the_coordinator(self):
        decision = route(a_slice_record("design-block", verdict="refactor-first"))

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "refactor-first")


class BuildPassRow(unittest.TestCase):
    def test_a_build_pass_dispatches_the_full_roster(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
        )

        self.assertEqual(decision.next, FULL_ROSTER)
        self.assertEqual(decision.rule, "reviews-needed")

    def test_a_first_pass_carries_round_one_without_a_bar(self):
        decision = route(a_slice_record("build-pass"))

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.context["round"], FIRST_ROUND)
        self.assertNotIn("finding_bar", decision.context)
        self.assertEqual(decision.context["prompt_note"], "Review round 1.")

    def test_a_planless_build_pass_names_the_fail_closed_gap(self):
        # An absent plan must be distinguishable from a deliberate full
        # battery in the decision the board renders.
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
        )

        self.assertIn("no review-plan on record", decision.reason)

    def test_a_build_pass_after_a_build_failure_gates_reviews(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", retry=FIRST_RETRY),
            a_slice_record("build-pass"),
        )

        self.assertEqual(decision.next, FULL_ROSTER)
        self.assertEqual(decision.rule, "reviews-needed")

    def test_a_layout_extra_reviewer_joins_the_roster(self):
        decision = route(a_slice_record("build-pass"), layout=EXTRA_REVIEWER_LAYOUT)

        self.assertEqual(decision.next, (*FULL_ROSTER, EXTRA_REVIEWER))

    def test_an_invalid_build_pass_bounces_the_implementer(self):
        decision = route(
            a_slice_record("build-pass"), gate=FakeGate(build_pass=SOME_ERRORS)
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "build-record-invalid")
        self.assertEqual(decision.context["errors"], SOME_ERRORS)

    def test_review_activity_without_a_build_pass_escalates(self):
        decision = route(approved(A_REVIEWER))

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "review-without-build-pass")


STANDING_RULES = (
    "abort-prerequisite",
    "abort-repeat",
    "bounce-non-convergence",
    "consultation-non-convergence",
    "design-conflict",
    "dispatch-budget",
    "dispatch-silent",
    "escalate-finding-halt",
    "escalate-on-approved",
    "expert-stalled",
    "grader-stalled",
    "owner-absent-repeat",
    "planner-stalled",
    "retriage-non-convergence",
    "review-non-convergence",
    "reviewer-stalled",
)


class StandingHalt(unittest.TestCase):
    """A recorded halt holds until the human's recorded answer lets the run continue; nothing appended after it lifts it."""

    HALT_LINE = 6

    def halted(self, *later, rule="escalate-finding-halt", req_id=None):
        return route(*an_escalate_round(), a_halt(rule), *later, req_id=req_id)

    def assert_stands(self, decision, rule="escalate-finding-halt", line=HALT_LINE):
        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "halt-standing")
        self.assertEqual(decision.next, ())
        self.assertEqual(decision.context["halt_rule"], rule)
        self.assertEqual(decision.context["halt_line"], line)

    def test_the_standing_rules_are_the_named_set(self):
        self.assertEqual(STANDING_HALTS, frozenset(STANDING_RULES))

    def test_a_recorded_halt_of_each_standing_rule_stands(self):
        for rule in STANDING_RULES:
            with self.subTest(rule=rule):
                decision = route(
                    a_slice_record("prd-entry", author=PRODUCT), a_halt(rule)
                )

                self.assert_stands(decision, rule, line=2)

    def test_a_second_build_does_not_lift_a_recorded_halt(self):
        decision = self.halted(
            implementer_start(),
            a_slice_record("build-pass", author=IMPLEMENTER),
            implementer_start(),
            a_slice_record("build-pass", author=IMPLEMENTER),
        )

        self.assert_stands(decision)

    def test_a_question_for_the_human_does_not_lift_it(self):
        decision = self.halted(a_request(IMPLEMENTER, HUMAN))

        self.assert_stands(decision)

    def test_the_halt_is_named_ahead_of_a_pending_question_for_the_human(self):
        decision = self.halted(a_request(IMPLEMENTER, HUMAN), implementer_start())

        self.assert_stands(decision)

    def test_the_humans_reply_to_a_question_does_not_lift_it(self):
        question_line = self.HALT_LINE + 1

        decision = self.halted(
            a_request(IMPLEMENTER, HUMAN),
            a_response(HUMAN, in_response_to=question_line),
        )

        self.assert_stands(decision)

    def test_a_later_recorded_decision_of_another_rule_does_not_lift_it(self):
        for rule in ("layout-invalid", "human-consultation", "feature-complete"):
            with self.subTest(rule=rule):
                decision = self.halted(a_halt(rule))

                self.assert_stands(decision)

    def test_a_later_recorded_dispatch_does_not_lift_it(self):
        decision = self.halted(a_decision(IMPLEMENTER, rule="process-findings"))

        self.assert_stands(decision)

    def test_an_override_does_not_lift_it(self):
        decision = self.halted(an_override(IMPLEMENTER))

        self.assert_stands(decision)

    def test_an_answer_naming_the_halt_lets_the_run_continue(self):
        decision = self.halted(an_answer(self.HALT_LINE))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "process-findings")

    def test_an_answer_written_before_the_halt_answers_nothing(self):
        halt_line = self.HALT_LINE + 1

        decision = route(
            *an_escalate_round(),
            an_answer(halt_line),
            a_halt("escalate-finding-halt"),
        )

        self.assert_stands(decision, line=halt_line)

    def test_an_answer_naming_another_line_answers_nothing(self):
        decision = self.halted(an_answer(FIRST_LINE))

        self.assert_stands(decision)

    def test_an_answer_that_stops_leaves_the_halt_standing(self):
        decision = self.halted(an_answer(self.HALT_LINE, outcome="stop"))

        self.assert_stands(decision)

    def test_an_answer_without_an_outcome_answers_nothing(self):
        answer = an_answer(self.HALT_LINE)
        del answer["outcome"]

        decision = self.halted(answer)

        self.assert_stands(decision)

    def test_an_answer_under_another_requirement_answers_nothing(self):
        decision = self.halted(
            an_answer(self.HALT_LINE, req_id=OTHER_REQ_ID), req_id=THIS_REQ_ID
        )

        self.assert_stands(decision)

    def test_an_earlier_halt_stands_while_only_a_later_one_is_answered(self):
        later_halt = self.HALT_LINE + 1

        decision = self.halted(a_halt("reviewer-stalled"), an_answer(later_halt))

        self.assert_stands(decision)

    def test_a_later_halt_stands_once_the_earlier_one_is_answered(self):
        later_halt = self.HALT_LINE + 2

        decision = self.halted(an_answer(self.HALT_LINE), a_halt("reviewer-stalled"))

        self.assert_stands(decision, "reviewer-stalled", line=later_halt)

    def test_a_finished_feature_is_no_standing_halt(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(FULL_ROSTER),
            a_halt("feature-complete"),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_ledger_without_a_recorded_halt_routes_on_its_agent_records(self):
        decision = route(
            *an_escalate_round(),
            implementer_start(),
            a_slice_record("build-pass", author=IMPLEMENTER),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)

    def test_a_halt_holds_its_own_requirement_and_lets_another_one_route(self):
        other = self.halted(
            a_slice_record("prd-entry", author=PRODUCT, req_id=OTHER_REQ_ID)
        )
        halted = self.halted(
            a_slice_record("prd-entry", author=PRODUCT, req_id=OTHER_REQ_ID),
            req_id=THIS_REQ_ID,
        )

        self.assertEqual(other.req_id, OTHER_REQ_ID)
        self.assertEqual(other.rule, "prd-approved")
        self.assert_stands(halted)

    def test_an_explicit_req_id_routes_its_slice_past_another_slices_halt(self):
        decision = self.halted(
            a_slice_record("prd-entry", author=PRODUCT, req_id=OTHER_REQ_ID),
            req_id=OTHER_REQ_ID,
        )

        self.assertEqual(decision.req_id, OTHER_REQ_ID)
        self.assertEqual(decision.rule, "prd-approved")

    def test_the_latest_record_names_the_slice_once_the_halt_is_answered(self):
        decision = self.halted(
            an_answer(self.HALT_LINE),
            a_slice_record("prd-entry", author=PRODUCT, req_id=OTHER_REQ_ID),
        )

        self.assertEqual(decision.req_id, OTHER_REQ_ID)
        self.assertEqual(decision.rule, "prd-approved")


class HaltAnswered(unittest.TestCase):
    """A halt the human answered is not asked a second time while no record has changed the state."""

    ANSWER_LINE = 4

    def conflict(self, *later):
        return route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("design-conflict"),
            an_answer(3),
            *later,
        )

    def assert_answered(self, decision):
        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "halt-answered")
        self.assertEqual(decision.context["answer_line"], self.ANSWER_LINE)
        self.assertEqual(decision.context["halt_rule"], "design-conflict")

    def test_the_same_halt_decided_after_its_answer_names_the_answer(self):
        self.assert_answered(self.conflict())

    def test_engine_decisions_recorded_after_the_answer_change_nothing(self):
        decision = self.conflict(
            a_halt("halt-answered"), a_decision(DESIGNER, rule="prd-approved")
        )

        self.assert_answered(decision)

    def test_an_agent_record_after_the_answer_makes_the_halt_fresh(self):
        decision = self.conflict(a_start(DESIGNER), a_conflicting_design())

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "design-conflict")

    def test_an_override_after_the_answer_makes_the_halt_fresh(self):
        decision = self.conflict(an_override(DESIGNER))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "design-conflict")

    def test_an_answer_to_a_halt_of_another_rule_names_nothing(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("reviewer-stalled"),
            an_answer(3),
        )

        self.assertEqual(decision.rule, "design-conflict")

    def test_a_halt_no_answer_names_is_decided_as_itself(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT), a_conflicting_design()
        )

        self.assertEqual(decision.rule, "design-conflict")


class EscalateHalt(unittest.TestCase):
    """An escalate finding halts the round for the human before any owner is dispatched."""

    HALT_LINE = 6
    ANSWER_LINE = 7

    def answered(
        self,
        findings=(ESCALATE,),
        *later,
        verdict="changes_requested",
        rule="escalate-finding-halt",
    ):
        return route(
            *an_escalate_round(findings, verdict),
            a_halt(rule),
            an_answer(self.HALT_LINE),
            *later,
        )

    def test_an_escalate_finding_on_a_dissent_halts_and_names_no_owner(self):
        decision = route(*an_escalate_round())

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")
        self.assertEqual(decision.next, ())
        self.assertEqual(decision.context["escalate_findings"], 1)
        self.assertEqual(decision.context["reviewers"], [A_REVIEWER])

    def test_an_escalate_finding_beside_another_owners_finding_still_halts(self):
        decision = route(*an_escalate_round([ESCALATE, PRD_CLARIFY]))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_an_escalate_finding_on_approved_verdicts_halts(self):
        decision = route(*an_escalate_round(verdict="approved"))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-on-approved")
        self.assertEqual(decision.context["escalate_findings"], 1)

    def test_an_escalate_finding_in_an_approved_record_beside_a_dissent_halts(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(
                r for r in FULL_ROSTER if r not in (A_REVIEWER, ANOTHER_REVIEWER)
            ),
            dissent(ANOTHER_REVIEWER, [ESCALATE], verdict="approved"),
            dissent(findings=[PRD_CLARIFY]),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")
        self.assertEqual(decision.context["reviewers"], [ANOTHER_REVIEWER])

    def test_the_halt_comes_before_the_reviewers_still_owed(self):
        decision = route(a_slice_record("build-pass"), dissent(findings=[ESCALATE]))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")
        self.assertEqual(decision.context["reviewers"], [A_REVIEWER])

    def test_the_halt_comes_before_a_stalled_reviewers_ladder(self):
        decision = route(
            a_slice_record("build-pass"),
            dissent(findings=[ESCALATE]),
            a_start(ANOTHER_REVIEWER),
            a_start(ANOTHER_REVIEWER),
        )

        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_an_escalate_finding_of_a_reviewer_the_plan_dropped_halts(self):
        decision = route(
            a_slice_record("build-pass"),
            a_slice_record(
                "review-plan",
                author="review-plan-engine",
                risk="low",
                roster=[A_REVIEWER],
            ),
            dissent(A_REVIEWER, [], verdict="approved"),
            dissent(ANOTHER_REVIEWER, [ESCALATE], verdict="approved"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-on-approved")
        self.assertEqual(decision.context["reviewers"], [ANOTHER_REVIEWER])

    def test_the_answered_round_proceeds_as_a_findings_round(self):
        decision = self.answered()

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["answer_line"], self.ANSWER_LINE)
        self.assertEqual(decision.context["escalate_findings"], 1)
        self.assertNotIn("then", decision.context)
        self.assertNotIn("halt_after", decision.context)

    def test_the_answered_round_sends_the_most_upstream_owner_first(self):
        decision = self.answered([ESCALATE, PRD_CLARIFY, DESIGN_DOC_CLARIFY])

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["then"], [IMPLEMENTER, DESIGNER])
        self.assertEqual(decision.context["answer_line"], self.ANSWER_LINE)
        self.assertNotIn("halt_after", decision.context)

    def test_the_answered_approved_round_is_graded(self):
        decision = self.answered(verdict="approved", rule="escalate-on-approved")

        self.assertEqual(decision.rule, "grade")
        self.assertEqual(decision.next, (GRADER,))

    def test_an_answered_escalate_in_an_approved_record_joins_the_owner_split(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(
                r for r in FULL_ROSTER if r not in (A_REVIEWER, ANOTHER_REVIEWER)
            ),
            dissent(ANOTHER_REVIEWER, [ESCALATE], verdict="approved"),
            dissent(findings=[PRD_CLARIFY]),
            a_halt("escalate-finding-halt"),
            an_answer(self.HALT_LINE),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["then"], [IMPLEMENTER])
        self.assertEqual(decision.context["escalate_findings"], 1)

    def test_an_answer_to_either_escalate_rule_passes_the_round(self):
        decision = self.answered(rule="escalate-on-approved")

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "process-findings")

    def test_a_later_passes_escalate_finding_halts_again(self):
        decision = self.answered((ESCALATE,), implementer_start(), *an_escalate_round())

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_an_answer_to_a_halt_recorded_before_the_finding_does_not_pass_it(self):
        decision = route(
            *an_escalate_round(),
            a_halt("escalate-finding-halt"),
            implementer_start(),
            *an_escalate_round(),
            an_answer(self.HALT_LINE),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_an_off_roster_escalate_finding_does_not_halt_the_answered_round_again(
        self,
    ):
        decision = self.answered(
            (ESCALATE,), dissent(OFF_ROSTER_REVIEWER, findings=[ESCALATE])
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_an_escalate_finding_is_an_open_finding_for_its_owner(self):
        decision = self.answered(
            [ESCALATE, DESIGN_DOC_CLARIFY],
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])

    def test_a_checkpoint_is_no_open_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[TRUNCATION, DESIGN_DOC_CLARIFY]),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertNotIn("open_findings", decision.context)


class SilentDispatch(unittest.TestCase):
    """A dispatch the engine recorded again and again with no record between halts for the human."""

    def repeated(
        self, times, *later, rule="prd-approved", agents=(DESIGNER,), **fields
    ):
        return route(
            a_slice_record("prd-entry", author=PRODUCT),
            *[a_decision(*agents, rule=rule, **fields) for _ in range(times)],
            *later,
        )

    def test_a_dispatch_recorded_three_times_in_a_row_halts(self):
        decision = self.repeated(SILENT_REPEATS)

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "dispatch-silent")
        self.assertEqual(decision.context["silent"], [DESIGNER])
        self.assertEqual(decision.context["repeated_rule"], "prd-approved")

    def test_a_dispatch_recorded_twice_is_decided_again(self):
        decision = self.repeated(SILENT_REPEATS - 1)

        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_longer_run_halts_too(self):
        decision = self.repeated(SILENT_REPEATS + 2)

        self.assertEqual(decision.rule, "dispatch-silent")

    def test_a_recorded_dispatch_of_another_rule_is_no_repeat(self):
        decision = self.repeated(SILENT_REPEATS, rule="expert-stall-retry")

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_recorded_dispatch_of_another_agent_is_no_repeat(self):
        decision = self.repeated(SILENT_REPEATS, agents=(PRODUCT,))

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_recorded_decision_that_dispatched_nothing_is_no_repeat(self):
        decision = self.repeated(SILENT_REPEATS, decision="escalate")

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_decision_root_recorded_is_no_repeat(self):
        decision = self.repeated(SILENT_REPEATS, author=ROOT)

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_record_that_closes_no_dispatch_between_the_repeats_restarts_no_count(
        self,
    ):
        decision = self.repeated(
            SILENT_REPEATS - 1,
            a_slice_record("prd-autofix", author=ROOT),
            a_decision(DESIGNER),
        )

        self.assertEqual(decision.rule, "dispatch-silent")

    def test_an_agents_start_between_the_repeats_restarts_the_count(self):
        decision = self.repeated(
            SILENT_REPEATS - 1, a_start(DESIGNER), a_decision(DESIGNER)
        )

        self.assertEqual(decision.rule, "expert-stall-retry")

    def test_the_answered_halt_lets_the_dispatch_be_decided_again(self):
        halt_line = SILENT_REPEATS + 2

        decision = self.repeated(
            SILENT_REPEATS, a_halt("dispatch-silent"), an_answer(halt_line)
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_it_halts_again_only_after_three_more_repeats(self):
        halt_line = SILENT_REPEATS + 2
        answered = [a_halt("dispatch-silent"), an_answer(halt_line)]
        again = [a_decision(DESIGNER) for _ in range(SILENT_REPEATS)]

        below = self.repeated(SILENT_REPEATS, *answered, *again[:-1])
        reached = self.repeated(SILENT_REPEATS, *answered, *again)

        self.assertEqual(below.rule, "prd-approved")
        self.assertEqual(reached.rule, "dispatch-silent")


class ExpertStall(unittest.TestCase):
    """A silent product or design expert is sent once more on the dispatch it was given, then the human decides."""

    STALL_NOTE = (
        "Your previous run returned without appending its closing record. "
        "Append it in this dispatch."
    )

    def test_the_retry_names_the_dispatch_it_repeats(self):
        decision = route(a_slice_record("prd-entry", author=PRODUCT), a_start(DESIGNER))

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["retry_of"], "prd-approved")
        self.assertEqual(decision.context["prompt_note"], self.STALL_NOTE)

    def test_a_silent_product_expert_is_retried_on_the_intake(self):
        decision = route(an_intake(), a_start(PRODUCT))

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["retry_of"], "intake-ready")

    def test_a_silent_consultation_target_keeps_its_requester(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            a_request(IMPLEMENTER, DESIGNER),
            a_start(DESIGNER),
        )

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["requester"], IMPLEMENTER)
        self.assertEqual(decision.context["retry_of"], "consultation-dispatch")

    def test_a_silent_designer_keeps_its_open_findings_and_both_notes(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, DESIGN_DOC_CLARIFY]),
            a_slice_record("prd-entry", author=PRODUCT),
            a_start(DESIGNER),
        )

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])
        self.assertEqual(decision.context["retry_of"], "prd-approved")
        note = decision.context["prompt_note"]
        self.assertTrue(note.startswith("Resolve in this same dispatch"), note)
        self.assertTrue(note.endswith(self.STALL_NOTE), note)

    def test_a_silent_product_expert_keeps_the_owners_that_follow_it(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, AUTOFIX]),
            a_start(PRODUCT),
        )

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["then"], [IMPLEMENTER])
        self.assertEqual(decision.context["retry_of"], "process-findings")

    def test_an_expert_the_ledger_sends_nowhere_is_still_retried_once(self):
        decision = route(a_slice_record("build-pass"), a_start(DESIGNER))

        self.assertEqual(decision.rule, "expert-stall-retry")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["prompt_note"], self.STALL_NOTE)
        self.assertNotIn("retry_of", decision.context)

    def test_an_expert_silent_after_its_retry_halts(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_start(DESIGNER),
            a_start(DESIGNER),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "expert-stalled")
        self.assertEqual(decision.context["stalled"], [DESIGNER])

    def test_the_answered_stall_sends_the_expert_again(self):
        stalled = [
            a_slice_record("prd-entry", author=PRODUCT),
            a_start(DESIGNER),
            a_start(DESIGNER),
            a_halt("expert-stalled"),
            an_answer(4),
        ]

        answered = route(*stalled)
        once_silent = route(*stalled, a_start(DESIGNER))
        twice_silent = route(*stalled, a_start(DESIGNER), a_start(DESIGNER))

        self.assertEqual(answered.kind, "dispatch")
        self.assertEqual(answered.next, (DESIGNER,))
        self.assertEqual(answered.context["retry_of"], "prd-approved")
        self.assertEqual(once_silent.rule, "expert-stall-retry")
        self.assertEqual(twice_silent.rule, "expert-stalled")


class RecordedReroute(unittest.TestCase):
    """Recording a decision and routing again yields the same decision."""

    def assert_same_after_recording(self, *ledger, layout=None):
        first = route(*ledger, layout=layout)

        again = route(*ledger, a_recorded(first), layout=layout)

        # Two rows word the same closure differently; the wording is no decision.
        self.assertEqual(
            dataclasses.replace(again, reason=""), dataclasses.replace(first, reason="")
        )
        return first

    def test_a_stall_retry_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("prd-entry", author=PRODUCT), a_start(DESIGNER)
        )

        self.assertEqual(first.rule, "expert-stall-retry")

    def test_a_stall_retry_of_a_consultation_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            a_request(IMPLEMENTER, DESIGNER),
            a_start(DESIGNER),
        )

        self.assertEqual(first.rule, "expert-stall-retry")

    def test_a_truncation_continue_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            implementer_start(),
        )

        self.assertEqual(first.rule, "truncation-continue")

    def test_the_ordinary_dispatches_are_decided_the_same(self):
        ledgers = {
            "intake-ready": [an_intake()],
            "prd-approved": [a_slice_record("prd-entry", author=PRODUCT)],
            "design-approved": [a_slice_record("design-block", verdict="covered")],
            "reviews-needed": [a_slice_record("build-pass")],
            "process-findings": [
                a_slice_record("build-pass"),
                *approvals(OTHER_REVIEWERS),
                dissent(findings=[PRD_CLARIFY, AUTOFIX]),
            ],
            "grade": [a_slice_record("build-pass"), *approvals()],
            "build-retry": [
                a_slice_record("design-block", verdict="covered"),
                a_slice_record("build-failure", retry=FIRST_RETRY),
            ],
            "consultation-dispatch": [a_request(IMPLEMENTER, DESIGNER)],
            "consultation-return": [
                a_request(IMPLEMENTER, DESIGNER),
                a_response(DESIGNER, in_response_to=1),
            ],
        }
        for rule, ledger in ledgers.items():
            with self.subTest(rule=rule):
                first = self.assert_same_after_recording(*ledger)

                self.assertEqual(first.rule, rule)

    def test_a_closed_feature_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(first.rule, "feature-complete")

    def test_a_grader_continuation_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("build-pass"),
            *approvals(),
            a_start(GRADER),
            a_slice_record("grader-features", author=GRADER, features=[]),
        )

        self.assertEqual(first.rule, "grade-continue")

    def test_a_feature_closed_on_an_ordered_grading_is_decided_the_same(self):
        first = self.assert_same_after_recording(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            an_override(GRADER),
            a_start(GRADER),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(first.rule, "feature-complete")


class CurrentInputs(unittest.TestCase):
    """A late review record never revives a build that an upstream record has overtaken."""

    def reviewed(self, *later):
        return route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            *later,
            approved(A_REVIEWER),
        )

    def test_a_late_approval_after_a_failed_build_routes_the_failure(self):
        decision = self.reviewed(
            implementer_start(), a_slice_record("build-failure", retry=FIRST_RETRY)
        )

        self.assertEqual(decision.rule, "build-retry")

    def test_a_late_approval_after_a_rewritten_requirement_routes_the_triage(self):
        decision = self.reviewed(a_slice_record("prd-entry", author=PRODUCT))

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_late_approval_after_a_conflicting_design_halts(self):
        decision = self.reviewed(a_conflicting_design())

        self.assertEqual(decision.rule, "design-conflict")

    def test_a_late_approval_after_an_unbuilt_re_triage_sends_the_implementer(self):
        decision = self.reviewed(
            a_slice_record("design-block", verdict="covered", supersedes_record_at=2)
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_a_late_approval_after_an_unbuilt_design_fix_sends_the_implementer(self):
        decision = self.reviewed(a_slice_record("design-block", verdict="covered"))

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_a_design_older_than_the_build_leaves_the_review_to_decide(self):
        decision = self.reviewed()

        self.assertEqual(decision.rule, "grade")

    def test_a_build_on_a_conflicting_design_earns_no_review(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            implementer_start(),
            a_slice_record("build-pass"),
        )

        self.assertEqual(decision.rule, "design-conflict")

    def later_slice_opened(self, *later):
        return route(
            a_planned_entry(1, 3),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            a_planned_entry(2, 3),
            *later,
        )

    def test_a_late_review_of_the_closed_slice_does_not_skip_the_triaged_one(self):
        decision = self.later_slice_opened(
            a_slice_record("design-block", verdict="covered"), approved(A_REVIEWER)
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_a_late_review_of_the_closed_slice_does_not_skip_the_untriaged_one(self):
        decision = self.later_slice_opened(approved(A_REVIEWER))

        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_late_verdict_on_the_closed_slice_does_not_skip_the_triaged_one(self):
        decision = self.later_slice_opened(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.rule, "design-approved")


class RefactorSibling(unittest.TestCase):
    """A designer-authored sibling entry has no triage to wait for: its build is reviewed, graded, and resumes the original."""

    def sibling(self, *opening):
        original = [
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="refactor-first", author=DESIGNER),
        ]
        return [*original, *(dict(r, req_id=OTHER_REQ_ID) for r in opening)]

    def openings(self):
        entry = a_slice_record("prd-entry", author=DESIGNER)
        design = a_slice_record("design-block", verdict="covered", author=DESIGNER)
        return {
            "entry alone": [entry],
            "design then entry": [design, entry],
            "entry then design": [entry, design],
        }

    def built(self, opening, *later):
        records = [a_slice_record("build-pass", author=IMPLEMENTER), *later]
        return route(*self.sibling(*opening, *records))

    def test_the_siblings_build_is_reviewed(self):
        for name, opening in self.openings().items():
            with self.subTest(opening=name):
                decision = self.built(opening)

                self.assertEqual(decision.req_id, OTHER_REQ_ID)
                self.assertEqual(decision.rule, "reviews-needed")
                self.assertEqual(decision.next, FULL_ROSTER)

    def test_the_siblings_approved_build_is_graded(self):
        for name, opening in self.openings().items():
            with self.subTest(opening=name):
                decision = self.built(opening, *approvals())

                self.assertEqual(decision.rule, "grade")
                self.assertEqual(decision.next, (GRADER,))

    def test_the_graded_sibling_its_entry_opened_resumes_the_original(self):
        verdict = a_slice_record("grader-verdict", author=GRADER, verdict="skim")
        for name in ("entry alone", "entry then design"):
            with self.subTest(opening=name):
                opening = self.openings()[name]

                decision = self.built(opening, *approvals(), verdict)

                self.assertEqual(decision.rule, "refactor-resume")
                self.assertEqual(decision.next, (DESIGNER,))
                self.assertEqual(decision.context["original_req_id"], THIS_REQ_ID)

    def test_a_review_repeated_after_the_verdict_still_resumes_the_original(self):
        verdict = a_slice_record("grader-verdict", author=GRADER, verdict="skim")
        opening = self.openings()["entry alone"]

        decision = self.built(opening, *approvals(), verdict, approvals()[0])

        self.assertEqual(decision.rule, "refactor-resume")
        self.assertEqual(decision.context["original_req_id"], THIS_REQ_ID)

    def test_a_graded_slice_its_design_block_opened_is_no_refactor(self):
        verdict = a_slice_record("grader-verdict", author=GRADER, verdict="skim")
        opening = self.openings()["design then entry"]

        decision = self.built(opening, *approvals(), verdict)

        self.assertEqual(
            (decision.rule, decision.req_id), ("feature-complete", OTHER_REQ_ID)
        )


class Ceilings(unittest.TestCase):
    """What the recovery ladders compose into is bounded, per slice and from the human's latest answer."""

    def starts(self, count):
        return [implementer_start() for _ in range(count)]

    def a_triage(self, **fields):
        return a_slice_record("design-block", verdict="covered", **fields)

    def test_dispatches_past_the_budget_halt(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            *self.starts(DISPATCH_BUDGET + 1),
            self.a_triage(),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "dispatch-budget")
        self.assertEqual(decision.context["dispatches"], DISPATCH_BUDGET + 1)

    def test_dispatches_at_the_budget_do_not_halt(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            *self.starts(DISPATCH_BUDGET),
            self.a_triage(),
        )

        self.assertEqual(decision.rule, "design-approved")

    def test_each_slice_of_a_split_has_its_own_budget(self):
        decision = route(
            a_planned_entry(1, 2),
            *self.starts(DISPATCH_BUDGET),
            a_planned_entry(2, 2),
            *self.starts(DISPATCH_BUDGET),
            self.a_triage(),
        )

        self.assertEqual(decision.rule, "design-approved")

    def test_a_revision_of_the_open_slice_keeps_its_budget_count(self):
        decision = route(
            a_planned_entry(1, 2),
            *self.starts(DISPATCH_BUDGET),
            a_planned_entry(1, 2),
            implementer_start(),
            self.a_triage(),
        )

        self.assertEqual(decision.rule, "dispatch-budget")

    def test_a_later_slice_past_its_own_budget_halts(self):
        decision = route(
            a_planned_entry(1, 2),
            a_planned_entry(2, 2),
            *self.starts(DISPATCH_BUDGET + 1),
            self.a_triage(),
        )

        self.assertEqual(decision.rule, "dispatch-budget")

    def test_the_answered_budget_counts_from_the_answer(self):
        spent = [
            a_slice_record("prd-entry", author=PRODUCT),
            *self.starts(DISPATCH_BUDGET + 1),
            a_halt("dispatch-budget"),
        ]
        spent.append(an_answer(len(spent)))

        answered = route(*spent, self.a_triage())
        at_the_budget = route(*spent, *self.starts(DISPATCH_BUDGET), self.a_triage())
        past_it = route(*spent, *self.starts(DISPATCH_BUDGET + 1), self.a_triage())

        self.assertEqual(answered.rule, "design-approved")
        self.assertEqual(at_the_budget.rule, "design-approved")
        self.assertEqual(past_it.rule, "dispatch-budget")

    def an_abort(self, reason="design-mismatch"):
        return a_slice_record(
            "build-failure", retry=1, abort_reason=reason, author=IMPLEMENTER
        )

    def aborted_twice(self, *later):
        records = [
            a_slice_record("prd-entry", author=PRODUCT),
            self.a_triage(),
            self.an_abort(),
            self.a_triage(supersedes_record_at=2),
            self.an_abort(),
        ]
        return [*records, *later]

    def test_the_same_abort_twice_halts(self):
        once = route(*self.aborted_twice()[:3])
        twice = route(*self.aborted_twice())

        self.assertEqual(once.rule, "abort-design-mismatch")
        self.assertEqual(twice.kind, "blocked")
        self.assertEqual(twice.rule, "abort-repeat")
        self.assertEqual(twice.context["abort_reason"], "design-mismatch")

    def test_a_second_abort_with_another_reason_is_routed_to_its_owner(self):
        decision = route(*self.aborted_twice()[:4], self.an_abort("wrong-shape-slice"))

        self.assertEqual(decision.rule, "abort-wrong-shape")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_a_missing_prerequisite_twice_is_the_prerequisite_halt(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            self.a_triage(),
            self.an_abort("prerequisite-missing"),
            self.an_abort("prerequisite-missing"),
        )

        self.assertEqual(decision.rule, "abort-prerequisite")

    def test_the_same_abort_in_a_later_slice_is_that_slices_first(self):
        decision = route(
            a_planned_entry(1, 2),
            self.a_triage(),
            self.an_abort(),
            a_planned_entry(2, 2),
            self.a_triage(),
            self.an_abort(),
        )

        self.assertEqual(decision.rule, "abort-design-mismatch")

    def test_the_answered_abort_repeat_counts_from_the_answer(self):
        halted = self.aborted_twice(a_halt("abort-repeat"))
        halted.append(an_answer(len(halted)))
        retriage = self.a_triage(supersedes_record_at=4)

        answered = route(*halted)
        first_since = route(*halted, retriage, self.an_abort())
        second_since = route(*halted, retriage, self.an_abort(), self.an_abort())

        self.assertEqual(answered.rule, "abort-design-mismatch")
        self.assertEqual(answered.next, (DESIGNER,))
        self.assertEqual(first_since.rule, "abort-design-mismatch")
        self.assertEqual(second_since.rule, "abort-repeat")

    def retriaged(self, times, earlier=()):
        """An entry, its triage, and that many re-triages superseding it."""
        records = [
            *earlier,
            a_slice_record("prd-entry", author=PRODUCT),
            self.a_triage(),
        ]
        triage_line = len(records)
        return [
            *records,
            *[self.a_triage(supersedes_record_at=triage_line)] * times,
        ]

    def test_a_fourth_re_triage_of_one_entry_halts(self):
        third = route(*self.retriaged(RETRIAGE_CAP))
        fourth = route(*self.retriaged(RETRIAGE_CAP + 1))

        self.assertEqual(third.rule, "design-approved")
        self.assertEqual(fourth.kind, "blocked")
        self.assertEqual(fourth.rule, "retriage-non-convergence")

    def test_a_new_entry_restarts_the_re_triage_count(self):
        earlier = self.retriaged(RETRIAGE_CAP)

        decision = route(*self.retriaged(RETRIAGE_CAP, earlier))

        self.assertEqual(decision.rule, "design-approved")

    def test_design_blocks_that_supersede_nothing_are_no_re_triage(self):
        records = [a_slice_record("prd-entry", author=PRODUCT)]
        records += [self.a_triage() for _ in range(RETRIAGE_CAP + 2)]

        decision = route(*records)

        self.assertEqual(decision.rule, "design-approved")

    def test_a_block_that_supersedes_nothing_is_not_held_to_the_re_triage_cap(self):
        decision = route(*self.retriaged(RETRIAGE_CAP + 1), self.a_triage())

        self.assertEqual(decision.rule, "design-approved")

    def test_the_answered_re_triage_halt_counts_from_the_answer(self):
        halted = [*self.retriaged(RETRIAGE_CAP + 1), a_halt("retriage-non-convergence")]
        halted.append(an_answer(len(halted)))
        again = self.a_triage(supersedes_record_at=2)

        answered = route(*halted)
        within = route(*halted, *[again] * RETRIAGE_CAP)
        past = route(*halted, *[again] * (RETRIAGE_CAP + 1))

        self.assertEqual(answered.rule, "design-approved")
        self.assertEqual(within.rule, "design-approved")
        self.assertEqual(past.rule, "retriage-non-convergence")

    def asked(self, times, author=IMPLEMENTER):
        """A triaged slice and one author's answered questions on its design."""
        records = [
            a_slice_record("prd-entry", author=PRODUCT),
            self.a_triage(author=DESIGNER),
        ]
        for _ in range(times):
            records.append(a_request(author, DESIGNER))
            records.append(a_response(DESIGNER, len(records)))
        return records

    def test_a_sixth_question_on_one_design_halts(self):
        fifth = route(*self.asked(CONSULTATION_CAP - 1), a_request())
        sixth = route(*self.asked(CONSULTATION_CAP), a_request())

        self.assertEqual(fifth.rule, "consultation-dispatch")
        self.assertEqual(sixth.kind, "blocked")
        self.assertEqual(sixth.rule, "consultation-non-convergence")
        self.assertEqual(sixth.context["requester"], IMPLEMENTER)

    def test_another_authors_questions_do_not_count(self):
        decision = route(*self.asked(CONSULTATION_CAP, author=PRODUCT), a_request())

        self.assertEqual(decision.rule, "consultation-dispatch")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_new_design_block_restarts_the_question_count(self):
        decision = route(
            *self.asked(CONSULTATION_CAP),
            self.a_triage(author=DESIGNER, supersedes_record_at=2),
            a_request(),
        )

        self.assertEqual(decision.rule, "consultation-dispatch")

    def test_the_answered_question_halt_counts_from_the_answer(self):
        halted = [
            *self.asked(CONSULTATION_CAP),
            a_request(),
            a_halt("consultation-non-convergence"),
        ]
        halted.append(an_answer(len(halted)))
        more = []
        for _ in range(CONSULTATION_CAP):
            more.append(a_request())
            more.append(a_response(DESIGNER, len(halted) + len(more)))

        answered = route(*halted)
        within = route(*halted, *more[:-1])
        past = route(*halted, *more, a_request())

        self.assertEqual(answered.rule, "consultation-dispatch")
        self.assertEqual(answered.next, (DESIGNER,))
        self.assertEqual(within.rule, "consultation-dispatch")
        self.assertEqual(past.rule, "consultation-non-convergence")


# Each gated record type with its author and the rule its bounce carries.
BOUNCE_GATES = (
    ("prd-entry", PRODUCT, "prd-gate-failed"),
    ("design-block", DESIGNER, "design-gate-failed"),
    ("build-pass", IMPLEMENTER, "build-record-invalid"),
    ("build-failure", IMPLEMENTER, "build-record-invalid"),
)
GATED_AUTHOR = {record_type: author for record_type, author, _ in BOUNCE_GATES}


class BounceCeiling(unittest.TestCase):
    """More than three records of one type in a row at a failing gate, each a fresh attempt, halt for the human."""

    def a_record_of(self, record_type):
        fields = {"verdict": "covered"} if record_type == "design-block" else {}
        return a_slice_record(record_type, author=GATED_AUTHOR[record_type], **fields)

    def attempts(self, record_type, count):
        attempt = [a_start(GATED_AUTHOR[record_type]), self.a_record_of(record_type)]
        return attempt * count

    def failing(self, record_type, *records):
        gate = FakeGate(**{record_type.replace("-", "_"): SOME_ERRORS})
        return route(*records, gate=gate)

    def test_a_fourth_fresh_attempt_at_each_gate_halts(self):
        for record_type, author, rule in BOUNCE_GATES:
            with self.subTest(record_type=record_type):
                third = self.failing(record_type, *self.attempts(record_type, 3))
                fourth = self.failing(record_type, *self.attempts(record_type, 4))

                self.assertEqual(third.rule, rule)
                self.assertEqual(third.next, (author,))
                self.assertEqual(fourth.kind, "blocked")
                self.assertEqual(fourth.rule, "bounce-non-convergence")
                self.assertEqual(fourth.errors, tuple(SOME_ERRORS))

    def test_a_recorded_dispatch_naming_the_author_separates_two_attempts(self):
        for record_type, author, rule in BOUNCE_GATES:
            with self.subTest(record_type=record_type):
                attempt = [a_decision(author, rule=rule), self.a_record_of(record_type)]

                decision = self.failing(record_type, *attempt * 4)

                self.assertEqual(decision.rule, "bounce-non-convergence")

    def test_a_recorded_dispatch_of_the_routine_variant_names_the_implementer(self):
        attempt = [
            a_decision(ROUTINE_IMPLEMENTER, rule="build-record-invalid"),
            self.a_record_of("build-pass"),
        ]

        decision = self.failing("build-pass", *attempt * 4)

        self.assertEqual(decision.rule, "bounce-non-convergence")

    def test_a_record_the_engine_did_not_bounce_ends_the_run(self):
        # The first entry passed its gate and the designer was dispatched; a
        # later order brought the product expert back. It counted as a bounce.
        passed = [
            a_start(PRODUCT),
            self.a_record_of("prd-entry"),
            a_decision(DESIGNER, rule="prd-approved"),
            an_override(PRODUCT),
        ]
        bounced = [
            self.a_record_of("prd-entry"),
            a_decision(PRODUCT, rule="prd-gate-failed"),
        ]

        third = self.failing(
            "prd-entry", *passed, *bounced * 2, self.a_record_of("prd-entry")
        )
        fourth = self.failing(
            "prd-entry", *passed, *bounced * 3, self.a_record_of("prd-entry")
        )

        self.assertEqual(third.rule, "prd-gate-failed")
        self.assertEqual(fourth.rule, "bounce-non-convergence")

    def test_a_bounce_decided_after_another_decision_still_counts(self):
        attempt = [
            self.a_record_of("prd-entry"),
            a_decision(DESIGNER, rule="consultation-dispatch"),
            a_decision(PRODUCT, rule="prd-gate-failed"),
        ]

        decision = self.failing(
            "prd-entry", *attempt * 3, self.a_record_of("prd-entry")
        )

        self.assertEqual(decision.rule, "bounce-non-convergence")

    def test_a_recorded_dispatch_of_another_agent_separates_nothing(self):
        attempt = [a_decision(DESIGNER), self.a_record_of("prd-entry")]

        decision = self.failing("prd-entry", *attempt * 4)

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_recorded_halt_naming_the_author_separates_nothing(self):
        attempt = [
            a_decision(PRODUCT, decision="escalate"),
            self.a_record_of("prd-entry"),
        ]

        decision = self.failing("prd-entry", *attempt * 4)

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_another_agents_start_separates_nothing(self):
        attempt = [a_start(DESIGNER), self.a_record_of("prd-entry")]

        decision = self.failing("prd-entry", *attempt * 4)

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_entries_appended_in_one_dispatch_are_one_attempt(self):
        for record_type, author, rule in BOUNCE_GATES:
            with self.subTest(record_type=record_type):
                records = [a_start(author), *[self.a_record_of(record_type)] * 5]

                decision = self.failing(record_type, *records)

                self.assertEqual(decision.rule, rule)

    def test_an_engine_review_plan_between_build_passes_keeps_the_run(self):
        attempt = [*self.attempts("build-pass", 1), a_plan()]

        decision = self.failing("build-pass", *attempt * 4)

        self.assertEqual(decision.rule, "bounce-non-convergence")

    def test_another_substantive_record_breaks_the_run(self):
        decision = self.failing(
            "build-pass",
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            *self.attempts("build-pass", 2),
            *self.attempts("build-failure", 1),
            *self.attempts("build-pass", 2),
        )

        self.assertEqual(decision.rule, "build-record-invalid")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_the_answered_bounce_halt_counts_from_the_answer(self):
        halted = [*self.attempts("prd-entry", 4), a_halt("bounce-non-convergence")]
        halted.append(an_answer(len(halted)))

        answered = self.failing("prd-entry", *halted)
        within = self.failing("prd-entry", *halted, *self.attempts("prd-entry", 3))
        past = self.failing("prd-entry", *halted, *self.attempts("prd-entry", 4))

        self.assertEqual(answered.rule, "prd-gate-failed")
        self.assertEqual(answered.next, (PRODUCT,))
        self.assertEqual(within.rule, "prd-gate-failed")
        self.assertEqual(past.rule, "bounce-non-convergence")

    def test_a_late_review_record_does_not_end_a_run_of_bounced_design_blocks(self):
        decision = self.failing(
            "design-block",
            a_slice_record("prd-entry", author=PRODUCT),
            self.a_record_of("design-block"),
            a_slice_record("build-pass", author=IMPLEMENTER),
            *approvals(OTHER_REVIEWERS),
            *self.attempts("design-block", 4),
            approved(A_REVIEWER),
        )

        self.assertEqual(decision.rule, "bounce-non-convergence")


class GraderStall(unittest.TestCase):
    """A grader that keeps recording features and never its verdict halts for the human."""

    def attempts(self, times):
        attempt = [
            a_start(GRADER),
            a_slice_record("grader-features", author=GRADER, features=[]),
        ]
        return attempt * times

    def partial(self, times, *later):
        return [
            a_slice_record("build-pass"),
            *approvals(),
            *self.attempts(times),
            *later,
        ]

    def test_a_fourth_features_record_with_no_verdict_halts(self):
        third = route(*self.partial(3))
        fourth = route(*self.partial(4))

        self.assertEqual(third.rule, "grade-continue")
        self.assertEqual(third.next, (GRADER,))
        self.assertEqual(fourth.kind, "blocked")
        self.assertEqual(fourth.rule, "grader-stalled")
        self.assertEqual(fourth.context["stalled"], [GRADER])

    def test_a_new_build_pass_restarts_the_count(self):
        decision = route(*self.partial(3), *self.partial(1))

        self.assertEqual(decision.rule, "grade-continue")

    def test_the_answered_stall_counts_from_the_answer(self):
        halted = self.partial(4, a_halt("grader-stalled"))
        halted.append(an_answer(len(halted)))

        answered = route(*halted)
        within = route(*halted, *self.attempts(3))
        past = route(*halted, *self.attempts(4))

        self.assertEqual(answered.rule, "grade-continue")
        self.assertEqual(answered.next, (GRADER,))
        self.assertEqual(within.rule, "grade-continue")
        self.assertEqual(past.rule, "grader-stalled")


class OrderedGrading(unittest.TestCase):
    """A recorded override that names the grader after the latest build-pass is the human overruling the reviews."""

    def overruled(self, *later):
        return route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            *later,
        )

    def a_verdict(self):
        return a_slice_record("grader-verdict", author=GRADER, verdict="skim")

    def test_a_verdict_after_the_override_closes_the_slice(self):
        decision = self.overruled(
            an_override(GRADER), a_start(GRADER), self.a_verdict()
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context["verdict"], "skim")

    def test_features_after_the_override_continue_the_grader(self):
        decision = self.overruled(
            an_override(GRADER),
            a_start(GRADER),
            a_slice_record("grader-features", author=GRADER, features=[]),
        )

        self.assertEqual(decision.rule, "grade-continue")
        self.assertEqual(decision.next, (GRADER,))

    def test_an_override_naming_another_agent_orders_no_grading(self):
        decision = self.overruled(an_override(IMPLEMENTER), self.a_verdict())

        self.assertEqual(decision.rule, "process-findings")

    def test_an_engine_dispatch_naming_the_grader_orders_no_grading(self):
        decision = self.overruled(a_decision(GRADER, rule="grade"), self.a_verdict())

        self.assertEqual(decision.rule, "process-findings")

    def test_an_override_with_no_build_pass_behind_it_orders_nothing(self):
        decision = route(
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            an_override(GRADER),
            self.a_verdict(),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_an_ordered_grading_does_not_close_over_a_newer_build_failure(self):
        decision = route(
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            a_slice_record("build-pass"),
            an_override(GRADER),
            implementer_start(),
            a_slice_record("build-failure", retry=FIRST_RETRY),
            self.a_verdict(),
        )

        self.assertEqual(decision.rule, "build-retry")

    def test_an_override_older_than_the_latest_build_pass_orders_nothing(self):
        decision = self.overruled(
            an_override(GRADER),
            implementer_start(),
            a_slice_record("build-pass"),
            self.a_verdict(),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)


class UnearnedGrading(unittest.TestCase):
    """A grader record decides only a slice whose review reached grading."""

    def test_a_verdict_before_any_review_leaves_the_reviews_owed(self):
        decision = route(
            a_slice_record("build-pass"),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.rule, "reviews-needed")

    def test_a_verdict_over_an_open_dissent_leaves_the_findings_owed(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.rule, "process-findings")

    def test_features_before_any_review_leave_the_reviews_owed(self):
        decision = route(
            a_slice_record("build-pass"),
            a_slice_record("grader-features", author=GRADER, features=[]),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)

    def test_features_over_an_open_dissent_leave_the_findings_owed(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            a_slice_record("grader-features", author=GRADER, features=[]),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_hand_run_features_continue_the_grader_when_the_review_closed_the_slice(
        self,
    ):
        # With grading off the approved roster closes the slice, the next
        # slice, or the refactor; a grader run by hand is still continued.
        features = a_slice_record("grader-features", author=GRADER, features=[])
        approved_build = [a_slice_record("build-pass"), *approvals()]
        original = [
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID),
            a_slice_record(
                "design-block", verdict="refactor-first", req_id=OTHER_REQ_ID
            ),
        ]
        closures = {
            "feature-complete": approved_build,
            "next-slice": [
                a_planned_entry(1, 2),
                a_slice_record("design-block", verdict="covered"),
                *approved_build,
            ],
            "refactor-resume": [
                *original,
                a_slice_record("prd-entry", author=DESIGNER),
                *approved_build,
            ],
        }
        for rule, ledger in closures.items():
            with self.subTest(closed_as=rule):
                closed = route(*ledger, layout=GRADING_OFF)
                continued = route(*ledger, features, layout=GRADING_OFF)

                self.assertEqual(closed.rule, rule)
                self.assertEqual(continued.rule, "grade-continue")
                self.assertEqual(continued.next, (GRADER,))


class MalformedRecords(unittest.TestCase):
    """A record that passed the strict parse and names a list where a string belongs."""

    def test_a_finding_whose_tag_is_a_list_routes_to_the_owner_of_its_location(self):
        finding = {"tag": ["blocked"], "location": "src/widget:1", "description": "d"}

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[finding]),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["escalate_findings"], 0)

    def test_a_recorded_decision_with_lists_for_its_strings_is_no_halt_and_no_repeat(
        self,
    ):
        shapes = (
            {"rule": ["design-conflict"], "decision": "blocked"},
            {"rule": "design-conflict", "decision": 7},
            {"rule": "prd-approved", "decision": "dispatch", "next": [[DESIGNER]]},
            {"rule": "prd-approved", "decision": "dispatch", "next": DESIGNER},
        )
        for shape in shapes:
            with self.subTest(shape=shape):
                recorded = a_slice_record(
                    "route-decision", author=ROUTE_ENGINE, **shape
                )

                decision = route(
                    a_slice_record("prd-entry", author=PRODUCT),
                    *[recorded] * SILENT_REPEATS,
                )

                self.assertEqual(decision.rule, "prd-approved")
                self.assertEqual(decision.next, (DESIGNER,))

    def test_a_feedback_whose_author_is_a_list_yields_a_decision(self):
        decision = route(
            a_slice_record("build-pass"),
            a_slice_record(
                "review-feedback",
                author=[A_REVIEWER],
                verdict="changes_requested",
                findings=[DESIGN_DOC_CLARIFY],
            ),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-approved")
        self.assertNotIn("open_findings", decision.context)


class OpenFindingsScope(unittest.TestCase):
    def test_a_dissent_from_outside_the_roster_is_no_open_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            dissent("polish-reviewer", findings=[DESIGN_DOC_CLARIFY]),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertNotIn("open_findings", decision.context)

    def test_a_later_slice_does_not_inherit_the_earlier_slices_dissent(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[DESIGN_DOC_CLARIFY]),
            a_planned_entry(2, 2),
        )

        self.assertEqual(decision.rule, "prd-approved")
        self.assertNotIn("open_findings", decision.context)

    def test_a_finding_the_designer_already_closed_on_is_not_issued_again(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, DESIGN_DOC_CLARIFY]),
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-approved")
        self.assertNotIn("open_findings", decision.context)

    def test_a_build_retry_inside_a_fix_chain_keeps_the_open_findings(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, AUTOFIX]),
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            implementer_start(),
            a_slice_record("build-failure", retry=FIRST_RETRY),
        )

        self.assertEqual(decision.rule, "build-retry")
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])


class PendingConsultation(unittest.TestCase):
    """A question stays open until its answer, whatever another agent appends after it."""

    def test_a_request_overtaken_by_another_agents_record_is_still_dispatched(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_request(IMPLEMENTER, PRODUCT),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
        )

        self.assertEqual(decision.rule, "consultation-dispatch")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_a_request_its_author_moved_past_leaves_the_authors_record_to_decide(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_request(IMPLEMENTER, DESIGNER),
            a_slice_record("build-pass", author=IMPLEMENTER),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)

    def test_an_answered_request_leaves_a_later_record_to_decide(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_request(IMPLEMENTER, PRODUCT),
            a_response(PRODUCT, in_response_to=3),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_a_request_under_a_later_response_to_another_line_is_closed(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
            a_request(IMPLEMENTER, PRODUCT),
            a_response(PRODUCT, in_response_to=2),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_an_earlier_request_of_another_author_is_dispatched_after_the_later_one(
        self,
    ):
        decision = route(
            a_slice_record("build-pass", author=IMPLEMENTER),
            a_request(A_REVIEWER, DESIGNER),
            a_request(ANOTHER_REVIEWER, PRODUCT),
            a_response(PRODUCT, in_response_to=3),
            approved(ANOTHER_REVIEWER),
        )

        self.assertEqual(decision.rule, "consultation-dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["requester"], A_REVIEWER)

    def test_a_response_returns_to_its_requester_before_an_earlier_request_is_dispatched(
        self,
    ):
        decision = route(
            a_slice_record("build-pass", author=IMPLEMENTER),
            a_request(A_REVIEWER, DESIGNER),
            a_request(ANOTHER_REVIEWER, PRODUCT),
            a_response(PRODUCT, in_response_to=3),
        )

        self.assertEqual(decision.rule, "consultation-return")
        self.assertEqual(decision.next, (ANOTHER_REVIEWER,))

    def test_a_human_reply_to_a_variant_spelled_target_resumes_the_requester(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_request(DESIGNER, VARIANT_HUMAN),
            a_response(HUMAN, in_response_to=2),
        )

        self.assertEqual(decision.rule, "consultation-return")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_bad_answer_to_a_variant_spelled_human_target_names_no_agent(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_request(DESIGNER, VARIANT_HUMAN),
            a_response(DESIGNER, in_response_to=2),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertEqual(decision.next, ())

    def test_a_bad_answer_for_the_human_halts_and_names_no_agent(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_request(DESIGNER, HUMAN),
            a_response(DESIGNER, in_response_to=2),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertEqual(decision.next, ())


class FindingsDispatch(unittest.TestCase):
    def test_changes_requested_routes_to_the_implementer(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[CLARIFY]),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["reviewers"], [A_REVIEWER])

    def test_a_blocked_verdict_routes_like_changes_requested(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[CRITICAL_BLOCKED], verdict="blocked"),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "process-findings")

    def test_findings_split_by_artifact_owner(self):
        findings = [
            {
                "tag": "clarify",
                "location": "src/widget:1",
                "description": "code",
                "clarify_target": DESIGNER,
            },
            {
                "tag": "blocked",
                "location": "docs/prd.md:9",
                "description": "prd",
                "severity": "critical",
            },
            {
                "tag": "clarify",
                "location": "docs/adr/x.md:3",
                "description": "adr",
                "clarify_target": DESIGNER,
            },
            autofix(location="docs/system-design.md:7"),
        ]

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=findings),
        )

        # The requirement fix closes in a prd-entry that Gate 1 sends to
        # triage, so its owner goes first and the others follow that chain.
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.context["then"], [IMPLEMENTER, DESIGNER])
        self.assertEqual(decision.context["root_autofix"], 1)

    def test_a_design_finding_beside_a_code_finding_sends_the_designer_first(self):
        # The implementer's gate audits the design docs, so it follows them.
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX, DESIGN_DOC_CLARIFY]),
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["then"], [IMPLEMENTER])

    def test_the_design_fix_sends_the_implementer_its_open_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX, DESIGN_DOC_CLARIFY]),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])

    def test_a_requirement_finding_alone_names_no_owner_to_follow(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY]),
        )

        self.assertEqual(decision.next, (PRODUCT,))
        self.assertNotIn("then", decision.context)

    def test_the_rewritten_requirement_sends_the_designer_its_open_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, DESIGN_DOC_CLARIFY]),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])
        self.assertIn(A_REVIEWER, decision.context["prompt_note"])

    def test_the_rewritten_requirement_alone_sends_the_designer_no_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, AUTOFIX]),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertNotIn("open_findings", decision.context)

    def test_the_triage_after_a_fix_sends_the_implementer_its_open_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[PRD_CLARIFY, AUTOFIX]),
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertEqual(decision.rule, "design-approved")
        self.assertEqual(decision.context["open_findings"], [A_REVIEWER])

    def test_a_first_triage_carries_no_open_finding(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertNotIn("open_findings", decision.context)
        self.assertNotIn("prompt_note", decision.context)

    def test_a_finding_the_next_build_answered_is_not_open(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            a_slice_record("build-pass"),
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered"),
        )

        self.assertNotIn("open_findings", decision.context)

    def test_an_autofix_only_round_escalates(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[autofix(location="docs/system-design.md:7")]),
        )

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "autofix-only-round")

    def test_a_prd_autofix_finding_is_root_applied(self):
        # An autofix-tagged PRD finding must not dispatch the product expert,
        # whose prd-entry would re-flow the slice from design triage.
        findings = [
            {
                "tag": "blocked",
                "location": "src/widget:1",
                "description": "code",
                "severity": "critical",
            },
            autofix(location="docs/prd.md:12"),
        ]

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=findings),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["root_autofix"], 1)

    def test_an_all_autofix_round_on_a_rated_slice_dispatches_the_routine_fix(self):
        decision = route(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="involved"
            ),
            implementer_start(),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.next, (ROUTINE_IMPLEMENTER,))
        self.assertEqual(decision.context["tier_reason"], "fix-round:all-autofix")

    def test_a_new_build_pass_starts_the_next_round(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[CLARIFY]),
            a_slice_record("build-pass"),
        )

        self.assertEqual(decision.next, FULL_ROSTER)
        self.assertEqual(decision.rule, "reviews-needed")


class FeedbackGate(unittest.TestCase):
    def test_a_schema_gate_failure_bounces_the_reviewer_with_the_errors(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="low", roster=[A_REVIEWER]),
            approved(A_REVIEWER),
            gate=FakeGate(review_feedback=SOME_ERRORS),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertEqual(decision.context["errors"], SOME_ERRORS)
        self.assertEqual(decision.context["round"], FIRST_ROUND)

    def test_a_clarify_finding_without_a_target_bounces_the_reviewer(self):
        finding = {"tag": "clarify", "location": "src/widget:1", "description": "d"}

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[finding]),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertIn("clarify_target", decision.context["errors"][0])

    def test_a_routable_finding_without_a_severity_bounces_the_reviewer(self):
        finding = {"tag": "blocked", "location": "src/widget:1", "description": "d"}

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[finding], verdict="blocked"),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertIn("no severity", decision.context["errors"][0])

    def test_an_autofix_finding_on_an_approved_verdict_bounces(self):
        # Routing only processes findings from non-approved verdicts, so the
        # fix would be dropped silently and re-raised a round later.
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX], verdict="approved"),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertIn("approved verdict", decision.context["errors"][0])

    def test_an_escalate_finding_on_an_approved_verdict_stays_valid(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[ESCALATE], verdict="approved"),
        )

        self.assertEqual(decision.rule, "escalate-on-approved")


class ReviewerLadder(unittest.TestCase):
    def test_a_silent_start_after_feedback_retries_the_reviewer_once(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("dispatch-start", author=A_REVIEWER),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "reviewer-stall-retry")
        self.assertEqual(decision.context["prompt_note"], "Review round 1.")

    def test_two_silent_starts_block_as_stalled(self):
        decision = route(
            a_slice_record("build-pass"),
            *[a_slice_record("dispatch-start", author=r) for r in FULL_ROSTER],
            *approvals(OTHER_REVIEWERS),
            a_slice_record("dispatch-start", author=A_REVIEWER),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "reviewer-stalled")
        self.assertEqual(decision.context["stalled"], [A_REVIEWER])

    def test_a_silent_reviewer_a_recorded_decision_named_is_retried_once(self):
        decision = route(
            a_slice_record("build-pass", author=IMPLEMENTER),
            a_decision(*FULL_ROSTER, rule="reviews-needed"),
            a_start(A_REVIEWER),
            *approvals(OTHER_REVIEWERS),
        )

        self.assertEqual(decision.rule, "reviewer-stall-retry")
        self.assertEqual(decision.next, (A_REVIEWER,))

    def test_a_dissent_without_findings_re_dispatches_the_reviewer(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[]),
        )

        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertEqual(decision.rule, "reviewer-empty-findings")


class ReviewRoundConvergence(unittest.TestCase):
    """The review ladder: the round counter, the critical-only gate from round
    REVIEW_ROUND_CAP, and the blocked stop past REVIEW_ROUND_CAP fix rounds."""

    def test_a_non_critical_dissent_below_the_cap_still_processes(self):
        decision = route(*review_passes(BELOW_THE_CAP))

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], BELOW_THE_CAP)

    def test_a_non_critical_dissent_on_the_capped_round_bounces_the_reviewer(self):
        decision = route(*review_passes(CAPPED_ROUND))

        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertIn(
            f"critical-only round (round {CAPPED_ROUND})", decision.context["errors"][0]
        )

    def test_a_critical_dissent_on_the_capped_round_processes_findings(self):
        decision = route(
            *review_passes(BELOW_THE_CAP), *review_pass(severity="critical")
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], CAPPED_ROUND)

    def test_a_dissent_past_the_cap_blocks_as_non_convergence(self):
        decision = route(
            *review_passes(BELOW_THE_CAP),
            *review_pass(severity="critical"),
            *review_pass(severity="critical"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "review-non-convergence")
        self.assertEqual(decision.context["cause"], "round-cap")
        self.assertEqual(decision.context["round"], PAST_THE_CAP)
        self.assertEqual(decision.context["dissenters"], [A_REVIEWER])

    def test_a_superseding_design_block_resets_the_round(self):
        design = a_slice_record("design-block", verdict="new", author=DESIGNER)
        superseding = a_slice_record(
            "design-block",
            verdict="new",
            author=DESIGNER,
            supersedes_record_at=FIRST_LINE,
        )

        decision = route(
            design,
            *review_passes(BELOW_THE_CAP),
            *review_pass(severity="critical"),
            superseding,
            *review_pass(),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], FIRST_ROUND)

    def test_reviews_needed_names_the_round_and_the_critical_only_bar(self):
        decision = route(*review_passes(BELOW_THE_CAP), a_slice_record("build-pass"))

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.context["round"], CAPPED_ROUND)
        self.assertEqual(decision.context["finding_bar"], "critical-only")
        self.assertTrue(
            decision.context["prompt_note"].startswith(
                f"Review round {CAPPED_ROUND}: critical-only."
            )
        )

    def test_clarify_only_dissent_stays_legal_on_capped_rounds(self):
        decision = route(
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[CLARIFY]),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], CAPPED_ROUND)

    def test_escalate_only_dissent_on_a_capped_round_halts_for_the_human(self):
        # The escalate tag is legal below the critical-only bar: the reviewer
        # is not bounced, and the round halts as any escalate round does.
        decision = route(
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[ESCALATE]),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_a_second_below_bar_record_blocks_as_bounce_repeat(self):
        decision = route(
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(),
            dissent(),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "review-non-convergence")
        self.assertEqual(decision.context["cause"], "bounce-repeat")

    def test_dissents_to_the_churn_count_in_one_pass_block_as_pass_churn(self):
        critical = (autofix("critical"),)

        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            *[dissent(findings=critical) for _ in range(DISSENTS_TO_CHURN)],
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "review-non-convergence")
        self.assertEqual(decision.context["cause"], "pass-churn")
        self.assertEqual(decision.context["dissenters"], [A_REVIEWER])

    def test_a_run_of_truncation_only_passes_blocks_as_a_truncation_run(self):
        decision = route(
            *[record for _ in range(TRUNCATION_RUN) for record in truncation_pass()]
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "review-non-convergence")
        self.assertEqual(decision.context["cause"], "truncation-run")

    def test_off_roster_records_never_tick_the_counter(self):
        forged = [a_slice_record("build-pass"), dissent(OFF_ROSTER_REVIEWER)]

        decision = route(*forged, *forged, *review_pass())

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], FIRST_ROUND)

    def test_empty_findings_dissent_keeps_its_own_diagnosis_on_capped_rounds(self):
        decision = route(
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[]),
        )

        self.assertEqual(decision.rule, "reviewer-empty-findings")
        self.assertEqual(decision.context["round"], CAPPED_ROUND)

    def extra_passes(self, count, severity="fixable"):
        return [
            record
            for _ in range(count)
            for record in (
                a_slice_record("build-pass"),
                *approvals(),
                dissent(EXTRA_REVIEWER, (autofix(severity),)),
            )
        ]

    def test_an_extra_reviewer_rides_the_same_ladder(self):
        decision = route(*self.extra_passes(CAPPED_ROUND), layout=EXTRA_REVIEWER_LAYOUT)

        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertEqual(decision.next, (EXTRA_REVIEWER,))
        self.assertIn(
            f"critical-only round (round {CAPPED_ROUND})", decision.context["errors"][0]
        )

    def test_an_extra_reviewer_dissent_trips_the_cap(self):
        decision = route(
            *self.extra_passes(BELOW_THE_CAP),
            *self.extra_passes(PAST_THE_CAP - BELOW_THE_CAP, "critical"),
            layout=EXTRA_REVIEWER_LAYOUT,
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "review-non-convergence")
        self.assertEqual(decision.context["dissenters"], [EXTRA_REVIEWER])

    def test_a_narrowed_fix_pass_still_gates_critical_only(self):
        decision = route(
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            a_plan(risk="low", roster=[A_REVIEWER], scope="fix-delta"),
            dissent(),
        )

        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertEqual(decision.next, (A_REVIEWER,))
        self.assertIn(
            f"critical-only round (round {CAPPED_ROUND})", decision.context["errors"][0]
        )


class ReviewPlan(unittest.TestCase):
    """Risk-proportional review: the active review-plan names the pass's roster;
    a gray plan dispatches the planner; absent or invalid plans fail closed to
    the full battery."""

    def test_a_low_plan_dispatches_only_its_roster(self):
        decision = route(
            a_slice_record("build-pass"), a_plan(risk="low", roster=[A_REVIEWER])
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, (A_REVIEWER,))

    def test_no_plan_fails_closed_to_the_full_battery(self):
        decision = route(a_slice_record("build-pass"))

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)

    def test_an_invalid_plan_fails_closed_and_names_the_gap(self):
        decision = route(
            a_slice_record("build-pass"), a_plan(risk="low", roster=["nobody"])
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)
        self.assertIn("empty or unknown roster", decision.reason)

    def test_a_gray_plan_dispatches_the_planner(self):
        decision = route(a_slice_record("build-pass"), a_plan(risk="gray"))

        self.assertEqual(decision.rule, "plan-gray")
        self.assertEqual(decision.next, (PLANNER,))

    def test_a_gray_plan_from_the_planner_bounces(self):
        decision = route(
            a_slice_record("build-pass"), a_plan(risk="gray", author=PLANNER)
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.rule, "plan-gray-invalid")
        self.assertEqual(decision.next, (PLANNER,))

    def test_a_silent_planner_start_retries_once(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="gray"),
            a_slice_record("dispatch-start", author=PLANNER),
        )

        self.assertEqual(decision.rule, "planner-stall-retry")
        self.assertEqual(decision.next, (PLANNER,))

    def test_two_silent_planner_starts_block_as_stalled(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="gray"),
            a_slice_record("dispatch-start", author=PLANNER),
            a_slice_record("dispatch-start", author=PLANNER),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "planner-stalled")

    def test_the_planner_resolution_dispatches_its_roster(self):
        resolved = ["code-quality-reviewer", "test-reviewer", "security-reviewer"]

        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="gray"),
            a_slice_record("dispatch-start", author=PLANNER),
            a_plan(risk="low", author=PLANNER, roster=resolved),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, tuple(resolved))

    def test_a_plan_roster_completion_grades(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="low", roster=[A_REVIEWER]),
            approved(A_REVIEWER),
        )

        self.assertEqual(decision.rule, "grade")
        self.assertEqual(decision.next, (GRADER,))

    def test_a_plan_from_a_non_engine_author_fails_closed(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="low", author=IMPLEMENTER, roster=[A_REVIEWER]),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)
        self.assertIn("neither the engine nor a dispatched planner", decision.reason)

    def test_a_planner_plan_without_a_roster_bounces_to_the_planner(self):
        decision = route(
            a_slice_record("build-pass"),
            a_plan(risk="gray"),
            a_slice_record("dispatch-start", author=PLANNER),
            a_plan(risk="low", author=PLANNER),
        )

        self.assertEqual(decision.rule, "plan-roster-invalid")
        self.assertEqual(decision.next, (PLANNER,))


class OutstandingDissent(unittest.TestCase):
    """The completion invariant: a fix plan that drops a reviewer still holding a
    non-approved verdict never grades."""

    def first_pass_with_dissent(self):
        return [
            a_slice_record("build-pass"),
            a_plan(risk="high", roster=list(FULL_ROSTER)),
            *approvals(r for r in FULL_ROSTER if r != ANOTHER_REVIEWER),
            dissent(ANOTHER_REVIEWER, [CRITICAL_BLOCKED]),
        ]

    def narrowed_fix_pass(self):
        return [
            a_slice_record("build-pass"),
            a_plan(risk="low", roster=[A_REVIEWER]),
            approved(A_REVIEWER),
        ]

    def test_a_plan_dropping_a_prior_dissenter_re_runs_it(self):
        decision = route(*self.first_pass_with_dissent(), *self.narrowed_fix_pass())

        self.assertEqual(decision.rule, "outstanding-dissent")
        self.assertEqual(decision.next, (ANOTHER_REVIEWER,))
        # Round only, never the bar: this path's records skip Gate 4.
        self.assertEqual(
            decision.context["prompt_note"],
            f"Review round {decision.context['round']}.",
        )

    def test_an_initial_design_block_keeps_dissent_outstanding(self):
        # A fix-round design record without supersedes_record_at is not a
        # cycle reset.
        decision = route(
            *self.first_pass_with_dissent(),
            a_slice_record("design-block", author=DESIGNER, verdict="minor"),
            *self.narrowed_fix_pass(),
        )

        self.assertEqual(decision.rule, "outstanding-dissent")
        self.assertEqual(decision.next, (ANOTHER_REVIEWER,))

    def test_a_superseding_design_block_voids_prior_dissent(self):
        decision = route(
            a_slice_record("design-block", author=DESIGNER, verdict="minor"),
            *self.first_pass_with_dissent(),
            a_slice_record(
                "design-block",
                author=DESIGNER,
                verdict="minor",
                supersedes_record_at=FIRST_LINE,
            ),
            *self.narrowed_fix_pass(),
        )

        self.assertEqual(decision.rule, "grade")
        self.assertEqual(decision.next, (GRADER,))

    def test_a_forged_supersedes_pointer_does_not_void_dissent(self):
        # Line 1 is the build-pass, not a design-block.
        decision = route(
            *self.first_pass_with_dissent(),
            a_slice_record(
                "design-block",
                author=DESIGNER,
                verdict="minor",
                supersedes_record_at=FIRST_LINE,
            ),
            *self.narrowed_fix_pass(),
        )

        # The block never passed Gate 2, so the build after it earns no
        # review: the designer is bounced, and the dissent still stands.
        self.assertEqual(decision.rule, "design-gate-failed")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_an_outstanding_dissenter_stalls_after_two_re_dispatches(self):
        decision = route(
            *self.first_pass_with_dissent(),
            *self.narrowed_fix_pass(),
            a_slice_record("dispatch-start", author=ANOTHER_REVIEWER),
            a_slice_record("dispatch-start", author=ANOTHER_REVIEWER),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "reviewer-stalled")
        self.assertEqual(decision.context["stalled"], [ANOTHER_REVIEWER])


class Completion(unittest.TestCase):
    def test_all_approved_dispatches_the_grader(self):
        decision = route(a_slice_record("build-pass"), *approvals())

        self.assertEqual(decision.next, (GRADER,))
        self.assertEqual(decision.rule, "grade")

    def test_a_grader_verdict_completes_the_feature(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context["verdict"], "skim")

    def test_grader_features_without_a_verdict_re_dispatch_the_grader(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-features", author=GRADER, features=[]),
        )

        self.assertEqual(decision.next, (GRADER,))
        self.assertEqual(decision.rule, "grade-continue")

    def test_grading_off_completes_without_the_grader(self):
        decision = route(a_slice_record("build-pass"), *approvals(), layout=GRADING_OFF)

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "feature-complete")
        self.assertNotIn("verdict", decision.context)
        self.assertIn("grading disabled", decision.reason)

    def test_grading_off_still_honors_a_manual_grader_verdict(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "feature-complete")
        self.assertEqual(decision.context["verdict"], "skim")

    def test_grading_on_dispatches_the_grader(self):
        decision = route(a_slice_record("build-pass"), *approvals(), layout=GRADING_ON)

        self.assertEqual(decision.next, (GRADER,))
        self.assertEqual(decision.rule, "grade")

    def test_a_mistyped_grading_toggle_fails_open_to_grading(self):
        # The doctor is the layer that flags the typo.
        decision = route(
            a_slice_record("build-pass"), *approvals(), layout=GRADING_MISTYPED
        )

        self.assertEqual(decision.next, (GRADER,))
        self.assertEqual(decision.rule, "grade")

    def sibling_approvals(self):
        return [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record("build-pass", req_id=OTHER_REQ_ID),
            *[
                a_slice_record(
                    "review-feedback",
                    req_id=OTHER_REQ_ID,
                    author=r,
                    verdict="approved",
                    findings=[],
                )
                for r in FULL_ROSTER
            ],
        ]

    def test_a_graded_refactor_sibling_resumes_the_original_slice(self):
        decision = route(
            *self.sibling_approvals(),
            a_slice_record(
                "grader-verdict", req_id=OTHER_REQ_ID, author=GRADER, verdict="skim"
            ),
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "refactor-resume")
        self.assertEqual(decision.context["original_req_id"], THIS_REQ_ID)
        self.assertEqual(decision.context["verdict"], "skim")

    def test_the_resume_is_the_original_requirements_own_decision(self):
        graded = a_slice_record(
            "grader-verdict", req_id=OTHER_REQ_ID, author=GRADER, verdict="skim"
        )
        ledger = [*self.sibling_approvals(), graded]

        asked_of_the_sibling = route(*ledger)
        asked_of_the_original = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(asked_of_the_sibling, asked_of_the_original)
        self.assertEqual(asked_of_the_original.req_id, THIS_REQ_ID)
        self.assertEqual(asked_of_the_original.context["refactor_req_id"], OTHER_REQ_ID)

    def test_a_slice_that_closed_before_the_verdict_is_no_refactor_of_it(self):
        earlier = self.completed(OTHER_REQ_ID)
        waiting = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
        ]

        closed = route(*earlier, *waiting, req_id=OTHER_REQ_ID)
        original = route(*earlier, *waiting, req_id=THIS_REQ_ID)

        self.assertEqual(
            (closed.rule, closed.req_id), ("feature-complete", OTHER_REQ_ID)
        )
        self.assertEqual(original.rule, "refactor-first")

    def completed(self, req_id):
        """Return a refactor slice the designer opened with its entry, built, approved and graded."""
        return [
            a_slice_record("prd-entry", req_id=req_id, author=DESIGNER),
            *self.built_and_closed(req_id),
        ]

    def built_and_closed(self, req_id):
        """Return the records that build, approve and grade a slice already opened."""
        return [
            a_slice_record("build-pass", req_id=req_id),
            *[
                a_slice_record(
                    "review-feedback",
                    req_id=req_id,
                    author=r,
                    verdict="approved",
                    findings=[],
                )
                for r in FULL_ROSTER
            ],
            a_slice_record(
                "grader-verdict", req_id=req_id, author=GRADER, verdict="skim"
            ),
        ]

    def test_a_verdict_emitted_again_still_waits_on_the_sibling_opened_before_it(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record(
                "design-block", verdict="refactor-first", supersedes_record_at=2
            ),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        for asked in (THIS_REQ_ID, OTHER_REQ_ID):
            with self.subTest(asked=asked):
                decision = route(*ledger, req_id=asked)

                self.assertEqual(
                    (decision.rule, decision.req_id, decision.next),
                    ("refactor-resume", THIS_REQ_ID, (DESIGNER,)),
                )

    def a_second_verdict_after_the_refactor_closed(self):
        """Return a ledger whose requirement is told refactor-first again once its refactor closed."""
        return [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            *self.completed(OTHER_REQ_ID),
            a_slice_record(
                "design-block", verdict="refactor-first", supersedes_record_at=2
            ),
        ]

    def test_a_second_verdict_after_the_refactor_closed_orders_another_refactor(self):
        decision = route(
            *self.a_second_verdict_after_the_refactor_closed(), req_id=THIS_REQ_ID
        )

        self.assertEqual(
            (decision.kind, decision.rule, decision.req_id),
            ("escalate", "refactor-first", THIS_REQ_ID),
        )

    def test_a_closed_refactor_resumes_nothing_once_its_verdict_was_given_again(self):
        decision = route(
            *self.a_second_verdict_after_the_refactor_closed(), req_id=OTHER_REQ_ID
        )

        self.assertEqual(
            (decision.rule, decision.req_id), ("feature-complete", OTHER_REQ_ID)
        )

    def test_a_requirement_waits_while_its_second_refactor_is_unfinished(self):
        decision = route(
            *self.a_second_verdict_after_the_refactor_closed(),
            a_slice_record("prd-entry", req_id=A_SECOND_REFACTOR, author=DESIGNER),
            req_id=THIS_REQ_ID,
        )

        self.assertEqual((decision.kind, decision.rule), ("escalate", "refactor-first"))

    def test_a_closed_second_refactor_resumes_the_requirement(self):
        ledger = [
            *self.a_second_verdict_after_the_refactor_closed(),
            *self.completed(A_SECOND_REFACTOR),
        ]

        for asked in (THIS_REQ_ID, A_SECOND_REFACTOR):
            with self.subTest(asked=asked):
                decision = route(*ledger, req_id=asked)

                self.assertEqual(
                    (decision.rule, decision.req_id, decision.next),
                    ("refactor-resume", THIS_REQ_ID, (DESIGNER,)),
                )
                self.assertEqual(decision.context["refactor_req_id"], A_SECOND_REFACTOR)

    def test_a_verdict_repeated_after_the_resume_never_resumes_again(self):
        repeated = [
            a_slice_record("design-block", verdict="refactor-first")
        ] * SEVERAL_REPEATS
        ledger = [
            *self.a_second_verdict_after_the_refactor_closed(),
            *self.completed(A_SECOND_REFACTOR),
        ]

        rules = [
            route(*ledger, *repeated[:count], req_id=THIS_REQ_ID).rule
            for count in range(SEVERAL_REPEATS + 1)
        ]

        self.assertEqual(
            rules, ["refactor-resume", *["refactor-first"] * SEVERAL_REPEATS]
        )

    def test_a_requirement_the_product_expert_opened_beside_a_wait_is_no_refactor_of_it(
        self,
    ):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=PRODUCT),
            a_slice_record("design-block", req_id=OTHER_REQ_ID, verdict="covered"),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        beside = route(*ledger, req_id=OTHER_REQ_ID)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(
            (beside.rule, beside.req_id), ("feature-complete", OTHER_REQ_ID)
        )
        self.assertEqual(waiting.rule, "refactor-first")

    def a_wait_on_an_unbuilt_refactor(self):
        """Return a ledger whose requirement waits on a refactor the implementer has only started."""
        return [
            a_slice_record("intake-decision", author=HUMAN),
            a_slice_record("prd-entry", author=PRODUCT),
            a_start(DESIGNER),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record("dispatch-start", req_id=OTHER_REQ_ID, author=IMPLEMENTER),
        ]

    def test_a_slice_the_implementer_opened_beside_a_wait_is_no_refactor_of_it(self):
        ledger = [
            *self.a_wait_on_an_unbuilt_refactor(),
            a_slice_record("dispatch-start", req_id=OPENED_BESIDE, author=IMPLEMENTER),
            *self.built_and_closed(OPENED_BESIDE),
        ]

        beside = route(*ledger, req_id=OPENED_BESIDE)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(
            (beside.rule, beside.req_id), ("feature-complete", OPENED_BESIDE)
        )
        self.assertEqual((waiting.kind, waiting.rule), ("escalate", "refactor-first"))

    def test_a_slice_a_product_dispatch_opened_beside_a_wait_is_no_refactor_of_it(
        self,
    ):
        ledger = [
            *self.a_wait_on_an_unbuilt_refactor(),
            a_slice_record("dispatch-start", req_id=OPENED_BESIDE, author=PRODUCT),
            a_slice_record("prd-entry", req_id=OPENED_BESIDE, author=PRODUCT),
            a_slice_record("design-block", req_id=OPENED_BESIDE, verdict="covered"),
            *self.built_and_closed(OPENED_BESIDE),
        ]

        beside = route(*ledger, req_id=OPENED_BESIDE)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(
            (beside.rule, beside.req_id), ("feature-complete", OPENED_BESIDE)
        )
        self.assertEqual((waiting.kind, waiting.rule), ("escalate", "refactor-first"))

    def test_a_refactor_of_a_refactor_never_resumes_the_requirement_above_it(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record(
                "design-block", req_id=OTHER_REQ_ID, verdict="refactor-first"
            ),
            *self.completed(A_SECOND_REFACTOR),
            a_slice_record("design-block", req_id=OTHER_REQ_ID, verdict="covered"),
        ]

        above = route(*ledger, req_id=THIS_REQ_ID)
        nested = route(*ledger, req_id=A_SECOND_REFACTOR)

        self.assertEqual(above.rule, "refactor-first")
        self.assertEqual(
            (nested.rule, nested.req_id), ("feature-complete", A_SECOND_REFACTOR)
        )

    def a_triage_that_orders_a_refactor(self, *, entry_first):
        """Return a ledger whose designer wrote the verdict and the refactor's entry in one dispatch."""
        verdict = a_slice_record("design-block", verdict="refactor-first")
        entry = a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER)
        written = [entry, verdict] if entry_first else [verdict, entry]
        return [a_slice_record("prd-entry"), a_start(DESIGNER), *written]

    def test_a_refactor_entered_before_its_verdict_in_the_same_dispatch_resumes(self):
        ledger = [
            *self.a_triage_that_orders_a_refactor(entry_first=True),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        for asked in (THIS_REQ_ID, OTHER_REQ_ID):
            with self.subTest(asked=asked):
                decision = route(*ledger, req_id=asked)

                self.assertEqual(
                    (decision.rule, decision.req_id), ("refactor-resume", THIS_REQ_ID)
                )

    def test_a_refactor_entered_after_its_verdict_in_the_same_dispatch_resumes(self):
        ledger = [
            *self.a_triage_that_orders_a_refactor(entry_first=False),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        decision = route(*ledger, req_id=OTHER_REQ_ID)

        self.assertEqual(
            (decision.rule, decision.req_id), ("refactor-resume", THIS_REQ_ID)
        )

    def test_a_slice_opened_before_the_designers_dispatch_is_no_refactor_of_it(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_start(DESIGNER),
            a_slice_record("design-block", verdict="refactor-first"),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        opened_before = route(*ledger, req_id=OTHER_REQ_ID)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(opened_before.rule, "feature-complete")
        self.assertEqual(waiting.rule, "refactor-first")

    def test_a_dispatch_that_ended_in_an_answer_begins_no_wait(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_start(DESIGNER),
            a_slice_record("consultation-response", author=DESIGNER),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_start(DESIGNER),
            a_slice_record("design-block", verdict="refactor-first"),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        opened_before = route(*ledger, req_id=OTHER_REQ_ID)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(opened_before.rule, "feature-complete")
        self.assertEqual(waiting.rule, "refactor-first")

    def test_a_new_entry_leaves_the_refactor_ordered_before_it_behind(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            *self.built_and_closed(OTHER_REQ_ID),
        ]

        ordered_before = route(*ledger, req_id=OTHER_REQ_ID)
        waiting = route(*ledger, req_id=THIS_REQ_ID)

        self.assertEqual(ordered_before.rule, "feature-complete")
        self.assertEqual(waiting.rule, "refactor-first")

    def test_a_verdict_after_a_new_entry_starts_a_wait_of_its_own(self):
        ledger = [
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
            *self.completed(OTHER_REQ_ID),
            a_slice_record("prd-entry"),
            a_slice_record("design-block", verdict="refactor-first"),
        ]

        self.assertEqual(route(*ledger, req_id=THIS_REQ_ID).rule, "refactor-first")

    def two_waiting_requirements(self):
        """Return a ledger where A waits on an unfinished refactor and C on a completed one."""
        return [
            a_slice_record("prd-entry", req_id=WAITING_FIRST),
            a_slice_record(
                "design-block", req_id=WAITING_FIRST, verdict="refactor-first"
            ),
            a_slice_record("prd-entry", req_id=ITS_REFACTOR, author=DESIGNER),
            a_slice_record("prd-entry", req_id=WAITING_SECOND),
            a_slice_record(
                "design-block", req_id=WAITING_SECOND, verdict="refactor-first"
            ),
            a_slice_record("prd-entry", req_id=THE_OTHER_REFACTOR, author=DESIGNER),
            *self.built_and_closed(THE_OTHER_REFACTOR),
        ]

    def test_a_completed_refactor_resumes_the_requirement_that_ordered_it(self):
        ledger = self.two_waiting_requirements()

        for asked in (THE_OTHER_REFACTOR, WAITING_SECOND):
            with self.subTest(asked=asked):
                decision = route(*ledger, req_id=asked)

                self.assertEqual(
                    (decision.rule, decision.req_id),
                    ("refactor-resume", WAITING_SECOND),
                )
                self.assertEqual(
                    decision.context["refactor_req_id"], THE_OTHER_REFACTOR
                )

    def test_a_requirement_keeps_waiting_while_its_own_refactor_is_unfinished(self):
        decision = route(*self.two_waiting_requirements(), req_id=WAITING_FIRST)

        self.assertEqual((decision.rule, decision.kind), ("refactor-first", "escalate"))

    def test_an_approved_refactor_sibling_resumes_when_grading_is_off(self):
        decision = route(*self.sibling_approvals(), layout=GRADING_OFF)

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "refactor-resume")
        self.assertEqual(decision.context["original_req_id"], THIS_REQ_ID)
        self.assertNotIn("verdict", decision.context)


class BuildFailureRecovery(unittest.TestCase):
    def test_a_failure_below_the_cap_re_dispatches_the_implementer(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", author=IMPLEMENTER, retry=FIRST_RETRY),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "build-retry")
        self.assertEqual(decision.context["retry"], FIRST_RETRY)

    def test_a_failure_in_a_routine_initial_retries_on_the_base(self):
        decision = route(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="routine"
            ),
            implementer_start(),
            a_slice_record("build-failure", author=IMPLEMENTER, retry=FIRST_RETRY),
        )

        self.assertEqual(decision.rule, "build-retry")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["tier_reason"], "routine-retired")

    def test_a_partial_failure_carries_the_partial_flag(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", retry=FIRST_RETRY, partial=True),
        )

        self.assertEqual(decision.rule, "build-retry")
        self.assertTrue(decision.context["partial"])

    def test_failures_up_to_the_retry_cap_re_triage_with_the_designer(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            *[
                a_slice_record("build-failure", retry=i)
                for i in range(1, RETRY_CAP + 1)
            ],
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "build-non-convergence")
        self.assertEqual(decision.context["failures"], RETRY_CAP)

    def test_a_superseding_design_block_resets_the_retry_counter(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            *[
                a_slice_record("build-failure", retry=i)
                for i in range(1, RETRY_CAP + 1)
            ],
            a_slice_record(
                "design-block", verdict="minor", supersedes_record_at=FIRST_LINE
            ),
            a_slice_record("build-failure", retry=FIRST_RETRY),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["retry"], FIRST_RETRY)

    def test_an_invalid_build_failure_bounces_the_implementer(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", retry=FIRST_RETRY),
            gate=FakeGate(build_failure=SOME_ERRORS),
        )

        self.assertEqual(decision.rule, "build-record-invalid")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["errors"], SOME_ERRORS)

    def test_a_failure_without_a_design_block_escalates(self):
        decision = route(a_slice_record("build-failure", retry=FIRST_RETRY))

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "failure-without-design")

    def abort(self, reason):
        return route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-failure", retry=FIRST_RETRY, abort_reason=reason),
        )

    def test_a_wrong_shape_abort_dispatches_the_product_expert(self):
        decision = self.abort("wrong-shape-slice")

        self.assertEqual(decision.rule, "abort-wrong-shape")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_a_design_mismatch_abort_dispatches_the_designer(self):
        decision = self.abort("design-mismatch")

        self.assertEqual(decision.rule, "abort-design-mismatch")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_a_prd_mismatch_abort_dispatches_the_product_expert(self):
        decision = self.abort("prd-mismatch")

        self.assertEqual(decision.rule, "abort-prd-mismatch")
        self.assertEqual(decision.next, (PRODUCT,))

    def test_a_missing_prerequisite_abort_blocks(self):
        decision = self.abort("prerequisite-missing")

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "abort-prerequisite")

    def test_an_unknown_abort_reason_escalates(self):
        decision = self.abort("solar-flare")

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "abort-unknown")
        self.assertIn("solar-flare", decision.reason)


class TruncationRecovery(unittest.TestCase):
    def test_a_truncated_dispatch_continues_the_same_slice(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "truncation-continue")
        self.assertEqual(decision.context["continuation"], FIRST_CONTINUATION)

    def test_a_continuation_runs_the_base_pin(self):
        # Recovery always runs base: a truncated routine dispatch continues
        # at the full pin.
        decision = route(
            a_slice_record(
                "design-block", verdict="covered", implementation_effort="routine"
            ),
            implementer_start(),
            implementer_start(),
        )

        self.assertEqual(decision.rule, "truncation-continue")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.context["tier_reason"], "recovery")

    def test_a_trailing_design_doc_autofix_does_not_mask_the_truncation(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_slice_record(
                "design-doc-autofix", author=ROOT, file="docs/system-design.md"
            ),
        )

        self.assertEqual(decision.rule, "truncation-continue")
        self.assertEqual(decision.context["continuation"], FIRST_CONTINUATION)

    def test_a_trailing_prd_autofix_does_not_mask_the_truncation(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_slice_record("prd-autofix", author=ROOT, file="docs/prd.md"),
        )

        self.assertEqual(decision.rule, "truncation-continue")
        self.assertEqual(decision.context["continuation"], FIRST_CONTINUATION)

    def test_a_grader_verdict_completes_its_own_dispatch_start(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("dispatch-start", author=GRADER),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            a_slice_record(
                "design-doc-autofix", author=ROOT, file="docs/system-design.md"
            ),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "feature-complete")

    def test_consecutive_truncations_up_to_the_retry_cap_re_triage(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            *[
                a_slice_record("dispatch-start", author=IMPLEMENTER)
                for _ in range(RETRY_CAP)
            ],
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "truncation-non-convergence")
        self.assertEqual(decision.context["continuations"], RETRY_CAP)

    def test_an_implementer_record_resets_the_truncation_run(self):
        request = a_request()
        run = [
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            request,
        ]

        decision = route(
            *run,
            a_response(in_response_to=line_of(run, request)),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
        )

        self.assertEqual(decision.rule, "truncation-continue")
        self.assertEqual(decision.context["continuation"], FIRST_CONTINUATION)

    def test_an_implementer_start_without_a_design_block_escalates(self):
        decision = route(a_slice_record("dispatch-start", author=IMPLEMENTER))

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "truncation-before-design")

    def test_a_truncated_dispatch_of_any_other_agent_escalates_as_undefined(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("dispatch-start", author=GRADER),
        )

        self.assertEqual(decision.kind, "escalate")
        self.assertEqual(decision.rule, "truncation-undefined")
        self.assertEqual(decision.context["author"], GRADER)


class Consultations(unittest.TestCase):
    def test_a_request_dispatches_its_target(self):
        decision = route(a_slice_record("design-block", verdict="covered"), a_request())

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-dispatch")
        self.assertEqual(decision.context["requester"], IMPLEMENTER)

    def test_a_target_that_is_no_agent_name_bounces_the_author(self):
        targets = (
            "System Design Expert",
            "system design",
            "System-Design-Expert",
            "system-design-expert\n",
            "-expert",
            "system--expert",
            "9-expert",
        )
        for target in targets:
            with self.subTest(target=target):
                decision = route(a_request(IMPLEMENTER, target))

                self.assertEqual(decision.kind, "dispatch")
                self.assertEqual(decision.rule, "consultation-invalid")
                self.assertEqual(decision.next, (IMPLEMENTER,))
                self.assertEqual(
                    decision.context["errors"],
                    ["consultation-request at line 1 targets no agent name"],
                )

    def test_a_target_of_an_agent_name_shape_outside_the_pipeline_is_dispatched(self):
        decision = route(a_request(IMPLEMENTER, "perf-reviewer2"))

        self.assertEqual(decision.rule, "consultation-dispatch")
        self.assertEqual(decision.next, ("perf-reviewer2",))

    def test_a_response_returns_to_the_requester(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"), a_request(), a_response()
        )

        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "consultation-return")
        self.assertTrue(decision.context["resume"])

    def test_a_human_request_blocks_for_the_conversation(self):
        decision = route(
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN, question=SOME_QUESTION),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["requester"], PRODUCT)
        self.assertEqual(decision.context["question"], SOME_QUESTION)

    def test_a_human_request_failing_its_gate_bounces_the_author(self):
        # The gate runs before the human branch: a malformed human request
        # bounces to its author, never blocks with a null question.
        decision = route(
            a_slice_record("prd-entry"),
            a_request(PRODUCT, HUMAN),
            gate=FakeGate(consultation_request=SOME_ERRORS),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertEqual(decision.context["errors"], SOME_ERRORS)

    def test_a_human_target_variant_bounces_the_author(self):
        decision = route(a_slice_record("prd-entry"), a_request(DESIGNER, "Human"))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_human_authored_request_fails_closed(self):
        decision = route(a_slice_record("prd-entry"), a_request(HUMAN, HUMAN))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_human_authored_variant_request_fails_closed(self):
        # The author guard precedes the exact-match bounce.
        decision = route(a_slice_record("prd-entry"), a_request(HUMAN, " human "))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_response_to_a_human_authored_request_fails_closed(self):
        request = a_request(HUMAN, HUMAN)
        asked = [a_slice_record("prd-entry"), request]

        decision = route(*asked, a_response(HUMAN, line_of(asked, request)))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_pending_human_request_is_sticky_over_later_records(self):
        decision = route(
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN),
            a_slice_record("prd-entry"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["requester"], PRODUCT)

    def test_a_pending_human_request_is_sticky_over_a_reseeded_intake(self):
        decision = route(
            an_intake(request="Add cancelling."),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN, question="Narrow NG-5?"),
            an_intake(request="Add cancelling."),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertIn("never supersedes", decision.reason)

    def test_a_pending_human_request_blocks_a_sibling_req_id(self):
        decision = route(a_request(PRODUCT, HUMAN), an_intake(req_id=OTHER_REQ_ID))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.req_id, THIS_REQ_ID)

    def test_a_superseded_human_request_releases_the_pause(self):
        decision = route(a_request(IMPLEMENTER, HUMAN), a_request())

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))

    def test_another_agents_request_does_not_release_the_pause(self):
        # The design expert's question to the human survives the
        # implementer asking the design expert something else.
        decision = route(
            a_request(DESIGNER, HUMAN, question=SOME_QUESTION),
            a_request(IMPLEMENTER, DESIGNER),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["question"], SOME_QUESTION)

    def test_an_answered_human_request_does_not_hold_the_pause(self):
        request = a_request(DESIGNER, HUMAN)
        asked = [
            a_slice_record("prd-entry"),
            a_slice_record("dispatch-start", author=DESIGNER),
            request,
        ]

        decision = route(
            *asked,
            a_response(HUMAN, line_of(asked, request)),
            a_slice_record("dispatch-start", author=DESIGNER),
            a_slice_record("design-block", author=DESIGNER, verdict="covered"),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (IMPLEMENTER,))

    def test_a_human_request_shields_truncation_detection(self):
        decision = route(
            a_slice_record("prd-entry"),
            a_slice_record("dispatch-start", author=DESIGNER),
            a_request(DESIGNER, HUMAN),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")

    def test_a_human_response_returns_to_the_requester(self):
        request = a_request(DESIGNER, HUMAN)
        asked = [
            a_slice_record("prd-entry"),
            a_slice_record("dispatch-start", author=DESIGNER),
            request,
        ]

        decision = route(*asked, a_response(HUMAN, line_of(asked, request)))

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-return")

    def test_a_response_from_the_wrong_author_bounces_the_responder(self):
        decision = route(a_request(), a_response(A_REVIEWER, FIRST_LINE))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertTrue(decision.context["errors"])

    def test_a_response_with_a_dangling_pointer_bounces_its_author(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_response(DESIGNER, NO_SUCH_LINE),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_response_with_a_boolean_pointer_bounces_its_author(self):
        decision = route(a_request(), a_response(DESIGNER, True))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertIn("in_response_to (True)", decision.context["errors"][0])

    def test_a_response_pointing_at_a_review_record_bounces_its_author(self):
        # The product expert answering a clarify finding with a response
        # instead of a prd-entry: a known agent slip the bounce corrects.
        decision = route(
            a_slice_record("build-pass"),
            dissent(
                A_REVIEWER,
                (
                    {
                        "tag": "clarify",
                        "location": "docs/prd.md:1",
                        "description": "d",
                        "clarify_target": PRODUCT,
                    },
                ),
            ),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_response(PRODUCT, in_response_to=2),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertIn(
            "does not point at a consultation-request", decision.context["errors"][0]
        )

    def test_a_response_without_an_author_still_blocks(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_slice_record(
                "consultation-response", author=None, in_response_to=NO_SUCH_LINE
            ),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_pending_request_survives_a_trailing_design_doc_autofix(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_request(),
            a_slice_record(
                "design-doc-autofix", author=ROOT, file="docs/system-design.md"
            ),
        )

        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-dispatch")

    def test_a_pending_request_survives_a_trailing_prd_autofix(self):
        decision = route(
            a_slice_record("design-block", verdict="covered"),
            a_request(target=PRODUCT),
            a_slice_record("prd-autofix", author=ROOT, file="docs/prd.md"),
        )

        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.rule, "consultation-dispatch")

    def test_a_stale_response_is_validated_off_the_last_position(self):
        decision = route(
            a_request(),
            a_response(A_REVIEWER, FIRST_LINE),
            a_slice_record(
                "design-doc-autofix", author=ROOT, file="docs/system-design.md"
            ),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")

    def test_a_response_failing_its_schema_gate_bounces_the_responder(self):
        decision = route(
            a_request(),
            a_response(DESIGNER, FIRST_LINE),
            gate=FakeGate(consultation_response=SOME_ERRORS),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertEqual(decision.context["errors"], SOME_ERRORS)


class OffRosterRecords(unittest.TestCase):
    def test_an_off_roster_dissent_with_an_unhashable_author_still_routes(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(),
            dissent(["not", "a", "name"], [autofix()]),
        )

        self.assertEqual(decision.rule, "grade")


class RoutingInvariants(unittest.TestCase):
    """Cross-cutting invariants pinned as quantified properties: grade neutrality,
    roster exactness, cap termination for any round past the cap, and route
    totality over every record type."""

    def test_grader_verdict_content_never_changes_the_route(self):
        # The router may echo the verdict into context; it must never
        # branch on it.
        decisions = {}
        for verdict in ("skim", "scrutinize"):
            decision = route(
                a_slice_record("build-pass"),
                *approvals(),
                a_slice_record(
                    "grader-verdict", verdict=verdict, responding_to=[FIRST_LINE]
                ),
            )
            context = {k: v for k, v in decision.context.items() if k != "verdict"}
            decisions[verdict] = dataclasses.replace(decision, context=context)

        self.assertEqual(decisions["skim"].rule, "feature-complete")
        self.assertEqual(decisions["skim"], decisions["scrutinize"])

    def test_an_off_roster_approval_never_fills_a_roster_seat(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(FULL_ROSTER[:-1]),
            approved(OFF_ROSTER_REVIEWER),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertIn(FULL_ROSTER[-1], decision.next)

    def test_an_off_roster_approval_beside_a_complete_roster_still_grades(self):
        decision = route(
            a_slice_record("build-pass"), *approvals(), approved(OFF_ROSTER_REVIEWER)
        )

        self.assertEqual(decision.rule, "grade")
        self.assertEqual(decision.next, (GRADER,))

    def test_a_roster_member_s_latest_report_wins(self):
        later_dissent = route(
            a_slice_record("build-pass"), *approvals(), dissent(FULL_ROSTER[0])
        )
        later_approval = route(
            a_slice_record("build-pass"), dissent(FULL_ROSTER[0]), *approvals()
        )

        self.assertEqual(later_dissent.rule, "process-findings")
        self.assertEqual(later_approval.rule, "grade")

    def test_the_round_cap_blocks_for_any_round_past_the_cap(self):
        for rounds in range(PAST_THE_CAP, PAST_THE_CAP + SOME_ROUNDS_PAST_THE_CAP):
            with self.subTest(rounds=rounds):
                records = []
                for n in range(rounds):
                    severity = "critical" if n + 1 >= CAPPED_ROUND else "fixable"
                    records += review_pass(severity=severity)

                decision = route(*records)

                self.assertEqual(decision.kind, "blocked")
                self.assertEqual(decision.rule, "review-non-convergence")

    def test_pipeline_types_cover_every_record_type(self):
        self.assertEqual(set(PIPELINE_TYPES), set(RECORD_TYPES))

    def test_every_record_type_alone_routes_to_a_decision(self):
        for rtype in PIPELINE_TYPES:
            with self.subTest(rtype=rtype):
                decision = route(a_slice_record(rtype))

                self.assertIsInstance(decision, Decision)
                self.assertIn(decision.kind, {"dispatch", "blocked", "escalate"})
                self.assertTrue(decision.rule)


class OwnerAbsence(unittest.TestCase):
    """A human-targeted request on a slice whose intake records the owner absent resumes the requester."""

    def test_an_absent_owner_resumes_the_requester_on_the_recorded_decisions(self):
        decision = route(
            an_intake(owner_present=False, decisions=["narrowest reading", "no bound"]),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN, question=SOME_QUESTION),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (IMPLEMENTER,))
        self.assertEqual(decision.rule, "owner-absent")
        self.assertEqual(decision.context["requester"], IMPLEMENTER)
        self.assertEqual(decision.context["question"], SOME_QUESTION)
        self.assertEqual(decision.context["intake_line"], 1)
        self.assertEqual(
            decision.context["standing_decisions"], ["narrowest reading", "no bound"]
        )
        self.assertTrue(decision.context["resume"])

    def test_a_present_owner_still_blocks_for_the_conversation(self):
        decision = route(
            an_intake(owner_present=True),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")

    def test_an_intake_without_the_field_reads_as_present(self):
        decision = route(
            an_intake(),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN),
        )

        self.assertEqual(decision.rule, "human-consultation")

    def test_the_latest_intake_before_the_request_decides(self):
        decision = route(
            an_intake(owner_present=False),
            an_intake(owner_present=True),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN),
        )

        self.assertEqual(decision.rule, "human-consultation")

    def test_an_intake_appended_after_the_request_never_releases_the_pause(self):
        # The sticky pause's contract: a re-seeded intake never supersedes it,
        # whatever it says about the owner.
        asked = [
            an_intake(owner_present=True),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN, question=SOME_QUESTION),
        ]
        for later in (
            [an_intake(owner_present=False)],
            [an_intake(owner_present=False), a_slice_record("prd-entry")],
            [an_intake(owner_present=False), a_slice_record("build-pass")],
        ):
            with self.subTest(later=[r["type"] for r in later]):
                decision = route(*asked, *later)

                self.assertEqual(decision.kind, "blocked")
                self.assertEqual(decision.rule, "human-consultation")
                self.assertEqual(decision.context["question"], SOME_QUESTION)

    def test_an_absent_owner_releases_the_sticky_pause(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN),
            a_slice_record("prd-entry"),
        )

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (DESIGNER,))
        self.assertEqual(decision.rule, "prd-approved")

    def test_an_absent_owner_on_one_slice_does_not_release_another_slices_pause(self):
        decision = route(
            an_intake(owner_present=False),
            a_request(PRODUCT, HUMAN, req_id=OTHER_REQ_ID),
            a_slice_record("prd-entry"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.req_id, OTHER_REQ_ID)

    def test_a_variant_spelled_target_still_bounces_when_the_owner_is_absent(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, " Human "),
        )

        self.assertEqual(decision.rule, "consultation-invalid")
        self.assertEqual(decision.next, (PRODUCT,))


def a_planned_entry(index, of, author=PRODUCT, **fields):
    return a_slice_record(
        "prd-entry", author=author, slice_of={"index": index, "of": of}, **fields
    )


class SliceContinuation(unittest.TestCase):
    """A graded slice that plans a sibling hands the product expert the next one; a plan that does not climb closes for the human."""

    def graded(self, *entries, layout=None, with_verdict=True):
        records = [
            *entries,
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(),
        ]
        if with_verdict:
            records.append(
                a_slice_record("grader-verdict", author=GRADER, verdict="skim")
            )
        return route(*records, layout=layout)

    def test_a_graded_first_slice_dispatches_the_product_expert_for_the_next(self):
        decision = self.graded(a_planned_entry(1, 2))

        self.assertEqual(decision.kind, "dispatch")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.rule, "next-slice")
        self.assertEqual(decision.context["slice_index"], 1)
        self.assertEqual(decision.context["slice_count"], 2)
        self.assertEqual(decision.context["verdict"], "skim")

    def test_the_second_of_three_continues_when_the_indexes_climb(self):
        decision = self.graded(a_planned_entry(1, 3), a_planned_entry(2, 3))

        self.assertEqual(decision.rule, "next-slice")
        self.assertEqual(decision.context["slice_index"], 2)

    def test_the_last_slice_completes_the_feature(self):
        decision = self.graded(a_planned_entry(1, 2), a_planned_entry(2, 2))

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "feature-complete")
        self.assertNotIn("slice_plan_ignored", decision.context)

    def test_grading_off_still_continues_to_the_next_slice(self):
        decision = self.graded(
            a_planned_entry(1, 3), layout=GRADING_OFF, with_verdict=False
        )

        self.assertEqual(decision.next, (PRODUCT,))
        self.assertEqual(decision.rule, "next-slice")
        self.assertNotIn("verdict", decision.context)

    def test_an_entry_without_a_split_completes_as_before(self):
        decision = self.graded(a_slice_record("prd-entry"))

        self.assertEqual(decision.rule, "feature-complete")
        self.assertNotIn("slice_plan_ignored", decision.context)

    def test_a_revision_of_the_open_slice_keeps_the_plan(self):
        # A PRD fix round re-appends the slice's entry before the slice closes.
        decision = self.graded(a_planned_entry(1, 2), a_planned_entry(1, 2))

        self.assertEqual(decision.rule, "next-slice")
        self.assertEqual(decision.context["slice_index"], 1)

    def test_a_widened_count_bounces_at_its_gate_even_behind_a_graded_build(self):
        decision = self.graded(a_planned_entry(1, 2), a_planned_entry(2, 9))

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_plan_not_starting_at_one_bounces_at_its_gate(self):
        decision = self.graded(a_planned_entry(2, 3))

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_plan_from_another_author_is_not_accepted(self):
        decision = self.graded(a_planned_entry(1, 2, author=DESIGNER))

        self.assertEqual(decision.rule, "feature-complete")

    def test_a_malformed_split_bounces_at_its_gate(self):
        for slice_of in (
            {"index": 0, "of": 2},
            {"index": "1", "of": 2},
            {"index": 1, "of": 0},
            {"index": 1, "of": 10},
        ):
            with self.subTest(slice_of=slice_of):
                decision = self.graded(
                    a_slice_record("prd-entry", author=PRODUCT, slice_of=slice_of)
                )

                self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_verdict_with_no_build_pass_behind_it_never_continues(self):
        # A verdict the review never earned decides nothing: the slice
        # still owes its triage.
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.rule, "prd-approved")


class OwnerAbsenceBounds(unittest.TestCase):
    """The owner-absent carve-out neither masks another slice's pause nor resumes without end."""

    def test_an_absent_slices_request_never_masks_a_later_present_slices_pause(self):
        decision = route(
            an_intake(owner_present=False),
            a_request(PRODUCT, HUMAN),
            an_intake(req_id=OTHER_REQ_ID),
            a_request(PRODUCT, HUMAN, req_id=OTHER_REQ_ID, question=SOME_QUESTION),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.req_id, OTHER_REQ_ID)
        self.assertEqual(decision.context["question"], SOME_QUESTION)

    def test_a_second_human_request_after_the_resume_blocks(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN, question=SOME_QUESTION),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "owner-absent-repeat")
        self.assertEqual(decision.context["requester"], IMPLEMENTER)
        self.assertEqual(decision.context["question"], SOME_QUESTION)
        self.assertEqual(decision.context["first_request_line"], 3)

    def test_a_request_the_human_answered_does_not_count(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN),
            a_response(HUMAN, in_response_to=3),
            a_request(IMPLEMENTER, HUMAN, question=SOME_QUESTION),
        )

        self.assertEqual(decision.rule, "owner-absent")

    def test_a_re_seeded_intake_and_a_new_request_never_release_a_held_pause(self):
        decision = route(
            an_intake(owner_present=True),
            a_slice_record("dispatch-start", author=PRODUCT),
            a_request(PRODUCT, HUMAN, question=SOME_QUESTION),
            an_intake(owner_present=False),
            a_request(PRODUCT, HUMAN, question="again"),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["question"], SOME_QUESTION)

    def test_a_second_request_after_a_re_seeded_intake_still_blocks(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN),
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, HUMAN),
        )

        self.assertEqual(decision.rule, "owner-absent-repeat")

    def test_a_request_to_a_specialist_between_them_does_not_count(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("dispatch-start", author=IMPLEMENTER),
            a_request(IMPLEMENTER, DESIGNER),
            a_response(DESIGNER, in_response_to=3),
            a_request(IMPLEMENTER, HUMAN),
        )

        self.assertEqual(decision.rule, "owner-absent")

    def test_a_specialist_request_between_two_human_requests_earns_no_second_resume(
        self,
    ):
        decision = route(
            an_intake(owner_present=False),
            a_request(IMPLEMENTER, HUMAN),
            a_request(IMPLEMENTER, DESIGNER),
            a_response(DESIGNER, in_response_to=3),
            a_request(IMPLEMENTER, HUMAN),
        )

        self.assertEqual(decision.rule, "owner-absent-repeat")
        self.assertEqual(decision.context["first_request_line"], 2)

    def test_a_human_request_from_before_the_governing_intake_spends_no_resume(self):
        decision = route(
            an_intake(owner_present=True),
            a_request(IMPLEMENTER, HUMAN),
            a_request(IMPLEMENTER, DESIGNER),
            a_response(DESIGNER, in_response_to=3),
            an_intake(owner_present=False),
            a_request(IMPLEMENTER, HUMAN),
        )

        self.assertEqual(decision.rule, "owner-absent")

    def test_a_request_without_an_author_blocks_as_invalid(self):
        decision = route(
            an_intake(owner_present=False),
            a_slice_record("consultation-request", author=None, target=HUMAN),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "consultation-invalid")


class SliceContinuity(unittest.TestCase):
    """A split's later entries continue the plan or bounce; a later slice's review cycle is its own."""

    def test_an_entry_after_a_planned_slice_without_a_split_bounces(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertEqual(decision.next, (PRODUCT,))
        self.assertIn("declares slice 2", decision.context["errors"][0])

    def test_an_earlier_index_declared_again_bounces_at_the_gate(self):
        decision = route(
            a_planned_entry(1, 3), a_planned_entry(2, 3), a_planned_entry(1, 3)
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("slice 3 was expected", decision.context["errors"][0])

    def test_a_shrunk_count_ends_the_split_early(self):
        decision = route(
            a_planned_entry(1, 3),
            a_planned_entry(2, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        )

        self.assertEqual(decision.rule, "feature-complete")
        self.assertNotIn("slice_plan_ignored", decision.context)

    def test_a_climbing_entry_passes_the_gate(self):
        decision = route(a_planned_entry(1, 2), a_planned_entry(2, 2))

        self.assertEqual(decision.rule, "prd-approved")

    def test_an_index_above_the_count_bounces(self):
        decision = route(a_planned_entry(3, 2))

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("malformed", decision.context["errors"][0])

    def test_a_later_slices_first_review_round_is_round_one(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            *review_passes(BELOW_THE_CAP),
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            a_planned_entry(2, 2),
            a_slice_record("design-block", verdict="covered"),
            *review_pass(),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], FIRST_ROUND)

    def test_a_bounced_entry_naming_a_later_slice_opens_no_review_cycle(self):
        graded = [
            a_slice_record("build-pass"),
            *approvals(),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
        ]
        decision = route(
            a_planned_entry(1, 3),
            a_slice_record("design-block", verdict="covered"),
            *graded,
            a_planned_entry(3, 3),
            a_planned_entry(2, 3),
            a_slice_record("design-block", verdict="covered"),
            *review_passes(BELOW_THE_CAP),
            *graded,
            a_planned_entry(3, 3),
            a_slice_record("design-block", verdict="covered"),
            *review_pass(),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(decision.context["round"], FIRST_ROUND)

    def test_refactor_resume_beats_next_slice(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="refactor-first"),
            a_slice_record("prd-entry", req_id=OTHER_REQ_ID, author=DESIGNER),
            a_slice_record("design-block", req_id=OTHER_REQ_ID, verdict="covered"),
            a_slice_record("build-pass", req_id=OTHER_REQ_ID),
            *[
                a_slice_record(
                    "review-feedback",
                    req_id=OTHER_REQ_ID,
                    author=r,
                    verdict="approved",
                    findings=[],
                )
                for r in FULL_ROSTER
            ],
            a_slice_record(
                "grader-verdict", req_id=OTHER_REQ_ID, author=GRADER, verdict="skim"
            ),
        )

        self.assertEqual(decision.rule, "refactor-resume")


class SliceRevision(unittest.TestCase):
    """An index may repeat while its slice is open, never once the slice has closed."""

    def closed_slice(self, *entries, with_verdict=True):
        records = [
            *entries,
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            a_slice_record("review-plan", author=PLAN_ENGINE, roster=list(FULL_ROSTER)),
            *approvals(),
        ]
        if with_verdict:
            records.append(
                a_slice_record("grader-verdict", author=GRADER, verdict="skim")
            )
        return records

    def test_a_repeat_after_the_grader_verdict_bounces_at_the_gate(self):
        decision = route(
            *self.closed_slice(a_planned_entry(1, 2)), a_planned_entry(1, 2)
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("again after it closed", decision.context["errors"][0])

    def test_a_rejected_repeat_does_not_bind_the_correction(self):
        # Gate 1 recovers: after the bounced repeat, the next index passes.
        decision = route(
            *self.closed_slice(a_planned_entry(1, 2)),
            a_planned_entry(1, 2),
            a_planned_entry(2, 2),
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_rejected_first_index_does_not_bind_the_correction(self):
        decision = route(a_planned_entry(2, 3), a_planned_entry(1, 3))

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_repeat_after_roster_approval_without_a_plan_record_bounces(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            *approvals(),
            a_planned_entry(1, 2),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("again after it closed", decision.context["errors"][0])

    def test_a_malformed_plan_roster_does_not_crash_the_closure_read(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            a_slice_record("review-plan", author=PLAN_ENGINE, roster=[{"x": 1}]),
            *approvals(),
            a_planned_entry(1, 2),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "prd-gate-failed")

    def test_a_subset_plan_with_outstanding_dissent_keeps_the_slice_open(self):
        first, last = FULL_ROSTER[0], FULL_ROSTER[-1]
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            a_slice_record("review-plan", author=PLAN_ENGINE, roster=list(FULL_ROSTER)),
            *approvals(FULL_ROSTER[:-1]),
            dissent(last),
            a_slice_record("build-pass"),
            a_slice_record(
                "review-plan", author="review-planner", risk="low", roster=[first]
            ),
            approved(first),
            a_planned_entry(1, 2),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_a_fix_round_repeat_of_a_later_slice_keeps_its_cycle(self):
        decision = route(
            *self.closed_slice(a_planned_entry(1, 2)),
            a_planned_entry(2, 2),
            a_slice_record("design-block", verdict="covered"),
            *review_passes(BELOW_THE_CAP),
            a_planned_entry(2, 2),
            a_slice_record("design-block", verdict="covered"),
            *review_pass(),
        )

        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertIn("critical-only", " ".join(decision.context["errors"]))

    def test_a_repeat_after_roster_approval_with_grading_off_bounces(self):
        decision = route(
            *self.closed_slice(a_planned_entry(1, 2), with_verdict=False),
            a_planned_entry(1, 2),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "prd-gate-failed")
        self.assertIn("again after it closed", decision.context["errors"][0])

    def test_a_repeat_before_approval_with_grading_off_is_a_revision(self):
        decision = route(
            a_planned_entry(1, 2),
            a_slice_record("design-block", verdict="covered"),
            a_slice_record("build-pass"),
            a_slice_record("review-plan", author=PLAN_ENGINE, roster=list(FULL_ROSTER)),
            *approvals(FULL_ROSTER[:-1]),
            dissent(FULL_ROSTER[-1]),
            a_planned_entry(1, 2),
            layout=GRADING_OFF,
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_the_next_index_after_closure_passes(self):
        decision = route(
            *self.closed_slice(a_planned_entry(1, 2)), a_planned_entry(2, 2)
        )

        self.assertEqual(decision.rule, "prd-approved")


class HumanSteers(unittest.TestCase):
    """The human's recorded word redirects a run, and an expert's pushback still reaches the human."""

    def a_verdict(self):
        return a_slice_record("grader-verdict", author=GRADER, verdict="skim")

    def test_an_order_to_grade_before_any_review_reported_orders_nothing(self):
        decision = route(
            a_slice_record("build-pass"),
            an_override(GRADER),
            a_start(GRADER),
            self.a_verdict(),
        )

        self.assertEqual(decision.rule, "reviews-needed")
        self.assertEqual(decision.next, FULL_ROSTER)

    def test_the_answer_reaches_the_owner_a_gate_dispatches_later(self):
        answered = [
            *an_escalate_round((ESCALATE, DESIGN_DOC_CLARIFY)),
            a_halt("escalate-finding-halt"),
            an_answer(6),
        ]

        first = route(*answered)
        later = route(
            *answered,
            a_start(DESIGNER),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
        )

        self.assertEqual(first.rule, "process-findings")
        self.assertEqual(first.next, (DESIGNER,))
        self.assertEqual(first.context["answer_line"], 7)
        self.assertEqual(later.rule, "design-approved")
        self.assertEqual(later.context["answer_line"], 7)
        self.assertEqual(later.context["open_findings"], [A_REVIEWER])

    def test_a_cause_written_between_the_halt_and_its_answer_is_a_fresh_halt(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("design-conflict"),
            a_conflicting_design(),
            an_answer(3),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "design-conflict")

    def test_an_expert_dispatched_on_the_answer_can_still_put_a_question_to_the_human(
        self,
    ):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("design-conflict"),
            an_answer(3),
            an_override(DESIGNER),
            a_start(DESIGNER),
            a_request(author=DESIGNER, target=HUMAN, question=SOME_QUESTION),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "human-consultation")
        self.assertEqual(decision.context["requester"], DESIGNER)

    def test_a_bounced_entry_naming_another_slice_restarts_no_budget(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            *(a_start(IMPLEMENTER) for _ in range(DISPATCH_BUDGET + 1)),
            a_slice_record(
                "prd-entry", author=DESIGNER, slice_of={"index": 7, "of": 9}
            ),
        )

        self.assertEqual(decision.rule, "dispatch-budget")

    def test_a_stop_before_the_continue_does_not_ask_a_third_time(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("design-conflict"),
            an_answer(3, outcome="stop"),
            an_answer(3),
        )

        self.assertEqual(decision.rule, "halt-answered")
        self.assertEqual(decision.context["answer_line"], 5)

    def test_a_record_that_closes_no_dispatch_after_the_answer_is_no_new_state(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT),
            a_conflicting_design(),
            a_halt("design-conflict"),
            an_answer(3),
            a_slice_record("prd-autofix", author=ROOT),
        )

        self.assertEqual(decision.rule, "halt-answered")

    def test_the_answer_reaches_an_owner_that_owes_no_other_finding(self):
        decision = route(
            *an_escalate_round((ESCALATE, PRD_CLARIFY)),
            a_halt("escalate-finding-halt"),
            an_answer(6),
            a_start(PRODUCT),
            a_slice_record("prd-entry", author=PRODUCT),
        )

        self.assertEqual(decision.rule, "prd-approved")
        self.assertEqual(decision.context["answer_line"], 7)

    def test_a_build_failure_appended_after_the_finding_does_not_pass_the_halt(self):
        decision = route(
            *an_escalate_round(), a_slice_record("build-failure", retry=FIRST_RETRY)
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_a_new_entry_or_design_after_the_finding_does_not_pass_the_halt(self):
        for later in (
            a_slice_record("prd-entry", author=PRODUCT),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
        ):
            with self.subTest(later=later["type"]):
                decision = route(*an_escalate_round(), later)

                self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_a_second_finding_after_the_answered_one_in_the_same_pass_halts_again(
        self,
    ):
        decision = route(
            *an_escalate_round(),
            a_halt("escalate-finding-halt"),
            an_answer(6),
            a_start(ANOTHER_REVIEWER),
            dissent(ANOTHER_REVIEWER, [ESCALATE]),
        )

        self.assertEqual(decision.kind, "blocked")
        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_an_order_to_grade_does_not_overrule_an_unanswered_escalate_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            dissent(findings=[ESCALATE]),
            an_override(GRADER),
            a_start(GRADER),
            self.a_verdict(),
        )

        self.assertEqual(decision.rule, "escalate-finding-halt")

    def test_a_long_run_of_reopened_slice_entries_routes_in_bounded_time(self):
        pairs = [
            a_slice_record("prd-entry", author=PRODUCT, slice_of={"index": 1, "of": 2}),
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            *(
                record
                for _ in range(20)
                for record in (
                    a_slice_record("build-pass"),
                    a_slice_record(
                        "prd-entry", author=PRODUCT, slice_of={"index": 1, "of": 2}
                    ),
                )
            ),
        ]

        started = time.monotonic()
        decision = route(*pairs)

        self.assertLess(time.monotonic() - started, 5)
        self.assertIn(decision.kind, ("dispatch", "blocked", "escalate"))

    def test_a_finding_in_a_record_gate_four_bounces_waits_for_the_one_that_stands(
        self,
    ):
        unshaped = {"tag": "clarify", "location": "src/widget:1", "description": "d"}

        decision = route(*an_escalate_round((ESCALATE, unshaped)))

        self.assertEqual(decision.rule, "review-record-invalid")
        self.assertEqual(decision.next, (A_REVIEWER,))

    def test_a_finding_in_a_record_its_schema_gate_fails_does_not_halt(self):
        decision = route(
            *an_escalate_round(), gate=FakeGate(review_feedback=SOME_ERRORS)
        )

        self.assertEqual(decision.rule, "review-record-invalid")

    def test_the_finding_halts_behind_a_pending_question_to_the_human(self):
        decision = route(
            a_request(author=IMPLEMENTER, target=HUMAN, question=SOME_QUESTION),
            *an_escalate_round(),
        )

        self.assertEqual(decision.rule, "human-consultation")

    def test_the_finding_halts_behind_the_dispatch_budget(self):
        decision = route(
            *(a_start(IMPLEMENTER) for _ in range(DISPATCH_BUDGET + 1)),
            *an_escalate_round(),
        )

        self.assertEqual(decision.rule, "dispatch-budget")

    def test_an_earlier_slices_finding_does_not_halt_the_next_slice(self):
        decision = route(
            a_slice_record("prd-entry", author=PRODUCT, slice_of={"index": 1, "of": 2}),
            *an_escalate_round(verdict="approved"),
            a_slice_record("grader-verdict", author=GRADER, verdict="skim"),
            a_slice_record("prd-entry", author=PRODUCT, slice_of={"index": 2, "of": 2}),
        )

        self.assertNotIn(
            decision.rule, ("escalate-on-approved", "escalate-finding-halt")
        )

    def test_an_unanswered_finding_keeps_its_slice_open_for_a_repeated_entry(self):
        first = a_slice_record(
            "prd-entry", author=PRODUCT, slice_of={"index": 1, "of": 2}
        )

        decision = route(
            first,
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            *an_escalate_round(verdict="approved"),
            first,
            a_halt("escalate-on-approved"),
            an_answer(9),
        )

        self.assertEqual(decision.rule, "prd-approved")

    def test_an_order_to_grade_recorded_before_the_answer_does_not_close(self):
        decision = route(
            *an_escalate_round(),
            an_override(GRADER),
            a_start(GRADER),
            self.a_verdict(),
            a_halt("escalate-finding-halt"),
            an_answer(9),
        )

        self.assertEqual(decision.rule, "process-findings")

    def test_an_autofix_record_after_the_ordered_verdict_reopens_nothing(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            an_override(GRADER),
            a_start(GRADER),
            self.a_verdict(),
            a_slice_record("design-doc-autofix", author=ROOT),
        )

        self.assertEqual(decision.rule, "feature-complete")

    def test_the_answered_rounds_dispatch_names_every_reviewer_with_a_finding(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(
                r for r in FULL_ROSTER if r not in (A_REVIEWER, ANOTHER_REVIEWER)
            ),
            dissent(ANOTHER_REVIEWER, [ESCALATE], verdict="approved"),
            dissent(findings=[PRD_CLARIFY]),
            a_halt("escalate-finding-halt"),
            an_answer(6),
        )

        self.assertEqual(decision.rule, "process-findings")
        self.assertEqual(
            decision.context["reviewers"], sorted([A_REVIEWER, ANOTHER_REVIEWER])
        )

    def test_the_split_walk_decides_the_same_with_and_without_its_memo(self):
        class Forgetful(dict):
            def __setitem__(self, key, value):
                pass

        def entry(index):
            return a_slice_record(
                "prd-entry", author=PRODUCT, slice_of={"index": index, "of": 2}
            )

        tokens = (
            (entry(1),),
            (entry(2),),
            (a_slice_record("build-pass"), *approvals(FULL_ROSTER)),
            (a_slice_record("build-pass"),),
            (a_slice_record("grader-verdict", author=GRADER, verdict="skim"),),
            (a_slice_record("design-block", verdict="covered", author=DESIGNER),),
        )
        gate = FakeGate()
        walked = routing._accepted_entries

        def rederived(ctx, before):
            """Walk the accepted entries from the first line, with nothing remembered."""
            return walked(dataclasses.replace(ctx, split_walk=SplitWalk()), before)

        for shape in itertools.product(range(len(tokens)), repeat=5):
            raws = [raw for token in shape for raw in tokens[token]]
            request = RouteInput(
                [LogEntry(no, raw) for no, raw in enumerate(raws, 1)],
                None,
                NO_SCHEMAS_DIR,
                {},
                (),
            )
            ctx = route_context(request, gate)
            plain = dataclasses.replace(ctx, memo=Forgetful())

            with self.subTest(shape=shape):
                remembered = route_slice(ctx).rule
                with unittest.mock.patch.object(
                    routing, "_accepted_entries", rederived
                ):
                    self.assertEqual(remembered, route_slice(plain).rule)

    def test_a_dropped_reviewers_unshaped_finding_halts_as_recorded(self):
        unshaped = {"tag": "clarify", "location": "src/widget:1", "description": "d"}

        decision = route(
            a_slice_record("build-pass"),
            a_slice_record(
                "review-plan",
                author="review-plan-engine",
                risk="low",
                roster=[A_REVIEWER],
            ),
            dissent(A_REVIEWER, [], verdict="approved"),
            dissent(ANOTHER_REVIEWER, [ESCALATE, unshaped]),
        )

        self.assertEqual(decision.rule, "escalate-finding-halt")
        self.assertEqual(decision.context["reviewers"], [ANOTHER_REVIEWER])

    def test_a_superseding_design_opens_a_cycle_the_old_finding_does_not_halt(self):
        decision = route(
            a_slice_record("design-block", verdict="covered", author=DESIGNER),
            *an_escalate_round(),
            a_slice_record(
                "design-block",
                verdict="covered",
                author=DESIGNER,
                supersedes_record_at=1,
            ),
        )

        self.assertEqual(decision.rule, "design-approved")

    def test_an_unknown_record_after_the_ordered_verdict_reopens_nothing(self):
        decision = route(
            a_slice_record("build-pass"),
            *approvals(OTHER_REVIEWERS),
            dissent(findings=[AUTOFIX]),
            an_override(GRADER),
            a_start(GRADER),
            self.a_verdict(),
            a_slice_record("mystery", author=ROOT),
        )

        self.assertEqual(decision.rule, "feature-complete")

    def test_a_design_verdict_that_is_a_list_bounces_and_does_not_raise(self):
        decision = route(
            a_slice_record("design-block", verdict=["covered"], author=DESIGNER)
        )

        self.assertEqual(decision.rule, "design-gate-failed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
