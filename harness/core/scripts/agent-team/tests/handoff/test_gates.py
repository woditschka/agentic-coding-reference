#!/usr/bin/env python3
"""The append-time gates: the review anchor, the design sync, the responding-to pointers, the design-block coverage, the named start, the halt an answer names, the criteria bound, the owed trace."""

import unittest

from handoff import (
    DESIGNER,
    PRODUCT,
    STANDING_HALTS,
    Entry,
    changes_prd,
    design_block_uncovered,
    design_sync_missing,
    parse_record,
    responding_to_dangling,
    review_anchor_missing,
)
from handoff.gates import (
    MAX_ACCEPTANCE_CRITERIA,
    answer_names_no_halt,
    criteria_over_maximum,
    owes_coverage_trace,
    start_unnamed,
)

from tests.support import A_DESIGN_DOC, FakeRepository, a_record, entries

A_REVIEWER = "doc-reviewer"
OTHER_SLICE = "REQ-OTHER-009"
A_PRD_UPDATE = {"path": "docs/prd.md", "summary": "edge case added"}
A_DESIGN_UPDATE = {"path": "docs/system-design.md", "summary": "row added"}
LOG_LINES = 3
A_NON_STRING = 7


def a_build_pass(**fields):
    return a_record("build-pass", **fields)


def a_start(author=A_REVIEWER, **fields):
    return a_record("dispatch-start", author=author, **fields)


def a_feedback(author=A_REVIEWER, **fields):
    return parse_record(
        a_record("review-feedback", author=author, verdict="approved", **fields)
    )


def a_response(author=PRODUCT, updates=(A_PRD_UPDATE,), **fields):
    return a_record(
        "consultation-response", author=author, memory_updates=list(updates), **fields
    )


def a_design_block(**fields):
    return a_record("design-block", verdict="minor", **fields)


class ReviewAnchor(unittest.TestCase):
    def test_a_log_without_a_build_pass_has_nothing_to_anchor_to(self):
        self.assertIsNone(review_anchor_missing(entries(a_start()), a_feedback()))

    def test_a_review_with_its_start_since_the_build_pass_lands(self):
        self.assertIsNone(
            review_anchor_missing(entries(a_build_pass(), a_start()), a_feedback())
        )

    def test_a_re_review_without_its_start_is_refused_naming_the_build_pass(self):
        log = entries(a_build_pass(), a_start(), a_build_pass())

        refusal = review_anchor_missing(log, a_feedback())

        self.assertEqual(
            refusal,
            f"review-feedback by {A_REVIEWER} has no dispatch-start since the "
            f"build-pass at line {len(log)}; append a dispatch-start "
            "(handoff-append skill § Dispatch-Start) and retry",
        )

    def test_another_reviewer_s_start_does_not_anchor(self):
        log = entries(a_build_pass(), a_start("other"))

        refusal = review_anchor_missing(log, a_feedback())

        self.assertIsNotNone(refusal)
        self.assertIn(
            f"no dispatch-start since the build-pass at line {log[0].no}", refusal
        )

    def test_another_slice_is_ignored(self):
        log = entries(a_build_pass(req_id=OTHER_SLICE))

        self.assertIsNone(review_anchor_missing(log, a_feedback()))

    def test_the_author_is_sanitized_in_the_refusal(self):
        refusal = review_anchor_missing(
            entries(a_build_pass()), a_feedback(author="\x1bbad")
        )

        self.assertNotIn("\x1b", refusal)


class DesignSync(unittest.TestCase):
    def missing(self, *raws):
        return design_sync_missing(entries(*raws), parse_record(a_build_pass()))

    def test_a_prd_change_with_no_design_answer_is_refused(self):
        refusal = self.missing(a_response())

        self.assertIsNotNone(refusal)
        self.assertIn(
            "consultation-response at line 1, which changed docs/prd.md", refusal
        )

    def test_a_design_answer_after_the_prd_change_clears_it(self):
        self.assertIsNone(
            self.missing(
                a_response(), a_response(author=DESIGNER, updates=(A_DESIGN_UPDATE,))
            )
        )

    def test_a_re_triage_after_the_prd_change_clears_it(self):
        self.assertIsNone(self.missing(a_response(), a_design_block()))

    def test_a_re_triage_before_the_prd_change_does_not_clear_it(self):
        log = (a_design_block(), a_response())

        refusal = self.missing(*log)

        self.assertIn(f"consultation-response at line {len(log)}", refusal)

    def test_two_prd_changes_name_the_later_line(self):
        log = (a_response(), a_response(author=DESIGNER, updates=()), a_response())

        refusal = self.missing(*log)

        self.assertIn(f"consultation-response at line {len(log)}", refusal)

    def test_another_slice_is_skipped(self):
        self.assertIsNone(self.missing(a_response(req_id=OTHER_SLICE)))

    def test_a_requirements_answer_that_left_the_prd_alone_passes(self):
        adr = {"path": "docs/adr/2026-01-01-x.md", "summary": "non-goal ADR"}

        self.assertIsNone(
            self.missing(a_response(updates=(adr,)), a_response(updates=()))
        )


