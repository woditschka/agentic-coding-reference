"""Compare every model and shape of one version on a trial's page: where each holds, where it falls short, and what it costs."""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from statistics import mean, variance
from typing import NamedTuple

from records.run_records import (
    ARM_TITLES,
    JUDGE_FACETS,
    KIND_REFUSAL,
    STATUS_COMPLETE,
    TEAM_SIDE,
    TOOL_TITLES,
    Run,
)

from pages.page_text import (
    ABSENT,
    SECONDS_PER_MINUTE,
    code_cell,
    table_row,
    table_rule,
)
from pages.tools_page import list_price, missed_part, one_judge, time_cell

OVERALL_HEADING = "### Every setup overall"
QUALITY_HEADING = "### The aspects of quality"
FINDINGS_HEADING = "### What the judge still finds"
SHAPES_HEADING = "### Quality, cost and time, task by task"
LIMITS_HEADING = "### What this does not show"
TASKS_HEADING = "### From simple to complex tasks"
# The judge gives 3 where the worst defect it found would mislead the next
# contributor. Below that, defects of that weight add up or one is severe.
SCORE_FLOOR = 3.0
# One run shows that a setup can hold, never that it does.
LEAST_RUNS = 2
# The status of a run that broke before its session gave a result.
STATUS_BROKEN = "error"
# Student's t for a 95 percent range, by degrees of freedom from 1 on. Past the
# last one the value moves by less than the figures on the page show.
T_95 = (
    12.706,
    4.303,
    3.182,
    2.776,
    2.571,
    2.447,
    2.365,
    2.306,
    2.262,
    2.228,
    2.201,
    2.179,
    2.160,
    2.145,
    2.131,
    2.120,
    2.110,
    2.101,
    2.093,
    2.086,
    2.080,
    2.074,
    2.069,
    2.064,
    2.060,
    2.056,
    2.052,
    2.048,
    2.045,
    2.042,
)
FACET_NAMES = {
    "design_fit": "design",
    "test_quality": "tests",
    "maintainability": "maintainability",
    "doc_fit": "docs",
    "doc_writing": "writing",
}


class Criterion(NamedTuple):
    """One of the judge's criteria over a setup's scored runs of a task."""

    name: str
    scores: tuple[float, ...]

    @property
    def mean(self) -> float:
        """Return the average score."""
        return mean(self.scores)


@dataclass(frozen=True, slots=True)
class Reading:
    """What one setup's runs of one task show: how many, what fell short, and whether that settles it."""

    runs: tuple[Run, ...]
    # Each run that did not pass, with the part of the bar it missed.
    missed: tuple[str, ...]
    # The judge's criteria, once enough runs are scored to settle one.
    criteria: tuple[Criterion, ...]
    # Every run was measured, and scored where its task has a score.
    complete: bool
    # The judge's mean over its criteria and the scored runs.
    score: float | None

    @property
    def failed(self) -> int:
        """Return how many runs did not pass."""
        return len(self.missed)

    @property
    def weakest(self) -> Criterion | None:
        """Return the criterion with the lowest mean, None without enough scores."""
        return min(self.criteria, key=lambda c: c.mean, default=None)

    @property
    def low(self) -> tuple[Criterion, ...]:
        """Return each criterion whose mean lies under the floor."""
        return tuple(c for c in self.criteria if c.mean < SCORE_FLOOR)

    @property
    def shortfalls(self) -> tuple[str, ...]:
        """Name everything that fell short: the runs, then the criteria."""
        return (*self.missed, *map(_criterion_words, self.low))

    @property
    def holds(self) -> bool:
        """Tell whether enough runs were read and nothing fell short."""
        return self.settled and not self.shortfalls

    @property
    def settled(self) -> bool:
        """Tell whether the runs suffice for a reading."""
        return bool(self.shortfalls) or (len(self.runs) >= LEAST_RUNS and self.complete)

    @property
    def costs(self) -> list[float]:
        """Return what each run cost, empty when one is unrecorded."""
        return _known([list_price(r) for r in self.runs])

    @property
    def times(self) -> list[float]:
        """Return each run's minutes, empty when one is unrecorded."""
        return [
            wall / SECONDS_PER_MINUTE for wall in _known([r.wall for r in self.runs])
        ]

    @property
    def scores(self) -> list[float]:
        """Return the judge's mean score of each scored run; a run without one is left out."""
        if self.score is None:
            return []
        return _known([_run_score([r]) for r in self.runs if r.judge_median])

    @property
    def cost(self) -> float | None:
        """Return the mean cost per run."""
        return mean(self.costs) if self.costs else None

    @property
    def minutes(self) -> float | None:
        """Return the mean time per run."""
        return mean(self.times) if self.times else None


