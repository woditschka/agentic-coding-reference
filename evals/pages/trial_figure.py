"""Draw a trial's five figures, as SVG beside its page: every setup overall, the quality and the price of each shape per task, the defects the judge found, and every measure from simple to complex tasks."""

import math
from collections.abc import Sequence
from html import escape
from itertools import cycle
from typing import NamedTuple

from records.judge_verdict import FACET_QUESTIONS
from records.run_records import ARM_TITLES, KIND_REFUSAL, TEAM_SIDE, TOOL_TITLES

from pages.page_text import ABSENT, scrub
from pages.tools_page import time_cell
from pages.trial_overview import (
    FACET_NAMES,
    LEAST_RUNS,
    SCORE_FLOOR,
    AgainstTeam,
    Average,
    Reading,
    Setup,
    against_team,
    average,
    building_tasks,
    held_on,
    scores_compare,
    task_order,
)

SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
SHADE, FLOOR_LINE = "#efefef", "#8a8a8a"
# A palette in an order checked for color blindness, one color per model.
MODEL_COLORS = (
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
)
RADIUS = 5
CHARACTER = 6.7
LEFT, EDGE, TOP = 56, 14, 124
LEAST_WIDTH = 880
MOST_TICKS = 5
TICK_STEPS = (0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200)
SCORE_TICKS = (1.0, 2.0, 3.0, 4.0, 5.0)
LEAST_PANEL_WIDTH, TASK_PANEL_GAP, ROW_GAP = 262, 20, 22
# The averages stand before their bars, under the start of the column's name.
AVERAGE_ROOM = 44
SCORE_LEFT, PRICE_LEFTS, TASK_BAR, TASK_END = 215.0, (462.0, 695.0), 112, 169
SMALL = ' font-size="11"'
# An amount stands out from the guiding line behind it.
AMOUNT = (
    f' fill="{INK}" text-anchor="middle" stroke="{SURFACE}" stroke-width="4"'
    ' stroke-linejoin="round" paint-order="stroke"'
)
BEST = 5.0
# From this rating on a defect would lead the next contributor to a wrong or a
# missed change, by the judge's rubric.
SERIOUS = 2
FINDINGS_LEFT, LEAST_FINDINGS_STEP = 285.0, 190.0
# The defect behind each question of the judge's rubric, in a reader's words.
DEFECT_NAMES = {
    "placement": "business rule in the wrong layer",
    "model": "data changed past its owner, or untyped",
    "boundaries": "too visible, or a wrong dependency",
    "fit_for_purpose": "code nobody asked for",
    "proof": "test passes when the behavior breaks",
    "gaps": "behavior without a test",
    "readable": "unclear test name or values",
    "independent": "test depends on shared data or a date",
    "one_place": "same rule in several places",
    "surprise": "misleading name, or two jobs in one",
    "test_coupling": "tests tied to the implementation",
    "test_weight": "tests that repeat each other",
    "stale": "statement that is no longer true",
    "missing": "new behavior not described",
    "contradiction": "statements that disagree",
    "noise": "repeats itself or the code",
    "clear": "sentence to read twice",
    "concise": "words that say nothing",
    "exact": "vague word instead of a fact",
    "right_level": "detail in the wrong document",
}
QUALITY_LEFT, QUALITY_STEP, QUALITY_BAR = 185.0, 138.0, 84.0
# The longest piece of a task's name or a criterion's that fits under its place.
LABEL_CHARACTERS = 9
LINE_HEIGHT, NAME_HEIGHT = 12, 13


class Scale(NamedTuple):
    """A measure's values on a stretch of the page."""

    ticks: tuple[float, ...]
    start: float
    end: float

    def at(self, value: float) -> float:
        """Return where a value stands."""
        low, high = self.ticks[0], self.ticks[-1]
        return self.start + (self.end - self.start) * (value - low) / (high - low)


class Spot(NamedTuple):
    """One setup on one task: its place from left to right, its average, and its lowest and highest run."""

    x: float
    middle: float
    low: float
    high: float


def figure_text(x: float, y: float, words: str, extra: str = "") -> str:
    """Render one line of text."""
    return f'<text x="{x:.1f}" y="{y:.1f}"{extra}>{escape(words)}</text>'


def _mark(x: float, y: float, color: str, side: str) -> str:
    """Draw one shape's average: filled for the team, hollow for the other shape."""
    fill, stroke = (color, SURFACE) if side == TEAM_SIDE else (SURFACE, color)
    width = 1.5 if side == TEAM_SIDE else 2.5
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{RADIUS}" fill="{fill}"'
        f' stroke="{stroke}" stroke-width="{width}"/>'
    )


