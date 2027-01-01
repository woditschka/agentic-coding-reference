"""Set the versions of a page beside each other: the averages, the table, and the figure over time."""

import itertools
from collections.abc import Callable, Mapping, Sequence
from itertools import cycle
from typing import NamedTuple

from records.run_records import ARM_TITLES, KIND_REFUSAL, TEAM_SIDE, TOOL_TITLES

from pages.page_text import ABSENT, code_cell, scrub, table_row, table_rule
from pages.tools_page import time_cell
from pages.trial_figure import (
    GRID,
    INK,
    LEAST_WIDTH,
    MODEL_COLORS,
    SCORE_TICKS,
    SMALL,
    SURFACE,
    figure_bar,
    figure_head,
    figure_line,
    figure_page,
    figure_text,
    round_ticks,
)
from pages.trial_overview import (
    Average,
    Setup,
    average,
    building_tasks,
    scores_compare,
)

TREND_HEADING = "## Over the versions"
ROWS_LEFT = 20.0
# Each version's setups, the newest version first.
VersionSetups = Mapping[str, Sequence[Setup]]
NO_AVERAGE = Average(None, None, None)


class Point(NamedTuple):
    """One setup in one version: its root model, and its averages over the tasks every version has."""

    version: str
    model: str
    figures: Average


GRAPH_LEFT, GRAPH_RIGHT, GRAPH_HEIGHT = 50.0, 860.0, 170.0
# The oldest version leaves room for its amounts on the left, the newest for
# its amounts and the rows' names on the right.
OLDEST, NEWEST = 120.0, 650.0
# The guiding lines above the lowest one, and how close two amounts may stand.
GUIDE_STEPS, AMOUNT_ROOM = 4, 14.0
# A dot this close above leaves no room for an amount between the two.
CLOSE = 30.0
# How much of its color an earlier root model keeps.
PALE = 0.45
# The bars of the root models end behind the newest version, with room for a name.
BAR_HEIGHT, BARS_END = 18, 770.0


class TrendRow(NamedTuple):
    """One line of the figure: a tool, and its shape where a page compares several."""

    tool: str
    side: str
    points: tuple[Point, ...]


class Measure(NamedTuple):
    """One graph: its name, its guiding lines, and how a value is read and worded."""

    name: str
    ticks: tuple[float, ...]
    read: Callable[[Average], float | None]
    words: Callable[[float], str]


class Graph(NamedTuple):
    """Where one measure is drawn, and how many versions share its width."""

    measure: Measure
    floor: float
    versions: int

    def across(self, index: int) -> float:
        """Return where a version stands."""
        return OLDEST + index * (NEWEST - OLDEST) / max(1, self.versions - 1)

    def up(self, value: float) -> float:
        """Return how high a value stands between the lowest and the highest line."""
        ticks = self.measure.ticks
        share = (value - ticks[0]) / (ticks[-1] - ticks[0])
        return self.floor - GRAPH_HEIGHT * share


class Look(NamedTuple):
    """How one row is told apart: its color, its dashes and its name."""

    color: str
    dashes: str
    name: str

    def shade(self, *, newest: bool) -> str:
        """Return the color for the newest root model, and a pale one for an earlier model."""
        if newest:
            return self.color
        parts = (int(self.color[i : i + 2], 16) for i in (1, 3, 5))
        return "#" + "".join(f"{round(255 - (255 - p) * PALE):02x}" for p in parts)

    @property
    def ink(self) -> str:
        """Return the color dark enough for small text."""
        parts = (int(self.color[i : i + 2], 16) for i in (1, 3, 5))
        return "#" + "".join(f"{round(part * 0.68):02x}" for part in parts)


def _looks(rows: Sequence[TrendRow]) -> list[Look]:
    """Give every tool its color, and the trial's shape dashes where a page compares shapes."""
    tools = list(dict.fromkeys(row.tool for row in rows))
    colors = dict(zip(tools, cycle(MODEL_COLORS), strict=False))
    compares = len({row.side for row in rows}) > 1
    return [
        Look(
            colors[row.tool],
            ' stroke-dasharray="5 4"' if row.side != TEAM_SIDE else "",
            TOOL_TITLES[row.tool]
            + (f", {ARM_TITLES[row.side].lower()}" if compares else ""),
        )
        for row in rows
    ]


def _spread(heights: Sequence[float]) -> list[float]:
    """Move ordered heights apart until two amounts no longer touch, each as little as its neighbors allow."""
    down, up = list(heights), list(heights)
    for i in range(1, len(heights)):
        down[i] = max(down[i], down[i - 1] + AMOUNT_ROOM)
        up[-i - 1] = min(up[-i - 1], up[-i] - AMOUNT_ROOM)
    return [(a + b) / 2 for a, b in zip(down, up, strict=True)]


def _model_spans(row: TrendRow) -> list[tuple[int, str]]:
    """Return each root model of a row with the first version it ran in."""
    known = [(i, p.model) for i, p in enumerate(row.points) if p.model]
    groups = itertools.groupby(known, key=lambda entry: entry[1])
    return [next(group) for _, group in groups]


