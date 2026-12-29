#!/usr/bin/env python3
"""The autofix audit: allowlist bounds, content checks, supersession, coverage, and the audit assembly."""

import unittest

from handoff import (
    ADR_INDEX,
    AUTOFIX_CHAR_CAP,
    AUTOFIX_LINE_CAP,
    UNCOVERED_MESSAGE,
    UNDECLARED_MEMBER_MESSAGE,
    AutofixAudit,
    Baseline,
    DesignDocAudit,
    audit_log,
    audited_autofix_lines,
    bound_errors,
    content_errors,
    covers_path,
    parse_record,
    record_covers,
    size_errors,
    static_errors,
    uncovered_design_doc_paths,
    uncovered_paths,
)

from tests.support import (
    A_DESIGN_DOC,
    SOME_AUTHOR,
    SOME_TS,
    FakeRepository,
    a_record,
    entries,
)

PRODUCT = "product-requirements-expert"
A_MALFORMED_OVERRIDE = {"NG-1": "narrowed"}

AN_ADR = "docs/adr/0001-x.md"
A_NON_GOAL_ADR = "docs/adr/2026-01-02-non-goal-x.md"
A_PRD = "docs/prd.md"
A_README = "README.md"
A_MEMBER_README = "../some-member/README.md"
A_MEMBER_DESIGN_DOC = "../some-member/docs/system-design.md"
A_MEMBER_ADR = "../some-member/docs/adr/0001-x.md"
SOME_MEMBERS = frozenset({"some-member"})
A_README_IN_AN_UNDECLARED_FOLDER = "../never-declared/README.md"
A_README_IN_A_DOT_FOLDER = "../.hidden/README.md"
A_CODE_PATH = "src/x.py"
OTHER_SLICE = "REQ-OTHER-009"
FIX_TEXT = "new text"
BASELINE_SECONDS = 1_000.0
AT_BASELINE = "1970-01-01T00:16:40Z"
BEFORE_BASELINE = "1970-01-01T00:00:00Z"
AFTER_BASELINE = "1970-01-01T00:20:00Z"
NO_LINES: set[int] = set()
AN_OVERRIDE = {
    "non_goal_id": "NG-1",
    "owner_decision": "narrowed",
    "source": "dispatch",
}
LINES_OUTSIDE_THE_CAP = f"lines_changed outside the 1-{AUTOFIX_LINE_CAP} autofix cap"
CHARS_OUTSIDE_THE_CAP = f"chars_changed outside the 1-{AUTOFIX_CHAR_CAP} autofix cap"
FIX_MISMATCH = "new_content is not byte-identical to source_finding.fix"
CONTENT_UNCHANGED = "content does not change"
CONTENT_OVER_THE_LINE_CAP = (
    f"content changes more than {AUTOFIX_LINE_CAP} lines, over the autofix cap"
)
CONTENT_OVER_THE_CHAR_CAP = (
    f"content changes more than {AUTOFIX_CHAR_CAP} characters, over the autofix cap"
)
FIFTY_LINES = "a line of text\n" * 50
NON_GOALS_ROW = "Non-Goals table row"
A_HEADING_LINE = "content touches a '## ' heading line"
# A file line, the fragment of it a fix replaced, the fragment it wrote, and
# the error the whole line earns.
FRAGMENTS_OF_A_STRUCTURAL_LINE = {
    "non-goals row": (
        "| NG-4 | Export to PDF is in scope |",
        "is out of scope",
        "is in scope",
        NON_GOALS_ROW,
    ),
    "heading": ("## Rate limits", "limit", "limits", A_HEADING_LINE),
    "code fence": ("```go", "g", "go", "code-fence line"),
    "req id": ("see REQ-A-002 here", "1 here", "2 here", "REQ-ID tokens differ"),
    "link target": ("[a](docs/y.md)", "x.md", "y.md", "link targets differ"),
    "anchor id": ('<a id="two"></a>', 'one"', 'two"', "anchor ids differ"),
}


def covered_note(count):
    return f"{count} dirty design-doc path(s) covered"


def an_autofix(record_type="design-doc-autofix", file=A_DESIGN_DOC, **fields):
    return a_record(
        record_type,
        **{
            "file": file,
            "category": "writing-standards",
            "source_finding": {
                "tag": "autofix",
                "location": f"{file}:1",
                "fix": FIX_TEXT,
            },
            "old_content": "old text",
            "new_content": FIX_TEXT,
            "lines_changed": 1,
            "chars_changed": len(FIX_TEXT),
            **fields,
        },
    )


def a_prd_autofix(**fields):
    return an_autofix("prd-autofix", **{"file": A_PRD, **fields})