class ChangesPrd(unittest.TestCase):
    def changes(self, *paths):
        updates = [{"path": p, "summary": "s"} for p in paths]
        return changes_prd(parse_record(a_response(updates=updates)))

    def test_the_prd_path_counts(self):
        self.assertTrue(self.changes("docs/prd.md"))

    def test_a_dot_slash_prefix_is_stripped(self):
        self.assertTrue(self.changes("./docs/prd.md"))

    def test_an_anchor_into_the_prd_counts(self):
        self.assertTrue(self.changes("docs/prd.md#non-goals"))

    def test_another_spelling_of_the_prd_path_counts(self):
        for spelled in (
            "docs//prd.md",
            "docs/./prd.md",
            "docs/prd.md ",
            "Docs/PRD.md",
            "docs/x/../prd.md",
            "docs\\prd.md",
            "./docs//prd.md#non-goals",
        ):
            with self.subTest(path=spelled):
                self.assertTrue(self.changes(spelled))

    def test_a_line_a_remark_or_backticks_after_the_prd_path_still_count(self):
        for spelled in (
            "docs/prd.md:42",
            "docs/prd.md (Non-Goals)",
            "`docs/prd.md`",
        ):
            with self.subTest(path=spelled):
                self.assertTrue(self.changes(spelled))

    def test_a_sibling_file_does_not_count(self):
        self.assertFalse(self.changes("docs/prd.md.bak"))

    def test_a_non_string_path_does_not_count(self):
        self.assertFalse(self.changes(None, A_NON_STRING))


class RespondingTo(unittest.TestCase):
    def dangling(self, *targets):
        record = parse_record(a_start(responding_to=list(targets)))
        return responding_to_dangling(record, LOG_LINES)

    def test_existing_lines_and_the_zero_sentinel_pass(self):
        self.assertIsNone(self.dangling(0, 1, LOG_LINES))

    def test_a_line_beyond_the_log_is_refused_with_the_count(self):
        self.assertEqual(
            self.dangling(LOG_LINES + 1),
            f"responding_to references non-existent log line(s) [{LOG_LINES + 1}] (log has {LOG_LINES} line(s))",
        )

    def test_a_negative_line_is_refused(self):
        self.assertIn("[-1]", self.dangling(-1))

    def test_a_boolean_is_refused(self):
        self.assertIn("[True]", self.dangling(True))

    def test_a_non_integer_is_refused(self):
        self.assertIn("['1']", self.dangling("1"))

    def test_a_bad_value_is_sanitized_in_the_message(self):
        refusal = self.dangling("\x1b[31m9")

        self.assertIn("non-existent log line(s)", refusal)
        self.assertNotIn("\x1b", refusal)

    def test_a_non_list_reads_as_nothing_to_check(self):
        record = parse_record(a_start(responding_to="5"))

        self.assertIsNone(responding_to_dangling(record, LOG_LINES))


class DesignBlockCoverage(unittest.TestCase):
    def refusal(self, repository, **paths):
        log = entries(a_record("prd-entry"))
        raw = a_design_block(**paths)
        candidate = Entry(len(log) + 1, raw, parse_record(raw))
        return design_block_uncovered(log, candidate, repository)

    def test_an_unlisted_dirty_design_doc_is_refused_by_name(self):
        refusal = self.refusal(
            FakeRepository(dirty=(A_DESIGN_DOC,)), primary_paths=["src/x.py"]
        )

        self.assertIsNotNone(refusal)
        self.assertIn(f"covering record: {A_DESIGN_DOC}", refusal)

    def test_a_listed_dirty_design_doc_passes(self):
        refusal = self.refusal(
            FakeRepository(dirty=(A_DESIGN_DOC,)), supporting_paths=[A_DESIGN_DOC]
        )

        self.assertIsNone(refusal)

    def test_a_clean_tree_passes(self):
        self.assertIsNone(self.refusal(FakeRepository()))

    def test_an_unreadable_repository_leaves_the_gate_open_for_the_audit(self):
        self.assertIsNone(self.refusal(FakeRepository(repo_state=None)))

    def test_the_named_path_is_sanitized(self):
        refusal = self.refusal(FakeRepository(dirty=("docs/adr/\x1bx.md",)))

        self.assertNotIn("\x1b", refusal)


