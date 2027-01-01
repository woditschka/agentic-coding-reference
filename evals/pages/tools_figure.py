"""Draw the tools pages' figures: every tool on each task, the judge's criteria, and the defects it still found."""

from collections.abc import Callable, Iterable, Sequence
from typing import NamedTuple

from records.run_records import KIND_REFUSAL, TEAM_SIDE, TOOL_TITLES, Run

from pages.page_text import ABSENT, scrub
from pages.tools_page import time_cell
from pages.trial_figure import (
    AVERAGE_ROOM,
    BEST,
    CHARACTER,
    EDGE,
    FLOOR_LINE,
    GRID,
    INK,
    LEAST_WIDTH,
    average_label,
    can_be_drawn,
    column_names,
    figure_bar,
    figure_head,
    figure_line,
    figure_page,
    figure_text,
    model_colors,
    render_findings,
    run_dots,
    tool_names,
)
from pages.trial_overview import (
    FACET_NAMES,
    SCORE_FLOOR,
    Reading,
    Setup,
    setups_of,
    task_order,
)

ROWS_LEFT, ROW_HEIGHT, BAR_HEIGHT, TASK_HEAD = 20.0, 19, 12, 24


class Column(NamedTuple):
    """One measure: its name, where its bars start, their longest length, the value that length stands for, and how to read it."""

    name: str
    left: float
    length: float
    largest: float
    # Each run's value, empty where a run has none.
    values: Callable[[Reading], Sequence[float]]
    words: Callable[[float], str]


def _columns(readings: Sequence[Reading]) -> tuple[Column, ...]:
    """Return quality, cost and time, the last two scaled to the largest run."""
    cost = max((c for r in readings for c in r.costs), default=1.0)
    time = max((t for r in readings for t in r.times), default=1.0)
    return (
        Column("Quality, 1 to 5", 190, 150, BEST, lambda r: r.scores, "{:.1f}".format),
        Column("Cost per run", 430, 185, cost, lambda r: r.costs, "${:.2f}".format),
        Column(
            "Time per run", 680, 180, time, lambda r: r.times, lambda v: time_cell([v])
        ),
    )


def _criteria_columns() -> tuple[Column, ...]:
    """Return a column per criterion of the judge."""

    def scores(facet: str) -> Callable[[Reading], list[float]]:
        return lambda r: [
            run.judge_median[facet]
            for run in r.runs
            if run.judge_median and facet in run.judge_median
        ]

    return tuple(
        Column(
            name.capitalize(), 170 + i * 142, 92, BEST, scores(facet), "{:.1f}".format
        )
        for i, (facet, name) in enumerate(FACET_NAMES.items())
    )


def _bar(column: Column, reading: Reading, y: float, color: str) -> list[str]:
    """Draw the average of a tool's runs as a bar, its number before it and every run as a dot on it."""
    values = column.values(reading)
    if not values:
        refused = reading.runs[0].task_kind == KIND_REFUSAL and not reading.failed
        word = "declined" if refused and column.largest == BEST else ABSENT
        return [average_label(column.left, y + 10, word)]
    middle = sum(values) / len(values)
    scale = column.length / column.largest
    size = max(middle * scale, 1), BAR_HEIGHT
    return [
        figure_bar(column.left, y, size, f' fill="{color}"'),
        *run_dots(column.left, y + BAR_HEIGHT / 2, scale, values),
        average_label(column.left, y + 10, column.words(middle)),
    ]


def _legend(setups: Sequence[Setup]) -> list[str]:
    """Name each tool's root model beside its color."""
    lines, x = [], ROWS_LEFT
    for s, color in zip(setups, model_colors(setups).values(), strict=True):
        words = f"{TOOL_TITLES[s.tool]}, {scrub(s.model)}"
        lines.append(figure_bar(x, 64, (18, 11), f' fill="{color}"'))
        lines.append(figure_text(x + 25, 74, words))
        x += len(words) * CHARACTER + 50
    return lines


def _by_task(
    setups: Sequence[Setup],
    tasks: Sequence[str],
    columns: Sequence[Column],
    floor: float | None = None,
) -> tuple[list[str], float]:
    """Draw a block per task with a row per tool, and return where the last one ends."""
    body, y = [], 92.0
    colors, tools = model_colors(setups), tool_names(setups)
    names = [(c.left - AVERAGE_ROOM, c.name) for c in columns]
    body += column_names(y + 12, names)
    y += 20
    for task in tasks:
        look = f' fill="{INK}" font-weight="700" font-size="13"'
        body.append(figure_text(ROWS_LEFT, y + 15, task, look))
        y += TASK_HEAD
        read = [(s, r) for s in setups if (r := s.reading(task, judged=True))]
        for s, reading in read:
            look = f' fill="{INK}"'
            body.append(
                figure_text(ROWS_LEFT + 12, y + 10, tools[s.tool, s.model], look)
            )
            for c in columns:
                body += _bar(c, reading, y, colors[s.tool, s.model])
            y += ROW_HEIGHT
        if floor is not None:
            for c in columns:
                x = c.left + c.length * floor / c.largest
                ends = (x, y - ROW_HEIGHT * len(read) - 2), (x, y - 5)
                body.append(figure_line(*ends, f'"{FLOOR_LINE}"'))
        body.append(figure_line((ROWS_LEFT, y), (LEAST_WIDTH - EDGE, y), f'"{GRID}"'))
        y += 4
    return body, y + 8


def render_tool_tasks(setups: Sequence[Setup], version: str) -> str:
    """Draw every tool's score, cost and time on each task."""
    tasks = task_order(setups)
    readings = [r for t in tasks for s in setups if (r := s.reading(t, judged=True))]
    title = f"Quality, cost and time, task by task on {version}"
    how = (
        "Bar and number: the average. Dot: one run. Quality: longer is better."
        " Cost and time: shorter is better."
    )
    body, end = _by_task(setups, tasks, _columns(readings))
    return figure_page(
        title, LEAST_WIDTH, end, [*figure_head(title, how), *_legend(setups), *body]
    )


def render_tool_quality(setups: Sequence[Setup], version: str) -> str:
    """Draw what the judge gave every tool on each criterion, task by task."""
    tasks = [
        t
        for t in task_order(setups)
        if any(r.judge_median for s in setups for r in s.runs if r.task == t)
    ]
    title = f"The aspects of quality on {version}"
    how = (
        f"Bar and number: the judge's average from 1 to {BEST:g}, longer is better. Dot: one"
        f" run. Line: {SCORE_FLOOR:g}, where a defect would mislead the next contributor."
    )
    body, end = _by_task(setups, tasks, _criteria_columns(), SCORE_FLOOR)
    return figure_page(
        title, LEAST_WIDTH, end, [*figure_head(title, how), *_legend(setups), *body]
    )


def tools_drawings(runs: Iterable[Run]) -> tuple[str, str, str] | None:
    """Draw one version's three figures, or None without two tools one judge scored."""
    setups = setups_of((TEAM_SIDE, r) for r in runs if r.trial is None)
    if not can_be_drawn(setups):
        return None
    version = scrub(setups[0].runs[0].version)
    return (
        render_tool_tasks(setups, version),
        render_tool_quality(setups, version),
        # With one shape per tool the trial's figure reads as one row per defect.
        render_findings(setups, version),
    )