def an_edit(old, new):
    return an_autofix(old_content=old, new_content=new, source_finding={"fix": new})


def a_prd_edit(old, new):
    return a_prd_autofix(old_content=old, new_content=new, source_finding={"fix": new})


class BoundErrors(unittest.TestCase):
    def test_a_well_formed_design_doc_autofix_has_none(self):
        self.assertEqual(bound_errors(parse_record(an_autofix())), [])

    def test_a_well_formed_prd_autofix_has_none(self):
        self.assertEqual(bound_errors(parse_record(a_prd_autofix())), [])

    def test_a_design_doc_autofix_on_the_prd_is_ineligible(self):
        self.assertEqual(
            bound_errors(parse_record(an_autofix(file=A_PRD))),
            ["file is not an autofix-eligible design-doc path"],
        )

    def test_a_prd_autofix_on_a_design_doc_is_ineligible(self):
        self.assertEqual(
            bound_errors(parse_record(a_prd_autofix(file=A_DESIGN_DOC))),
            ["file is not the autofix-eligible PRD path (docs/prd.md)"],
        )

    def test_an_adr_is_an_eligible_design_doc(self):
        self.assertEqual(bound_errors(parse_record(an_autofix(file=AN_ADR))), [])

    def test_a_readme_and_a_member_design_doc_are_eligible(self):
        for file in (A_README, A_MEMBER_README, A_MEMBER_DESIGN_DOC):
            with self.subTest(file=file):
                self.assertEqual(bound_errors(parse_record(an_autofix(file=file))), [])

    def test_a_restatement_is_eligible_on_a_readme(self):
        for file in (A_README, A_MEMBER_README):
            with self.subTest(file=file):
                record = parse_record(an_autofix(file=file, category="restatement"))

                self.assertEqual(bound_errors(record), [])

    def test_a_restatement_is_ineligible_off_a_readme(self):
        for record in (
            an_autofix(category="restatement"),
            an_autofix(file=A_MEMBER_DESIGN_DOC, category="restatement"),
            a_prd_autofix(category="restatement"),
        ):
            with self.subTest(file=record["file"]):
                self.assertEqual(
                    bound_errors(parse_record(record)),
                    ["category restatement is eligible on a README alone"],
                )

    def test_a_readme_below_the_project_root_is_ineligible(self):
        errors = bound_errors(parse_record(an_autofix(file="docs/README.md")))

        self.assertEqual(errors, ["file is not an autofix-eligible design-doc path"])

    def test_a_missing_file_is_ineligible(self):
        errors = bound_errors(parse_record(an_autofix(file=None)))

        self.assertEqual(errors, ["file is not an autofix-eligible design-doc path"])

    def test_a_non_string_file_is_ineligible(self):
        errors = bound_errors(parse_record(an_autofix(file=7)))

        self.assertEqual(errors, ["file is not an autofix-eligible design-doc path"])

    def test_a_category_outside_the_allowlist_is_reported(self):
        errors = bound_errors(parse_record(an_autofix(category="semantic")))

        self.assertEqual(errors, ["category is not autofix-eligible"])

    def test_the_line_cap_is_inclusive(self):
        self.assertEqual(
            bound_errors(parse_record(an_autofix(lines_changed=AUTOFIX_LINE_CAP))), []
        )
        self.assertEqual(
            bound_errors(parse_record(an_autofix(lines_changed=AUTOFIX_LINE_CAP + 1))),
            [LINES_OUTSIDE_THE_CAP],
        )

    def test_zero_lines_is_outside_the_cap(self):
        errors = bound_errors(parse_record(an_autofix(lines_changed=0)))

        self.assertEqual(errors, [LINES_OUTSIDE_THE_CAP])

    def test_a_string_line_count_is_outside_the_cap(self):
        errors = bound_errors(parse_record(an_autofix(lines_changed="1")))

        self.assertEqual(errors, [LINES_OUTSIDE_THE_CAP])

    def test_the_char_cap_is_inclusive(self):
        self.assertEqual(
            bound_errors(parse_record(an_autofix(chars_changed=AUTOFIX_CHAR_CAP))), []
        )
        self.assertEqual(
            bound_errors(parse_record(an_autofix(chars_changed=AUTOFIX_CHAR_CAP + 1))),
            [CHARS_OUTSIDE_THE_CAP],
        )

    def test_zero_chars_is_outside_the_cap(self):
        errors = bound_errors(parse_record(an_autofix(chars_changed=0)))

        self.assertEqual(errors, [CHARS_OUTSIDE_THE_CAP])

    def test_errors_are_listed_in_path_category_lines_chars_order(self):
        record = parse_record(
            an_autofix(file=A_PRD, category="x", lines_changed=0, chars_changed=0)
        )

        self.assertEqual(
            bound_errors(record),
            [
                "file is not an autofix-eligible design-doc path",
                "category is not autofix-eligible",
                LINES_OUTSIDE_THE_CAP,
                CHARS_OUTSIDE_THE_CAP,
            ],
        )


