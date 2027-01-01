"""Unit suite for the pattern reader over the lines of a Java patch."""

import dataclasses
import time
import unittest

from records import java_patch
from records.java_patch import (
    MAX_LINE_CHARS,
    FileChange,
    Function,
    RuleCounts,
    added_tests,
    count_test_rules,
    declared_functions,
    declared_method,
    enclosing_functions,
    follows_naming_pattern,
    test_methods,
    touched_functions,
)

SOME_PATH = "src/main/java/org/example/owner/OwnerController.java"
TEST_PATH = "src/test/java/org/example/owner/OwnerControllerTests.java"
A_METHOD = "public String showOwner(int ownerId) {"
OPEN_METHOD = " \tpublic String showOwner(int ownerId) {"
CLOSE_METHOD = " \t}"
OVERSIZED = "x" * (MAX_LINE_CHARS + 1)


def a_change(
    path: str = SOME_PATH, *added: str, hunks: tuple[str, ...] = ()
) -> FileChange:
    return FileChange(
        path=path, new=False, added=added, removed=(), hunks=hunks, text=""
    )


def as_added(lines: list[str]) -> list[str]:
    """The source lines as hunk lines that add them."""
    return [f"+{line}" for line in lines]


class DeclaredMethod(unittest.TestCase):
    def test_a_record_is_no_method(self) -> None:
        self.assertIsNone(declared_method("record Owner(String lastName) {"))

    def test_a_signature_with_modifiers_names_its_method(self) -> None:
        self.assertEqual(declared_method(A_METHOD), "showOwner")

    def test_an_annotation_among_the_modifiers_names_its_method(self) -> None:
        line = "public @ResponseBody Vets showResourcesVetList(String name) {"

        self.assertEqual(declared_method(line), "showResourcesVetList")

    def test_a_generic_return_type_names_its_method(self) -> None:
        line = "List<Map<String, Owner>> findOwners(String lastName) {"

        self.assertEqual(declared_method(line), "findOwners")

    def test_a_call_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method("showOwner(ownerId);"))

    def test_an_assignment_from_a_call_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method("Owner owner = findOwner(ownerId);"))

    def test_a_call_on_an_object_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method("return owners.findById(ownerId);"))

    def test_a_statement_keyword_before_a_call_is_no_declaration(self) -> None:
        for line in (
            "return render(owner);",
            "new Owner(name);",
            "} else if (found) {",
        ):
            with self.subTest(line=line):
                self.assertIsNone(declared_method(line))

    def test_the_arm_of_a_wrapped_ternary_is_no_declaration(self) -> None:
        for arm in ("? showForm(model)", ": showList(model)"):
            with self.subTest(arm=arm):
                self.assertIsNone(declared_method(arm))

    def test_a_generic_method_names_its_method(self) -> None:
        for line in ("<T> T load(int id) {", "public <T> List<T> load(int id) {"):
            with self.subTest(line=line):
                self.assertEqual(declared_method(line), "load")

    def test_a_control_statement_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method("else if (found) {"))

    def test_a_constructor_is_no_method(self) -> None:
        self.assertIsNone(
            declared_method("public OwnerController(OwnerRepository owners) {")
        )

    def test_an_annotation_and_a_comment_are_no_declaration(self) -> None:
        for line in ('@GetMapping("/owners")', "// String showOwner(int id) {"):
            with self.subTest(line=line):
                self.assertIsNone(declared_method(line))

    def test_a_line_without_a_parenthesis_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method("private final OwnerRepository owners;"))

    def test_an_empty_line_is_no_declaration(self) -> None:
        self.assertIsNone(declared_method(""))


