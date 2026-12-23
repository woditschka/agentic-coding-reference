"""The feature model's classification and numstat folding over a synthetic layout."""

import shutil
import subprocess
import unittest
from dataclasses import replace
from pathlib import Path

from changeset.git_facts import ChangeSet
from grading.config import NAMED_MODULE_LAYOUTS, Layout, ModuleRule, validate_review
from grading.features import (
    basis_files,
    classify_kind,
    delta_numstat,
    diff_features,
    hunkless_text_paths,
    is_sensitive,
    module_of,
    parse_numstat,
    review_kind,
    security_surface_paths,
    tree_files,
)

from tests.built_repository import History, Repo
from tests.folders import work_in

# An external diff driver or text converter that hides every change it is asked to show.
A_COMMAND_THAT_PRINTS_NOTHING = shutil.which("true") or "/usr/bin/true"
A_PROBE = r"@\w+Mapping\("
A_SOURCE_FILE = "app/src/main/code/pkg/file.ext"
ITS_TEST = "app/src/test/code/pkg/file_test.ext"
A_SIBLING_MODULE_FILE = "lib/src/main/code/pkg/file.ext"
A_ROOT_TREE_FILE = "src/main/code/pkg/file.ext"
A_ROOT_TREE_TEST = "src/test/code/pkg/sub/file.ext"
A_FILE_OUTSIDE_THE_TREE = "app/notes.ext"
A_PROD_ROW = (3, 1, "src/m.txt")
A_TEST_ROW = (2, 2, "a_test.txt")
A_DOCS_ROW = (40, 0, "docs/x.md")
A_CONFIG_ROW = (5, 0, "c.toml")
A_CONFIG_ROW_UNDER_A_PROD_ROOT = (6, 0, "src/app.toml")
ANOTHER_PROD_ROW = (2, 0, "src/n.txt")
A_BINARY_ROW = ("-", "-", "src/blob.bin")
AN_UNDOCUMENTED_ROW = ("weird", "?", "src/m.txt")
A_SENSITIVE_ROW = (1, 0, "src/auth/k.txt")
A_ROW_WITH_A_LINE_SEPARATOR = (4, 0, "src/a\u2028b.txt")
A_FORM_FEED = "\x0c"
A_MEMBER_PATH = "../product-api"


def numstat(*rows):
    return "".join(f"{added}\t{deleted}\t{path}\n" for added, deleted, path in rows)


def changed_lines(*rows):
    return sum(added + deleted for added, deleted, _ in rows)


def a_layout():
    return Layout(
        test_globs=("**/*_test.txt", "*_test.txt"),
        prod_roots=("src/",),
        sensitive=("**/auth/**",),
        module_rules=(),
        extra_reviewers=(),
        review={},
        conventions={},
    )


def a_review_config():
    return validate_review({"docs": ["*.md"], "config": ["*.toml"]}, ())


def a_changeset(base, head, tip=None):
    return ChangeSet(base, head, tip, "commit", None, ())


def module_under(strategy, path):
    """Derive the path's module through one rule that matches everything."""
    layout = replace(a_layout(), module_rules=(ModuleRule("*", strategy),))
    return module_of(path, layout)


class SourceTreeClassification(unittest.TestCase):
    """What the layout alone says about a path: its tree, and the sensitive overlay."""

    def test_a_test_under_a_production_root_is_a_test(self):
        self.assertEqual(classify_kind("src/orders/a_test.txt", a_layout()), "test")
        self.assertEqual(classify_kind("src/orders/a.txt", a_layout()), "prod")

    def test_a_path_no_rule_names_is_unknown_and_never_production(self):
        self.assertEqual(classify_kind("notes.dat", a_layout()), "unknown")

    def test_production_code_and_its_test_are_both_sensitive(self):
        for path in ("src/auth/a.txt", "src/auth/a_test.txt"):
            with self.subTest(path=path):
                self.assertTrue(is_sensitive(path, a_layout()))
        self.assertFalse(is_sensitive("src/orders/a.txt", a_layout()))