class ContentErrors(unittest.TestCase):
    def test_a_plain_reword_has_none(self):
        self.assertEqual(content_errors(parse_record(an_autofix())), [])

    def test_a_heading_line_is_structural(self):
        errors = content_errors(
            parse_record(an_edit("## Heading\nold", "## Heading\nnew"))
        )

        self.assertEqual(errors, ["content touches a '## ' heading line"])

    def test_a_non_goals_row_is_never_eligible_on_the_prd(self):
        raw = a_prd_autofix(
            old_content="| NG-4 | Deleting | Old |",
            new_content="| NG-4 | Deleting | New |",
            source_finding={"fix": "| NG-4 | Deleting | New |"},
        )

        errors = content_errors(parse_record(raw))

        self.assertEqual(len(errors), 1)
        self.assertIn("Non-Goals table row", errors[0])

    def test_a_non_goals_row_in_a_design_doc_is_not_the_prd_rule(self):
        errors = content_errors(
            parse_record(an_edit("| NG-4 | a | b |", "| NG-4 | a | c |"))
        )

        self.assertEqual(errors, [])

    def test_a_changed_anchor_id_is_reported(self):
        errors = content_errors(
            parse_record(an_edit('<a id="one"></a>', '<a id="two"></a>'))
        )

        self.assertEqual(
            errors, ["anchor ids differ between old_content and new_content"]
        )

    def test_a_changed_req_token_is_reported(self):
        errors = content_errors(parse_record(an_edit("see REQ-A-001", "see REQ-A-002")))

        self.assertEqual(
            errors, ["REQ-ID tokens differ between old_content and new_content"]
        )

    def test_a_code_fence_line_is_structural(self):
        errors = content_errors(parse_record(an_edit("```go\nx", "```go\ny")))

        self.assertEqual(errors, ["content touches a code-fence line"])

    def test_an_indented_code_fence_still_counts(self):
        errors = content_errors(parse_record(an_edit("  ```", "  ```")))

        self.assertEqual(errors, ["content touches a code-fence line"])

    def test_a_changed_link_target_is_reported(self):
        errors = content_errors(parse_record(an_edit("[a](x.md)", "[a](y.md)")))

        self.assertEqual(
            errors, ["markdown link targets differ between old_content and new_content"]
        )

    def test_a_reordered_reference_set_is_not_a_change(self):
        errors = content_errors(
            parse_record(an_edit("[a](x.md) [b](y.md)", "[b](y.md) [a](x.md)"))
        )

        self.assertEqual(errors, [])

    def test_a_fragment_is_judged_on_the_whole_line_the_file_holds_it_in(self):
        for kind, (line, old, new, error) in FRAGMENTS_OF_A_STRUCTURAL_LINE.items():
            with self.subTest(kind=kind):
                record = parse_record(a_prd_edit(old, new))

                errors = content_errors(record, f"intro\n{line}\noutro\n")

                self.assertEqual(len(errors), 1)
                self.assertIn(error, errors[0])

    def test_a_fragment_the_file_holds_twice_is_judged_as_recorded(self):
        record = parse_record(a_prd_edit("old text", FIX_TEXT))

        errors = content_errors(record, f"## {FIX_TEXT}\n{FIX_TEXT}\n")

        self.assertEqual(errors, [])

    def test_a_fragment_the_file_does_not_hold_is_judged_as_recorded(self):
        record = parse_record(a_prd_edit("old text", FIX_TEXT))

        self.assertEqual(content_errors(record, "## Another line\n"), [])

    def test_a_line_break_at_the_edge_of_both_contents_keeps_the_neighbouring_line_out(
        self,
    ):
        edges = {
            "leading": ("\nold text", f"\n{FIX_TEXT}", f"## Before\n{FIX_TEXT}\n"),
            "trailing": ("old text\n", f"{FIX_TEXT}\n", f"{FIX_TEXT}\n## After\n"),
        }
        for edge, (old, new, file_text) in edges.items():
            with self.subTest(edge=edge):
                record = parse_record(a_prd_edit(old, new))

                self.assertEqual(content_errors(record, file_text), [])

    def test_a_line_break_the_fix_added_keeps_the_line_it_cut_in(self):
        record = parse_record(a_prd_edit("old text", f"\n{FIX_TEXT}"))

        errors = content_errors(record, f"## Before\n{FIX_TEXT}\n")

        self.assertEqual(errors, [A_HEADING_LINE])

    def test_new_content_must_equal_the_finding_fix(self):
        errors = content_errors(parse_record(an_autofix(new_content="paraphrased")))

        self.assertEqual(errors, [FIX_MISMATCH])

    def test_a_missing_source_finding_is_a_fix_mismatch(self):
        errors = content_errors(parse_record(an_autofix(source_finding=None)))

        self.assertEqual(errors, [FIX_MISMATCH])

    def test_non_string_contents_read_as_empty(self):
        raw = an_autofix(
            old_content=None, new_content=["x"], source_finding={"fix": ""}
        )

        self.assertEqual(content_errors(parse_record(raw)), [])

    def test_static_errors_join_bounds_size_and_content(self):
        record = parse_record(
            an_autofix(lines_changed=0, old_content="", new_content=FIFTY_LINES)
        )

        self.assertEqual(
            static_errors(record),
            [
                LINES_OUTSIDE_THE_CAP,
                CONTENT_OVER_THE_LINE_CAP,
                CONTENT_OVER_THE_CHAR_CAP,
                FIX_MISMATCH,
            ],
        )