class RequestMappings(unittest.TestCase):
    def test_a_literal_path_is_appended_to_the_method_below_it(self) -> None:
        added = ['@GetMapping("/owners/{ownerId}")', A_METHOD]

        self.assertEqual(
            declared_functions(as_added(added)),
            [Function("showOwner", "GET /owners/{ownerId}")],
        )

    def test_a_constant_valued_path_shows_the_constants_value(self) -> None:
        added = [
            'private static final String SPECIALTIES_PATH = "/specialties.html";',
            "@GetMapping(SPECIALTIES_PATH)",
            "public String showSpecialties(Model model) {",
        ]

        self.assertEqual(
            declared_functions(as_added(added)),
            [Function("showSpecialties", "GET /specialties.html")],
        )

    def test_a_constant_declared_outside_the_change_shows_its_name(self) -> None:
        added = ["@PostMapping(value = EDIT_PATH)", A_METHOD]

        self.assertEqual(
            declared_functions(as_added(added)),
            [Function("showOwner", "POST EDIT_PATH")],
        )

    def test_a_request_mapping_shows_the_path_without_a_verb(self) -> None:
        added = ['@RequestMapping("/vets")', A_METHOD]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("showOwner", "/vets")]
        )

    def test_a_constant_of_another_class_shows_its_name(self) -> None:
        added = ["@GetMapping(Paths.OWNERS)", A_METHOD]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("showOwner", "GET OWNERS")]
        )

    def test_a_mapping_above_an_unchanged_class_prefixes_its_methods(self) -> None:
        hunks = [
            '+@RequestMapping("/owners")',
            " class OwnerController {",
            '+\t@GetMapping("/{ownerId}")',
            f"+\t{A_METHOD}",
        ]

        self.assertEqual(
            declared_functions(hunks), [Function("showOwner", "GET /owners/{ownerId}")]
        )

    def test_an_unchanged_method_is_not_declared_by_the_change(self) -> None:
        hunks = ['+@GetMapping("/owners")', f" {A_METHOD}"]

        self.assertEqual(declared_functions(hunks), [])

    def test_a_mapping_above_a_class_belongs_to_no_method(self) -> None:
        added = ['@RequestMapping("/owners")', "class OwnerController {", A_METHOD]

        self.assertEqual(declared_functions(as_added(added)), [Function("showOwner")])

    def test_other_annotations_between_keep_the_mapping(self) -> None:
        added = ['@GetMapping("/vets")', "@ResponseBody", A_METHOD]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("showOwner", "GET /vets")]
        )

    def test_a_line_of_a_text_block_declares_nothing(self) -> None:
        added = [
            '@Query("""',
            "SELECT count(v) FROM Visit v",
            "WHERE LOWER(v.description) LIKE :text",
            '""")',
            "int countMatching(String text);",
        ]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("countMatching")]
        )

    def test_a_text_block_that_opens_on_its_own_line_declares_nothing(self) -> None:
        added = [
            "String query =",
            '"""',
            "void looksLikeAMethod() {",
            '""";',
            "int countMatching(String text);",
        ]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("countMatching")]
        )

    def test_a_mapping_at_the_end_of_a_hunk_does_not_reach_the_next_hunk(self) -> None:
        hunks = [
            "@@ -10,2 +10,2 @@",
            ' @GetMapping("/owners/find")',
            "@@ -40,2 +40,3 @@",
            "+private Owner load(int ownerId) {",
        ]

        self.assertEqual(declared_functions(hunks), [Function("load")])

    def test_a_hunk_that_starts_inside_a_text_block_keeps_the_methods_after_it(
        self,
    ) -> None:
        hunks = [
            "@@ -10,3 +10,4 @@",
            " WHERE v.id > 0",
            ' """)',
            "+int countMatching(String text);",
        ]

        self.assertEqual(declared_functions(hunks), [Function("countMatching")])

    def test_a_second_top_level_type_does_not_take_the_first_types_prefix(
        self,
    ) -> None:
        added = [
            '@RequestMapping("/owners")',
            "class OwnerController {",
            "}",
            "class VetController {",
            '@GetMapping("/vets")',
            A_METHOD,
        ]

        self.assertEqual(
            declared_functions(as_added(added)), [Function("showOwner", "GET /vets")]
        )

    def test_a_nested_type_without_a_mapping_keeps_the_class_prefix(self) -> None:
        added = [
            '@RequestMapping("/owners/{ownerId}")',
            "class OwnerController {",
            "\trecord Form(String lastName) {",
            "\t}",
            '@GetMapping("/edit")',
            A_METHOD,
        ]

        self.assertEqual(
            declared_functions(as_added(added)),
            [Function("showOwner", "GET /owners/{ownerId}/edit")],
        )

    def test_a_mapping_is_used_once(self) -> None:
        added = ['@GetMapping("/vets")', A_METHOD, "private int count(int page) {"]

        self.assertEqual(
            [function.mapping for function in declared_functions(as_added(added))],
            ["GET /vets", None],
        )

    def test_a_method_without_a_mapping_carries_none(self) -> None:
        self.assertEqual(
            declared_functions(as_added([A_METHOD])), [Function("showOwner")]
        )

    def test_no_added_line_declares_nothing(self) -> None:
        self.assertEqual(declared_functions([]), [])

    def test_an_oversized_line_is_left_unread(self) -> None:
        self.assertEqual(declared_functions(as_added([f"String {OVERSIZED}() {{"])), [])