class ReviewKind(unittest.TestCase):
    def test_precedence_is_docs_test_config_prod_unknown(self):
        cases = [
            ("docs/x.md", "docs"),
            ("a_test.txt", "test"),
            ("c.toml", "config"),
            ("src/m.txt", "prod"),
            ("notes.dat", "unknown"),
            ("src/notes.md", "docs"),
        ]
        for path, kind in cases:
            with self.subTest(path=path):
                self.assertEqual(review_kind(path, a_layout(), a_review_config()), kind)


class DocsClassification(unittest.TestCase):
    """A docs glob over a whole directory, as the default layout declares it."""

    def setUp(self):
        self.review = validate_review({"docs": ["docs/**", "*.md"]}, ())

    def kind(self, path):
        return review_kind(path, a_layout(), self.review)

    def test_a_documentation_file_type_under_the_glob_is_docs(self):
        for path in (
            "docs/guide.md",
            "docs/notes.TXT",
            "docs/images/flow.drawio",
            "docs/site/intro.mdx",
            "docs/images/sequence.puml",
            "docs/images/shot.webp",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.kind(path), "docs")

    def test_a_page_or_a_table_a_build_may_consume_is_not_docs(self):
        for path in ("docs/site/index.html", "docs/data/prices.csv"):
            with self.subTest(path=path):
                self.assertEqual(self.kind(path), "unknown")

    def test_a_script_or_source_file_under_the_glob_is_not_docs(self):
        for path in ("docs/install.sh", "docs/tools/gen.ext", "docs/Makefile"):
            with self.subTest(path=path):
                self.assertEqual(self.kind(path), "unknown")

    def test_a_data_file_under_the_glob_takes_its_other_classification(self):
        review = validate_review({"docs": ["docs/**"], "config": ["*.toml"]}, ())

        self.assertEqual(review_kind("docs/site.toml", a_layout(), review), "config")


class HunklessTextPaths(unittest.TestCase):
    DIFF = "--- a/src/a.txt\n+++ b/src/a.txt\n@@ -1,0 +2 @@\n+two\n"

    def test_a_counted_file_the_diff_shows_is_not_named(self):
        rows = [{"path": "src/a.txt", "added": 1, "deleted": 0}]

        self.assertEqual(hunkless_text_paths(rows, self.DIFF), [])

    def test_a_counted_file_with_no_hunk_is_named(self):
        rows = [
            {"path": "src/a.txt", "added": 1, "deleted": 0},
            {"path": "src/hidden.txt", "added": 4, "deleted": 2},
        ]

        self.assertEqual(hunkless_text_paths(rows, self.DIFF), ["src/hidden.txt"])

    def test_a_binary_file_and_an_unchanged_rename_side_are_not_named(self):
        rows = [
            {"path": "src/blob.bin", "added": None, "deleted": None},
            {"path": "src/old.txt", "added": 0, "deleted": 0},
        ]

        self.assertEqual(hunkless_text_paths(rows, ""), [])