class SizeErrors(unittest.TestCase):
    def test_one_changed_word_among_five_unchanged_lines_has_none(self):
        old = "one\ntwo\nthree\nfour\nfive\nsix\n"
        new = "one\ntwo\nthree, reworded\nfour\nfive\nsix\n"

        self.assertEqual(size_errors(parse_record(an_edit(old, new))), [])

    def test_five_changed_lines_have_none(self):
        record = parse_record(an_edit("a\nb\nc\nd\ne\n", "v\nw\nx\ny\nz\n"))

        self.assertEqual(size_errors(record), [])

    def test_six_changed_lines_are_over_the_line_cap(self):
        for old, new in (
            ("a\nb\nc\nd\ne\nf\n", "u\nv\nw\nx\ny\nz\n"),
            ("a\nb\nc\nd\ne\nf\n", "z\n"),
            ("a\n", "u\nv\nw\nx\ny\nz\n"),
        ):
            with self.subTest(old=old, new=new):
                record = parse_record(an_edit(old, new))

                self.assertEqual(size_errors(record), [CONTENT_OVER_THE_LINE_CAP])

    def test_a_record_stating_one_changed_line_over_fifty_lines_of_new_content_is_over_both_caps(
        self,
    ):
        raw = an_autofix(
            old_content="", new_content=FIFTY_LINES, lines_changed=1, chars_changed=1
        )

        self.assertEqual(
            size_errors(parse_record(raw)),
            [CONTENT_OVER_THE_LINE_CAP, CONTENT_OVER_THE_CHAR_CAP],
        )

    def test_the_counted_char_cap_is_inclusive(self):
        record = parse_record(
            an_edit("kept " + "a" * AUTOFIX_CHAR_CAP, "kept " + "b" * AUTOFIX_CHAR_CAP)
        )

        self.assertEqual(size_errors(record), [])

    def test_one_changed_character_more_is_over_the_char_cap(self):
        over = AUTOFIX_CHAR_CAP + 1

        for old, new in (
            ("kept " + "a" * over, "kept " + "b" * over),
            ("kept", "kept" + "b" * over),
            ("kept" + "a" * over, "kept"),
        ):
            with self.subTest(old=old, new=new):
                record = parse_record(an_edit(old, new))

                self.assertEqual(size_errors(record), [CONTENT_OVER_THE_CHAR_CAP])

    def test_unchanged_text_around_the_edit_is_not_counted(self):
        unchanged = "c" * AUTOFIX_CHAR_CAP

        record = parse_record(
            an_edit(f"{unchanged} old {unchanged}", f"{unchanged} new {unchanged}")
        )

        self.assertEqual(size_errors(record), [])

    def test_two_one_character_edits_300_characters_apart_are_over_the_char_cap(self):
        between = "c" * 300

        record = parse_record(an_edit(f"a{between}a", f"b{between}b"))

        self.assertEqual(size_errors(record), [CONTENT_OVER_THE_CHAR_CAP])

    def test_equal_contents_do_not_change(self):
        record = parse_record(an_edit(FIX_TEXT, FIX_TEXT))

        self.assertEqual(size_errors(record), [CONTENT_UNCHANGED])

    def test_non_string_contents_read_as_empty_and_do_not_change(self):
        raw = an_autofix(old_content=None, new_content=["x"] * 50)

        self.assertEqual(size_errors(parse_record(raw)), [CONTENT_UNCHANGED])

    def test_a_repeated_pair_rewritten_into_one_repeated_character_is_over_the_char_cap(
        self,
    ):
        record = parse_record(an_edit("xa" * 500, "a" * 1000))

        self.assertEqual(size_errors(record), [CONTENT_OVER_THE_CHAR_CAP])

    def test_one_repeated_character_with_another_inserted_every_fifth_is_over_the_char_cap(
        self,
    ):
        record = parse_record(an_edit("a" * 800, "xaaaa" * 200))

        self.assertEqual(size_errors(record), [CONTENT_OVER_THE_CHAR_CAP])

    def test_a_record_stating_one_changed_character_over_a_one_megabyte_line_is_over_the_char_cap(
        self,
    ):
        raw = an_autofix(
            old_content="a" * 1_000_000,
            new_content="b" * 1_000_000,
            lines_changed=1,
            chars_changed=1,
        )

        self.assertEqual(size_errors(parse_record(raw)), [CONTENT_OVER_THE_CHAR_CAP])


