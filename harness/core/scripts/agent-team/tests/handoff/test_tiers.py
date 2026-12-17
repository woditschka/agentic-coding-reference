#!/usr/bin/env python3
"""The tier ladder: the tier the next implementer dispatch runs, and the tier each window ran."""

import unittest

from handoff import (
    ALL_AUTOFIX_REASON,
    DESIGNER,
    IMPLEMENTER,
    MIXED_REASON,
    RETIRED_REASON,
    ROUTINE_IMPLEMENTER,
    ROUTINE_INITIAL_REASON,
    UNRATED_REASON,
    TierChoice,
    implementer_tier,
    window_tiers,
)

from tests.support import a_record, entries

REVIEWER = "code-quality-reviewer"
TRIAGE_LINE = 1
A_CODE_AUTOFIX = {
    "tag": "autofix",
    "location": "src/widget.py:1",
    "description": "d",
    "severity": "minor",
}
A_DOC_AUTOFIX = {**A_CODE_AUTOFIX, "location": "docs/prd.md:3"}
A_CODE_BLOCKER = {**A_CODE_AUTOFIX, "tag": "blocked"}
AN_ESCALATION = {**A_CODE_AUTOFIX, "tag": "escalate"}
A_CHECKPOINT = {**A_CODE_AUTOFIX, "tag": "truncation"}


def a_rated_design(effort="routine", **fields):
    return a_record(
        "design-block", verdict="covered", implementation_effort=effort, **fields
    )


def an_involved_design(**fields):
    return a_rated_design("involved", **fields)


def an_unrated_design(**fields):
    return a_record("design-block", verdict="covered", **fields)


def an_implementer_start():
    return a_record("dispatch-start", author=IMPLEMENTER)


def a_build_pass():
    return a_record("build-pass")


def a_build_failure():
    return a_record("build-failure")


def a_dissent(*findings):
    return a_record(
        "review-feedback",
        author=REVIEWER,
        verdict="changes_requested",
        findings=list(findings),
    )


def an_approval(*findings):
    return a_record(
        "review-feedback", author=REVIEWER, verdict="approved", findings=list(findings)
    )


def tier_of(*raws):
    return implementer_tier(entries(*raws))


