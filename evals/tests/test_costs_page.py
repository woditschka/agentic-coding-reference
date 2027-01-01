"""The cost page: what it adds up, what it leaves out, and what it says of the price."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pages import costs_figure
from pages.costs_figure import MonthCosts, render_costs
from pages.costs_page import costs_paths, costs_views
from pages.trial_figure import round_ticks
from records import bench_paths
from records.development_costs import load_development_costs
from records.operator_notes import NotesError

from tests.test_trial_overview import scored

CLAUDE, FLASH = ("claude", "opus"), ("vibe", "flash")
DEVELOPMENT = {
    "2026-10": {"Opus 5": 30.0, "Haiku 5": 0.1},
    "2026-12": {"Fable 5": 50.0, "Opus 5": 9.0, "Opus 6": 1.0},
}


def a_run(started, listed, **fields):
    """Return one run at a list price; its grading costs a dollar."""
    fields = {"judge_cost": 1.0, "tool": "claude", "model_requested": "opus"} | fields
    return scored(
        1, started=f"{started}T10:00:00+00:00", accounted_cost=listed, **fields
    )


def page_of(*runs):
    """Return the page over the runs."""
    return costs_views(runs)[costs_paths()[0]]


def row(page, start):
    """Return the cells of the one table row that opens with a text."""
    (found,) = (x for x in page.splitlines() if x.startswith(f"| {start} |"))
    return [cell.strip(" *") for cell in found.strip("|").split("|")]


class CostsPage(unittest.TestCase):
    def test_the_work_and_its_grading_add_up_over_the_months(self):
        page = page_of(a_run("2026-08-03", 10.0), a_run("2026-09-03", 20.0))
        self.assertEqual(row(page, "2026-08")[-4:], ["$10", "$1", "$11", "$11"])
        self.assertEqual(row(page, "2026-09")[-4:], ["$20", "$1", "$21", "$32"])
        self.assertIn("**$32** of model usage at list price", page)

    def test_a_month_without_a_run_keeps_its_place(self):
        page = page_of(a_run("2026-12-03", 10.0), a_run("2027-02-03", 20.0))
        self.assertEqual(row(page, "2027-01")[1], "0")
        self.assertEqual(row(page, "2027-01")[-1], "$11")

    def test_the_figure_starts_at_zero_in_the_month_before_the_first_run(self):
        page, figure = costs_views([a_run("2027-01-03", 10.0)]).values()
        self.assertIn(">2026-12<", figure)
        self.assertIn(">$0<", figure)
        self.assertNotIn("2026-12", page)

    def test_the_grading_stands_with_the_model_that_did_it(self):
        fields = {"tool": "vibe", "model_requested": "flash", "judge_model": "opus"}
        page = page_of(*(a_run(f"2026-08-0{day}", 10.0, **fields) for day in (3, 4)))
        self.assertEqual(row(page, "Mistral Vibe")[-2:], ["$20", "$10.00"])
        self.assertEqual(
            row(page, "Grading, runs of every tool"),
            ["Grading, runs of every tool", "`opus`", "2", "—", "$2", "$1.00"],
        )

    def test_a_trial_counts_and_a_development_run_does_not(self):
        page = page_of(
            a_run("2026-08-03", 10.0),
            a_run("2026-08-04", 5.0, trial="agent-generalist"),
            a_run("2026-08-05", 70.0, version="dev-0123abcd"),
        )
        self.assertIn("The 2 recorded runs", page)
        self.assertEqual(row(page, "2026-08")[-1], "$17")
        self.assertNotIn("dev-0123abcd", page)

    def test_a_run_without_a_start_date_is_named_and_not_counted(self):
        undated = [
            scored(1, started=text, tool="claude", accounted_cost=5.0)
            for text in ("", "yesterday", "2026-13-01")
        ]
        page = page_of(a_run("2026-08-03", 10.0), *undated)
        self.assertEqual(row(page, "2026-08")[-1], "$11")
        self.assertIn("**No start date:** 3 runs", page)
        self.assertEqual(costs_views(undated), {})

    def test_a_run_without_a_count_takes_the_tools_own_figure(self):
        page = page_of(a_run("2026-08-03", None, cost=8.0))
        self.assertEqual(row(page, "2026-08")[-1], "$9")
        self.assertIn("0 runs without a figure", page)

    def test_a_run_without_any_figure_is_named(self):
        page = page_of(a_run("2026-08-03", 10.0), a_run("2026-08-04", None, cost=None))
        self.assertIn("1 run without a figure", page)

    def test_the_page_says_that_no_run_was_billed_at_list_price(self):
        self.assertIn("subscription", page_of(a_run("2026-08-03", 10.0)))

    def test_development_runs_alone_have_no_page(self):
        self.assertEqual(
            costs_views([a_run("2026-08-03", 10.0, version="dev-0123abcd")]), {}
        )


class DevelopmentPart(unittest.TestCase):
    def setUp(self):
        views = costs_views([a_run("2026-11-03", 9.0)], DEVELOPMENT)
        self.page, _, self.figure = (views[path] for path in costs_paths())

    def test_a_model_has_one_line_over_all_its_months(self):
        self.assertEqual(row(self.page, "Opus 5"), ["Opus 5", "$39", "43%"])
        self.assertEqual(row(self.page, "Haiku 5")[-1], "<1%")

    def test_the_development_comes_before_the_evals(self):
        headings = [x for x in self.page.splitlines() if x.startswith("## ")]
        self.assertEqual(headings, ["## Developing the harness", "## The evals"])

    def test_the_evals_and_the_development_stand_beside_each_other(self):
        self.assertEqual(row(self.page, "Together")[1:], ["$100", "100%"])

    def test_the_figure_holds_every_month_from_the_empty_one_before(self):
        for month in ("2026-09", "2026-10", "2026-11", "2026-12"):
            self.assertIn(f">{month}<", self.figure)
        self.assertIn(">$60<", self.figure)

    def test_without_a_record_the_page_holds_the_evals_alone(self):
        self.assertNotIn("Developing", page_of(a_run("2026-11-03", 9.0)))


class DevelopmentRecord(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "costs-development.toml"
            if text is not None:
                path.write_text(text, encoding="utf-8")
            with mock.patch.object(bench_paths, "DEVELOPMENT_COSTS", path):
                return load_development_costs()

    def test_it_reads_the_amounts_per_month(self):
        self.assertEqual(
            self.load('[2026-12]\n"Opus 5" = 9\n'), {"2026-12": {"Opus 5": 9.0}}
        )

    def test_no_file_is_no_record(self):
        self.assertEqual(self.load(None), {})

    def test_an_amount_the_page_cannot_place_is_refused(self):
        for text in (
            '"Opus 5" = 9\n',
            '[2026-13]\n"Opus 5" = 9\n',
            "[2026-12]\n",
            '[2026-12]\n"Opsu 5" = 9\n',
            '[2026-12]\n"Opus 5" = -9\n',
            '[2026-12]\n"Opus 5" = nan\n',
            '[2026-12]\n"Opus 5" = "9"\n',
        ):
            with self.subTest(text=text), self.assertRaises(NotesError):
                self.load(text)


class CostsFigure(unittest.TestCase):
    def test_it_names_the_sum_and_only_the_models_that_cost(self):
        figure = render_costs(
            [
                MonthCosts("2026-08", {CLAUDE: 990.0, FLASH: 0.0}, 10.0),
                MonthCosts("2026-09", {CLAUDE: 500.0, FLASH: 0.0}, 0.0),
            ]
        )
        self.assertIn(">$1,500<", figure)
        self.assertIn(">opus<", figure)
        self.assertNotIn(">flash<", figure)


class CostsAxis(unittest.TestCase):
    def test_the_axis_ends_at_the_round_amount_that_holds_the_largest(self):
        for largest, step, end in (
            (2591.0, 500.0, 3000.0),
            (5141.0, 1000.0, 6000.0),
            (6000.0, 1000.0, 6000.0),
            (0.5, 0.1, 0.5),
        ):
            with self.subTest(largest=largest):
                ticks = round_ticks(largest, costs_figure.MOST_STEPS)
                self.assertAlmostEqual(ticks[1], step)
                self.assertAlmostEqual(ticks[-1], end)


if __name__ == "__main__":
    unittest.main()