class AuditedLines(unittest.TestCase):
    def test_every_open_autofix_is_audited(self):
        log = entries(an_autofix(), a_prd_autofix(), a_record("build-pass"))

        self.assertEqual(audited_autofix_lines(log), {1, 2})

    def test_a_design_block_closes_the_earlier_design_doc_autofixes_of_its_slice(self):
        log = entries(an_autofix(), a_record("design-block"), an_autofix())

        self.assertEqual(audited_autofix_lines(log), {3})

    def test_a_prd_entry_closes_the_earlier_prd_autofixes_of_its_slice(self):
        log = entries(a_prd_autofix(), a_record("prd-entry"), a_prd_autofix())

        self.assertEqual(audited_autofix_lines(log), {3})

    def test_a_prd_entry_does_not_close_design_doc_autofixes(self):
        log = entries(an_autofix(), a_record("prd-entry"))

        self.assertEqual(audited_autofix_lines(log), {1})

    def test_a_design_block_does_not_close_prd_autofixes(self):
        log = entries(a_prd_autofix(), a_record("design-block"))

        self.assertEqual(audited_autofix_lines(log), {1})

    def test_supersession_is_per_slice(self):
        log = entries(an_autofix(req_id=OTHER_SLICE), a_record("design-block"))

        self.assertEqual(audited_autofix_lines(log), {1})

    def test_a_req_id_that_is_no_string_names_no_slice_to_close(self):
        for req_id in (["REQ-A-001"], {"id": "REQ-A-001"}, None):
            with self.subTest(req_id=req_id):
                log = entries(
                    an_autofix(req_id=req_id), a_record("design-block", req_id=req_id)
                )

                self.assertEqual(audited_autofix_lines(log), {1})


class RecordCovers(unittest.TestCase):
    def test_an_autofix_covers_its_own_file(self):
        record = parse_record(an_autofix())

        self.assertTrue(record_covers(record, A_DESIGN_DOC))
        self.assertFalse(record_covers(record, AN_ADR))

    def test_a_design_block_covers_its_primary_and_supporting_paths(self):
        record = parse_record(
            a_record(
                "design-block", primary_paths=[A_CODE_PATH], supporting_paths=[AN_ADR]
            )
        )

        self.assertTrue(record_covers(record, A_CODE_PATH))
        self.assertTrue(record_covers(record, AN_ADR))
        self.assertFalse(record_covers(record, A_DESIGN_DOC))

    def test_a_design_block_with_non_list_paths_covers_nothing(self):
        record = parse_record(a_record("design-block", primary_paths=A_CODE_PATH))

        self.assertFalse(record_covers(record, A_CODE_PATH))

    def test_a_consultation_response_covers_its_memory_updates(self):
        record = parse_record(
            a_record(
                "consultation-response",
                memory_updates=[{"path": A_DESIGN_DOC, "summary": "row"}],
            )
        )

        self.assertTrue(record_covers(record, A_DESIGN_DOC))
        self.assertFalse(record_covers(record, AN_ADR))

    def test_a_scope_overriding_prd_entry_covers_only_a_non_goal_adr(self):
        record = parse_record(a_record("prd-entry", scope_overrides=[AN_OVERRIDE]))

        self.assertTrue(record_covers(record, A_NON_GOAL_ADR))
        self.assertFalse(record_covers(record, AN_ADR))

    def test_a_prd_entry_without_overrides_covers_nothing(self):
        record = parse_record(a_record("prd-entry", scope_overrides=[]))

        self.assertFalse(record_covers(record, A_NON_GOAL_ADR))

    def test_a_malformed_override_object_covers_nothing(self):
        record = parse_record(
            a_record("prd-entry", scope_overrides=A_MALFORMED_OVERRIDE)
        )

        self.assertFalse(record_covers(record, A_NON_GOAL_ADR))

    def test_a_record_covers_a_path_stored_in_another_letter_case(self):
        covering = {
            "design-doc-autofix": (an_autofix(), A_DESIGN_DOC),
            "design-block": (a_record("design-block", primary_paths=[AN_ADR]), AN_ADR),
            "consultation-response": (
                a_record(
                    "consultation-response",
                    memory_updates=[{"path": AN_ADR, "summary": "row"}],
                ),
                AN_ADR,
            ),
            "prd-entry": (
                a_record("prd-entry", scope_overrides=[AN_OVERRIDE]),
                A_NON_GOAL_ADR,
            ),
        }
        for kind, (raw, path) in covering.items():
            with self.subTest(kind=kind):
                self.assertTrue(record_covers(parse_record(raw), path.upper()))

    def test_other_records_cover_nothing(self):
        self.assertFalse(
            record_covers(parse_record(a_record("build-pass")), A_DESIGN_DOC)
        )


