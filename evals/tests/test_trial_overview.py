"""The comparison of models and shapes on a trial's page: when a setup holds, what the grid and the figure name."""

import re
import unittest

from pages import trial_page
from pages.trial_figure import (
    INK,
    MODEL_COLORS,
    can_be_drawn,
    render_findings,
    render_overall,
    render_quality,
    render_shapes,
    render_tasks,
)
from pages.trial_overview import overview_lines, setups_of
from records.judge_verdict import FACET_QUESTIONS
from records.run_records import JUDGE_FACETS
from trials import generalist_trial

from tests.test_summarize import SOME_TASK, a_refusal_run, a_run

GOOD = 4.0


def scored(rep=1, score=GOOD, facet_scores=None, **fields):
    """Return a run the judge gave one score, apart from the criteria named."""
    median = {**dict.fromkeys(JUDGE_FACETS, score), **(facet_scores or {})}
    judge = {"judge_median": median, "judge_model": "a-judge", "judge_rubric": "v2"}
    return a_run(rep=rep, **{**judge, **fields})


def team_reading(*runs):
    """Return the one setup's reading of its task."""
    (setup,) = setups_of(("team", r) for r in runs)
    return setup.reading(runs[0].task, judged=True)


class ScoresOfSeveralRuns(unittest.TestCase):
    def test_a_run_without_a_score_leaves_the_others_standing(self):
        reading = team_reading(scored(1), a_run(rep=2))
        self.assertEqual(reading.scores, [GOOD])


class SetupReading(unittest.TestCase):
    def test_a_setup_holds_when_every_run_passed_and_no_criterion_is_low(self):
        self.assertTrue(team_reading(scored(1), scored(2)).holds)

    def test_one_run_settles_nothing(self):
        low = team_reading(scored(1, facet_scores={"maintainability": 2.0}))
        self.assertEqual((low.settled, low.shortfalls), (False, ()))
        self.assertFalse(team_reading(scored(1)).holds)

    def test_a_run_that_did_not_pass_falls_short(self):
        reading = team_reading(scored(1), scored(2, oracle_ok=False))
        self.assertEqual(reading.shortfalls, ("r2: tests",))

    def test_one_low_criterion_falls_short_behind_a_good_average(self):
        low = {"test_quality": 2.5}
        reading = team_reading(scored(1, facet_scores=low), scored(2, facet_scores=low))
        self.assertGreater(reading.score, 3)
        self.assertEqual(reading.shortfalls, ("tests 2.5",))

    def test_runs_without_a_score_stay_open(self):
        reading = team_reading(a_run(rep=1), a_run(rep=2))
        self.assertEqual((reading.settled, reading.shortfalls), (False, ()))

    def test_one_score_among_two_runs_settles_no_criterion(self):
        reading = team_reading(scored(1, score=2.0), a_run(rep=2))
        self.assertEqual((reading.settled, reading.shortfalls), (False, ()))

    def test_a_bench_that_broke_leaves_the_reading_open(self):
        for broken in ({"status": "error"}, {"oracle_ok": None}):
            with self.subTest(broken):
                reading = team_reading(scored(1), scored(2), scored(3, **broken))
                self.assertEqual((reading.settled, reading.shortfalls), (False, ()))

    def test_a_refusal_needs_no_score(self):
        self.assertTrue(team_reading(a_refusal_run(rep=1), a_refusal_run(rep=2)).holds)


