"""The slice's test-coverage map over the shipped PRD form."""

import os
import tempfile
import unittest
from pathlib import Path

from grading.coverage import (
    Contract,
    Sources,
    TraceItem,
    contract_from,
    coverage_map,
    done_when_bullets,
    edge_cases_for,
    render,
    trace_gaps,
)

SOME_REQ_ID = "REQ-OWN-001"
ANOTHER_REQ_ID = "REQ-OWN-002"
A_REQ_ID_WITHOUT_EDGE_CASES = "REQ-VIS-001"
AN_UNLISTED_REQ_ID = "REQ-PET-001"
OWNER_GROUP = "Owner records"
OWNER_EDGE_CASE_NUMBERS = [1, 2]
A_PRESENT_TEST = "theListingShouldShowPageOne"
A_MISSING_TEST = "theListingShouldRefuseAMissingOwner"
A_TITLED_TEST = "shows page one below the first page"
TEST_GLOBS = ["**/*_test.txt"]
A_CRITERION = "A listing below its first page shows page one."
ANOTHER_CRITERION = "A missing record is refused."
CRITERIA = (A_CRITERION, ANOTHER_CRITERION)
A_REASON = "the import path ships in the next slice"
A_BUILD_PASS_LINE = 7
A_NUMBER_NO_OBLIGATION_CARRIES = 9
A_NON_LIST = "shouldAddTwo"


def a_legacy_contract(*names):
    return Contract(criteria=CRITERIA, declared=names)


def a_traced_contract(*items):
    return Contract(criteria=CRITERIA, trace=items, trace_line=A_BUILD_PASS_LINE)


def a_complete_trace():
    return (
        TraceItem(criterion=1, tests=(A_PRESENT_TEST,)),
        TraceItem(criterion=2, tests=(A_PRESENT_TEST,)),
        TraceItem(edge_case=1, tests=(A_PRESENT_TEST,)),
        TraceItem(edge_case=2, reason=A_REASON),
    )


# The shipped PRD form: backticked ids in the Done-when list, a bold
# "Edge cases:" label, capability groups under ### headings.
PRD = f"""## Requirements

Owners `[{SOME_REQ_ID}]` are the first capability; edge cases are listed per group.

### {OWNER_GROUP}

<a id="{SOME_REQ_ID.lower()}"></a>
Owners are listed `[{SOME_REQ_ID}]` and edited `[{ANOTHER_REQ_ID}]`.

**Done when:**
- `[{SOME_REQ_ID}]` given a page below the first, when the listing renders, then it shows page one.
- `[{ANOTHER_REQ_ID}]` given an edit, when saved, then the record updates.

**Edge cases:**
1. A search whose text is entirely spaces behaves as an empty search.
2. A request for an owner that does not exist is refused.

**Notes:**
1. This numbered list is not an edge case.

### Visits

Visits are booked `[{A_REQ_ID_WITHOUT_EDGE_CASES}]`.

## Open Questions

1. Not an edge case either.
"""