class CoversPath(unittest.TestCase):
    def entry_at(self, ts):
        return entries(an_autofix(ts=ts))[0]

    def test_without_a_baseline_any_covering_record_counts(self):
        self.assertTrue(covers_path(self.entry_at(SOME_TS), A_DESIGN_DOC, None))

    def test_a_record_newer_than_the_baseline_covers(self):
        self.assertTrue(
            covers_path(self.entry_at(AFTER_BASELINE), A_DESIGN_DOC, BASELINE_SECONDS)
        )

    def test_a_record_at_the_baseline_does_not_cover(self):
        self.assertFalse(
            covers_path(self.entry_at(AT_BASELINE), A_DESIGN_DOC, BASELINE_SECONDS)
        )

    def test_a_record_older_than_the_baseline_does_not_cover(self):
        self.assertFalse(
            covers_path(self.entry_at(BEFORE_BASELINE), A_DESIGN_DOC, BASELINE_SECONDS)
        )

    def test_an_unparseable_timestamp_does_not_cover_under_a_baseline(self):
        self.assertFalse(
            covers_path(self.entry_at("yesterday"), A_DESIGN_DOC, BASELINE_SECONDS)
        )


class UncoveredPaths(unittest.TestCase):
    def uncovered(self, paths, *raws, audited=None):
        log = entries(*raws)
        lines = audited_autofix_lines(log) if audited is None else audited
        return uncovered_paths(paths, log, lines, None)

    def test_a_dirty_path_no_record_names_is_uncovered(self):
        self.assertEqual(
            self.uncovered([A_DESIGN_DOC], a_record("build-pass")), [A_DESIGN_DOC]
        )

    def test_a_covering_record_clears_its_path(self):
        self.assertEqual(self.uncovered([A_DESIGN_DOC], an_autofix()), [])

    def test_a_superseded_autofix_does_not_cover(self):
        self.assertEqual(
            self.uncovered(
                [A_DESIGN_DOC],
                an_autofix(),
                a_record("design-block", primary_paths=["docs/other.md"]),
            ),
            [A_DESIGN_DOC],
        )

    def test_the_adr_index_follows_its_covered_files(self):
        self.assertEqual(
            self.uncovered(
                [ADR_INDEX, AN_ADR], a_record("design-block", primary_paths=[AN_ADR])
            ),
            [],
        )

    def test_the_adr_index_follows_an_uncovered_file(self):
        self.assertEqual(
            self.uncovered([ADR_INDEX, AN_ADR], a_record("build-pass")),
            [AN_ADR, ADR_INDEX],
        )

    def test_the_adr_index_alone_is_the_finding(self):
        self.assertEqual(
            self.uncovered([ADR_INDEX], a_record("build-pass")), [ADR_INDEX]
        )

    def test_the_adr_index_is_covered_by_name(self):
        self.assertEqual(
            self.uncovered(
                [ADR_INDEX], a_record("design-block", primary_paths=[ADR_INDEX])
            ),
            [],
        )

    def test_an_adr_index_stored_in_another_letter_case_follows_its_files(self):
        self.assertEqual(
            self.uncovered(
                [ADR_INDEX.upper(), AN_ADR.upper()],
                a_record("design-block", primary_paths=[AN_ADR]),
            ),
            [],
        )

    def test_uncovered_paths_are_sorted(self):
        self.assertEqual(
            self.uncovered([A_DESIGN_DOC, AN_ADR], a_record("build-pass")),
            [AN_ADR, A_DESIGN_DOC],
        )


