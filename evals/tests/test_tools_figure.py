"""The tools page's figures: which runs are drawn, and where a bar and its dots stand."""

import re
import unittest

from pages.tools_figure import tools_drawings

from tests.test_trial_overview import a_refusal_run, scored


def drawn(*runs):
    """Return the three figures over the runs."""
    figures = tools_drawings(runs)
    assert figures is not None
    return figures


def two_tools(**fields):
    """Return one scored run on each of two tools."""
    return [
        scored(1, tool="claude", model_requested="opus", **fields),
        scored(1, tool="vibe", model_requested="flash", **fields),
    ]


class ToolsFigures(unittest.TestCase):
    def test_every_run_is_a_dot_and_their_average_the_number(self):
        tasks, _quality, _findings = drawn(
            *two_tools(accounted_cost=8.0),
            scored(2, tool="vibe", model_requested="flash", accounted_cost=2.0),
        )
        self.assertIn(">$5.00<", tasks)
        # Three runs, each with a dot for its score, its cost and its time.
        self.assertEqual(9, len(re.findall("<circle", tasks)))

    def test_a_trial_run_is_not_drawn(self):
        runs = two_tools(accounted_cost=8.0)
        other = scored(
            2,
            tool="vibe",
            model_requested="flash",
            accounted_cost=2.0,
            trial="agent-generalist",
        )
        self.assertEqual(drawn(*runs), drawn(*runs, other))

    def test_one_tool_alone_or_an_unscored_version_is_not_drawn(self):
        self.assertIsNone(tools_drawings(two_tools()[1:]))
        self.assertIsNone(tools_drawings(two_tools(judge_median=None)))

    def test_a_refused_task_reads_declined_and_has_no_criteria(self):
        refused = [
            a_refusal_run(task="cancel", tool=tool, model_requested=model)
            for tool, model in (("claude", "opus"), ("vibe", "flash"))
        ]
        tasks, quality, _findings = drawn(*two_tools(task="build"), *refused)
        self.assertEqual(2, tasks.count(">declined<"))
        self.assertNotIn(">cancel<", quality)

    def test_the_findings_name_the_tools(self):
        _tasks, _quality, findings = drawn(*two_tools())
        self.assertIn(">Mistral Vibe<", findings)
        self.assertNotIn("generalist", findings)


if __name__ == "__main__":
    unittest.main()