class CoverageMap(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "prd.md").write_text(PRD, encoding="utf-8")
        (self.root / "src" / "test").mkdir(parents=True)

    def _test_file(self, name, body):
        (self.root / "src" / "test" / name).write_text(body, encoding="utf-8")

    def test_done_when_bullets_match_the_shipped_backticked_form(self):
        self.assertEqual(
            done_when_bullets(PRD, SOME_REQ_ID),
            [
                "given a page below the first, when the listing renders, then it shows page one."
            ],
        )
        self.assertEqual(
            done_when_bullets("- **[REQ-X-001]** bold form", "REQ-X-001"), ["bold form"]
        )
        self.assertEqual(done_when_bullets(PRD, A_REQ_ID_WITHOUT_EDGE_CASES), [])

    def test_edge_cases_come_from_the_anchored_group_and_stop_at_the_next_label(self):
        # The preamble mentions the id too; the anchored ### section wins.
        group, cases = edge_cases_for(PRD, SOME_REQ_ID)
        self.assertEqual(group, OWNER_GROUP)
        self.assertEqual([n for n, _ in cases], OWNER_EDGE_CASE_NUMBERS)
        self.assertEqual(edge_cases_for(PRD, ANOTHER_REQ_ID)[0], OWNER_GROUP)
        self.assertEqual(
            edge_cases_for(PRD, A_REQ_ID_WITHOUT_EDGE_CASES), ("Visits", [])
        )
        self.assertEqual(edge_cases_for(PRD, AN_UNLISTED_REQ_ID), (None, []))

    def test_a_prose_mention_of_edge_cases_opens_no_list(self):
        prd = "### G\n`[REQ-G-001]`\nEdge cases are handled by the service.\n\n**Steps:**\n1. one\n"
        self.assertEqual(edge_cases_for(prd, "REQ-G-001"), ("G", []))

    def test_a_prd_entry_naming_tests_with_no_trace_keeps_the_declared_rendering(self):
        self._test_file("owner_test.txt", f"{A_PRESENT_TEST}()\n")
        declared = [A_PRESENT_TEST, A_MISSING_TEST]
        cm = coverage_map(
            SOME_REQ_ID, Sources(self.root, TEST_GLOBS), a_legacy_contract(*declared)
        )
        self.assertEqual(
            cm.declared,
            ((A_PRESENT_TEST, ("src/test/owner_test.txt",)), (A_MISSING_TEST, ())),
        )
        self.assertEqual(
            [case.number for case in cm.edge_cases], OWNER_EDGE_CASE_NUMBERS
        )
        self.assertEqual(len(cm.done_when), 1)
        text = render(cm)
        self.assertIn(f"Done-when bullets ({len(cm.done_when)})", text)
        self.assertIn(f"Declared tests: 1 of {len(declared)} present", text)
        self.assertIn(
            f"Edge cases of {OWNER_GROUP} ({len(OWNER_EDGE_CASE_NUMBERS)})"
            " — each needs a test or a walk note",
            text,
        )
        self.assertIn(f"✗ {A_MISSING_TEST}", text)

    def test_skip_dirs_apply_to_the_relative_path_only(self):
        # A checkout under a directory named `build` still maps its tests.
        root = self.root / "build" / "proj"
        (root / "docs").mkdir(parents=True)
        (root / "docs" / "prd.md").write_text(PRD, encoding="utf-8")
        (root / "t").mkdir()
        (root / "t" / "a_test.txt").write_text("aTest()\n", encoding="utf-8")
        (root / "target").mkdir()
        (root / "target" / "b_test.txt").write_text("aTest()\n", encoding="utf-8")
        cm = coverage_map(
            SOME_REQ_ID, Sources(root, TEST_GLOBS), a_legacy_contract("aTest")
        )
        self.assertEqual(cm.declared, (("aTest", ("t/a_test.txt",)),))

    def test_missing_inputs_map_with_notes_never_an_error(self):
        (self.root / "docs" / "prd.md").unlink()
        missing_inputs = ("is absent", "no prd-entry", "no test files")
        cm = coverage_map(SOME_REQ_ID, Sources(self.root, TEST_GLOBS), None)
        self.assertEqual((cm.done_when, cm.edge_cases, cm.criteria), ((), (), None))
        self.assertEqual(len(cm.notes), len(missing_inputs))
        for missing in missing_inputs:
            with self.subTest(missing):
                self.assertTrue(any(missing in note for note in cm.notes))
        self.assertIn("Acceptance criteria: none on record", render(cm))

    def test_an_unreadable_test_file_lands_in_the_notes(self):
        if os.geteuid() == 0:
            self.skipTest("root reads everything")
        self._test_file("locked_test.txt", "aTest()\n")
        locked = self.root / "src" / "test" / "locked_test.txt"
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o644)
        cm = coverage_map(
            SOME_REQ_ID, Sources(self.root, TEST_GLOBS), a_legacy_contract("aTest")
        )
        self.assertTrue(any("unreadable" in n for n in cm.notes))
        self.assertEqual(cm.declared, (("aTest", ()),))

    def test_render_strips_control_characters(self):
        cm = coverage_map(
            SOME_REQ_ID,
            Sources(self.root, TEST_GLOBS),
            a_legacy_contract("a\x1b[31mTest"),
        )
        self.assertNotIn("\x1b", render(cm))

    def test_before_a_build_pass_the_map_lists_what_the_slice_owes(self):
        cm = coverage_map(
            SOME_REQ_ID, Sources(self.root, TEST_GLOBS), Contract(criteria=CRITERIA)
        )

        text = render(cm)

        self.assertIn(
            f"Acceptance criteria ({len(CRITERIA)}) — no build-pass trace on record",
            text,
        )
        self.assertIn(f"1. {A_CRITERION}", text)
        self.assertIn(f"2. {ANOTHER_CRITERION}", text)
        owed = len(CRITERIA) + len(OWNER_EDGE_CASE_NUMBERS)
        self.assertEqual(text.count("owed"), owed)
        self.assertNotIn("Declared tests", text)

    def test_the_map_lists_each_criterion_with_its_traced_tests_and_marks_the_rest_owed(
        self,
    ):
        self._test_file("owner_test.txt", f"{A_PRESENT_TEST}()\n")
        trace = (
            TraceItem(criterion=1, tests=(A_PRESENT_TEST, A_MISSING_TEST)),
            TraceItem(edge_case=2, reason=A_REASON),
        )

        text = render(
            coverage_map(
                SOME_REQ_ID, Sources(self.root, TEST_GLOBS), a_traced_contract(*trace)
            )
        )

        self.assertIn(f"trace of the build-pass at line {A_BUILD_PASS_LINE}", text)
        self.assertIn(f"✔ {A_PRESENT_TEST}  (src/test/owner_test.txt)", text)
        self.assertIn(f"✗ {A_MISSING_TEST} — not defined in the test tree", text)
        self.assertIn(f"outside the slice: {A_REASON}", text)
        self.assertIn("owed — neither tests nor a reason", text)

    def test_declared_names_stay_listed_beside_a_trace(self):
        contract = Contract(
            criteria=CRITERIA,
            declared=(A_MISSING_TEST,),
            trace=a_complete_trace(),
        )

        text = render(
            coverage_map(SOME_REQ_ID, Sources(self.root, TEST_GLOBS), contract)
        )

        self.assertIn(f"Acceptance criteria ({len(CRITERIA)})", text)
        self.assertIn("Declared tests: 0 of 1 present", text)
        self.assertIn(f"✗ {A_MISSING_TEST}", text)

    def test_a_criterion_carried_by_a_reason_renders_as_having_no_test(self):
        trace = (TraceItem(criterion=1, reason=A_REASON),)

        text = render(
            coverage_map(
                SOME_REQ_ID, Sources(self.root, TEST_GLOBS), a_traced_contract(*trace)
            )
        )

        self.assertIn(f"no test: {A_REASON}", text)

    def test_a_file_outside_the_test_globs_is_never_read(self):
        if os.geteuid() == 0:
            self.skipTest("root reads everything")
        locked = self.root / "src" / "locked.txt"
        locked.write_text("aTest()\n", encoding="utf-8")
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o644)

        cm = coverage_map(
            SOME_REQ_ID, Sources(self.root, TEST_GLOBS), a_legacy_contract("aTest")
        )

        self.assertFalse(any("unreadable" in note for note in cm.notes))

    def test_a_listing_bounds_the_files_looked_at(self):
        self._test_file("kept_test.txt", "aTest()\n")
        self._test_file("unlisted_test.txt", "aTest()\n")
        sources = Sources(
            self.root, TEST_GLOBS, listing=lambda _: ["src/test/kept_test.txt"]
        )

        cm = coverage_map(SOME_REQ_ID, sources, a_legacy_contract("aTest"))

        self.assertEqual(cm.declared, (("aTest", ("src/test/kept_test.txt",)),))

    def test_a_group_labelled_for_edge_cases_with_no_readable_case_is_noted(self):
        prd = PRD.replace("1. A search", "- A search").replace(
            "2. A request", "- A request"
        )
        (self.root / "docs" / "prd.md").write_text(prd, encoding="utf-8")

        cm = coverage_map(SOME_REQ_ID, Sources(self.root, TEST_GLOBS), None)

        self.assertEqual(cm.edge_cases, ())
        self.assertTrue(
            any("no numbered case could be read" in note for note in cm.notes)
        )