class DesignDocCoverage(unittest.TestCase):
    def coverage(self, repository, *raws):
        log = entries(*raws)
        return uncovered_design_doc_paths(log, repository)

    def test_an_unborn_repository_notes_the_first_commit(self):
        self.assertEqual(
            self.coverage(FakeRepository(repo_state="unborn")),
            DesignDocAudit(
                (), "no commit yet — direct-edit detection starts at the first commit"
            ),
        )

    def test_no_repository_cannot_be_audited(self):
        self.assertIsNone(self.coverage(FakeRepository(repo_state="no-repo")))

    def test_an_unreadable_dirty_list_cannot_be_audited(self):
        self.assertIsNone(self.coverage(FakeRepository(dirty=None)))

    def test_an_unreadable_baseline_cannot_be_audited(self):
        repository = FakeRepository(dirty=(A_DESIGN_DOC,), baseline=Baseline(False))

        self.assertIsNone(self.coverage(repository))

    def test_a_clean_tree_needs_no_baseline(self):
        repository = FakeRepository(dirty=(), baseline=Baseline(False))

        self.assertEqual(self.coverage(repository), DesignDocAudit((), covered_note(0)))

    def test_a_covered_dirty_path_reports_the_count(self):
        dirty = (A_DESIGN_DOC,)

        audit = self.coverage(FakeRepository(dirty=dirty), an_autofix())

        self.assertEqual(audit, DesignDocAudit((), covered_note(len(dirty))))

    def test_an_uncovered_dirty_path_is_named(self):
        audit = self.coverage(
            FakeRepository(dirty=(A_DESIGN_DOC,)), a_record("build-pass")
        )

        self.assertEqual(audit.uncovered, (A_DESIGN_DOC,))

    def test_a_new_non_goal_adr_rides_the_product_experts_entry(self):
        entry = a_record("prd-entry", author=PRODUCT, scope_overrides=[])

        audit = self.coverage(FakeRepository(dirty=(A_NON_GOAL_ADR,)), entry)

        self.assertEqual(audit.uncovered, ())

    def test_the_adr_index_follows_a_new_non_goal_adr(self):
        entry = a_record("prd-entry", author=PRODUCT, scope_overrides=[])
        repository = FakeRepository(dirty=(A_NON_GOAL_ADR, ADR_INDEX))

        audit = self.coverage(repository, entry)

        self.assertEqual(audit.uncovered, ())

    def test_a_changed_non_goal_adr_needs_more_than_an_entry(self):
        entry = a_record("prd-entry", author=PRODUCT, scope_overrides=[])
        repository = FakeRepository(
            dirty=(A_NON_GOAL_ADR,), committed=frozenset({A_NON_GOAL_ADR})
        )

        audit = self.coverage(repository, entry)

        self.assertEqual(audit.uncovered, (A_NON_GOAL_ADR,))

    def test_a_new_non_goal_adr_under_another_authors_entry_is_uncovered(self):
        entry = a_record("prd-entry", author=SOME_AUTHOR, scope_overrides=[])

        audit = self.coverage(FakeRepository(dirty=(A_NON_GOAL_ADR,)), entry)

        self.assertEqual(audit.uncovered, (A_NON_GOAL_ADR,))

    def test_the_baseline_seconds_expire_older_records(self):
        repository = FakeRepository(
            dirty=(A_DESIGN_DOC,), baseline=Baseline(True, BASELINE_SECONDS)
        )

        audit = self.coverage(repository, an_autofix(ts=BEFORE_BASELINE))

        self.assertEqual(audit.uncovered, (A_DESIGN_DOC,))