def _dashes(side: str) -> str:
    """Return how one shape's line is drawn: whole for the team, dashed for the other shape."""
    return "" if side == TEAM_SIDE else ' stroke-dasharray="5 4"'


def figure_line(start: tuple[float, float], end: tuple[float, float], look: str) -> str:
    """Draw a line in the color and width its look names."""
    (x1, y1), (x2, y2) = start, end
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke={look}/>'
    )


def _ticks(largest: float) -> tuple[float, ...]:
    """Return round steps from zero to just past the largest value."""
    step = next((s for s in TICK_STEPS if largest / s < MOST_TICKS), TICK_STEPS[-1])
    return tuple(step * i for i in range(math.floor(largest / step) + 2))


def _readings(setups: Sequence[Setup]) -> list[Reading]:
    """Return every setup's reading of every task it ran."""
    return [
        reading
        for task in task_order(setups)
        for s in setups
        if (reading := s.reading(task, judged=True)) is not None
    ]


def _cost_ticks(setups: Sequence[Setup]) -> tuple[float, ...]:
    """Return one cost scale for every panel."""
    return _ticks(max((c for r in _readings(setups) for c in r.costs), default=1.0))


def _time_ticks(setups: Sequence[Setup]) -> tuple[float, ...]:
    """Return one time scale for every panel."""
    return _ticks(max((t for r in _readings(setups) for t in r.times), default=1.0))


def model_colors(setups: Sequence[Setup]) -> dict[tuple[str, str], str]:
    """Give each model on its tool a color, in the order of the setups."""
    named = dict.fromkeys((s.tool, s.model) for s in setups)
    return dict(zip(named, cycle(MODEL_COLORS), strict=False))


def tool_names(setups: Sequence[Setup]) -> dict[tuple[str, str], str]:
    """Name each setup by its tool, or by its model where one tool ran several."""
    models = list(model_colors(setups))
    tools = [tool for tool, _model in models]
    return {
        (tool, model): TOOL_TITLES[tool] if tools.count(tool) == 1 else scrub(model)
        for tool, model in models
    }


def _sides(setups: Sequence[Setup]) -> list[str]:
    """Return the shapes that are compared, in the order of the setups."""
    return list(dict.fromkeys(s.side for s in setups))


def round_ticks(largest: float, most_steps: int) -> tuple[float, ...]:
    """Return round amounts from zero to the first one that holds the largest."""
    size = 10.0 ** math.floor(math.log10(largest / most_steps))
    step = next(
        size * times
        for times in (1, 2, 3, 5, 10)
        if largest <= size * times * most_steps
    )
    return tuple(step * i for i in range(math.ceil(largest / step) + 1))


def figure_head(title: str, how_to_read: str) -> list[str]:
    """Render a figure's title and the line on how to read it."""
    look = f' fill="{INK}" font-size="16" font-weight="600"'
    return [figure_text(20, 28, title, look), figure_text(20, 48, how_to_read)]


def figure_page(title: str, width: float, height: float, body: Sequence[str]) -> str:
    """Wrap a figure's marks in an SVG document."""
    size = f'width="{width:g}" height="{height:g}"'
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}"'
            f' {size} role="img" fill="{MUTED}" font-size="12"'
            ' font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
            f"<title>{escape(title)}</title>",
            f'<rect {size} fill="{SURFACE}"/>',
            *body,
            "</svg>",
            "",
        ]
    )


def _axis_title(top: float, height: float, words: str) -> str:
    """Name a measure along the left edge."""
    middle = top + height / 2
    return figure_text(
        16,
        middle,
        words,
        f' fill="{INK}" text-anchor="middle" transform="rotate(-90 16 {middle:.1f})"',
    )


def _shapes_legend(setups: Sequence[Setup], y: float) -> list[str]:
    """Show each shape's line and mark."""
    lines, x = [], 20.0
    for side in _sides(setups):
        words = ARM_TITLES[side].lower()
        look = f'"{MUTED}" stroke-width="2.2"{_dashes(side)}'
        lines += [
            figure_line((x, y), (x + 28, y), look),
            _mark(x + 14, y, MUTED, side),
            figure_text(x + 36, y + 4, words),
        ]
        x += len(words) * CHARACTER + 62
    return lines


def can_be_drawn(setups: Sequence[Setup]) -> bool:
    """Tell whether there are two setups to compare and one judge scored them."""
    return len(setups) > 1 and scores_compare(setups)