class NamedModuleLayouts(unittest.TestCase):
    def test_maven_and_gradle_derive_the_module_root(self):
        self.assertEqual(module_under("maven", A_SOURCE_FILE), "app/src")
        self.assertEqual(module_under("gradle", A_SOURCE_FILE), "app/src")

    def test_a_prod_file_and_its_test_derive_one_module(self):
        self.assertEqual(
            module_under("gradle", A_SOURCE_FILE), module_under("gradle", ITS_TEST)
        )
        self.assertNotEqual(
            module_under("gradle", A_SOURCE_FILE),
            module_under("gradle", A_SIBLING_MODULE_FILE),
        )

    def test_a_repo_root_tree_derives_the_module_root_without_a_prefix(self):
        self.assertEqual(module_under("gradle", A_ROOT_TREE_FILE), "src")
        self.assertEqual(module_under("gradle", A_ROOT_TREE_TEST), "src")

    def test_a_named_layout_falls_back_to_the_parent_directory(self):
        self.assertEqual(module_under("maven", A_FILE_OUTSIDE_THE_TREE), "app")

    def test_an_unparticipating_group_falls_back_to_the_parent_directory(self):
        self.assertEqual(module_under("regex:a/foo(bar)?", "a/foox"), "a")

    def test_an_empty_capture_falls_back_to_the_parent_directory(self):
        self.assertEqual(module_under("regex:(x*)", "a/bc.ext"), "a")

    def test_every_name_equals_its_expanded_regex(self):
        paths = (A_SOURCE_FILE, "lib/src/test/code/pkg/file_test.ext", "settings.ext")
        for name, pattern in NAMED_MODULE_LAYOUTS.items():
            for path in paths:
                with self.subTest(name=name, path=path):
                    self.assertEqual(
                        module_under(name, path), module_under(f"regex:{pattern}", path)
                    )


class ModuleStrategies(unittest.TestCase):
    """The rules a layout names by shape: the folder, or the segment after a prefix."""

    def test_the_folder_of_a_file_is_its_module(self):
        self.assertEqual(module_under("dir", "src/orders/a.txt"), "src/orders")

    def test_a_file_in_no_folder_is_its_own_module(self):
        self.assertEqual(module_under("dir", "a.txt"), "a.txt")

    def test_the_segment_after_the_prefix_is_the_module_however_deep_the_file(self):
        module = module_under("first-segment-after:src/", "src/orders/api/a.txt")

        self.assertEqual(module, "src/orders")

    def test_a_prefix_with_nothing_after_it_names_no_module(self):
        self.assertIsNone(module_under("first-segment-after:src/", "src/"))


class ModuleRuleChoice(unittest.TestCase):
    """Which of a layout's module rules decides for a path."""

    def test_the_first_rule_that_matches_decides(self):
        rules = (ModuleRule("src/api/**", "first-segment-after:src/"),)
        rules += (ModuleRule("src/**", "dir"),)
        layout = replace(a_layout(), module_rules=rules)

        self.assertEqual(module_of("src/api/v1/a.txt", layout), "src/api")
        self.assertEqual(module_of("src/orders/v1/a.txt", layout), "src/orders/v1")

    def test_a_path_no_rule_matches_has_no_module(self):
        layout = replace(a_layout(), module_rules=(ModuleRule("src/**", "dir"),))

        self.assertIsNone(module_of("docs/a.txt", layout))


class PlanBasis(unittest.TestCase):
    """The files a review plan carries, each with its classification."""

    LARGEST_CARRIED = 25

    def basis_of(self, count):
        file = {"path": "src/auth/a.txt", "module": "src/auth", "sensitive": True}
        return basis_files({"files": [file] * count}, a_layout(), a_review_config())

    def test_a_file_carries_its_review_kind_module_and_sensitivity(self):
        self.assertEqual(
            self.basis_of(1),
            [
                {
                    "path": "src/auth/a.txt",
                    "review_kind": "prod",
                    "module": "src/auth",
                    "sensitive": True,
                }
            ],
        )

    def test_the_largest_diff_is_carried_whole(self):
        self.assertEqual(len(self.basis_of(self.LARGEST_CARRIED)), self.LARGEST_CARRIED)

    def test_a_larger_diff_is_not_carried(self):
        self.assertIsNone(self.basis_of(self.LARGEST_CARRIED + 1))

    def test_an_unread_diff_is_not_carried(self):
        self.assertIsNone(basis_files({"files": None}, a_layout(), a_review_config()))