class EdgeCaseForms(unittest.TestCase):
    """The PRD forms a group's numbered edge cases are read from."""

    def cases(self, body):
        return edge_cases_for(f"### G\n`[REQ-G-001]`\n\n{body}", "REQ-G-001")[1]

    def test_a_wrapped_case_keeps_its_continuation_and_the_cases_after_it(self):
        body = "**Edge cases:**\n1. first case\n   wrapped onto a second line\n2. second case\n"

        self.assertEqual(
            self.cases(body),
            [(1, "first case wrapped onto a second line"), (2, "second case")],
        )

    def test_an_unindented_line_after_a_blank_line_closes_the_list(self):
        body = "**Edge cases:**\n1. first case\n\nA closing paragraph.\n2. not a case\n"

        self.assertEqual(self.cases(body), [(1, "first case")])

    def test_a_label_with_a_parenthetical_opens_the_list(self):
        body = "**Edge cases (numbered):**\n1. first case\n"

        self.assertEqual(self.cases(body), [(1, "first case")])

    def test_a_heading_inside_the_group_opens_the_list(self):
        body = "#### Edge cases\n\n1. first case\n"

        self.assertEqual(self.cases(body), [(1, "first case")])

    def test_a_heading_that_splits_the_group_still_gives_its_cases(self):
        prd = "## G\n`[REQ-G-001]`\n\n### Edge cases\n\n1. first case\n\n## H\n"

        self.assertEqual(edge_cases_for(prd, "REQ-G-001"), ("G", [(1, "first case")]))