# The bars: every setup overall, then quality and price of the shapes on each task.


class Gauge(NamedTuple):
    """One measure's column of bars: its place, its name, the value its longest bar stands for, and that bar's length."""

    left: float
    name: str
    largest: float
    length: float


def _gauges(
    lefts: tuple[float, float], length: float, figures: Sequence[Average | Reading]
) -> tuple[Gauge, Gauge]:
    """Return the columns for cost and time, each scaled to its largest run or average."""
    columns = [_measures(f) for f in figures]
    cost, time = (
        max((v for c in columns for v in (c[i][0] or 0.0, *c[i][1])), default=0.0)
        or 1.0
        for i in (0, 1)
    )
    return (
        Gauge(lefts[0], "Cost per run", cost, length),
        Gauge(lefts[1], "Time per run", time, length),
    )


def _measures(
    figure: Average | Reading,
) -> tuple[tuple[float | None, list[float]], tuple[float | None, list[float]]]:
    """Return the average cost and time, each with its single runs where the figure stands for one task."""
    if isinstance(figure, Reading):
        return (figure.cost, figure.costs), (figure.minutes, figure.times)
    return (figure.cost, []), (figure.minutes, [])


def _several(values: Sequence[float]) -> Sequence[float]:
    """Return the runs where there is more than the one the average already shows."""
    return values if len(values) >= LEAST_RUNS else ()


def figure_bar(x: float, y: float, size: tuple[float, float], look: str) -> str:
    """Draw a bar or a box of a width and a height."""
    width, height = size
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:g}"'
        f' rx="2"{look}/>'
    )


def run_dots(left: float, y: float, scale: float, values: Sequence[float]) -> list[str]:
    """Draw each run as a dot on the bar of their average."""
    return [
        f'<circle cx="{left + v * scale:.1f}" cy="{y:.1f}" r="2.4" fill="{INK}"'
        f' stroke="{SURFACE}" stroke-width="0.8"/>'
        for v in values
    ]


def average_label(left: float, y: float, words: str) -> str:
    """Write an average before its bar, clear of the dots on it."""
    look = f' fill="{INK}" text-anchor="end"{SMALL}'
    return figure_text(left - 6, y, words, look)


def _bars(
    gauges: tuple[Gauge, Gauge],
    figure: Average | Reading,
    place: tuple[float, float],
    look: str,
) -> list[str]:
    """Draw one setup's cost and time as bars with their values, a missing one as a dash."""
    top, height = place
    measures = _measures(figure)
    cost, minutes = (value for value, _runs in measures)
    labels = (
        ABSENT if cost is None else f"${cost:.2f}",
        ABSENT if minutes is None else time_cell([minutes]),
    )
    lines = []
    for gauge, (value, runs), label in zip(gauges, measures, labels, strict=True):
        scale = gauge.length / gauge.largest
        width = scale * (value or 0.0)
        if value is not None:
            lines.append(figure_bar(gauge.left, top, (max(width, 1), height), look))
        lines += run_dots(gauge.left, top + height / 2, scale, _several(runs))
        lines.append(average_label(gauge.left, top + height / 2 + 4, label))
    return lines


def _bar_look(color: str, side: str) -> str:
    """Return a shape's fill: full for the team, light for the other shape."""
    return f' fill="{color}"' + ("" if side == TEAM_SIDE else ' fill-opacity="0.4"')


def _verdict(x: float, y: float, color: str, reading: Reading | None) -> str:
    """Draw how one task stands: full where it holds, a cross where it falls short, hollow while open."""
    if reading is not None and reading.shortfalls:
        return _cross(x, y)
    if reading is not None and reading.holds:
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}"/>'
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.2" fill="{SURFACE}"'
        f' stroke="{FLOOR_LINE}" stroke-width="1.5"/>'
    )


def _cross(x: float, y: float) -> str:
    """Draw the cross that marks a quality that falls short."""
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{INK}"/>'
        f'<path d="M{x - 2.4:.1f} {y - 2.4:.1f}l4.8 4.8m0 -4.8l-4.8 4.8"'
        f' stroke="{SURFACE}" stroke-width="1.6"/>'
    )


def _model_name(y: float, model: str, color: str) -> str:
    """Write a model's name over its rows."""
    look = f' fill="{color}" font-weight="700" font-size="14"'
    return figure_text(20, y, scrub(model), look)


def column_names(y: float, columns: Sequence[tuple[float, str]]) -> list[str]:
    """Write the name of each column."""
    look = f' fill="{INK}" font-weight="600"'
    return [figure_text(x, y, words, look) for x, words in columns]