def a_decision(**fields):
    base = {"author": "route-engine", "decision": "dispatch", "rule": "prd-approved"}
    return a_record("route-decision", **{**base, **fields})


def a_start_by(author):
    return parse_record(a_record("dispatch-start", author=author, responding_to=[0]))


class NamedStart(unittest.TestCase):
    """Once a slice records its routing decisions, an agent starts only when the latest one names it."""

    def test_a_slice_with_no_recorded_decision_is_ungated(self):
        log = entries(a_record("prd-entry"))

        self.assertIsNone(start_unnamed(log, a_start_by(DESIGNER)))

    def test_a_named_agent_starts(self):
        log = entries(a_decision(next=[DESIGNER]))

        self.assertIsNone(start_unnamed(log, a_start_by(DESIGNER)))

    def test_an_agent_the_decision_does_not_name_is_refused(self):
        log = entries(a_decision(next=[DESIGNER]))

        refusal = start_unnamed(log, a_start_by(PRODUCT))

        self.assertIn("is not named by the routing decision at line 1", refusal)
        self.assertIn("names system-design-expert", refusal)

    def test_the_refusal_ends_the_dispatch_and_sends_the_agent_to_root(self):
        log = entries(a_decision(next=[DESIGNER]))

        refusal = start_unnamed(log, a_start_by(PRODUCT))

        self.assertIn("This dispatch ends here", refusal)
        self.assertIn("report this refusal to root", refusal)
        self.assertIn("Root alone runs `route --record` and `route-override`", refusal)

    def test_only_the_latest_decision_counts(self):
        log = entries(a_decision(next=[PRODUCT]), a_decision(next=[DESIGNER]))

        self.assertIsNotNone(start_unnamed(log, a_start_by(PRODUCT)))

    def test_a_halt_names_no_agent(self):
        log = entries(a_decision(decision="blocked", rule="design-conflict"))

        self.assertIn("names no agent", start_unnamed(log, a_start_by(DESIGNER)))

    def test_a_halt_that_carries_agent_names_still_lets_none_start(self):
        log = entries(
            a_decision(decision="blocked", rule="design-conflict", next=[DESIGNER])
        )

        self.assertIn(
            "is not named by the routing decision at line 1",
            start_unnamed(log, a_start_by(DESIGNER)),
        )

    def test_a_judgment_that_carries_agent_names_still_lets_none_start(self):
        log = entries(
            a_decision(decision="escalate", rule="refactor-first", next=[DESIGNER])
        )

        self.assertIsNotNone(start_unnamed(log, a_start_by(DESIGNER)))

    def test_the_routine_variant_starts_as_the_implementer(self):
        log = entries(a_decision(next=["feature-implementer-routine"]))

        self.assertIsNone(start_unnamed(log, a_start_by("feature-implementer")))

    def test_another_slices_decision_is_ignored(self):
        log = entries(a_decision(next=[DESIGNER], req_id=OTHER_SLICE))

        self.assertIsNone(start_unnamed(log, a_start_by(PRODUCT)))

    def test_an_override_names_its_agent(self):
        log = entries(
            a_decision(decision="blocked", rule="review-non-convergence"),
            a_decision(author="root", rule="override", next=[DESIGNER], reason="r"),
        )

        self.assertIsNone(start_unnamed(log, a_start_by(DESIGNER)))


def a_halt(rule="design-conflict", **fields):
    return a_decision(decision="blocked", rule=rule, **fields)


def an_answer_to(line, outcome="continue", **fields):
    base = {"author": "human", "halt_line": line, "outcome": outcome, "decision": "go"}
    return a_record("human-decision", **{**base, **fields})


def refusal_of(log, answer):
    return answer_names_no_halt(entries(*log), parse_record(answer))


