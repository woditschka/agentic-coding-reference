"""Draw a trial's cost against its quality, one point per model and shape, as an SVG beside the page."""

import math
from collections.abc import Sequence
from html import escape
from itertools import cycle
from typing import NamedTuple

from page_text import scrub
from run_records import ARM_TITLES, TEAM_SIDE
from trial_overview import Setup, scores_compare, shared_building_tasks

WIDTH, HEIGHT = 760, 440
LEFT, RIGHT, TOP, BOTTOM = 64, 736, 100, 380
BEST_SCORE = 5
LOWEST_SHOWN = 2
SURFACE, INK, MUTED, GRID = "#ffffff", "#191919", "#666666", "#e7e7e7"
# A palette in an order checked for color blindness, one color per model. Its
# first three are told apart in any arrangement; past them a label names the model.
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
LEGEND_MODELS = 3
RADIUS = 7
# A label stays readable where a line runs behind it.
HALO = f' stroke="{SURFACE}" stroke-width="4" paint-order="stroke"'
LABEL_HEIGHT = 15
CHARACTER = 6.6
X_STEPS = (0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 50.0)
MOST_X_TICKS = 7


class Point(NamedTuple):
    """One setup on the figure: its place, its color, and what its label says."""

    setup: Setup
    cost: float
    score: float
    color: str
    label: str


def _models(setups: Sequence[Setup]) -> dict[tuple[str, str], str]:
    """Give each model on its tool a color, in the order of the setups."""
    named = dict.fromkeys((s.tool, s.model) for s in setups)
    return dict(zip(named, cycle(MODEL_COLORS), strict=False))


def _label(s: Setup, tasks: Sequence[str], *, model_named: bool) -> str:
    """Name the shape and count the tasks it holds on, or say that they are open."""
    read = [r for t in tasks if (r := s.reading(t, judged=True)) is not None]
    settled = [r for r in read if r.settled]
    held = f"holds {sum(r.holds for r in settled)}/{len(tasks)}" if settled else "open"
    shape = ARM_TITLES[s.side].lower()
    return f"{f'{scrub(s.model)}, ' if model_named else ''}{shape} · {held}"


def _points(setups: Sequence[Setup], tasks: Sequence[str]) -> list[Point]:
    """Return the setups with a cost and a score on every shared task."""
    colors = _models(setups)
    return [
        Point(
            s,
            *average,
            colors[s.tool, s.model],
            _label(s, tasks, model_named=len(colors) > LEGEND_MODELS),
        )
        for s in setups
        if (average := s.average(tasks)) is not None
    ]


def _text(x: float, y: float, words: str, extra: str = "") -> str:
    """Render one line of text."""
    return f'<text x="{x:.1f}" y="{y:.1f}"{extra}>{escape(words)}</text>'


def _mark(p: Point, x: float, y: float) -> str:
    """Draw one setup's mark: filled for the team, hollow for the other shape."""
    filled = p.setup.side == TEAM_SIDE
    fill, stroke = (p.color, SURFACE) if filled else (SURFACE, p.color)
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{RADIUS}" fill="{fill}"'
        f' stroke="{stroke}" stroke-width="2.5"/>'
    )


class Box(NamedTuple):
    """The room a label or a mark takes."""

    left: float
    top: float
    right: float
    bottom: float

    def meets(self, other: "Box") -> bool:
        """Tell whether the two cover a common spot."""
        return (
            self.left < other.right
            and other.left < self.right
            and self.top < other.bottom
            and other.top < self.bottom
        )


def _label_room(x: float, y: float, width: float) -> list[Box]:
    """Return the places a label can take around its mark, the preferred one first."""
    gap, half = RADIUS + 5, LABEL_HEIGHT / 2
    corners = (
        (x + gap, y - half),
        (x - gap - width, y - half),
        (x - width / 2, y - gap - LABEL_HEIGHT),
        (x - width / 2, y + gap),
    )
    return [Box(x0, y0, x0 + width, y0 + LABEL_HEIGHT) for x0, y0 in corners]


def _labels(places: Sequence[tuple[Point, float, float]]) -> list[str]:
    """Place each label beside its mark, on the first side where it covers nothing."""
    page = Box(LEFT, TOP - LABEL_HEIGHT, WIDTH - 4, BOTTOM)
    taken = [Box(x - RADIUS, y - RADIUS, x + RADIUS, y + RADIUS) for _p, x, y in places]
    lines = []
    for p, x, y in places:
        room = _label_room(x, y, len(p.label) * CHARACTER)
        free = (
            box
            for box in room
            if box.left >= page.left
            and box.right <= page.right
            and not any(box.meets(other) for other in taken)
        )
        box = next(free, room[0])
        taken.append(box)
        middle = (box.left + box.right) / 2
        ink = f' fill="{INK}"{HALO} text-anchor="middle"'
        lines.append(_text(middle, box.bottom - 4, p.label, ink))
    return lines