def _against_row(
    compared: AgainstTeam, y: float, lefts: tuple[float, ...]
) -> list[str]:
    """Write how far the other shape lies from the team in score, cost and time, each with its range."""
    lines = [figure_text(32, y, "difference", f' fill="{INK}"')]
    measures = (compared.score, compared.cost, compared.minutes)
    for left, difference in zip(lefts, measures, strict=True):
        if difference is None:
            continue
        value, likely = difference.words()
        unit = "" if difference.relative else " points"
        look = f' fill="{INK}" font-weight="700" font-size="13"'
        lines.append(figure_text(left, y, value + unit, look))
        if likely:
            room = AVERAGE_ROOM + 6 if difference.relative else 84
            lines.append(figure_text(left + room, y, f"likely {likely}", SMALL))
    return lines


def render_overall(setups: Sequence[Setup], version: str) -> str:
    """Draw a row per setup: the tasks it holds on, and its average cost and time as bars."""
    tasks = task_order(setups)
    building = building_tasks(setups)
    averages = {id(s): average(s, building) for s in setups}
    gauges = _gauges((374.0, 664.0), 190, list(averages.values()))
    title = f"Every setup overall on {version}"
    quality_left = 130.0
    starts = [g.left - AVERAGE_ROOM for g in gauges]
    compared = against_team(setups)
    body = [
        *figure_head(
            title,
            "Quality: one mark per task, from simple to complex. Cost and time: the"
            " average per run over the tasks that build something, shorter is better.",
        ),
        _verdict(26, 70, MUTED, None),
        figure_text(38, 74, "open"),
        _cross(92, 70),
        figure_text(104, 74, "falls short"),
        f'<circle cx="190" cy="70" r="6" fill="{MUTED}"/>',
        figure_text(202, 74, "holds"),
        *column_names(
            106,
            [
                (quality_left, "Quality holds on"),
                *((g.left - AVERAGE_ROOM, g.name) for g in gauges),
            ],
        ),
    ]
    y = 118.0
    for (tool, model), color in model_colors(setups).items():
        body.append(_model_name(y + 14, model, color))
        y += 24
        for s in setups:
            if (s.tool, s.model) != (tool, model):
                continue
            middle = y + 11
            look = f' fill="{INK}"'
            body.append(figure_text(32, middle + 4, ARM_TITLES[s.side].lower(), look))
            body += [
                _verdict(
                    quality_left + 6 + i * 18, middle, color, s.reading(t, judged=True)
                )
                for i, t in enumerate(tasks)
            ]
            end = quality_left + 10 + len(tasks) * 18
            body.append(
                figure_text(end, middle + 4, held_on(s, tasks, judged=True), look)
            )
            fill = _bar_look(color, s.side)
            body += _bars(gauges, averages[id(s)], (y + 2, 18), fill)
            y += 26
        for c in compared:
            if (c.other.tool, c.other.model) == (tool, model):
                body += _against_row(c, y + 14, (quality_left, *starts))
                y += 26
        y += 12
    return figure_page(title, LEAST_WIDTH, y, body)


def _difference(own: float | None, team: float | None) -> str:
    """Return how far a figure lies from the team's, in percent."""
    if own is None or not team:
        return ""
    return f"{(own / team - 1) * 100:+.0f}%".replace("-", "\N{MINUS SIGN}")


def _score_bar(reading: Reading, y: float, look: str) -> list[str]:
    """Draw a shape's score on a task, or say why it has none, with a cross where the quality falls short."""
    lines = [_cross(SCORE_LEFT - 41, y + 5.5)] if reading.shortfalls else []
    if reading.score is None:
        refused = reading.runs[0].task_kind == KIND_REFUSAL and not reading.failed
        word = "declined" if refused else ABSENT
        return [*lines, figure_text(SCORE_LEFT - 30, y + 9.5, word, SMALL)]
    width = TASK_BAR * reading.score / BEST
    return [
        *lines,
        figure_bar(SCORE_LEFT, y, (width, 11), look),
        *run_dots(SCORE_LEFT, y + 5.5, TASK_BAR / BEST, _several(reading.scores)),
        average_label(SCORE_LEFT, y + 9.5, f"{reading.score:.1f}"),
    ]


def _points(own: float | None, team: float | None) -> str:
    """Return how far a score lies from the team's, in points as both are printed."""
    if own is None or team is None:
        return ""
    apart = f"{round(own, 1) - round(team, 1):+.1f}"
    return apart.replace("-", "\N{MINUS SIGN}") if float(apart) else "0"