class TreesOfAFixDelta(unittest.TestCase):
    """The two snapshots a fix cycle compares, named by an agent's record."""

    def test_a_name_that_is_no_object_id_yields_no_delta_and_no_files(self):
        self.assertIsNone(delta_numstat("HEAD", "HEAD", ()))
        self.assertIsNone(tree_files("HEAD", "HEAD", ()))


class ParseNumstat(unittest.TestCase):
    def fold(self, numstat):
        return parse_numstat(numstat, a_layout(), a_review_config())

    def test_only_prod_and_test_lines_count_toward_the_size(self):
        # The size metric classifies by tree, so a config file under a
        # production root counts while its review kind stays config.
        rows = (
            A_PROD_ROW,
            A_TEST_ROW,
            A_DOCS_ROW,
            A_CONFIG_ROW,
            A_CONFIG_ROW_UNDER_A_PROD_ROOT,
        )

        out = self.fold(numstat(*rows))

        self.assertEqual(
            out["lines"],
            changed_lines(A_PROD_ROW, A_TEST_ROW, A_CONFIG_ROW_UNDER_A_PROD_ROOT),
        )
        self.assertEqual(out["paths"], [path for _, _, path in rows])
        self.assertEqual(out["kinds"][-1], "config")
        self.assertFalse(out["binary"])

    def test_a_binary_row_flags_and_does_not_count(self):
        out = self.fold(numstat(A_BINARY_ROW, A_PROD_ROW))

        self.assertTrue(out["binary"])
        self.assertEqual(out["lines"], changed_lines(A_PROD_ROW))

    def test_an_undocumented_shape_keeps_the_path_and_counts_nothing(self):
        out = self.fold(numstat(AN_UNDOCUMENTED_ROW, ANOTHER_PROD_ROW))

        self.assertEqual(out["lines"], changed_lines(ANOTHER_PROD_ROW))
        self.assertEqual(out["paths"], [AN_UNDOCUMENTED_ROW[2], ANOTHER_PROD_ROW[2]])

    def test_a_path_holding_a_line_separator_stays_one_row(self):
        out = self.fold(numstat(A_ROW_WITH_A_LINE_SEPARATOR, ANOTHER_PROD_ROW))

        self.assertEqual(
            out["paths"], [A_ROW_WITH_A_LINE_SEPARATOR[2], ANOTHER_PROD_ROW[2]]
        )
        self.assertEqual(
            out["lines"],
            changed_lines(A_ROW_WITH_A_LINE_SEPARATOR, ANOTHER_PROD_ROW),
        )

    def test_a_sensitive_path_flags_the_delta(self):
        self.assertTrue(self.fold(numstat(A_SENSITIVE_ROW))["sensitive"])


def a_source_and_a_test(top: Path) -> str:
    """Return the one commit, which holds a source file and a test file."""
    repo = Repo(top / "repo").init()
    repo.write("src/a.txt", "one\ntwo\n")
    repo.write("a_test.txt", "check\n")
    return repo.commit("base")


A_SOURCE_AND_A_TEST = History(a_source_and_a_test)