def _legend(points: Sequence[Point]) -> list[str]:
    """Name each model beside its color, or nothing where the labels name it."""
    models = dict.fromkeys((scrub(p.setup.model), p.color) for p in points)
    if len(models) > LEGEND_MODELS:
        return []
    lines, x = [], 26.0
    for model, color in models:
        lines.append(f'<circle cx="{x:.1f}" cy="68" r="5" fill="{color}"/>')
        lines.append(_text(x + 11, 72, model, f' fill="{INK}"'))
        x += 11 + len(model) * CHARACTER + 24
    return lines


def render_setups(setups: Sequence[Setup], version: str) -> str | None:
    """Draw the figure, or None unless two setups can be placed on one scale."""
    tasks = shared_building_tasks(setups)
    points = _points(setups, tasks) if tasks and scores_compare(setups) else []
    if len(points) < 2:  # noqa: PLR2004 — one point compares nothing
        return None
    dearest = max(p.cost for p in points)
    step = next((s for s in X_STEPS if dearest / s < MOST_X_TICKS), X_STEPS[-1])
    x_top = step * (math.floor(dearest / step) + 1)
    y_low = min(LOWEST_SHOWN, math.floor(min(p.score for p in points)))

    def across(cost: float) -> float:
        return LEFT + (RIGHT - LEFT) * cost / x_top

    def up(score: float) -> float:
        return BOTTOM - (BOTTOM - TOP) * (score - y_low) / (BEST_SCORE - y_low)

    hollow = " or ".join(
        dict.fromkeys(
            ARM_TITLES[p.setup.side].lower()
            for p in points
            if p.setup.side != TEAM_SIDE
        )
    )
    marks = [
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        _text(
            20,
            28,
            f"Cost against quality on {version}",
            f' fill="{INK}" font-size="16" font-weight="600"',
        ),
        _text(
            20,
            48,
            f"Upper left is better. Filled: team. Hollow: {hollow}."
            f" Average of {len(tasks)} tasks.",
        ),
    ]
    for score in range(y_low, BEST_SCORE + 1):
        y = up(score)
        marks.append(
            f'<line x1="{LEFT}" y1="{y:.1f}" x2="{RIGHT}" y2="{y:.1f}" stroke="{GRID}"/>'
        )
        marks.append(_text(LEFT - 10, y + 4, str(score), ' text-anchor="end"'))
    for tick in range(round(x_top / step) + 1):
        words = f"${tick * step:g}"
        marks.append(
            _text(across(tick * step), BOTTOM + 20, words, ' text-anchor="middle"')
        )
    marks.append(
        _text(
            (LEFT + RIGHT) / 2,
            BOTTOM + 44,
            "Cost per run at list prices",
            ' text-anchor="middle"',
        )
    )
    middle = (TOP + BOTTOM) / 2
    marks.append(
        _text(
            20,
            middle,
            "Judge's score, 1 to 5",
            f' text-anchor="middle" transform="rotate(-90 20 {middle:.1f})"',
        )
    )
    places = [(p, across(p.cost), up(p.score)) for p in points]
    by_model: dict[str, list[tuple[float, float]]] = {}
    for p, x, y in places:
        by_model.setdefault(p.color, []).append((x, y))
    marks += [
        f'<line x1="{pair[0][0]:.1f}" y1="{pair[0][1]:.1f}" x2="{pair[1][0]:.1f}"'
        f' y2="{pair[1][1]:.1f}" stroke="{color}" stroke-width="2"'
        ' stroke-opacity="0.4"/>'
        for color, pair in by_model.items()
        if len(pair) == 2  # noqa: PLR2004 — a line joins the two shapes of one model
    ]
    marks += [_mark(p, x, y) for p, x, y in places]
    marks += [*_legend(points), *_labels(places)]
    return "\n".join(
        [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}"'
            f' width="{WIDTH}" height="{HEIGHT}" role="img" fill="{MUTED}" font-size="12"'
            ' font-family="system-ui, -apple-system, Segoe UI, sans-serif">',
            f"<title>{escape(f'Cost against quality on {version}')}</title>",
            *marks,
            "</svg>",
            "",
        ]
    )