def _task_row(
    setups: Sequence[Setup],
    task: str,
    gauges: tuple[Gauge, Gauge],
    row: tuple[float, str],
) -> list[str]:
    """Draw one model on one task: a bar per shape and measure, and how far the other shape lies from the team."""
    top, color = row
    lines = [figure_text(20, top + 19, task, f' fill="{INK}"')]
    read = {s.side: r for s in setups if (r := s.reading(task, judged=True))}
    for i, s in enumerate(setups):
        if s.side not in read:
            continue
        y, look = top + 2 + i * 13, _bar_look(color, s.side)
        lines += _score_bar(read[s.side], y, look)
        lines += _bars(gauges, read[s.side], (y, 11), look)
    team = read.get(TEAM_SIDE)
    others = [r for side, r in read.items() if side != TEAM_SIDE]
    if team and others:
        own = others[0]
        words = (
            _points(own.score, team.score),
            _difference(own.cost, team.cost),
            _difference(own.minutes, team.minutes),
        )
        look = f' fill="{INK}" font-weight="700" font-size="13" text-anchor="end"'
        lines += [
            figure_text(left + TASK_END, top + 19, word, look)
            for left, word in zip((SCORE_LEFT + 14, *PRICE_LEFTS), words, strict=True)
            if word
        ]
    return lines


def render_shapes(setups: Sequence[Setup], version: str) -> str:
    """Draw a block per model and a row per task: each shape's score, cost and time."""
    tasks = task_order(setups)
    gauges = _gauges(PRICE_LEFTS, TASK_BAR, _readings(setups))
    names = [ARM_TITLES[side].lower() for side in _sides(setups)]
    title = f"{' or '.join(names).capitalize()}, task by task on {version}"
    body = [
        *figure_head(
            title,
            "Bar and number: the average. Dot: one run. Quality: longer is better."
            " Cost and time: shorter is better. Bold: the light bar against the full one.",
        ),
        *_bars_legend(setups, "quality falls short: a run failed or an aspect is low"),
    ]
    columns = [(SCORE_LEFT - 30, f"Quality, 1 to {BEST:g}")]
    columns += [(g.left - AVERAGE_ROOM, g.name) for g in gauges]
    y = 94.0
    for (tool, model), color in model_colors(setups).items():
        own = [s for s in setups if (s.tool, s.model) == (tool, model)]
        body.append(_model_name(y + 12, model, color))
        body += column_names(y + 12, columns)
        y += 24
        for task in tasks:
            body += _task_row(own, task, gauges, (y, color))
            y += 36
            body.append(
                figure_line((20, y - 4), (LEAST_WIDTH - 12, y - 4), f'"{GRID}"')
            )
        y += 16
    return figure_page(title, LEAST_WIDTH, y, body)


def _bars_legend(setups: Sequence[Setup], crossed: str) -> list[str]:
    """Show each shape's bar, and say what the cross stands for."""
    lines, x = [], 20.0
    for side in _sides(setups):
        name = ARM_TITLES[side].lower()
        look = _bar_look(MUTED, side)
        lines.append(f'<rect x="{x:.1f}" y="64" width="26" height="11" rx="2"{look}/>')
        lines.append(figure_text(x + 33, 74, name))
        x += len(name) * CHARACTER + 56
    return [*lines, _cross(x + 6, 70), figure_text(x + 18, 74, crossed)]


def _quality_row(
    setups: Sequence[Setup], task: str, top: float, color: str
) -> list[str]:
    """Draw one model's scores on one task: a column per criterion, a bar per shape."""
    lines = [figure_text(20, top + 19, task, f' fill="{INK}"')]
    for column in range(len(FACET_NAMES)):
        x = QUALITY_LEFT + column * QUALITY_STEP + QUALITY_BAR * SCORE_FLOOR / BEST
        lines.append(figure_line((x, top), (x, top + 28), f'"{FLOOR_LINE}"'))
    for i, s in enumerate(setups):
        reading = s.reading(task, judged=True)
        y = top + 2 + i * 13
        for c in reading.criteria if reading else ():
            left = (
                QUALITY_LEFT + list(FACET_NAMES.values()).index(c.name) * QUALITY_STEP
            )
            width = QUALITY_BAR * c.mean / BEST
            lines.append(figure_bar(left, y, (width, 11), _bar_look(color, s.side)))
            look = f' fill="{INK}"{SMALL}'
            lines.append(
                figure_text(left + QUALITY_BAR + 6, y + 9.5, f"{c.mean:.1f}", look)
            )
            if c.mean < SCORE_FLOOR:
                lines.append(_cross(left + QUALITY_BAR + 32, y + 5.5))
    return lines