class Overview(unittest.TestCase):
    def task_row(self, table, *sided):
        lines = overview_lines(setups_of(sided))
        under = lines[lines.index(f"**{table}**") :]
        return next(line for line in under if line.startswith(f"| `{SOME_TASK}`"))

    def test_the_cheapest_setup_is_named_among_those_that_hold(self):
        def pair(side, model, **fields):
            return [
                (side, scored(rep, model_requested=model, **fields)) for rep in (1, 2)
            ]

        runs = (
            *pair("team", "dear", accounted_cost=9.0, wall=60.0),
            *pair("generalist", "dear", accounted_cost=5.0, wall=600.0),
            *pair("generalist", "cheap", accounted_cost=1.0, oracle_ok=False),
        )
        cheapest, fastest = (
            self.task_row(table, *runs).strip("| ").split(" | ")[-1]
            for table in ("Cost per run", "Time per run")
        )
        self.assertEqual(cheapest, "Claude Code<br>`dear`<br>Generalist")
        self.assertEqual(fastest, "Claude Code<br>`dear`<br>Team")

    def test_the_sweet_spot_holds_on_every_task(self):
        def runs(side, cost, **fields):
            return [
                (side, scored(rep, task=task, accounted_cost=cost, **fields))
                for task in ("one", "two")
                for rep in (1, 2)
            ]

        lines = overview_lines(
            setups_of(
                [*runs("team", 9.0), *runs("generalist", 1.0)[:2]],
            )
        )
        (spot,) = (line for line in lines if "Sweet spot" in line)
        self.assertIn("Team on Claude Code", spot)
        self.assertIn("$9.00", spot)
        self.assertTrue(any("not run on `two`" in line for line in lines))

    def test_an_unfinished_setup_has_no_average_and_changes_no_other(self):
        def runs(side, model, cost, *tasks):
            return [
                (
                    side,
                    scored(1, task=t, model_requested=model, accounted_cost=cost),
                )
                for t in tasks
            ]

        lines = overview_lines(
            setups_of(
                [
                    *runs("team", "done", 2.0, "one"),
                    *runs("team", "done", 8.0, "two"),
                    *runs("team", "under-way", 1.0, "one"),
                ]
            )
        )
        done, under_way = (x for x in lines[:12] if x.startswith("| Claude Code<br>"))
        self.assertIn("| $5.00 |", done)
        self.assertNotIn("$", under_way)

    def test_a_table_gives_the_lowest_and_the_highest_run(self):
        runs = [
            ("team", scored(rep, accounted_cost=cost, facet_scores={"doc_fit": docs}))
            for rep, cost, docs in ((1, 2.0, 3.0), (2, 4.0, 4.0))
        ]
        self.assertIn("$3.00<br>$2.00 to $4.00", self.task_row("Cost per run", *runs))
        self.assertIn("weakest: docs 3.5 (3.0 to 4.0)", self.task_row("Quality", *runs))

    def against(self, *sided):
        """Return the row that compares the trial with its team."""
        lines = overview_lines(setups_of(sided))
        head = next(
            i for i, x in enumerate(lines) if x.startswith("| Against the team")
        )
        return lines[head + 2]

    def test_the_saving_over_all_tasks_carries_its_likely_range(self):
        def runs(side, *costs):
            return [
                (side, scored(rep, accounted_cost=c)) for rep, c in enumerate(costs)
            ]

        # Means 10 and 5, each with a standard error of 1, so the share 0.5 has
        # one of sqrt(1 + 0.25) / 10. Two degrees of freedom stretch it by 4.303.
        row = self.against(*runs("team", 9.0, 11.0), *runs("generalist", 4.0, 6.0))
        minus = "\N{MINUS SIGN}"
        self.assertIn(f"**{minus}50%**<br>{minus}98% to {minus}2%", row)

    def test_a_single_run_per_task_gives_no_range(self):
        row = self.against(
            ("team", scored(1, accounted_cost=10.0)),
            ("generalist", scored(1, accounted_cost=5.0)),
        )
        self.assertIn("\N{MINUS SIGN}50%", row)
        self.assertNotIn(" to ", row)

    def test_scores_of_two_judges_are_not_read_together(self):
        row = self.task_row(
            "Quality",
            ("team", scored(1)),
            ("team", scored(2, judge_model="another-judge")),
        )
        self.assertIn("open", row)
        self.assertNotIn("score", row)

    def test_the_newest_build_alone_is_compared(self):
        name = generalist_trial.NAME
        old = scored(1, trial=name, trial_build="old", accounted_cost=99.0)
        new = scored(
            2, trial=name, trial_build="new", accounted_cost=2.0, started="2099-01-01"
        )
        page = trial_page.render_trial(name, [old, new])
        overview = page.split("\n## ")[1]
        self.assertIn("$2.00", overview)
        self.assertNotIn("$99.00", overview)

    def test_each_model_of_a_tool_stands_beside_its_own_team(self):
        name = generalist_trial.NAME
        runs = [
            scored(
                rep, tool="codex", model_requested=model, accounted_cost=cost, **side
            )
            for model, rep, cost in (("gpt-a", 1, 10.0), ("gpt-b", 2, 90.0))
            for side in ({}, {"trial": name, "trial_build": model})
        ]
        page = trial_page.render_trial(name, runs)
        self.assertNotIn("$50.00", page)
        overview = page.split("\n## ")[1]
        for model in ("gpt-a", "gpt-b"):
            for shape in ("Team", "Generalist"):
                self.assertIn(f"`{model}`<br>{shape}", overview)

    def test_a_run_that_broke_before_the_install_hides_no_other(self):
        name = generalist_trial.NAME
        good = scored(1, trial=name, trial_build="a-build", accounted_cost=2.0)
        broken = a_run(rep=2, trial=name, status="error", started="2099-01-01")
        page = trial_page.render_trial(name, [good, broken])
        self.assertIn("$2.00", page.split("\n## ")[1])


