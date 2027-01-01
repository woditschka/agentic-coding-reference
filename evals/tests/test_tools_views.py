"""The tools page over several versions: the averages side by side, the figure, and the links."""

import itertools
import unittest

from pages import version_trend
from pages.tools_views import tools_views, version_page_path
from pages.trial_figure import MODEL_COLORS
from records import bench_paths

from tests.test_trial_overview import scored

OLD, NEW = "v0.7.0", "v0.8.0"


def a_version(version, cost, model="flash", **fields):
    """Return one scored run on each of two tools; the cost is the second tool's."""
    return [
        scored(1, version=version, tool="claude", model_requested="opus", **fields),
        scored(
            1,
            version=version,
            tool="vibe",
            model_requested=model,
            accounted_cost=cost,
            **fields,
        ),
    ]


def views_of(*versions):
    """Return the page and the figure over the versions, by file name."""
    runs = [run for version in versions for run in version]
    return {path.name: text for path, text in tools_views(runs).items()}


class OverTheVersions(unittest.TestCase):
    def rows(self, views, tool):
        """Return the trend's table rows of one tool, the newest first."""
        page = views[bench_paths.TOOLS_PAGE.name]
        return [x for x in page.splitlines() if x.startswith("| [v") and tool in x]

    def test_each_version_has_a_row_that_links_its_full_report(self):
        views = views_of(a_version(OLD, 2.0), a_version(NEW, 3.0))
        newest, older = self.rows(views, "Mistral Vibe")
        for row, version, cost in ((newest, NEW, "$3.00"), (older, OLD, "$2.00")):
            name = version_page_path(version).name
            self.assertIn(f"[{version}](tools/{name})", row)
            self.assertIn(cost, row)
            self.assertIn(name, views)

    def test_only_tasks_every_version_has_enter_the_averages(self):
        more = a_version(NEW, 9.0, task="a-new-task")
        views = views_of(a_version(OLD, 2.0), [*a_version(NEW, 3.0), *more])
        self.assertIn("$3.00", self.rows(views, "Mistral Vibe")[0])

    def test_a_tool_that_lacks_a_shared_task_has_no_average_yet(self):
        second = a_version(OLD, 2.0, task="second")
        claude_alone = a_version(NEW, 2.0, task="second")[:1]
        views = views_of(
            [*a_version(OLD, 2.0), *second], [*a_version(NEW, 3.0), *claude_alone]
        )
        self.assertNotIn("$", self.rows(views, "Mistral Vibe")[0])

    def test_versions_two_judges_scored_show_no_score(self):
        views = views_of(
            a_version(OLD, 2.0, judge_model="another"), a_version(NEW, 3.0)
        )
        for row in self.rows(views, "Mistral Vibe"):
            self.assertIn("| \N{EM DASH} | $", row)

    def test_an_earlier_root_model_is_named_and_drawn_pale(self):
        same = views_of(a_version(OLD, 2.0), a_version(NEW, 3.0))["trend.svg"]
        changed = views_of(
            a_version(OLD, 2.0, model="large"), a_version(NEW, 3.0, model="flash")
        )["trend.svg"]
        look = version_trend.Look(MODEL_COLORS[1], "", "Mistral Vibe")
        pale = look.shade(newest=False)
        self.assertNotIn(pale, same)
        self.assertEqual([changed.count(f">{m}<") for m in ("large", "flash")], [1, 1])
        # Its bar, then the line up to the change and a dot for each of the three measures.
        self.assertEqual(changed.count(pale), 7)

    def test_amounts_that_would_touch_stand_apart_in_their_order(self):
        spread = version_trend._spread([10.0, 11.0, 12.0, 90.0])
        gaps = [b - a for a, b in itertools.pairwise(spread)]
        self.assertGreaterEqual(min(gaps), version_trend.AMOUNT_ROOM)
        self.assertEqual(spread[-1], 90.0)

    def test_a_report_links_its_runs_from_its_own_folder(self):
        folder = f"runs/{NEW}/a-run"
        views = views_of(a_version(NEW, 3.0, folder=folder))
        self.assertIn(f"[r1](../{folder}/README.md)", views[f"{NEW}.md"])

    def test_one_version_alone_draws_no_trend(self):
        views = views_of(a_version(NEW, 3.0))
        self.assertNotIn("trend.svg", views)
        self.assertNotIn("trend.svg", views[bench_paths.TOOLS_PAGE.name])

    def test_each_report_shows_its_own_figures(self):
        views = views_of(a_version(OLD, 2.0), a_version(NEW, 3.0))
        for version in (OLD, NEW):
            report = version_page_path(version)
            for name in ("tasks", "quality", "findings"):
                figure = f"{report.stem}-{name}.svg"
                self.assertIn(f"({figure})", views[report.name])
                self.assertIn(figure, views)


if __name__ == "__main__":
    unittest.main()
