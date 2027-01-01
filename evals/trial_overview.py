"""Compare every model and shape of one version on a trial's page: where each holds, where it falls short, and what it costs."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from statistics import mean

from page_text import (
    ABSENT,
    SECONDS_PER_MINUTE,
    code_cell,
    count_of,
    table_row,
    table_rule,
)
from run_records import (
    ARM_TITLES,
    JUDGE_FACETS,
    KIND_REFUSAL,
    STATUS_COMPLETE,
    TEAM_SIDE,
    TOOL_TITLES,
    Run,
)
from tools_page import list_price, missed_part, one_judge, time_cell

OVERVIEW_HEADING = "### Where each setup holds"
# The judge gives 3 where the worst defect it found would mislead the next
# contributor. Below that, defects of that weight add up or one is severe.
SCORE_FLOOR = 3.0
# One run shows that a setup can hold, never that it does.
LEAST_RUNS = 2
# The status of a run that broke before its session gave a result.
STATUS_BROKEN = "error"
FACET_NAMES = {
    "design_fit": "design",
    "test_quality": "tests",
    "maintainability": "maintainability",
    "doc_fit": "docs",
    "doc_writing": "writing",
}


@dataclass(frozen=True, slots=True)
class Reading:
    """What one setup's runs of one task show: how many, what fell short, and whether that settles it."""

    runs: tuple[Run, ...]
    shortfalls: tuple[str, ...]
    # Every run was measured, and scored where its task has a score.
    complete: bool
    # The judge's mean over its criteria and the scored runs.
    score: float | None

    @property
    def holds(self) -> bool:
        """Tell whether enough runs were read and nothing fell short."""
        return self.settled and not self.shortfalls

    @property
    def settled(self) -> bool:
        """Tell whether the runs suffice for a reading."""
        return bool(self.shortfalls) or (len(self.runs) >= LEAST_RUNS and self.complete)

    @property
    def cost(self) -> float | None:
        """Return the mean cost per run."""
        return _mean(list_price(r) for r in self.runs)

    @property
    def minutes(self) -> float | None:
        """Return the mean time per run."""
        seconds = _mean(r.wall for r in self.runs)
        return None if seconds is None else seconds / SECONDS_PER_MINUTE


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
            return Reading(runs, tuple(missed), all(map(_measured, runs)), None)
        scored = [r for r in runs if r.judge_median] if judged else []
        # One run's score can be off by a point, so it settles nothing alone.
        low = _low_scores(scored) if len(scored) >= LEAST_RUNS else []
        complete = len(scored) == len(runs) and all(map(_measured, runs))
        return Reading(runs, (*missed, *low), complete, _run_score(scored))

    def average(self, tasks: Sequence[str]) -> tuple[float, float] | None:
        """Return the mean cost and judge score over the tasks, None unless every task has both."""
        costs, scores = [], []
        for task in tasks:
            runs = [r for r in self.runs if r.task == task]
            costs.append(_mean(list_price(r) for r in runs))
            scores.append(_run_score([r for r in runs if r.judge_median]))
        cost, score = _mean(costs), _mean(scores)
        return None if cost is None or score is None else (cost, score)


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
    listed = list(values)
    known = [v for v in listed if v is not None]
    return mean(known) if known and len(known) == len(listed) else None


def _low_scores(runs: Sequence[Run]) -> list[str]:
    """Name each criterion whose mean score over the runs lies under the floor."""
    low = []
    for facet in JUDGE_FACETS:
        scores = [m[facet] for r in runs if facet in (m := r.judge_median or {})]
        if scores and mean(scores) < SCORE_FLOOR:
            low.append(f"{FACET_NAMES[facet]} {mean(scores):.1f}")
    return low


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


def scores_compare(setups: Sequence[Setup]) -> bool:
    """Tell whether one judge scored every run that has a score, so the scores share a scale."""
    scored = [r for s in setups for r in s.runs if r.judge_median]
    return bool(scored) and one_judge(scored)


def _cell(reading: Reading | None) -> str:
    """Render one setup on one task: its verdict word, then its figures."""
    if reading is None:
        return ABSENT
    if reading.shortfalls:
        word = f"**falls short**<br>{'<br>'.join(reading.shortfalls)}"
    elif reading.settled:
        word = "holds"
    else:
        word = "open"
    passed = f"{sum(r.cleared for r in reading.runs)}/{len(reading.runs)} passed"
    cost = ABSENT if reading.cost is None else f"${reading.cost:.2f}"
    time = ABSENT if reading.minutes is None else time_cell([reading.minutes])
    score = "" if reading.score is None else f" · score {reading.score:.1f}"
    return f"{word}<br>{passed}{score}<br>{cost} · {time}"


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