class EnclosingFunctions(unittest.TestCase):
    def test_a_line_changed_inside_a_method_names_it(self) -> None:
        hunks = ["@@ -1,3 +1,4 @@", OPEN_METHOD, "+\t\taudit(ownerId);", CLOSE_METHOD]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_a_line_changed_inside_a_text_block_names_no_method(self) -> None:
        hunks = [
            "@@ -1,4 +1,5 @@",
            ' \t@Query("""',
            " \tSELECT count(v) FROM Visit v",
            "+\tWHERE v.id > 0",
            ' \t""")',
        ]

        self.assertEqual(enclosing_functions(hunks), [])

    def test_a_hunk_that_starts_inside_a_text_block_names_the_method_after_it(
        self,
    ) -> None:
        hunks = [
            "@@ -1,5 +1,6 @@",
            ' \t""")',
            OPEN_METHOD,
            "+\t\taudit(ownerId);",
            CLOSE_METHOD,
        ]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_a_method_whose_signature_wraps_is_named(self) -> None:
        hunks = [
            "@@ -1,4 +1,5 @@",
            " \tpublic String processFindForm(int page, Owner owner,",
            " \t\t\tModel model) {",
            "+\t\tpage = clamp(page);",
            CLOSE_METHOD,
        ]

        self.assertEqual(enclosing_functions(hunks), ["processFindForm"])

    def test_a_line_after_a_declaration_without_a_body_names_no_method(self) -> None:
        hunks = ["@@ -1,1 +1,2 @@", " \tOwner findById(int id);", "+\t// a note"]

        self.assertEqual(enclosing_functions(hunks), [])

    def test_a_line_removed_inside_a_method_names_it(self) -> None:
        hunks = ["@@ -1,3 +1,2 @@", OPEN_METHOD, "-\t\taudit(ownerId);", CLOSE_METHOD]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_a_line_added_after_the_closing_brace_names_no_method(self) -> None:
        hunks = [
            "@@ -1,3 +1,4 @@",
            OPEN_METHOD,
            " \t\treturn VIEW;",
            CLOSE_METHOD,
            "+\tprivate int visits;",
        ]

        self.assertEqual(enclosing_functions(hunks), [])

    def test_a_nested_block_closing_keeps_the_method_open(self) -> None:
        hunks = [
            "@@ -1,5 +1,6 @@",
            OPEN_METHOD,
            " \t\tif (found) {",
            " \t\t}",
            "+\t\taudit(ownerId);",
            CLOSE_METHOD,
        ]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_a_method_the_change_declares_is_not_an_existing_one(self) -> None:
        hunks = [
            "@@ -1,0 +1,3 @@",
            "+\tpublic String showOwner(int ownerId) {",
            "+\t\treturn VIEW;",
            "+\t}",
        ]

        self.assertEqual(enclosing_functions(hunks), [])

    def test_a_new_hunk_starts_outside_any_method(self) -> None:
        hunks = [
            "@@ -1,1 +1,1 @@",
            OPEN_METHOD,
            "@@ -9,0 +9,1 @@",
            "+\tprivate int visits;",
        ]

        self.assertEqual(enclosing_functions(hunks), [])

    def test_a_method_is_named_once(self) -> None:
        hunks = [
            "@@ -1,2 +1,3 @@",
            OPEN_METHOD,
            "+\t\tone();",
            "+\t\ttwo();",
            CLOSE_METHOD,
        ]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_an_oversized_line_is_left_unread(self) -> None:
        hunks = ["@@ -1,2 +1,3 @@", OPEN_METHOD, f"+{OVERSIZED}", "+\t\tone();"]

        self.assertEqual(enclosing_functions(hunks), ["showOwner"])

    def test_no_hunk_names_no_method(self) -> None:
        self.assertEqual(enclosing_functions([]), [])


