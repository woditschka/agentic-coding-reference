"""The slice's test-coverage map over the shipped PRD form."""

import os
import tempfile
import unittest
from pathlib import Path

from grading.coverage import (
    SHAPES_LOOKED_FOR,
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
TEST_GLOBS = ["**/*_test.txt"]
A_CRITERION = "A listing below its first page shows page one."
ANOTHER_CRITERION = "A missing record is refused."
CRITERIA = (A_CRITERION, ANOTHER_CRITERION)
A_REASON = "the import path ships in the next slice"
A_BUILD_PASS_LINE = 7
A_NUMBER_NO_OBLIGATION_CARRIES = 9
A_NON_LIST = "shouldAddTwo"
A_TEST_FILE = "src/test/shape_test.txt"
A_FILE_OUTSIDE_THE_TEST_GLOBS = "src/notes.txt"
A_JAVA_TEST_CLASS = """package org.x.owners;

import org.junit.jupiter.api.Test;

public class OwnerTests {
    @Nested
    class Listing {
        @Test
        @DisplayName("a listing below page one shows page one")
        void showsPageOne() {
        }

        @ParameterizedTest
        @ValueSource(ints = {0, -1})
        public void clampsThePage (int page) {
        }

        @Test
        <T> void acceptsAnyKey() {
        }
    }
}
"""
A_GO_TEST_FILE = """package owners

import (
\t"testing"
)

func TestListing(t *testing.T) {
\tt.Run("below page one", func(t *testing.T) {})
}

func (s *OwnerSuite) TestPaging() {
}
"""
A_PYTHON_TEST_FILE = """class ListingTests:
    def test_shows_page_one(self):
        pass

    async def test_clamps_the_page(self):
        pass


def test_refuses_a_missing_owner():
    pass
"""
A_RUBY_TEST_FILE = """class ListingTest < Minitest::Test
  def test_shows_page_one
  end
end

it "shows page one" do
end

test "clamps the page" do
end
"""
A_JAVASCRIPT_TEST_FILE = """describe("the owner listing", () => {
  it("shows page one", () => {});
  test('clamps the page', () => {});
  it.each([[0], [-1]])("refuses page %i", (page) => {});
});
"""
A_GOOGLETEST_FILE = "TEST(OwnerListing, ShowsPageOne) {\n}\n"
WORDS_ONE_LANGUAGE_RESERVES_AND_ANOTHER_NAMES_TESTS_BY = (
    "export",
    "override",
    "async",
    "internal",
    "module",
    "function",
    "sub",
    "test",
    "list",
    "match",
)
# A row: the language and shape, the file's text, the name the trace gives.
DEFINITIONS = (
    ("Java method", A_JAVA_TEST_CLASS, "showsPageOne"),
    ("Java public method, a blank before the list", A_JAVA_TEST_CLASS, "clampsThePage"),
    ("Java generic method", A_JAVA_TEST_CLASS, "acceptsAnyKey"),
    (
        "Java display name",
        A_JAVA_TEST_CLASS,
        "a listing below page one shows page one",
    ),
    ("Java method by class", A_JAVA_TEST_CLASS, "Listing.showsPageOne"),
    ("Kotlin function", "@Test\nfun showsPageOne() {\n}\n", "showsPageOne"),
    (
        "Kotlin backticked name",
        "@Test\nfun `shows page one`() {\n}\n",
        "shows page one",
    ),
    ("Kotlin type parameter", "fun <T> acceptsAnyKey() {}\n", "acceptsAnyKey"),
    ("type parameter after the name", "func acceptsAnyKey<T>()\n", "acceptsAnyKey"),
    ("parameter list on the next line", "func showsPageOne\n    ()\n", "showsPageOne"),
    ("Go test function", A_GO_TEST_FILE, "TestListing"),
    ("Go subtest", A_GO_TEST_FILE, "TestListing/below_page_one"),
    ("Go suite method", A_GO_TEST_FILE, "TestPaging"),
    ("Python function", A_PYTHON_TEST_FILE, "test_refuses_a_missing_owner"),
    ("Python async method", A_PYTHON_TEST_FILE, "test_clamps_the_page"),
    ("Python method", A_PYTHON_TEST_FILE, "test_shows_page_one"),
    ("pytest node id", A_PYTHON_TEST_FILE, "ListingTests::test_shows_page_one"),
    ("JavaScript it", A_JAVASCRIPT_TEST_FILE, "shows page one"),
    ("JavaScript test", A_JAVASCRIPT_TEST_FILE, "clamps the page"),
    ("JavaScript it.each", A_JAVASCRIPT_TEST_FILE, "refuses page %i"),
    ("JavaScript describe", A_JAVASCRIPT_TEST_FILE, "the owner listing"),
    ("Rust test function", "#[test]\nfn shows_page_one() {\n}\n", "shows_page_one"),
    ("C# method", "[Fact]\npublic void ShowsPageOne()\n{\n}\n", "ShowsPageOne"),
    (
        "C# async method",
        "[Fact]\npublic async Task ShowsPageOne()\n{\n}\n",
        "ShowsPageOne",
    ),
    ("Ruby method without a parameter list", A_RUBY_TEST_FILE, "test_shows_page_one"),
    ("Ruby it", A_RUBY_TEST_FILE, "shows page one"),
    ("Ruby test", A_RUBY_TEST_FILE, "clamps the page"),
    ("Swift method", "func testShowsPageOne() throws {\n}\n", "testShowsPageOne"),
    (
        "PHP method",
        "public function testShowsPageOne(): void\n{\n}\n",
        "testShowsPageOne",
    ),
    ("Scala test", 'test("shows page one") {\n}\n', "shows page one"),
    ("Scala in", '"shows page one" in {\n}\n', "shows page one"),
    ("Elixir test", 'test "shows page one" do\nend\n', "shows page one"),
    ("GoogleTest by name", A_GOOGLETEST_FILE, "ShowsPageOne"),
    ("GoogleTest by suite and name", A_GOOGLETEST_FILE, "OwnerListing.ShowsPageOne"),
    *(
        (f"Java method named {word}", f"@Test\nvoid {word}() {{\n}}\n", word)
        for word in WORDS_ONE_LANGUAGE_RESERVES_AND_ANOTHER_NAMES_TESTS_BY
    ),
    *(
        (
            f"Java method named {word}, by class",
            f"@Test\nvoid {word}() {{\n}}\n",
            f"ExporterTest.{word}",
        )
        for word in WORDS_ONE_LANGUAGE_RESERVES_AND_ANOTHER_NAMES_TESTS_BY
    ),
    *(
        (f"JavaScript title {word}", f"it('{word}', () => {{}});\n", word)
        for word in WORDS_ONE_LANGUAGE_RESERVES_AND_ANOTHER_NAMES_TESTS_BY
    ),
    ("Python method named after a control keyword", "def switch(self):\n", "switch"),
    ("title that is a control keyword", "it('if', () => {});\n", "if"),
    ("name holding a dollar sign", "void should$Save() {\n}\n", "should$Save"),
)
A_BODY_OF_CONTROL_STATEMENTS = """
    if (ready) { return (1); }
    for (;;) { while (busy) { switch (state) { } } }
    try { } catch (Exception e) { synchronized (lock) { super(e); this(e); } }
"""
CONTROL_KEYWORDS = (
    "if",
    "for",
    "while",
    "switch",
    "catch",
    "return",
    "synchronized",
    "super",
    "this",
)
NON_DEFINITIONS = (
    *(
        (f"reserved word {word}", A_JAVA_TEST_CLASS + A_GO_TEST_FILE, word)
        for word in ("import", "class", "void", "func", "public")
    ),
    ("reserved word def", A_PYTHON_TEST_FILE, "def"),
    ("reserved word fn", "#[test]\nfn shows_page_one() {\n}\n", "fn"),
    ("package segment", A_JAVA_TEST_CLASS, "x"),
    ("class name", A_JAVA_TEST_CLASS, "OwnerTests"),
    ("annotation", A_JAVA_TEST_CLASS, "Test"),
    (
        "name in a comment as prose",
        "// showsPageOne covers the listing below page one\n",
        "showsPageOne",
    ),
    ("prefix of a longer name", A_JAVA_TEST_CLASS, "showsPage"),
    ("call on another object", "helper.showsPageOne()\n", "showsPageOne"),
    ("blank name", A_JAVA_TEST_CLASS, " "),
    *(
        (f"control keyword {word}", A_BODY_OF_CONTROL_STATEMENTS, word)
        for word in CONTROL_KEYWORDS
    ),
    ("Go block keyword var", "var (\n\tready bool\n)\n", "var"),
    ("Go block keyword const", "const (\n\tlimit = 3\n)\n", "const"),
    ("end of a name holding a dollar sign", "void should$Save() {\n}\n", "Save"),
    ("start of a name holding a dollar sign", "void Save$now() {\n}\n", "Save"),
)


def not_defined(name, obligation="criterion 1"):
    return f"test {name} ({obligation}) is not defined in the test tree: {SHAPES_LOOKED_FOR}"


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
FIRST_GROUP_REQ = "REQ-OWN-001"
FIRST_GROUP_SIBLING = "REQ-OWN-002"
SECOND_GROUP_REQ = "REQ-VIS-001"
A_LATE_REQ = "REQ-PET-001"
FIRST_GROUP_CASES = [1, 2]
SECOND_GROUP_CASES = [1, 2, 3]


def an_anchor(req_id):
    return f'<a id="{req_id.lower()}"></a>\nThe capability.\n'


def a_mention(req_id):
    return f"The capability `[{req_id}]`.\n"


ONE_GROUP = (
    "## Requirements\n\n"
    + an_anchor(FIRST_GROUP_REQ)
    + "\n**Edge cases:**\n1. an owner case\n2. another owner case\n\n"
)


def two_groups(naming):
    """Return a PRD whose one section holds two groups, the requirements named in the given form."""
    return (
        "## Requirements\n\n"
        + naming(FIRST_GROUP_REQ)
        + naming(FIRST_GROUP_SIBLING)
        + "\n**Edge cases:**\n1. an owner case\n2. another owner case\n\n"
        + naming(SECOND_GROUP_REQ)
        + "\n**Edge cases:**\n1. a visit case\n2. a second\n3. a third\n\n"
    )


A_TEST_IN_A_FOLDER_A_WALK_SKIPS = "src/test/vendor/a_test.txt"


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

    def test_the_map_asks_each_done_when_bullet_for_a_test_that_proves_it(self):
        cm = coverage_map(SOME_REQ_ID, Sources(self.root, TEST_GLOBS), None)

        self.assertIn(
            f"Done-when bullets ({len(cm.done_when)}) — each needs a test that proves it:",
            render(cm),
        )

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

    def test_a_listed_test_counts_whatever_its_folder_is_called(self):
        sources = Sources(
            self.root, TEST_GLOBS, listing=lambda _: [A_TEST_IN_A_FOLDER_A_WALK_SKIPS]
        )
        (self.root / "src" / "test" / "vendor").mkdir()
        (self.root / A_TEST_IN_A_FOLDER_A_WALK_SKIPS).write_text(
            "aTest()\n", encoding="utf-8"
        )

        cm = coverage_map(SOME_REQ_ID, sources, a_legacy_contract("aTest"))

        self.assertEqual(cm.declared, (("aTest", (A_TEST_IN_A_FOLDER_A_WALK_SKIPS,)),))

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


class GroupsUnderOneHeading(unittest.TestCase):
    """Capability groups that share one section, each with its own edge-case list."""

    def numbers(self, prd, req_id):
        return [number for number, _ in edge_cases_for(prd, req_id)[1]]

    def test_each_requirement_gets_the_list_of_its_own_group(self):
        for naming in (an_anchor, a_mention):
            prd = two_groups(naming)
            with self.subTest(naming=naming.__name__):
                self.assertEqual(self.numbers(prd, FIRST_GROUP_REQ), FIRST_GROUP_CASES)
                self.assertEqual(
                    self.numbers(prd, SECOND_GROUP_REQ), SECOND_GROUP_CASES
                )

    def test_requirements_named_above_one_list_share_it(self):
        prd = two_groups(an_anchor)

        self.assertEqual(self.numbers(prd, FIRST_GROUP_SIBLING), FIRST_GROUP_CASES)

    def test_a_requirement_named_below_the_only_list_shares_it(self):
        prd = ONE_GROUP + an_anchor(A_LATE_REQ)

        self.assertEqual(self.numbers(prd, A_LATE_REQ), FIRST_GROUP_CASES)

    def test_a_requirement_named_in_the_label_of_a_list_gets_that_list(self):
        prd = ONE_GROUP + f"**Edge cases ({A_LATE_REQ}):**\n1. a late case\n"

        self.assertEqual(self.numbers(prd, A_LATE_REQ), [1])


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
            [not_defined(A_MISSING_TEST)],
        )

    def defines(self, text, name, path=A_TEST_FILE):
        """Return whether a tree holding one more file, of the given text, defines the traced name."""
        (self.root / path).write_text(text, encoding="utf-8")
        trace = (TraceItem(criterion=1, tests=(name,)), *a_complete_trace()[1:])
        gaps = self.gaps(a_traced_contract(*trace))
        (self.root / path).unlink()
        return gaps == []

    def test_a_test_is_a_name_before_a_parameter_list_or_after_a_definition_keyword_or_a_quoted_title_and_no_control_keyword(
        self,
    ):
        for shape, text, name in DEFINITIONS:
            with self.subTest(defined=shape):
                self.assertTrue(self.defines(text, name))
        for shape, text, name in NON_DEFINITIONS:
            with self.subTest(refused=shape):
                self.assertFalse(self.defines(text, name))

    def test_a_name_present_only_in_a_file_outside_the_test_globs_is_refused(self):
        self.assertFalse(
            self.defines(
                A_JAVA_TEST_CLASS, "showsPageOne", A_FILE_OUTSIDE_THE_TEST_GLOBS
            )
        )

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