def _task_order(setups: Sequence[Setup]) -> list[str]:
    """Order the tasks by what they cost on average, the cheapest first."""
    prices: dict[str, list[float]] = {}
    for s in setups:
        for r in s.runs:
            prices.setdefault(r.task, []).append(list_price(r) or 0.0)
    return sorted(prices, key=lambda task: (mean(prices[task]), task))


def _summary_lines(
    setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool
) -> list[str]:
    """Render, per setup, on how many tasks it holds and what the other tasks show."""
    lines = []
    for s in setups:
        read = {t: s.reading(t, judged=judged) for t in tasks}
        known = {t: r for t, r in read.items() if r is not None}
        settled = [r for r in known.values() if r.settled]
        groups = {
            "falls short on": [t for t, r in known.items() if r.shortfalls],
            "open on": [t for t, r in known.items() if not r.settled],
            "not run on": [t for t, r in read.items() if r is None],
        }
        said = (
            f"holds on {sum(r.holds for r in settled)} of"
            f" {count_of(len(settled), 'settled task')}"
            if settled
            else "no reading yet"
        )
        for words, named in groups.items():
            if named:
                said += f"; {words} {', '.join(map(code_cell, named))}"
        lines.append(f"- **{s.name}:** {said}.")
    return [
        *lines,
        f"- **Sweet spot:** {_sweet_spot(setups, tasks, judged=judged)}",
    ]


def _sweet_spot(setups: Sequence[Setup], tasks: Sequence[str], *, judged: bool) -> str:
    """Name the cheapest setup that holds on every task and the best scored one, or say that none holds."""
    held = []
    for s in setups:
        read = [r for t in tasks if (r := s.reading(t, judged=judged)) is not None]
        cost = _mean(r.cost for r in read)
        score = _mean(r.score for r in read if r.score is not None)
        if len(read) == len(tasks) and all(r.holds for r in read) and cost is not None:
            held.append((cost, score or 0.0, s.name))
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


def overview_lines(setups: Sequence[Setup], figure: str | None = None) -> list[str]:
    """Render the comparison of a version's setups: the figure, a line per setup, and the grid by task."""
    judged = scores_compare(setups)
    tasks = _task_order(setups)
    rows = []
    for task in tasks:
        read = [(s, s.reading(task, judged=judged)) for s in setups]
        known = [(s, r) for s, r in read if r is not None]
        rows.append(
            table_row(
                [
                    code_cell(task),
                    *(_cell(r) for _s, r in read),
                    _least(known, "cost"),
                    _least(known, "minutes"),
                ]
            )
        )
    picture = (
        [
            f"![Cost against the judge's score, one point per model and shape]({figure})",
            "",
        ]
        if figure
        else []
    )
    return [
        OVERVIEW_HEADING,
        "",
        *picture,
        *_summary_lines(setups, tasks, judged=judged),
        "",
        table_row(
            [
                "Task",
                *(s.title for s in setups),
                "Cheapest that holds",
                "Fastest that holds",
            ]
        ),
        table_rule(len(setups) + 3),
        *rows,
        "",
        f"- **Holds:** at least {LEAST_RUNS} runs, every one passed, and no criterion of"
        f" the judge averages below {SCORE_FLOOR:g}. The refusal task has no score and is"
        " read by its runs alone.",
        "- **Falls short:** a run did not pass, or a criterion averages below"
        f" {SCORE_FLOOR:g} over at least {LEAST_RUNS} scored runs. The cell names which."
        f" At {SCORE_FLOOR:g} the worst defect would lead the next contributor to a wrong"
        " change, or a small one stands in three or more places.",
        "- **Open:** nothing fell short, but runs or scores are missing, the bench broke,"
        " or two judges scored the runs.",
        "- **Score:** the judge's average over its five criteria and the scored runs, from"
        " 1 to 5. The cheapest setup that holds can still score below a dearer one.",
        "- **Figure:** the averages of the feature and bugfix tasks every setup has run. A"
        " point can stand high while one criterion falls short, so its label counts the"
        " tasks it holds on. A run without a score counts in the cost alone.",
        "- **Model:** the root session's. The team's agents also run the models their files"
        " pin. The generalist's reviewer runs on the root's.",
        "- **Order:** by average cost, the cheapest first. The refusal task builds nothing.",
        "- **Limits:** a few runs per task on one Java project. The judge is a Claude model"
        " and also scored changes Claude wrote. Its readings of one run can differ by a"
        " point, so a criterion near the floor can change with another run. More runs give"
        " a setup more chances to fall short.",
        "",
    ]