class TouchedFunctions(unittest.TestCase):
    def test_declared_methods_come_before_the_existing_ones(self) -> None:
        change = a_change(
            SOME_PATH,
            "\tprivate int clamp(int page) {",
            "\t\tpage = clamp(page);",
            hunks=(
                "@@ -1,2 +1,6 @@",
                OPEN_METHOD,
                "+\t\tpage = clamp(page);",
                CLOSE_METHOD,
                "+\tprivate int clamp(int page) {",
            ),
        )

        self.assertEqual(
            touched_functions(change),
            [Function("clamp"), Function("showOwner", declared=False)],
        )


class AddedTestMethods(unittest.TestCase):
    def test_a_mark_on_the_methods_own_line_is_read(self) -> None:
        added = ["@Test void theOwnerShouldLoad() {", "}", "void helper() {"]

        self.assertEqual(test_methods(added), [("theOwnerShouldLoad", False)])

    def test_a_test_and_a_parameterized_test_are_told_apart(self) -> None:
        added = [
            "@Test",
            "void theOwnerShouldBeFound() {",
            "@ParameterizedTest",
            "@ValueSource(ints = { 0, -1 })",
            "void thePageShouldBeClamped(int page) {",
        ]

        self.assertEqual(
            test_methods(added),
            [("theOwnerShouldBeFound", False), ("thePageShouldBeClamped", True)],
        )

    def test_a_method_without_a_test_mark_is_no_test(self) -> None:
        self.assertEqual(test_methods(["void setUp() {"]), [])

    def test_a_mark_counts_for_one_method(self) -> None:
        added = ["@Test", "void theOwnerShouldBeFound() {", "void helper() {"]

        self.assertEqual(test_methods(added), [("theOwnerShouldBeFound", False)])

    def test_tests_are_read_from_test_files_only(self) -> None:
        marked = ("@Test", "void theOwnerShouldBeFound() {")
        changes = [a_change(SOME_PATH, *marked), a_change(TEST_PATH, *marked)]

        self.assertEqual(
            added_tests(changes),
            [
                java_patch.AddedTest(
                    "OwnerControllerTests", "theOwnerShouldBeFound", False
                )
            ],
        )

    def test_no_added_line_holds_no_test(self) -> None:
        self.assertEqual(test_methods([]), [])


class NamingPattern(unittest.TestCase):
    def test_a_subject_should_outcome_name_follows_it(self) -> None:
        self.assertTrue(follows_naming_pattern("theOwnerShouldBeFound"))

    def test_a_name_without_should_does_not(self) -> None:
        self.assertFalse(follows_naming_pattern("theOwnerIsFound"))

    def test_a_name_for_the_method_under_test_does_not(self) -> None:
        self.assertFalse(follows_naming_pattern("processFindFormWithPageBelowOne"))