def _model_bars(
    rows: Sequence[TrendRow], looks: Sequence[Look], graph: Graph
) -> list[str]:
    """Draw which root model each tool ran in which version, a bar per model, the newest one full."""
    body, y = [], graph.floor
    drawn = {row.tool: (row, look) for row, look in zip(rows, looks, strict=True)}
    for row, look in drawn.values():
        spans = _model_spans(row)
        starts = [graph.across(first) for first, _ in spans]
        for (_, model), (start, end) in zip(
            spans, itertools.pairwise([*starts, BARS_END]), strict=True
        ):
            newest = model == spans[-1][1]
            fill = f' fill="{look.shade(newest=newest)}"'
            body.append(figure_bar(start, y, (end - start - 2, BAR_HEIGHT), fill))
            words = f' fill="{INK}" font-weight="600" text-anchor="middle"{SMALL}'
            body.append(figure_text((start + end) / 2, y + 13, scrub(model), words))
        name = f' fill="{look.ink}" font-weight="600"{SMALL}'
        body.append(figure_text(BARS_END + 8, y + 13, TOOL_TITLES[row.tool], name))
        y += BAR_HEIGHT + 4
    return body


def _guides(graph: Graph, versions: Sequence[str]) -> list[str]:
    """Draw a graph's guiding lines, each named on its left, and the versions under it."""
    body = []
    for tick in graph.measure.ticks:
        y = graph.up(tick)
        body.append(figure_line((GRAPH_LEFT, y), (GRAPH_RIGHT, y), f'"{GRID}"'))
        look = f' text-anchor="end"{SMALL}'
        body.append(figure_text(GRAPH_LEFT - 8, y + 4, f"{tick:g}", look))
    look = f' text-anchor="middle"{SMALL}'
    return body + [
        figure_text(graph.across(i), graph.floor + 17, scrub(version), look)
        for i, version in enumerate(versions)
    ]


def _row_line(row: TrendRow, graph: Graph, look: Look) -> list[str]:
    """Draw one row over the versions, pale while an earlier root model ran."""
    values = [graph.measure.read(p.figures) for p in row.points]
    spots = [
        None if v is None else (graph.across(i), graph.up(v))
        for i, v in enumerate(values)
    ]
    newest = _model_spans(row)[-1][1]
    shades = [look.shade(newest=p.model == newest) for p in row.points]
    # A stretch keeps the shade of the version it starts at.
    lines = [
        figure_line(a, b, f'"{shade}" stroke-width="2.4"{look.dashes}')
        for (a, b), shade in zip(itertools.pairwise(spots), shades, strict=False)
        if a and b
    ]
    return lines + [
        f'<circle cx="{spot[0]:.1f}" cy="{spot[1]:.1f}" r="4" fill="{shade}"'
        f' stroke="{SURFACE}" stroke-width="1.5"/>'
        for spot, shade in zip(spots, shades, strict=True)
        if spot
    ]


class Amount(NamedTuple):
    """One value of one version: its height, its words and its row's look."""

    y: float
    words: str
    look: Look


def _write(amounts: Sequence[Amount], x: float, anchor: str) -> list[str]:
    """Write ordered amounts in their rows' colors, none on another."""
    style = (
        f' font-weight="600" text-anchor="{anchor}" stroke="{SURFACE}"'
        f' stroke-width="4" stroke-linejoin="round" paint-order="stroke"{SMALL}'
    )
    heights = _spread([amount.y for amount in amounts])
    return [
        figure_text(x, y + 4, a.words, f' fill="{a.look.ink}"{style}')
        for y, a in zip(heights, amounts, strict=True)
    ]


def _beside_the_lines(amounts: Sequence[Amount]) -> list[Amount]:
    """Move each amount over its dot, or under it where another dot lies close above."""
    return [
        a._replace(y=a.y + (14 if i and a.y - amounts[i - 1].y < CLOSE else -14))
        for i, a in enumerate(amounts)
    ]


def _amounts(
    rows: Sequence[TrendRow], looks: Sequence[Look], graph: Graph, index: int
) -> list[str]:
    """Write one version's amounts where no line runs, the newest version's with the rows' names."""
    x = graph.across(index)
    read = sorted(
        Amount(graph.up(value), graph.measure.words(value), look)
        for row, look in zip(rows, looks, strict=True)
        if (value := graph.measure.read(row.points[index].figures)) is not None
    )
    if index == graph.versions - 1:
        named = [a._replace(words=f"{a.words}  {a.look.name}") for a in read]
        return _write(named, x + 11, "start")
    if index == 0:
        return _write(read, x - 11, "end")
    if any(look.dashes for look in looks):
        # Two shapes of every tool crowd a version between; the table has them.
        return []
    return _write(_beside_the_lines(read), x, "middle")