@dataclass(frozen=True, slots=True)
class Average:
    """A setup's means over a list of tasks, each None when a task lacks the figure."""

    cost: float | None
    minutes: float | None
    score: float | None


@dataclass(frozen=True, slots=True)
class Setup:
    """One root model on its tool in one shape, with its runs."""

    tool: str
    model: str
    side: str
    runs: tuple[Run, ...]

    @property
    def title(self) -> str:
        """Return the setup's name in a table head."""
        return (
            f"{TOOL_TITLES[self.tool]}<br>{code_cell(self.model)}"
            f"<br>{ARM_TITLES[self.side]}"
        )

    @property
    def name(self) -> str:
        """Return the setup's name within a sentence."""
        return (
            f"{ARM_TITLES[self.side]} on {TOOL_TITLES[self.tool]},"
            f" {code_cell(self.model)}"
        )

    def reading(self, task: str, *, judged: bool) -> Reading | None:
        """Read the setup's runs of one task, None without a run."""
        runs = tuple(r for r in self.runs if r.task == task)
        if not runs:
            return None
        missed = [
            f"r{r.rep}: {missed_part(r)}"
            for r in runs
            if not r.cleared and _measured(r)
        ]
        if runs[0].task_kind == KIND_REFUSAL:
            return Reading(runs, tuple(missed), (), all(map(_measured, runs)), None)
        scored = [r for r in runs if r.judge_median] if judged else []
        # One run's score can be off by a point, so it settles nothing alone.
        criteria = _criteria(scored) if len(scored) >= LEAST_RUNS else ()
        complete = len(scored) == len(runs) and all(map(_measured, runs))
        return Reading(runs, tuple(missed), criteria, complete, _run_score(scored))


def _criterion_words(c: Criterion) -> str:
    """Name a criterion with its mean, and its lowest and highest run where they differ."""
    low, high = min(c.scores), max(c.scores)
    spread = f" ({low:.1f} to {high:.1f})" if low != high else ""
    return f"{c.name} {c.mean:.1f}{spread}"


def _measured(r: Run) -> bool:
    """Tell whether a run says something of its setup: a bench that broke says nothing."""
    if r.status != STATUS_COMPLETE:
        return r.status != STATUS_BROKEN
    held_out = r.task_kind == KIND_REFUSAL or r.oracle_ok is not None
    return held_out and r.suite_green is not None


def _run_score(scored: Sequence[Run]) -> float | None:
    """Average the judge's criteria over the scored runs."""
    return _mean(mean((r.judge_median or {}).values()) for r in scored)


def _mean(values: Iterable[float | None]) -> float | None:
    """Average the recorded values, None when one is missing."""
    known = _known(list(values))
    return mean(known) if known else None


def _known(values: Sequence[float | None]) -> list[float]:
    """Return the values when every one is recorded, else none."""
    known = [v for v in values if v is not None]
    return known if len(known) == len(values) else []


def _criteria(runs: Sequence[Run]) -> tuple[Criterion, ...]:
    """Collect the scores of each of the judge's criteria over the runs."""
    found = (
        Criterion(
            FACET_NAMES[facet],
            tuple(m[facet] for r in runs if facet in (m := r.judge_median or {})),
        )
        for facet in JUDGE_FACETS
    )
    return tuple(c for c in found if c.scores)


def setups_of(runs: Iterable[tuple[str, Run]]) -> list[Setup]:
    """Group runs, each with its side, into setups: tool by tool, the team first."""
    grouped: dict[tuple[str, str, str], list[Run]] = {}
    for side, r in runs:
        grouped.setdefault((r.tool, r.model_requested, side), []).append(r)
    tools = list(TOOL_TITLES)
    ordered = sorted(
        grouped, key=lambda key: (tools.index(key[0]), key[1], key[2] != TEAM_SIDE)
    )
    return [
        Setup(tool, model, side, tuple(grouped[tool, model, side]))
        for tool, model, side in ordered
    ]