class DiffFeatures(unittest.TestCase):
    """The row over a real repository: one prod file, its test, a binary, and a doc."""

    def setUp(self):
        top, self.base = A_SOURCE_AND_A_TEST.copy_for(self)
        self.repo = Repo(top / "repo")
        work_in(self, self.repo.path)

    def test_the_row_derives_its_totals_from_the_classified_files(self):
        self.repo.write("src/a.txt", "one\ntwo\nthree\n")
        self.repo.write("a_test.txt", "check\nagain\n")
        (self.repo.path / "src" / "blob.bin").write_bytes(b"\x00\x01")
        self.repo.write("docs/x.md", "# x\n")
        head = self.repo.commit("change")

        row = diff_features(
            a_layout(),
            a_review_config(),
            [a_changeset(self.base, head, tip=head)],
            churn=True,
        )

        self.assertEqual(
            [f["path"] for f in row["files"]],
            ["a_test.txt", "docs/x.md", "src/a.txt", "src/blob.bin"],
        )
        self.assertEqual((row["prod_lines"], row["test_lines"]), (1, 1))
        self.assertEqual(row["test_prod_ratio"], 1.0)
        self.assertEqual((row["binary_files"], row["hunks"]), (1, 3))
        self.assertEqual(row["unknown_paths"], ["docs/x.md"])
        self.assertEqual((row["modules"], row["module_count"]), ([], 0))
        self.assertEqual(row["churn"], {"commits": 1, "authors": 1})

    def features_of_the_worktree(self, review=None):
        self.repo.git("add", "-A")
        tree = self.repo.git("write-tree")
        return diff_features(
            a_layout(),
            review or a_review_config(),
            [a_changeset(self.base, tree)],
            churn=False,
        )

    def test_an_external_diff_driver_hides_no_hunk_from_the_probe(self):
        review = validate_review({"security_surface": ["exec\\("]}, ())
        self.repo.write("src/a.txt", "one\ntwo\nexec(cmd)\n")
        self.repo.git("config", "diff.external", A_COMMAND_THAT_PRINTS_NOTHING)

        row = self.features_of_the_worktree(review)

        self.assertEqual(row["hunks"], 1)
        self.assertEqual(row["security_surface_paths"], ["src/a.txt"])

    def test_a_form_feed_before_hunk_mimicking_content_adds_no_hunk(self):
        self.repo.write("src/a.txt", f"one\ntwo\nx{A_FORM_FEED}@@ -1 +1 @@\n")

        row = self.features_of_the_worktree(a_review_config())

        self.assertEqual(row["hunks"], 1)

    def test_a_listing_the_diff_does_not_back_yields_the_null_row(self):
        self.repo.write("src/a.txt", "one\ntwo\nthree\n")
        self.repo.git("add", "-A")
        tree = self.repo.git("write-tree")
        from grading import features as module

        self.addCleanup(setattr, module, "_unified_of", module._unified_of)
        module._unified_of = lambda _changeset: ""

        row = diff_features(
            a_layout(), a_review_config(), [a_changeset(self.base, tree)], churn=False
        )

        self.assertEqual(set(row.values()), {None})

    def test_a_move_out_of_a_sensitive_directory_keeps_the_flag(self):
        self.repo.write("src/auth/k.txt", "a\nb\nc\nd\n")
        self.base = self.repo.commit("sensitive")
        (self.repo.path / "src" / "plain").mkdir()
        self.repo.git("mv", "src/auth/k.txt", "src/plain/k.txt")

        row = self.features_of_the_worktree()

        self.assertEqual(row["sensitive_paths"], ["src/auth/k.txt"])
        self.assertIn("src/plain/k.txt", [f["path"] for f in row["files"]])

    def test_a_move_from_docs_into_production_reads_as_production(self):
        review = validate_review({"docs": ["docs/**"]}, ())
        self.repo.write("docs/a.txt", "a\nb\nc\nd\n")
        self.base = self.repo.commit("doc")
        self.repo.git("mv", "docs/a.txt", "src/b.txt")
        self.repo.git("add", "-A")
        tree = self.repo.git("write-tree")

        delta = parse_numstat(delta_numstat(self.base, tree, ()), a_layout(), review)

        self.assertEqual(delta["paths"], ["src/b.txt", "docs/a.txt"])
        self.assertEqual(delta["kinds"], ["prod", "docs"])
        self.assertEqual(tree_files(self.base, tree, ()), ["docs/a.txt", "src/b.txt"])

    def test_a_nested_repository_counts_as_a_binary_file(self):
        nested = self.repo.path / "src" / "nested"
        nested.mkdir()
        for args in (
            ("init", "-q"),
            ("config", "user.email", "t@example.com"),
            ("config", "user.name", "t"),
            ("commit", "-q", "--allow-empty", "-m", "inner"),
        ):
            subprocess.run(["git", "-C", str(nested), *args], check=True)

        row = self.features_of_the_worktree()

        self.assertEqual(row["binary_files"], 1)

    def test_no_churn_tip_leaves_churn_null(self):
        row = diff_features(
            a_layout(),
            a_review_config(),
            [a_changeset(self.base, self.base)],
            churn=False,
        )

        self.assertIsNone(row["churn"])
        self.assertEqual(row["files_changed"], 0)

    def test_tree_files_lists_the_paths_changed_since_the_base(self):
        self.repo.write("src/a.txt", "one\ntwo\nthree\n")
        self.repo.git("add", "-A")
        tree = self.repo.git("write-tree")

        self.assertEqual(tree_files(self.base, tree, ()), ["src/a.txt"])

    def test_a_path_git_cannot_decode_fails_the_read_closed(self):
        blob = self.repo.git("hash-object", "-w", "--stdin", input="x\n")
        subprocess.run(
            [
                b"git",
                b"-C",
                bytes(self.repo.path),
                b"update-index",
                b"--add",
                b"--cacheinfo",
                b"100644," + blob.encode() + b",caf\xe9.txt",
            ],
            check=True,
            capture_output=True,
        )
        tree = self.repo.git("write-tree")

        self.assertIsNone(tree_files(self.base, tree, ()))

    def test_an_unresolved_base_yields_the_null_row(self):
        row = diff_features(
            a_layout(), a_review_config(), [a_changeset(None, "head")], churn=False
        )

        self.assertEqual(set(row.values()), {None})
        self.assertIn("security_surface_paths", row)