def _measures(rows: Sequence[TrendRow]) -> tuple[Measure, ...]:
    """Return the three graphs, each on one scale for every row."""
    figures = [p.figures for row in rows for p in row.points]
    cost = max((f.cost for f in figures if f.cost), default=1.0)
    time = max((f.minutes for f in figures if f.minutes), default=1.0)
    return (
        Measure("Quality, 1 to 5", SCORE_TICKS, lambda f: f.score, "{:.1f}".format),
        Measure(
            "Cost per run, in dollars",
            round_ticks(cost, GUIDE_STEPS),
            lambda f: f.cost,
            "${:.2f}".format,
        ),
        Measure(
            "Time per run, in minutes",
            round_ticks(time, GUIDE_STEPS),
            lambda f: f.minutes,
            lambda v: time_cell([v]),
        ),
    )


def render_version_trend(title: str, rows: Sequence[TrendRow]) -> str:
    """Draw a graph per measure, one below the other, with every row over the versions, the oldest first."""
    looks = _looks(rows)
    body = figure_head(
        title,
        "Average per run over the tasks that build something. Pale: an earlier root model.",
    )
    versions = [p.version for p in rows[0].points]
    heading = f' fill="{INK}" font-weight="700" font-size="13"'
    body.append(figure_text(ROWS_LEFT, 84, "Root model", heading))
    measures = _measures(rows)
    bars = Graph(measures[0], 96, len(versions))
    body += _model_bars(rows, looks, bars)
    y = 112.0 + len({row.tool for row in rows}) * (BAR_HEIGHT + 4)
    for measure in measures:
        body.append(figure_text(ROWS_LEFT, y + 18, measure.name, heading))
        graph = Graph(measure, y + GRAPH_HEIGHT + 40, len(versions))
        body += _guides(graph, versions)
        for row, look_of_row in zip(rows, looks, strict=True):
            body += _row_line(row, graph, look_of_row)
        for index in range(len(versions)):
            body += _amounts(rows, looks, graph, index)
        y = graph.floor + 34
    return figure_page(title, LEAST_WIDTH, y, body)


def version_averages(setups: VersionSetups) -> dict[str, list[Average]]:
    """Average each setup over the tasks every version has run, without a score where the judges differ."""
    shared = set.intersection(*(set(building_tasks(own)) for own in setups.values()))
    judged = scores_compare([s for own in setups.values() for s in own])
    read = {
        v: [average(s, sorted(shared)) if shared else NO_AVERAGE for s in own]
        for v, own in setups.items()
    }
    return {
        v: [Average(a.cost, a.minutes, a.score if judged else None) for a in own]
        for v, own in read.items()
    }


def trend_rows(setups: VersionSetups) -> list[TrendRow]:
    """Return each tool's points in each shape, the oldest version first; of two models in one version the one with more runs is drawn."""
    averages = version_averages(setups)
    keys = dict.fromkeys(
        (tool, s.side)
        for tool in TOOL_TITLES
        for own in setups.values()
        for s in own
        if s.tool == tool
    )
    rows = []
    for tool, side in keys:
        points = []
        for v in reversed(list(setups)):
            own = [
                (s, a)
                for s, a in zip(setups[v], averages[v], strict=True)
                if (s.tool, s.side) == (tool, side)
            ]
            most = max(own, key=lambda pair: len(pair[0].runs), default=None)
            points.append(
                Point(v, most[0].model, most[1]) if most else Point(v, "", NO_AVERAGE)
            )
        if any(p.figures.cost is not None for p in points):
            rows.append(TrendRow(tool, side, tuple(points)))
    return rows


def trend_table(setups: VersionSetups, links: Mapping[str, str]) -> list[str]:
    """Render a row per version and setup, the newest version first and linked to its report."""
    averages = version_averages(setups)
    compares = len({s.side for own in setups.values() for s in own}) > 1
    shape = ["Shape"] if compares else []
    head = ["Version", "Tool", *shape, "Root model", "Passed", "Score", "Cost", "Time"]
    rows = [
        table_row(
            [
                f"[{v}]({links[v]})",
                TOOL_TITLES[s.tool],
                *([ARM_TITLES[s.side]] if compares else []),
                code_cell(s.model),
                f"{sum(r.cleared for r in s.runs)}/{len(s.runs)}",
                ABSENT if a.score is None else f"{a.score:.1f}",
                ABSENT if a.cost is None else f"${a.cost:.2f}",
                ABSENT if a.minutes is None else time_cell([a.minutes]),
            ]
        )
        for v, own in setups.items()
        for s, a in zip(own, averages[v], strict=True)
    ]
    return [table_row(head), table_rule(len(head)), *rows, ""]


def trend_notes(setups: VersionSetups) -> list[str]:
    """State what the averages cover and how far two versions compare."""
    tasks = {
        r.task
        for own in setups.values()
        for s in own
        for r in s.runs
        if r.task_kind != KIND_REFUSAL
    }
    return [
        "- **Score, Cost, Time:** averages over the feature and bugfix tasks every version"
        f" has run, {len(tasks)} on record, each task counting once. A tool that has not"
        " run every one in a version has no average there yet.",
        "- **Passed:** of all runs, the refusal task's included.",
        "- **What changed:** between two versions the harness changed, and so did the"
        " tools, for some the root model and the base commit of the fixture. A difference"
        " is not the harness's alone.",
        "- **Chance:** two rounds of the same version differ too. Three runs per task show"
        " a large move, not a small one.",
        "",
    ]