class AuditLog(unittest.TestCase):
    def test_a_clean_log_and_tree_audit_clean(self):
        audit = audit_log(entries(an_autofix()), FakeRepository())

        self.assertEqual(audit, AutofixAudit((), 1, covered_note(0)))

    def test_static_failures_precede_coverage_failures_and_carry_their_line(self):
        log = entries(a_record("build-pass"), an_autofix(lines_changed=0))

        audit = audit_log(log, FakeRepository(dirty=(AN_ADR,)))

        self.assertEqual(
            audit.failures,
            (f"line 2: {LINES_OUTSIDE_THE_CAP}", f"{AN_ADR}: {UNCOVERED_MESSAGE}"),
        )

    def test_superseded_records_are_neither_validated_nor_counted(self):
        log = entries(an_autofix(lines_changed=0), a_record("design-block"))

        audit = audit_log(log, FakeRepository())

        self.assertEqual(audit, AutofixAudit((), 0, covered_note(0)))

    def test_an_unreadable_repository_keeps_the_static_failures_and_drops_the_note(
        self,
    ):
        audit = audit_log(
            entries(an_autofix(lines_changed=0)), FakeRepository(repo_state=None)
        )

        self.assertEqual(len(audit.failures), 1)
        self.assertIsNone(audit.note)

    def test_a_changed_non_goals_row_beside_a_prd_fix_needs_a_scope_override(self):
        repository = FakeRepository(
            prd_lines=["| NG-1 | declined |"], prd_text="| NG-1 | reworded |"
        )
        logs = {
            "no override": (entries(a_prd_autofix()), 1),
            "an override": (
                entries(
                    a_prd_autofix(),
                    a_record("prd-entry", scope_overrides=[AN_OVERRIDE]),
                ),
                0,
            ),
            "no open prd fix": (entries(an_autofix()), 0),
        }
        for name, (log, failures) in logs.items():
            with self.subTest(log=name):
                self.assertEqual(len(audit_log(log, repository).failures), failures)

    def test_a_prd_fix_is_judged_on_the_working_prd(self):
        line, old, new, _ = FRAGMENTS_OF_A_STRUCTURAL_LINE["non-goals row"]

        audit = audit_log(entries(a_prd_edit(old, new)), FakeRepository(prd_text=line))

        self.assertEqual(len(audit.failures), 1)
        self.assertIn(NON_GOALS_ROW, audit.failures[0])

    def test_a_design_doc_fix_is_judged_on_the_working_file(self):
        line, old, new, _ = FRAGMENTS_OF_A_STRUCTURAL_LINE["heading"]
        edit = an_autofix(old_content=old, new_content=new, source_finding={"fix": new})
        repository = FakeRepository(texts={A_DESIGN_DOC: line})

        audit = audit_log(entries(edit), repository)

        self.assertEqual(len(audit.failures), 1)
        self.assertIn(A_HEADING_LINE, audit.failures[0])

    def test_a_fix_in_a_declared_members_docs_audits_clean(self):
        repository = FakeRepository(members=SOME_MEMBERS)

        for file in (A_MEMBER_README, A_MEMBER_DESIGN_DOC, A_MEMBER_ADR):
            with self.subTest(file=file):
                audit = audit_log(entries(an_autofix(file=file)), repository)

                self.assertEqual(audit.failures, ())

    def test_a_fix_in_a_folder_the_layout_declares_no_member_for_fails(self):
        repository = FakeRepository(members=SOME_MEMBERS)

        for file in (A_README_IN_AN_UNDECLARED_FOLDER, A_README_IN_A_DOT_FOLDER):
            with self.subTest(file=file):
                audit = audit_log(entries(an_autofix(file=file)), repository)

                self.assertEqual(
                    audit.failures, (f"line 1: {UNDECLARED_MEMBER_MESSAGE}",)
                )

    def test_a_member_fix_fails_in_a_project_without_members(self):
        audit = audit_log(entries(an_autofix(file=A_MEMBER_README)), FakeRepository())

        self.assertEqual(audit.failures, (f"line 1: {UNDECLARED_MEMBER_MESSAGE}",))

    def test_a_member_fix_fails_when_the_layout_cannot_be_read(self):
        audit = audit_log(
            entries(an_autofix(file=A_MEMBER_README)), FakeRepository(members=None)
        )

        self.assertEqual(audit.failures, (f"line 1: {UNDECLARED_MEMBER_MESSAGE}",))

    def test_a_fix_in_the_projects_own_files_passes_under_an_unreadable_layout(self):
        repository = FakeRepository(members=None)

        for file in (A_README, A_DESIGN_DOC, AN_ADR):
            with self.subTest(file=file):
                audit = audit_log(entries(an_autofix(file=file)), repository)

                self.assertEqual(audit.failures, ())

    def test_a_superseded_member_fix_is_not_held_to_the_layout(self):
        log = entries(
            an_autofix(file=A_README_IN_AN_UNDECLARED_FOLDER), a_record("design-block")
        )

        self.assertEqual(audit_log(log, FakeRepository()).failures, ())

    def test_the_member_failure_follows_the_records_static_failures(self):
        log = entries(an_autofix(file=A_MEMBER_README, lines_changed=0))

        self.assertEqual(
            audit_log(log, FakeRepository()).failures,
            (
                f"line 1: {LINES_OUTSIDE_THE_CAP}",
                f"line 1: {UNDECLARED_MEMBER_MESSAGE}",
            ),
        )


if __name__ == "__main__":
    unittest.main()