def shared_building_tasks(setups: Sequence[Setup]) -> list[str]:
    """Return the feature and bugfix tasks every setup has a run of."""
    built = [{r.task for r in s.runs if r.task_kind != KIND_REFUSAL} for s in setups]
    return sorted(set.intersection(*built)) if built else []


def building_tasks(setups: Sequence[Setup]) -> list[str]:
    """Return the feature and bugfix tasks any setup has a run of."""
    return sorted(
        {r.task for s in setups for r in s.runs if r.task_kind != KIND_REFUSAL}
    )


def average(setup: Setup, tasks: Sequence[str]) -> Average:
    """Average a setup over the tasks, each counting once; a setup that lacks one has no average."""
    if not {r.task for r in setup.runs}.issuperset(tasks):
        return Average(None, None, None)
    read = [r for t in tasks if (r := setup.reading(t, judged=True)) is not None]
    return Average(
        _mean(r.cost for r in read),
        _mean(r.minutes for r in read),
        _mean(r.score for r in read),
    )


@dataclass(frozen=True, slots=True)
class Difference:
    """How far a shape lies from the team over several tasks, with the range the true value likely has."""

    value: float
    # None while a task has a single run on either side.
    likely: tuple[float, float] | None
    # A share of the team's figure, or points of the score.
    relative: bool

    def words(self) -> tuple[str, str]:
        """Return the difference and its range as printed."""
        likely = "" if self.likely is None else " to ".join(map(self._one, self.likely))
        return self._one(self.value), likely

    def _one(self, value: float) -> str:
        shown = f"{value * 100:+.0f}%" if self.relative else f"{value:+.1f}"
        zero = {"+0%": "0%", "-0%": "0%", "+0.0": "0.0", "-0.0": "0.0"}
        return zero.get(shown, shown).replace("-", "\N{MINUS SIGN}")


@dataclass(frozen=True, slots=True)
class AgainstTeam:
    """One model's other shape against its team, over the building tasks both have run."""

    team: Setup
    other: Setup
    score: Difference | None
    cost: Difference | None
    minutes: Difference | None


def _difference(
    own: Sequence[Sequence[float]], team: Sequence[Sequence[float]], *, relative: bool
) -> Difference | None:
    """Compare two shapes' runs, given task by task, each task counting once."""
    cells = [*own, *team]
    if not cells or not all(cells):
        return None
    ours, theirs = mean(map(mean, own)), mean(map(mean, team))
    if relative and not theirs:
        return None
    value = ours / theirs - 1 if relative else ours - theirs
    if min(map(len, cells)) < LEAST_RUNS:
        return Difference(value, None, relative)

    def spread(side: Sequence[Sequence[float]]) -> float:
        # The runs of one task vary alike on every task, so few runs each still
        # give one usable estimate.
        pooled = sum(variance(c) * (len(c) - 1) for c in side)
        pooled /= sum(len(c) - 1 for c in side)
        return pooled * sum(1 / len(c) for c in side) / len(side) ** 2

    if relative:
        share = ours / theirs
        error = math.sqrt(spread(own) + share**2 * spread(team)) / theirs
    else:
        error = math.sqrt(spread(own) + spread(team))
    freedom = sum(len(c) - 1 for c in cells)
    reach = T_95[min(freedom, len(T_95)) - 1] * error
    return Difference(value, (value - reach, value + reach), relative)


def against_team(setups: Sequence[Setup]) -> list[AgainstTeam]:
    """Compare every model's other shape with its team."""
    teams = {(s.tool, s.model): s for s in setups if s.side == TEAM_SIDE}
    judged = scores_compare(setups)
    compared = []
    for other in setups:
        team = teams.get((other.tool, other.model))
        if team is None or other.side == TEAM_SIDE:
            continue
        pairs = [
            (own, base)
            for task in shared_building_tasks([team, other])
            if (own := other.reading(task, judged=judged)) is not None
            and (base := team.reading(task, judged=judged)) is not None
        ]
        compared.append(
            AgainstTeam(
                team,
                other,
                _difference(
                    [own.scores for own, _base in pairs],
                    [base.scores for _own, base in pairs],
                    relative=False,
                ),
                _difference(
                    [own.costs for own, _base in pairs],
                    [base.costs for _own, base in pairs],
                    relative=True,
                ),
                _difference(
                    [own.times for own, _base in pairs],
                    [base.times for _own, base in pairs],
                    relative=True,
                ),
            )
        )
    return compared