class CoverageTrace(unittest.TestCase):
    """The gaps a build-pass trace leaves against what the slice owes."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "project"
        (self.root / "docs").mkdir(parents=True)
        (self.root / "docs" / "prd.md").write_text(PRD, encoding="utf-8")
        (self.root / "src" / "test").mkdir(parents=True)
        (self.root / "src" / "test" / "owner_test.txt").write_text(
            f"{A_PRESENT_TEST}()\n", encoding="utf-8"
        )

    def gaps(self, contract, sources=None):
        sources = sources or Sources(self.root, TEST_GLOBS)
        return trace_gaps(coverage_map(SOME_REQ_ID, sources, contract))

    def test_a_trace_covering_every_criterion_and_edge_case_leaves_no_gap(self):
        self.assertEqual(self.gaps(a_traced_contract(*a_complete_trace())), [])

    def test_a_slice_without_a_prd_entry_owes_nothing(self):
        self.assertEqual(self.gaps(None), [])

    def test_a_build_pass_without_a_trace_is_refused_as_a_whole(self):
        gaps = self.gaps(Contract(criteria=CRITERIA))

        self.assertEqual(len(gaps), 1)
        self.assertIn("carries no coverage trace", gaps[0])

    def test_a_criterion_no_item_covers_is_named(self):
        trace = a_complete_trace()[1:]

        self.assertEqual(
            self.gaps(a_traced_contract(*trace)),
            ["criterion 1 has neither tests nor a reason in the trace"],
        )

    def test_a_criterion_whose_item_names_neither_a_test_nor_a_reason_is_named(self):
        trace = (TraceItem(criterion=1), *a_complete_trace()[1:])

        self.assertEqual(
            self.gaps(a_traced_contract(*trace)),
            ["criterion 1 has neither tests nor a reason in the trace"],
        )

    def test_a_criterion_carried_by_a_reason_leaves_no_gap(self):
        trace = (TraceItem(criterion=1, reason=A_REASON), *a_complete_trace()[1:])

        self.assertEqual(self.gaps(a_traced_contract(*trace)), [])

    def test_an_edge_case_with_neither_tests_nor_a_reason_is_named(self):
        trace = (*a_complete_trace()[:3], TraceItem(edge_case=2))

        self.assertEqual(
            self.gaps(a_traced_contract(*trace)),
            ["edge case 2 has neither tests nor a reason in the trace"],
        )

    def test_a_named_test_the_test_tree_does_not_define_is_named(self):
        trace = (
            TraceItem(criterion=1, tests=(A_MISSING_TEST,)),
            *a_complete_trace()[1:],
        )

        self.assertEqual(
            self.gaps(a_traced_contract(*trace)),
            [f"test {A_MISSING_TEST} (criterion 1) is not defined in the test tree"],
        )

    def test_a_test_defined_by_a_quoted_title_counts_as_defined(self):
        (self.root / "src" / "test" / "title_test.txt").write_text(
            f'it("{A_TITLED_TEST}", () => {{}})\n', encoding="utf-8"
        )
        trace = (
            TraceItem(criterion=1, tests=(A_TITLED_TEST,)),
            *a_complete_trace()[1:],
        )

        self.assertEqual(self.gaps(a_traced_contract(*trace)), [])

    def test_a_name_present_only_in_a_file_outside_the_test_globs_is_refused(self):
        (self.root / "src" / "notes.txt").write_text(
            f"{A_MISSING_TEST}()\n", encoding="utf-8"
        )
        trace = (
            TraceItem(criterion=1, tests=(A_MISSING_TEST,)),
            *a_complete_trace()[1:],
        )

        self.assertEqual(
            self.gaps(a_traced_contract(*trace)),
            [f"test {A_MISSING_TEST} (criterion 1) is not defined in the test tree"],
        )

    def test_a_name_inside_a_longer_name_is_not_that_test(self):
        trace = (
            TraceItem(criterion=1, tests=(A_PRESENT_TEST[:-3],)),
            *a_complete_trace()[1:],
        )

        self.assertEqual(len(self.gaps(a_traced_contract(*trace))), 1)

    def test_a_name_followed_by_a_type_parameter_or_a_line_break_is_defined(self):
        (self.root / "src" / "test" / "forms_test.txt").write_text(
            "func aGenericTest<T>()\nfunc aBrokenTest\n    ()\nfunc aSpacedTest ()\n",
            encoding="utf-8",
        )
        names = ("aGenericTest", "aBrokenTest", "aSpacedTest")
        trace = (TraceItem(criterion=1, tests=names), *a_complete_trace()[1:])

        self.assertEqual(self.gaps(a_traced_contract(*trace)), [])

    def test_a_subtest_is_checked_by_the_test_before_its_first_slash(self):
        subtest = f"{A_PRESENT_TEST}/rejects_empty"
        trace = (TraceItem(criterion=1, tests=(subtest,)), *a_complete_trace()[1:])

        self.assertEqual(self.gaps(a_traced_contract(*trace)), [])

    def test_a_test_in_a_workspace_member_is_found_through_a_parent_step_glob(self):
        member = self.root.parent / "member-api"
        (member / "src").mkdir(parents=True)
        (member / "src" / "api_test.txt").write_text("aMemberTest()\n", "utf-8")
        sources = Sources(
            self.root, ["../member-*/**/*_test.txt"], members=("../member-api",)
        )
        trace = (TraceItem(criterion=1, tests=("aMemberTest",)),)

        coverage = coverage_map(SOME_REQ_ID, sources, a_traced_contract(*trace))

        self.assertEqual(
            coverage.criteria[0].tests,
            (("aMemberTest", ("../member-api/src/api_test.txt",)),),
        )

    def test_a_sibling_directory_no_member_declares_is_never_walked(self):
        stranger = self.root.parent / "member-stranger"
        stranger.mkdir()
        (stranger / "x_test.txt").write_text("aStrangerTest()\n", "utf-8")
        sources = Sources(self.root, ["../member-*/**"], members=())
        trace = (TraceItem(criterion=1, tests=("aStrangerTest",)),)

        coverage = coverage_map(SOME_REQ_ID, sources, a_traced_contract(*trace))

        self.assertEqual(coverage.criteria[0].tests, (("aStrangerTest", ()),))

    def test_a_criterion_number_the_prd_entry_does_not_have_is_named(self):
        stray = TraceItem(
            criterion=A_NUMBER_NO_OBLIGATION_CARRIES, tests=(A_PRESENT_TEST,)
        )

        gaps = self.gaps(a_traced_contract(*a_complete_trace(), stray))

        self.assertEqual(
            gaps,
            [
                f"coverage item 5 names criterion {A_NUMBER_NO_OBLIGATION_CARRIES}; "
                f"the prd-entry has {len(CRITERIA)}"
            ],
        )

    def test_an_edge_case_number_the_prd_group_does_not_list_is_named(self):
        stray = TraceItem(edge_case=A_NUMBER_NO_OBLIGATION_CARRIES, reason=A_REASON)

        gaps = self.gaps(a_traced_contract(*a_complete_trace(), stray))

        self.assertEqual(
            gaps,
            [
                f"coverage item 5 names edge case {A_NUMBER_NO_OBLIGATION_CARRIES}; "
                f"{OWNER_GROUP} numbers no such case"
            ],
        )

    def test_an_item_naming_neither_a_criterion_nor_an_edge_case_is_named(self):
        gaps = self.gaps(a_traced_contract(*a_complete_trace(), TraceItem()))

        self.assertEqual(
            gaps, ["coverage item 5 names neither a criterion nor an edge case"]
        )

    def test_two_items_for_one_criterion_pool_their_tests(self):
        trace = (TraceItem(criterion=1), *a_complete_trace())

        self.assertEqual(self.gaps(a_traced_contract(*trace)), [])


class ContractDecoding(unittest.TestCase):
    """The slice's contract read from the raw prd-entry and the raw coverage field."""

    def test_no_prd_entry_is_no_contract(self):
        self.assertIsNone(contract_from(None, None))

    def test_a_prd_entry_without_test_names_declares_none(self):
        contract = contract_from({"acceptance_criteria": list(CRITERIA)}, None)

        self.assertEqual(contract, Contract(criteria=CRITERIA))

    def test_test_names_on_an_older_prd_entry_are_kept_as_declared(self):
        raw = {"acceptance_criteria": list(CRITERIA), "test_names": [A_PRESENT_TEST, 5]}

        self.assertEqual(contract_from(raw, None), a_legacy_contract(A_PRESENT_TEST))

    def test_a_coverage_field_decodes_item_by_item(self):
        coverage = [
            {"criterion": 1, "tests": [A_PRESENT_TEST]},
            {"edge_case": 2, "reason": A_REASON},
        ]

        contract = contract_from(
            {"acceptance_criteria": list(CRITERIA)}, coverage, A_BUILD_PASS_LINE
        )

        self.assertEqual(
            contract,
            a_traced_contract(
                TraceItem(criterion=1, tests=(A_PRESENT_TEST,)),
                TraceItem(edge_case=2, reason=A_REASON),
            ),
        )

    def test_an_empty_coverage_list_is_a_trace_covering_nothing(self):
        contract = contract_from({"acceptance_criteria": list(CRITERIA)}, [])

        self.assertEqual(contract.trace, ())

    def test_a_coverage_field_that_is_not_a_list_is_no_trace(self):
        contract = contract_from({"acceptance_criteria": list(CRITERIA)}, A_NON_LIST)

        self.assertIsNone(contract.trace)

    def test_an_item_that_is_not_an_object_covers_nothing(self):
        contract = contract_from({"acceptance_criteria": list(CRITERIA)}, [A_NON_LIST])

        self.assertEqual(contract.trace, (TraceItem(),))

    def test_a_boolean_is_never_a_criterion_number(self):
        contract = contract_from(
            {"acceptance_criteria": list(CRITERIA)},
            [{"criterion": True, "tests": [A_PRESENT_TEST]}],
        )

        self.assertEqual(contract.trace, (TraceItem(tests=(A_PRESENT_TEST,)),))

    def test_criteria_that_are_not_a_list_read_as_none(self):
        self.assertEqual(
            contract_from({"acceptance_criteria": A_NON_LIST}, None), Contract()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