class SecuritySurfaceProbe(unittest.TestCase):
    DIFF = (
        "diff --git a/src/app/handler.txt b/src/app/handler.txt\n"
        "--- a/src/app/handler.txt\n+++ b/src/app/handler.txt\n@@ -1,0 +1,2 @@\n"
        '+@GetMapping("/owners")\n+int x = 1;\n'
        "diff --git a/src/app/handler_test.txt b/src/app/handler_test.txt\n"
        "--- a/src/app/handler_test.txt\n+++ b/src/app/handler_test.txt\n@@ -1,0 +1,1 @@\n"
        '+@GetMapping("/nope")\n'
        "diff --git a/src/app/quiet.txt b/src/app/quiet.txt\n"
        "--- a/src/app/quiet.txt\n+++ b/src/app/quiet.txt\n@@ -1,0 +1,1 @@\n+int y = 2;\n"
    )

    @staticmethod
    def kind_of(path):
        return "test" if path.endswith("_test.txt") else "prod"

    def test_hits_only_production_files(self):
        hits = security_surface_paths(self.DIFF, [A_PROBE], self.kind_of)

        self.assertEqual(hits, ["src/app/handler.txt"])

    def test_header_mimicking_content_cannot_reroute_the_probe(self):
        diff = (
            "diff --git a/src/app/h.txt b/src/app/h.txt\n"
            "--- a/src/app/h.txt\n+++ b/src/app/h.txt\n@@ -1,0 +1,2 @@\n"
            '+++ b/README.md\n+@GetMapping("/x")\n'
        )

        hits = security_surface_paths(diff, [A_PROBE], self.kind_of)

        self.assertEqual(hits, ["src/app/h.txt"])

    def test_a_form_feed_before_header_mimicking_content_hides_no_later_line(self):
        diff = (
            "diff --git a/src/app/h.txt b/src/app/h.txt\n"
            "--- a/src/app/h.txt\n+++ b/src/app/h.txt\n@@ -1,0 +1,2 @@\n"
            f'+int x = 1;{A_FORM_FEED}diff \n+@GetMapping("/x")\n'
        )

        hits = security_surface_paths(diff, [A_PROBE], self.kind_of)

        self.assertEqual(hits, ["src/app/h.txt"])

    def test_a_removed_match_hits_like_an_added_one(self):
        diff = (
            "diff --git a/src/a.txt b/src/a.txt\n--- a/src/a.txt\n+++ b/src/a.txt\n"
            "@@ -1,2 +1,1 @@\n-@PreAuthorize(x)\n context\n"
        )

        hits = security_surface_paths(diff, [r"@PreAuthorize"], self.kind_of)

        self.assertEqual(hits, ["src/a.txt"])

    def test_a_deleted_production_file_still_hits(self):
        diff = (
            "diff --git a/src/a.txt b/src/a.txt\n--- a/src/a.txt\n+++ /dev/null\n"
            "@@ -1,2 +0,0 @@\n-@PreAuthorize(x)\n-body\n"
        )

        hits = security_surface_paths(diff, [r"@PreAuthorize"], self.kind_of)

        self.assertEqual(hits, ["src/a.txt"])

    def test_an_empty_probe_hits_nothing(self):
        self.assertEqual(security_surface_paths(self.DIFF, [], self.kind_of), [])