def render_quality(setups: Sequence[Setup], version: str) -> str:
    """Draw a block per model and a row per scored task: what the judge gave each shape on each criterion."""
    tasks = [
        task
        for task in task_order(setups)
        if any(r.criteria for r in _task_readings(setups, task))
    ]
    title = f"The aspects of quality on {version}"
    body = [
        *figure_head(
            title,
            f"Bars: the judge's average score from 1 to {BEST:g}, longer is better. The line"
            f" in each column marks {SCORE_FLOOR:g}, the least that holds.",
        ),
        *_bars_legend(setups, f"below {SCORE_FLOOR:g}, falls short"),
    ]
    columns = [
        (QUALITY_LEFT + i * QUALITY_STEP, name.capitalize())
        for i, name in enumerate(FACET_NAMES.values())
    ]
    y = 94.0
    for (tool, model), color in model_colors(setups).items():
        own = [s for s in setups if (s.tool, s.model) == (tool, model)]
        body.append(_model_name(y + 12, model, color))
        body += column_names(y + 12, columns)
        y += 24
        for task in tasks:
            body += _quality_row(own, task, y, color)
            y += 36
            body.append(
                figure_line((20, y - 4), (LEAST_WIDTH - 12, y - 4), f'"{GRID}"')
            )
        y += 16
    return figure_page(title, LEAST_WIDTH, y, body)


# The findings: a box per graded run.


def _boxes(
    place: tuple[float, float], pitch: float, ratings: Sequence[int], look: str
) -> list[str]:
    """Draw a box per run, the serious ones first, and count the runs with the defect."""
    x, y = place
    looks = [
        f' fill="{INK}"' if r >= SERIOUS else look if r else f' fill="{SHADE}"'
        for r in sorted(ratings, reverse=True)
    ]
    found = sum(r > 0 for r in ratings)
    ink = f' fill="{INK if found else MUTED}"{SMALL}'
    return [
        *(
            figure_bar(x + i * pitch, y, (pitch - 2, 10), own)
            for i, own in enumerate(looks)
        ),
        figure_text(x + len(ratings) * pitch + 5, y + 9, str(found), ink),
    ]


def _findings_legend(setups: Sequence[Setup]) -> list[str]:
    """Say what each kind of box stands for."""
    sides = _sides(setups)
    entries = [
        (
            f"found, {ARM_TITLES[side].lower()}" if len(sides) > 1 else "found",
            _bar_look(MUTED, side),
        )
        for side in sides
    ]
    entries.append(("serious: would mislead the next contributor", f' fill="{INK}"'))
    entries.append(("not found", f' fill="{SHADE}"'))
    lines, x = [], 20.0
    for words, look in entries:
        lines += [figure_bar(x, 65, (11, 10), look), figure_text(x + 17, 74, words)]
        x += len(words) * CHARACTER + 36
    return lines


def render_findings(setups: Sequence[Setup], version: str) -> str:
    """Draw a row per question of the judge's rubric and a column per model: in how many runs the defect was found."""
    rated = [[r.judge_ratings for r in s.runs if r.judge_ratings] for s in setups]
    models = model_colors(setups)
    room = (LEAST_WIDTH - EDGE - FINDINGS_LEFT) / len(models)
    step = max(LEAST_FINDINGS_STEP, room)
    pitch = min(13.0, (step - 30) / max(1, *map(len, rated)))
    right = FINDINGS_LEFT + step * len(models)
    lefts = {key: FINDINGS_LEFT + i * step for i, key in enumerate(models)}
    title = f"What the judge still finds on {version}"
    body = [
        *figure_head(
            title,
            "Each box is one finished run, graded after the setup's own reviews and"
            " corrections. The number counts the runs with the defect, fewer is better.",
        ),
        *_findings_legend(setups),
    ]
    tools = tool_names(setups)
    for (tool, model), color in models.items():
        look = f' fill="{color}" font-weight="700" font-size="14"'
        name = scrub(model) if len(_sides(setups)) > 1 else tools[tool, model]
        body.append(figure_text(lefts[tool, model], 106, name, look))
    row = 7 + 12 * len(_sides(setups))
    y = 112.0
    for facet, questions in FACET_QUESTIONS.items():
        look = f' fill="{INK}" font-weight="700" font-size="13"'
        body.append(figure_text(20, y + 18, FACET_NAMES[facet].capitalize(), look))
        y += 26
        for question in questions:
            middle = y + (row + 5) / 2
            body.append(
                figure_text(32, middle, DEFECT_NAMES[question], f' fill="{INK}"')
            )
            rows = dict.fromkeys(models, 0)
            for s, runs in zip(setups, rated, strict=True):
                key = (s.tool, s.model)
                place = (lefts[key], y + 2 + 12 * rows[key])
                rows[key] += 1
                ratings = [r[question] for r in runs]
                body += _boxes(place, pitch, ratings, _bar_look(models[key], s.side))
            y += row
            body.append(figure_line((32, y - 3), (right, y - 3), f'"{GRID}"'))
        y += 6
    return figure_page(title, right + EDGE, y + 6, body)