class ImplementerTier(unittest.TestCase):
    def test_no_records_is_unrated(self):
        self.assertEqual(tier_of(), TierChoice(IMPLEMENTER, UNRATED_REASON))

    def test_an_unrated_design_never_activates_the_ladder(self):
        log = (
            an_unrated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, UNRATED_REASON))

    def test_a_routine_rated_first_dispatch_runs_the_routine_variant(self):
        self.assertEqual(
            tier_of(a_rated_design("routine")),
            TierChoice(ROUTINE_IMPLEMENTER, ROUTINE_INITIAL_REASON),
        )

    def test_an_involved_rated_first_dispatch_runs_the_base(self):
        self.assertEqual(
            tier_of(an_involved_design()), TierChoice(IMPLEMENTER, "initial")
        )

    def test_a_reviewed_pass_without_dissent_names_its_state(self):
        log = (a_rated_design(), an_implementer_start(), a_build_pass(), an_approval())

        self.assertEqual(
            tier_of(*log), TierChoice(IMPLEMENTER, "no-substantive-dissent")
        )

    def test_a_truncation_only_dissent_is_not_a_fix_round(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CHECKPOINT),
        )

        self.assertEqual(
            tier_of(*log), TierChoice(IMPLEMENTER, "no-substantive-dissent")
        )

    def test_a_prose_design_fix_leaves_the_round_as_it_was_in_either_order(self):
        # An involved slice, a mixed first round, then an all-autofix second
        # round whose design fix lands before or after the build.
        before = [
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            an_implementer_start(),
        ]
        after = [a_dissent(A_CODE_AUTOFIX)]

        design_first = tier_of(*before, an_unrated_design(), a_build_pass(), *after)
        build_first = tier_of(*before, a_build_pass(), an_unrated_design(), *after)

        self.assertEqual(design_first, build_first)

    def test_a_second_triage_before_the_first_build_corrects_the_rating(self):
        choice = tier_of(
            a_record("prd-entry"),
            a_rated_design("routine"),
            a_record("dispatch-start", author=DESIGNER),
            an_involved_design(),
        )

        self.assertEqual(choice, TierChoice(IMPLEMENTER, "initial"))

    def test_a_second_triage_on_the_bug_fix_shortcut_corrects_the_rating(self):
        choice = tier_of(a_rated_design("routine"), an_involved_design())

        self.assertEqual(choice, TierChoice(IMPLEMENTER, "initial"))

    def test_a_rating_added_before_the_first_build_activates_the_ladder(self):
        involved = tier_of(an_unrated_design(), an_involved_design())
        routine = tier_of(an_unrated_design(), a_rated_design("routine"))

        self.assertEqual(involved, TierChoice(IMPLEMENTER, "initial"))
        self.assertEqual(
            routine, TierChoice(ROUTINE_IMPLEMENTER, ROUTINE_INITIAL_REASON)
        )

    def test_a_rating_dropped_before_the_first_build_reads_as_involved(self):
        choice = tier_of(a_rated_design("routine"), an_unrated_design())

        self.assertEqual(choice, TierChoice(IMPLEMENTER, "initial"))

    def test_a_prose_design_fix_in_a_review_round_keeps_the_rounds_rating(self):
        choice = tier_of(
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            a_rated_design("routine"),
        )

        self.assertEqual(choice, TierChoice(ROUTINE_IMPLEMENTER, ALL_AUTOFIX_REASON))

    def test_a_prose_design_fix_after_a_failed_fix_build_keeps_the_recovery(self):
        choice = tier_of(
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            an_implementer_start(),
            a_build_failure(),
            a_rated_design("routine"),
        )

        self.assertEqual(choice, TierChoice(IMPLEMENTER, "recovery"))

    def test_a_design_block_after_a_new_entry_is_a_fresh_triage(self):
        choice = tier_of(
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            a_record("prd-entry"),
            a_rated_design("routine"),
        )

        self.assertEqual(choice.reason, "initial:rated-routine")

    def test_a_build_failure_reads_as_recovery(self):
        log = (an_involved_design(), an_implementer_start(), a_build_failure())

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, "recovery"))

    def test_a_build_failure_in_a_routine_initial_window_retires_routine(self):
        log = (a_rated_design(), an_implementer_start(), a_build_failure())

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_an_all_autofix_round_runs_the_routine_variant(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX, A_DOC_AUTOFIX),
        )

        self.assertEqual(
            tier_of(*log), TierChoice(ROUTINE_IMPLEMENTER, ALL_AUTOFIX_REASON)
        )

    def test_a_round_with_a_code_blocker_is_mixed(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, MIXED_REASON))

    def test_an_escalate_finding_forces_the_base_even_on_an_approval(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            an_approval(AN_ESCALATION),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, MIXED_REASON))

    def test_a_dissent_without_findings_is_mixed(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, MIXED_REASON))

    def test_a_record_that_lost_findings_in_the_lift_is_mixed(self):
        dissent = a_dissent(A_CODE_AUTOFIX)
        dissent["findings"].append("not an object")
        log = (an_involved_design(), an_implementer_start(), a_build_pass(), dissent)

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, MIXED_REASON))

    def test_a_dissent_after_a_routine_window_retires_routine(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_an_all_autofix_round_after_a_routine_initial_runs_the_variant(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(
            tier_of(*log), TierChoice(ROUTINE_IMPLEMENTER, ALL_AUTOFIX_REASON)
        )

    def test_a_mixed_round_after_a_routine_initial_retires_routine(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_routine_initial_is_judged_on_the_whole_review_pass(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_approval(AN_ESCALATION),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_dissent_after_the_routine_fix_of_a_routine_initial_retires(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_retirement_outranks_the_routine_initial_rule(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_failure(),
            a_rated_design("routine", supersedes_record_at=TRIAGE_LINE),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_build_failure_in_a_routine_window_retires_routine(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
            a_build_failure(),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_failure_in_an_unattributed_window_retires_routine(self):
        log = (a_rated_design(), a_build_failure())

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_dissent_after_an_unattributed_window_retires_routine(self):
        log = (a_rated_design(), a_build_pass(), a_dissent(A_CODE_AUTOFIX))

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_retirement_survives_a_re_triage(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
            a_build_failure(),
            a_rated_design(supersedes_record_at=TRIAGE_LINE),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))

    def test_a_re_triage_resets_the_mode_to_fresh(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            an_involved_design(supersedes_record_at=TRIAGE_LINE),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, "initial"))

    def test_a_re_triage_re_reads_the_rating(self):
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            a_rated_design("routine", supersedes_record_at=TRIAGE_LINE),
        )

        self.assertEqual(
            tier_of(*log), TierChoice(ROUTINE_IMPLEMENTER, ROUTINE_INITIAL_REASON)
        )

    def test_an_unrated_re_triage_reads_as_involved(self):
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            an_approval(),
            an_unrated_design(supersedes_record_at=TRIAGE_LINE),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, "initial"))

    def test_only_implementer_starts_open_a_window(self):
        log = (
            a_rated_design(),
            a_record("dispatch-start", author=REVIEWER),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
        )

        self.assertEqual(tier_of(*log), TierChoice(IMPLEMENTER, RETIRED_REASON))


class WindowTiers(unittest.TestCase):
    def test_each_first_start_of_a_window_is_mapped_to_its_predicted_tier(self):
        first_start, second_start = 2, 5
        log = (
            an_involved_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
            an_implementer_start(),
            a_build_pass(),
        )

        self.assertEqual(
            window_tiers(entries(*log)),
            {first_start: IMPLEMENTER, second_start: ROUTINE_IMPLEMENTER},
        )

    def test_a_routine_initial_and_its_all_autofix_fix_both_map_routine(self):
        first_start, second_start = 2, 5
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
        )

        self.assertEqual(
            window_tiers(entries(*log)),
            {first_start: ROUTINE_IMPLEMENTER, second_start: ROUTINE_IMPLEMENTER},
        )

    def test_a_mixed_round_after_a_routine_initial_maps_the_fix_to_the_base(self):
        first_start, second_start = 2, 5
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_BLOCKER),
            an_implementer_start(),
        )

        self.assertEqual(
            window_tiers(entries(*log)),
            {first_start: ROUTINE_IMPLEMENTER, second_start: IMPLEMENTER},
        )

    def test_a_retired_re_triage_maps_the_next_window_to_the_base(self):
        first_start, second_start = 2, 5
        log = (
            a_rated_design(),
            an_implementer_start(),
            a_build_failure(),
            a_rated_design("routine", supersedes_record_at=TRIAGE_LINE),
            an_implementer_start(),
        )

        self.assertEqual(
            window_tiers(entries(*log)),
            {first_start: ROUTINE_IMPLEMENTER, second_start: IMPLEMENTER},
        )

    def test_an_unrated_slice_maps_every_window_to_the_base(self):
        first_start, second_start = 2, 5
        log = (
            an_unrated_design(),
            an_implementer_start(),
            a_build_pass(),
            a_dissent(A_CODE_AUTOFIX),
            an_implementer_start(),
        )

        self.assertEqual(
            window_tiers(entries(*log)),
            {first_start: IMPLEMENTER, second_start: IMPLEMENTER},
        )

    def test_no_starts_map_nothing(self):
        self.assertEqual(window_tiers(entries(a_rated_design())), {})


if __name__ == "__main__":
    unittest.main()