def a_change_in_both_repositories(top: Path) -> dict[str, tuple[str, str]]:
    """Return the base and the head commit of the project and of the member."""
    commits = {}
    for name, folder in (("project", "product"), ("member", "product-api")):
        repo = Repo(top / folder).init()
        # Content of its own: a read in the wrong repository finds other objects.
        repo.write("src/a.txt", f"{name}\n")
        base = repo.commit("base")
        repo.write("src/a.txt", f"{name}\nchanged\n")
        commits[name] = (base, repo.commit("change"))
    return commits


A_CHANGE_IN_BOTH_REPOSITORIES = History(a_change_in_both_repositories)


class WorkspaceDiffFeatures(unittest.TestCase):
    """A project repository and a sibling member, each with one committed base and one changed file."""

    def setUp(self):
        top, commits = A_CHANGE_IN_BOTH_REPOSITORIES.copy_for(self)
        self.project_base, self.project_head = commits["project"]
        self.member_base, self.member_head = commits["member"]
        self.member = Repo(top / "product-api")
        work_in(self, top / "product")

    def sets(self):
        project = a_changeset(
            self.project_base, self.project_head, tip=self.project_head
        )
        member = replace(
            a_changeset(self.member_base, self.member_head, tip=self.member_head),
            member_path=A_MEMBER_PATH,
        )
        return [project, member]

    def test_the_row_spells_a_members_files_from_the_project_and_sums_both(self):
        layout = a_layout()
        layout = replace(
            layout, prod_roots=(*layout.prod_roots, f"{A_MEMBER_PATH}/src/")
        )

        row = diff_features(layout, a_review_config(), self.sets(), churn=True)

        self.assertEqual(
            [f["path"] for f in row["files"]],
            [f"{A_MEMBER_PATH}/src/a.txt", "src/a.txt"],
        )
        self.assertEqual((row["prod_lines"], row["hunks"]), (2, 2))
        self.assertEqual(row["churn"], {"commits": 2, "authors": 1})

    def test_one_unresolved_set_nulls_the_whole_row(self):
        project, member = self.sets()

        row = diff_features(
            a_layout(),
            a_review_config(),
            [project, replace(member, head=None)],
            churn=False,
        )

        self.assertIsNone(row["files"])

    def test_a_members_delta_and_reviewed_paths_are_spelled_from_the_project(self):
        prev = self.member.git("rev-parse", "HEAD~1^{tree}")
        cur = self.member.git("rev-parse", "HEAD^{tree}")

        numstat = delta_numstat(prev, cur, (), A_MEMBER_PATH)
        reviewed = tree_files(self.member_base, cur, (), A_MEMBER_PATH)

        self.assertEqual(numstat, f"1\t0\t{A_MEMBER_PATH}/src/a.txt\n")
        self.assertEqual(reviewed, [f"{A_MEMBER_PATH}/src/a.txt"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