# The tasks: quality, cost and time from simple to complex.


def _short_lines(words: str) -> list[str]:
    """Break a task's name at its hyphens into pieces that fit under its place."""
    lines = [""]
    for piece in words.split("-"):
        joined = f"{lines[-1]}-{piece}" if lines[-1] else piece
        if len(joined) > LABEL_CHARACTERS and lines[-1]:
            lines.append(piece)
        else:
            lines[-1] = joined
    return lines


def _course(spots: Sequence[Spot], up: Scale, color: str, side: str) -> list[str]:
    """Draw one shape over the tasks: a band from the lowest to the highest run, and the average's line."""
    highs = [f"{s.x:.1f},{up.at(s.high):.1f}" for s in spots]
    lows = [f"{s.x:.1f},{up.at(s.low):.1f}" for s in reversed(spots)]
    line = " ".join(f"{s.x:.1f},{up.at(s.middle):.1f}" for s in spots)
    opacity = 0.22 if side == TEAM_SIDE else 0.13
    return [
        f'<polygon points="{" ".join(highs + lows)}" fill="{color}"'
        f' fill-opacity="{opacity}"/>',
        f'<polyline points="{line}" fill="none" stroke="{color}"'
        f' stroke-width="2.2"{_dashes(side)}/>',
    ]


def _spots(readings: Sequence[tuple[float, Reading]], measure: str) -> list[Spot]:
    """Return one setup's places on a measure, a task without the figure left out."""
    spots = []
    for x, r in readings:
        if measure == "quality":
            values: Sequence[float] = r.weakest.scores if r.weakest else ()
        else:
            values = r.costs if measure == "cost" else r.times
        if values:
            middle = sum(values) / len(values)
            spots.append(Spot(x, middle, min(values), max(values)))
    return spots


def _reasons(readings: Sequence[Reading]) -> list[str]:
    """Name what fell short on a task in either shape: the runs that failed, then the criteria."""
    failed = max((r.failed for r in readings), default=0)
    low = dict.fromkeys(c.name for r in readings for c in r.low)
    return [
        w if len(w) <= LABEL_CHARACTERS else f"{w[: LABEL_CHARACTERS - 1]}."
        for w in (*([f"{failed} failed"] if failed else []), *low)
    ]


def _declined(x: float, up: Scale, readings: Sequence[Reading]) -> list[str]:
    """Say that a task was rightly declined, where it asked for that and every run did."""
    refusal = all(r.runs[0].task_kind == KIND_REFUSAL for r in readings)
    if not refusal or any(r.failed for r in readings):
        return []
    look = ' text-anchor="middle" font-size="11"'
    return [figure_text(x, up.at(4) + 4, "declined", look)]


def _task_readings(setups: Sequence[Setup], task: str) -> list[Reading]:
    """Return one model's readings of a task, a shape without a run left out."""
    return [r for s in setups if (r := s.reading(task, judged=True)) is not None]


def _quality_notes(
    setups: Sequence[Setup], places: dict[str, float], up: Scale
) -> list[str]:
    """Write what was declined into a model's quality panel, and what fell short under it."""
    notes = []
    look = f' text-anchor="middle" font-size="10.5" fill="{INK}"'
    for task, x in places.items():
        read = _task_readings(setups, task)
        notes += _declined(x, up, read) if read else []
        notes += [
            figure_text(x, up.start + 14 + i * LINE_HEIGHT, words, look)
            for i, words in enumerate(_reasons(read))
        ]
    return notes


def _notes_height(setups: Sequence[Setup]) -> float:
    """Return the room the longest list of reasons takes under the quality panels."""
    lists = [
        _reasons(_task_readings([s for s in setups if (s.tool, s.model) == key], task))
        for key in model_colors(setups)
        for task in task_order(setups)
    ]
    return LINE_HEIGHT * max(map(len, lists), default=0)