class CountedTestRules(unittest.TestCase):
    def counts(self, *added: str) -> RuleCounts:
        return count_test_rules([a_change(TEST_PATH, *added)])

    def test_one_change_counts_as_one_run(self) -> None:
        self.assertEqual(self.counts(), RuleCounts(runs=1))

    def test_tests_are_counted_with_their_kind_and_their_naming(self) -> None:
        counts = self.counts(
            "@Test",
            "void theOwnerShouldBeFound() {",
            "@ParameterizedTest",
            "void pageBelowOne(int page) {",
        )

        self.assertEqual(
            (counts.tests, counts.parameterized, counts.named_by_pattern), (2, 1, 1)
        )

    def test_a_declared_constant_is_counted_and_its_value_is_not_unnamed(self) -> None:
        counts = self.counts('private static final String SOME_NAME = "Franklin";')

        self.assertEqual((counts.constants, counts.unnamed_values), (1, 0))

    def test_a_string_in_a_statement_is_an_unnamed_value(self) -> None:
        counts = self.counts('owner.setLastName("Franklin");')

        self.assertEqual(counts.unnamed_values, 1)

    def test_a_request_path_a_redirect_and_a_view_name_are_not_unnamed_values(
        self,
    ) -> None:
        counts = self.counts(
            'mockMvc.perform(get("/owners/1"));',
            'view().name("redirect:/owners/1");',
            'view().name("owners/ownerDetails");',
        )

        self.assertEqual(counts.unnamed_values, 0)

    def test_an_empty_string_is_not_an_unnamed_value(self) -> None:
        self.assertEqual(self.counts('owner.setCity("");').unnamed_values, 0)

    def test_a_string_in_an_annotation_is_not_counted(self) -> None:
        self.assertEqual(self.counts('@CsvSource({ "0", "-1" })').unnamed_values, 0)

    def test_a_constant_of_a_generic_type_is_counted(self) -> None:
        line = "private static final Map<String, Owner> SOME_OWNERS = Map.of();"

        self.assertEqual(self.counts(line).constants, 1)

    def test_lines_of_mostly_blanks_are_read_at_once(self) -> None:
        line = f"static final {' ' * 480}!"
        started = time.monotonic()

        counts = self.counts(*[line] * 40)

        self.assertEqual(counts.constants, 0)
        self.assertLess(time.monotonic() - started, 2)

    def test_a_mocked_bean_annotation_counts_as_a_mock_set_up(self) -> None:
        counts = self.counts("@MockitoBean", "@MockBean")

        self.assertEqual(counts.mock_setups, 2)

    def test_another_annotation_sets_up_no_mock(self) -> None:
        counts = self.counts("@Autowired")

        self.assertEqual(counts.mock_setups, 0)

    def test_mock_set_ups_are_counted_per_call(self) -> None:
        counts = self.counts("given(owners.findById(1)).willReturn(mock(Owner.class));")

        self.assertEqual(counts.mock_setups, 2)

    def test_fluent_assertions_are_counted(self) -> None:
        self.assertEqual(
            self.counts("assertThat(owner).isNotNull();").fluent_assertions, 1
        )

    def test_a_phase_comment_is_counted(self) -> None:
        self.assertEqual(self.counts("// given", "// the owner").phase_comments, 1)

    def test_production_lines_are_not_counted(self) -> None:
        change = a_change(SOME_PATH, 'owner.setLastName("Franklin");')

        self.assertEqual(count_test_rules([change]), RuleCounts(runs=1))

    def test_an_unclosed_string_is_no_value(self) -> None:
        self.assertEqual(self.counts('owner.setLastName("Franklin);').unnamed_values, 0)

    def test_an_oversized_line_is_left_unread(self) -> None:
        self.assertEqual(self.counts(f'set("{OVERSIZED}");').unnamed_values, 0)

    def test_counts_add_field_by_field(self) -> None:
        one = RuleCounts(runs=1, tests=2, constants=3)

        self.assertEqual(
            one.plus(one),
            RuleCounts(
                **{name: 2 * value for name, value in dataclasses.asdict(one).items()}
            ),
        )


class Areas(unittest.TestCase):
    def test_a_path_is_placed_by_its_maven_directory(self) -> None:
        placed = {
            "docs/prd.md": java_patch.AREA_DOCS,
            TEST_PATH: java_patch.AREA_TEST,
            SOME_PATH: java_patch.AREA_CODE,
            "src/main/resources/templates/vets/vetList.html": java_patch.AREA_RESOURCE,
            "build.gradle": java_patch.AREA_OTHER,
        }

        self.assertEqual({path: a_change(path).area for path in placed}, placed)

    def test_a_file_is_named_with_and_without_its_directory(self) -> None:
        change = a_change(SOME_PATH)

        self.assertEqual(
            (change.name, change.short, change.stem),
            ("OwnerController.java", "owner/OwnerController.java", "OwnerController"),
        )


if __name__ == "__main__":
    unittest.main()