def overall(*runs):
    """Draw every setup's row for runs given with their side."""
    return render_overall(setups_of(runs), "v0.0.1")


def quality(*runs):
    """Draw the scores per criterion for runs given with their side."""
    return render_quality(setups_of(runs), "v0.0.1")


def findings(*runs):
    """Draw the judge's findings for runs given with their side."""
    return render_findings(setups_of(runs), "v0.0.1")


def rated(**ratings):
    """Return the judge's ratings of one run, 0 apart from the questions named."""
    questions = (q for own in FACET_QUESTIONS.values() for q in own)
    return {**dict.fromkeys(questions, 0), **ratings}


def by_shape(*runs):
    """Draw the shapes on each task for runs given with their side."""
    return render_shapes(setups_of(runs), "v0.0.1")


def by_task(*runs):
    """Draw every measure over the tasks for runs given with their side."""
    return render_tasks(setups_of(runs), "v0.0.1")


def twice(side, **fields):
    """Return two scored runs of one side."""
    return [(side, scored(rep, **fields)) for rep in (1, 2)]


class Figures(unittest.TestCase):
    def test_a_setup_whose_quality_falls_short_is_marked(self):
        # The aspects carry a cross each, the other figures one per task.
        for draw, times in (
            (overall, 1),
            (by_shape, 1),
            (quality, len(JUDGE_FACETS)),
        ):

            def crosses(draw=draw, **fields):
                figure = draw(*twice("team"), *twice("generalist", **fields))
                # One stands in the legend.
                return figure.count("l4.8 4.8m0") - 1

            self.assertEqual(crosses(), 0)
            self.assertEqual(crosses(score=2.0), times)

    def test_each_criterion_shows_its_own_average(self):
        runs = [
            ("team", scored(rep, facet_scores={"doc_fit": docs, "test_quality": 2.0}))
            for rep, docs in ((1, 3.0), (2, 4.0))
        ]
        figure = quality(*runs, *twice("generalist", score=5.0))
        for words, times in (("3.5", 1), ("2.0", 1), ("4.0", 3), ("5.0", 5)):
            self.assertEqual(figure.count(f">{words}</text>"), times)

    def test_a_defect_is_counted_in_runs_and_marked_where_it_is_serious(self):
        ratings = (rated(gaps=2), rated(gaps=1), rated())
        figure = findings(
            *(("team", scored(i, judge_ratings=r)) for i, r in enumerate(ratings)),
            ("generalist", scored(1, judge_ratings=rated())),
        )
        # Only the team's row of this one question counts two runs.
        self.assertEqual(figure.count(">2</text>"), 1)
        # One black box stands in the legend.
        self.assertEqual(figure.count(f'rx="2" fill="{INK}"'), 2)

    def test_a_task_without_a_score_gets_no_quality_row(self):
        refusals = [
            (s, a_refusal_run(task="declined-one")) for s in ("team", "generalist")
        ]
        figure = quality(*twice("team"), *twice("generalist"), *refusals)
        self.assertIn(f">{SOME_TASK}</text>", figure)
        self.assertNotIn("declined-one", figure)

    def test_the_overall_row_counts_the_tasks_that_hold(self):
        figure = overall(
            *twice("team"),
            *twice("team", task="another", score=2.0),
            *twice("generalist"),
            ("generalist", scored(1, task="another")),
        )
        self.assertIn(">1 of 2</text>", figure)
        self.assertIn(">1 of 1</text>", figure)

    def test_the_bars_say_how_far_the_trial_lies_from_the_team(self):
        figure = by_shape(
            *twice("team", accounted_cost=10.0, wall=600.0),
            *twice("generalist", score=3.5, accounted_cost=4.0, wall=900.0),
        )
        for words in (
            "$10.00",
            "$4.00",
            "\N{MINUS SIGN}60%",
            "+50%",
            "\N{MINUS SIGN}0.5",
        ):
            self.assertIn(f">{words}</text>", figure)

    def test_a_shape_without_runs_on_a_task_gets_no_difference(self):
        figure = by_shape(*twice("team"), *twice("generalist", task="another"))
        self.assertNotIn("%</text>", figure)

    def test_two_models_on_one_tool_are_told_apart(self):
        runs = [("team", scored(1, model_requested=m)) for m in ("a", "b")]
        for figure in (
            overall(*runs),
            quality(*runs),
            findings(*runs),
            by_shape(*runs),
            by_task(*runs),
        ):
            for color, name in zip(MODEL_COLORS[:2], ("a", "b"), strict=True):
                self.assertIn(f'fill="{color}"', figure)
                self.assertIn(f">{name}</text>", figure)

    def test_what_falls_short_is_named_under_its_task(self):
        low = {"design_fit": 2.0, "maintainability": 2.5}
        figure = by_task(*twice("team", facet_scores=low), *twice("generalist"))
        self.assertIn(">design</text>", figure)
        self.assertIn(">maintain.</text>", figure)

    def test_a_failed_run_is_named_beside_good_scores(self):
        figure = by_task(
            ("team", scored(1)),
            ("team", scored(2, oracle_ok=False)),
            ("generalist", scored(1)),
        )
        self.assertIn(">1 failed</text>", figure)

    def test_the_band_reaches_the_lowest_and_the_highest_run(self):
        def heights(*costs):
            runs = [
                ("team", scored(rep, accounted_cost=c)) for rep, c in enumerate(costs)
            ]
            figure = by_task(*runs, ("generalist", scored(1, accounted_cost=8.0)))
            # Team's bands stand in the order quality, cost, time.
            band = re.findall(r'<polygon points="([^"]+)"[^>]*"0.22"', figure)[1]
            return {point.split(",")[1] for point in band.split()}

        self.assertEqual(len(heights(4.0, 4.0)), 1)
        self.assertEqual(len(heights(2.0, 6.0)), 2)

    def test_only_a_rightly_declined_task_is_called_declined(self):
        def figure(**fields):
            return by_task(
                *twice("team"),
                *twice("generalist"),
                ("team", a_refusal_run(**fields)),
                ("generalist", a_refusal_run()),
            )

        self.assertIn(">declined</text>", figure())
        built = figure(src_files_changed=2)
        self.assertNotIn(">declined</text>", built)
        self.assertIn(">1 failed</text>", built)

    def test_every_mark_stands_on_the_page(self):
        runs = (
            ("team", scored(1, accounted_cost=40.0, wall=9000.0)),
            ("generalist", scored(1, accounted_cost=0.3, wall=60.0)),
        )
        for figure in (
            overall(*runs),
            quality(*runs),
            findings(*runs),
            by_shape(*runs),
            by_task(*runs),
        ):
            width, height = map(
                float, re.search(r'viewBox="0 0 (\S+) (\S+)"', figure).groups()
            )
            marks = re.findall(r'cx="([0-9.-]+)" cy="([0-9.-]+)"', figure)
            for x, y in marks:
                self.assertTrue(0 < float(x) < width and 0 < float(y) < height)

    def test_nothing_is_drawn_without_a_fair_comparison(self):
        good, other = scored(1), scored(1, judge_model="another-judge")
        self.assertTrue(can_be_drawn(setups_of([("team", good), ("generalist", good)])))
        self.assertFalse(
            can_be_drawn(setups_of([("team", good), ("generalist", other)]))
        )
        self.assertFalse(can_be_drawn(setups_of([("team", good)])))


if __name__ == "__main__":
    unittest.main()