def difference_cell(difference: Difference | None) -> str:
    """Render a difference with its range under it."""
    if difference is None:
        return ABSENT
    value, likely = difference.words()
    return f"**{value}**<br>{likely}" if likely else value


def _against_lines(setups: Sequence[Setup]) -> list[str]:
    """Render each model's other shape against its team, or nothing without a pair."""
    compared = against_team(setups)
    if not compared:
        return []
    head = ["Against the team", "Score", "Cost", "Time"]
    return [
        table_row(head),
        table_rule(len(head)),
        *(
            table_row(
                [c.other.title, *map(difference_cell, (c.score, c.cost, c.minutes))]
            )
            for c in compared
        ),
        "",
    ]


def scores_compare(setups: Sequence[Setup]) -> bool:
    """Tell whether one judge scored every run that has a score, so the scores share a scale."""
    scored = [r for s in setups for r in s.runs if r.judge_median]
    return bool(scored) and one_judge(scored)


def _quality_cell(reading: Reading | None) -> str:
    """Render one setup's quality on one task: the verdict, what decides it, and the score."""
    if reading is None:
        return ABSENT
    weakest = reading.weakest
    decides = list(reading.shortfalls)
    if not decides and weakest is not None:
        decides = [f"weakest: {_criterion_words(weakest)}"]
    word = "holds" if reading.settled else "open"
    passed = f"{sum(r.cleared for r in reading.runs)}/{len(reading.runs)} passed"
    score = "" if reading.score is None else f" · score {reading.score:.1f}"
    return "<br>".join(
        [
            "**falls short**" if reading.shortfalls else word,
            *decides,
            f"{passed}{score}",
        ]
    )


def _dollars(costs: Sequence[float]) -> str:
    """Render the mean cost."""
    return f"${mean(costs):.2f}"


def _spread_cell(
    values: Sequence[float], words: Callable[[Sequence[float]], str]
) -> str:
    """Render a mean, and under it the lowest and the highest run."""
    if not values:
        return ABSENT
    if len(values) < LEAST_RUNS:
        return words(values)
    low, high = words([min(values)]), words([max(values)])
    return words(values) if low == high else f"{words(values)}<br>{low} to {high}"


def _least(readings: Sequence[tuple[Setup, Reading]], figure: str) -> str:
    """Name the setup that holds with the lowest cost or time, or say that none does."""
    held = [
        (value, setup)
        for setup, reading in readings
        if reading.holds and (value := getattr(reading, figure)) is not None
    ]
    if not held:
        return "none yet"
    return min(held, key=lambda pair: pair[0])[1].title


def task_order(setups: Sequence[Setup]) -> list[str]:
    """Order the tasks by what they cost on average, the cheapest first."""
    prices: dict[str, list[float]] = {}
    for s in setups:
        for r in s.runs:
            prices.setdefault(r.task, []).append(list_price(r) or 0.0)
    return sorted(prices, key=lambda task: (mean(prices[task]), task))


def held_on(s: Setup, tasks: Sequence[str], *, judged: bool) -> str:
    """Say on how many of the tasks with a reading a setup holds."""
    read = [r for t in tasks if (r := s.reading(t, judged=judged)) is not None]
    settled = [r.holds for r in read if r.settled]
    return f"{sum(settled)} of {len(settled)}" if settled else ABSENT


def _standing(s: Setup, tasks: Sequence[str], *, judged: bool) -> tuple[str, str]:
    """Return on how many tasks a setup holds, and what the other tasks show."""
    read = {t: s.reading(t, judged=judged) for t in tasks}
    known = {t: r for t, r in read.items() if r is not None}
    groups = {
        "falls short on": [t for t, r in known.items() if r.shortfalls],
        "open on": [t for t, r in known.items() if not r.settled],
        "not run on": [t for t, r in read.items() if r is None],
    }
    rest = [
        f"{words} {', '.join(map(code_cell, named))}"
        for words, named in groups.items()
        if named
    ]
    return held_on(s, tasks, judged=judged), "<br>".join(rest) or ABSENT