def _measure_panel(
    setups: Sequence[Setup],
    color: str,
    places: dict[str, float],
    row: tuple[str, Scale],
) -> list[str]:
    """Draw one model on one measure: both shapes over the tasks, the marks on top."""
    measure, up = row
    courses, marks = [], []
    for s in setups:
        readings = [
            (x, r)
            for task, x in places.items()
            if (r := s.reading(task, judged=True)) is not None
        ]
        spots = _spots(readings, measure)
        if spots:
            courses.append(_course(spots, up, color, s.side))
            marks += [_mark(p.x, up.at(p.middle), color, s.side) for p in spots]
    bands = [band for band, _line in courses]
    lines = [line for _band, line in courses]
    return [*bands, *lines, *marks]


def _measure_grid(
    up: Scale, panels: Sequence[tuple[float, float]], unit: str, *, floor: bool
) -> list[str]:
    """Draw one measure's scale across every model's panel, the zone below the floor shaded."""
    lines = []
    for index, (left, right) in enumerate(panels):
        if floor:
            y = up.at(SCORE_FLOOR)
            lines.append(
                f'<rect x="{left:.1f}" y="{y:.1f}" width="{right - left:.1f}"'
                f' height="{up.start - y:.1f}" fill="{SHADE}"/>'
            )
        for tick in up.ticks:
            on_floor = floor and tick == SCORE_FLOOR
            look = f'"{FLOOR_LINE if on_floor else GRID}"'
            y = up.at(tick)
            lines.append(figure_line((left, y), (right, y), look))
            if index == 0:
                end = ' text-anchor="end" font-size="11"'
                lines.append(figure_text(left - 7, y + 4, f"{unit}{tick:g}", end))
    return lines


def _task_names(names: Sequence[str], places: Sequence[float], top: float) -> list[str]:
    """Write each task's name under its place."""
    look = ' text-anchor="middle" font-size="11"'
    return [
        figure_text(x, top + NAME_HEIGHT * line, words, look)
        for name, x in zip(names, places, strict=True)
        for line, words in enumerate(_short_lines(name))
    ]


def render_tasks(setups: Sequence[Setup], version: str) -> str:
    """Draw a column per model and a row per measure over the tasks, from simple to complex."""
    tasks = task_order(setups)
    models = model_colors(setups)
    room = (LEAST_WIDTH - LEFT - EDGE + TASK_PANEL_GAP) / len(models) - TASK_PANEL_GAP
    width = max(LEAST_PANEL_WIDTH, room)
    lefts = [LEFT + i * (width + TASK_PANEL_GAP) for i in range(len(models))]
    panels = [(left, left + width) for left in lefts]
    places = [
        [x + width * (i + 0.5) / len(tasks) for i in range(len(tasks))] for x in lefts
    ]
    title = f"From simple to complex tasks on {version}"
    body = [
        *figure_head(
            title,
            "Line: the average. Band: from the lowest to the highest run. Quality must stay"
            " above the grey zone. For cost and time, lower is better.",
        ),
        *_shapes_legend(setups, 70),
    ]
    for left, ((_tool, model), color) in zip(lefts, models.items(), strict=True):
        look = f' fill="{color}" font-weight="700" font-size="14"'
        body.append(figure_text(left, TOP - 20, scrub(model), look))
    top = float(TOP)
    for measure, title_words, unit, ticks, height in (
        ("quality", "Weakest criterion", "", SCORE_TICKS, 170),
        ("cost", "Cost per run", "$", _cost_ticks(setups), 150),
        ("time", "Minutes per run", "", _time_ticks(setups), 150),
    ):
        up = Scale(ticks, top + height, top)
        body.append(_axis_title(top, height, title_words))
        body += _measure_grid(up, panels, unit, floor=measure == "quality")
        for spots, (key, color) in zip(places, models.items(), strict=True):
            own = [s for s in setups if (s.tool, s.model) == key]
            at = dict(zip(tasks, spots, strict=True))
            body += _measure_panel(own, color, at, (measure, up))
            if measure == "quality":
                body += _quality_notes(own, at, up)
        top += height + ROW_GAP
        if measure == "quality":
            top += _notes_height(setups)
    for spots in places:
        body += _task_names(tasks, spots, top)
    bottom = top + NAME_HEIGHT * max(len(_short_lines(t)) for t in tasks) + 6
    return figure_page(title, panels[-1][1] + EDGE, bottom, body)