class HaltAnswer(unittest.TestCase):
    """A human-decision lands only when it names an unanswered recorded halt of its slice."""

    HALT_LINE = 2
    LOG = (a_record("prd-entry"), a_halt())

    def test_an_answer_naming_an_unanswered_halt_lands(self):
        for outcome in ("continue", "stop"):
            with self.subTest(outcome=outcome):
                answer = an_answer_to(self.HALT_LINE, outcome)

                self.assertIsNone(refusal_of(self.LOG, answer))

    def test_a_halt_of_each_standing_rule_can_be_answered(self):
        for rule in sorted(STANDING_HALTS):
            with self.subTest(rule=rule):
                log = (a_record("prd-entry"), a_halt(rule))

                self.assertIsNone(refusal_of(log, an_answer_to(self.HALT_LINE)))

    def test_an_answer_naming_an_agent_record_is_refused(self):
        refusal = refusal_of(self.LOG, an_answer_to(1))

        self.assertIn("halt_line 1 names no recorded halt of", refusal)
        self.assertIn("context.halt_line", refusal)

    def test_an_answer_naming_a_line_beyond_the_log_is_refused(self):
        refusal = refusal_of(self.LOG, an_answer_to(LOG_LINES + 1))

        self.assertIn("names no recorded halt", refusal)

    def test_an_answer_naming_a_recorded_dispatch_is_refused(self):
        log = (a_record("prd-entry"), a_decision(next=[DESIGNER]))

        refusal = refusal_of(log, an_answer_to(self.HALT_LINE))

        self.assertIn("names no recorded halt", refusal)

    def test_an_answer_naming_a_recorded_judgment_of_a_standing_rule_is_refused(self):
        log = (
            a_record("prd-entry"),
            a_decision(decision="escalate", rule="design-conflict"),
        )

        refusal = refusal_of(log, an_answer_to(self.HALT_LINE))

        self.assertIn("names no recorded halt", refusal)

    def test_an_answer_naming_a_halt_that_does_not_stand_is_refused(self):
        for rule in ("feature-complete", "human-consultation", "halt-answered"):
            with self.subTest(rule=rule):
                log = (a_record("prd-entry"), a_halt(rule))

                refusal = refusal_of(log, an_answer_to(self.HALT_LINE))

                self.assertIn("names no recorded halt", refusal)

    def test_an_answer_naming_another_slices_halt_is_refused(self):
        answer = an_answer_to(self.HALT_LINE, req_id=OTHER_SLICE)

        refusal = refusal_of(self.LOG, answer)

        self.assertIn(f"names no recorded halt of {OTHER_SLICE}", refusal)

    def test_an_answer_without_a_line_is_refused(self):
        for line in (None, True, "2"):
            with self.subTest(line=line):
                refusal = refusal_of(self.LOG, an_answer_to(line))

                self.assertIn("names no recorded halt", refusal)

    def test_a_second_answer_to_a_halt_already_let_continue_is_refused(self):
        log = (*self.LOG, an_answer_to(self.HALT_LINE))

        refusal = refusal_of(log, an_answer_to(self.HALT_LINE))

        self.assertEqual(refusal, "the halt at line 2 already has its answer")

    def test_a_halt_the_human_stopped_on_can_still_be_let_continue(self):
        log = (*self.LOG, an_answer_to(self.HALT_LINE, "stop"))

        self.assertIsNone(refusal_of(log, an_answer_to(self.HALT_LINE)))

    def test_an_answered_halt_does_not_close_a_later_one(self):
        log = (*self.LOG, an_answer_to(self.HALT_LINE), a_halt("reviewer-stalled"))

        self.assertIsNone(refusal_of(log, an_answer_to(len(log))))

    def test_the_named_line_is_sanitized(self):
        answer = an_answer_to(self.HALT_LINE, req_id="REQ-\x1bX-001")

        self.assertNotIn("\x1b", refusal_of(self.LOG, answer))


def a_prd_entry(criteria=1, **fields):
    return a_record(
        "prd-entry",
        acceptance_criteria=[f"criterion {n}" for n in range(1, criteria + 1)],
        **fields,
    )


class CriteriaBound(unittest.TestCase):
    def test_a_prd_entry_at_the_maximum_lands(self):
        record = parse_record(a_prd_entry(MAX_ACCEPTANCE_CRITERIA))

        self.assertIsNone(criteria_over_maximum(record))

    def test_a_prd_entry_over_the_maximum_is_refused_naming_the_split(self):
        over = MAX_ACCEPTANCE_CRITERIA + 1

        refusal = criteria_over_maximum(parse_record(a_prd_entry(over)))

        self.assertEqual(
            refusal,
            f"prd-entry carries {over} acceptance criteria; a slice carries at most "
            f"{MAX_ACCEPTANCE_CRITERIA} — split the requirement into slices "
            "(prd-authoring skill § Slice-Sizing Rule) and append the first",
        )


class OwedTrace(unittest.TestCase):
    def test_a_build_pass_of_a_slice_with_a_prd_entry_owes_a_trace(self):
        log = entries(a_prd_entry())

        self.assertTrue(owes_coverage_trace(log, parse_record(a_build_pass())))

    def test_a_slice_without_a_prd_entry_owes_none(self):
        log = entries(a_prd_entry(req_id=OTHER_SLICE))

        self.assertFalse(owes_coverage_trace(log, parse_record(a_build_pass())))


if __name__ == "__main__":
    unittest.main()