def _summary_table(
    setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool
) -> list[str]:
    """Render a row per setup: where it holds, and its average score, cost and time."""
    building = building_tasks(setups)
    rows = []
    for s in setups:
        held, rest = _standing(s, tasks, judged=judged)
        a = average(s, building)
        rows.append(
            table_row(
                [
                    s.title,
                    held,
                    ABSENT if a.score is None or not judged else f"{a.score:.1f}",
                    ABSENT if a.cost is None else f"${a.cost:.2f}",
                    ABSENT if a.minutes is None else time_cell([a.minutes]),
                    rest,
                ]
            )
        )
    head = ["Setup", "Holds on", "Score", "Cost per run", "Time per run", "Other tasks"]
    return [table_row(head), table_rule(len(head)), *rows]


def _task_table(
    title: str,
    setups: Sequence[Setup],
    rows: Sequence[Sequence[str]],
    last: Sequence[str] = (),
) -> list[str]:
    """Render one measure: a row per task, a column per setup."""
    return [
        f"**{title}**",
        "",
        table_row(["Task", *(s.title for s in setups), *last]),
        table_rule(1 + len(setups) + len(last)),
        *map(table_row, rows),
        "",
    ]


def _quality_table(
    setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool
) -> list[str]:
    """Render each setup's quality on each task."""
    rows = [
        [
            code_cell(task),
            *(_quality_cell(s.reading(task, judged=judged)) for s in setups),
        ]
        for task in tasks
    ]
    return _task_table("Quality", setups, rows)


def _price_tables(
    setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool
) -> list[str]:
    """Render cost and time, each in a table of its own."""
    cost, time = [], []
    for task in tasks:
        read = [(s, s.reading(task, judged=judged)) for s in setups]
        known = [(s, r) for s, r in read if r is not None]
        name = code_cell(task)
        cost.append(
            [
                name,
                *(_spread_cell(r.costs if r else [], _dollars) for _s, r in read),
                _least(known, "cost"),
            ]
        )
        time.append(
            [
                name,
                *(_spread_cell(r.times if r else [], time_cell) for _s, r in read),
                _least(known, "minutes"),
            ]
        )
    return [
        *_task_table("Cost per run", setups, cost, ["Cheapest that holds"]),
        *_task_table("Time per run", setups, time, ["Fastest that holds"]),
    ]


def _sweet_spot(setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool) -> str:
    """Name the cheapest setup that holds on every task and the best scored one, or say that none holds."""
    held = []
    building = building_tasks(setups)
    for s in setups:
        read = [r for t in tasks if (r := s.reading(t, judged=judged)) is not None]
        a = average(s, building)
        if (
            len(read) == len(tasks)
            and all(r.holds for r in read)
            and a.cost is not None
        ):
            held.append((a.cost, a.score or 0.0, s.name))
    if not held:
        return "no setup holds on every task yet."
    cost, score, name = min(held)
    said = (
        f"{name}, is the cheapest that holds on every task: ${cost:.2f} per run,"
        f" score {score:.1f}."
    )
    best_cost, best_score, best = max(held, key=lambda h: (h[1], -h[0]))
    if best == name:
        return f"{said} None that holds scores higher."
    return (
        f"{said} The highest score among those that hold is {best_score:.1f}, by {best},"
        f" at ${best_cost:.2f}."
    )


def _picture(words: str, figure: str | None) -> list[str]:
    """Embed a figure, or nothing where none is drawn."""
    return [f"![{words}]({figure})", ""] if figure else []


_LIMITS = (
    "- **One task alone:** its percentage is a hint. All three runs of one shape below"
    " all three of the other happens by chance in one of ten cases.",
    "- **Other work:** the tasks are small to medium changes in one Java project. Large"
    " or unclear work is not measured.",
    "- **Unseen tasks:** both shapes were developed while the bench used these tasks.",
    "- **The judge:** one Claude model scores every change. It is not told who made it,"
    " which does not rule out a taste for its own style. No person has checked its"
    " scores. Two readings of one change can differ by a point.",
    "- **Equal quality:** a score without a visible difference can still hide a small"
    " one.",
    "- **Which model is better:** the harness is built for Claude Code first, so a"
    " difference between models is also one of fit.",
    "- **More runs:** they give a setup more chances to fall short.",
    "- **Exact times:** the runs share one computer with other work, so a run's time"
    " can move by some minutes.",
)


