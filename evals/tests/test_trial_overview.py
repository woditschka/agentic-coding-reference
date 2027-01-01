"""The comparison of models and shapes on a trial's page: when a setup holds, what the grid and the figure name."""

import unittest

import generalist_trial
import trial_page
from run_records import JUDGE_FACETS
from trial_figure import MODEL_COLORS, render_setups
from trial_overview import overview_lines, setups_of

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
    def grid_row(self, *sided):
        lines = overview_lines(setups_of(sided))
        return next(line for line in lines if line.startswith(f"| `{SOME_TASK}`"))

    def test_the_cheapest_setup_is_named_among_those_that_hold(self):
        def pair(side, model, **fields):
            return [
                (side, scored(rep, model_requested=model, **fields)) for rep in (1, 2)
            ]

        row = self.grid_row(
            *pair("team", "dear", accounted_cost=9.0, wall=60.0),
            *pair("generalist", "dear", accounted_cost=5.0, wall=600.0),
            *pair("generalist", "cheap", accounted_cost=1.0, oracle_ok=False),
        )
        cheapest, fastest = row.strip("| ").split(" | ")[-2:]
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

    def test_scores_of_two_judges_are_not_read_together(self):
        row = self.grid_row(
            ("team", scored(1)), ("team", scored(2, judge_model="another-judge"))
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


class Figure(unittest.TestCase):
    def test_two_shapes_of_one_model_are_joined(self):
        drawn = render_setups(
            setups_of([("team", scored(1)), ("generalist", scored(1, score=3.0))]),
            "v0.0.1",
        )
        self.assertIn("team · open", drawn)
        self.assertIn("generalist · open", drawn)
        self.assertIn("stroke-opacity", drawn)

    def test_two_models_on_one_tool_are_told_apart(self):
        drawn = render_setups(
            setups_of(("team", scored(1, model_requested=m)) for m in ("a", "b")),
            "v0.0.1",
        )
        for color in MODEL_COLORS[:2]:
            self.assertIn(f'r="7" fill="{color}"', drawn)

    def test_a_setup_without_a_score_leaves_nothing_to_draw(self):
        setups = setups_of([("team", scored(1)), ("generalist", a_run())])
        self.assertIsNone(render_setups(setups, "v0.0.1"))


if __name__ == "__main__":
    unittest.main()