def state_lines(
    setups: Sequence[Setup], figures: tuple[str, str] | None, report: str
) -> list[str]:
    """Render a version in short: every setup overall, the cheapest that holds, each task, and what the runs do not show."""
    judged = scores_compare(setups)
    overall, by_shape = figures or (None, None)
    return [
        OVERALL_HEADING,
        "",
        *_picture("Quality, cost and time of every model and shape", overall),
        f"- **Sweet spot:** {_sweet_spot(setups, task_order(setups), judged=judged)}",
        f"- **Holds:** at least {LEAST_RUNS} runs, every one passed, and no criterion of"
        f" the judge averages below {SCORE_FLOOR:g}.",
        "",
        SHAPES_HEADING,
        "",
        *_picture("Quality, cost and time of each shape per task and model", by_shape),
        f"The full report of this version: [`{report}`]({report}). It adds the aspects of"
        " quality, the defects the judge still finds, every task, and links to the diffs per tool.",
        "",
        LIMITS_HEADING,
        "",
        *_LIMITS,
    ]


def overview_lines(
    setups: Sequence[Setup], figures: tuple[str, ...] | None = None
) -> list[str]:
    """Render the comparison of a version's setups: each of its five figures with the tables behind it."""
    judged = scores_compare(setups)
    tasks = task_order(setups)
    overall, by_shape, aspects, findings, by_task = figures or (None,) * 5
    return [
        OVERALL_HEADING,
        "",
        *_picture("Quality, cost and time of every model and shape", overall),
        *_summary_table(setups, tasks, judged=judged),
        "",
        *_against_lines(setups),
        f"- **Sweet spot:** {_sweet_spot(setups, tasks, judged=judged)}",
        "- **Averages:** score, cost and time over the feature and bugfix tasks, each task"
        " counting once. A setup that has not run every one has no average yet.",
        "- **Against the team:** the difference over the building tasks both shapes have run."
        " The range under it is the 95 percent interval. It covers chance between runs of"
        " these tasks, not other tasks.",
        "",
        SHAPES_HEADING,
        "",
        *_picture("Quality, cost and time of each shape per task and model", by_shape),
        *_quality_table(setups, tasks, judged=judged),
        *_price_tables(setups, tasks, judged=judged),
        QUALITY_HEADING,
        "",
        *_picture("Score of each shape per criterion, task and model", aspects),
        FINDINGS_HEADING,
        "",
        *_picture("Runs of each shape and model with each defect", findings),
        "- **Finished runs:** the judge reads the change as the run left it, after the"
        " setup's own reviews and corrections. It is not told which setup made it, and"
        " nothing is corrected afterwards.",
        "- **Found:** the judge reads each change three times and answers four questions per"
        " aspect. A defect counts in a run when at least two readings find it.",
        "- **Serious:** at least two readings say it would lead the next contributor to a"
        " wrong or a missed change, or a small defect stands in three or more places. Any"
        " other defect costs time and misleads nobody. The run's tests can pass either way.",
        "",
        TASKS_HEADING,
        "",
        *_picture(
            "Quality, cost and time from simple to complex tasks, per model and shape",
            by_task,
        ),
        f"- **Holds:** at least {LEAST_RUNS} runs, every one passed, and no criterion of"
        f" the judge averages below {SCORE_FLOOR:g}. The refusal task has no score and is"
        " read by its runs alone.",
        "- **Falls short:** a run did not pass, or a criterion averages below"
        f" {SCORE_FLOOR:g} over at least {LEAST_RUNS} scored runs. The cell names which."
        f" At {SCORE_FLOOR:g} the worst defect would lead the next contributor to a wrong"
        " change, or a small one stands in three or more places.",
        "- **Open:** nothing fell short, but runs or scores are missing, the bench broke,"
        " or two judges scored the runs.",
        "- **Spread:** under an average or beside it, the lowest and the highest run. The"
        " last figure draws it as a band.",
        "- **Score:** the judge's average over its five criteria and the scored runs, from"
        " 1 to 5. The cheapest setup that holds can still score below a dearer one.",
        "- **Order of the tasks:** by average cost, the cheapest first. It stands for"
        " complexity, which the bench does not measure, so a cost that rises along it is"
        " partly given. The refusal task builds nothing.",
        "- **Model:** the root session's. The team's agents also run the models their files"
        " pin. The generalist's reviewer runs on the root's.",
        "",
        LIMITS_HEADING,
        "",
        *_LIMITS,
        "",
    ]
